"""NEXUS-100 training for the factorized top-k parser.

The model learns a canonical frame skeleton, a separate topic head for
@identity/@skills/@limits/@turn, and pointer slots for literal arguments.  It is
trained locally from scratch on the NEXUS-099 offline study corpus while the
reverse realization path is kept and trained on the same data.  Development
selects checkpoints and calibrates a conflict-aware commit threshold.
"""

from collections import Counter
import math
import os
import random

import torch

from cognition094 import PARENT_SHA, clean
from corpus091r3 import load, sha, write
from data092r1 import legacy_corpus
from fit091r3 import fingerprint, grads, memory_peak
from language093 import flatten, tokens
from language094r1 import supervised_batch
from learner091r2 import stream as old_stream
from lessons094 import study as authored_study
from models095 import build_vocabulary, sequence_nll_net
from models100 import (TOP_K, Translator100, decompose_target, generate_candidates,
                       parser_batch_loss100)
from study091r4 import rng, set_rng
from train094 import parent, semantic_metrics as base_semantic_metrics
from train094r1 import balanced_row


VERSION = 'NEXUS-100'
STEPS = (128, 256, 512, 1024, 2048, 4096)
STUDY_BATCH = 8
REPLAY_BATCH = 2
LR = 3e-4
WARMUP = 64


def build_templates(study, replay):
    """Canonical parser skeletons from user rows, single-frame responses, replay."""
    templates = {}

    def add(target):
        skeleton, _, _ = decompose_target(target)
        templates.setdefault(skeleton, len(templates))

    for row in study:
        frames = row.get('frames') or []
        if not frames:
            continue
        speaker = row.get('speaker', 'user')
        if speaker == 'user' or (speaker == 'tril' and len(frames) == 1):
            add(flatten(frames))
    for row in authored_study():
        if row.get('speaker') == 'tril' and row.get('frames'):
            add(flatten(row['frames']))
    for row in replay:
        add(old_stream(row['operations']))
    return [list(key) for key in templates]


def make_model(core, old, study, replay, seed, top_k=TOP_K):
    vocabulary = build_vocabulary(old, study)
    templates = build_templates(study, replay)
    torch.manual_seed(seed)
    model = Translator100(vocabulary, old.academy, templates, top_k=top_k).to(core.rt.d)
    model.calibration_width = int(top_k)
    return model, templates


def restore(path, core, expected=None):
    digest = sha(path)
    receipt = path.with_suffix('.sha256').read_text(encoding='ascii').strip()
    if digest != receipt or (expected is not None and digest != expected):
        raise ValueError(f'Checkpoint integrity mismatch: {path}')
    record = torch.load(path, map_location='cpu', weights_only=True)
    if record.get('version') != VERSION or record.get('parent') != PARENT_SHA:
        raise ValueError('Unexpected NEXUS-100 checkpoint ancestry')
    model = Translator100(record['vocabulary'], core.engine.academy,
                          record['templates'], top_k=record.get('top_k', TOP_K))
    model = model.to(core.rt.d)
    model.load_state_dict(record['weights'], strict=True)
    model.top_k = int(record.get('top_k', TOP_K))
    model.calibration_threshold = record.get('calibration_threshold')
    model.calibration = record.get('calibration')
    model.calibration_width = model.top_k
    return model, record


def _reverse_replay_loss(model, examples):
    losses = [sequence_nll_net(model, item['source'], item['target'], '@rev',
                               item['context'], model.net) for item in examples]
    return torch.stack(losses).mean()


def semantic_metrics(model, dev, reverse_development, replay):
    """Raw greedy, top-k oracle coverage, reverse probes and legacy replay."""
    model.eval()
    score = {}
    oracle = {str(k): 0 for k in (1, 4, 8, 12, 16)}
    oracle_support = {str(k): 0 for k in (4, 8, 12, 16)}
    total = 0
    for row in dev:
        if row.get('frames') is None:
            continue
        total += 1
        analysis = model.analyze(row['text'], speaker=row.get('speaker', 'user'))
        raw = [list(frame) for frame in (analysis['greedy'].get('frames') or [])]
        gold = [list(frame) for frame in row['frames']]
        seen = score.setdefault(row['family'], [0, 0])
        seen[0] += int(raw == gold)
        seen[1] += 1
        candidates = [item for item in analysis['candidates'] if item['structure_valid']]
        for k in (1, 4, 8, 12, 16):
            if any(item['frames'] == gold for item in candidates[:k]):
                oracle[str(k)] += 1
        ordered = sorted(candidates, key=lambda item: item['support'])
        for k in (4, 8, 12, 16):
            if any(item['frames'] == gold for item in ordered[:k]):
                oracle_support[str(k)] += 1
    reverse = []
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
                reverse_total=len(reverse), reverse_probes=reverse,
                replay_exact=retained, replay_total=len(replay),
                topk_total=total, oracle_at_k=oracle,
                oracle_at_k_support=oracle_support)


