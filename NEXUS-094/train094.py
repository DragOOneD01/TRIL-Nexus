"""Bounded NEXUS-094 continuation with development-only calibration selection."""

from collections import Counter
import math
import os
import random

import torch

from cognition094 import CALIBRATION_WIDTH, PARENT, PARENT_SHA, clean
from corpus091r3 import load, sha, write
from data092r1 import legacy_corpus
from fit091r3 import fingerprint, grads, memory_peak
from language093 import Translator as Translator093
from language093 import flatten, literal, supervised, tokens
from language094 import Translator094, expanded
from learner091r2 import stream
from study091r4 import rng, set_rng
from train092 import base_loss


VERSION = 'NEXUS-094'
STEPS = (128, 256, 512, 1024, 2048)
PARENT_ANCESTOR = 'fa0df89d071ec7368875085691337ce4bf6e44868dd56f4a7b122b75176306c9'


def parent(core):
    """Load the owner-selected NEXUS-093 step 2048 checkpoint with integrity checks."""
    receipt = PARENT.with_suffix('.sha256').read_text(encoding='ascii').strip()
    digest = sha(PARENT)
    if digest != PARENT_SHA or digest != receipt:
        raise ValueError(f'Protected NEXUS-093 parent checkpoint differs: {PARENT}')
    record = torch.load(PARENT, map_location='cpu', weights_only=True)
    if (record.get('version'), record.get('parent'), record.get('step')) != (
            'NEXUS-093', PARENT_ANCESTOR, 2048):
        raise ValueError('Unexpected NEXUS-093 parent ancestry or step')
    model = Translator093(record['vocabulary'], core.engine.academy).to(core.rt.d)
    model.load_state_dict(record['weights'], strict=True)
    return model.eval()


def restore(path, core, expected=None):
    digest = sha(path)
    receipt = path.with_suffix('.sha256').read_text(encoding='ascii').strip()
    if digest != receipt or (expected is not None and digest != expected):
        raise ValueError(f'Checkpoint integrity mismatch: {path}')
    record = torch.load(path, map_location='cpu', weights_only=True)
    if record.get('version') != VERSION or record.get('parent') != PARENT_SHA:
        raise ValueError('Unexpected NEXUS-094 checkpoint ancestry')
    model = Translator094(record['vocabulary'], core.engine.academy).to(core.rt.d)
    model.load_state_dict(record['weights'], strict=True)
    model.calibration_threshold = record.get('calibration_threshold')
    model.calibration = record.get('calibration')
    model.calibration_width = record.get('calibration_width', CALIBRATION_WIDTH)
    return model, record


def protected_copy(rows):
    return {word for row in rows for word in stream(row['operations']) if literal(word)}


def semantic_metrics(model, dev, reverse_development, replay):
    """Raw greedy development metrics, full-sequence reverse probes and replay."""
    model.eval()
    score = {}
    reverse = []
    for row in dev:
        if row.get('frames') is None:
            continue
        prediction = model.hypotheses(row['text'])['frames']
        seen = score.setdefault(row['family'], [0, 0])
        seen[0] += int(prediction == row['frames'])
        seen[1] += 1
    realize = getattr(model, 'realize_sequence', None) or model.realize_frames
    for row in reverse_development:
        text = realize(row['frames'])
        reconstructed = model.hypotheses(text, speaker='tril')['frames'] if text else []
        reverse.append(dict(text=text, target=row['frames'],
                            correct=reconstructed == row['frames']))
    retained = sum(model.hypotheses(row['text'])['inventory'] == row['operations']
                   for row in replay)
    return dict(by_family=score,
                forward=sum(values[0] for values in score.values()),
                reverse=sum(int(row['correct']) for row in reverse),
                reverse_total=len(reverse),
                reverse_probes=reverse,
                replay_exact=retained, replay_total=len(replay))


