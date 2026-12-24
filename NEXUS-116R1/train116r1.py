"""NEXUS-116R1 decomposed faithful realization training.

Base realizer: semantic frame with polarity normalized to positive -> positive surface.
Polarity edit: positive surface + @polarity @negative -> negative surface.
Both tasks share the single 128x2 transducer; parser replay protects NEXUS-115 parse.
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
from model113 import build_vocabulary, entity_vocabulary, semantic_key, tokenize
from epistemic114r1 import frame_mismatch
from model116r1 import Factor116R1, parse_metrics
from realizer116 import evaluate_composed, greedy_evaluate, sequence_loss
from train113r1 import (_attribute_floor, _batch_factor_labels, _pair_invariance,
                        _pairs_from_study, _supervised_contrastive)


VERSION = 'NEXUS-116R1'
STEPS = (64, 128, 256, 512)
LR = 1e-4
BATCH = 16
WARMUP = 32
BASE_BATCH = 8
EDIT_BATCH = 8
STD_REVERSE_BATCH = 4
PARSE_WEIGHT = 1.0
BASE_WEIGHT = 1.0
EDIT_WEIGHT = 1.0
STD_REVERSE_WEIGHT = 0.25
CONTRASTIVE_WEIGHT = 0.10
INVARIANCE_WEIGHT = 0.15
TEMPERATURE = 0.15


def _restore_record(path, core, expected, versions, error):
    digest = sha(path)
    receipt = path.with_suffix('.sha256').read_text(encoding='ascii').strip()
    if digest != receipt or (expected is not None and digest != expected):
        raise ValueError(f'Checkpoint integrity mismatch: {path}')
    record = torch.load(path, map_location='cpu', weights_only=True)
    if record.get('version') not in versions or record.get('parent') != PARENT_SHA:
        raise ValueError(error)
    model = Factor116R1(record['vocabulary'], core.engine.academy)
    model.entity_words = set(record.get('entity_words', []))
    model = model.to(core.rt.d)
    model.load_state_dict(record['weights'], strict=True)
    model.eval()
    return model, record


def restore(path, core, expected=None):
    return _restore_record(path, core, expected, (VERSION,),
                           'Unexpected NEXUS-116R1 checkpoint ancestry')


def restore_source(path, core, expected=None):
    return _restore_record(path, core, expected, ('NEXUS-115',),
                           'Expected a NEXUS-115 source checkpoint')


def _predicate_floor(details):
    classes = details.get('by_predicate_class', {})
    values = [bucket['parse_exact'] / max(1, bucket['total'])
              for bucket in classes.values() if bucket.get('total')]
    return min(values) if values else 1.0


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
          best, selection, recipe, preferred, source):
    path = folder / name
    with path.open('xb') as handle:
        torch.save(dict(
            version=VERSION, parent=PARENT_SHA, kind='factor', stage='composed',
            vocabulary=model.vocab,
            entity_words=sorted(model.entity_words),
            weights=model.state_dict(), optimizer=optimizer.state_dict(),
            rng=rng(core.rt.d), step=step, seed=args.seed,
            device=core.rt.d.type, curves=curves, rank=list(best),
            preferred=preferred, prior_selection=selection, recipe=recipe,
            source=source), handle)
    digest = sha(path)
    with path.with_suffix('.sha256').open('x', encoding='ascii') as handle:
        handle.write(digest + '\n')
    return path, digest


def fit(core, folder, prepared, source_fit_dir, args, emit):
    seal = load(prepared / 'seal.json')['partitions']
    for name in ('study', 'development'):
        if sha(prepared / f'{name}.json') != seal[name]['sha256']:
            raise ValueError(f'{name} seal mismatch')
    study = load(prepared / 'study.json')
    dev = load(prepared / 'development.json')
    study_combos = sorted({combo(row) for row in study})
    pair_list = _pairs_from_study(study)
    base_rows, edit_pairs = _training_sets(study)
    entity_words = entity_vocabulary(study)
    source_fit_dir = Path(source_fit_dir).resolve()
    source_run = load(source_fit_dir / 'training.json')
    source_parse = source_run['selection_parse']
    source_reverse = source_run['selection_reverse']
    active, _ = restore_source(Path(source_reverse['path']), core,
                               source_reverse['sha256'])
    anchor, _ = restore_source(Path(source_parse['path']), core,
                               source_parse['sha256'])
    active.entity_words = set(entity_words)
    anchor.entity_words = set(entity_words)
    for parameter in anchor.parameters():
        parameter.requires_grad_(False)
    anchor.eval()
    torch.manual_seed(args.seed)
    if core.rt.d.type == 'cuda':
        torch.cuda.reset_peak_memory_stats(core.rt.d)
    torch.use_deterministic_algorithms(True)
    optimizer = torch.optim.AdamW(active.parameters(), lr=LR)
    chooser = random.Random(args.seed + 116101)
    curves, selection, best = [], None, None
    count = Counter()
    recipe = dict(
        stage='composed', source_version='NEXUS-115',
        dim=128, layers=2, batch=BATCH, lr=LR, warmup=WARMUP,
        base_batch=BASE_BATCH, edit_batch=EDIT_BATCH,
        std_reverse_batch=STD_REVERSE_BATCH,
        parse_weight=PARSE_WEIGHT, base_weight=BASE_WEIGHT,
        edit_weight=EDIT_WEIGHT, std_reverse_weight=STD_REVERSE_WEIGHT,
        contrastive_weight=CONTRASTIVE_WEIGHT,
        invariance_weight=INVARIANCE_WEIGHT,
        mechanism=('base realizer from positive-normalized semantics + learned '
                   'positive->negative surface edit; parser replay protects parse'))
    for step in range(1, args.updates + 1):
        active.train()
        parse_batch = [chooser.choice(study) for _ in range(BATCH)]
        parts_list = [active.forward_parts(row) for row in parse_batch]
        parse_loss = torch.stack([parts['loss'] for parts in parts_list]).mean()
        reps_by_row = [parts['reps'] for parts in parts_list]
        labels = _batch_factor_labels(parse_batch, core.rt.d)
        factor_losses = []
        for factor_index in range(len(labels)):
            factor_reps = torch.stack([reps[factor_index] for reps in reps_by_row])
            factor_losses.append(_supervised_contrastive(
                factor_reps, labels[factor_index]))
        contrastive = torch.stack(factor_losses).mean()
        # pair invariance uses the first paired subset available in the batch
        paired_indices = []
        for index, row in enumerate(parse_batch):
            if row.get('pair_id') is not None:
                paired_indices.append(index)
        invariance = parse_loss.new_zeros(())
        if len(paired_indices) >= 2:
            paired_indices = paired_indices[:6]
            inv = parse_loss.new_zeros(())
            for left, right in zip(paired_indices[::2], paired_indices[1::2]):
                for f in (0, 1, 2):
                    inv = inv + (1.0 - torch.nn.functional.cosine_similarity(
                        reps_by_row[left][f], reps_by_row[right][f], dim=-1))
            invariance = inv / max(1, (len(paired_indices) // 2) * 3)
        std_rows = [chooser.choice(study) for _ in range(STD_REVERSE_BATCH)]
        std_reverse = torch.stack([reverse_loss(active, row)
                                   for row in std_rows]).mean()
        base_batch = [chooser.choice(base_rows) for _ in range(BASE_BATCH)]
        base_loss = torch.stack([
            sequence_loss(active, active.semantic_tokens(row), row['text'],
                          active.factor_context(row))
            for row in base_batch]).mean()
        edit_samples = [chooser.choice(edit_pairs) for _ in range(EDIT_BATCH)]
        edit_loss = torch.stack([
            sequence_loss(
                active,
                ['@polarity', '@negative', *tokenize(pos['text'])],
                neg['text'], active.factor_context(neg))
            for pos, neg in edit_samples]).mean()
        loss = (PARSE_WEIGHT * parse_loss
                + BASE_WEIGHT * base_loss
                + EDIT_WEIGHT * edit_loss
                + STD_REVERSE_WEIGHT * std_reverse
                + CONTRASTIVE_WEIGHT * contrastive
                + INVARIANCE_WEIGHT * invariance)
        if not torch.isfinite(loss):
            raise RuntimeError(f'Nonfinite composed loss at update {step}')
        optimizer.zero_grad(set_to_none=True)
        loss.backward()
        norm = torch.nn.utils.clip_grad_norm_(active.parameters(), 1.)
        lr = LR * min(1.0, step / WARMUP)
        for group in optimizer.param_groups:
            group['lr'] = lr
        optimizer.step()
        count['examples'] += len(parse_batch)
        if step == 1 or step % 32 == 0:
            emit('TRAIN_COMPOSED', step=step,
                 parse=float(parse_loss.detach()),
                 base_realize=float(base_loss.detach()),
                 edit_negate=float(edit_loss.detach()),
                 std_reverse=float(std_reverse.detach()),
                 contrastive=float(contrastive.detach()),
                 invariance=float(invariance.detach()),
                 total=float(loss.detach()), gradient=float(norm),
                 learning_rate=float(lr), groups=grads(active),
                 exposure=dict(count))
        if step not in STEPS:
            continue
        details = greedy_evaluate(active, dev, study_combos)
        worst_factor = min(details['intent_rate'], details['relation_rate'],
                           details['structure_rate'], details['polarity_rate'])
        rank = (details['parse_exact_rate'],
                details['novel_parse_exact_rate'],
                details['constraints_exact_rate'],
                _predicate_floor(details),
                _attribute_floor(details),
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
        path, digest = _save(folder, checkpoint_path.name, active, optimizer, core,
                             args, step, curves, best, selection, recipe, preferred,
                             dict(source_fit_dir=str(source_fit_dir),
                                  source_parse=source_parse,
                                  source_reverse=source_reverse))
        if preferred:
            selection = dict(step=step, path=str(path.resolve()), sha256=digest,
                             kind='factor', stage='composed', metrics=details)
        emit('DEVELOPMENT_COMPOSED', step=step, metrics=details,
             preferred=preferred)
    if selection is None:
        raise RuntimeError('No composed checkpoint was selected')
    selected = restore(Path(selection['path']), core, selection['sha256'])[0]
    dev_composed = evaluate_composed(selected, selected, dev, study_combos,
                                     width=args.beam)
    write(folder / 'dev-composed.json', dev_composed)
    if not core.unchanged():
        raise ValueError('Frozen historical cognition changed')
    return dict(
        status='TRAINED_DIAGNOSTIC', teacher_calls=0,
        steps_per_stage=args.updates, source_fit_dir=str(source_fit_dir),
        source_parse=source_parse, source_reverse=source_reverse,
        selection=selection,
        study_combos=[list(item) for item in study_combos],
        curves=curves, exposure=dict(composed=dict(count)),
        exam=seal['exam']['sha256'],
        study_rows=len(study), pair_count=len(pair_list),
        base_rows=len(base_rows), edit_pairs=len(edit_pairs),
        entity_words=entity_words, dev_composed=dev_composed,
        recipe=recipe,
        training_pid=os.getpid(), peak_process_bytes=memory_peak(),
        peak_cuda_bytes=(torch.cuda.max_memory_allocated(core.rt.d)
                         if core.rt.d.type == 'cuda' else None))
