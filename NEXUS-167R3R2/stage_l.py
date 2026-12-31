"""NEXUS-167R3R2 stage_l wrapper: fixes masked-position prediction selection.

Delivered R3 stage_l evaluated raw per-position predictions [variants, width]
against one target per variant, causing a tensor shape error. R3R2 reexports
the R3 logic and replaces stable_accuracy / legacy_single_mask_accuracy with
correct gather at each variant's masked position, and updates the legacy module
globals so train_arm (defined there) calls the corrected functions.
"""

import hashlib
import importlib.util
import random
from pathlib import Path

import torch

_legacy_path = (
    Path(__file__).resolve().parent.parent / 'NEXUS-167R3' / 'stage_l.py')
_spec = importlib.util.spec_from_file_location(
    '_nexus167r3_legacy_stage_l_r2', _legacy_path)
_legacy = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_legacy)

for _name in dir(_legacy):
    if not _name.startswith('__'):
        globals()[_name] = getattr(_legacy, _name)


def stable_accuracy(model, char_index, words, device, bootstrap=500,
                    seed=167300):
    encoded = _legacy.encode_variants(words, char_index)
    raw = _legacy._predict_batches(model, encoded['ids'], device)
    positions = encoded['positions'].long()
    predictions = raw.gather(1, positions.unsqueeze(1)).squeeze(1)
    correct = predictions.eq(encoded['targets']).tolist()
    word_ids = encoded['word_ids'].tolist()
    pos_list = encoded['positions'].tolist()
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
        variance = sum((x - mean) ** 2 for x in samples) / max(
            1, len(samples) - 1)
        se = variance ** 0.5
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
                   if predicate(pos_list[i], lengths[i])]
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
    variants, targets, positions = [], [], []
    for word in selected:
        normalized = _legacy.normalize_word(word) or ' '
        digest = hashlib.sha256(word.encode('utf-8')).hexdigest()
        position = int(digest[:8], 16) % len(normalized)
        ids = [char_index.get(ch, 0) for ch in normalized]
        target = ids[position]
        ids[position] = _legacy.CHAR_MASK
        variants.append(ids)
        targets.append(target)
        positions.append(position)
    width = max(1, max(len(ids) for ids in variants))
    tensor = torch.zeros((len(variants), width), dtype=torch.long)
    for row, ids in enumerate(variants):
        tensor[row, :len(ids)] = torch.tensor(ids, dtype=torch.long)
    raw = _legacy._predict_batches(model, tensor, device)
    pos_tensor = torch.tensor(positions, dtype=torch.long)
    predictions = raw.gather(1, pos_tensor.unsqueeze(1)).squeeze(1)
    target_tensor = torch.tensor(targets, dtype=torch.long)
    correct = int(predictions.eq(target_tensor).sum().item())
    total = len(targets)
    return dict(total_words=total, correct=correct,
                accuracy=(correct / total if total else None))


def selfcheck():
    import torch as _torch
    _torch.manual_seed(0)
    vocab, index = _legacy.build_char_vocab()
    model = _legacy.MaskedCharGRU(len(vocab), emb_dim=4, hidden=8)
    ids, live = _legacy.encode_words(['apple', 'box'], index)
    logits = model(ids)
    encoded = _legacy.encode_variants(['apple', 'box'], index)
    raw = _legacy._predict_batches(model, encoded['ids'], 'cpu')
    demo = stable_accuracy(model, index, ['apple', 'box'], 'cpu',
                           bootstrap=8, seed=0)
    baselines_demo = _legacy.baselines(['apple', 'box'], ['apple'])
    checks = dict(
        forward_shape=bool(logits.shape == (2, 5, len(vocab))),
        live_mask=bool(int((~live).sum().item()) == 8),
        variants_count=bool(len(encoded['variants']) == 8),
        predictions_shape=bool(
            raw.shape == (len(encoded['variants']), encoded['ids'].shape[1])),
        stable_eval_works=bool(demo['accuracy'] is not None),
        baselines_present=bool(
            baselines_demo['unigram']['accuracy'] is not None
            and baselines_demo['context_bigram']['accuracy'] is not None),
    )
    return dict(checks=checks, all_ok=all(checks.values()))


# Wire corrected functions into the legacy module globals so train_arm (defined
# in NEXUS-167R3/stage_l.py) uses them.
_legacy.stable_accuracy = stable_accuracy
_legacy.legacy_single_mask_accuracy = legacy_single_mask_accuracy
_legacy.selfcheck = selfcheck
for _name in dir(_legacy):
    if not _name.startswith('__'):
        globals()[_name] = getattr(_legacy, _name)
