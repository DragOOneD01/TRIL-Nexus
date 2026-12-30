"""NEXUS-149FR1 character-level math seq2seq + calibrated verification route.

Same architecture as 149F with R1 calibration fix. Source text is encoded as
characters (no fixed word-vocabulary OOV barrier); decoder outputs validated
prefix arithmetic programs. Training is on independent general math
curriculum only. Runtime acceptance requires guards -> parse/execution ->
transparent semantic verification -> active calibrated confidence threshold.
Rejected candidates remain evaluator-observable but are never answers.
"""

import copy
import re

import torch
from torch import nn
from torch.nn import functional as F

from early_stop147b2 import EarlyStopTracker
import math_model149c as base_model
import math_runtime149b as math_rt
import active_abstention149d as active_d
import verification149f as verify

PAD, BOS, EOS, UNK = 0, 1, 2, 3
OPS = ('add', 'sub', 'mul', 'div', 'frac_of')
WHITESPACE_RE = re.compile(r'\s+')
CHARS = ' abcdefghijklmnopqrstuvwxyz0123456789/.,?!-'
CHAR_SET = set(CHARS)


def normalize_text(text):
    lowered = str(text).casefold()
    cleaned = ''.join(ch if ch in CHAR_SET else ' ' for ch in lowered)
    return WHITESPACE_RE.sub(' ', cleaned).strip()


def char_tokenize(text):
    return list(normalize_text(text))


def build_char_vocab():
    vocab = ['<pad>', '<unk>'] + sorted(CHAR_SET)
    return vocab, {char: index for index, char in enumerate(vocab)}


def build_program_vocab(rows):
    words = set(OPS)
    words.update(str(number) for number in range(0, 301))
    for row in rows:
        words.update(base_model.program_tokens(row['program']))
    vocab = ['<pad>', '<start>', '<end>', '<unk>'] + sorted(words)
    return vocab, {word: index for index, word in enumerate(vocab)}


def encode_question(question, char_index, max_src=192):
    chars = char_tokenize(question)[:max_src]
    if not chars:
        return [PAD]
    return [char_index.get(char, 1) for char in chars]


def encode_batch(rows, char_index, program_index, max_src=192, max_tgt=24):
    src, tgt_in, tgt_out = [], [], []
    for row in rows:
        src.append(encode_question(row['question'], char_index, max_src))
        out_tokens = [program_index.get(token, UNK)
                      for token in base_model.program_tokens(row['program'])]
        out_tokens = out_tokens[:max_tgt - 1]
        tgt_in.append([BOS] + out_tokens)
        tgt_out.append(out_tokens + [EOS])

    def pad(sequences, value):
        width = max(1, max(len(seq) for seq in sequences))
        out = torch.full((len(sequences), width), value, dtype=torch.long)
        for index, seq in enumerate(sequences):
            out[index, :len(seq)] = torch.tensor(seq, dtype=torch.long)
        return out

    return pad(src, PAD), pad(tgt_in, PAD), pad(tgt_out, PAD)


def decode_program_ids(ids, program_vocab):
    out = []
    for index in ids:
        if index == EOS:
            break
        if index in (PAD, BOS):
            continue
        out.append(program_vocab[index])
    return out


