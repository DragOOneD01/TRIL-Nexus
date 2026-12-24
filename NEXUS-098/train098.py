"""NEXUS-098 reverse-only realizer training on frame -> English pairs."""

from collections import Counter
import os
import random
from pathlib import Path

import torch

from cognition094 import CALIBRATION_WIDTH, PARENT, PARENT_SHA, clean
from corpus091r3 import load, sha, write
from data092r1 import legacy_corpus
from fit091r3 import fingerprint, grads, memory_peak
from language093 import flatten, tokens
from language094r1 import supervised_batch
from learner091r2 import stream as old_stream
from models095 import build_vocabulary, sequence_nll_net
from study091r4 import rng, set_rng
from train094 import parent, protected_copy, semantic_metrics
from train094r1 import balanced_row, calibrate
from rerank096 import BASE_C_SHA, load_base_c
from reverse098 import HybridTranslator, ReverseModel


VERSION = 'NEXUS-098'
STEPS = (128, 256, 512, 1024, 2048, 4096)
STUDY_BATCH = 8
REPLAY_BATCH = 2
LR = 3e-4
WARMUP = 64


def make_reverse(core, old, study, seed):
    vocabulary = build_vocabulary(old, study)
    torch.manual_seed(seed)
    model = ReverseModel(vocabulary, old.academy).to(core.rt.d)
    return model


def restore(path, core, expected=None):
    digest = sha(path)
    receipt = path.with_suffix('.sha256').read_text(encoding='ascii').strip()
    if digest != receipt or (expected is not None and digest != expected):
        raise ValueError(f'Checkpoint integrity mismatch: {path}')
    record = torch.load(path, map_location='cpu', weights_only=True)
    if record.get('version') != VERSION or record.get('parent') != PARENT_SHA:
        raise ValueError('Unexpected NEXUS-098 checkpoint ancestry')
    base = record['base']
    base_path = Path(base['path'])
    if base.get('sha256') != BASE_C_SHA or sha(base_path) != BASE_C_SHA:
        raise ValueError('Base NEXUS-095R1 arm-C checkpoint differs')
    from train095r1 import restore as restore_base
    base_parser, _ = restore_base(base_path, core, BASE_C_SHA)
    base_parser.eval()
    reverse_model = ReverseModel(record['vocabulary'], core.engine.academy).to(core.rt.d)
    reverse_model.load_state_dict(record['reverse_weights'], strict=True)
    reverse_model.eval()
    wrapper = HybridTranslator(base_parser, reverse_model,
                               record.get('calibration_threshold'),
                               record.get('calibration'))
    wrapper.calibration_width = record.get('calibration_width', CALIBRATION_WIDTH)
    return wrapper, record


