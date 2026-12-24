"""NEXUS-094R1 balanced batched continuation with raw development selection."""

from collections import Counter
import math
import os
import random

import torch

from cognition094 import CALIBRATION_WIDTH, PARENT, PARENT_SHA, clean
from corpus091r3 import load, sha, write
from data092r1 import legacy_corpus
from fit091r3 import fingerprint, grads, memory_peak
from language093 import flatten, tokens
from language094 import Translator094
from language094r1 import expanded, supervised_batch
from study091r4 import rng, set_rng
from train092 import base_loss
from train094 import parent, protected_copy, semantic_metrics


VERSION = 'NEXUS-094R1'
STEPS = (128, 256, 512, 1024, 2048)
STUDY_BATCH = 8
REPLAY_BATCH = 2
LR = 3e-4
WARMUP = 64


def restore(path, core, expected=None):
    digest = sha(path)
    receipt = path.with_suffix('.sha256').read_text(encoding='ascii').strip()
    if digest != receipt or (expected is not None and digest != expected):
        raise ValueError(f'Checkpoint integrity mismatch: {path}')
    record = torch.load(path, map_location='cpu', weights_only=True)
    if record.get('version') != VERSION or record.get('parent') != PARENT_SHA:
        raise ValueError('Unexpected NEXUS-094R1 checkpoint ancestry')
    model = Translator094(record['vocabulary'], core.engine.academy).to(core.rt.d)
    model.load_state_dict(record['weights'], strict=True)
    model.calibration_threshold = record.get('calibration_threshold')
    model.calibration = record.get('calibration')
    model.calibration_width = record.get('calibration_width', CALIBRATION_WIDTH)
    return model, record


def balanced_row(groups, family_names, seed, family, counts):
    """Deterministic shuffled-cycle sampling, one full pass per family cycle."""
    rows = groups[family]
    family_index = family_names.index(family)
    occurrence = int(counts[family])
    cycle, offset = divmod(occurrence, len(rows))
    order = list(range(len(rows)))
    random.Random(seed + 1000003 * (family_index + 1) + 7919 * cycle).shuffle(order)
    return rows[order[offset]]


def calibrate(model, dev):
    """Development-only threshold with zero-false-positive preference.

    The threshold is applied to the minimum bidirectional teacher-forced NLL
    among valid greedy/beam candidates.  It decides whether Contact094 commits
    the selected frame sequence; it never blocks Frontier access.  If no
    committing threshold has zero development false positives, the policy
    abstains everywhere rather than committing a known false positive.
    """
    if not hasattr(model, 'analyze'):
        return dict(available=False, threshold=None, width=CALIBRATION_WIDTH,
                    metrics=None, candidates=0, rows=[], curve=[])
    model.eval()
    rows = []
    for row in dev:
        analysis = model.analyze(row['text'], speaker=row.get('speaker', 'user'),
                                 width=CALIBRATION_WIDTH)
        selected = analysis.get('selected')
        selected_frames = ([list(frame) for frame in selected['frames']]
                           if selected and selected.get('frames') else None)
        support = selected.get('support') if selected else float('inf')
        if not isinstance(support, (int, float)) or not math.isfinite(float(support)):
            support = float('inf')
        else:
            support = float(support)
        expected = ([list(frame) for frame in row['frames']]
                    if row.get('frames') is not None else None)
        raw_frames = [list(frame) for frame in (analysis['greedy'].get('frames') or [])]
        rows.append(dict(id=row.get('id'), family=row.get('family'), text=row['text'],
                         expected=expected, raw=raw_frames, selected=selected_frames,
                         support=support, ambiguous=expected is None))

    finite = sorted({row['support'] for row in rows if math.isfinite(row['support'])})
    candidates = sorted({-1.0, 0.0, *finite})

    def evaluate(threshold):
        counts = dict(threshold=threshold, total=len(rows), expected_present=0, ambiguous=0,
                      commits=0, correct_commits=0, false_positives=0, abstentions=0,
                      justified_abstentions=0, unjustified_abstentions=0,
                      selected_correct=0, raw_correct=0, ambiguous_abstained=0,
                      selected_correct_abstention=0)
        for row in rows:
            committed = (row['selected'] is not None and math.isfinite(row['support'])
                         and row['support'] <= threshold)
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
        best = evaluate(-1.0)
    threshold = best['threshold']
    summary = dict(threshold=threshold, width=CALIBRATION_WIDTH, metrics=best,
                   candidates=len(candidates), rows=len(rows),
                   source='development_only_zero_false_positive_preferred')
    model.calibration_threshold = threshold
    model.calibration = summary
    return clean(dict(available=True, threshold=threshold, width=CALIBRATION_WIDTH,
                      metrics=best, candidates=len(candidates), rows=rows, curve=curve))