def calibrate(model, dev):
    """Select the translator's own bidirectional support threshold on development only.

    The threshold is applied to the minimum bidirectional teacher-forced NLL
    among valid greedy/beam candidates.  It decides whether Contact094 commits
    the selected frame sequence; it never blocks Frontier access.  Ambiguous
    development rows have no gold frames and count as abstention targets.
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
    committing = [row for row in curve if row['commits'] > 0]
    clean_committing = [row for row in committing if row['false_positives'] == 0]
    if clean_committing:
        # Prefer the development threshold that actually commits evidence with no
        # false positives; among those, commit as many correct readings as possible.
        best = max(clean_committing, key=lambda row: (
            row['correct_commits'], -row['unjustified_abstentions'], -row['threshold']))
    else:
        # No clean committing threshold exists on development.  Keep the least
        # harmful committing policy, or abstain everywhere if nothing commits.
        best = max(committing or curve, key=lambda row: (
            row['utility'], -row['false_positives'], row['correct_commits'],
            -row['unjustified_abstentions'], -row['threshold']))
    threshold = best['threshold']
    summary = dict(threshold=threshold, width=CALIBRATION_WIDTH, metrics=best,
                   candidates=len(candidates), rows=len(rows), source='development_only')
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
        best = tuple(previous['rank'])
        selection = previous.get('prior_selection')
        if previous.get('preferred'):
            selection = dict(path=str(args.resume), sha256=sha(args.resume), step=start,
                             calibration_threshold=previous.get('calibration_threshold'),
                             calibration=previous.get('calibration'))
    else:
        model = expanded(old, study, protected_copy(replay))
    original = fingerprint(model)
    # Expanding vocabulary changes embedding/output tensor sizes, so Adam moments start fresh.
    optimizer = torch.optim.AdamW(model.parameters(), lr=7e-4)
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
    changed_at = None
    stagnant = previous['stagnant'] if args.resume else 0
    best_progress = max((point['progress'] for point in curves), default=0)
    stop = 'budget'
    for step in range(start + 1, args.updates + 1):
        model.train()
        chooser = random.Random(args.seed + step)
        family = family_names[step % len(family_names)]
        row = chooser.choice(groups[family])
        raw = row['text']
        if row['speaker'] == 'tril':
            raw = 'TRIL: ' + raw
        x, y = tokens(raw), flatten(row['frames'])
        optimizer.zero_grad(set_to_none=True)
        if raw not in cache:
            cache[raw] = model.context(raw).detach().cpu()
        forward = supervised(model, x, y, '@fwd', cache[raw].to(model.device))
        reverse = supervised(model, y, tokens(row['text']), '@rev', model.context(None))
        mixed = chooser.choice(replay)
        keep, receipt = base_loss(model, [mixed], {})
        loss = .40 * forward + .30 * reverse + .30 * keep
        if not torch.isfinite(loss):
            raise RuntimeError(f'Nonfinite supervised loss at update {step}')
        loss.backward()
        norm = torch.nn.utils.clip_grad_norm_(model.parameters(), 1.)
        optimizer.step()
        count[family] += 1
        count['replay.' + mixed['family']] += 1
        count['target_tokens'] += len(y) + len(tokens(row['text'])) + 2 + receipt['target_tokens']
        if step == 1 or step % 32 == 0:
            emit('TRAIN', step=step, forward=float(forward.detach()),
                 reverse=float(reverse.detach()), replay=float(keep.detach()),
                 gradient=float(norm), groups=grads(model), examples=dict(count))
        if step not in STEPS:
            continue
        details = semantic_metrics(model, dev, reverse_development, retained)
        calibration = calibrate(model, dev)
        calibration_summary = {key: calibration[key] for key in
                               ('threshold', 'width', 'metrics', 'candidates', 'rows')}
        write(folder / f'calibration-{step:04}.json', calibration)
        clean = (calibration_summary['metrics']['false_positives'] == 0
                 and calibration_summary['metrics']['correct_commits'] > 0)
        rank = (int(clean),
                details['forward'] + details['reverse'] + details['replay_exact']
                + calibration_summary['metrics']['correct_commits']
                - 2 * calibration_summary['metrics']['false_positives'],
                details['forward'], details['reverse'],
                calibration_summary['metrics']['correct_commits'],
                -calibration_summary['metrics']['false_positives'])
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
                calibration=model.calibration, calibration_width=CALIBRATION_WIDTH), handle)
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
                training_pid=os.getpid(), peak_process_bytes=memory_peak(),
                peak_cuda_bytes=(torch.cuda.max_memory_allocated(core.rt.d)
                                 if core.rt.d.type == 'cuda' else None))
