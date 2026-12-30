"""NEXUS-130 pair-invariance causal repair training arms.

Adapts the frozen NEXUS-116R1 decomposed-realization trainer read-only:
A bug_original: original random parse batch + buggy adjacent-row invariance
B no_invariance: same random batch as A, invariance weight zero
C correct_pairs: paired batch construction + correct positive/negative pairing
D deranged_pairs: same paired batch as C, deliberately mismatched partners
E paired_no_invariance: same paired batch as C/D, invariance weight zero

No historical source/checkpoint is modified; fresh NEXUS-130 checkpoints only.
"""

from collections import Counter
import hashlib
from pathlib import Path
import random

import torch
import torch.nn.functional as F

from cognition094 import PARENT_SHA
from corpus091r3 import load, sha, write
from corpus113 import CONSTRAINT_ATTRIBUTES, combo
from fit091r3 import grads, memory_peak
from model116r1 import Factor116R1, parse_metrics
from model113 import entity_vocabulary, semantic_key, tokenize
from realizer116 import evaluate_composed, greedy_evaluate, sequence_loss
from study091r4 import rng
from train113r1 import (
    _attribute_floor, _batch_factor_labels, _pairs_from_study,
    _supervised_contrastive,
)
from train116r1 import _predicate_floor, _training_sets, restore_source
from model110 import reverse_loss


VERSION = 'NEXUS-130'
ARMS = ('A', 'B', 'C', 'D', 'E')
ARM_DESCRIPTIONS = {
    'A': 'bug_original: random parse batch + buggy adjacent paired_indices invariance',
    'B': 'no_invariance: random parse batch, invariance weight 0',
    'C': 'correct_pairs: paired batch, correct positive/negative pair invariance',
    'D': 'deranged_pairs: paired batch, mismatched positive/negative partners',
    'E': 'paired_no_invariance: paired batch, invariance weight 0',
}
ARM_INVARIANCE_WEIGHT = {'A': 0.15, 'B': 0.0, 'C': 0.15, 'D': 0.15, 'E': 0.0}
PAIRED_ARMS = {'C', 'D', 'E'}
ALL_STEPS = (64, 128, 256, 512)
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
PAIRS_PER_BATCH = 4


def _restore_130(path, core, expected, error):
    digest = sha(path)
    receipt = path.with_suffix('.sha256').read_text(encoding='ascii').strip()
    if digest != receipt or (expected is not None and digest != expected):
        raise ValueError(f'Checkpoint integrity mismatch: {path}')
    record = torch.load(path, map_location='cpu', weights_only=True)
    if record.get('version') != VERSION or record.get('parent') != PARENT_SHA:
        raise ValueError(error)
    model = Factor116R1(record['vocabulary'], core.engine.academy)
    model.entity_words = set(record.get('entity_words', []))
    model = model.to(core.rt.d)
    model.load_state_dict(record['weights'], strict=True)
    model.eval()
    return model, record


def restore130(path, core, expected=None):
    return _restore_130(path, core, expected, 'Unexpected NEXUS-130 checkpoint ancestry')