def fit(core, folder, prepared, args, emit):
    seal = load(prepared / 'seal.json')['partitions']
    for name in ('study', 'development', 'reverse-development'):
        if sha(prepared / f'{name}.json') != seal[name]['sha256']:
            raise ValueError(f'{name} seal mismatch')
    study = load(prepared / 'study.json')
    dev = load(prepared / 'development.json')
    data = legacy_corpus()
    replay = [*data['original'], *data['mechanical']]
    retained = []
    for key in ('declaration', 'transition', 'composition', 'objective'):
        retained.extend([row for row in data['original'] if row['family'] == key][:4])
    reverse_development = load(prepared / 'reverse-development.json')
    old = parent(core)
    torch.manual_seed(args.seed)
    if core.rt.d.type == 'cuda':
        torch.cuda.reset_peak_memory_stats(core.rt.d)
    start = 0
    count = Counter()
    curves = []
    selection = None
    best = None
    if args.resume:
        model, previous = restore(args.resume, core)
        if (previous['seal'], previous['seed'], previous['device']) != (seal, args.seed, core.rt.d.type):
            raise ValueError('Resume configuration differs')
        start = previous['step']
        if args.updates <= start:
            raise ValueError('Resume budget must extend the saved step')
        count = Counter(previous['counts'])
        curves = previous['curves']
        best = tuple(previous['rank']) if previous.get('rank') is not None else None
        selection = previous.get('prior_selection')
        if previous.get('preferred'):
            selection = dict(path=str(args.resume), sha256=sha(args.resume), step=start,
                             calibration_threshold=previous.get('calibration_threshold'),
                             calibration=previous.get('calibration'))
    else:
        model = expanded(old, study)
    original = fingerprint(model)
    optimizer = torch.optim.AdamW(model.parameters(), lr=LR)
    if args.resume:
        optimizer.load_state_dict(previous['optimizer'])
        set_rng(previous['rng'], core.rt.d)
    write(folder / 'baseline.json', dict(
        parent=semantic_metrics(old, dev, reverse_development, retained),
        initialized=semantic_metrics(model, dev, reverse_development, retained)))
    del old
    torch.use_deterministic_algorithms(True)
    groups = {}
    for row in study:
        groups.setdefault(row['family'], []).append(row)
    family_names = sorted(groups)
    cache = {}
    replay_cache = {}
    reverse_context = model.context(None)
    changed_at = None
    stagnant = previous['stagnant'] if args.resume else 0
    best_progress = max((point['progress'] for point in curves), default=0)
    stop = 'budget'
    for step in range(start + 1, args.updates + 1):
        model.train()
        selected_rows = []
        for slot in range(STUDY_BATCH):
            global_index = (step - 1) * STUDY_BATCH + slot
            family = family_names[global_index % len(family_names)]
            row = balanced_row(groups, family_names, args.seed, family, count)
            count[family] += 1
            selected_rows.append(row)
        examples = []
        for row in selected_rows:
            raw = row['text']
            if row['speaker'] == 'tril':
                raw = 'TRIL: ' + raw
            x, y = tokens(raw), flatten(row['frames'])
            if raw not in cache:
                cache[raw] = model.context(raw).detach().cpu()
            examples.append(dict(source=x, target=y, direction='@fwd',
                                 context=cache[raw].to(model.device)))
            examples.append(dict(source=y, target=tokens(row['text']), direction='@rev',
                                 context=reverse_context))
        chooser = random.Random(args.seed + 555001 * step + 17)
        mixed = [chooser.choice(replay) for _ in range(REPLAY_BATCH)]
        optimizer.zero_grad(set_to_none=True)
        losses = supervised_batch(model, examples)
        forward = losses[0::2].mean()
        reverse = losses[1::2].mean()
        keep, receipt = base_loss(model, mixed, replay_cache)
        loss = 0.35 * forward + 0.35 * reverse + 0.30 * keep
        if not torch.isfinite(loss):
            raise RuntimeError(f'Nonfinite supervised loss at update {step}')
        loss.backward()
        norm = torch.nn.utils.clip_grad_norm_(model.parameters(), 1.)
        lr = LR * min(1.0, step / WARMUP) if WARMUP > 0 else LR
        for group in optimizer.param_groups:
            group['lr'] = lr
        optimizer.step()
        for row in mixed:
            count['replay.' + row['family']] += 1
        count['target_tokens'] += sum(
            len(flatten(row['frames'])) + len(tokens(row['text'])) + 2
            for row in selected_rows) + receipt['target_tokens']
        if step == 1 or step % 32 == 0:
            emit('TRAIN', step=step, forward=float(forward.detach()),
                 reverse=float(reverse.detach()), replay=float(keep.detach()),
                 gradient=float(norm), learning_rate=float(lr), groups=grads(model),
                 examples=dict(count))
        if step not in STEPS:
            continue
        details = semantic_metrics(model, dev, reverse_development, retained)
        calibration = calibrate(model, dev)
        calibration_summary = {key: calibration[key] for key in
                               ('threshold', 'width', 'metrics', 'candidates', 'rows')}
        write(folder / f'calibration-{step:04}.json', calibration)
        utility = (calibration_summary['metrics']['correct_commits']
                   - 2 * calibration_summary['metrics']['false_positives'])
        rank = (details['forward'] + details['reverse'] + details['replay_exact'],
                details['forward'], details['reverse'], details['replay_exact'],
                utility, -calibration_summary['metrics']['false_positives'])
        progress = details['forward'] + details['reverse']
        if progress > best_progress:
            best_progress, stagnant = progress, 0
        else:
            stagnant += 1
        preferred = best is None or rank > best
        if preferred:
            best = rank
        if changed_at is None and fingerprint(model) != original:
            changed_at = step
        curves.append(dict(step=step, progress=progress, metrics=details,
                           calibration=calibration_summary,
                           updates_observed=changed_at is not None))
        checkpoint_path = folder / f'step-{step:04}.pt'
        with checkpoint_path.open('xb') as handle:
            torch.save(dict(
                version=VERSION, parent=PARENT_SHA, vocabulary=model.vocab,
                weights=model.state_dict(), optimizer=optimizer.state_dict(),
                rng=rng(core.rt.d), step=step, seed=args.seed, device=core.rt.d.type,
                seal=seal, counts=dict(count), curves=curves, rank=list(best),
                preferred=preferred, prior_selection=selection, stagnant=stagnant,
                calibration_threshold=model.calibration_threshold,
                calibration=model.calibration, calibration_width=CALIBRATION_WIDTH,
                recipe=dict(study_batch=STUDY_BATCH, replay_batch=REPLAY_BATCH,
                            lr=LR, warmup=WARMUP,
                            loss='0.35 forward + 0.35 reverse + 0.30 replay',
                            selection='raw development forward+reverse+replay')), handle)
        digest = sha(checkpoint_path)
        with checkpoint_path.with_suffix('.sha256').open('x', encoding='ascii') as handle:
            handle.write(digest + '\n')
        if preferred:
            selection = dict(step=step, path=str(checkpoint_path.resolve()), sha256=digest,
                             calibration_threshold=model.calibration_threshold,
                             calibration=calibration_summary)
        emit('DEVELOPMENT', step=step, profile=details, calibration=calibration_summary,
             preferred=preferred)
        if step >= 512 and stagnant >= 3:
            stop = 'no_forward_or_reverse_development_gain_at_three_milestones'
            emit('STOP', step=step, reason=stop)
            break
    if not core.unchanged():
        raise ValueError('Frozen historical cognition changed')
    return dict(status='TRAINED_DIAGNOSTIC', teacher_calls=0, steps=step, stop=stop,
                selection=selection, exposure=dict(count), curves=curves,
                first_verified_update=changed_at, exam=seal['exam']['sha256'],
                recipe=dict(study_batch=STUDY_BATCH, replay_batch=REPLAY_BATCH,
                            lr=LR, warmup=WARMUP,
                            loss='0.35 forward + 0.35 reverse + 0.30 replay',
                            selection='raw development forward+reverse+replay'),
                training_pid=os.getpid(), peak_process_bytes=memory_peak(),
                peak_cuda_bytes=(torch.cuda.max_memory_allocated(core.rt.d)
                                 if core.rt.d.type == 'cuda' else None))
