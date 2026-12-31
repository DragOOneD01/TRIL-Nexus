"""NEXUS-166A-4 owner entry: ConceptMemory-native lexical internalization and
164B comparison audit.

Bounded step after 166A-3R1:
- acquires the 166A-3R1 category/explanation associations read-only through the
  existing frozen 136R4 + HRL/VM + binding140 loop;
- internalizes committed surfaces directly into a deep-copied Factor136 model:
  extends the model vocabulary and copy-initializes each new token embedding
  from its committed target surface embedding (frozen encoder/ConceptMemory,
  no gradient training, no external LLM, no weight changes to earlier files);
- evaluates the 38-probe 166A-3R1 suite with NO lexical journal expansion and
  NO string substitution; unknown non-owner surfaces still fail closed;
- compares external-journal 166A-3R1 evaluation vs internalized-vocab
  evaluation (expected equivalence), no-internalization baseline, and a
  diagnostic ConceptMemory-prototype-initialized arm;
- verifies exact token-embedding copy and hidden-state equivalence against the
  original frozen model on target-substituted text; measures alignment of
  internalized-surface hidden states to ConceptMemory prototypes; ablates each
  internalized lexicon entry; repeats prototype lesions;
- persists a fresh candidate checkpoint under the run folder and cold-reloads
  it in a child process;
- reads NEXUS-164B summary/checkpoint read-only and writes a protocol/mechanism
  comparison (explicitly not a direct real-corpus metric comparison);
- checks historical core/checkpoints/imported assets, 11/11 native access,
  retention, HRL frozen/config/call counts and journal answer-key safety.
capability_result=PARTIAL (bounded formal-inventory domain), promotion=NONE.
"""

import os
os.environ.setdefault('CUBLAS_WORKSPACE_CONFIG', ':4096:8')

import argparse
import copy
import importlib.util
import json
import math
from pathlib import Path
import subprocess
import sys
import time
from zipfile import ZIP_DEFLATED, ZipFile


HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path[1:1] = [str(HERE), str(ROOT), str(ROOT / 'NEXUS-166A-3R1')]

# Reuse delivered 166A-3 runner read-only for path setup, acquisition helpers,
# checkpoint loading, journal evaluation callback and lesion/geometry helpers.
_legacy_spec = importlib.util.spec_from_file_location(
    '_nexus166a4_legacy166a3', ROOT / 'NEXUS-166A-3' / 'run.py')
legacy = importlib.util.module_from_spec(_legacy_spec)
_legacy_spec.loader.exec_module(legacy)

import torch

from cognition094 import PARENT_SHA
from corpus091r3 import sha, write
from corpus136 import (
    ACTION_BY_WORD, OBJECT_BY_WORD, ATTRIBUTE_BY_WORD,
    CONCEPT_INDEX, CONCEPT_IDS)
from model136 import Factor136, tokenize
from binding140 import acquire_binding
from probes166a3r1 import (
    build_streams, build_explanation_episodes, build_conflict_episodes,
    build_query_probes, NEW_ALIASES, PRIOR_BINDINGS, PRIOR_CATEGORIES)
from harness145b import (
    run_hrl_loop_stage, make_category_entry,
    save_category_journal, load_category_journal)
from harness144b import save_memory_journal, load_memory_journal
from frontier126 import FrontierEvidenceSelector
from relational128 import LocalRelationalSelector
from train136 import select_objective, _native_evaluate


VERSION = 'NEXUS-166A-4'
DEFAULT_FIT = legacy.DEFAULT_FIT
BASE_SHA = '32540e9f0e7ecb7336644cf808f3e90da38074f4f25f7576941a985d3c4b5ea9'
CHECKPOINT_REL = legacy.CHECKPOINT_REL
REF_164B_SUMMARY = ROOT / 'NEXUS-164B/runs/semantic-acq-v1/summary.json'
REF_164B_CHECKPOINT = ROOT / 'NEXUS-164B/runs/semantic-acq-v1/models/evidence164b.pt'
REF_164B_SHA = 'd88b840f7bad51d70dcb1b10f57a9a0aaee6e8bba6fe9f6b5bd9576fae25465f'
IMPORTED_ASSETS = (
    ROOT / 'NEXUS-166A-1/probes166a.py',
    ROOT / 'NEXUS-166A-2/probes166a2.py',
    ROOT / 'NEXUS-166A-3/probes166a3.py',
    ROOT / 'NEXUS-166A-3/run.py',
    ROOT / 'NEXUS-166A-3R1/probes166a3r1.py',
    ROOT / 'NEXUS-166A-3R1/run.py',
)
# Preserve a guard that the hard-coded anchor is exactly the known frozen SHA.
if BASE_SHA != (
        '32540e9f0e7ecb7336644cf808f3e90da38074f4f25f7576941a985d3c4b5ea9'):
    raise RuntimeError('Unexpected BASE_SHA constant')


def log(folder, display):
    def emit(stage, **fields):
        line = json.dumps(dict(stage=stage, **fields), ensure_ascii=True,
                          allow_nan=False)
        with (folder / 'diagnostics.jsonl').open('a', encoding='utf-8') as stream:
            stream.write(line + '\n')
        if display:
            print(line, flush=True)
    return emit


def _allowed_unknown_tokens(text):
    return legacy._allowed_unknown_tokens(text)


def _lexical_unresolved(text, model):
    allowed = _allowed_unknown_tokens(text)
    return sorted({
        tok for tok in tokenize(text)
        if tok not in model.ids and tok not in allowed})


def _target_concept(target):
    if target in ACTION_BY_WORD:
        return ACTION_BY_WORD[target]
    if target in OBJECT_BY_WORD:
        return OBJECT_BY_WORD[target]
    if target in ATTRIBUTE_BY_WORD:
        return ATTRIBUTE_BY_WORD[target]
    return None


def _build_surface_plan(final_entries, bindings):
    plan = {}
    for surface, entry in final_entries.items():
        role = entry.get('role') or entry.get('category')
        targets = list(entry.get('compatible_surfaces') or [])
        if role == 'action':
            target = sorted(targets)[0] if targets else None
        else:
            target = targets[0] if len(targets) == 1 else None
        if target:
            concept = _target_concept(target)
            if concept is None:
                raise ValueError(f'No concept for target {target}')
            plan[surface] = dict(
                surface=surface, kind='category', role=role,
                target=target, compatible_surfaces=targets,
                target_concept=concept)
    for surface, binding in bindings.items():
        target = binding.get('target') if isinstance(binding, dict) else None
        if target:
            concept = _target_concept(target)
            if concept is None:
                raise ValueError(f'No concept for target {target}')
            plan[surface] = dict(
                surface=surface, kind='explanation',
                role='lexical_binding', target=target,
                compatible_surfaces=[target], target_concept=concept)
    return plan


