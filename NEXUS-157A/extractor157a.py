"""NEXUS-157A token-level evidence-graph extractor (real-derived curriculum).

Trains a fresh isolated CharMathSeq2Seq over 155A hybrid tokenizer source and
evidence157a target tokens with classical seq2seq recipe (AdamW + warmup/cosine
decay, weight decay, label smoothing, dropout, gradient clipping, dev-only
plateau early stop + best restore). No historical checkpoint is modified.
"""

import copy
import math

import torch
from torch.nn import functional as F

import charmodel149fr1 as charbase
import tokenizer155a as tokmod
import evidence157a as evmod

PAD, BOS, EOS, UNK = charbase.PAD, charbase.BOS, charbase.EOS, charbase.UNK


def encode_batch(rows, token_index, evidence_index, max_src=160,
                 max_tgt=64):
    src, tgt_in, tgt_out = [], [], []
    for row in rows:
        src.append(tokmod.encode_tokens(
            row['question'], token_index, max_src=max_src))
        target_tokens = list(row['evidence_tokens'])
        out_tokens = [evidence_index.get(token, UNK)
                      for token in target_tokens][:max_tgt - 1]
        tgt_in.append([BOS] + out_tokens)
        tgt_out.append(out_tokens + [EOS])

    def pad(sequences, value):
        width = max(1, max(len(seq) for seq in sequences))
        out = torch.full((len(sequences), width), value, dtype=torch.long)
        for index, seq in enumerate(sequences):
            out[index, :len(seq)] = torch.tensor(seq, dtype=torch.long)
        return out

    return pad(src, PAD), pad(tgt_in, PAD), pad(tgt_out, PAD)


def _dev_exact(model, dev_src, dev_targets, evidence_vocab, device,
               batch_size=64):
    predictions = []
    for start in range(0, dev_src.size(0), batch_size):
        chunk = dev_src[start:start + batch_size].to(device)
        ids = model.generate(chunk, max_new=64)
        predictions.extend(ids)
    exact = 0
    for ids, target in zip(predictions, dev_targets):
        if charbase.decode_program_ids(ids, evidence_vocab) == target:
            exact += 1
    return exact


def _dev_loss(model, dev_src, dev_tin, dev_tout, device, batch_size=64):
    model.eval()
    total = 0.0
    count = 0
    with torch.no_grad():
        for start in range(0, dev_src.size(0), batch_size):
            src = dev_src[start:start + batch_size].to(device)
            tin = dev_tin[start:start + batch_size].to(device)
            tout = dev_tout[start:start + batch_size].to(device)
            logits = model(src, tin)
            loss = F.cross_entropy(
                logits.reshape(-1, logits.size(-1)),
                tout.reshape(-1), ignore_index=PAD)
            total += float(loss.item()) * src.size(0)
            count += src.size(0)
    return total / max(1, count)


