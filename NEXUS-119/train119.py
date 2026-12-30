"""NEXUS-119 continual language acquisition with replay and hybrid masking."""

from collections import Counter
import copy
import os
import random
from pathlib import Path

import torch
from torch.nn import functional as F

from cognition094 import PARENT_SHA
from corpus091r3 import load, sha, write
from fit091r3 import grads, memory_peak
from study091r4 import rng
from model113 import semantic_key
from train113r1 import _batch_factor_labels, _supervised_contrastive
from model119 import Factor119
from corpus119 import build as build_lesson
from probes118 import build_cases as build_probes


VERSION = 'NEXUS-119'
BASELINE = Path(__file__).resolve().parent.parent / 'NEXUS-115/runs/predicate-v1/parse-step-0512.pt'
OLD_PREPARED = Path(__file__).resolve().parent.parent / 'NEXUS-115/runs/predicate-v1/prepared'
STEPS = (64, 128, 256)
LR = 1e-4
WARMUP = 32
BATCH = 16
REPLAY_BATCH = 8
REPLAY_WEIGHT = 0.5
CONTRASTIVE_WEIGHT = 0.15
ARMS = ('new_only', 'replay')


def load_checkpoint(path, core):
    path = Path(path).resolve()
    digest = sha(path)
    receipt = path.with_suffix('.sha256').read_text(encoding='ascii').strip()
    if digest != receipt:
        raise ValueError(f'Checkpoint integrity mismatch: {path}')
    record = torch.load(path, map_location='cpu', weights_only=True)
    if record.get('version') != 'NEXUS-115' or record.get('parent') != PARENT_SHA:
        raise ValueError(f'Unexpected baseline ancestry: {path}')
    model = Factor119(record['vocabulary'], core.engine.academy)
    model.entity_words = set(record.get('entity_words', []))
    model = model.to(core.rt.d)
    model.load_state_dict(record['weights'], strict=True)
    model.eval()
    info = dict(
        path=str(path), sha256=digest, sidecar_sha256=receipt,
        version=record.get('version'), step=record.get('step'), seed=record.get('seed'),
        vocabulary_size=len(record.get('vocabulary', [])),
        entity_words=len(model.entity_words),
        parameter_count=sum(p.numel() for p in model.parameters()),
    )
    return model, info


def restore(path, core, expected=None):
    path = Path(path).resolve()
    digest = sha(path)
    receipt = path.with_suffix('.sha256').read_text(encoding='ascii').strip()
    if digest != receipt or (expected is not None and digest != expected):
        raise ValueError(f'Checkpoint integrity mismatch: {path}')
    record = torch.load(path, map_location='cpu', weights_only=True)
    if record.get('version') != VERSION or record.get('parent') != PARENT_SHA:
        raise ValueError(f'Unexpected NEXUS-119 checkpoint ancestry: {path}')
    model = Factor119(record['vocabulary'], core.engine.academy)
    model.entity_words = set(record.get('entity_words', []))
    model = model.to(core.rt.d)
    model.load_state_dict(record['weights'], strict=True)
    model.eval()
    return model, record


def _save(folder, name, model, optimizer, core, args, step, curves,
          best, selection, arm, recipe, baseline_sha):
    path = folder / name
    with path.open('xb') as handle:
        torch.save(dict(
            version=VERSION, parent=PARENT_SHA, arm=arm, kind='factor',
            stage='continual', baseline_sha256=baseline_sha,
            vocabulary=model.vocab, entity_words=sorted(model.entity_words),
            weights=model.state_dict(), optimizer=optimizer.state_dict(),
            rng=rng(core.rt.d), step=step, seed=args.seed, device=core.rt.d.type,
            curves=curves, rank=list(best), preferred=True,
            prior_selection=selection, recipe=recipe), handle)
    digest = sha(path)
    with path.with_suffix('.sha256').open('x', encoding='ascii') as handle:
        handle.write(digest + '\n')
    return path, digest


def _parse_loss(model, rows, device):
    parts_list = [model.forward_parts(row) for row in rows]
    forward = torch.stack([parts['loss'] for parts in parts_list]).mean()
    reps_by_row = [parts['reps'] for parts in parts_list]
    labels = _batch_factor_labels(rows, device)
    factor_losses = []
    for factor_index in range(len(labels)):
        factor_reps = torch.stack([reps[factor_index] for reps in reps_by_row])
        factor_losses.append(_supervised_contrastive(
            factor_reps, labels[factor_index]))
    contrastive = torch.stack(factor_losses).mean()
    return forward + CONTRASTIVE_WEIGHT * contrastive, forward, contrastive


@torch.no_grad()
def evaluate_rows(model, rows):
    model.eval()
    results = []
    for row in rows:
        predicted = model.parse_factors(row['text'])
        results.append(semantic_key(predicted) == semantic_key(row))
    return results


