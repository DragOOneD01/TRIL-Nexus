"""NEXUS-113R1 staged training with robust attribute-aware checkpoint selection.

Two isolated arms are supported by the caller:
  split=original + verifier=active  -> verifier/selection fix only
  split=shifted  + verifier=active  -> shifted split on top of fixed verifier
  (verifier=teacher is available as an optional ablation)
"""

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
from corpus113 import CONSTRAINT_ATTRIBUTES, combo
from model110 import realize_semantic, reverse_loss
from model113r1 import (FACTORS113, Factor113, build_vocabulary, entity_vocabulary,
                        evaluate_beam, parse_metrics, semantic_key)


VERSION = 'NEXUS-113R1'
STEPS = (128, 256, 512, 1024)
LR = 3e-4
BATCH = 16
WARMUP = 64
PAIRS_PER_BATCH = 4
A_CONTRASTIVE_WEIGHT = 0.15
A_INVARIANCE_WEIGHT = 0.25
B_PARSE_REPLAY_WEIGHT = 1.00
B_CONTRASTIVE_WEIGHT = 0.15
B_INVARIANCE_WEIGHT = 0.25
TEMPERATURE = 0.15


def restore(path, core, expected=None):
    digest = sha(path)
    receipt = path.with_suffix('.sha256').read_text(encoding='ascii').strip()
    if digest != receipt or (expected is not None and digest != expected):
        raise ValueError(f'Checkpoint integrity mismatch: {path}')
    record = torch.load(path, map_location='cpu', weights_only=True)
    if record.get('version') != VERSION or record.get('parent') != PARENT_SHA:
        raise ValueError('Unexpected NEXUS-113R1 checkpoint ancestry')
    model = Factor113(record['vocabulary'], core.engine.academy)
    model.entity_words = set(record.get('entity_words', []))
    model = model.to(core.rt.d)
    model.load_state_dict(record['weights'], strict=True)
    model.eval()
    return model, record


def _attribute_floor(details):
    stats = details.get('attribute_stats', {})
    scores = []
    for attr in CONSTRAINT_ATTRIBUTES:
        item = stats.get(attr, {})
        if item.get('present_total', 0) > 0:
            scores.append(item.get('present_correct', 0) / item['present_total'])
        if item.get('absent_total', 0) > 0:
            scores.append(item.get('absent_correct', 0) / item['absent_total'])
    return min(scores) if scores else 1.0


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
        keys = ('intent', 'relation', 'structure', 'owner', 'item',
                'quantity', 'constraints')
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
        for key, labels in FACTORS113
    ]


def _pair_invariance(reps_by_row, pairs_count):
    if pairs_count == 0:
        return reps_by_row[0].new_zeros(())
    loss = reps_by_row[0].new_zeros(())
    for index in range(pairs_count):
        positive = reps_by_row[2 * index]
        negative = reps_by_row[2 * index + 1]
        for factor_index in (0, 1, 2):
            loss = loss + (1.0 - F.cosine_similarity(
                positive[factor_index], negative[factor_index], dim=-1))
    return loss / (3.0 * pairs_count)


def _greedy_evaluate(model, rows, study_combos):
    details = parse_metrics(model, rows, study_combos)
    counts = dict(realize_semantic=0, novel_realize_semantic=0,
                  seen_realize_semantic=0)
    for row in rows:
        gold = dict(row)
        novel = combo(gold) not in study_combos
        tokens = realize_semantic(model, gold)
        reparsed = model.parse_factors(' '.join(tokens)) if tokens else None
        ok = bool(reparsed) and semantic_key(reparsed) == semantic_key(gold)
        counts['realize_semantic'] += int(ok)
        if novel:
            counts['novel_realize_semantic'] += int(ok)
        else:
            counts['seen_realize_semantic'] += int(ok)
    details.update(counts)
    details['realize_semantic_rate'] = counts['realize_semantic'] / max(1, details['total'])
    details['novel_realize_semantic_rate'] = counts['novel_realize_semantic'] / max(1, details['novel_total'])
    details['seen_realize_semantic_rate'] = counts['seen_realize_semantic'] / max(1, details['seen_total'])
    return details


