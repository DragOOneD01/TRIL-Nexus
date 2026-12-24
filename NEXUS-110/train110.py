"""NEXUS-110 training: disentangled factorized translator vs flat baseline."""

from collections import Counter
import os
import random
from pathlib import Path

import torch
from torch.nn import functional as F

from cognition094 import PARENT_SHA
from corpus091r3 import load, sha, write
from fit091r3 import grads, memory_peak
from study091r4 import rng
from corpus110 import combo
from model110 import (FACTORS, Factor110, Flat110, build_vocabulary,
                      entity_vocabulary, evaluate, reverse_loss)


VERSION = 'NEXUS-110'
STEPS = (128, 256, 512, 1024, 2048)
LR = 3e-4
BATCH = 16
WARMUP = 64
PAIRS_PER_BATCH = 4
CONTRASTIVE_WEIGHT = 0.15
INVARIANCE_WEIGHT = 0.25
TEMPERATURE = 0.15


def restore(path, core, expected=None):
    digest = sha(path)
    receipt = path.with_suffix('.sha256').read_text(encoding='ascii').strip()
    if digest != receipt or (expected is not None and digest != expected):
        raise ValueError(f'Checkpoint integrity mismatch: {path}')
    record = torch.load(path, map_location='cpu', weights_only=True)
    if record.get('version') != VERSION or record.get('parent') != PARENT_SHA:
        raise ValueError('Unexpected NEXUS-110 checkpoint ancestry')
    if record.get('kind') == 'flat':
        model = Flat110(record['vocabulary'], core.engine.academy, record['combos'])
    else:
        model = Factor110(record['vocabulary'], core.engine.academy)
    model.entity_words = set(record.get('entity_words', []))
    model = model.to(core.rt.d)
    model.load_state_dict(record['weights'], strict=True)
    model.eval()
    return model, record


def _pairs_from_study(study):
    groups = {}
    for row in study:
        pair_id = row.get('pair_id')
        if pair_id is not None:
            groups.setdefault(pair_id, []).append(row)
    pairs = []
    for pair_id in sorted(groups):
        group = groups[pair_id]
        if len(group) != 2:
            raise ValueError(f'Pair {pair_id} does not have two rows')
        positive = next((row for row in group if row['polarity'] == '@positive'), None)
        negative = next((row for row in group if row['polarity'] == '@negative'), None)
        if positive is None or negative is None:
            raise ValueError(f'Pair {pair_id} lacks a polarity')
        keys = ('intent', 'relation', 'structure', 'owner', 'item', 'quantity')
        if any(positive[key] != negative[key] for key in keys):
            raise ValueError(f'Pair {pair_id} changes more than polarity')
        pairs.append((positive, negative))
    if not pairs:
        raise ValueError('No counterfactual pairs available for training')
    return pairs


def _supervised_contrastive(reps, labels, temperature=TEMPERATURE):
    z = F.normalize(reps, dim=-1)
    similarity = (z @ z.transpose(0, 1)) / temperature
    count = similarity.shape[0]
    diagonal = torch.eye(count, dtype=torch.bool, device=similarity.device)
    similarity = similarity.masked_fill(diagonal, -1e9)
    same = labels[:, None].eq(labels[None, :]) & ~diagonal
    positive_counts = same.sum(1)
    valid = positive_counts > 0
    if not bool(valid.any()):
        return reps.new_zeros(())
    log_prob = similarity - torch.logsumexp(similarity, dim=1, keepdim=True)
    loss = -(log_prob * same.to(log_prob.dtype)).sum(1)[valid] / positive_counts[valid]
    return loss.mean()


def _batch_factor_labels(rows, device):
    return [
        torch.tensor([labels.index(row[key]) for row in rows], device=device)
        for key, labels in FACTORS
    ]


def _pair_invariance(reps_by_row, pairs_count):
    if pairs_count == 0:
        return reps_by_row[0].new_zeros(())
    loss = reps_by_row[0].new_zeros(())
    for index in range(pairs_count):
        positive = reps_by_row[2 * index]
        negative = reps_by_row[2 * index + 1]
        for factor_index in (0, 1, 2):  # intent, relation, structure
            loss = loss + (1.0 - F.cosine_similarity(
                positive[factor_index], negative[factor_index], dim=-1))
    return loss / (3.0 * pairs_count)