def evaluate_probes(model, cases):
    model.eval()
    by_category = {}
    records = []
    with torch.no_grad():
        for case in cases:
            predicted = model.parse_factors(case['text'])
            exact = semantic_key(predicted) == semantic_key(case['gold'])
            records.append(dict(
                id=case['id'], category=case['category'],
                text=case['text'], exact=bool(exact),
                predicted=predicted, gold=case['gold']))
            bucket = by_category.setdefault(case['category'], dict(total=0, exact=0, failures=[]))
            bucket['total'] += 1
            bucket['exact'] += int(exact)
            if not exact and len(bucket['failures']) < 8:
                bucket['failures'].append(case['id'])
    for bucket in by_category.values():
        bucket['rate'] = bucket['exact'] / max(1, bucket['total'])
    exact = sum(record['exact'] for record in records)
    return dict(total=len(records), exact=exact, rate=exact / max(1, len(records)),
                by_category=dict(sorted(by_category.items())), records=records)


def _load_old_prepared():
    seal = load(OLD_PREPARED / 'seal.json')['partitions']
    for name in ('study', 'development'):
        path = OLD_PREPARED / f'{name}.json'
        if sha(path) != seal[name]['sha256']:
            raise ValueError(f'Old NEXUS-115 {name} seal mismatch')
    return (load(OLD_PREPARED / 'study.json'),
            load(OLD_PREPARED / 'development.json'))