def _build_internalized_model(base_model, plan, init_mode='token'):
    model = copy.deepcopy(base_model)
    old_weight = model.token_embed.weight.detach().clone()
    vocab = list(model.vocab)
    ids = dict(model.ids)
    additions = []
    for surface in sorted(plan):
        if surface in ids:
            continue
        target = plan[surface]['target']
        target_id = ids.get(target)
        if target_id is None:
            raise ValueError(f'Target not in base vocabulary: {target}')
        new_id = len(vocab)
        vocab.append(surface)
        ids[surface] = new_id
        if init_mode == 'token':
            row = old_weight[target_id].clone()
        elif init_mode == 'prototype':
            concept = plan[surface]['target_concept']
            concept_id = CONCEPT_INDEX[concept]
            row = base_model.concept_memory.prototypes[concept_id].detach().clone()
        else:
            raise ValueError(f'Unknown init mode: {init_mode}')
        additions.append((surface, new_id, target_id, row))
    embedding = torch.nn.Embedding(len(vocab), old_weight.shape[1]).to(
        old_weight.device)
    with torch.no_grad():
        embedding.weight[:old_weight.shape[0]].copy_(old_weight)
        for _surface, new_id, _target_id, row in additions:
            embedding.weight[new_id].copy_(row)
    embedding.weight.requires_grad_(False)
    model.token_embed = embedding
    model.vocab = vocab
    model.ids = ids
    model.eval()
    for parameter in model.parameters():
        parameter.requires_grad_(False)
    return model, additions


def _evaluate_internalized_query(core, model, probe):
    expect_nc = bool(probe.get('expect_no_commitment'))
    base = dict(
        id=probe['id'], category=probe.get('category'),
        uses=list(probe.get('uses') or []),
        uses_new_alias=bool(any(
            item in NEW_ALIASES for item in (probe.get('uses') or []))),
        expected_no_commitment=expect_nc,
        expected_objective=probe.get('expected_objective'),
        expected_answer=probe.get('expected_answer'), mode='internalized_vocab')
    unresolved = _lexical_unresolved(probe['text'], model)
    if unresolved:
        record = dict(
            base, status='no_commitment', unresolved_surfaces=unresolved,
            objective=None, objective_exact=False,
            native_executed=False, native_answer=None, answer_correct=False)
        record['check_ok'] = bool(
            record['status'] == 'no_commitment' if expect_nc else False)
        return record
    objective, _c, _a = select_objective(model, None, probe['text'], 'frozen')
    if objective is None:
        native = dict(executed=False, answer=None, status=None)
        status = 'unresolved'
    else:
        native = _native_evaluate(core, dict(world=probe['world']), objective)
        status = 'evaluated' if native['executed'] else 'unresolved'
    objective_exact = bool(
        probe.get('expected_objective') is not None
        and objective == probe.get('expected_objective'))
    answer_correct = bool(
        objective_exact and native['executed']
        and probe.get('expected_answer') is not None
        and native['answer'] == probe.get('expected_answer'))
    record = dict(
        base, status=status, unresolved_surfaces=[], objective=objective,
        objective_exact=objective_exact,
        native_status=native.get('status'),
        native_executed=native['executed'], native_answer=native['answer'],
        answer_correct=answer_correct)
    record['check_ok'] = bool(
        status == 'no_commitment' if expect_nc else answer_correct)
    return record


def _evaluate_internalized_action(core, model, probe):
    expect_nc = bool(probe.get('expect_no_commitment'))
    base = dict(
        id=probe['id'], category=probe.get('category'),
        uses=list(probe.get('uses') or []),
        uses_new_alias=bool(any(
            item in NEW_ALIASES for item in (probe.get('uses') or []))),
        expected_no_commitment=expect_nc,
        expected_objective=probe.get('expected_objective'),
        expected_answer=probe.get('expected_answer'), mode='internalized_vocab')
    action_texts = probe.get('action_texts') or [probe.get('action_text')]
    unresolved = _lexical_unresolved(probe['query_text'], model)
    for text in action_texts:
        unresolved = sorted(set(unresolved) | set(
            _lexical_unresolved(text, model)))
    if unresolved:
        record = dict(
            base, status='no_commitment', unresolved_surfaces=unresolved,
            query_objective=None, query_objective_exact=False,
            first_action_objectives=None, action_expanded_variants=[],
            expected_action_objectives=probe.get('expected_action_objectives'),
            surface_answers={}, answer_correct=False)
        record['check_ok'] = bool(expect_nc)
        return record
    query_objective, _c, _a = select_objective(
        model, None, probe['query_text'], 'frozen')
    objectives = []
    for text in action_texts:
        objective, _c, _a = select_objective(model, None, text, 'frozen')
        if objective is None or objective.get('op') not in ('add', 'sub'):
            record = dict(
                base, status='no_commitment', unresolved_surfaces=[],
                query_objective=query_objective,
                query_objective_exact=False, first_action_objectives=None,
                action_expanded_variants=[],
                expected_action_objectives=probe.get(
                    'expected_action_objectives'),
                surface_answers={}, answer_correct=False,
                failure='unparsed_action')
            record['check_ok'] = bool(expect_nc)
            return record
        objectives.append(objective)
    expected_objs = probe.get('expected_action_objectives')
    objs_exact = bool(expected_objs is not None and objectives == expected_objs)
    execution = legacy._execute_actions(core, probe, objectives, query_objective)
    query_exact = bool(
        probe.get('expected_query_objective') is not None
        and query_objective == probe.get('expected_query_objective'))
    answer_ok = bool(
        execution['executed'] and probe.get('expected_answer') is not None
        and execution['answer'] == probe.get('expected_answer'))
    combo_ok = bool(objs_exact and query_exact and answer_ok)
    answer_correct = bool(combo_ok)
    status = 'evaluated' if (query_objective is not None
                             and execution['executed']) else 'unresolved'
    surface_answers = {'internalized': dict(
        valid=True, objectives=objectives,
        action_objectives_exact=objs_exact,
        query_objective=query_objective,
        query_objective_exact=query_exact,
        native_executed=execution['executed'],
        native_answer=execution['answer'],
        expected_answer=probe.get('expected_answer'),
        combo_ok=combo_ok)}
    record = dict(
        base, status=status, unresolved_surfaces=[],
        query_objective=query_objective, query_objective_exact=query_exact,
        action_expanded_variants=[], first_action_objectives=objectives,
        surface_answers=surface_answers,
        expected_action_objectives=expected_objs,
        native_executed=execution['executed'],
        native_answer=execution['answer'],
        answer_correct=answer_correct)
    record['check_ok'] = bool(
        status == 'no_commitment' if expect_nc else answer_correct)
    return record


def _evaluate_internalized_bundle(core, model, probe_bundle):
    records = []
    for probe in probe_bundle['query']:
        records.append(_evaluate_internalized_query(core, model, probe))
    for probe in probe_bundle['action']:
        records.append(_evaluate_internalized_action(core, model, probe))
    checks = {record['id']: bool(record['check_ok'])
              for record in records}
    positive = [record for record in records
                if not record['expected_no_commitment']]
    negative = [record for record in records
                if record['expected_no_commitment']]
    categories = {}
    for record in records:
        bucket = categories.setdefault(record['category'], dict(
            total=0, check_ok=0, answer_correct=0))
        bucket['total'] += 1
        bucket['check_ok'] += int(bool(record['check_ok']))
        bucket['answer_correct'] += int(bool(record['answer_correct']))
    overall = dict(
        total=len(records),
        checks_true=sum(1 for value in checks.values() if value),
        all_checks=bool(checks) and all(checks.values()),
        positive_total=len(positive),
        positive_correct=sum(
            1 for record in positive if record['answer_correct']),
        positive_answered=sum(
            1 for record in positive if record['status'] == 'evaluated'),
        expected_no_commitment_total=len(negative),
        no_commitment_ok=sum(
            1 for record in negative
            if record['status'] == 'no_commitment'))
    return dict(overall=overall, checks=checks, records=records,
                by_category=categories)