def _save(folder, name, model, optimizer, core, args, step, curves,
          best, selection, stage, recipe, preferred):
    path = folder / name
    with path.open('xb') as handle:
        torch.save(dict(
            version=VERSION, parent=PARENT_SHA, kind='factor', stage=stage,
            vocabulary=model.vocab,
            entity_words=sorted(model.entity_words),
            weights=model.state_dict(), optimizer=optimizer.state_dict(),
            rng=rng(core.rt.d), step=step, seed=args.seed,
            device=core.rt.d.type, curves=curves, rank=list(best),
            preferred=preferred, prior_selection=selection, recipe=recipe), handle)
    digest = sha(path)
    with path.with_suffix('.sha256').open('x', encoding='ascii') as handle:
        handle.write(digest + '\n')
    return path, digest


def _train_parse(core, model, study, pair_list, dev, study_combos,
                 folder, args, emit):
    optimizer = torch.optim.AdamW(model.parameters(), lr=LR)
    chooser = random.Random(args.seed + 113001)
    curves, selection, best = [], None, None
    count = Counter()
    recipe = dict(
        stage='parse', contract='v2 generic constraints',
        split=args.split, verifier=args.verifier,
        dim=128, layers=2, batch=BATCH, lr=LR, warmup=WARMUP,
        pairs_per_batch=PAIRS_PER_BATCH,
        contrastive_weight=A_CONTRASTIVE_WEIGHT,
        invariance_weight=A_INVARIANCE_WEIGHT,
        selection='attribute-floor aware',
        constraint_attributes=list(CONSTRAINT_ATTRIBUTES),
        architecture='factor-specific attention + factor heads + constraint heads')
    for step in range(1, args.updates + 1):
        model.train()
        sampled_pairs = [chooser.choice(pair_list) for _ in range(PAIRS_PER_BATCH)]
        pair_rows = [row for pair in sampled_pairs for row in pair]
        regular_rows = [chooser.choice(study) for _ in range(BATCH - len(pair_rows))]
        batch = pair_rows + regular_rows
        parts_list = [model.forward_parts(row) for row in batch]
        forward = torch.stack([parts['loss'] for parts in parts_list]).mean()
        reps_by_row = [parts['reps'] for parts in parts_list]
        labels = _batch_factor_labels(batch, core.rt.d)
        factor_losses = []
        for factor_index in range(len(FACTORS113)):
            factor_reps = torch.stack([reps[factor_index] for reps in reps_by_row])
            factor_losses.append(_supervised_contrastive(
                factor_reps, labels[factor_index]))
        contrastive = torch.stack(factor_losses).mean()
        invariance = _pair_invariance(reps_by_row, PAIRS_PER_BATCH)
        loss = (forward + A_CONTRASTIVE_WEIGHT * contrastive
                + A_INVARIANCE_WEIGHT * invariance)
        if not torch.isfinite(loss):
            raise RuntimeError(f'Nonfinite parse loss at update {step}')
        optimizer.zero_grad(set_to_none=True)
        loss.backward()
        norm = torch.nn.utils.clip_grad_norm_(model.parameters(), 1.)
        lr = LR * min(1.0, step / WARMUP)
        for group in optimizer.param_groups:
            group['lr'] = lr
        optimizer.step()
        count['examples'] += len(batch)
        if step == 1 or step % 32 == 0:
            emit('TRAIN_PARSE', step=step, forward=float(forward.detach()),
                 contrastive=float(contrastive.detach()),
                 invariance=float(invariance.detach()),
                 total=float(loss.detach()), gradient=float(norm),
                 learning_rate=float(lr), groups=grads(model),
                 exposure=dict(count))
        if step not in STEPS:
            continue
        details = parse_metrics(model, dev, study_combos)
        worst_factor = min(details['intent_rate'], details['relation_rate'],
                           details['structure_rate'], details['polarity_rate'])
        rank = (details['novel_parse_exact_rate'],
                details['parse_exact_rate'],
                details['constraints_exact_rate'],
                _attribute_floor(details),
                worst_factor,
                details['arguments_rate'],
                step)
        preferred = best is None or rank > best
        if preferred:
            best = rank
        curves.append(dict(step=step, metrics=details))
        checkpoint_path = folder / f'parse-step-{step:04d}.pt'
        path, digest = _save(folder, checkpoint_path.name, model, optimizer, core,
                             args, step, curves, best, selection, 'parse', recipe,
                             preferred)
        if preferred:
            selection = dict(step=step, path=str(path.resolve()), sha256=digest,
                             kind='factor', stage='parse', metrics=details)
        emit('DEVELOPMENT_PARSE', step=step, metrics=details,
             preferred=preferred)
    return selection, curves, count


