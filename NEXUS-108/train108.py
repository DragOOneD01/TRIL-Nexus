"""NEXUS-108 training: factorized translator vs flat-combination baseline."""

from collections import Counter
import os
import random
from pathlib import Path

import torch

from cognition094 import PARENT_SHA
from corpus091r3 import load, sha, write
from fit091r3 import grads, memory_peak
from study091r4 import rng, set_rng
from corpus108 import combo
from model108 import (Factor108, Flat108, build_vocabulary, evaluate, forward_loss,
                      reverse_loss)


VERSION = 'NEXUS-108'
STEPS = (128, 256, 512, 1024, 2048)
LR = 3e-4
BATCH = 16
WARMUP = 64


def restore(path, core, expected=None):
    digest = sha(path)
    receipt = path.with_suffix('.sha256').read_text(encoding='ascii').strip()
    if digest != receipt or (expected is not None and digest != expected):
        raise ValueError(f'Checkpoint integrity mismatch: {path}')
    record = torch.load(path, map_location='cpu', weights_only=True)
    if record.get('version') != VERSION or record.get('parent') != PARENT_SHA:
        raise ValueError('Unexpected NEXUS-108 checkpoint ancestry')
    if record.get('kind') == 'flat':
        model = Flat108(record['vocabulary'], core.engine.academy, record['combos'])
    else:
        model = Factor108(record['vocabulary'], core.engine.academy)
    model = model.to(core.rt.d)
    model.load_state_dict(record['weights'], strict=True)
    model.eval()
    return model, record


def _train_one(core, model, kind, study, dev, study_combos, folder, args, emit):
    optimizer = torch.optim.AdamW(model.parameters(), lr=LR)
    chooser = random.Random(args.seed + (108001 if kind == 'factor' else 108002))
    curves, selection, best = [], None, None
    count = Counter()
    for step in range(1, args.updates + 1):
        model.train()
        batch = [chooser.choice(study) for _ in range(BATCH)]
        forward = torch.stack([forward_loss(model, row) for row in batch]).mean()
        reverse = torch.stack([reverse_loss(model, row) for row in batch]).mean()
        loss = 0.5 * forward + 0.5 * reverse
        if not torch.isfinite(loss):
            raise RuntimeError(f'Nonfinite {kind} loss at update {step}')
        optimizer.zero_grad(set_to_none=True)
        loss.backward()
        norm = torch.nn.utils.clip_grad_norm_(model.parameters(), 1.)
        lr = LR * min(1.0, step / WARMUP)
        for group in optimizer.param_groups:
            group['lr'] = lr
        optimizer.step()
        count['examples'] += len(batch)
        if step == 1 or step % 32 == 0:
            emit('TRAIN', kind=kind, step=step, forward=float(forward.detach()),
                 reverse=float(reverse.detach()), gradient=float(norm),
                 learning_rate=float(lr), groups=grads(model), exposure=dict(count))
        if step not in STEPS:
            continue
        details = evaluate(model, dev, study_combos)
        rank = (details['parse_exact_rate'], details['novel_parse_exact_rate'],
                details['realize_semantic_rate'], details['novel_realize_semantic_rate'],
                details['polarity_rate'], details['relation_rate'])
        preferred = best is None or rank > best
        if preferred:
            best = rank
        curves.append(dict(step=step, metrics=details))
        checkpoint_path = folder / f'{kind}-step-{step:04d}.pt'
        with checkpoint_path.open('xb') as handle:
            torch.save(dict(
                version=VERSION, parent=PARENT_SHA, kind=kind,
                vocabulary=model.vocab,
                combos=(model.combos if kind == 'flat' else study_combos),
                weights=model.state_dict(), optimizer=optimizer.state_dict(),
                rng=rng(core.rt.d), step=step, seed=args.seed,
                device=core.rt.d.type, curves=curves, rank=list(best),
                preferred=preferred, prior_selection=selection,
                recipe=dict(kind=kind, dim=128, layers=2, batch=BATCH, lr=LR,
                            warmup=WARMUP,
                            architecture=('factorized intent/relation/structure/polarity + copy'
                                          if kind == 'factor' else
                                          'flat joint combination head + copy'))), handle)
        digest = sha(checkpoint_path)
        with checkpoint_path.with_suffix('.sha256').open('x', encoding='ascii') as handle:
            handle.write(digest + '\n')
        if preferred:
            selection = dict(step=step, path=str(checkpoint_path.resolve()),
                             sha256=digest, kind=kind, metrics=details)
        emit('DEVELOPMENT', kind=kind, step=step, metrics=details,
             preferred=preferred)
    return selection, curves, count


def fit(core, folder, prepared, args, emit):
    seal = load(prepared / 'seal.json')['partitions']
    for name in ('study', 'development'):
        if sha(prepared / f'{name}.json') != seal[name]['sha256']:
            raise ValueError(f'{name} seal mismatch')
    study = load(prepared / 'study.json')
    dev = load(prepared / 'development.json')
    study_combos = sorted({combo(row) for row in study})
    vocabulary = build_vocabulary(study, study_combos)
    torch.manual_seed(args.seed)
    if core.rt.d.type == 'cuda':
        torch.cuda.reset_peak_memory_stats(core.rt.d)
    torch.use_deterministic_algorithms(True)
    factor = Factor108(vocabulary, core.engine.academy).to(core.rt.d)
    flat = Flat108(vocabulary, core.engine.academy, study_combos).to(core.rt.d)
    factor_sel, factor_curves, factor_count = _train_one(
        core, factor, 'factor', study, dev, study_combos, folder, args, emit)
    flat_sel, flat_curves, flat_count = _train_one(
        core, flat, 'flat', study, dev, study_combos, folder, args, emit)
    if not core.unchanged():
        raise ValueError('Frozen historical cognition changed')
    return dict(status='TRAINED_DIAGNOSTIC', teacher_calls=0, steps=args.updates,
                selection=factor_sel, selection_flat=flat_sel,
                study_combos=[list(item) for item in study_combos],
                curves_factor=factor_curves, curves_flat=flat_curves,
                exposure=dict(factor=dict(factor_count), flat=dict(flat_count)),
                exam=seal['exam']['sha256'],
                recipe=dict(model='factorized 128x2 vs flat 128x2 baseline',
                            batch=BATCH, lr=LR, warmup=WARMUP,
                            factors='intent / relation / structure / polarity + copy binding',
                            held_out='negative containment factor combination'),
                training_pid=os.getpid(), peak_process_bytes=memory_peak(),
                peak_cuda_bytes=(torch.cuda.max_memory_allocated(core.rt.d)
                                 if core.rt.d.type == 'cuda' else None))