def fit(core, folder, args, emit):
    old_study, old_dev = _load_old_prepared()
    lesson = build_lesson()
    new_train, new_dev = lesson['train'], lesson['development']
    probes = build_probes()
    probe_texts = {case['text'].casefold() for case in probes}
    overlap = [row['text'] for row in [*new_train, *new_dev]
               if row['text'].casefold() in probe_texts]
    if overlap:
        raise ValueError(f'New lesson overlaps frozen probes: {overlap[:3]}')
    prepared = folder / 'prepared'
    prepared.mkdir(parents=True, exist_ok=True)
    write(prepared / 'new_train.json', new_train)
    write(prepared / 'new_dev.json', new_dev)

    baseline_model, baseline_info = load_checkpoint(BASELINE, core)
    base_old = evaluate_rows(baseline_model, old_dev)
    base_new = evaluate_rows(baseline_model, new_dev)
    base_old_exact = sum(base_old)
    base_new_exact = sum(base_new)
    base_probes = evaluate_probes(baseline_model, probes)

    results = {
        'baseline': dict(
            checkpoint=baseline_info,
            old_dev_exact=base_old_exact,
            old_dev_total=len(old_dev),
            new_dev_exact=base_new_exact,
            new_dev_total=len(new_dev),
            probes={k: v for k, v in base_probes.items() if k != 'records'},
        ),
        'arms': {},
    }
    del baseline_model
    for arm in ARMS:
        arm_folder = folder / arm
        arm_folder.mkdir(parents=True, exist_ok=False)
        model, baseline_info = load_checkpoint(BASELINE, core)
        torch.manual_seed(args.seed)
        if core.rt.d.type == 'cuda':
            torch.cuda.reset_peak_memory_stats(core.rt.d)
        torch.use_deterministic_algorithms(True)
        optimizer = torch.optim.AdamW(model.parameters(), lr=LR)
        new_rng = random.Random(args.seed + 119001)
        replay_rng = random.Random(args.seed + 119002)
        curves = []
        count = Counter()
        allowed_loss = max(1, int(0.01 * max(1, base_old_exact)))
        best_rank = (1, base_new_exact, 0, 0)
        best_step = 0
        best_selection = dict(
            step=0, path=baseline_info['path'], sha256=baseline_info['sha256'],
            old_dev_exact=base_old_exact, new_dev_exact=base_new_exact, lost=0)
        selected_metrics = dict(
            old_dev_exact=base_old_exact, old_dev_total=len(old_dev),
            new_dev_exact=base_new_exact, new_dev_total=len(new_dev), lost=0)
        recipe = dict(
            stage='continual', arm=arm, lr=LR, warmup=WARMUP, batch=BATCH,
            replay_batch=REPLAY_BATCH if arm == 'replay' else 0,
            replay_weight=REPLAY_WEIGHT if arm == 'replay' else 0.0,
            contrastive_weight=CONTRASTIVE_WEIGHT,
            masking='hybrid_structural',
            baseline_sha256=baseline_info['sha256'],
            selection='old-dev loss <= 1% allowed; maximize new-dev exact',
            policy='frozen NEXUS-115 baseline; no sealed exam; no external LLM',
        )
        for step in range(1, args.updates + 1):
            tick = __import__('time').perf_counter()
            model.train()
            new_batch = [new_rng.choice(new_train) for _ in range(BATCH)]
            new_loss, new_forward, new_contrast = _parse_loss(model, new_batch, core.rt.d)
            loss = new_loss
            old_loss = new_loss.new_zeros(())
            if arm == 'replay':
                old_batch = [replay_rng.choice(old_study) for _ in range(REPLAY_BATCH)]
                old_loss, _, _ = _parse_loss(model, old_batch, core.rt.d)
                loss = new_loss + REPLAY_WEIGHT * old_loss
            if not torch.isfinite(loss):
                raise RuntimeError(f'Nonfinite loss in {arm} at step {step}')
            optimizer.zero_grad(set_to_none=True)
            loss.backward()
            norm = torch.nn.utils.clip_grad_norm_(model.parameters(), 1.)
            lr = LR * min(1.0, step / WARMUP)
            for group in optimizer.param_groups:
                group['lr'] = lr
            optimizer.step()
            count['new_examples'] += len(new_batch)
            if arm == 'replay':
                count['replay_examples'] += len(old_batch)
            if step == 1 or step % 32 == 0:
                emit('TRAIN', dict(
                    arm=arm, step=step, new_loss=float(new_forward.detach()),
                    new_contrastive=float(new_contrast.detach()),
                    replay_loss=float(old_loss.detach()),
                    total=float(loss.detach()), gradient=float(norm),
                    learning_rate=float(lr), groups=grads(model),
                    exposure=dict(count)))
            if step not in STEPS:
                continue
            old_preds = evaluate_rows(model, old_dev)
            new_preds = evaluate_rows(model, new_dev)
            old_exact = sum(old_preds)
            new_exact = sum(new_preds)
            lost = sum(1 for before, after in zip(base_old, old_preds)
                       if before and not after)
            eligible = lost <= allowed_loss
            rank = (int(eligible), new_exact, -lost, -step)
            checkpoint_path = arm_folder / f'{arm}-step-{step:04d}.pt'
            path, digest = _save(
                arm_folder, checkpoint_path.name, model, optimizer, core,
                args, step, curves, rank, best_selection, arm, recipe,
                baseline_info['sha256'])
            metrics = dict(
                step=step, old_dev_exact=old_exact, old_dev_total=len(old_dev),
                new_dev_exact=new_exact, new_dev_total=len(new_dev),
                lost=lost, allowed_loss=allowed_loss, eligible=eligible,
                path=str(path.resolve()), sha256=digest)
            curves.append(metrics)
            emit('DEVELOPMENT', dict(arm=arm, **metrics))
            if rank > best_rank:
                best_rank = rank
                best_step = step
                best_selection = dict(
                    step=step, path=str(path.resolve()), sha256=digest,
                    old_dev_exact=old_exact, new_dev_exact=new_exact, lost=lost)
                selected_metrics = metrics
        if best_step == 0:
            selected_model, _ = load_checkpoint(BASELINE, core)
            selected_path = baseline_info['path']
            selected_sha = baseline_info['sha256']
        else:
            selected_model, _ = restore(
                Path(best_selection['path']), core, best_selection['sha256'])
            selected_path = best_selection['path']
            selected_sha = best_selection['sha256']
        final_old = evaluate_rows(selected_model, old_dev)
        final_new = evaluate_rows(selected_model, new_dev)
        final_probes = evaluate_probes(selected_model, probes)
        arm_result = dict(
            status='TRAINED_DIAGNOSTIC',
            arm=arm,
            selection=dict(
                step=best_step, path=selected_path, sha256=selected_sha,
                old_dev_exact=sum(final_old), old_dev_total=len(old_dev),
                new_dev_exact=sum(final_new), new_dev_total=len(new_dev),
                lost=sum(1 for before, after in zip(base_old, final_old)
                         if before and not after),
                allowed_loss=allowed_loss),
            curves=curves,
            exposure=dict(count),
            old_dev=dict(exact=sum(final_old), total=len(old_dev)),
            new_dev=dict(exact=sum(final_new), total=len(new_dev)),
            probes={k: v for k, v in final_probes.items() if k != 'records'},
            probe_records=final_probes['records'],
            recipe=recipe,
            training_pid=os.getpid(),
            peak_process_bytes=memory_peak(),
            peak_cuda_bytes=(torch.cuda.max_memory_allocated(core.rt.d)
                             if core.rt.d.type == 'cuda' else None),
        )
        results['arms'][arm] = arm_result
        write(arm_folder / 'training.json', arm_result)
        del selected_model, model
        if core.rt.d.type == 'cuda':
            torch.cuda.empty_cache()
    if not core.unchanged():
        raise ValueError('Frozen historical cognition changed')
    results['historical_unchanged'] = True
    return results