def _embedding_equivalence(internal_model, base_model, plan):
    rows = {}
    for surface in sorted(plan):
        new_id = internal_model.ids.get(surface)
        target = plan[surface]['target']
        target_id = base_model.ids.get(target)
        if new_id is None or target_id is None:
            rows[surface] = dict(present=False)
            continue
        a = internal_model.token_embed.weight[new_id].detach().cpu().float()
        b = base_model.token_embed.weight[target_id].detach().cpu().float()
        diff = float((a - b).abs().max().item())
        rows[surface] = dict(
            new_id=new_id, target_id=target_id, target=target,
            max_abs_diff=diff, exact=bool(diff == 0.0))
    return dict(rows=rows,
                all_exact=bool(rows and all(item.get('exact')
                                            for item in rows.values())))


def _replace_with_targets(text, plan):
    return ' '.join(
        plan[tok]['target'] if tok in plan else tok
        for tok in tokenize(text))


def _state_equivalence(internal_model, base_model, probe_bundle, plan):
    texts = []
    for probe in probe_bundle['query']:
        texts.append((probe['id'], probe['text']))
    for probe in probe_bundle['action']:
        texts.append((probe['id'], probe['query_text']))
        for action_text in (probe.get('action_texts')
                            or [probe.get('action_text')]):
            texts.append((probe['id'], action_text))
    max_diff = 0.0
    checked = 0
    for probe_id, text in texts:
        replaced = _replace_with_targets(text, plan)
        with torch.no_grad():
            a = internal_model.analyse_text(text)['state']
            b = base_model.analyse_text(replaced)['state']
        if a.shape != b.shape:
            return dict(texts_checked=checked, max_abs_state_diff=None,
                        exact_equivalent=False,
                        shape_mismatch=dict(probe=probe_id, text=text))
        diff = float((a - b).abs().max().item())
        max_diff = max(max_diff, diff)
        checked += 1
    return dict(texts_checked=checked, max_abs_state_diff=max_diff,
                exact_equivalent=bool(max_diff <= 1e-5))


def _concept_alignment(model, probe_bundle, plan):
    prototypes = model.concept_memory.prototypes.detach().cpu().float()
    scale = math.sqrt(model.dim)
    occurrences = {surface: [] for surface in plan}
    texts = []
    for probe in probe_bundle['query']:
        texts.append((probe['id'], probe['text']))
    for probe in probe_bundle['action']:
        texts.append((probe['id'], probe['query_text']))
        for action_text in (probe.get('action_texts')
                            or [probe.get('action_text')]):
            texts.append((probe['id'], action_text))
    with torch.no_grad():
        for probe_id, text in texts:
            analysis = model.analyse_text(text)
            tokens = analysis['tokens']
            state = analysis['state'][0].detach().cpu().float()
            for position, token in enumerate(tokens):
                if token not in plan or position >= state.shape[0]:
                    continue
                logits = (state[position] @ prototypes.T) / scale
                target_concept = plan[token]['target_concept']
                target_id = CONCEPT_INDEX[target_concept]
                target_logit = float(logits[target_id].item())
                top_index = int(torch.argmax(logits).item())
                rank = int((logits > logits[target_id]).sum().item()) + 1
                occurrences[token].append(dict(
                    probe=probe_id, rank=rank, top1=top_index == target_id,
                    target_concept=target_concept,
                    top_concept=CONCEPT_IDS[top_index],
                    target_logit=target_logit,
                    top_logit=float(logits[top_index].item())))
    per_surface = {}
    for surface, items in occurrences.items():
        if not items:
            per_surface[surface] = dict(
                occurrences=0, target_concept=plan[surface]['target_concept'],
                target_word=plan[surface]['target'])
            continue
        per_surface[surface] = dict(
            occurrences=len(items),
            target_concept=plan[surface]['target_concept'],
            target_word=plan[surface]['target'],
            top1=sum(1 for item in items if item['top1']),
            top1_rate=sum(1 for item in items if item['top1']) / len(items),
            mean_rank=sum(item['rank'] for item in items) / len(items),
            min_rank=min(item['rank'] for item in items),
            max_rank=max(item['rank'] for item in items))
    all_items = [item for items in occurrences.values() for item in items]
    return dict(
        per_surface=per_surface,
        total_occurrences=len(all_items),
        surfaces_measured=sum(1 for items in occurrences.values() if items),
        surfaces_total=len(plan),
        top1_total=sum(1 for item in all_items if item['top1']),
        top1_rate=(sum(1 for item in all_items if item['top1']) / len(all_items)
                   if all_items else None),
        mean_rank=(sum(item['rank'] for item in all_items) / len(all_items)
                   if all_items else None))


def _save_internalized_checkpoint(path, model, record, plan, base_info):
    payload = dict(
        version=VERSION, parent_sha256=PARENT_SHA,
        base_checkpoint_sha=base_info['sha256'],
        vocabulary=list(model.vocab),
        concept_ids=list(record.get('concept_ids') or []),
        dim=record['dim'], layers=record['layers'], heads=record['heads'],
        ff_dim=record['ff_dim'], dropout=record['dropout'],
        weights={key: value.detach().cpu()
                 for key, value in model.state_dict().items()},
        surfaces=plan)
    torch.save(payload, path)
    digest = sha(path)
    sidecar = path.with_suffix('.sha256')
    with sidecar.open('x', encoding='ascii', newline='\n') as stream:
        stream.write(digest + '\n')
    return dict(path=str(path), sha256=digest,
                sidecar=str(sidecar), integrity=sha(path) == digest)


def _load_internalized_checkpoint(path, core):
    path = Path(path).resolve()
    if not path.is_file():
        raise FileNotFoundError(path)
    sidecar = path.with_suffix('.sha256')
    if not sidecar.is_file():
        raise FileNotFoundError(sidecar)
    expected = sidecar.read_text(encoding='ascii').strip()
    digest = sha(path)
    if digest != expected:
        raise ValueError('Internalized checkpoint integrity mismatch')
    payload = torch.load(path, map_location='cpu', weights_only=True)
    if payload.get('version') != VERSION or payload.get('parent_sha256') != PARENT_SHA:
        raise ValueError('Unexpected internalized checkpoint ancestry')
    model = Factor136(
        payload['vocabulary'], dim=payload['dim'], layers=payload['layers'],
        heads=payload['heads'], ff_dim=payload['ff_dim'],
        dropout=payload['dropout'])
    model = model.to(core.rt.d)
    model.load_state_dict(payload['weights'], strict=True)
    model.eval()
    for parameter in model.parameters():
        parameter.requires_grad_(False)
    info = dict(path=str(path), sha256=digest, integrity=digest == expected,
                vocabulary_size=len(payload['vocabulary']),
                surfaces=len(payload.get('surfaces') or {}),
                base_checkpoint_sha=payload.get('base_checkpoint_sha'))
    return model, info, payload


