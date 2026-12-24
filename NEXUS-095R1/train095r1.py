"""NEXUS-095R1 matched translator-arm training with safe replay OOV handling."""

from collections import Counter
import math
import os
import random

import torch

from cognition094 import CALIBRATION_WIDTH, PARENT, PARENT_SHA, clean
from corpus091r3 import load, sha, write
from data092r1 import legacy_corpus
from fit091r3 import fingerprint, grads, memory_peak
from language093 import flatten, literal, read_frames, tokens
from language094r1 import supervised_batch
from learner091r2 import stream as old_stream
from models095 import (TranslatorA, TranslatorB, TranslatorC, build_vocabulary,
                       parser_batch_loss, sequence_nll_net, supervised_batch_net)
from study091r4 import rng, set_rng
from train094 import parent, protected_copy, semantic_metrics
from train094r1 import balanced_row, calibrate


VERSION = 'NEXUS-095R1'
ARMS = ('A', 'B', 'C')
STEPS = (128, 256, 512, 1024, 2048)
STUDY_BATCH = 8
REPLAY_BATCH = 2
LR = 3e-4
WARMUP = 64


def build_templates(study, replay):
    templates = {}
    def add(target):
        key = tuple('@slot' if literal(word) else word for word in target)
        templates.setdefault(key, len(templates))
    for row in study:
        add(flatten(row['frames']))
    for row in replay:
        add(old_stream(row['operations']))
    return [list(key) for key in templates]


def make_model(core, old, study, replay, arm, seed):
    vocabulary = build_vocabulary(old, study)
    if arm == 'A':
        return TranslatorA.from_parent(old, vocabulary, core.rt.d), None
    torch.manual_seed(seed)
    if arm == 'B':
        return TranslatorB(vocabulary, old.academy).to(core.rt.d), None
    if arm == 'C':
        templates = build_templates(study, replay)
        return TranslatorC(vocabulary, old.academy, templates).to(core.rt.d), templates
    raise ValueError(f'Unknown arm: {arm}')


def restore(path, core, expected=None):
    digest = sha(path)
    receipt = path.with_suffix('.sha256').read_text(encoding='ascii').strip()
    if digest != receipt or (expected is not None and digest != expected):
        raise ValueError(f'Checkpoint integrity mismatch: {path}')
    record = torch.load(path, map_location='cpu', weights_only=True)
    if record.get('version') != VERSION or record.get('parent') != PARENT_SHA:
        raise ValueError('Unexpected NEXUS-095R1 checkpoint ancestry')
    arm = record.get('arm')
    if arm == 'A':
        model = TranslatorA(record['vocabulary'], core.engine.academy)
    elif arm == 'B':
        model = TranslatorB(record['vocabulary'], core.engine.academy)
    elif arm == 'C':
        model = TranslatorC(record['vocabulary'], core.engine.academy, record['templates'])
    else:
        raise ValueError(f'Unknown checkpoint arm: {arm}')
    model = model.to(core.rt.d)
    model.load_state_dict(record['weights'], strict=True)
    model.calibration_threshold = record.get('calibration_threshold')
    model.calibration = record.get('calibration')
    model.calibration_width = record.get('calibration_width', CALIBRATION_WIDTH)
    return model, record


