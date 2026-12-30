"""NEXUS-136 concept-grounded training: 2 curriculum arms x 2 HRL modes.

HRL mode:
- frozen: historical native HRL/Frontier remains frozen and read-only; no new
  HRL adapter is trained; model objective ranks choose top-1.
- trainable: historical native core remains frozen/verified unchanged, while a
  new NEXUS-136 HRL grounding adapter is trained jointly to rerank candidate
  objectives.  No historical core weight is modified.

Curriculum arms:
- concept_first: concept facts first, then simple sentence/objective forms,
  then alternate expressions/full composition;
- direct: all training data uniformly from step 1.

Correct expected objectives/answers are evaluator-only at exam time; training
uses authored curriculum labels.  Loss/gradient are telemetry only; checkpoint
selection uses dev objective/native-answer behavior.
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
from model136 import (
    Factor136, HRLAdapter, build_vocabulary, ACTION_CONCEPTS, OBJECT_CONCEPTS,
    ATTRIBUTE_CONCEPTS,
)
from corpus136 import CONCEPT_IDS


VERSION = 'NEXUS-136'
STEPS = (256, 512, 1024, 2048)
LR = 3e-4
BATCH = 16
WARMUP = 64
DIM = 128
LAYERS = 2
HEADS = 4
FF_DIM = 256
DROPOUT = 0.10
ADAPTER_HIDDEN = 64
ARMS = (
    ('concept_first', 'frozen'),
    ('concept_first', 'trainable'),
    ('direct', 'frozen'),
    ('direct', 'trainable'),
)


def restore(path, core):
    path = Path(path).resolve()
    digest = sha(path)
    receipt = path.with_suffix('.sha256').read_text(encoding='ascii').strip()
    if digest != receipt:
        raise ValueError(f'Checkpoint integrity mismatch: {path}')
    record = torch.load(path, map_location='cpu', weights_only=True)
    if record.get('version') != VERSION or record.get('parent') != PARENT_SHA:
        raise ValueError('Unexpected NEXUS-136 checkpoint ancestry')
    model = Factor136(
        record['vocabulary'], dim=record['dim'], layers=record['layers'],
        heads=record['heads'], ff_dim=record['ff_dim'],
        dropout=record['dropout'])
    model = model.to(core.rt.d)
    model.load_state_dict(record['weights'], strict=True)
    model.eval()
    for parameter in model.parameters():
        parameter.requires_grad_(False)
    adapter = None
    if record['hrl_mode'] == 'trainable':
        adapter = HRLAdapter(4 * record['dim'] + 5, ADAPTER_HIDDEN).to(core.rt.d)
        adapter.load_state_dict(record['adapter'], strict=True)
        adapter.eval()
        for parameter in adapter.parameters():
            parameter.requires_grad_(False)
    return model, adapter, record


def _save(folder, name, model, adapter, optimizer, core, args, record,
          step, curves, best, selection, preferred):
    path = folder / name
    with path.open('xb') as handle:
        torch.save(dict(
            version=VERSION, parent=PARENT_SHA,
            arm=record['arm'], curriculum=record['curriculum'],
            hrl_mode=record['hrl_mode'],
            vocabulary=model.vocab, concept_ids=record['concept_ids'],
            dim=model.dim, layers=LAYERS, heads=HEADS, ff_dim=FF_DIM,
            dropout=DROPOUT,
            weights=model.state_dict(),
            adapter=(adapter.state_dict() if adapter is not None else None),
            optimizer=optimizer.state_dict(), rng=rng(core.rt.d),
            step=step, seed=args.seed, device=core.rt.d.type,
            curves=curves, rank=list(best), preferred=preferred,
            prior_selection=selection, recipe=record['recipe']), handle)
    digest = sha(path)
    with path.with_suffix('.sha256').open('x', encoding='ascii') as handle:
        handle.write(digest + '\n')
    return path, digest


def _native_evaluate(core, row, objective):
    statement = objective.get('op') in ('add', 'sub')
    world = [dict(op) for op in row['world']]
    trial = core.try_native([objective], world, statement)
    if 'plan' not in trial:
        return dict(executed=False, answer=None, status=None,
                    issue=trial.get('issue'))
    core.explore([trial])
    native = trial.get('native') or {}
    return dict(
        executed=native.get('status') == 'EXECUTED',
        answer=native.get('answer'), status=native.get('status'),
        issue=trial.get('issue'))


def select_objective(model, adapter, text, hrl_mode, top_k=6):
    candidates = model.top_candidates(text, top_k=top_k)
    if not candidates:
        return None, [], []
    if hrl_mode == 'trainable' and adapter is not None:
        features = torch.stack([item['feature'] for item in candidates])
        with torch.no_grad():
            scores = adapter(features)
        best = int(torch.argmax(scores).item())
    else:
        best = max(range(len(candidates)),
                   key=lambda index: candidates[index]['score'])
    return candidates[best]['frame']['objective'], candidates[best], candidates


def evaluate_rows(core, model, adapter, rows, hrl_mode):
    counts = Counter()
    details = []
    for row in rows:
        objective, chosen, candidates = select_objective(
            model, adapter, row['text'], hrl_mode)
        exact = objective == row['expected_objective']
        native = (_native_evaluate(core, row, objective)
                  if objective is not None else
                  dict(executed=False, answer=None, status=None))
        answer_ok = bool(native['executed']
                         and native['answer'] == row['expected_answer'])
        counts['total'] += 1
        counts['objective_exact'] += int(exact)
        counts['native_executed'] += int(native['executed'])
        counts['answer_correct'] += int(answer_ok)
        details.append(dict(
            id=row['id'], text=row['text'], expected=row['expected_objective'],
            selected=objective, objective_exact=exact,
            native_status=native['status'], native_answer=native['answer'],
            expected_answer=row['expected_answer'], answer_correct=answer_ok,
            candidate_count=len(candidates)))
    total = max(1, counts['total'])
    return dict(
        total=counts['total'],
        objective_exact=counts['objective_exact'],
        objective_exact_rate=counts['objective_exact'] / total,
        native_executed=counts['native_executed'],
        native_executed_rate=counts['native_executed'] / total,
        answer_correct=counts['answer_correct'],
        answer_correct_rate=counts['answer_correct'] / total,
        details=details)


def _adapter_loss(adapter, model, out, rows, chooser):
    device = model.device
    targets = out['target']
    batch = len(rows)
    action = targets['action'].clone()
    item = targets['item'].clone()
    attribute = targets['attribute'].clone()
    owner = targets['owner'].clone()
    quantity = targets['quantity'].clone()
    wrong_action = action.clone()
    wrong_item = item.clone()
    wrong_attribute = attribute.clone()
    wrong_owner = owner.clone()
    wrong_quantity = quantity.clone()
    for index, row in enumerate(rows):
        field = chooser.choice(
            ('action', 'item', 'attribute', 'owner', 'quantity'))
        if field == 'action':
            wrong_action[index] = (action[index] + 1) % len(ACTION_CONCEPTS)
        elif field == 'item':
            wrong_item[index] = (item[index] + 1) % len(OBJECT_CONCEPTS)
        elif field == 'attribute':
            wrong_attribute[index] = (
                attribute[index] + 1) % len(ATTRIBUTE_CONCEPTS)
        elif field == 'owner':
            length = max(1, len(out['tokens'][index]))
            if length > 1:
                wrong_owner[index] = (owner[index] + 1) % length
        else:
            wrong_quantity[index] = (
                quantity[index] + 1) % (out['max_len'] + 1)
    gold_feature = model.feature_batch(
        out, action, item, attribute, owner.clamp(max=out['max_len'] - 1),
        quantity)
    wrong_feature = model.feature_batch(
        out, wrong_action, wrong_item, wrong_attribute,
        wrong_owner.clamp(max=out['max_len'] - 1), wrong_quantity)
    gold_score = adapter(gold_feature)
    wrong_score = adapter(wrong_feature)
    return F.relu(0.25 - (gold_score - wrong_score)).mean()


def _sample(curriculum, step, updates, rng_obj, sentences, concepts):
    stage1 = [row for row in sentences if row['stage'] == 1]
    stage2 = [row for row in sentences if row['stage'] == 2]
    if curriculum == 'concept_first':
        phase = step / max(1, updates)
        if phase <= 0.25:
            n_concept = 8
            sentence_pool = stage1
        elif phase <= 0.50:
            n_concept = 4
            sentence_pool = stage1 + stage2
        else:
            n_concept = 3
            sentence_pool = sentences
    else:
        n_concept = 3
        sentence_pool = sentences
    concept_rows = [rng_obj.choice(concepts) for _ in range(n_concept)]
    sentence_rows = [rng_obj.choice(sentence_pool)
                     for _ in range(BATCH - n_concept)]
    return sentence_rows, concept_rows


def fit(core, folder, prepared, args, emit):
    seal = load(prepared / 'seal.json')['partitions']
    for name in ('study', 'development'):
        if sha(prepared / f'{name}.json') != seal[name]['sha256']:
            raise ValueError(f'{name} seal mismatch')
    study = load(prepared / 'study.json')
    dev = load(prepared / 'development.json')
    sentences = [row for row in study if row['kind'] == 'sentence']
    concepts = [row for row in study if row['kind'] == 'concept']
    vocabulary = build_vocabulary(study)
    dev_selection_rows = dev[::3]
    torch.use_deterministic_algorithms(True)
    if core.rt.d.type == 'cuda':
        torch.cuda.reset_peak_memory_stats(core.rt.d)
    selections = {}
    curves_by_arm = {}
    exposure = {}
    for arm_index, (curriculum, hrl_mode) in enumerate(ARMS):
        arm = f'{curriculum}-{hrl_mode}'
        arm_folder = folder / 'arms' / arm
        arm_folder.mkdir(parents=True, exist_ok=False)
        seed = args.seed + arm_index * 1009
        torch.manual_seed(seed)
        model = Factor136(
            vocabulary, dim=DIM, layers=LAYERS, heads=HEADS,
            ff_dim=FF_DIM, dropout=DROPOUT).to(core.rt.d)
        adapter = (HRLAdapter(4 * DIM + 5, ADAPTER_HIDDEN).to(core.rt.d)
                   if hrl_mode == 'trainable' else None)
        parameters = list(model.parameters())
        if adapter is not None:
            parameters += list(adapter.parameters())
        optimizer = torch.optim.AdamW(parameters, lr=LR)
        chooser = random.Random(seed + 136001)
        record = dict(
            arm=arm, curriculum=curriculum, hrl_mode=hrl_mode,
            concept_ids=list(CONCEPT_IDS),
            recipe=dict(
                curriculum=curriculum, hrl_mode=hrl_mode,
                concept_memory='learned prototypes + relation facts',
                lexical_association='token states -> concept prototypes',
                hrl='frozen native core' if hrl_mode == 'frozen'
                    else 'frozen native core + trainable NEXUS-136 grounding adapter',
                dim=DIM, layers=LAYERS, heads=HEADS, ff_dim=FF_DIM,
                dropout=DROPOUT, batch=BATCH, lr=LR, warmup=WARMUP,
                budget=args.updates,
                selection='dev objective exact + native executed + answer correct; no loss'))
        curves, selection, best = [], None, None
        count = Counter()
        for step in range(1, args.updates + 1):
            model.train()
            if adapter is not None:
                adapter.train()
            sentence_rows, concept_rows = _sample(
                curriculum, step, args.updates, chooser, sentences, concepts)
            out = model.forward_batch(sentence_rows)
            losses = out['losses']
            model_loss = (
                losses['action'] + losses['item'] + losses['attribute']
                + losses['owner'] + losses['quantity']) / 5.0
            model_loss = model_loss + 0.5 * losses['lexicon']
            concept_loss = model.concept_loss_batch(concept_rows)
            total = model_loss + 0.5 * concept_loss
            adapter_term = None
            if adapter is not None:
                adapter_term = _adapter_loss(
                    adapter, model, out, sentence_rows, chooser)
                total = total + 0.5 * adapter_term
            if not torch.isfinite(total):
                raise RuntimeError(f'Nonfinite NEXUS-136 loss at {arm} step {step}')
            optimizer.zero_grad(set_to_none=True)
            total.backward()
            norm = torch.nn.utils.clip_grad_norm_(parameters, 1.0)
            lr = LR * min(1.0, step / WARMUP)
            for group in optimizer.param_groups:
                group['lr'] = lr
            optimizer.step()
            count['examples'] += BATCH
            if step == 1 or step % 64 == 0:
                emit('TRAIN', arm=arm, step=step,
                     model_loss=float(model_loss.detach()),
                     concept_loss=float(concept_loss.detach()),
                     adapter_loss=(None if adapter_term is None
                                   else float(adapter_term.detach())),
                     total=float(total.detach()), gradient=float(norm),
                     learning_rate=float(lr), groups=grads(model),
                     exposure=dict(count),
                     note='loss/gradient optimization telemetry only')
            if step not in STEPS:
                continue
            model.eval()
            if adapter is not None:
                adapter.eval()
            metrics = evaluate_rows(
                core, model, adapter, dev_selection_rows, hrl_mode)
            rank = (metrics['objective_exact_rate'],
                    metrics['native_executed_rate'],
                    metrics['answer_correct_rate'],
                    metrics['objective_exact'], step)
            preferred = best is None or rank > best
            if preferred:
                best = rank
            curves.append(dict(step=step, metrics=metrics))
            path, digest = _save(
                arm_folder, f'step-{step:04d}.pt', model, adapter,
                optimizer, core, args, record, step, curves, best,
                selection, preferred)
            if preferred:
                selection = dict(
                    arm=arm, curriculum=curriculum, hrl_mode=hrl_mode,
                    step=step, path=str(path.resolve()), sha256=digest,
                    metrics={key: value for key, value in metrics.items()
                             if key != 'details'})
            emit('DEVELOPMENT', arm=arm, step=step,
                 objective_exact=metrics['objective_exact'],
                 total=metrics['total'],
                 answer_correct=metrics['answer_correct'],
                 preferred=preferred)
        if selection is None:
            raise RuntimeError(f'No NEXUS-136 checkpoint selected for {arm}')
        selections[arm] = selection
        curves_by_arm[arm] = curves
        exposure[arm] = dict(count)
    if not core.unchanged():
        raise ValueError('Frozen historical cognition changed')
    return dict(
        status='TRAINED_DIAGNOSTIC', teacher_calls=0,
        steps_per_stage=args.updates,
        selections=selections,
        study_rows=len(study),
        sentence_rows=len(sentences),
        concept_rows=len(concepts),
        vocabulary_size=len(vocabulary),
        concept_ids=list(ACTION_CONCEPTS),
        curves=curves_by_arm,
        exposure=exposure,
        exam=seal['exam']['sha256'],
        recipe=dict(
            model='NEXUS-136 concept-grounded 128x2 + concept memory',
            arms=[f'{c}-{h}' for c, h in ARMS],
            budget=args.updates, batch=BATCH, lr=LR, warmup=WARMUP,
            selection='behavioral dev objective/native/answer; no loss',
            loss_use='optimization telemetry only',
            historical_core='unchanged'),
        training_pid=os.getpid(), peak_process_bytes=memory_peak(),
        peak_cuda_bytes=(torch.cuda.max_memory_allocated(core.rt.d)
                         if core.rt.d.type == 'cuda' else None))