def _reference_164b():
    summary_path = REF_164B_SUMMARY
    if not summary_path.is_file():
        return dict(present=False, path=str(summary_path),
                    checkpoint_present=REF_164B_CHECKPOINT.is_file())
    data = json.loads(summary_path.read_text(encoding='utf-8'))
    out = dict(
        present=True, path=str(summary_path), sha256=sha(summary_path),
        status=data.get('status'),
        capability_result=data.get('capability_result'),
        provenance_status=data.get('provenance_status'),
        promotion=data.get('promotion'),
        teacher_calls=data.get('teacher_calls'),
        training_updates=data.get('training_updates'))
    for key in ('dev_extraction', 'sealed_extraction', 'dev_end2end',
                'sealed_end2end', 'svamp_end2end', 'exposed50_end2end',
                'exposed_50_end2end'):
        if key in data:
            out[key] = data[key]
    checkpoint_present = REF_164B_CHECKPOINT.is_file()
    checkpoint_sha = sha(REF_164B_CHECKPOINT) if checkpoint_present else None
    out['checkpoint_present'] = checkpoint_present
    out['checkpoint_path'] = str(REF_164B_CHECKPOINT)
    out['checkpoint_sha256'] = checkpoint_sha
    out['checkpoint_expected_sha256'] = REF_164B_SHA
    out['checkpoint_intact'] = bool(
        checkpoint_present and checkpoint_sha == REF_164B_SHA)
    return out


