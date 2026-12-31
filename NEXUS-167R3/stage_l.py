"""NEXUS-167R3 Stage-L-only orthographic diagnostic.

Purpose: diagnose why NEXUS-167R2 Stage L reached only 0.2539 held-out
single-character accuracy before any downstream stage is allowed to run.
Compares:
  A masked_positions / BiGRU hidden64 (old architecture/objective + stable eval)
  B masked_positions / BiGRU hidden128 (capacity test)
  C full_recon / BiGRU hidden64 (training-objective test)
All arms use the same train-only real word-type split, stable evaluation over
EVERY character position of every held-out word, bootstrap CI/SE, and a
statistically-triggered rollback rule. No Stage W/P/C exists in this version.
"""

import copy
import hashlib
import math
import random
from pathlib import Path

import torch
from torch import nn
from torch.nn import functional as F

import charmodel149fr1 as charbase

CHAR_PAD = 0
CHAR_MASK = 1
CHAR_SPECIALS = ['<pad>', '<mask>']


def build_char_vocab():
    chars = sorted(set(charbase.CHAR_SET))
    vocab = CHAR_SPECIALS + [ch for ch in chars if ch not in CHAR_SPECIALS]
    return vocab, {ch: index for index, ch in enumerate(vocab)}


def normalize_word(word):
    return ''.join(ch for ch in str(word).casefold() if ch in charbase.CHAR_SET)


def encode_words(words, char_index, max_len=32):
    sequences = []
    for word in words:
        normalized = normalize_word(word)
        sequence = [char_index.get(ch, 0) for ch in normalized][:max_len]
        sequences.append(sequence or [0])
    width = max(1, max(len(seq) for seq in sequences))
    ids = torch.zeros((len(sequences), width), dtype=torch.long)
    live = torch.ones((len(sequences), width), dtype=torch.bool)
    for index, sequence in enumerate(sequences):
        ids[index, :len(sequence)] = torch.tensor(sequence, dtype=torch.long)
        live[index, :len(sequence)] = False
    return ids, live


def encode_variants(words, char_index, max_len=32):
    variants = []
    word_stats = []
    for word_index, word in enumerate(words):
        normalized = normalize_word(word) or ' '
        positions = len(normalized)
        word_stats.append(dict(word_index=word_index, length=positions,
                               variants=positions))
        base = [char_index.get(ch, 0) for ch in normalized]
        for position in range(min(positions, max_len)):
            masked = list(base)
            target = masked[position]
            masked[position] = CHAR_MASK
            variants.append(dict(
                word_index=word_index, position=position,
                length=positions, ids=masked, target=target))
    width = max(1, max(len(item['ids']) for item in variants))
    ids = torch.zeros((len(variants), width), dtype=torch.long)
    targets = torch.zeros((len(variants),), dtype=torch.long)
    word_ids = torch.zeros((len(variants),), dtype=torch.long)
    positions = torch.zeros((len(variants),), dtype=torch.long)
    lengths = torch.zeros((len(variants),), dtype=torch.long)
    for row, item in enumerate(variants):
        ids[row, :len(item['ids'])] = torch.tensor(
            item['ids'], dtype=torch.long)
        targets[row] = item['target']
        word_ids[row] = item['word_index']
        positions[row] = item['position']
        lengths[row] = item['length']
    return dict(ids=ids, targets=targets, word_ids=word_ids,
                positions=positions, lengths=lengths, variants=variants)


def _mask_training_batch(words, char_index, generator, mask_prob=0.25):
    ids, live = encode_words(words, char_index)
    targets = torch.full_like(ids, -100)
    for row in range(ids.size(0)):
        length = int((~live[row]).sum().item())
        if length <= 0:
            continue
        positions = [pos for pos in range(length)
                     if torch.rand(1, generator=generator).item() < mask_prob]
        if not positions:
            positions = [int(torch.randint(
                length, (1,), generator=generator).item())]
        for pos in positions:
            targets[row, pos] = ids[row, pos]
            ids[row, pos] = CHAR_MASK
    return ids, targets, live


class MaskedCharGRU(nn.Module):
    def __init__(self, vocab_size, emb_dim=32, hidden=64, dropout=0.1):
        super().__init__()
        self.emb_dim = emb_dim
        self.hidden = hidden
        self.embed = nn.Embedding(vocab_size, emb_dim, padding_idx=CHAR_PAD)
        self.dropout = nn.Dropout(dropout)
        self.gru = nn.GRU(emb_dim, hidden, batch_first=True, bidirectional=True)
        self.out = nn.Linear(2 * hidden, vocab_size)

    def forward(self, ids):
        embedded = self.dropout(self.embed(ids))
        hidden, _state = self.gru(embedded)
        return self.out(hidden)