def _train_reverse(core, model, teacher, study, pair_list, dev, study_combos,
                   folder, args, emit):
    optimizer = torch.optim.AdamW(model.parameters(), lr=LR)
    chooser = random.Random(args.seed + 113002)
    curves, selection, best = [], None, None
    count = Counter()
    recipe = dict(
        stage='reverse', contract='v2 generic constraints',
        split=args.split, verifier=args.verifier,
        dim=128, layers=2, batch=BATCH, lr=LR, warmup=WARMUP,
        pairs_per_batch=PAIRS_PER_BATCH,
        parse_replay_weight=B_PARSE_REPLAY_WEIGHT,
        contrastive_weight=B_CONTRASTIVE_WEIGHT,
        invariance_weight=B_INVARIANCE_WEIGHT,
        selection='attribute-floor aware',
        architecture='factor-specific attention + constraint heads + reverse copy')
    for step in range(1, args.updates + 1):
        model.train()
        sampled_pairs = [chooser.choice(pair_list) for _ in range(PAIRS_PER_BATCH)]
        pair_rows = [row for pair in sampled_pairs for row in pair]
        regular_rows = [chooser.choice(study) for _ in range(BATCH - len(pair_rows))]
        batch = pair_rows + regular_rows
        parts_list = [model.forward_parts(row) for row in batch]
        forward = torch.stack([parts['loss'] for parts in parts_list]).mean()
        reverse = torch.stack([reverse_loss(model, row) for row in batch]).mean()
        reps_by_row = [parts['reps'] for parts in parts_list]
        labels = _batch_factor_labels(batch, core.rt.d)
        factor_losses = []
        for factor_index in range(len(FACTORS113)):
            factor_reps = torch.stack([reps[factor_index] for reps in reps_by_row])
            factor_losses.append(_supervised_contrastive(
                factor_reps, labels[factor_index]))
        contrastive = torch.stack(factor_losses).mean()
        invariance = _pair_invariance(reps_by_row, PAIRS_PER_BATCH)
        loss = (reverse + B_PARSE_REPLAY_WEIGHT * forward
                + B_CONTRASTIVE_WEIGHT * contrastive
                + B_INVARIANCE_WEIGHT * invariance)
        if not torch.isfinite(loss):
            raise RuntimeError(f'Nonfinite reverse loss at update {step}')
        optimizer.zero_grad(set_to_none=True)
        loss.backward()
        norm = torch.nn.utils.clip_grad_norm_(model.parameters(), 1.)
        lr = LR * min(1.0, step / WARMUP)
        for group in optimizer.param_groups:
            group['lr'] = lr
        optimizer.step()
        count['examples'] += len(batch)
        if step == 1 or step % 32 == 0:
            emit('TRAIN_REVERSE', step=step, reverse=float(reverse.detach()),
                 parse_replay=float(forward.detach()),
                 contrastive=float(contrastive.detach()),
                 invariance=float(invariance.detach()),
                 total=float(loss.detach()), gradient=float(norm),
                 learning_rate=float(lr), groups=grads(model),
                 exposure=dict(count))
        if step not in STEPS:
            continue
        details = _greedy_evaluate(model, dev, study_combos)
        worst_factor = min(details['intent_rate'], details['relation_rate'],
                           details['structure_rate'], details['polarity_rate'])
        rank = (details['parse_exact_rate'],
                details['novel_parse_exact_rate'],
                details['constraints_exact_rate'],
                _attribute_floor(details),
                worst_factor,
                details['arguments_rate'],
                details['realize_semantic_rate'],
                details['novel_realize_semantic_rate'],
                step)
        preferred = best is None or rank > best
        if preferred:
            best = rank
        curves.append(dict(step=step, metrics=details))
        checkpoint_path = folder / f'reverse-step-{step:04d}.pt'
        path, digest = _save(folder, checkpoint_path.name, model, optimizer, core,
                             args, step, curves, best, selection, 'reverse', recipe,
                             preferred)
        if preferred:
            selection = dict(step=step, path=str(path.resolve()), sha256=digest,
                             kind='factor', stage='reverse', metrics=details)
        emit('DEVELOPMENT_REVERSE', step=step, metrics=details,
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
    parse_model = Factor113(vocabulary, core.engine.academy).to(core.rt.d)
    parse_model.entity_words = set(entity_words)
    selection_parse, curves_parse, count_parse = _train_parse(
        core, parse_model, study, pair_list, dev, study_combos,
        folder, args, emit)
    if selection_parse is None:
        raise RuntimeError('No parse checkpoint was selected')
    active = restore(Path(selection_parse['path']), core, selection_parse['sha256'])[0]
    teacher = restore(Path(selection_parse['path']), core, selection_parse['sha256'])[0]
    for parameter in teacher.parameters():
        parameter.requires_grad_(False)
    teacher.eval()
    selection_reverse, curves_reverse, count_reverse = _train_reverse(
        core, active, teacher, study, pair_list, dev, study_combos,
        folder, args, emit)
    if selection_reverse is None:
        raise RuntimeError('No reverse checkpoint was selected')
    selected = restore(Path(selection_reverse['path']), core,
                       selection_reverse['sha256'])[0]
    verifier = selected if args.verifier == 'active' else teacher
    dev_beam = evaluate_beam(selected, verifier, dev, study_combos,
                             width=args.beam)
    write(folder / 'dev-beam.json', dev_beam)
    if not core.unchanged():
        raise ValueError('Frozen historical cognition changed')
    return dict(
        status='TRAINED_DIAGNOSTIC', teacher_calls=0,
        split=args.split, verifier=args.verifier,
        steps_per_stage=args.updates,
        selection_parse=selection_parse,
        selection_reverse=selection_reverse,
        study_combos=[list(item) for item in study_combos],
        curves_parse=curves_parse, curves_reverse=curves_reverse,
        exposure=dict(parse=dict(count_parse), reverse=dict(count_reverse)),
        exam=seal['exam']['sha256'],
        study_rows=len(study), pair_count=len(pair_list),
        entity_words=entity_words,
        dev_beam=dev_beam,
        recipe=dict(
            model='NEXUS-113R1 Semantic Contract v2 staged 128x2',
            split=args.split, verifier=args.verifier,
            selection='novel_parse, parse, constraints, attribute_floor, worst_factor, arguments, later step',
            contract='generic constraint list attributes @type/@color with copied values',
            stage_a='parse-only with entity+constraint masking, counterfactual pairs, contrastive/invariance',
            stage_b='reverse with parse replay; verifier selected by caller',
            batch=BATCH, lr=LR, warmup=WARMUP, beam_width=args.beam,
            parse_replay_weight=B_PARSE_REPLAY_WEIGHT,
            contrastive_weight=dict(parse=A_CONTRASTIVE_WEIGHT,
                                    reverse=B_CONTRASTIVE_WEIGHT),
            invariance_weight=dict(parse=A_INVARIANCE_WEIGHT,
                                   reverse=B_INVARIANCE_WEIGHT),
            constraint_attributes=list(CONSTRAINT_ATTRIBUTES),
            held_out=seal.get('held_out')),
        training_pid=os.getpid(), peak_process_bytes=memory_peak(),
        peak_cuda_bytes=(torch.cuda.max_memory_allocated(core.rt.d)
                         if core.rt.d.type == 'cuda' else None))