def train_extractor(train_rows, dev_rows, token_index, evidence_vocab,
                    evidence_index, device, checkpoint_path, steps=6000,
                    seed=157151, batch=32, eval_every=250, lr=0.0008,
                    warmup=300, min_lr=1e-5, weight_decay=0.01,
                    label_smoothing=0.05, patience_evals=6, min_steps=500,
                    dim=192, heads=4, layers=3, ff=512, dropout=0.2):
    torch.manual_seed(seed)
    model = charbase.CharMathSeq2Seq(
        len(token_index), len(evidence_vocab), dim=dim, heads=heads,
        layers=layers, ff=ff, dropout=dropout, max_len=256).to(device)
    optimizer = torch.optim.AdamW(
        model.parameters(), lr=lr, weight_decay=weight_decay)
    min_lr_ratio = min_lr / max(lr, 1e-12)

    def lr_factor(step):
        if step <= warmup:
            return max(1e-3, step / float(max(1, warmup)))
        progress = (step - warmup) / float(max(1, steps - warmup))
        progress = min(1.0, max(0.0, progress))
        cosine = 0.5 * (1.0 + math.cos(math.pi * progress))
        return min_lr_ratio + (1.0 - min_lr_ratio) * cosine

    scheduler = torch.optim.lr_scheduler.LambdaLR(optimizer, lr_factor)
    src, tgt_in, tgt_out = encode_batch(
        train_rows, token_index, evidence_index)
    dev_src, dev_tin, dev_tout = encode_batch(
        dev_rows, token_index, evidence_index)
    dev_targets = [list(row['evidence_tokens']) for row in dev_rows]
    logs = []
    generator = torch.Generator().manual_seed(seed)
    running_loss = 0.0
    running_count = 0
    best_score = best_loss = best_step = best_state = None
    no_improve = 0
    stopped_early = False
    stop_step = None
    stop_reason = None
    for step in range(1, steps + 1):
        model.train()
        idx = torch.randint(len(train_rows), (batch,), generator=generator)
        optimizer.zero_grad(set_to_none=True)
        logits = model(src[idx].to(device), tgt_in[idx].to(device))
        loss = F.cross_entropy(
            logits.reshape(-1, logits.size(-1)),
            tgt_out[idx].to(device).reshape(-1),
            ignore_index=PAD, label_smoothing=label_smoothing)
        loss.backward()
        torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
        optimizer.step()
        scheduler.step()
        running_loss += float(loss.item()) * len(idx)
        running_count += len(idx)
        if step % eval_every == 0 or step == steps:
            exact = _dev_exact(
                model, dev_src, dev_targets, evidence_vocab, device)
            score = exact / len(dev_targets)
            dev_loss = _dev_loss(model, dev_src, dev_tin, dev_tout, device)
            improved = (
                best_score is None
                or score > best_score + 1e-9
                or (abs(score - best_score) <= 1e-9
                    and dev_loss < best_loss - 1e-9))
            if improved:
                best_score = score
                best_loss = dev_loss
                best_step = step
                best_state = copy.deepcopy(model.state_dict())
                no_improve = 0
            else:
                no_improve += 1
            stop = bool(step >= min_steps
                        and no_improve >= patience_evals)
            if stop and stop_step is None:
                stop_step = step
                stopped_early = True
                stop_reason = (
                    f'dev_exact no improvement for {no_improve} evals')
            logs.append(dict(
                step=step, lr=optimizer.param_groups[0]['lr'],
                train_loss=running_loss / max(1, running_count),
                dev_exact=score, dev_loss=dev_loss, stopped=stop))
            print(f'157A extractor step={step} '
                  f'lr={optimizer.param_groups[0]["lr"]:.6f} '
                  f'train_loss={running_loss / max(1, running_count):.4f} '
                  f'dev_exact={score:.4f} dev_loss={dev_loss:.4f} '
                  f'stopped={stop}', flush=True)
            running_loss = 0.0
            running_count = 0
            if stop:
                break
    model.load_state_dict(best_state)
    model.eval()
    checkpoint_path.parent.mkdir(parents=True, exist_ok=True)
    early_stop = dict(
        metric='dev_evidence_exact', target_score=1.0,
        patience=patience_evals, min_steps=min_steps,
        configured_steps=steps, observed_evaluations=len(logs),
        best_step=best_step, best_score=best_score, best_loss=best_loss,
        stopped_early=stopped_early, stop_step=stop_step,
        stop_reason=stop_reason,
        steps_saved=(steps - stop_step if stop_step is not None else 0))
    torch.save(dict(
        model=model.state_dict(),
        token_vocab=token_vocab_from_index(token_index),
        evidence_vocab=evidence_vocab,
        dim=dim, heads=heads, layers=layers, ff=ff, dropout=dropout,
        max_len=256, training=early_stop, seed=seed), checkpoint_path)
    return dict(
        model=model, token_index=token_index, evidence_vocab=evidence_vocab,
        evidence_index=evidence_index, logs=logs, early_stop=early_stop,
        parameters=sum(p.numel() for p in model.parameters()),
        checkpoint=str(checkpoint_path))


def token_vocab_from_index(token_index):
    return [token for token, _ in sorted(
        token_index.items(), key=lambda item: item[1])]


def extract_evidence(model, token_index, evidence_vocab, question, device,
                     max_new=64):
    src_ids = tokmod.encode_tokens(question, token_index)
    src = torch.tensor([src_ids], dtype=torch.long, device=device)
    with torch.no_grad():
        ids_list, conf_list = model.generate_with_confidence(
            src, max_new=max_new)
    tokens = charbase.decode_program_ids(ids_list[0], evidence_vocab)
    confidence = float(conf_list[0]) if conf_list else None
    parsed = evmod.build_evidence_from_tokens(question, tokens)
    parsed['confidence'] = confidence
    return parsed


def selfcheck():
    vocab = evmod.EVIDENCE_VOCAB
    index = evmod.EVIDENCE_INDEX
    row = dict(
        question='Milo has 10 pencils and receives 4 more.',
        evidence_tokens=['ROLES', 'USED', 'USED', 'SEP', 'REL', 'add',
                         'q0', 'q1', 'v0', 'GOAL', 'v0', 'ANSWER'])
    token_index = {'<pad>': 0, '<start>': 1, '<end>': 2, '<unk>': 3,
                   '<num>': 4, 'w:milo': 5}
    src, tin, tout = encode_batch([row], token_index, index)
    checks = dict(
        batch_shapes=bool(src.dim() == 2 and tin.dim() == 2
                          and tout.dim() == 2),
        target_bos_eos=bool(tin[0, 0].item() == BOS
                            and EOS in tout[0].tolist()),
        evidence_vocab_roundtrip=bool(
            charbase.decode_program_ids(
                [index[t] for t in row['evidence_tokens']] + [EOS],
                vocab) == row['evidence_tokens']),
        all_tokens_in_vocab=bool(
            all(token in index for token in row['evidence_tokens'])),
    )
    return dict(checks=checks, all_ok=all(checks.values()))