def _save(folder, name, arm, model, optimizer, core, args, step, curves,
          best, selection, recipe, preferred, source):
    path = folder / name
    with path.open('xb') as handle:
        torch.save(dict(
            version=VERSION, parent=PARENT_SHA, kind='factor', stage='composed',
            arm=arm, vocabulary=model.vocab,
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


def pair_invariance(reps_by_row, pairs, factor_indices=(0, 1, 2)):
    if not pairs:
        return reps_by_row[0].new_zeros(())
    loss = reps_by_row[0].new_zeros(())
    for left, right in pairs:
        for factor_index in factor_indices:
            loss = loss + (1.0 - F.cosine_similarity(
                reps_by_row[left][factor_index],
                reps_by_row[right][factor_index], dim=-1))
    return loss / (len(pairs) * len(factor_indices))


def buggy_invariance(reps_by_row, parse_batch):
    paired_indices = []
    for index, row in enumerate(parse_batch):
        if row.get('pair_id') is not None:
            paired_indices.append(index)
    if len(paired_indices) < 2:
        return reps_by_row[0].new_zeros(())
    paired_indices = paired_indices[:6]
    inv = reps_by_row[0].new_zeros(())
    for left, right in zip(paired_indices[::2], paired_indices[1::2]):
        for factor_index in (0, 1, 2):
            inv = inv + (1.0 - F.cosine_similarity(
                reps_by_row[left][factor_index],
                reps_by_row[right][factor_index], dim=-1))
    return inv / max(1, (len(paired_indices) // 2) * 3)


def arm_invariance(arm, reps_by_row, parse_batch):
    if arm == 'A':
        return buggy_invariance(reps_by_row, parse_batch)
    if arm in ('B', 'E'):
        return reps_by_row[0].new_zeros(())
    if arm == 'C':
        pairs = [(2 * i, 2 * i + 1) for i in range(PAIRS_PER_BATCH)]
        return pair_invariance(reps_by_row, pairs)
    if arm == 'D':
        pairs = [(2 * i, 2 * ((i + 1) % PAIRS_PER_BATCH) + 1)
                 for i in range(PAIRS_PER_BATCH)]
        return pair_invariance(reps_by_row, pairs)
    raise ValueError(f'Unknown arm {arm}')


def fit_arm(core, folder, prepared, source_fit_dir, args, emit, arm):
    seal = load(prepared / 'seal.json')['partitions']
    for name in ('study', 'development', 'exam'):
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
    active.entity_words = set(entity_words)
    torch.manual_seed(args.seed)
    if core.rt.d.type == 'cuda':
        torch.cuda.reset_peak_memory_stats(core.rt.d)
    torch.use_deterministic_algorithms(True)
    optimizer = torch.optim.AdamW(active.parameters(), lr=LR)
    chooser = random.Random(args.seed + 116101)
    steps = [step for step in ALL_STEPS if step <= args.updates]
    if not steps or steps[-1] != args.updates:
        raise ValueError(f'Unsupported NEXUS-130 update budget: {args.updates}')
    curves, selection, best = [], None, None
    count = Counter()
    invariance_weight = ARM_INVARIANCE_WEIGHT[arm]
    recipe = dict(
        stage='composed', source_version='NEXUS-115', arm=arm,
        arm_description=ARM_DESCRIPTIONS[arm],
        dim=128, layers=2, batch=BATCH, lr=LR, warmup=WARMUP,
        base_batch=BASE_BATCH, edit_batch=EDIT_BATCH,
        std_reverse_batch=STD_REVERSE_BATCH,
        parse_weight=PARSE_WEIGHT, base_weight=BASE_WEIGHT,
        edit_weight=EDIT_WEIGHT, std_reverse_weight=STD_REVERSE_WEIGHT,
        contrastive_weight=CONTRASTIVE_WEIGHT,
        invariance_weight=invariance_weight,
        pairs_per_batch=PAIRS_PER_BATCH if arm in PAIRED_ARMS else 0,
        paired_batch=(arm in PAIRED_ARMS),
        mechanism=ARM_DESCRIPTIONS[arm])
    for step in range(1, args.updates + 1):
        active.train()
        if arm in PAIRED_ARMS:
            sampled_pairs = [chooser.choice(pair_list) for _ in range(PAIRS_PER_BATCH)]
            pair_rows = [row for pair in sampled_pairs for row in pair]
            regular_rows = [chooser.choice(study) for _ in range(BATCH - len(pair_rows))]
            parse_batch = pair_rows + regular_rows
        else:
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
        invariance = arm_invariance(arm, reps_by_row, parse_batch)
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
                + invariance_weight * invariance)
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
            emit('TRAIN_COMPOSED', arm=arm, step=step,
                 parse=float(parse_loss.detach()),
                 base_realize=float(base_loss.detach()),
                 edit_negate=float(edit_loss.detach()),
                 std_reverse=float(std_reverse.detach()),
                 contrastive=float(contrastive.detach()),
                 invariance=float(invariance.detach()),
                 total=float(loss.detach()), gradient=float(norm),
                 learning_rate=float(lr), groups=grads(active),
                 exposure=dict(count))
        if step not in steps:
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
        checkpoint_path = folder / f'{arm}-step-{step:04d}.pt'
        path, digest = _save(folder, checkpoint_path.name, arm, active, optimizer,
                             core, args, step, curves, best, selection, recipe,
                             preferred, dict(
                                 source_fit_dir=str(source_fit_dir),
                                 source_parse=source_parse,
                                 source_reverse=source_reverse))
        if preferred:
            selection = dict(step=step, path=str(path.resolve()), sha256=digest,
                             kind='factor', stage='composed', arm=arm,
                             metrics=details)
        emit('DEVELOPMENT_COMPOSED', arm=arm, step=step, metrics=details,
             preferred=preferred)
    if selection is None:
        raise RuntimeError(f'No composed checkpoint selected for arm {arm}')
    selected = restore130(Path(selection['path']), core, selection['sha256'])[0]
    dev_composed = evaluate_composed(selected, selected, dev, study_combos,
                                     width=args.beam)
    write(folder / 'dev-composed.json', dev_composed)
    if not core.unchanged():
        raise ValueError('Frozen historical cognition changed')
    return dict(
        status='TRAINED_DIAGNOSTIC', arm=arm, teacher_calls=0,
        steps_per_stage=args.updates, source_fit_dir=str(source_fit_dir),
        source_parse=source_parse, source_reverse=source_reverse,
        selection=selection, study_combos=[list(item) for item in study_combos],
        curves=curves, exposure=dict(composed=dict(count)),
        exam=seal['exam']['sha256'], study_rows=len(study),
        pair_count=len(pair_list), base_rows=len(base_rows),
        edit_pairs=len(edit_pairs), entity_words=sorted(entity_words),
        dev_composed=dev_composed, recipe=recipe,
        training_pid=__import__('os').getpid(),
        peak_process_bytes=memory_peak(),
        peak_cuda_bytes=(torch.cuda.max_memory_allocated(core.rt.d)
                         if core.rt.d.type == 'cuda' else None))
