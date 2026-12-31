"""NEXUS-159A diagnostic trainer: capacity sweep + real-utterance lexical
surface augmentation.

- same pre-René direct slot-program model/recipe as 158A;
- small (dim=96, layers=2, ff=192) vs large (dim=192, layers=3, ff=512)
  capacity arms;
- lexical surface augmentation from real train utterances: deterministic
  char-fallback tokenization for 25% of in-vocab word types (exact same
  spelling/characters, same slot program; no new templates/semantic changes);
- logs train_exact_sample (fixed real train subset), train_loss, dev_exact,
  dev_loss; full train exact computed at end; no sealed/final test rows used
  in training or selection.
"""

import copy
from hashlib import sha256
import math

import torch
from torch.nn import functional as F

import charmodel149fr1 as charbase
import quantities151 as q151
import slotmodel151 as slotbase
import tokenizer155a as tokenizer

PAD, BOS, EOS, UNK = charbase.PAD, charbase.BOS, charbase.EOS, charbase.UNK


def encode_source(question, token_index, augment_seed=None, max_src=160):
    ids = []
    for tok in tokenizer.raw_tokens(question):
        if tok[0].isdigit() or tok in q151.NUMBER_WORDS:
            ids.append(token_index[tokenizer.NUM_TOKEN])
        else:
            key = 'w:' + tok
            use_char = False
            if key in token_index:
                if augment_seed is not None:
                    digest = int(sha256(
                        f'{augment_seed}:{tok}'.encode('utf-8')
                    ).hexdigest()[:8], 16)
                    use_char = (digest % 4 == 0)
                if not use_char:
                    ids.append(token_index[key])
                    if len(ids) >= max_src:
                        break
                    continue
            for ch in tok:
                ids.append(token_index.get('c:' + ch, UNK))
        if len(ids) >= max_src:
            break
    ids = ids[:max_src]
    return ids or [PAD]