class CharMathSeq2Seq(nn.Module):
    def __init__(self, char_vocab_size, program_vocab_size, dim=128,
                 heads=4, layers=2, ff=256, dropout=0.1, max_len=256):
        super().__init__()
        self.dim = dim
        self.src_embed = nn.Embedding(char_vocab_size, dim, padding_idx=PAD)
        self.tgt_embed = nn.Embedding(program_vocab_size, dim,
                                      padding_idx=PAD)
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
        self.out = nn.Linear(dim, program_vocab_size)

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
        causal = torch.triu(
            torch.ones(tgt_len, tgt_len, device=src.device,
                       dtype=torch.bool), diagonal=1)
        decoded = self.decoder(
            self._embed(tgt_in, self.tgt_embed), memory,
            tgt_mask=causal, tgt_key_padding_mask=tgt_mask,
            memory_key_padding_mask=src_mask)
        return self.out(decoded)

    @torch.no_grad()
    def generate_with_confidence(self, src, max_new=20):
        self.eval()
        src_mask = src.eq(PAD)
        memory = self.encoder(self._embed(src, self.src_embed),
                              src_key_padding_mask=src_mask)
        batch = src.size(0)
        current = torch.full((batch, 1), BOS, dtype=torch.long,
                             device=src.device)
        finished = torch.zeros(batch, dtype=torch.bool, device=src.device)
        logsum = torch.zeros(batch, dtype=torch.float, device=src.device)
        count = torch.zeros(batch, dtype=torch.float, device=src.device)
        for _ in range(max_new):
            length = current.size(1)
            causal = torch.triu(
                torch.ones(length, length, device=src.device,
                           dtype=torch.bool), diagonal=1)
            decoded = self.decoder(
                self._embed(current, self.tgt_embed), memory,
                tgt_mask=causal, memory_key_padding_mask=src_mask)
            logits = self.out(decoded[:, -1])
            log_probs = F.log_softmax(logits, dim=-1)
            nxt = logits.argmax(-1)
            active = ~finished
            chosen = log_probs.gather(1, nxt[:, None]).squeeze(1)
            logsum = torch.where(active, logsum + chosen, logsum)
            count = torch.where(active, count + 1.0, count)
            nxt = torch.where(finished, torch.full_like(nxt, EOS), nxt)
            current = torch.cat([current, nxt[:, None]], dim=1)
            finished = finished | nxt.eq(EOS)
            if bool(finished.all()):
                break
        confidence = torch.exp(logsum / count.clamp(min=1.0))
        return (current[:, 1:].cpu().tolist(),
                confidence.cpu().tolist())

    def generate(self, src, max_new=20):
        ids, _confidence = self.generate_with_confidence(
            src, max_new=max_new)
        return ids


def _dev_exact(model, dev_src, dev_targets, program_vocab, device,
               batch_size=64):
    predictions = []
    for start in range(0, dev_src.size(0), batch_size):
        chunk = dev_src[start:start + batch_size].to(device)
        ids = model.generate(chunk, max_new=20)
        predictions.extend(ids)
    exact = 0
    for ids, target in zip(predictions, dev_targets):
        if decode_program_ids(ids, program_vocab) == target:
            exact += 1
    return exact


def train_char_model(train_rows, dev_rows, device, checkpoint_path,
                     steps=800, seed=149701, batch=32, eval_every=50,
                     lr=0.0015):
    torch.manual_seed(seed)
    char_vocab, char_index = build_char_vocab()
    program_vocab, program_index = build_program_vocab(train_rows + dev_rows)
    model = CharMathSeq2Seq(
        len(char_vocab), len(program_vocab)).to(device)
    optimizer = torch.optim.AdamW(model.parameters(), lr=lr)
    tracker = EarlyStopTracker(target_score=1.0, patience=2, min_steps=50,
                               metric='dev_exact')
    src, tgt_in, tgt_out = encode_batch(
        train_rows, char_index, program_index)
    dev_src, _dev_tin, dev_tout = encode_batch(
        dev_rows, char_index, program_index)
    dev_targets = [decode_program_ids(row, program_vocab)
                   for row in dev_tout.tolist()]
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
            exact = _dev_exact(model, dev_src, dev_targets, program_vocab,
                               device)
            score = exact / len(dev_targets)
            state = copy.deepcopy(model.state_dict())
            stopped = tracker.observe(step, score, 1.0 - score, state)
            logs.append(dict(step=step, dev_exact=score,
                             dev_loss=1.0 - score, stopped=stopped))
            print(f'149F step={step} dev_exact={score:.4f} '
                  f'stopped={stopped}', flush=True)
            if stopped:
                break
    model.load_state_dict(tracker.best_state)
    model.eval()
    checkpoint_path.parent.mkdir(parents=True, exist_ok=True)
    torch.save(dict(
        model=model.state_dict(),
        char_vocab=char_vocab, program_vocab=program_vocab,
        dim=128, heads=4, layers=2,
        training=tracker.summary(steps),
        seed=seed), checkpoint_path)
    return dict(
        model=model, char_vocab=char_vocab, program_vocab=program_vocab,
        char_index=char_index, program_index=program_index,
        logs=logs, early_stop=tracker.summary(steps),
        parameters=sum(p.numel() for p in model.parameters()),
        checkpoint=str(checkpoint_path))


