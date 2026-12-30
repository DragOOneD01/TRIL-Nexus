"""NEXUS-117R2 hierarchical type curriculum + decomposed faithful realization.

Two matched arms:
  curriculum: all positive rows -> which_entity contrast -> full study,
              with stage allocation 1/4, 1/4, 1/2;
  direct:     full study from step 1.

The parse model is the NEXUS-117R1 Factor117 category model. The realization
phase reuses NEXUS-116R1's positive-normalized base realizer + learned
polarity edit, with parser replay protecting the selected parser. All data
are the same category-balanced NEXUS-117R1 splits.
"""

from collections import Counter
import os
import random
from pathlib import Path

import torch

from cognition094 import PARENT_SHA
from corpus091r3 import load, sha, write
from fit091r3 import grads, memory_peak
from study091r4 import rng
from corpus113 import CONSTRAINT_ATTRIBUTES, combo
from model110 import reverse_loss
from model113 import build_vocabulary, entity_vocabulary, tokenize
from train113r1 import (_attribute_floor, _batch_factor_labels, _pair_invariance,
                        _pairs_from_study, _supervised_contrastive)
from model117r2 import (Factor117R2, ITEM_CATEGORY_LABELS, TYPE_CATEGORY_LABELS,
                        parse_metrics, semantic_key)
from realizer117r2 import (evaluate_composed, greedy_evaluate, sequence_loss)


VERSION = 'NEXUS-117R2'
STEPS = (64, 128, 256, 512)
PARSE_LR = 3e-4
PARSE_WARMUP = 64
COMPOSE_LR = 1e-4
COMPOSE_WARMUP = 32
BATCH = 16
PAIRS_PER_BATCH = 4
BASE_BATCH = 8
EDIT_BATCH = 8
STD_REVERSE_BATCH = 4
A_CONTRASTIVE_WEIGHT = 0.15
A_INVARIANCE_WEIGHT = 0.25
CATEGORY_CONTRASTIVE_WEIGHT = 0.15
PARSE_WEIGHT = 1.0
BASE_WEIGHT = 1.0
EDIT_WEIGHT = 1.0
STD_REVERSE_WEIGHT = 0.25
COMPOSE_CONTRASTIVE_WEIGHT = 0.10
COMPOSE_INVARIANCE_WEIGHT = 0.15