def encode_batch(rows, token_index, slot_index, max_src=160, max_tgt=24):
    src, tgt_in, tgt_out = [], [], []
    for row in rows:
        seed = (row.get('question_sha256')
                if row.get('augment_char') else None)
        src.append(encode_source(
            row['question'], token_index, augment_seed=seed,
            max_src=max_src))
        target_tokens = q151.slot_program_tokens(row['slot_program'])
        out_tokens = [slot_index.get(token, UNK)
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


def _dev_loss(model, src_all, tin_all, tout_all, device, batch_size=64):
    model.eval()
    total = 0.0
    count = 0
    with torch.no_grad():
        for start in range(0, src_all.size(0), batch_size):
            src = src_all[start:start + batch_size].to(device)
            tin = tin_all[start:start + batch_size].to(device)
            tout = tout_all[start:start + batch_size].to(device)
            logits = model(src, tin)
            loss = F.cross_entropy(
                logits.reshape(-1, logits.size(-1)),
                tout.reshape(-1), ignore_index=PAD)
            total += float(loss.item()) * src.size(0)
            count += src.size(0)
    return total / max(1, count)


def exact_on_rows(model, rows, token_index, slot_vocab, slot_index, device):
    src, _tin, tout = tokenmodel_encode(rows, token_index, slot_index)
    targets = [charbase.decode_program_ids(row, slot_vocab)
               for row in tout.tolist()]
    return slotbase._dev_exact(
        model, src, targets, slot_vocab, device, batch_size=64), len(targets)


def tokenmodel_encode(rows, token_index, slot_index):
    from tokenmodel155a import encode_batch as normal_encode
    return normal_encode(rows, token_index, slot_index)


def train_arm(train_rows, dev_rows, token_index, slot_vocab, slot_index,
              device, checkpoint_path, steps=5000, seed=159151, batch=32,
              eval_every=250, lr=0.0008, warmup=300, min_lr=1e-5,
              weight_decay=0.01, label_smoothing=0.05, patience_evals=5,
              min_steps=500, dim=192, heads=4, layers=3, ff=512,
              dropout=0.2, train_exact_sample_size=256):
    torch.manual_seed(seed)
    model = charbase.CharMathSeq2Seq(
        len(token_index), len(slot_vocab), dim=dim, heads=heads,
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
    src, tgt_in, tgt_out = encode_batch(train_rows, token_index, slot_index)
    dev_src, dev_tin, dev_tout = encode_batch(
        dev_rows, token_index, slot_index)
    dev_targets = [charbase.decode_program_ids(row, slot_vocab)
                   for row in dev_tout.tolist()]
    sample_rows = train_rows[:train_exact_sample_size]
    sample_src, _sample_tin, sample_tout = tokenmodel_encode(
        sample_rows, token_index, slot_index)
    sample_targets = [charbase.decode_program_ids(row, slot_vocab)
                      for row in sample_tout.tolist()]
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
            dev_exact = slotbase._dev_exact(
                model, dev_src, dev_targets, slot_vocab, device)
            dev_score = dev_exact / len(dev_targets)
            train_sample_exact = slotbase._dev_exact(
                model, sample_src, sample_targets, slot_vocab, device)
            train_sample_score = train_sample_exact / len(sample_targets)
            dev_loss = _dev_loss(
                model, dev_src, dev_tin, dev_tout, device)
            improved = (
                best_score is None
                or dev_score > best_score + 1e-9
                or (abs(dev_score - best_score) <= 1e-9
                    and dev_loss < best_loss - 1e-9))
            if improved:
                best_score = dev_score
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
                train_exact_sample=train_sample_score,
                dev_exact=dev_score, dev_loss=dev_loss, stopped=stop))
            print(f'159A step={step} lr={optimizer.param_groups[0]["lr"]:.6f} '
                  f'train_loss={running_loss / max(1, running_count):.4f} '
                  f'train_exact_sample={train_sample_score:.4f} '
                  f'dev_exact={dev_score:.4f} dev_loss={dev_loss:.4f} '
                  f'stopped={stop}', flush=True)
            running_loss = 0.0
            running_count = 0
            if stop:
                break
    model.load_state_dict(best_state)
    model.eval()
    checkpoint_path.parent.mkdir(parents=True, exist_ok=True)
    early_stop = dict(
        metric='dev_exact', target_score=1.0,
        patience=patience_evals, min_steps=min_steps,
        configured_steps=steps, observed_evaluations=len(logs),
        best_step=best_step, best_score=best_score, best_loss=best_loss,
        stopped_early=stopped_early, stop_step=stop_step,
        stop_reason=stop_reason,
        steps_saved=(steps - stop_step if stop_step is not None else 0))
    torch.save(dict(
        model=model.state_dict(), token_vocab=token_vocab_from_index(token_index),
        program_vocab=slot_vocab, dim=dim, heads=heads, layers=layers,
        ff=ff, dropout=dropout, max_len=256, training=early_stop,
        seed=seed), checkpoint_path)
    return dict(
        model=model, logs=logs, early_stop=early_stop,
        parameters=sum(p.numel() for p in model.parameters()),
        checkpoint=str(checkpoint_path))


def token_vocab_from_index(token_index):
    return [token for token, _ in sorted(
        token_index.items(), key=lambda item: item[1])]


def selfcheck():
    token_index = {'<pad>': 0, '<start>': 1, '<end>': 2, '<unk>': 3,
                   '<num>': 4, 'w:milo': 5, 'w:has': 6,
                   'c:m': 7, 'c:i': 8, 'c:l': 9, 'c:o': 10}
    src = encode_source('Milo has 5.', token_index)
    aug = encode_source('Milo has 5.', token_index, augment_seed='seed')
    checks = dict(
        normal_encodes=bool(src and len(src) >= 3),
        augment_valid=bool(aug and 0 <= min(aug) and max(aug) < len(token_index)),
        deterministic=bool(
            encode_source('Milo has 5.', token_index, augment_seed='seed')
            == aug),
    )
    return dict(checks=checks, all_ok=all(checks.values()))