def _guarded_predict(model, char_index, program_index, program_vocab,
                     question, device, covered, confidence_threshold,
                     max_new=20):
    text = normalize_text(question)
    chars = list(text)
    numbers = verify.numeric_tokens(question)
    conflicts = verify.detect_conflict(question)
    result = dict(
        status='abstained', detail=None, predicted_tokens=[],
        executed=False, answer=None, candidate_answer=None,
        confidence=None, verification=dict(ok=None, issues=[]),
        verification_issues=[], conflict_issues=conflicts,
        low_confidence=False, low_confidence_threshold=None,
    )
    raw_issues = None
    if not chars:
        result['detail'] = 'missing_input'
        raw_issues = []
    elif conflicts:
        result['detail'] = 'conflict_detected:' + ';'.join(conflicts)
        result['verification'] = dict(
            ok=False, issues=conflicts,
            stage='pre_generation_conflict_guard')
        result['verification_issues'] = list(conflicts)
        result['answer'] = None
        return result
    elif not numbers:
        result['detail'] = 'missing_quantities'
        raw_issues = []
    else:
        ids = [char_index.get(char, 1) for char in chars[:192]]
        src = torch.tensor([ids], dtype=torch.long, device=device)
        ids_list, conf_list = model.generate_with_confidence(
            src, max_new=max_new)
        confidence = float(conf_list[0])
        result['confidence'] = confidence
        predicted = decode_program_ids(ids_list[0], program_vocab)
        result['predicted_tokens'] = predicted
        try:
            program = base_model.parse_program(predicted)
            execution = math_rt.execute(program)
            if execution['executed']:
                candidate = execution['answer']
                result['candidate_answer'] = candidate
                verification = verify.verify_program(question, program,
                                                     covered)
                verification['stage'] = 'post_generation_verification'
                result['verification'] = verification
                if not verification['ok']:
                    result['status'] = 'abstained'
                    result['detail'] = (
                        'verification_failed:'
                        + ';'.join(verification['issues']))
                    result['verification_issues'] = list(
                        verification['issues'])
                elif confidence < confidence_threshold:
                    result['status'] = 'abstained'
                    result['detail'] = (
                        f'low_program_confidence:{confidence:.6f}'
                        f'<{confidence_threshold:.6f}')
                    result['low_confidence'] = True
                    result['low_confidence_threshold'] = confidence_threshold
                else:
                    result['status'] = 'verified_answer'
                    result['executed'] = True
                    result['answer'] = candidate
            else:
                result['status'] = 'abstained'
                result['detail'] = execution['issue']
        except Exception as exc:
            result['status'] = 'parse_failure'
            result['detail'] = f'{type(exc).__name__}: {exc}'
    return result


def _diagnose(raw, question):
    if raw.get('conflict_issues'):
        return verify.diagnose_verification_failure(raw['conflict_issues'])
    if raw.get('verification_issues'):
        return verify.diagnose_verification_failure(raw['verification_issues'])
    if raw.get('low_confidence'):
        return verify.diagnose_low_confidence(
            raw.get('confidence') or 0.0,
            raw.get('low_confidence_threshold') or 0.0)
    return active_d.diagnose(dict(
        status=raw['status'], detail=raw['detail'], oov_tokens=[],
        predicted_tokens=raw['predicted_tokens'],
        question=question, executed=raw['executed']))


