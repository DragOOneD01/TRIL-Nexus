"""NEXUS-117R1 hierarchical type curriculum training.

Runs matched direct vs ordered-curriculum arms on the same fresh NEXUS-117R1
study/development splits. Ordered curriculum stages:
  1. identity/category grounding: positive statement + which_entity rows;
  2. subtype contrast: all which_entity rows (positive and negative);
  3. full compositional study.
The direct arm samples the full study from step 1. Both use the same model,
budget, seed, losses and half-splits; only the training order differs.

Revision fix: parse selection uses the category metric names emitted by
model117r1.parse_metrics, and the fresh development/exam corpus exercises all
type and item categories.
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
from corpus113 import combo
from model113 import build_vocabulary, entity_vocabulary
from train113r1 import (_attribute_floor, _batch_factor_labels, _pair_invariance,
                        _pairs_from_study, _supervised_contrastive)
from model110 import realize_semantic, reverse_loss
from model117r1 import (Factor117, ITEM_CATEGORY_LABELS, TYPE_CATEGORY_LABELS,
                        evaluate_beam, parse_metrics, semantic_key)


VERSION = 'NEXUS-117R1'
STEPS = (64, 128, 256, 512)
LR = 3e-4
BATCH = 16
WARMUP = 64
PAIRS_PER_BATCH = 4
A_CONTRASTIVE_WEIGHT = 0.15
A_INVARIANCE_WEIGHT = 0.25
B_PARSE_REPLAY_WEIGHT = 1.00
B_CONTRASTIVE_WEIGHT = 0.15
B_INVARIANCE_WEIGHT = 0.25
CATEGORY_CONTRASTIVE_WEIGHT = 0.15


def restore(path, core, expected=None):
    digest = sha(path)
    receipt = path.with_suffix('.sha256').read_text(encoding='ascii').strip()
    if digest != receipt or (expected is not None and digest != expected):
        raise ValueError(f'Checkpoint integrity mismatch: {path}')
    record = torch.load(path, map_location='cpu', weights_only=True)
    if record.get('version') != VERSION or record.get('parent') != PARENT_SHA:
        raise ValueError('Unexpected NEXUS-117R1 checkpoint ancestry')
    model = Factor117(record['vocabulary'], core.engine.academy)
    model.entity_words = set(record.get('entity_words', []))
    model = model.to(core.rt.d)
    model.load_state_dict(record['weights'], strict=True)
    model.eval()
    return model, record


def _predicate_floor(details):
    classes = details.get('by_predicate_class', {})
    values = [bucket['parse_exact'] / max(1, bucket['total'])
              for bucket in classes.values() if bucket.get('total')]
    return min(values) if values else 1.0


def _category_contrastive(parts_list, field, labels):
    reps, label_ids = [], []
    rep_key = 'type_rep' if field == 'type_category' else 'item_rep'
    for parts in parts_list:
        value = parts.get(field)
        if value is None or value == '@none' or value not in labels:
            continue
        reps.append(parts[rep_key])
        label_ids.append(labels.index(value))
    if len(reps) < 2:
        return (parts_list[0]['reps'][0].new_zeros(())
                if parts_list else torch.zeros((), device='cpu'))
    reps_tensor = torch.stack(reps)
    if len(set(label_ids)) < 2:
        return reps_tensor.new_zeros(())
    return _supervised_contrastive(
        reps_tensor, torch.tensor(label_ids, device=reps_tensor.device))


def _stage_pools(study, pair_list):
    identity = [row for row in study
                if row.get('polarity') == '@positive'
                and row.get('structure') in ('@subject_verb_object', '@which_entity')]
    contrast = [row for row in study if row.get('structure') == '@which_entity']
    if not identity or not contrast:
        raise ValueError('Empty curriculum stage pool')
    def filtered_pairs(pool):
        texts = {row['text'] for row in pool}
        return [(pos, neg) for pos, neg in pair_list
                if pos['text'] in texts and neg['text'] in texts]
    return {
        'identity': (identity, filtered_pairs(identity)),
        'contrast': (contrast, filtered_pairs(contrast)),
        'full': (study, pair_list),
    }


def _pool_for_step(arm, step, updates, pools):
    if arm == 'direct':
        return pools['full']
    if arm != 'curriculum':
        raise ValueError(f'Unknown arm: {arm}')
    stage_end = max(1, updates // 3)
    if step <= stage_end:
        return pools['identity']
    if step <= 2 * stage_end:
        return pools['contrast']
    return pools['full']


def _sample_batch(pool, pair_list, rng):
    chosen_pairs = []
    if pair_list:
        chosen_pairs = [rng.choice(pair_list) for _ in range(PAIRS_PER_BATCH)]
    pair_rows = [row for pair in chosen_pairs for row in pair]
    regular_rows = [rng.choice(pool) for _ in range(BATCH - len(pair_rows))]
    return [*pair_rows, *regular_rows], len(chosen_pairs)


def _greedy_evaluate(model, rows, study_combos):
    details = parse_metrics(model, rows, study_combos)
    counts = dict(realize_semantic=0, novel_realize_semantic=0, seen_realize_semantic=0)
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
          best, selection, stage, recipe, preferred, arm):
    path = folder / name
    with path.open('xb') as handle:
        torch.save(dict(
            version=VERSION, parent=PARENT_SHA, arm=arm, kind='factor',
            stage=stage, vocabulary=model.vocab,
            entity_words=sorted(model.entity_words),
            weights=model.state_dict(), optimizer=optimizer.state_dict(),
            rng=rng(core.rt.d), step=step, seed=args.seed,
            device=core.rt.d.type, curves=curves, rank=list(best),
            preferred=preferred, prior_selection=selection, recipe=recipe), handle)
    digest = sha(path)
    with path.with_suffix('.sha256').open('x', encoding='ascii') as handle:
        handle.write(digest + '\n')
    return path, digest


def _train_parse(core, model, pools, dev, study_combos, folder, args, emit, arm):
    optimizer = torch.optim.AdamW(model.parameters(), lr=LR)
    chooser = random.Random(args.seed + 117001)
    curves, selection, best = [], None, None
    count = Counter()
    recipe = dict(
        stage='parse', arm=arm, dim=128, layers=2, batch=BATCH, lr=LR,
        warmup=WARMUP, pairs_per_batch=PAIRS_PER_BATCH,
        contrastive_weight=A_CONTRASTIVE_WEIGHT,
        invariance_weight=A_INVARIANCE_WEIGHT,
        category_contrastive_weight=CATEGORY_CONTRASTIVE_WEIGHT,
        curriculum=('identity_positive -> which_entity_contrast -> full_study'
                    if arm == 'curriculum' else 'full_study_shuffled'),
        selection='category-aware parse selection')
    for step in range(1, args.updates + 1):
        model.train()
        pool, pair_list = _pool_for_step(arm, step, args.updates, pools)
        batch, pairs_count = _sample_batch(pool, pair_list, chooser)
        parts_list = [model.forward_parts(row) for row in batch]
        forward = torch.stack([parts['loss'] for parts in parts_list]).mean()
        reps_by_row = [parts['reps'] for parts in parts_list]
        labels = _batch_factor_labels(batch, core.rt.d)
        factor_losses = []
        for factor_index in range(len(labels)):
            factor_reps = torch.stack([reps[factor_index] for reps in reps_by_row])
            factor_losses.append(_supervised_contrastive(
                factor_reps, labels[factor_index]))
        contrastive = torch.stack(factor_losses).mean()
        invariance = _pair_invariance(reps_by_row, pairs_count) if pairs_count else forward.new_zeros(())
        type_contrast = _category_contrastive(parts_list, 'type_category', TYPE_CATEGORY_LABELS)
        item_contrast = _category_contrastive(parts_list, 'item_category', ITEM_CATEGORY_LABELS)
        loss = (forward + A_CONTRASTIVE_WEIGHT * contrastive
                + A_INVARIANCE_WEIGHT * invariance
                + CATEGORY_CONTRASTIVE_WEIGHT * (type_contrast + item_contrast))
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
            emit('TRAIN_PARSE', dict(
                arm=arm, step=step, forward=float(forward.detach()),
                contrastive=float(contrastive.detach()),
                invariance=float(invariance.detach()),
                type_contrast=float(type_contrast.detach()),
                item_contrast=float(item_contrast.detach()),
                total=float(loss.detach()), gradient=float(norm),
                learning_rate=float(lr), groups=grads(model),
                exposure=dict(count)))
        if step not in STEPS:
            continue
        details = parse_metrics(model, dev, study_combos)
        worst_factor = min(details['intent_rate'], details['relation_rate'],
                           details['structure_rate'], details['polarity_rate'])
        rank = (details['novel_parse_exact_rate'],
                details['parse_exact_rate'],
                details['constraints_exact_rate'],
                _predicate_floor(details),
                _attribute_floor(details),
                details['type_category_exact_rate'],
                details['item_category_exact_rate'],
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
                             preferred, arm)
        if preferred:
            selection = dict(step=step, path=str(path.resolve()), sha256=digest,
                             kind='factor', stage='parse', arm=arm, metrics=details)
        emit('DEVELOPMENT_PARSE', dict(arm=arm, step=step, metrics=details,
                                       preferred=preferred))
    return selection, curves, count


def _train_reverse(core, model, pools, dev, study_combos, folder, args, emit, arm):
    optimizer = torch.optim.AdamW(model.parameters(), lr=LR)
    chooser = random.Random(args.seed + 117002)
    curves, selection, best = [], None, None
    count = Counter()
    recipe = dict(
        stage='reverse', arm=arm, dim=128, layers=2, batch=BATCH, lr=LR,
        warmup=WARMUP, pairs_per_batch=PAIRS_PER_BATCH,
        parse_replay_weight=B_PARSE_REPLAY_WEIGHT,
        contrastive_weight=B_CONTRASTIVE_WEIGHT,
        invariance_weight=B_INVARIANCE_WEIGHT,
        category_contrastive_weight=CATEGORY_CONTRASTIVE_WEIGHT,
        curriculum=('identity_positive -> which_entity_contrast -> full_study'
                    if arm == 'curriculum' else 'full_study_shuffled'),
        selection='category-aware reverse selection')
    for step in range(1, args.updates + 1):
        model.train()
        pool, pair_list = _pool_for_step(arm, step, args.updates, pools)
        batch, pairs_count = _sample_batch(pool, pair_list, chooser)
        parts_list = [model.forward_parts(row) for row in batch]
        forward = torch.stack([parts['loss'] for parts in parts_list]).mean()
        reverse = torch.stack([reverse_loss(model, row) for row in batch]).mean()
        reps_by_row = [parts['reps'] for parts in parts_list]
        labels = _batch_factor_labels(batch, core.rt.d)
        factor_losses = []
        for factor_index in range(len(labels)):
            factor_reps = torch.stack([reps[factor_index] for reps in reps_by_row])
            factor_losses.append(_supervised_contrastive(
                factor_reps, labels[factor_index]))
        contrastive = torch.stack(factor_losses).mean()
        invariance = _pair_invariance(reps_by_row, pairs_count) if pairs_count else forward.new_zeros(())
        type_contrast = _category_contrastive(parts_list, 'type_category', TYPE_CATEGORY_LABELS)
        item_contrast = _category_contrastive(parts_list, 'item_category', ITEM_CATEGORY_LABELS)
        loss = (reverse + B_PARSE_REPLAY_WEIGHT * forward
                + B_CONTRASTIVE_WEIGHT * contrastive
                + B_INVARIANCE_WEIGHT * invariance
                + CATEGORY_CONTRASTIVE_WEIGHT * (type_contrast + item_contrast))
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
            emit('TRAIN_REVERSE', dict(
                arm=arm, step=step, reverse=float(reverse.detach()),
                parse_replay=float(forward.detach()),
                contrastive=float(contrastive.detach()),
                invariance=float(invariance.detach()),
                type_contrast=float(type_contrast.detach()),
                item_contrast=float(item_contrast.detach()),
                total=float(loss.detach()), gradient=float(norm),
                learning_rate=float(lr), groups=grads(model),
                exposure=dict(count)))
        if step not in STEPS:
            continue
        details = _greedy_evaluate(model, dev, study_combos)
        worst_factor = min(details['intent_rate'], details['relation_rate'],
                           details['structure_rate'], details['polarity_rate'])
        rank = (details['parse_exact_rate'],
                details['novel_parse_exact_rate'],
                details['constraints_exact_rate'],
                _predicate_floor(details),
                _attribute_floor(details),
                details['type_category_exact_rate'],
                details['item_category_exact_rate'],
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
                             preferred, arm)
        if preferred:
            selection = dict(step=step, path=str(path.resolve()), sha256=digest,
                             kind='factor', stage='reverse', arm=arm, metrics=details)
        emit('DEVELOPMENT_REVERSE', dict(arm=arm, step=step, metrics=details,
                                         preferred=preferred))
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
    pools = _stage_pools(study, pair_list)
    vocabulary = build_vocabulary(study, study_combos)
    entity_words = entity_vocabulary(study)
    arms = ('curriculum', 'direct') if args.arm == 'both' else (args.arm,)
    results = {}
    for arm in arms:
        arm_folder = folder / arm
        arm_folder.mkdir(parents=True, exist_ok=False)
        torch.manual_seed(args.seed)
        if core.rt.d.type == 'cuda':
            torch.cuda.reset_peak_memory_stats(core.rt.d)
        torch.use_deterministic_algorithms(True)
        model = Factor117(vocabulary, core.engine.academy).to(core.rt.d)
        model.entity_words = set(entity_words)
        selection_parse, curves_parse, count_parse = _train_parse(
            core, model, pools, dev, study_combos, arm_folder, args, emit, arm)
        if selection_parse is None:
            raise RuntimeError(f'No parse checkpoint was selected for {arm}')
        active = restore(Path(selection_parse['path']), core,
                         selection_parse['sha256'])[0]
        teacher = restore(Path(selection_parse['path']), core,
                          selection_parse['sha256'])[0]
        for parameter in teacher.parameters():
            parameter.requires_grad_(False)
        teacher.eval()
        # Continue from the selected parser for reverse realization; model is
        # trained jointly on parse conference/replay during reverse phase.
        selection_reverse, curves_reverse, count_reverse = _train_reverse(
            core, active, pools, dev, study_combos, arm_folder, args, emit, arm)
        if selection_reverse is None:
            raise RuntimeError(f'No reverse checkpoint was selected for {arm}')
        selected = restore(Path(selection_reverse['path']), core,
                           selection_reverse['sha256'])[0]
        dev_beam = evaluate_beam(selected, selected, dev, study_combos,
                                 width=args.beam)
        if not core.unchanged():
            raise ValueError('Frozen historical cognition changed')
        arm_result = dict(
            status='TRAINED_DIAGNOSTIC', teacher_calls=0, arm=arm,
            steps_per_stage=args.updates,
            selection_parse=selection_parse,
            selection_reverse=selection_reverse,
            study_combos=[list(item) for item in study_combos],
            curves_parse=curves_parse, curves_reverse=curves_reverse,
            exposure=dict(parse=dict(count_parse), reverse=dict(count_reverse)),
            exam=seal['exam']['sha256'],
            study_rows=len(study), pair_count=len(pair_list),
            entity_words=entity_words, dev_beam=dev_beam,
            recipe=dict(
                model='NEXUS-117R1 hierarchical type 128x2',
                arm=arm,
                curriculum=('identity_positive -> which_entity_contrast -> full_study'
                            if arm == 'curriculum' else 'full_study_shuffled'),
                category_supervision=(
                    'type/item category heads on raw token features; shared '
                    'category embeddings in realization context'),
                type_categories=list(TYPE_CATEGORY_LABELS),
                item_categories=list(ITEM_CATEGORY_LABELS),
                held_out=seal.get('held_out')),
            training_pid=os.getpid(), peak_process_bytes=memory_peak(),
            peak_cuda_bytes=(torch.cuda.max_memory_allocated(core.rt.d)
                             if core.rt.d.type == 'cuda' else None))
        write(arm_folder / 'training.json', arm_result)
        write(arm_folder / 'manifest.json', dict(
            version=VERSION, arm=arm, parent_sha256=PARENT_SHA,
            source={p.name: sha(p) for p in Path(__file__).resolve().parent.iterdir()
                    if p.suffix in ('.py', '.md')},
            study_sha256=seal['study']['sha256'],
            development_sha256=seal['development']['sha256'],
            exam_sha256=seal['exam']['sha256']))
        results[arm] = {k: arm_result[k] for k in (
            'status', 'arm', 'steps_per_stage', 'selection_parse',
            'selection_reverse', 'study_rows', 'pair_count', 'dev_beam', 'recipe',
            'training_pid', 'peak_process_bytes', 'peak_cuda_bytes')}
    return dict(status='TRAINED_DIAGNOSTIC', teacher_calls=0,
                arms=results, exam=seal['exam']['sha256'],
                study_combos=[list(item) for item in study_combos],
                study_rows=len(study), pair_count=len(pair_list),
                entity_words=entity_words)