def _predict_batches(model, ids, device, batch_size=256):
    model.eval()
    outputs = []
    with torch.no_grad():
        for start in range(0, ids.size(0), batch_size):
            logits = model(ids[start:start + batch_size].to(device))
            outputs.append(logits.argmax(dim=-1).cpu())
    return torch.cat(outputs, dim=0) if outputs else torch.zeros((0,))


def stable_accuracy(model, char_index, words, device, bootstrap=500,
                    seed=167300):
    """Evaluate every character position of every held-out word (one at a time)."""
    encoded = encode_variants(words, char_index)
    predictions = _predict_batches(model, encoded['ids'], device)
    correct = predictions.eq(encoded['targets']).tolist()
    word_ids = encoded['word_ids'].tolist()
    positions = encoded['positions'].tolist()
    lengths = encoded['lengths'].tolist()
    by_word = {}
    for idx, ok in enumerate(correct):
        word = word_ids[idx]
        entry = by_word.setdefault(word, [0, 0])
        entry[0] += int(ok)
        entry[1] += 1
    words_per = sorted(by_word)
    total_correct = sum(by_word[w][0] for w in words_per)
    total = sum(by_word[w][1] for w in words_per)
    accuracy = total_correct / total if total else None
    rng = random.Random(seed)
    samples = []
    for _ in range(bootstrap):
        chosen = [words_per[rng.randrange(len(words_per))]
                  for _ in range(len(words_per))]
        c = sum(by_word[w][0] for w in chosen)
        n = sum(by_word[w][1] for w in chosen)
        samples.append(c / n if n else 0.0)
    samples.sort()
    if samples:
        mean = sum(samples) / len(samples)
        variance = sum((x - mean) ** 2 for x in samples) / max(1, len(samples) - 1)
        se = math.sqrt(variance)
        low = samples[int(0.025 * (len(samples) - 1))]
        high = samples[int(0.975 * (len(samples) - 1))]
    else:
        mean = se = low = high = None
    strata = {}
    for label, predicate in (
            ('first', lambda p, l: p == 0),
            ('middle', lambda p, l: 0 < p < l - 1),
            ('last', lambda p, l: p == l - 1 and l > 1),
            ('single', lambda p, l: l == 1)):
        indices = [i for i in range(len(correct))
                   if predicate(positions[i], lengths[i])]
        if indices:
            hit = sum(1 for i in indices if correct[i])
            strata[label] = dict(total=len(indices), correct=hit,
                                 accuracy=hit / len(indices))
    return dict(
        metric='single_mask_all_positions', total_words=len(words_per),
        total_positions=total, correct=total_correct, accuracy=accuracy,
        bootstrap_samples=bootstrap, bootstrap_se=se,
        ci95_low=low, ci95_high=high, strata=strata)


def legacy_single_mask_accuracy(model, char_index, words, device,
                                max_words=256):
    selected = list(words[:max_words])
    variants, targets = [], []
    for word in selected:
        normalized = normalize_word(word) or ' '
        digest = hashlib.sha256(word.encode('utf-8')).hexdigest()
        position = int(digest[:8], 16) % len(normalized)
        ids = [char_index.get(ch, 0) for ch in normalized]
        target = ids[position]
        ids[position] = CHAR_MASK
        variants.append(ids)
        targets.append(target)
    width = max(1, max(len(ids) for ids in variants))
    tensor = torch.zeros((len(variants), width), dtype=torch.long)
    for row, ids in enumerate(variants):
        tensor[row, :len(ids)] = torch.tensor(ids, dtype=torch.long)
    predictions = _predict_batches(model, tensor, device)
    target_tensor = torch.tensor(targets, dtype=torch.long)
    correct = int(predictions.eq(target_tensor).sum().item())
    total = len(targets)
    return dict(total_words=total, correct=correct,
                accuracy=(correct / total if total else None))