def _reverse_replay_loss(model, examples):
    losses = [sequence_nll_net(model, item['source'], item['target'], '@rev',
                               item['context'], model.net) for item in examples]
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
    base_parser, base_info = load_base_c(core, args.base_fit)
    emit('BASE_C', **base_info)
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
        if isinstance(model, HybridTranslator):
            model = model.reverse_model
        if (previous['seal'], previous['seed'], previous['device']) != (
                seal, args.seed, core.rt.d.type):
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
        model = make_reverse(core, old, study, args.seed)
    original = fingerprint(model)
    optimizer = torch.optim.AdamW(model.parameters(), lr=LR)
    if args.resume:
        optimizer.load_state_dict(previous['optimizer'])
        set_rng(previous['rng'], core.rt.d)
    write(folder / 'baseline.json', dict(
        parent=semantic_metrics(old, dev, reverse_development, retained),
        base_parser=semantic_metrics(base_parser, dev, reverse_development, retained),
        initialized=semantic_metrics(HybridTranslator(base_parser, model), dev,
                                     reverse_development, retained)))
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
        reverse_examples = []
        for row in selected_rows:
            raw = row['text']
            if row['speaker'] == 'tril':
                raw = 'TRIL: ' + raw
            x, y = tokens(raw), flatten(row['frames'])
            if raw not in cache:
                cache[raw] = model.context(raw).detach().cpu()
            reverse_examples.append(dict(source=y, target=tokens(row['text']),
                                         direction='@rev', context=reverse_context))
        chooser = random.Random(args.seed + 555001 * step + 17)
        mixed = [chooser.choice(replay) for _ in range(REPLAY_BATCH)]
        replay_reverse_examples = []
        for row in mixed:
            if row['id'] not in replay_cache:
                replay_cache[row['id']] = model.context(row['text']).detach().cpu()
            formal = old_stream(row['operations'])
            replay_reverse_examples.append(dict(source=formal, target=tokens(row['text']),
                                                direction='@rev', context=reverse_context))
        optimizer.zero_grad(set_to_none=True)
        reverse = supervised_batch(model, reverse_examples).mean()
        keep = _reverse_replay_loss(model, replay_reverse_examples)
        loss = 0.75 * reverse + 0.25 * keep
        if not torch.isfinite(loss):
            raise RuntimeError(f'Nonfinite reverse loss at update {step}')
        loss.backward()
        norm = torch.nn.utils.clip_grad_norm_(model.parameters(), 1.)
        lr = LR * min(1.0, step / WARMUP) if WARMUP > 0 else LR
        for group in optimizer.param_groups:
            group['lr'] = lr
        optimizer.step()
        for row in mixed:
            count['replay.' + row['family']] += 1
        count['target_tokens'] += sum(len(tokens(row['text'])) + len(flatten(row['frames'])) + 2
                                      for row in selected_rows) + sum(
            len(tokens(row['text'])) + len(old_stream(row['operations'])) + 2
            for row in mixed)
        if step == 1 or step % 32 == 0:
            emit('TRAIN', step=step, reverse=float(reverse.detach()),
                 replay=float(keep.detach()), gradient=float(norm),
                 learning_rate=float(lr), groups=grads(model), examples=dict(count))
        if step not in STEPS:
            continue
        wrapper = HybridTranslator(base_parser, model)
        details = semantic_metrics(wrapper, dev, reverse_development, retained)
        calibration = calibrate(wrapper, dev)
        calibration_summary = {key: calibration[key] for key in
                               ('threshold', 'width', 'metrics', 'candidates', 'rows')}
        write(folder / f'calibration-{step:04}.json', calibration)
        utility = (calibration_summary['metrics']['correct_commits']
                   - 2 * calibration_summary['metrics']['false_positives'])
        rank = (details['reverse'], details['forward'], details['replay_exact'],
                utility, -calibration_summary['metrics']['false_positives'])
        progress = details['reverse']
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
                version=VERSION, parent=PARENT_SHA, base=base_info,
                vocabulary=model.vocab, reverse_weights=model.state_dict(),
                optimizer=optimizer.state_dict(), rng=rng(core.rt.d),
                step=step, seed=args.seed, device=core.rt.d.type, seal=seal,
                counts=dict(count), curves=curves, rank=list(best),
                preferred=preferred, prior_selection=selection, stagnant=stagnant,
                calibration_threshold=calibration['threshold'],
                calibration=calibration_summary, calibration_width=CALIBRATION_WIDTH,
                recipe=dict(arm='reverse-only', study_batch=STUDY_BATCH,
                            replay_batch=REPLAY_BATCH, lr=LR, warmup=WARMUP)), handle)
        digest = sha(checkpoint_path)
        with checkpoint_path.with_suffix('.sha256').open('x', encoding='ascii') as handle:
            handle.write(digest + '\n')
        if preferred:
            selection = dict(step=step, path=str(checkpoint_path.resolve()), sha256=digest,
                             calibration_threshold=calibration['threshold'],
                             calibration=calibration_summary)
        emit('DEVELOPMENT', step=step, profile=details,
             calibration=calibration_summary, preferred=preferred)
        if step >= 512 and stagnant >= 3:
            stop = 'no_reverse_development_gain_at_three_milestones'
            emit('STOP', step=step, reason=stop)
            break
    if not core.unchanged():
        raise ValueError('Frozen historical cognition changed')
    return dict(status='TRAINED_DIAGNOSTIC', teacher_calls=0, arm='reverse-only',
                steps=step, stop=stop, selection=selection, base=base_info,
                exposure=dict(count), curves=curves, first_verified_update=changed_at,
                exam=seal['exam']['sha256'],
                recipe=dict(arm='reverse-only', study_batch=STUDY_BATCH,
                            replay_batch=REPLAY_BATCH, lr=LR, warmup=WARMUP),
                training_pid=os.getpid(), peak_process_bytes=memory_peak(),
                peak_cuda_bytes=(torch.cuda.max_memory_allocated(core.rt.d)
                                 if core.rt.d.type == 'cuda' else None))