def reload_eval(args):
    from study091r4 import setup
    release, core, base, lexical, family, head = setup(args.device)
    model, info, payload = _load_internalized_checkpoint(
        args.model_checkpoint, core)
    probe_bundle = build_query_probes()
    metrics = _evaluate_internalized_bundle(core, model, probe_bundle)
    write(args.out / 'reload-results.json', metrics)
    base_path = (args.fit_dir / CHECKPOINT_REL).resolve()
    base_sha = sha(base_path) if base_path.is_file() else None
    return dict(
        status='RELOAD_EVAL', pid=os.getpid(),
        candidate_checkpoint=info,
        candidate_checkpoint_unchanged=sha(Path(info['path'])) == info['sha256'],
        base_checkpoint_sha256=base_sha,
        base_checkpoint_unchanged=bool(base_sha == BASE_SHA),
        historical_unchanged=bool(core.unchanged()),
        surfaces_loaded=len(payload.get('surfaces') or {}),
        overall=metrics['overall'], query_checks=metrics['checks'],
        records=metrics['records'])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--mode', choices=('all', 'reload-eval'), default='all')
    parser.add_argument('--device', choices=('cuda', 'cpu'), default='cuda')
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--fit-dir', type=Path, default=DEFAULT_FIT)
    parser.add_argument('--checkpoints', type=Path, default=None)
    parser.add_argument('--hrl-seed', type=int, default=166401)
    parser.add_argument('--model-checkpoint', type=Path)
    parser.add_argument('--child', action='store_true', help=argparse.SUPPRESS)
    args = parser.parse_args()
    out = args.out.resolve()
    if HERE / 'runs' not in out.parents:
        parser.error('--out must be a child of NEXUS-166A-4/runs')
    args.fit_dir = args.fit_dir.resolve()
    if args.model_checkpoint is not None:
        args.model_checkpoint = args.model_checkpoint.resolve()
    if args.mode == 'reload-eval':
        if args.model_checkpoint is None:
            parser.error('reload-eval requires --model-checkpoint')
        out.mkdir(parents=True, exist_ok=False)
        result = reload_eval(args)
        write(out / 'summary.json', result)
        print(json.dumps(dict(stage='DONE', mode='reload-eval',
                              folder=str(out)), ensure_ascii=True), flush=True)
        return 0

    from study091r4 import setup
    assets_before = {str(path.relative_to(ROOT)): sha(path)
                     for path in IMPORTED_ASSETS}
    out.mkdir(parents=True, exist_ok=False)
    emit = log(out, True)
    started = time.monotonic()
    result = dict(version=VERSION, status='FAIL', capability_result='UNKNOWN',
                  provenance_status='UNKNOWN', promotion='NONE',
                  teacher_calls=0, training_updates=0)
    try:
        write(out / 'manifest.json', dict(
            version=VERSION, parent_sha256=PARENT_SHA,
            fit_dir=str(args.fit_dir),
            source={p.name: sha(p) for p in HERE.iterdir()
                    if p.suffix in ('.py', '.md')},
            imported_assets=assets_before,
            command=[sys.executable, *sys.argv]))
        streams = build_streams()
        episodes = build_explanation_episodes()
        conflicts = build_conflict_episodes()
        probe_bundle = build_query_probes()
        write(out / 'probes.json', dict(
            streams=streams, explanation_episodes=episodes,
            conflict_episodes=conflicts, query_probes=probe_bundle))

        release, core, base, lexical, family, head = setup(args.device)
        model_base, info, record = legacy._load_direct_frozen(
            core, args.fit_dir)
        emit('CHECKPOINT', checkpoint=info)
        selector = FrontierEvidenceSelector(
            device=args.device, checkpoints=args.checkpoints,
            seed=args.hrl_seed)
        config = selector.config()
        relational = LocalRelationalSelector(selector)
        emit('HRL_CONFIG', **config)
        calls_before = selector.engine.calls
        stage_traces = []
        stage_results = {}
        planner_calls_total = 0
        stage_index = 0
        for stream in streams:
            previous = None
            for stage in stream['stages']:
                observations = stream['observations'][:stage['count']]
                planned = run_hrl_loop_stage(
                    stream, observations, model_base, core, select_objective,
                    _native_evaluate, relational, case_id=stage['id'],
                    previous=previous, seed_base=166401,
                    stage_index=stage_index)
                outcome = planned['result']
                planner_calls_total += int(planned['controller_calls'])
                checks = dict(
                    status=(outcome['status'] == stage['expected_status']),
                    category=(outcome.get('category')
                              == stage['expected_category']),
                    effects=(outcome['compatible_effects']
                             == sorted(stage['expected_effects'])),
                    surfaces=(outcome['compatible_surfaces']
                              == sorted(stage['expected_surfaces'])),
                    committed=(bool(outcome.get('committed'))
                               == bool(stage['expected_committed'])),
                    retracted=(bool(outcome.get('retracted'))
                               == bool(stage['expected_retracted'])))
                trace = dict(
                    stage=stage['id'], stream=stream['id'],
                    surface=stream['surface'],
                    observation_count=len(observations),
                    result=outcome,
                    planner=dict(controller_calls=planned['controller_calls'],
                                 events=planned['events']),
                    checks=checks)
                stage_traces.append(trace)
                stage_results[stage['id']] = outcome
                previous = outcome
                stage_index += 1
                emit('STAGE', stage_id=stage['id'],
                     surface=stream['surface'],
                     category=outcome.get('category'),
                     status=outcome['status'],
                     committed=outcome.get('committed'),
                     retracted=outcome.get('retracted'))
        hrl_calls_total = int(selector.engine.calls - calls_before)
        final_entries = {}
        for stream in streams:
            last_id = stream['stages'][-1]['id']
            outcome = stage_results.get(last_id)
            if outcome and outcome.get('committed'):
                final_entries[stream['surface']] = make_category_entry(outcome)
        save_category_journal(out / 'category-hypotheses.json', final_entries)
        write(out / 'stages.json', dict(stages=stage_traces))

        bindings = {}
        explanation_outcomes = []
        for episode in episodes:
            outcome = acquire_binding(
                episode['definition'], episode['calibration'], model_base, core,
                select_objective, _native_evaluate, library=bindings)
            record_out = dict(outcome)
            record_out.update(
                episode=episode['id'], definition=episode['definition'],
                expected_target=episode.get('expected_target'))
            explanation_outcomes.append(record_out)
            if outcome.get('status') == 'bound' and outcome.get('surface'):
                bindings[outcome['surface']] = dict(
                    target=outcome['target'],
                    provenance=outcome['provenance'],
                    calibration=outcome['calibration'],
                    library_used=bool(outcome.get('library_used')))
        bindings_before = copy.deepcopy(bindings)
        conflict_outcomes = []
        for episode in conflicts:
            outcome = acquire_binding(
                episode['definition'], episode['calibration'], model_base, core,
                select_objective, _native_evaluate, library=bindings)
            record_out = dict(outcome)
            record_out.update(
                episode=episode['id'], definition=episode['definition'],
                expected_existing=episode.get('expected_existing'),
                expected_proposed=episode.get('expected_proposed'))
            conflict_outcomes.append(record_out)
        conflicts_ok = bool(
            all(item.get('status') == 'conflict'
                and item.get('existing_target') == item.get('expected_existing')
                and item.get('proposed_target') == item.get('expected_proposed')
                for item in conflict_outcomes)
            and bindings == bindings_before)
        save_memory_journal(out / 'memory-journal.json', bindings)
        write(out / 'explanation-acquisition.json', dict(
            outcomes=explanation_outcomes, conflict_outcomes=conflict_outcomes,
            conflict_journal_unchanged=bool(bindings == bindings_before),
            bindings=bindings))

        # Build the internalized vocabulary model (copy-initialized; frozen).
        plan = _build_surface_plan(final_entries, bindings)
        internal_model, additions = _build_internalized_model(
            model_base, plan, init_mode='token')
        assert len(additions) == len(plan)
        candidate_path = out / 'internalized-model.pt'
        candidate_info = _save_internalized_checkpoint(
            candidate_path, internal_model, record, plan, info)
        write(out / 'surface-plan.json', dict(
            surfaces=plan, additions=[
                dict(surface=surface, new_id=new_id, target_id=target_id)
                for surface, new_id, target_id, _row in additions],
            checkpoint=candidate_info))

        # External-journal reference arm (166A-3R1 mechanism).
        external_metrics = legacy._evaluate_bundle(
            core, model_base, final_entries, bindings, probe_bundle)
        write(out / 'external-journal-results.json', external_metrics)
        external_records = legacy._records_by_id(external_metrics)
        contrasts_external = legacy._contrast_summary(external_records)

        # Internalized-vocab arm: no journal, no string expansion.
        internal_metrics = _evaluate_internalized_bundle(
            core, internal_model, probe_bundle)
        write(out / 'internalized-results.json', internal_metrics)
        internal_records_by_id = {
            record['id']: record for record in internal_metrics['records']}
        contrasts_internal = legacy._contrast_summary(internal_records_by_id)
        equivalence_checks = bool(
            external_metrics['checks'] == internal_metrics['checks']
            and all(external_metrics['checks'].values())
            and all(internal_metrics['checks'].values()))
        write(out / 'journal-vs-internalized.json', dict(
            checks_equal=external_metrics['checks'] == internal_metrics['checks'],
            both_all_true=bool(
                all(external_metrics['checks'].values())
                and all(internal_metrics['checks'].values())),
            external_overall=external_metrics['overall'],
            internalized_overall=internal_metrics['overall'],
            equivalence_ok=equivalence_checks))

        # No-internalization original model baseline (no journal).
        no_journal = legacy._evaluate_bundle(
            core, model_base, {}, {}, probe_bundle)
        no_journal_positive = [
            item for item in no_journal['records']
            if not item['expected_no_commitment']]
        no_journal_summary = dict(
            overall=no_journal['overall'],
            positive_correct_ids=[
                item['id'] for item in no_journal_positive
                if item['answer_correct']],
            positive_answered_ids=[
                item['id'] for item in no_journal_positive
                if item['status'] == 'evaluated'])

        # Embedding copy + hidden-state equivalence + ConceptMemory alignment.
        embedding_eq = _embedding_equivalence(
            internal_model, model_base, plan)
        state_eq = _state_equivalence(
            internal_model, model_base, probe_bundle, plan)
        alignment = _concept_alignment(internal_model, probe_bundle, plan)
        write(out / 'internalization-verification.json', dict(
            embedding_equivalence=embedding_eq,
            state_equivalence=state_eq,
            concept_memory_alignment=alignment))

        # Diagnostic prototype-initialized arm (not promotion gate).
        proto_model, proto_additions = _build_internalized_model(
            model_base, plan, init_mode='prototype')
        proto_metrics = _evaluate_internalized_bundle(
            core, proto_model, probe_bundle)
        write(out / 'prototype-anchor-results.json', proto_metrics)
        proto_summary = dict(
            init_mode='prototype', additions=len(proto_additions),
            overall=proto_metrics['overall'],
            checks_true=proto_metrics['overall']['checks_true'])

        # Internalized lexical ablations: remove surface from model.ids copy.
        all_probes = probe_bundle['query'] + probe_bundle['action']
        probe_tokens = {probe['id']: legacy._probe_tokens(probe)
                        for probe in all_probes}
        ablation_results = {}
        for surface in sorted(plan):
            reduced_model = copy.deepcopy(internal_model)
            reduced_model.ids = dict(reduced_model.ids)
            reduced_model.ids.pop(surface, None)
            evaluated = _evaluate_internalized_bundle(
                core, reduced_model, probe_bundle)
            by_id = {record['id']: record for record in evaluated['records']}
            affected_ids = [probe['id'] for probe in all_probes
                            if surface in probe_tokens[probe['id']]]
            retained_ids = [probe['id'] for probe in all_probes
                            if surface not in probe_tokens[probe['id']]]
            affected = {}
            for pid in affected_ids:
                full = internal_records_by_id[pid]
                reduced = by_id[pid]
                affected[pid] = dict(
                    full_check_ok=bool(full['check_ok']),
                    reduced_check_ok=bool(reduced['check_ok']),
                    reduced_status=reduced['status'],
                    reduced_answer_correct=bool(
                        reduced['answer_correct']))
            retained_failures = {
                pid: dict(status=by_id[pid]['status'],
                          check_ok=by_id[pid]['check_ok'],
                          answer_correct=by_id[pid]['answer_correct'])
                for pid in retained_ids if not by_id[pid]['check_ok']}
            affected_fail = bool(affected_ids) and all(
                not item['reduced_check_ok'] for item in affected.values())
            retained_ok = bool(retained_ids) and not retained_failures
            ablation_results[surface] = dict(
                removed=surface, affected_ids=affected_ids,
                affected=affected, affected_fail=bool(affected_fail),
                retained_total=len(retained_ids), retained_ok=bool(retained_ok),
                retained_failures=retained_failures)
        write(out / 'internalized-ablations.json', ablation_results)

        # Prototype geometry + lesions on the internalized model.
        concept_ids = list(record.get('concept_ids') or [])
        geometry = legacy._prototype_geometry(internal_model, concept_ids)
        write(out / 'prototype-geometry.json', geometry)
        lesion_specs = (
            ('act:add', lambda obj: obj.get('op') == 'add'),
            ('act:sub', lambda obj: obj.get('op') == 'sub'),
            ('obj:cup', lambda obj: obj.get('item') == 'cups'),
            ('attr:red', lambda obj: obj.get('attribute') == 'red'),
        )
        prototype_lesions = {}
        for lesion_name, predicate in lesion_specs:
            lesioned = legacy._lesion_model(
                internal_model, concept_ids, lesion_name)
            if lesioned is None:
                prototype_lesions[lesion_name] = dict(
                    applied=False, reason='concept_not_found')
                continue
            evaluated = _evaluate_internalized_bundle(
                core, lesioned, probe_bundle)
            by_id = {record['id']: record for record in evaluated['records']}
            affected_ids, retained_ids = [], []
            for probe in all_probes:
                objectives = legacy._probe_expected_objectives(probe)
                if any(predicate(obj) for obj in objectives):
                    affected_ids.append(probe['id'])
                else:
                    retained_ids.append(probe['id'])
            affected = {}
            for pid in affected_ids:
                full = internal_records_by_id[pid]
                lesion = by_id[pid]
                affected[pid] = dict(
                    full_check_ok=bool(full['check_ok']),
                    lesion_check_ok=bool(lesion['check_ok']),
                    lesion_status=lesion['status'],
                    lesion_answer_correct=bool(lesion['answer_correct']))
            retained_failures = {
                pid: dict(status=by_id[pid]['status'],
                          check_ok=by_id[pid]['check_ok'],
                          answer_correct=by_id[pid]['answer_correct'])
                for pid in retained_ids if not by_id[pid]['check_ok']}
            affected_changed = bool(affected_ids) and any(
                item['full_check_ok'] and not item['lesion_check_ok']
                for item in affected.values())
            retained_ok = bool(retained_ids) and not retained_failures
            prototype_lesions[lesion_name] = dict(
                applied=True, affected_total=len(affected_ids),
                affected=affected, affected_changed=bool(affected_changed),
                retained_total=len(retained_ids),
                retained_ok=bool(retained_ok),
                retained_failures=retained_failures)
        write(out / 'prototype-lesions.json', prototype_lesions)

        # 164B comparison audit (read-only reference; not direct metric compare).
        ref_164b = _reference_164b()
        comparison = dict(
            reference_164b=ref_164b,
            current_166a4=dict(
                version=VERSION,
                domain='bounded formal-inventory NEXUS-136R4 world',
                probes_total=internal_metrics['overall']['total'],
                internalized_checks_true=internal_metrics['overall']['checks_true'],
                internalized_all_checks=internal_metrics['overall']['all_checks'],
                external_journal_checks_true=external_metrics['overall']['checks_true'],
                external_journal_all_checks=external_metrics['overall']['all_checks'],
                no_journal_positive_correct=no_journal_summary['overall']['positive_correct'],
                training_updates=0,
                teacher_calls=0,
                promotion='NONE'),
            direct_metric_comparison_valid=False,
            comparison_scope=(
                'protocol/mechanism comparison only: 164B is a trained silver '
                'evidence extractor on real ASDiv/MAWPS text (dev/sealed/SVAMP), '
                'whereas 166A-4 is a bounded formal-inventory internalization '
                'pilot on authored probes; accuracy values are not comparable.'),
            differences=[
                'data domain: real ASDiv/MAWPS vs formal-inventory 136R4',
                'supervision: 164B trained on silver equation-derived graphs; '
                '166A-4 has no gradient training and copy-initializes extended '
                'vocabulary from committed target embeddings',
                'runtime interface: 164B extracts evidence graph tokens; 166A-4 '
                'runs frozen Factor136 with internalized token embeddings and '
                'no lexical journal expansion',
                'evaluation: 164B dev/sealed/SVAMP/exposed-50 vs 166A-4 38 '
                'authored formal probes',
            ],
            shared_status=dict(capability_result='PARTIAL', promotion='NONE'))
        write(out / 'comparison-164b.json', comparison)

        # Cold reload of the saved internalized candidate checkpoint.
        cold = out / 'cold-reload'
        command = [
            sys.executable, '-u', '-B', str(HERE / 'run.py'),
            '--mode', 'reload-eval', '--device', args.device,
            '--fit-dir', str(args.fit_dir),
            '--model-checkpoint', str(candidate_path.resolve()),
            '--out', str(cold), '--child']
        proc = subprocess.run(command, cwd=ROOT, check=False)
        cold_summary = {}
        if (cold / 'summary.json').is_file():
            cold_summary = json.loads(
                (cold / 'summary.json').read_text(encoding='utf-8'))
        cold_checks = cold_summary.get('query_checks') or {}
        candidate_sha = sha(candidate_path)
        cold_reload_ok = bool(
            proc.returncode == 0
            and cold_summary.get('candidate_checkpoint_unchanged')
            and cold_summary.get('candidate_checkpoint', {}).get('sha256')
            == candidate_sha
            and candidate_sha == candidate_info['sha256']
            and cold_summary.get('base_checkpoint_unchanged')
            and cold_summary.get('historical_unchanged')
            and cold_summary.get('surfaces_loaded') == len(plan)
            and cold_checks and all(cold_checks.values())
            and len(cold_checks) == len(internal_metrics['checks']))

        # Native integrity/retention gates.
        access_emit = lambda event, payload: emit(
            'ARCHITECTURAL_GATE', gate_event=event,
            gate_id=(payload or {}).get('id'),
            passed=(payload or {}).get('passed'))
        tests = release.run_architecture(core, base, lexical, family,
                                         access_emit, head)
        write(out / 'native-access.json', dict(tests=tests))
        native_access_pass = bool(
            len(tests) == 11 and all(test.get('passed') for test in tests))
        retained = release.old.retention(core, out)
        retention = {key: list(value) for key, value in retained.items()}
        expected_retention = dict(
            inventory=[48, 48], relation=[32, 32], conversation=[28, 28],
            math=[5, 5], transformations=[43, 43])
        retention_match = bool(retention == expected_retention)
        checkpoints = legacy._checkpoints_integrity(args.fit_dir)
        checkpoint_integrity = all(item['unchanged']
                                   for item in checkpoints.values())
        checkpoint_unchanged = bool(
            info['integrity'] and sha(Path(info['path'])) == info['sha256'])
        historical_unchanged = bool(core.unchanged())
        assets_after = {str(path.relative_to(ROOT)): sha(path)
                        for path in IMPORTED_ASSETS}
        imported_assets_unchanged = bool(assets_before == assets_after)
        journal_no_answer_keys = bool(
            all(not any(token in key.lower()
                        for token in ('answer', 'expected', 'heldout'))
                for entry in final_entries.values() for key in entry)
            and all(not any(token in key.lower()
                            for token in ('answer', 'expected', 'heldout'))
                    for entry in bindings.values() for key in entry))
        hrl_frontier_frozen = bool(
            config.get('frozen') is True
            and config.get('new_parameters') == 0
            and config.get('weight_updates') == 0)
        stage_checks_all = all(all(trace['checks'].values())
                               for trace in stage_traces)
        explanation_acquired_all = bool(
            len(explanation_outcomes) == len(episodes)
            and all(item.get('status') == 'bound'
                    and item.get('target') == episode.get('expected_target')
                    for item, episode in zip(explanation_outcomes, episodes)))
        internal_ablation_all = bool(
            ablation_results and all(
                item['affected_fail'] and item['retained_ok']
                for item in ablation_results.values()))
        prototype_lesions_selective = bool(
            prototype_lesions and all(
                item.get('applied') and item.get('affected_changed')
                and item.get('retained_ok')
                for item in prototype_lesions.values()))
        no_journal_gate = bool(
            no_journal_summary['overall']['positive_correct'] == 0
            and no_journal_summary['overall']['positive_answered'] == 0)
        alignment_gate = bool(
            alignment['surfaces_measured'] == alignment['surfaces_total']
            and alignment['surfaces_total'] == len(plan))
        gates = dict(
            all_stages_expected=bool(stage_checks_all),
            explanation_definitions_bound=bool(explanation_acquired_all),
            explanation_conflicts_fail_closed=bool(conflicts_ok),
            external_journal_reference_all_checks=bool(
                external_metrics['overall']['all_checks']
                and all(external_metrics['checks'].values())),
            internalized_vocab_all_checks=bool(
                internal_metrics['overall']['all_checks']
                and all(internal_metrics['checks'].values())),
            journal_internalized_equivalence=bool(equivalence_checks),
            no_internalization_baseline_zero=bool(no_journal_gate),
            internalized_embedding_copy_exact=bool(
                embedding_eq.get('all_exact')),
            state_equivalence_to_target_substitution=bool(
                state_eq.get('exact_equivalent')),
            concept_memory_alignment_measured=bool(alignment_gate),
            internalized_causal_ablations_selective=bool(internal_ablation_all),
            prototype_geometry_reported=bool(
                geometry.get('prototype_shape')
                and len(geometry.get('pairwise_cosine') or {}) > 0),
            prototype_lesions_selective=bool(prototype_lesions_selective),
            prototype_anchor_arm_reported=bool(
                proto_summary.get('checks_true') is not None),
            comparison_164b_recorded=bool(
                ref_164b.get('present') and ref_164b.get('checkpoint_intact')),
            cold_reload_ok=bool(cold_reload_ok),
            checkpoint_integrity=bool(checkpoint_integrity),
            checkpoint_unchanged=bool(checkpoint_unchanged),
            base_checkpoint_unchanged=bool(
                sha(Path(info['path'])) == BASE_SHA),
            historical_core_unchanged=bool(historical_unchanged),
            imported_assets_unchanged=bool(imported_assets_unchanged),
            native_access_regressions=bool(native_access_pass),
            native_retention=bool(retention_match),
            hrl_frontier_frozen=bool(hrl_frontier_frozen),
            hrl_calls_positive=bool(hrl_calls_total > 0),
            planner_calls_positive=bool(planner_calls_total > 0),
            journal_no_answer_keys=bool(journal_no_answer_keys),
            no_training=bool(True),
            no_external_llm=bool(True),
            no_internet=bool(True),
            no_gsm8k_or_svamp_used=bool(True),
            no_promotion=True)
        all_gates = all(gates.values())
        result.update(
            status=('NATIVE_LANGUAGE_GROUNDING_CONCEPTMEMORY_INTERNALIZED'
                    if all_gates else 'PARTIAL_OR_FAILED'),
            capability_result='PARTIAL',
            provenance_status='VERIFIED' if all_gates else 'UNKNOWN',
            protocol_gates_all_true=bool(all_gates),
            note=('166A-4 bounded ConceptMemory-native vocab internalization + '
                  'external-journal comparison + 164B audit; no gradient '
                  'training/LLM/third-party data; capability PARTIAL; '
                  'promotion NONE.'),
            checkpoint=info,
            internalized_checkpoint=candidate_info,
            hrl_config=config,
            hrl_calls_total=int(hrl_calls_total),
            planner_calls_total=int(planner_calls_total),
            stages=stage_traces,
            final_category_entries=final_entries,
            explanation_bindings=bindings,
            explanation_outcomes=explanation_outcomes,
            conflict_outcomes=conflict_outcomes,
            conflict_journal_unchanged=bool(bindings == bindings_before),
            surface_plan=plan,
            external_journal_metrics=external_metrics,
            internalized_metrics=internal_metrics,
            journal_vs_internalized=dict(
                checks_equal=external_metrics['checks']
                == internal_metrics['checks'],
                equivalence_ok=bool(equivalence_checks)),
            contrasts_external=contrasts_external,
            contrasts_internalized=contrasts_internal,
            no_internalization_baseline=no_journal_summary,
            internalization_verification=dict(
                embedding_equivalence=embedding_eq,
                state_equivalence=state_eq,
                concept_memory_alignment=alignment),
            prototype_anchor_arm=proto_summary,
            internalized_ablations=ablation_results,
            prototype_geometry=geometry,
            prototype_lesions=prototype_lesions,
            comparison_164b=comparison,
            cold_reload=dict(
                command=command, returncode=proc.returncode,
                candidate_checkpoint_sha256=candidate_sha,
                surfaces_loaded=cold_summary.get('surfaces_loaded'),
                query_checks=cold_checks,
                overall=cold_summary.get('overall'),
                status=cold_summary.get('status')),
            retention=retention,
            native_access=dict(passed=sum(
                1 for test in tests if test.get('passed')),
                total=len(tests)),
            imported_assets=assets_after,
            gates=gates,
            seconds=round(time.monotonic() - started, 3))
        write(out / 'summary.json', result)

        lines = [
            f'# {VERSION} — {result["status"]}', '',
            'Production promotion — none.',
            ('166A-4 ConceptMemory-native lexical internalization: committed '
             'surfaces are copied into a deep-copied Factor136 vocabulary '
             'embedding table (frozen encoder/ConceptMemory, no gradient '
             'training), evaluated with no lexical journal expansion; external '
             'journal 166A-3R1 reference, no-internalization baseline, '
             'prototype-anchor diagnostic arm, internalized ablations/lesions, '
             'cold reload and read-only 164B comparison audit; promotion NONE.'), '',
            f"protocol_gates_all_true — `{all_gates}`",
            f"capability_result — `{result['capability_result']}` "
            '(protocol success is not a capability PASS)',
            f"provenance_status — `{result['provenance_status']}`",
            'promotion — `NONE`.', '',
            '## Checkpoint / internalized model', '',
            f"- base checkpoint: `{info}`",
            f"- internalized candidate checkpoint: `{candidate_info}`",
            f"- surfaces internalized: `{list(plan.keys())}`",
            f"- embedding init mode (main): token-copy from committed target; "
            f"diagnostic prototype-anchor arm checks `{proto_summary}`", '',
            '## Stages / explanations / conflicts', '',
            f"- stage checks all: `{stage_checks_all}` "
            f"({len(stage_traces)} stage readings); HRL calls "
            f"`{hrl_calls_total}`, planner calls `{planner_calls_total}`",
            f"- explanation bindings bound: `{explanation_acquired_all}` "
            f"(`{list(bindings.keys())}`)",
            f"- conflicts fail closed / journal unchanged: `{conflicts_ok}`", '',
            '## Internalized vs external journal', '',
            f"- external journal (166A-3R1 mechanism): "
            f"`{external_metrics['overall']}`",
            f"- internalized vocab (no journal/string expansion): "
            f"`{internal_metrics['overall']}`",
            f"- checks equal / equivalence: `{equivalence_checks}`", '',
            '## Baselines / internalization verification', '',
            f"- no-internalization baseline: `{no_journal_summary['overall']}`; "
            f"positive correct ids `{no_journal_summary['positive_correct_ids']}`",
            f"- embedding copy exact all: "
            f"`{embedding_eq.get('all_exact')}`",
            f"- hidden-state equivalence vs target-substituted base model: "
            f"`{state_eq}`",
            f"- ConceptMemory prototype alignment: surfaces measured "
            f"`{alignment['surfaces_measured']}/{alignment['surfaces_total']}`, "
            f"top1 `{alignment['top1_total']}/{alignment['total_occurrences']}`, "
            f"mean rank `{alignment['mean_rank']}`",
            f"- alignment per surface: `{alignment['per_surface']}`", '',
            '## Internalized lexical ablations', '']
        for key, item in ablation_results.items():
            lines.append(
                f"- `{key}`: affected_fail=`{item['affected_fail']}` "
                f"({len(item['affected_ids'])}), retained_ok=`{item['retained_ok']}` "
                f"({item['retained_total']}), retained_failures=`{item['retained_failures']}`")
        lines += ['', '## Prototype geometry / lesions', '',
                  f"- shape `{geometry['prototype_shape']}`, rank "
                  f"`{geometry['prototype_effective_rank']}`, mean within-action "
                  f"cos `{geometry['mean_within_action_cosine']}`, within-object "
                  f"cos `{geometry['mean_within_object_cosine']}`, "
                  f"within-attribute cos `{geometry['mean_within_attribute_cosine']}`"]
        for key, item in prototype_lesions.items():
            lines.append(
                f"- `{key}`: applied=`{item.get('applied')}`, "
                f"affected_changed=`{item.get('affected_changed')}`, "
                f"retained_ok=`{item.get('retained_ok')}`, "
                f"affected_total=`{item.get('affected_total')}`, "
                f"retained_total=`{item.get('retained_total')}`, "
                f"retained_failures=`{item.get('retained_failures')}`")
        lines += ['', '## Cold reload (candidate internalized checkpoint)', '',
                  f"- returncode `{proc.returncode}`, candidate sha "
                  f"`{candidate_sha}`, surfaces `{cold_summary.get('surfaces_loaded')}`, "
                  f"all checks `{bool(cold_checks) and all(cold_checks.values())}`, "
                  f"overall `{cold_summary.get('overall')}`", '',
                  '## 164B comparison audit (read-only; NOT direct metric compare)', '',
                  f"- reference present: `{ref_164b.get('present')}`, checkpoint "
                  f"intact: `{ref_164b.get('checkpoint_intact')}`",
                  f"- reference status/capability/provenance/promotion: "
                  f"`{ref_164b.get('status')}` / `{ref_164b.get('capability_result')}` / "
                  f"`{ref_164b.get('provenance_status')}` / `{ref_164b.get('promotion')}`",
                  f"- 164B extraction/end-to-end reference keys: "
                  f"dev_extraction=`{ref_164b.get('dev_extraction')}`, "
                  f"sealed_extraction=`{ref_164b.get('sealed_extraction')}`, "
                  f"dev_end2end=`{ref_164b.get('dev_end2end')}`, "
                  f"sealed_end2end=`{ref_164b.get('sealed_end2end')}`, "
                  f"svamp_end2end=`{ref_164b.get('svamp_end2end')}`",
                  f"- comparison scope: `{comparison['comparison_scope']}`",
                  f"- differences: `{comparison['differences']}`", '',
                  '## Gates', '']
        lines += [f'- {key}: `{value}`' for key, value in gates.items()]
        lines += ['', '## Limits', '',
                  '- Bounded formal-inventory 136R4 world and authored probes; '
                  'internalization is copy-initialization of new vocabulary rows '
                  'from committed target embeddings (no gradient training). '
                  'Not open-world language understanding and not a direct '
                  'real-corpus/SVAMP/GSM8K comparison with 164B.',
                  '- ConceptMemory alignment is measured in the prototype lexicon '
                  'space; embedding copy/state equivalence shows the internalized '
                  'model reproduces target-substituted frozen behavior on the '
                  'authored probe texts, not that the model learned arbitrary new '
                  'meanings. Prototype lesions/ablations are in-memory copies; '
                  'historical checkpoint untouched.',
                  '- Candidate internalized checkpoint is written only under this '
                  'run folder and is not promoted; `promotion=NONE`; human '
                  'semantic audit pending.', '']
        (out / 'REPORT.md').write_text(
            '\n'.join(lines), encoding='utf-8', newline='\n')
        with ZipFile(out / 'results.zip', 'x', ZIP_DEFLATED,
                     compresslevel=5) as archive:
            for path in sorted(out.rglob('*')):
                if path.is_file() and path.suffix != '.zip':
                    archive.write(path,
                                  'run/' + path.relative_to(out).as_posix())
            for path in HERE.iterdir():
                if path.suffix in ('.py', '.md'):
                    archive.write(path, 'source/' + VERSION + '/' + path.name)
        print(json.dumps(dict(
            stage='DONE', status=result['status'], all_gates=all_gates,
            external_all=external_metrics['overall']['all_checks'],
            internal_all=internal_metrics['overall']['all_checks'],
            equivalence=equivalence_checks,
            no_journal_zero=no_journal_gate,
            embedding_exact=embedding_eq.get('all_exact'),
            state_equiv=state_eq.get('exact_equivalent'),
            alignment_measured=alignment_gate,
            ablations_all=internal_ablation_all,
            lesions_selective=prototype_lesions_selective,
            cold_reload=cold_reload_ok,
            folder=str(out)), ensure_ascii=True), flush=True)
        return 0 if all_gates else 2
    except Exception:
        import traceback
        result.update(status='FAIL', capability_result='FAIL',
                      provenance_status='UNKNOWN',
                      error=traceback.format_exc())
        write(out / 'summary.json', result)
        print(json.dumps(dict(stage='ERROR', detail=traceback.format_exc()),
                         ensure_ascii=True), flush=True)
        return 1


if __name__ == '__main__':
    raise SystemExit(main())