def _train_one(core, model, kind, study, pair_list, dev, study_combos,
               folder, args, emit, entity_words):
    optimizer = torch.optim.AdamW(model.parameters(), lr=LR)
    chooser = random.Random(args.seed + (110001 if kind == 'factor' else 110002))
    curves, selection, best = [], None, None
    count = Counter()
    for step in range(1, args.updates + 1):
        model.train()
        sampled_pairs = [chooser.choice(pair_list) for _ in range(PAIRS_PER_BATCH)]
        pair_rows = [row for pair in sampled_pairs for row in pair]
        regular_rows = [chooser.choice(study) for _ in range(BATCH - len(pair_rows))]
        batch = pair_rows + regular_rows
        parts_list = [model.forward_parts(row) for row in batch]
        forward = torch.stack([parts['loss'] for parts in parts_list]).mean()
        reverse = torch.stack([reverse_loss(model, row) for row in batch]).mean()
        contrastive = forward.new_zeros(())
        invariance = forward.new_zeros(())
        if kind == 'factor':
            reps_by_row = [parts['reps'] for parts in parts_list]
            labels = _batch_factor_labels(batch, core.rt.d)
            factor_losses = []
            for factor_index in range(len(FACTORS)):
                factor_reps = torch.stack([reps[factor_index] for reps in reps_by_row])
                factor_losses.append(_supervised_contrastive(
                    factor_reps, labels[factor_index]))
            contrastive = torch.stack(factor_losses).mean()
            invariance = _pair_invariance(reps_by_row, PAIRS_PER_BATCH)
            loss = (0.5 * forward + 0.5 * reverse
                    + CONTRASTIVE_WEIGHT * contrastive
                    + INVARIANCE_WEIGHT * invariance)
        else:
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
            emit('TRAIN', kind=kind, step=step,
                 forward=float(forward.detach()),
                 reverse=float(reverse.detach()),
                 contrastive=float(contrastive.detach()),
                 invariance=float(invariance.detach()),
                 total=float(loss.detach()),
                 gradient=float(norm), learning_rate=float(lr),
                 groups=grads(model), exposure=dict(count))
        if step not in STEPS:
            continue
        details = evaluate(model, dev, study_combos)
        worst_factor = min(details['intent_rate'], details['relation_rate'],
                           details['structure_rate'], details['polarity_rate'])
        rank = (details['novel_parse_exact_rate'],
                details['parse_exact_rate'],
                worst_factor,
                details['arguments_rate'],
                step)
        preferred = best is None or rank > best
        if preferred:
            best = rank
        curves.append(dict(step=step, metrics=details))
        checkpoint_path = folder / f'{kind}-step-{step:04d}.pt'
        with checkpoint_path.open('xb') as handle:
            torch.save(dict(
                version=VERSION, parent=PARENT_SHA, kind=kind,
                vocabulary=model.vocab,
                entity_words=sorted(entity_words),
                combos=(model.combos if kind == 'flat' else study_combos),
                weights=model.state_dict(), optimizer=optimizer.state_dict(),
                rng=rng(core.rt.d), step=step, seed=args.seed,
                device=core.rt.d.type, curves=curves, rank=list(best),
                preferred=preferred, prior_selection=selection,
                recipe=dict(
                    kind=kind, dim=128, layers=2, batch=BATCH, lr=LR,
                    warmup=WARMUP, pairs_per_batch=PAIRS_PER_BATCH,
                    contrastive_weight=CONTRASTIVE_WEIGHT if kind == 'factor' else 0.0,
                    invariance_weight=INVARIANCE_WEIGHT if kind == 'factor' else 0.0,
                    entity_masking=True,
                    architecture=(
                        'factor-specific attention + factor heads + additive factor embeddings'
                        if kind == 'factor' else
                        'flat joint combination head') + ' + entity-masked parse + copy')),
                handle)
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
    pair_list = _pairs_from_study(study)
    vocabulary = build_vocabulary(study, study_combos)
    entity_words = entity_vocabulary(study)
    torch.manual_seed(args.seed)
    if core.rt.d.type == 'cuda':
        torch.cuda.reset_peak_memory_stats(core.rt.d)
    torch.use_deterministic_algorithms(True)
    factor = Factor110(vocabulary, core.engine.academy).to(core.rt.d)
    flat = Flat110(vocabulary, core.engine.academy, study_combos).to(core.rt.d)
    factor.entity_words = set(entity_words)
    flat.entity_words = set(entity_words)
    factor_sel, factor_curves, factor_count = _train_one(
        core, factor, 'factor', study, pair_list, dev, study_combos,
        folder, args, emit, entity_words)
    flat_sel, flat_curves, flat_count = _train_one(
        core, flat, 'flat', study, pair_list, dev, study_combos,
        folder, args, emit, entity_words)
    if not core.unchanged():
        raise ValueError('Frozen historical cognition changed')
    return dict(
        status='TRAINED_DIAGNOSTIC', teacher_calls=0, steps=args.updates,
        selection=factor_sel, selection_flat=flat_sel,
        study_combos=[list(item) for item in study_combos],
        curves_factor=factor_curves, curves_flat=flat_curves,
        exposure=dict(factor=dict(factor_count), flat=dict(flat_count)),
        exam=seal['exam']['sha256'],
        study_rows=len(study), pair_count=len(pair_list),
        entity_words=entity_words,
        recipe=dict(
            model='factor-specific attention 128x2 vs flat 128x2 baseline',
            batch=BATCH, lr=LR, warmup=WARMUP,
            selection='rank novel_parse_exact, parse_exact, worst_factor, arguments, later step',
            augmentation=('15/16 balanced study templates + matched positive/negative '
                          'counterfactual pairs for all paired study structures'),
            entity_masking='owner/item/quantity and OOV tokens share one generic parse placeholder',
            auxiliary_loss=dict(contrastive_weight=CONTRASTIVE_WEIGHT,
                                invariance_weight=INVARIANCE_WEIGHT,
                                temperature=TEMPERATURE,
                                pair_invariance_factors=['intent', 'relation', 'structure']),
            architecture=('factor-specific attention pools + factor heads + additive '
                          'factor embedding context; flat baseline has one joint combo head'),
            held_out='negative containment which_container combination'),
        training_pid=os.getpid(), peak_process_bytes=memory_peak(),
        peak_cuda_bytes=(torch.cuda.max_memory_allocated(core.rt.d)
                         if core.rt.d.type == 'cuda' else None))