def evaluate_rows(model, char_vocab, char_index, program_vocab,
                  program_index, rows, device, covered,
                  confidence_threshold, max_new=20):
    results = []
    for row in rows:
        raw = _guarded_predict(
            model, char_index, program_index, program_vocab,
            row['question'], device, covered, confidence_threshold,
            max_new=max_new)
        expected = None
        if row.get('program') is not None:
            expected = math_rt.execute(row['program'])['answer']
        exact = bool(raw['answer'] is not None and expected is not None
                     and str(raw['answer']) == str(expected))
        candidate_exact = bool(
            raw.get('candidate_answer') is not None and expected is not None
            and str(raw['candidate_answer']) == str(expected))
        diagnosis = _diagnose(raw, row['question'])
        results.append(dict(
            question_sha256=row.get('question_sha256'),
            skill=row.get('skill'),
            status=raw['status'], detail=raw['detail'],
            predicted_tokens=raw['predicted_tokens'],
            executed=raw['executed'], answer=raw['answer'],
            candidate_answer=raw.get('candidate_answer'),
            expected_answer=expected,
            answer_correct=exact,
            candidate_answer_correct=candidate_exact,
            program_exact=bool(
                row.get('program') is not None
                and raw['predicted_tokens']
                == base_model.program_tokens(row['program'])),
            confidence=raw.get('confidence'),
            verification=raw.get('verification'),
            abstention=diagnosis,
        ))
    return results


def calibrate_threshold(dev_results):
    """R1 calibration fix.

    149F used max(dev verified-wrong confidence)+eps, else 0.0. When every
    dev wrong candidate was already rejected by the verifier, this left the
    threshold at 0.0 and disabled the confidence gate (allowing one GSM8K
    false accept). R1 instead uses the 5th percentile of dev verified-correct
    candidate confidences, capped at 0.80, so the gate is active while not
    over-pruning generalization after a well-fit dev set. Still dev-only.
    """
    candidates = [
        row for row in dev_results
        if row.get('candidate_answer') is not None
        and isinstance(row.get('verification'), dict)
        and row['verification'].get('ok') is True]
    correct = [row for row in candidates if row['answer_correct']]
    wrong = [row for row in candidates if not row['answer_correct']]
    correct_conf = sorted(float(row['confidence']) for row in correct)
    if correct_conf:
        index = max(0, int(0.05 * (len(correct_conf) - 1)))
        raw_quantile = correct_conf[index]
        threshold = min(0.80, raw_quantile)
    else:
        raw_quantile = None
        threshold = 0.80
    accepted_correct = sum(
        1 for row in correct if float(row['confidence']) >= threshold)
    accepted_wrong = sum(
        1 for row in wrong if float(row['confidence']) >= threshold)
    return dict(
        threshold=threshold,
        dev_correct_confidence_5pct=raw_quantile,
        confidence_cap=0.80,
        dev_total=len(dev_results),
        dev_verified_candidates=len(candidates),
        dev_correct_candidates=len(correct),
        dev_wrong_candidates=len(wrong),
        dev_accepted_correct=accepted_correct,
        dev_accepted_wrong=accepted_wrong,
        dev_correct_coverage=(accepted_correct / len(dev_results)
                              if dev_results else None),
        policy=('threshold = min(0.80, 5th percentile of dev verified-correct '
                'candidate confidence); if no dev correct candidate, 0.80; '
                'dev selection split only, never exam/GSM8K labels'),
        gold_used_for_calibration=True,
        calibration_scope='curriculum dev selection only',
    )


def tokenizer_selfcheck():
    sample = char_tokenize('Milo starts with FIVE marbles, today!')
    vocab, index = build_char_vocab()
    basic_row = [dict(question='Milo has 1 marble.',
                      program=dict(op='add', a=1, b=2))]
    program_vocab, program_index = build_program_vocab(basic_row)
    checks = dict(
        char_tokenize_nonempty=bool(len(sample) > 0),
        all_chars_in_vocab=bool(all(char in index for char in sample)),
        normalize_lower=bool('F' not in sample and 'f' in sample
                             and 'five' in ''.join(sample)),
        program_vocab_ops=bool(all(op in program_index for op in OPS)),
        program_vocab_numbers=bool('0' in program_index
                                   and '300' in program_index),
        empty_question_pads=bool(
            encode_question('', index) == [PAD]),
    )
    return dict(checks=checks, all_ok=all(checks.values()))