def restore(path, core, expected=None):
    digest = sha(path)
    receipt = path.with_suffix('.sha256').read_text(encoding='ascii').strip()
    if digest != receipt or (expected is not None and digest != expected):
        raise ValueError(f'Checkpoint integrity mismatch: {path}')
    record = torch.load(path, map_location='cpu', weights_only=True)
    if record.get('version') != VERSION or record.get('parent') != PARENT_SHA:
        raise ValueError('Unexpected NEXUS-117R2 checkpoint ancestry')
    model = Factor117R2(record['vocabulary'], core.engine.academy)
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
    # R2 fix: include every positive study row in identity/category grounding,
    # especially positive therein rows (template 10), before contrast/full.
    identity = [row for row in study if row.get('polarity') == '@positive']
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
    stage_end = max(1, updates // 4)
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


def _training_sets(study):
    base_rows = [row for row in study if row['polarity'] == '@positive']
    groups = {}
    for row in study:
        pair_id = row.get('pair_id')
        if pair_id is not None:
            groups.setdefault(pair_id, []).append(row)
    edit_pairs = []
    for pair_id in sorted(groups):
        group = groups[pair_id]
        pos = next((row for row in group if row['polarity'] == '@positive'), None)
        neg = next((row for row in group if row['polarity'] == '@negative'), None)
        if pos is None or neg is None:
            raise ValueError(f'Pair {pair_id} lacks polarity partner')
        edit_pairs.append((pos, neg))
    if not base_rows or not edit_pairs:
        raise ValueError('Missing base or edit training pairs')
    return base_rows, edit_pairs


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
    optimizer = torch.optim.AdamW(model.parameters(), lr=PARSE_LR)
    chooser = random.Random(args.seed + 117101)
    curves, selection, best = [], None, None
    count = Counter()
    recipe = dict(
        stage='parse', arm=arm, dim=128, layers=2, batch=BATCH, lr=PARSE_LR,
        warmup=PARSE_WARMUP, pairs_per_batch=PAIRS_PER_BATCH,
        contrastive_weight=A_CONTRASTIVE_WEIGHT,
        invariance_weight=A_INVARIANCE_WEIGHT,
        category_contrastive_weight=CATEGORY_CONTRASTIVE_WEIGHT,
        curriculum=('all_positive -> which_entity_contrast -> full_study (1/4,1/4,1/2)'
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
        invariance = (_pair_invariance(reps_by_row, pairs_count)
                      if pairs_count else forward.new_zeros(()))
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
        lr = PARSE_LR * min(1.0, step / PARSE_WARMUP)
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


def _train_compose(core, model, pools, dev, study_combos, folder, args, emit, arm):
    optimizer = torch.optim.AdamW(model.parameters(), lr=COMPOSE_LR)
    chooser = random.Random(args.seed + 117202)
    curves, selection, best = [], None, None
    count = Counter()
    recipe = dict(
        stage='composed', arm=arm, dim=128, layers=2, batch=BATCH,
        lr=COMPOSE_LR, warmup=COMPOSE_WARMUP, pairs_per_batch=PAIRS_PER_BATCH,
        base_batch=BASE_BATCH, edit_batch=EDIT_BATCH,
        std_reverse_batch=STD_REVERSE_BATCH,
        parse_weight=PARSE_WEIGHT, base_weight=BASE_WEIGHT,
        edit_weight=EDIT_WEIGHT, std_reverse_weight=STD_REVERSE_WEIGHT,
        contrastive_weight=COMPOSE_CONTRASTIVE_WEIGHT,
        invariance_weight=COMPOSE_INVARIANCE_WEIGHT,
        category_contrastive_weight=CATEGORY_CONTRASTIVE_WEIGHT,
        mechanism=('positive-normalized base realizer + learned '
                   'positive->negative polarity edit; parser replay protects parse'),
        curriculum=('all_positive -> which_entity_contrast -> full_study (1/4,1/4,1/2)'
                    if arm == 'curriculum' else 'full_study_shuffled'),
        selection='category-aware composed selection')
    for step in range(1, args.updates + 1):
        model.train()
        pool, pair_list = _pool_for_step(arm, step, args.updates, pools)
        parse_batch, pairs_count = _sample_batch(pool, pair_list, chooser)
        parts_list = [model.forward_parts(row) for row in parse_batch]
        parse_loss = torch.stack([parts['loss'] for parts in parts_list]).mean()
        reps_by_row = [parts['reps'] for parts in parts_list]
        labels = _batch_factor_labels(parse_batch, core.rt.d)
        factor_losses = []
        for factor_index in range(len(labels)):
            factor_reps = torch.stack([reps[factor_index] for reps in reps_by_row])
            factor_losses.append(_supervised_contrastive(
                factor_reps, labels[factor_index]))
        contrastive = torch.stack(factor_losses).mean()
        invariance = (_pair_invariance(reps_by_row, pairs_count)
                      if pairs_count else parse_loss.new_zeros(()))
        type_contrast = _category_contrastive(parts_list, 'type_category', TYPE_CATEGORY_LABELS)
        item_contrast = _category_contrastive(parts_list, 'item_category', ITEM_CATEGORY_LABELS)
        positive_pool = [row for row in pool if row.get('polarity') == '@positive']
        if not positive_pool:
            raise RuntimeError(f'Empty positive pool for {arm} at step {step}')
        base_batch = [chooser.choice(positive_pool) for _ in range(BASE_BATCH)]
        base_loss = torch.stack([
            sequence_loss(model, model.semantic_tokens(row), row['text'],
                          model.factor_context(row))
            for row in base_batch]).mean()
        edit_samples = []
        if pair_list:
            edit_samples = [chooser.choice(pair_list) for _ in range(EDIT_BATCH)]
            edit_loss = torch.stack([
                sequence_loss(
                    model,
                    ['@polarity', '@negative', *tokenize(pos['text'])],
                    neg['text'], model.factor_context(neg))
                for pos, neg in edit_samples]).mean()
        else:
            edit_loss = parse_loss.new_zeros(())
        std_rows = [chooser.choice(pool) for _ in range(STD_REVERSE_BATCH)]
        std_reverse = torch.stack([
            reverse_loss(model, row) for row in std_rows]).mean()
        loss = (PARSE_WEIGHT * parse_loss
                + BASE_WEIGHT * base_loss
                + EDIT_WEIGHT * edit_loss
                + STD_REVERSE_WEIGHT * std_reverse
                + COMPOSE_CONTRASTIVE_WEIGHT * contrastive
                + COMPOSE_INVARIANCE_WEIGHT * invariance
                + CATEGORY_CONTRASTIVE_WEIGHT * (type_contrast + item_contrast))
        if not torch.isfinite(loss):
            raise RuntimeError(f'Nonfinite composed loss at update {step}')
        optimizer.zero_grad(set_to_none=True)
        loss.backward()
        norm = torch.nn.utils.clip_grad_norm_(model.parameters(), 1.)
        lr = COMPOSE_LR * min(1.0, step / COMPOSE_WARMUP)
        for group in optimizer.param_groups:
            group['lr'] = lr
        optimizer.step()
        count['parse_examples'] += len(parse_batch)
        count['base_examples'] += len(base_batch)
        count['edit_examples'] += len(edit_samples)
        count['std_reverse_examples'] += len(std_rows)
        if step == 1 or step % 32 == 0:
            emit('TRAIN_COMPOSE', dict(
                arm=arm, step=step,
                parse_replay=float(parse_loss.detach()),
                base_realize=float(base_loss.detach()),
                edit_negate=float(edit_loss.detach()),
                std_reverse=float(std_reverse.detach()),
                contrastive=float(contrastive.detach()),
                invariance=float(invariance.detach()),
                type_contrast=float(type_contrast.detach()),
                item_contrast=float(item_contrast.detach()),
                total=float(loss.detach()), gradient=float(norm),
                learning_rate=float(lr), groups=grads(model),
                exposure=dict(count)))
        if step not in STEPS:
            continue
        details = greedy_evaluate(model, dev, study_combos)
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
                details['realize_faithful_rate'],
                details['novel_realize_faithful_rate'],
                details['realize_semantic_rate'],
                details['novel_realize_semantic_rate'],
                step)
        preferred = best is None or rank > best
        if preferred:
            best = rank
        curves.append(dict(step=step, metrics=details))
        checkpoint_path = folder / f'composed-step-{step:04d}.pt'
        path, digest = _save(folder, checkpoint_path.name, model, optimizer, core,
                             args, step, curves, best, selection, 'composed', recipe,
                             preferred, arm)
        if preferred:
            selection = dict(step=step, path=str(path.resolve()), sha256=digest,
                             kind='factor', stage='composed', arm=arm, metrics=details)
        emit('DEVELOPMENT_COMPOSE', dict(arm=arm, step=step, metrics=details,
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
        model = Factor117R2(vocabulary, core.engine.academy).to(core.rt.d)
        model.entity_words = set(entity_words)
        selection_parse, curves_parse, count_parse = _train_parse(
            core, model, pools, dev, study_combos, arm_folder, args, emit, arm)
        if selection_parse is None:
            raise RuntimeError(f'No parse checkpoint was selected for {arm}')
        active = restore(Path(selection_parse['path']), core,
                         selection_parse['sha256'])[0]
        selection_reverse, curves_reverse, count_reverse = _train_compose(
            core, active, pools, dev, study_combos, arm_folder, args, emit, arm)
        if selection_reverse is None:
            raise RuntimeError(f'No composed checkpoint was selected for {arm}')
        selected = restore(Path(selection_reverse['path']), core,
                           selection_reverse['sha256'])[0]
        dev_composed = evaluate_composed(selected, selected, dev, study_combos,
                                         width=args.beam)
        dev_composed['parse_active'] = parse_metrics(selected, dev, study_combos)
        dev_composed['parse_teacher'] = dev_composed['parse_active']
        if not core.unchanged():
            raise ValueError('Frozen historical cognition changed')
        arm_result = dict(
            status='TRAINED_DIAGNOSTIC', teacher_calls=0, arm=arm,
            steps_per_stage=args.updates,
            selection_parse=selection_parse,
            selection_reverse=selection_reverse,
            study_combos=[list(item) for item in study_combos],
            curves_parse=curves_parse, curves_reverse=curves_reverse,
            exposure=dict(parse=dict(count_parse), composed=dict(count_reverse)),
            exam=seal['exam']['sha256'],
            study_rows=len(study), pair_count=len(pair_list),
            entity_words=entity_words, dev_beam=dev_composed,
            recipe=dict(
                model='NEXUS-117R2 hierarchical type 128x2 + decomposed realizer',
                arm=arm,
                curriculum=('all_positive -> which_entity_contrast -> full_study (1/4,1/4,1/2)'
                            if arm == 'curriculum' else 'full_study_shuffled'),
                category_supervision=(
                    'type/item category heads on raw token features; shared '
                    'category embeddings in realization context'),
                realization=(
                    'NEXUS-116R1 decomposed positive base + learned polarity edit'),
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