def _reverse_replay_loss(model, examples, net):
    if not examples:
        raise ValueError('empty replay reverse batch')
    losses = [sequence_nll_net(model, item['source'], item['target'], '@rev',
                               item['context'], net) for item in examples]
    return torch.stack(losses).mean()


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
        if (previous.get('arm'), previous['seal'], previous['seed'], previous['device']) != (
                args.arm, seal, args.seed, core.rt.d.type):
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
        templates = previous.get('templates')
    else:
        model, templates = make_model(core, old, study, replay, args.arm, args.seed)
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
        study_examples = []
        parser_examples = []
        for row in selected_rows:
            raw = row['text']
            if row['speaker'] == 'tril':
                raw = 'TRIL: ' + raw
            x, y = tokens(raw), flatten(row['frames'])
            if raw not in cache:
                cache[raw] = model.context(raw).detach().cpu()
            context = cache[raw].to(model.device)
            study_examples.append(dict(source=x, target=y, direction='@fwd', context=context))
            study_examples.append(dict(source=y, target=tokens(row['text']), direction='@rev',
                                       context=reverse_context))
            parser_examples.append(dict(source=x, target=y, context=context))
        chooser = random.Random(args.seed + 555001 * step + 17)
        mixed = [chooser.choice(replay) for _ in range(REPLAY_BATCH)]
        replay_parser_examples = []
        replay_forward_examples = []
        replay_reverse_examples = []
        for row in mixed:
            if row['id'] not in replay_cache:
                replay_cache[row['id']] = model.context(row['text']).detach().cpu()
            replay_context = replay_cache[row['id']].to(model.device)
            formal = old_stream(row['operations'])
            replay_forward_examples.append(
                dict(source=tokens(row['text']), target=formal, direction='@fwd',
                     context=replay_context))
            replay_reverse_examples.append(
                dict(source=formal, target=tokens(row['text']), direction='@rev',
                     context=reverse_context))
            replay_parser_examples.append(
                dict(source=tokens(row['text']), target=formal, context=replay_context))
        optimizer.zero_grad(set_to_none=True)
        if args.arm == 'A':
            forward = supervised_batch_net(
                model, study_examples[0::2], model.fwd_net).mean()
            reverse = supervised_batch_net(
                model, study_examples[1::2], model.rev_net).mean()
            keep = 0.5 * (
                supervised_batch_net(model, replay_forward_examples, model.fwd_net).mean()
                + _reverse_replay_loss(model, replay_reverse_examples, model.rev_net))
            loss = 0.35 * forward + 0.35 * reverse + 0.30 * keep
            parser_replay_value = None
        elif args.arm == 'B':
            losses = supervised_batch(model, study_examples)
            forward = losses[0::2].mean()
            reverse = losses[1::2].mean()
            keep = 0.5 * (
                supervised_batch(model, replay_forward_examples).mean()
                + _reverse_replay_loss(model, replay_reverse_examples, model.net))
            loss = 0.35 * forward + 0.35 * reverse + 0.30 * keep
            parser_replay_value = None
        else:
            forward = parser_batch_loss(model, parser_examples)
            parser_replay = parser_batch_loss(model, replay_parser_examples)
            reverse = supervised_batch(model, study_examples[1::2]).mean()
            keep = _reverse_replay_loss(model, replay_reverse_examples, model.net)
            loss = 0.35 * forward + 0.10 * parser_replay + 0.30 * reverse + 0.25 * keep
            parser_replay_value = float(parser_replay.detach())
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
        extra_tokens = sum(len(tokens(row['text'])) + len(old_stream(row['operations'])) + 2
                           for row in mixed)
        count['target_tokens'] += sum(
            len(flatten(row['frames'])) + len(tokens(row['text'])) + 2
            for row in selected_rows) + extra_tokens
        if step == 1 or step % 32 == 0:
            emit('TRAIN', arm=args.arm, step=step, forward=float(forward.detach()),
                 reverse=float(reverse.detach()), replay=float(keep.detach()),
                 parser_replay=parser_replay_value,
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
                version=VERSION, parent=PARENT_SHA, arm=args.arm,
                vocabulary=model.vocab, templates=templates,
                weights=model.state_dict(), optimizer=optimizer.state_dict(),
                rng=rng(core.rt.d), step=step, seed=args.seed, device=core.rt.d.type,
                seal=seal, counts=dict(count), curves=curves, rank=list(best),
                preferred=preferred, prior_selection=selection, stagnant=stagnant,
                calibration_threshold=model.calibration_threshold,
                calibration=model.calibration, calibration_width=CALIBRATION_WIDTH,
                recipe=dict(arm=args.arm, study_batch=STUDY_BATCH,
                            replay_batch=REPLAY_BATCH, lr=LR, warmup=WARMUP,
                            replay='safe reverse OOV -> @unk for legacy replay only')), handle)
        digest = sha(checkpoint_path)
        with checkpoint_path.with_suffix('.sha256').open('x', encoding='ascii') as handle:
            handle.write(digest + '\n')
        if preferred:
            selection = dict(step=step, path=str(checkpoint_path.resolve()), sha256=digest,
                             calibration_threshold=model.calibration_threshold,
                             calibration=calibration_summary)
        emit('DEVELOPMENT', arm=args.arm, step=step, profile=details,
             calibration=calibration_summary, preferred=preferred)
        if step >= 512 and stagnant >= 3:
            stop = 'no_forward_or_reverse_development_gain_at_three_milestones'
            emit('STOP', arm=args.arm, step=step, reason=stop)
            break
    if not core.unchanged():
        raise ValueError('Frozen historical cognition changed')
    return dict(status='TRAINED_DIAGNOSTIC', teacher_calls=0, arm=args.arm,
                steps=step, stop=stop, selection=selection, exposure=dict(count),
                curves=curves, first_verified_update=changed_at,
                exam=seal['exam']['sha256'],
                recipe=dict(arm=args.arm, study_batch=STUDY_BATCH,
                            replay_batch=REPLAY_BATCH, lr=LR, warmup=WARMUP,
                            replay='safe reverse OOV -> @unk for legacy replay only'),
                training_pid=os.getpid(), peak_process_bytes=memory_peak(),
                peak_cuda_bytes=(torch.cuda.max_memory_allocated(core.rt.d)
                                 if core.rt.d.type == 'cuda' else None))