def baselines(train_words, heldout_words):
    frequency = {}
    context = {}
    total_chars = 0
    for word in train_words:
        normalized = normalize_word(word) or ' '
        for position, ch in enumerate(normalized):
            frequency[ch] = frequency.get(ch, 0) + 1
            total_chars += 1
            left = normalized[position - 1] if position > 0 else '^'
            right = normalized[position + 1] if position + 1 < len(normalized) else '$'
            key = (left, right)
            bucket = context.setdefault(key, {})
            bucket[ch] = bucket.get(ch, 0) + 1
    most_frequent = max(frequency, key=frequency.get) if frequency else ' '
    context_best = {
        key: max(counts, key=counts.get) for key, counts in context.items()}
    freq_correct = freq_total = 0
    bigram_correct = bigram_total = covered = 0
    for word in heldout_words:
        normalized = normalize_word(word) or ' '
        for position, actual in enumerate(normalized):
            freq_total += 1
            freq_correct += int(actual == most_frequent)
            bigram_total += 1
            left = normalized[position - 1] if position > 0 else '^'
            right = normalized[position + 1] if position + 1 < len(normalized) else '$'
            key = (left, right)
            if key in context_best:
                covered += 1
                prediction = context_best[key]
            else:
                prediction = most_frequent
            bigram_correct += int(actual == prediction)
    return dict(
        unigram=dict(total_positions=freq_total, correct=freq_correct,
                     accuracy=freq_correct / freq_total if freq_total else None,
                     most_frequent_char=most_frequent),
        context_bigram=dict(
            total_positions=bigram_total, correct=bigram_correct,
            accuracy=bigram_correct / bigram_total if bigram_total else None,
            context_coverage=covered / bigram_total if bigram_total else None,
            unique_contexts=len(context_best)),
        train_word_types=len(train_words),
        heldout_word_types=len(heldout_words))