def calibrate_topk(model, dev, width=None):
    """Development-only conflict-aware threshold over the ranked top-k set."""
    width = int(width or getattr(model, 'top_k', TOP_K))
    model.eval()
    rows = []
    for row in dev:
        text = row['text']
        speaker = row.get('speaker', 'user')
        analysis = model.analyze(text, speaker=speaker)
        candidates = []
        for item in analysis['candidates']:
            if not item['structure_valid']:
                continue
            candidates.append(dict(frames=[list(frame) for frame in item['frames']],
                                   support=item['support']))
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
        ordered = sorted(candidates, key=lambda item: item['support'])
        row_oracle = {}
        row_oracle_support = {}
        for k in (1, 4, 8, 12, 16):
            row_oracle[str(k)] = bool(expected is not None and any(
                item['frames'] == expected for item in candidates[:k]))
        for k in (4, 8, 12, 16):
            row_oracle_support[str(k)] = bool(expected is not None and any(
                item['frames'] == expected for item in ordered[:k]))
        rows.append(dict(id=row.get('id'), family=row.get('family'), text=text,
                         expected=expected, raw=raw_frames, selected=selected_frames,
                         support=support, ambiguous=expected is None,
                         candidates=candidates, oracle=row_oracle,
                         oracle_support=row_oracle_support))
    finite = sorted({row['support'] for row in rows if math.isfinite(row['support'])})
    candidates = sorted({-1.0, 0.0, *finite})

    def evaluate(threshold):
        counts = dict(threshold=threshold, total=len(rows), expected_present=0,
                      ambiguous=0, commits=0, correct_commits=0, false_positives=0,
                      abstentions=0, justified_abstentions=0, unjustified_abstentions=0,
                      selected_correct=0, raw_correct=0, ambiguous_abstained=0,
                      selected_correct_abstention=0, conflict_abstentions=0,
                      oracle_at_1=0, oracle_at_4=0, oracle_at_8=0, oracle_at_12=0,
                      oracle_at_16=0, oracle_at_4_support=0, oracle_at_8_support=0,
                      oracle_at_12_support=0, oracle_at_16_support=0)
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
            for k in (1, 4, 8, 12, 16):
                counts[f'oracle_at_{k}'] += int(bool(row['oracle'][str(k)]))
            for k in (4, 8, 12, 16):
                counts[f'oracle_at_{k}_support'] += int(bool(row['oracle_support'][str(k)]))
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
    summary = dict(threshold=threshold, width=width, metrics=best,
                   candidates=len(candidates), rows=len(rows),
                   source='development_only_conflict_aware_topk')
    model.calibration_threshold = threshold
    model.calibration = summary
    public_rows = [{key: value for key, value in row.items() if key != 'candidates'}
                   for row in rows]
    return clean(dict(available=True, threshold=threshold, width=width,
                      metrics=best, candidates=len(candidates), rows=public_rows,
                      curve=curve))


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
    top_k = int(getattr(args, 'top_k', TOP_K))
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
        if (previous['seal'], previous['seed'], previous['device'],
                int(previous.get('top_k', TOP_K))) != (
                seal, args.seed, core.rt.d.type, top_k):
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
        model = make_model(core, old, study, replay, args.seed, top_k)
    original = fingerprint(model)
    optimizer = torch.optim.AdamW(model.parameters(), lr=LR)
    if args.resume:
        optimizer.load_state_dict(previous['optimizer'])
        set_rng(previous['rng'], core.rt.d)
    write(folder / 'baseline.json', dict(
        parent=base_semantic_metrics(old, dev, reverse_development, retained),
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
        parser_examples = []
        reverse_examples = []
        for row in selected_rows:
            raw = row['text']
            if row['speaker'] == 'tril':
                raw = 'TRIL: ' + raw
            x, y = tokens(raw), flatten(row['frames'])
            if raw not in cache:
                cache[raw] = model.context(raw).detach().cpu()
            context = cache[raw].to(model.device)
            skeleton, _, _ = decompose_target(y)
            if skeleton in model.template_ids:
                parser_examples.append(dict(source=x, target=y, context=context))
            reverse_examples.append(dict(source=y, target=tokens(row['text']),
                                         direction='@rev', context=reverse_context))
        chooser = random.Random(args.seed + 555001 * step + 17)
        mixed = [chooser.choice(replay) for _ in range(REPLAY_BATCH)]
        replay_parser_examples = []
        replay_reverse_examples = []
        for row in mixed:
            if row['id'] not in replay_cache:
                replay_cache[row['id']] = model.context(row['text']).detach().cpu()
            replay_context = replay_cache[row['id']].to(model.device)
            formal = old_stream(row['operations'])
            replay_parser_examples.append(
                dict(source=tokens(row['text']), target=formal, context=replay_context))
            replay_reverse_examples.append(
                dict(source=formal, target=tokens(row['text']), direction='@rev',
                     context=reverse_context))
        optimizer.zero_grad(set_to_none=True)
        if parser_examples:
            forward = parser_batch_loss100(model, parser_examples)
        else:
            forward = model.net.word.weight.new_zeros(())
        parser_replay = parser_batch_loss100(model, replay_parser_examples)
        reverse = supervised_batch(model, reverse_examples).mean()
        keep = _reverse_replay_loss(model, replay_reverse_examples)
        loss = 0.35 * forward + 0.10 * parser_replay + 0.30 * reverse + 0.25 * keep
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
            for row in selected_rows) + sum(
            len(tokens(row['text'])) + len(old_stream(row['operations'])) + 2
            for row in mixed)
        if step == 1 or step % 32 == 0:
            emit('TRAIN', step=step, forward=float(forward.detach()),
                 reverse=float(reverse.detach()), replay=float(keep.detach()),
                 parser_replay=float(parser_replay.detach()),
                 gradient=float(norm), learning_rate=float(lr), groups=grads(model),
                 examples=dict(count))
        if step not in STEPS:
            continue
        details = semantic_metrics(model, dev, reverse_development, retained)
        calibration = calibrate_topk(model, dev, top_k)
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
                version=VERSION, parent=PARENT_SHA, arm='factorial-topk',
                vocabulary=model.vocab, templates=model.templates,
                weights=model.state_dict(), optimizer=optimizer.state_dict(),
                rng=rng(core.rt.d), step=step, seed=args.seed, device=core.rt.d.type,
                seal=seal, counts=dict(count), curves=curves, rank=list(best),
                preferred=preferred, prior_selection=selection, stagnant=stagnant,
                calibration_threshold=model.calibration_threshold,
                calibration=model.calibration, calibration_width=model.top_k,
                top_k=model.top_k,
                recipe=dict(arm='factorial-topk', study_batch=STUDY_BATCH,
                            replay_batch=REPLAY_BATCH, lr=LR, warmup=WARMUP,
                            templates='user rows + single-frame responses + legacy replay',
                            parser='canonical skeleton + topic head + slot pointers',
                            corpus='NEXUS-099 offline paraphrase corpus',
                            top_k=model.top_k)), handle)
        digest = sha(checkpoint_path)
        with checkpoint_path.with_suffix('.sha256').open('x', encoding='ascii') as handle:
            handle.write(digest + '\n')
        if preferred:
            selection = dict(step=step, path=str(checkpoint_path.resolve()), sha256=digest,
                             calibration_threshold=model.calibration_threshold,
                             calibration=calibration_summary)
        emit('DEVELOPMENT', step=step, profile=details,
             calibration=calibration_summary, preferred=preferred, top_k=model.top_k)
        if step >= 512 and stagnant >= 3:
            stop = 'no_forward_or_reverse_development_gain_at_three_milestones'
            emit('STOP', step=step, reason=stop)
            break
    if not core.unchanged():
        raise ValueError('Frozen historical cognition changed')
    return dict(status='TRAINED_DIAGNOSTIC', teacher_calls=0, arm='factorial-topk',
                steps=step, stop=stop, selection=selection, exposure=dict(count),
                curves=curves, first_verified_update=changed_at,
                exam=seal['exam']['sha256'], top_k=top_k,
                recipe=dict(arm='factorial-topk', study_batch=STUDY_BATCH,
                            replay_batch=REPLAY_BATCH, lr=LR, warmup=WARMUP,
                            templates='user rows + single-frame responses + legacy replay',
                            parser='canonical skeleton + topic head + slot pointers',
                            corpus='NEXUS-099 offline paraphrase corpus', top_k=top_k),
                training_pid=os.getpid(), peak_process_bytes=memory_peak(),
                peak_cuda_bytes=(torch.cuda.max_memory_allocated(core.rt.d)
                                 if core.rt.d.type == 'cuda' else None))
