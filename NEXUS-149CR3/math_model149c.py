"""NEXUS-149C new versioned math sequence-to-program model.

Small Transformer encoder-decoder trained on the independent general math
curriculum. New isolated parameters/checkpoint; no historical weights changed.
Maps raw question tokens -> prefix arithmetic program tokens -> exact native
extended arithmetic evaluator (math_runtime149b).
"""

import copy
import re

import torch
from torch import nn
from torch.nn import functional as F

from early_stop147b2 import EarlyStopTracker
import math_runtime149b as math_rt


PAD, BOS, EOS, UNK = 0, 1, 2, 3
TOKEN_RE = re.compile(r'[a-z0-9]+')
OPS = ('add', 'sub', 'mul', 'div', 'frac_of')


def tokenize(text):
    return TOKEN_RE.findall(str(text).casefold())


def program_tokens(program):
    if isinstance(program, (int, float)) and not isinstance(program, bool):
        return [str(int(program))]
    op = program['op']
    if op in ('add', 'sub', 'mul', 'div'):
        return [op] + program_tokens(program['a']) + program_tokens(program['b'])
    if op == 'frac_of':
        return ['frac_of'] + program_tokens(program['value']) + \
            program_tokens(program['p']) + program_tokens(program['q'])
    raise ValueError(f'unsupported program op {op}')


def parse_program(tokens):
    tokens = list(tokens)
    position = [0]

    def parse():
        if position[0] >= len(tokens):
            raise ValueError('incomplete program')
        token = tokens[position[0]]
        position[0] += 1
        if token in ('add', 'sub', 'mul', 'div'):
            a = parse()
            b = parse()
            return dict(op=token, a=a, b=b)
        if token == 'frac_of':
            value = parse()
            p = parse()
            q = parse()
            return dict(op=token, value=value, p=p, q=q)
        if token.isdigit():
            return int(token)
        raise ValueError(f'unexpected program token {token}')

    program = parse()
    if position[0] != len(tokens):
        raise ValueError('trailing program tokens')
    return program


def build_vocab(train_rows, dev_rows):
    words = set()
    for row in list(train_rows) + list(dev_rows):
        words.update(tokenize(row['question']))
        words.update(program_tokens(row['program']))
    words.update(str(number) for number in range(0, 301))
    words.update(OPS)
    vocab = ['<pad>', '<start>', '<end>', '<unk>'] + sorted(words)
    return vocab, {word: index for index, word in enumerate(vocab)}


def encode_batch(rows, vocab, max_src=48, max_tgt=24):
    src, tgt_in, tgt_out = [], [], []
    for row in rows:
        src_tokens = [vocab.get(token, UNK) for token in tokenize(row['question'])][:max_src]
        out_tokens = [vocab.get(token, UNK) for token in program_tokens(row['program'])][:max_tgt - 1]
        src.append(src_tokens)
        tgt_in.append([BOS] + out_tokens)
        tgt_out.append(out_tokens + [EOS])

    def pad(rows, value):
        width = max(1, max(len(r) for r in rows))
        out = torch.full((len(rows), width), value, dtype=torch.long)
        for i, r in enumerate(rows):
            out[i, :len(r)] = torch.tensor(r, dtype=torch.long)
        return out

    return pad(src, PAD), pad(tgt_in, PAD), pad(tgt_out, PAD)


class MathSeq2Seq(nn.Module):
    def __init__(self, vocab_size, dim=128, heads=4, layers=2, ff=256,
                 dropout=0.1, max_len=64):
        super().__init__()
        self.dim = dim
        self.src_embed = nn.Embedding(vocab_size, dim, padding_idx=PAD)
        self.tgt_embed = nn.Embedding(vocab_size, dim, padding_idx=PAD)
        self.pos = nn.Embedding(max_len, dim)
        self.dropout = nn.Dropout(dropout)
        enc_layer = nn.TransformerEncoderLayer(
            d_model=dim, nhead=heads, dim_feedforward=ff,
            dropout=dropout, batch_first=True, norm_first=True)
        dec_layer = nn.TransformerDecoderLayer(
            d_model=dim, nhead=heads, dim_feedforward=ff,
            dropout=dropout, batch_first=True, norm_first=True)
        self.encoder = nn.TransformerEncoder(enc_layer, layers)
        self.decoder = nn.TransformerDecoder(dec_layer, layers)
        self.out = nn.Linear(dim, vocab_size)

    def _embed(self, tokens, embed):
        length = tokens.size(1)
        positions = torch.arange(length, device=tokens.device)
        return self.dropout(embed(tokens) + self.pos(positions)[None])

    def forward(self, src, tgt_in):
        src_mask = src.eq(PAD)
        tgt_mask = tgt_in.eq(PAD)
        memory = self.encoder(self._embed(src, self.src_embed),
                              src_key_padding_mask=src_mask)
        tgt_len = tgt_in.size(1)
        causal = torch.triu(torch.ones(tgt_len, tgt_len, device=src.device,
                                       dtype=torch.bool), diagonal=1)
        decoded = self.decoder(
            self._embed(tgt_in, self.tgt_embed), memory,
            tgt_mask=causal, tgt_key_padding_mask=tgt_mask,
            memory_key_padding_mask=src_mask)
        return self.out(decoded)

    @torch.no_grad()
    def generate(self, src, max_new=16):
        """Greedy batch decode; rows that emitted EOS are frozen as EOS.

        R3 fix: previously a finished row kept being decoded until the longest
        row finished, so tokens generated after EOS leaked into the decoded
        program (e.g. 'add 10 2 2' vs target 'add 10 2'). Now finished rows
        emit EOS and stop contributing new tokens.
        """
        self.eval()
        src_mask = src.eq(PAD)
        memory = self.encoder(self._embed(src, self.src_embed),
                              src_key_padding_mask=src_mask)
        batch = src.size(0)
        current = torch.full((batch, 1), BOS, dtype=torch.long,
                             device=src.device)
        finished = torch.zeros(batch, dtype=torch.bool, device=src.device)
        for _ in range(max_new):
            length = current.size(1)
            causal = torch.triu(torch.ones(length, length, device=src.device,
                                           dtype=torch.bool), diagonal=1)
            decoded = self.decoder(
                self._embed(current, self.tgt_embed), memory,
                tgt_mask=causal, memory_key_padding_mask=src_mask)
            logits = self.out(decoded[:, -1])
            nxt = logits.argmax(-1)
            # Keep already-finished rows at EOS; do not generate post-EOS junk.
            nxt = torch.where(
                finished, torch.full_like(nxt, EOS), nxt)
            current = torch.cat([current, nxt[:, None]], dim=1)
            finished = finished | nxt.eq(EOS)
            if bool(finished.all()):
                break
        return current[:, 1:].cpu().tolist()