def train_arm(arm_name, train_words, heldout_words, objective, hidden,
              emb_dim, device, checkpoint_path, steps=800, eval_every=50,
              seed=167301, batch=64, lr=0.002, weight_decay=0.001,
              mask_prob=0.25, patience=6, lr_floor=1e-4):
    torch.manual_seed(seed)
    char_vocab, char_index = build_char_vocab()
    model = MaskedCharGRU(
        len(char_vocab), emb_dim=emb_dim, hidden=hidden).to(device)
    initial_embed = model.embed.weight.detach().cpu().clone()
    optimizer = torch.optim.AdamW(
        model.parameters(), lr=lr, weight_decay=weight_decay)
    generator = torch.Generator().manual_seed(seed)
    initial_eval = stable_accuracy(model, char_index, heldout_words, device)
    best_accuracy = initial_eval['accuracy']
    best_state = copy.deepcopy(model.state_dict())
    best_optimizer = copy.deepcopy(optimizer.state_dict())
    best_step = 0
    no_improve = 0
    rollback_count = 0
    lr_halvings = 0
    legacy_would_rollback_count = 0
    stopped_early = False
    current_lr = lr
    running_loss = 0.0
    running_count = 0
    logs = [dict(
        step=0, lr=lr, train_loss=0.0,
        val_accuracy=initial_eval['accuracy'],
        val_se=initial_eval['bootstrap_se'],
        ci95_low=initial_eval['ci95_low'], ci95_high=initial_eval['ci95_high'],
        rollback=False, rollback_tolerance=None,
        legacy_would_rollback=False, stopped=False)]
    for step in range(1, steps + 1):
        model.train()
        indices = torch.randint(
            len(train_words), (batch,), generator=generator).tolist()
        words = [train_words[index] for index in indices]
        ids, targets, live = _mask_training_batch(
            words, char_index, generator, mask_prob=mask_prob)
        logits = model(ids.to(device))
        if objective == 'masked_positions':
            loss = F.cross_entropy(
                logits.reshape(-1, logits.size(-1)),
                targets.to(device).reshape(-1), ignore_index=-100)
        elif objective == 'full_recon':
            full_targets = torch.where(
                targets >= 0, targets,
                ids.clone())
            # Reconstruct original chars at all live positions.
            # _mask_training_batch replaced corrupted positions in ids; original
            # chars are in targets at masked positions and remain in ids at clean
            # positions. Build full target from targets/ids.
            original = ids.clone()
            for row in range(targets.size(0)):
                masked = (targets[row] >= 0).nonzero(as_tuple=False).flatten()
                for pos in masked.tolist():
                    original[row, pos] = targets[row, pos]
            full_targets = original
            loss = F.cross_entropy(
                logits.reshape(-1, logits.size(-1)),
                full_targets.to(device).reshape(-1),
                ignore_index=CHAR_PAD)
        else:
            raise ValueError(f'unknown objective: {objective}')
        optimizer.zero_grad(set_to_none=True)
        loss.backward()
        torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
        optimizer.step()
        running_loss += float(loss.item()) * len(words)
        running_count += len(words)
        if step % eval_every == 0 or step == steps:
            evaluated = stable_accuracy(
                model, char_index, heldout_words, device)
            accuracy = evaluated['accuracy']
            se = evaluated['bootstrap_se'] or 0.0
            tolerance = max(0.02, 2.0 * se)
            legacy_would = bool(accuracy < best_accuracy - 0.01)
            if legacy_would:
                legacy_would_rollback_count += 1
            improved = bool(accuracy > best_accuracy + 1e-9)
            rollback = False
            if improved:
                best_accuracy = accuracy
                best_step = step
                best_state = copy.deepcopy(model.state_dict())
                best_optimizer = copy.deepcopy(optimizer.state_dict())
                no_improve = 0
            else:
                no_improve += 1
                if (accuracy < best_accuracy - tolerance
                        and current_lr * 0.5 >= lr_floor):
                    model.load_state_dict(best_state)
                    optimizer.load_state_dict(best_optimizer)
                    current_lr = max(lr_floor, current_lr * 0.5)
                    for group in optimizer.param_groups:
                        group['lr'] = current_lr
                    rollback_count += 1
                    lr_halvings += 1
                    rollback = True
            stop = bool(no_improve >= patience
                        and step >= max(2 * eval_every, 200))
            if stop:
                stopped_early = True
            logs.append(dict(
                step=step, lr=current_lr,
                train_loss=running_loss / max(1, running_count),
                val_accuracy=accuracy, val_se=se,
                ci95_low=evaluated['ci95_low'],
                ci95_high=evaluated['ci95_high'],
                rollback=rollback, rollback_tolerance=tolerance,
                legacy_would_rollback=legacy_would, stopped=stop))
            print(f'167R3 arm={arm_name} step={step} lr={current_lr:.6f} '
                  f'train_loss={running_loss / max(1, running_count):.4f} '
                  f'val_acc={accuracy:.4f} se={se:.4f} '
                  f'rollback={rollback} legacy_would={legacy_would} '
                  f'stopped={stop}', flush=True)
            running_loss = 0.0
            running_count = 0
            if stop:
                break
    model.load_state_dict(best_state)
    model.eval()
    final_stable = stable_accuracy(
        model, char_index, heldout_words, device)
    final_legacy = legacy_single_mask_accuracy(
        model, char_index, heldout_words, device)
    early_stop = dict(
        metric='stable_single_mask_all_positions', best_accuracy=best_accuracy,
        best_step=best_step, configured_steps=steps,
        observed_evaluations=len(logs), stopped_early=stopped_early,
        rollback_count=rollback_count, lr_halvings=lr_halvings,
        legacy_would_rollback_count=legacy_would_rollback_count,
        final_lr=current_lr)
    checkpoint_path = Path(checkpoint_path)
    checkpoint_path.parent.mkdir(parents=True, exist_ok=True)
    torch.save(dict(
        version='NEXUS-167R3', arm=arm_name,
        model={key: value.detach().cpu()
               for key, value in model.state_dict().items()},
        char_vocab=char_vocab, emb_dim=emb_dim, hidden=hidden,
        objective=objective, seed=seed, training=early_stop,
        metrics=dict(stable=final_stable, legacy=final_legacy)),
        checkpoint_path)
    return dict(
        arm=arm_name, objective=objective, emb_dim=emb_dim, hidden=hidden,
        logs=logs, early_stop=early_stop,
        final_stable=final_stable, final_legacy=final_legacy,
        parameters=sum(p.numel() for p in model.parameters()),
        embedding_delta_l2=float(
            (model.embed.weight.detach().cpu() - initial_embed).norm().item()),
        checkpoint=str(checkpoint_path))


def selfcheck():
    torch.manual_seed(0)
    vocab, index = build_char_vocab()
    model = MaskedCharGRU(len(vocab), emb_dim=4, hidden=8)
    ids, live = encode_words(['apple', 'box'], index)
    logits = model(ids)
    encoded = encode_variants(['apple', 'box'], index)
    predictions = _predict_batches(model, encoded['ids'], 'cpu')
    baselines_demo = baselines(['apple', 'box'], ['apple'])
    checks = dict(
        forward_shape=bool(logits.shape == (2, 5, len(vocab))),
        live_mask=bool(int((~live).sum().item()) == 8),
        variants_count=bool(len(encoded['variants']) == 8),
        predictions_shape=bool(predictions.shape == torch.Size([8])),
        baselines_present=bool(
            baselines_demo['unigram']['accuracy'] is not None
            and baselines_demo['context_bigram']['accuracy'] is not None),
    )
    return dict(checks=checks, all_ok=all(checks.values()))
