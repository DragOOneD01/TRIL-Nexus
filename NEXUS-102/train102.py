"""NEXUS-102 training: learned candidate reranker over frozen NEXUS-100R1 top-k."""

import math
import os
from pathlib import Path

import torch
from torch.nn import functional as F

from cognition094 import PARENT_SHA, clean, inventory
from corpus091r3 import load, sha, write
from language093 import flatten
from rerank096 import verify_candidate
from rerank102 import (BASE_100R1_SHA, FEATURES, Reranker102, RerankerTranslator102,
                       candidate_rows, feature_vector, group_context, load_base_100r1,
                       score_rows)


VERSION = 'NEXUS-102'
TOP_K = 8
MAX_ROWS_PER_FAMILY = 8
RERANK_EPOCHS = 300
RERANK_LR = 0.01


def _sample_rows(study):
    groups = {}
    for row in study:
        if row.get('speaker', 'user') != 'user':
            continue
        if row.get('frames') is None:
            continue
        groups.setdefault(row['family'], []).append(row)
    selected = []
    for family in sorted(groups):
        rows = groups[family]
        stride = max(1, len(rows) // MAX_ROWS_PER_FAMILY)
        selected.extend(rows[::stride][:MAX_ROWS_PER_FAMILY])
    return selected


def build_training_groups(core, base_store, base_model, study, folder, emit):
    records = inventory()
    groups = []
    rows = _sample_rows(study)
    for row_index, row in enumerate(rows):
        text = row['text']
        speaker = row.get('speaker', 'user')
        candidates, analysis = candidate_rows(base_model, text, speaker, TOP_K)
        valid = [item for item in candidates if item.get('structure_valid')]
        gold = [list(frame) for frame in row['frames']]
        gold_index = next((index for index, item in enumerate(valid)
                           if item['frames'] == gold), None)
        if gold_index is None or len(valid) < 2:
            continue
        context = group_context(valid, analysis, base_model)
        features = []
        for cand_index, item in enumerate(valid):
            verification = verify_candidate(
                core, base_store, records, text, item['frames'],
                folder / 'train-verify' / f'{row_index}-{cand_index}', base_model)
            features.append(feature_vector(item, verification, context))
        groups.append(dict(features=features, gold=gold_index,
                           id=row.get('id'), family=row.get('family')))
    stats = dict(sampled_rows=len(rows), groups=len(groups),
                 candidates=sum(len(group['features']) for group in groups),
                 positive_groups=len(groups))
    emit('RERANK_TRAIN', **stats)
    return groups, stats


def fit_reranker(records, seed):
    if not records:
        raise ValueError('No reranker training groups with gold candidates')
    all_vectors = [vector for group in records for vector in group['features']]
    stacked = torch.tensor(all_vectors, dtype=torch.float32)
    mean = stacked.mean(dim=0)
    std = stacked.std(dim=0).clamp(min=1e-6)
    torch.manual_seed(seed)
    reranker = Reranker102(len(FEATURES))
    optimizer = torch.optim.AdamW(reranker.parameters(), lr=RERANK_LR)
    loss = reranker.net[0].weight.new_zeros(())
    for _ in range(RERANK_EPOCHS):
        optimizer.zero_grad(set_to_none=True)
        loss_sum = reranker.net[0].weight.new_zeros(())
        for group in records:
            x = torch.tensor(group['features'], dtype=torch.float32)
            x = (x - mean) / std
            logits = reranker(x)
            loss_sum = loss_sum + F.cross_entropy(
                logits[None, :], torch.tensor([group['gold']], dtype=torch.long))
        loss = loss_sum / len(records)
        loss.backward()
        optimizer.step()
    return reranker, mean, std, float(loss.detach())


def calibrate(core, base_store, base_model, reranker, mean, std, dev, folder, emit):
    rows = []
    for index, row in enumerate(dev):
        text = row['text']
        speaker = row.get('speaker', 'user')
        scored, analysis = score_rows(core, base_store, base_model, reranker,
                                      mean, std, text, speaker,
                                      folder / f'dev-{index}', inventory())
        selected = max(scored, key=lambda item: item['score']) if scored else None
        selected_frames = ([list(frame) for frame in selected['frames']]
                           if selected else None)
        support = selected['support'] if selected else float('inf')
        if not isinstance(support, (int, float)) or not math.isfinite(float(support)):
            support = float('inf')
        else:
            support = float(support)
        expected = ([list(frame) for frame in row['frames']]
                    if row.get('frames') is not None else None)
        greedy = (analysis.get('greedy') or {})
        raw_frames = [list(frame) for frame in (greedy.get('frames') or [])]
        candidates = [dict(frames=[list(frame) for frame in item['frames']],
                           support=float(item['support'])) for item in scored
                      if item.get('structure_valid')]
        rows.append(dict(id=row.get('id'), family=row.get('family'), text=text,
                         expected=expected, raw=raw_frames, selected=selected_frames,
                         support=support, ambiguous=expected is None,
                         candidates=candidates,
                         score=(selected['score'] if selected else None)))
    finite = sorted({row['support'] for row in rows if math.isfinite(row['support'])})
    abstain = (min(finite) - 1.0) if finite else 1.0
    candidates = sorted({abstain, *finite})

    def evaluate(threshold):
        counts = dict(threshold=threshold, total=len(rows), expected_present=0,
                      ambiguous=0, commits=0, correct_commits=0, false_positives=0,
                      abstentions=0, justified_abstentions=0, unjustified_abstentions=0,
                      selected_correct=0, raw_correct=0, ambiguous_abstained=0,
                      selected_correct_abstention=0, conflict_abstentions=0)
        for row in rows:
            supported_frames = {
                tuple(tuple(frame) for frame in item['frames'])
                for item in row['candidates']
                if math.isfinite(item['support']) and item['support'] <= threshold}
            conflict = len(supported_frames) > 1
            committed = (row['selected'] is not None and math.isfinite(row['support'])
                         and row['support'] <= threshold and not conflict)
            if row['expected'] is None:
                counts['ambiguous'] += 1
                if committed:
                    counts['commits'] += 1
                    counts['false_positives'] += 1
                else:
                    counts['abstentions'] += 1
                    counts['justified_abstentions'] += 1
                    counts['ambiguous_abstained'] += 1
                continue
            counts['expected_present'] += 1
            raw_correct = row['raw'] == row['expected']
            selected_correct = row['selected'] == row['expected']
            counts['raw_correct'] += int(raw_correct)
            counts['selected_correct'] += int(selected_correct)
            if committed:
                counts['commits'] += 1
                if selected_correct:
                    counts['correct_commits'] += 1
                else:
                    counts['false_positives'] += 1
            else:
                counts['abstentions'] += 1
                if math.isfinite(row['support']) and row['support'] <= threshold and conflict:
                    counts['conflict_abstentions'] += 1
                if selected_correct:
                    counts['unjustified_abstentions'] += 1
                    counts['selected_correct_abstention'] += 1
                else:
                    counts['justified_abstentions'] += 1
        counts['utility'] = counts['correct_commits'] - 2 * counts['false_positives']
        counts['precision'] = (counts['correct_commits'] / counts['commits']
                               if counts['commits'] else None)
        counts['recall'] = (counts['correct_commits'] / counts['expected_present']
                            if counts['expected_present'] else None)
        return counts

    curve = [evaluate(threshold) for threshold in candidates]
    clean_committing = [row for row in curve
                        if row['commits'] > 0 and row['false_positives'] == 0]
    if clean_committing:
        best = max(clean_committing, key=lambda row: (
            row['correct_commits'], -row['unjustified_abstentions'], -row['threshold']))
    else:
        committing = [row for row in curve if row['commits'] > 0]
        best = max(committing or curve, key=lambda row: (
            row['utility'], -row['false_positives'], row['correct_commits'],
            -row['unjustified_abstentions'], -row['threshold']))
    threshold = best['threshold']
    summary = dict(threshold=threshold, width=TOP_K, metrics=best,
                   candidates=len(candidates), rows=len(rows),
                   source='development_only_reranker102_conflict_aware')
    public_rows = [{key: value for key, value in row.items() if key != 'candidates'}
                   for row in rows]
    emit('RERANK_CALIBRATION', **summary)
    return clean(dict(available=True, threshold=threshold, width=TOP_K,
                      metrics=best, candidates=len(candidates), rows=public_rows,
                      curve=curve))


def fit(core, folder, prepared, args, emit):
    seal = load(prepared / 'seal.json')['partitions']
    for name in ('study', 'development', 'reverse-development'):
        if sha(prepared / f'{name}.json') != seal[name]['sha256']:
            raise ValueError(f'{name} seal mismatch')
    study = load(prepared / 'study.json')
    dev = load(prepared / 'development.json')
    base_model, base_info = load_base_100r1(core, args.base_fit)
    emit('BASE_100R1', **base_info)
    base_store = getattr(core, 'base_store', None)
    if base_store is None:
        raise ValueError('Core has no base_store for formal verification')
    from data092r1 import legacy_corpus
    from train094 import semantic_metrics
    data = legacy_corpus()
    retained = []
    for key in ('declaration', 'transition', 'composition', 'objective'):
        retained.extend([row for row in data['original'] if row['family'] == key][:4])
    reverse_development = load(prepared / 'reverse-development.json')
    write(folder / 'baseline.json', dict(
        base=base_info,
        metrics=semantic_metrics(base_model, dev, reverse_development, retained)))
    records, stats = build_training_groups(
        core, base_store, base_model, study, folder, emit)
    reranker, mean, std, loss = fit_reranker(records, args.seed)
    emit('RERANK_FIT', groups=stats['groups'], candidates=stats['candidates'],
         loss=loss, epochs=RERANK_EPOCHS, lr=RERANK_LR)
    calibration = calibrate(core, base_store, base_model, reranker, mean, std,
                            dev, folder / 'dev-verify', emit)
    write(folder / 'calibration-0001.json', calibration)
    checkpoint_path = folder / 'step-0001.pt'
    with checkpoint_path.open('xb') as handle:
        torch.save(dict(
            version=VERSION, parent=PARENT_SHA, base=base_info,
            top_k=TOP_K, feature_names=list(FEATURES),
            reranker=reranker.state_dict(), mean=mean, std=std,
            calibration_threshold=calibration['threshold'],
            calibration={key: calibration[key] for key in
                         ('threshold', 'width', 'metrics', 'candidates', 'rows')},
            calibration_width=TOP_K, seed=args.seed,
            device=core.rt.d.type, exam=seal['exam']['sha256'],
            training_pid=os.getpid(), stats=stats, loss=loss,
            epochs=RERANK_EPOCHS, lr=RERANK_LR,
            recipe=dict(base='NEXUS-100R1 factorized top-k parser frozen',
                        top_k=TOP_K, max_rows_per_family=MAX_ROWS_PER_FAMILY,
                        epochs=RERANK_EPOCHS, lr=RERANK_LR,
                        objective='listwise cross-entropy over study top-k candidates',
                        features=list(FEATURES))), handle)
    digest = sha(checkpoint_path)
    with checkpoint_path.with_suffix('.sha256').open('x', encoding='ascii') as handle:
        handle.write(digest + '\n')
    selection = dict(step=1, path=str(checkpoint_path.resolve()), sha256=digest,
                     calibration_threshold=calibration['threshold'],
                     calibration={key: calibration[key] for key in
                                  ('threshold', 'width', 'metrics', 'candidates', 'rows')})
    return dict(status='TRAINED_DIAGNOSTIC', teacher_calls=0, selection=selection,
                base=base_info, reranker_training=stats, reranker_loss=loss,
                calibration=selection['calibration'], exam=seal['exam']['sha256'],
                recipe=dict(base='NEXUS-100R1 factorized top-k parser frozen',
                            top_k=TOP_K, max_rows_per_family=MAX_ROWS_PER_FAMILY,
                            epochs=RERANK_EPOCHS, lr=RERANK_LR,
                            objective='listwise cross-entropy over study top-k candidates',
                            features=list(FEATURES)),
                training_pid=os.getpid())


def restore(path, core, expected=None):
    digest = sha(path)
    receipt = path.with_suffix('.sha256').read_text(encoding='ascii').strip()
    if digest != receipt or (expected is not None and digest != expected):
        raise ValueError(f'Checkpoint integrity mismatch: {path}')
    record = torch.load(path, map_location='cpu', weights_only=True)
    if record.get('version') != VERSION or record.get('parent') != PARENT_SHA:
        raise ValueError('Unexpected NEXUS-102 checkpoint ancestry')
    base = record['base']
    if base.get('sha256') != BASE_100R1_SHA:
        raise ValueError('Base NEXUS-100R1 checkpoint differs')
    base_path = Path(base['path'])
    if sha(base_path) != BASE_100R1_SHA:
        raise ValueError('Base NEXUS-100R1 checkpoint file differs')
    from train100r1 import restore as restore_base
    base_model, _ = restore_base(base_path, core, BASE_100R1_SHA)
    base_model.eval()
    base_model.requires_grad_(False)
    reranker = Reranker102(len(record['feature_names']))
    reranker.load_state_dict(record['reranker'])
    mean = record['mean'].clone().float()
    std = record['std'].clone().float()
    wrapper = RerankerTranslator102(
        base_model, core, reranker, mean, std, record['top_k'],
        record.get('calibration_threshold'), Path(path).parent / 'verify')
    wrapper.calibration = record.get('calibration')
    wrapper.calibration_width = record.get('calibration_width', TOP_K)
    return wrapper, record