def _decode_row_ids(ids, vocab):
    """Return tokens before the first EOS, dropping PAD/BOS specials."""
    out = []
    for index in ids:
        if index == EOS:
            break
        if index in (PAD, BOS):
            continue
        out.append(vocab[index])
    return out


def _greedy_vocab_text(question, vocab):
    return tokenize(question)


def train_model(train_rows, dev_rows, device, checkpoint_path, steps=900,
                seed=149301, batch=32, eval_every=50):
    vocab, index = build_vocab(train_rows, dev_rows)
    model = MathSeq2Seq(len(vocab)).to(device)
    optimizer = torch.optim.AdamW(model.parameters(), lr=0.0015)
    tracker = EarlyStopTracker(target_score=1.0, patience=2, min_steps=50,
                               metric='dev_exact')
    src, tgt_in, tgt_out = encode_batch(train_rows, index)
    dev_src, dev_tin, dev_tout = encode_batch(dev_rows, index)
    dev_targets = [_decode_row_ids(row, vocab) for row in dev_tout.tolist()]
    logs = []
    generator = torch.Generator().manual_seed(seed)
    for step in range(1, steps + 1):
        model.train()
        idx = torch.randint(len(train_rows), (batch,), generator=generator)
        optimizer.zero_grad(set_to_none=True)
        logits = model(src[idx].to(device), tgt_in[idx].to(device))
        loss = F.cross_entropy(
            logits.reshape(-1, logits.size(-1)),
            tgt_out[idx].to(device).reshape(-1),
            ignore_index=PAD)
        loss.backward()
        torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
        optimizer.step()
        if step % eval_every == 0 or step == steps:
            preds = model.generate(dev_src.to(device), max_new=20)
            exact = 0
            for pred, target in zip(preds, dev_targets):
                if _decode_row_ids(pred, vocab) == target:
                    exact += 1
            score = exact / len(dev_targets)
            state = copy.deepcopy(model.state_dict())
            stopped = tracker.observe(step, score, 1.0 - score, state)
            logs.append(dict(step=step, dev_exact=score,
                             dev_loss=1.0 - score, stopped=stopped))
            print(f'149C step={step} dev_exact={score:.4f} stopped={stopped}',
                  flush=True)
            if stopped:
                break
    model.load_state_dict(tracker.best_state)
    model.eval()
    checkpoint_path.parent.mkdir(parents=True, exist_ok=True)
    torch.save(dict(model=model.state_dict(), vocab=vocab,
                    dim=128, heads=4, layers=2,
                    training=tracker.summary(steps)), checkpoint_path)
    return dict(model=model, vocab=vocab, index=index, logs=logs,
                early_stop=tracker.summary(steps),
                parameters=sum(p.numel() for p in model.parameters()),
                checkpoint=str(checkpoint_path))


def evaluate_rows(model, rows, vocab, index, device, max_new=20):
    src, _tin, _tout = encode_batch(rows, index, max_src=48, max_tgt=24)
    preds = model.generate(src.to(device), max_new=max_new)
    results = []
    for row, pred in zip(rows, preds):
        pred_tokens = _decode_row_ids(pred, vocab)
        target_tokens = program_tokens(row['program'])
        parsed_ok = False
        answer = None
        detail = None
        try:
            program = parse_program(pred_tokens)
            executed = math_rt.execute(program)
            parsed_ok = bool(executed['executed'])
            answer = executed['answer']
            detail = executed['issue']
        except Exception as exc:
            detail = f'{type(exc).__name__}: {exc}'
        expected = math_rt.execute(row['program'])['answer']
        results.append(dict(
            question_sha256=row['question_sha256'], skill=row['skill'],
            predicted_tokens=pred_tokens, target_tokens=target_tokens,
            program_exact=bool(pred_tokens == target_tokens),
            executed=parsed_ok, answer=answer,
            expected_answer=expected,
            answer_correct=bool(parsed_ok and str(answer) == str(expected)),
            detail=detail))
    return results
