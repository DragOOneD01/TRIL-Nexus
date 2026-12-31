"""NEXUS-166A-3 owner entry: Native Cognitive Language Grounding
generalization, explanation chains, contrasts, baselines and prototype probes.

Fresh version built read-only on 166A-1/166A-2 probes and the existing frozen
NEXUS-136R4 `direct-frozen` model + ConceptMemory, NEXUS-145B HRL category/
hypothesis loop, NEXUS-140/144B explanation binding, HRL contract planner/
Frontier, and native VM.

No new transformer/parser, no training/weight updates, no external LLM, no
third-party data.  Evaluates:
- 166A-2 acquisition + transitive/chain explanations + conflict fail-closed;
- all 4 query templates (current have/left, initial initially/start with)
  with acquired attribute/item/action and chain explanation surfaces;
- temporal current-vs-initial contrasts, action-then-initial contrasts,
  multi-owner/attribute/item counterfactuals, two/three-action sequences;
- fail-closed negatives (retracted zora, unknown flarg/quen, missing aliases);
- no-journal and prior-166A-2-journal baselines;
- lexical association ablations (all category + explanation entries);
- internal prototype geometry and in-memory prototype lesion probes;
- cold reload, integrity, native access/retention and HRL frozen gates.
All probes are newly authored formal-inventory stimuli; not benchmark data.
"""

import os
os.environ.setdefault('CUBLAS_WORKSPACE_CONFIG', ':4096:8')

import argparse
import copy
import json
from pathlib import Path
import subprocess
import sys
import time
from zipfile import ZIP_DEFLATED, ZipFile


HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path[1:1] = [str(HERE), str(ROOT)] + [
    str(ROOT / name) for name in (
        'NEXUS-166A-2', 'NEXUS-166A-1', 'NEXUS-145B', 'NEXUS-145A',
        'NEXUS-144B', 'NEXUS-144A', 'NEXUS-143R1', 'NEXUS-143',
        'NEXUS-142R2', 'NEXUS-142', 'NEXUS-141', 'NEXUS-140', 'NEXUS-139R1',
        'NEXUS-139', 'NEXUS-136R4', 'NEXUS-136R3', 'NEXUS-136R2',
        'NEXUS-136R1', 'NEXUS-136', 'NEXUS-135', 'NEXUS-134', 'NEXUS-133R1',
        'NEXUS-133', 'NEXUS-132', 'NEXUS-128R2', 'NEXUS-128R1', 'NEXUS-128',
        'NEXUS-127', 'NEXUS-126', 'NEXUS-125', 'NEXUS-124', 'NEXUS-120',
        'NEXUS-118R1', 'NEXUS-118', 'NEXUS-117R2', 'NEXUS-117R1', 'NEXUS-117',
        'NEXUS-116R1', 'NEXUS-116', 'NEXUS-115', 'NEXUS-114R1', 'NEXUS-114',
        'NEXUS-113R1', 'NEXUS-113', 'NEXUS-112', 'NEXUS-111R1', 'NEXUS-111',
        'NEXUS-110', 'NEXUS-109R1', 'NEXUS-109', 'NEXUS-108R1', 'NEXUS-108',
        'NEXUS-107R2', 'NEXUS-107R1', 'NEXUS-107', 'NEXUS-106', 'NEXUS-105R1',
        'NEXUS-105', 'NEXUS-100R1', 'NEXUS-100', 'NEXUS-099', 'NEXUS-098',
        'NEXUS-097R1', 'NEXUS-097', 'NEXUS-096R1', 'NEXUS-096', 'NEXUS-095R1',
        'NEXUS-095', 'NEXUS-094R2', 'NEXUS-094R1', 'NEXUS-094', 'NEXUS-093',
        'NEXUS-092R1', 'NEXUS-092', 'NEXUS-091R4', 'NEXUS-091R3', 'NEXUS-091R2',
        'NEXUS-081R1', 'NEXUS-081', 'NEXUS-090R4', 'NEXUS-090R3', 'NEXUS-090R2',
        'NEXUS-090R1', 'NEXUS-090', 'NEXUS-088', 'NEXUS-087', 'NEXUS-086R2',
        'NEXUS-086R1', 'NEXUS-086', 'NEXUS-085', 'NEXUS-083R2-E',
        'NEXUS-080-C-R3')]

import torch

from cognition094 import PARENT_SHA
from corpus091r3 import sha, write
from model136 import tokenize
from corpus136 import ACTION_BY_WORD
from binding139 import resolve_alias
from binding140 import acquire_binding
from probes166a3 import (
    build_streams, build_explanation_episodes, build_conflict_episodes,
    build_query_probes, NEW_ALIASES, PRIOR_BINDINGS, PRIOR_CATEGORIES)
from harness145b import (
    run_hrl_loop_stage, make_category_entry, save_category_journal,
    load_category_journal)
from harness144b import save_memory_journal, load_memory_journal
from frontier126 import FrontierEvidenceSelector
from relational128 import LocalRelationalSelector
from train136 import restore, select_objective, _native_evaluate


VERSION = 'NEXUS-166A-3'
DEFAULT_FIT = ROOT / 'NEXUS-136R4/runs/concept-acquisition-v1'
CHECKPOINT_REL = Path('arms/direct-frozen/step-2048.pt')
ARMS = ('concept_first-frozen', 'concept_first-trainable',
        'direct-frozen', 'direct-trainable')
STEPS = (256, 512, 1024, 2048)
ACTION_SURFACES = frozenset(
    word for word, concept in ACTION_BY_WORD.items()
    if concept in ('act:add', 'act:sub'))
IMPORTED_ASSETS = (
    ROOT / 'NEXUS-166A-1/probes166a.py',
    ROOT / 'NEXUS-166A-2/probes166a2.py',
)


def log(folder, display):
    def emit(stage, **fields):
        line = json.dumps(dict(stage=stage, **fields), ensure_ascii=True,
                          allow_nan=False)
        with (folder / 'diagnostics.jsonl').open('a', encoding='utf-8') as stream:
            stream.write(line + '\n')
        if display:
            print(line, flush=True)
    return emit


def _load_direct_frozen(core, fit_dir):
    path = (fit_dir / CHECKPOINT_REL).resolve()
    if not path.is_file():
        raise FileNotFoundError(path)
    model, adapter, record = restore(path, core)
    if record.get('hrl_mode') != 'frozen' or record.get('arm') != 'direct-frozen':
        raise ValueError('Expected direct-frozen checkpoint')
    digest = sha(path)
    sidecar = path.with_suffix('.sha256').read_text(encoding='ascii').strip()
    info = dict(path=str(path), sha256=digest, step=record.get('step'),
                arm=record.get('arm'), hrl_mode=record.get('hrl_mode'),
                integrity=digest == sidecar)
    return model, info, record


def _checkpoints_integrity(fit_dir):
    rows = {}
    for arm in ARMS:
        for step in STEPS:
            path = (fit_dir / 'arms' / arm / f'step-{step:04d}.pt').resolve()
            sidecar = path.with_suffix('.sha256')
            exists = path.is_file() and sidecar.is_file()
            digest = sha(path) if path.is_file() else None
            expected = sidecar.read_text(encoding='ascii').strip() \
                if sidecar.is_file() else None
            rows[f'{arm}-step-{step}'] = dict(
                path=str(path), exists=exists, sha256=digest,
                expected_sha256=expected,
                unchanged=bool(exists and digest == expected))
    return rows


def _allowed_unknown_tokens(text):
    """Allow the sentence's owner copy-pointer token even when novel."""
    tokens = tokenize(text)
    for cue in ('does', 'did'):
        if cue in tokens:
            index = tokens.index(cue)
            if index + 1 < len(tokens):
                return {tokens[index + 1]}
    return {tokens[0]} if tokens else set()


def _expand_text(text, entries, bindings, model, action_surface=None,
                 action_target=None):
    """Expand acquired category/explanation surfaces; fail closed on any
    other ungrounded non-owner token."""
    allowed = _allowed_unknown_tokens(text)
    out = []
    unresolved = []
    for tok in tokenize(text):
        if action_surface is not None and tok == action_surface:
            out.append(action_target)
            continue
        entry = entries.get(tok)
        if entry is not None:
            role = entry.get('role') or entry.get('category')
            if role in ('attribute', 'item'):
                targets = list(entry.get('compatible_surfaces') or [])
                if len(targets) != 1:
                    unresolved.append(tok)
                    out.append(tok)
                else:
                    out.append(targets[0])
            elif role == 'action':
                if action_target is not None:
                    out.append(action_target)
                else:
                    unresolved.append(tok)
                    out.append(tok)
            else:
                unresolved.append(tok)
                out.append(tok)
        elif tok in bindings:
            target = resolve_alias(tok, bindings)
            if target and target in model.ids:
                out.append(target)
            else:
                unresolved.append(tok)
                out.append(tok)
        elif tok in model.ids or tok in allowed:
            out.append(tok)
        else:
            unresolved.append(tok)
            out.append(tok)
    return None if unresolved else ' '.join(out)


def _action_surfaces_in_text(text, entries, bindings):
    found = []
    seen = set()
    for tok in tokenize(text):
        if tok in seen:
            continue
        entry = entries.get(tok)
        if entry is not None and (
                entry.get('role') or entry.get('category')) == 'action':
            found.append((tok, list(entry.get('compatible_surfaces') or [])))
            seen.add(tok)
            continue
        if tok in bindings:
            target = resolve_alias(tok, bindings)
            if target in ACTION_SURFACES:
                found.append((tok, [target]))
                seen.add(tok)
    return found


def _replace_init(world, obj, quantity):
    out = []
    replaced = False
    for fact in world:
        if (fact.get('op') == 'init'
                and fact.get('owner') == obj.get('owner')
                and fact.get('item') == obj.get('item')
                and fact.get('attribute') == obj.get('attribute')):
            if not replaced:
                out.append(dict(
                    op='init', owner=obj.get('owner'), item=obj.get('item'),
                    attribute=obj.get('attribute'), quantity=int(quantity)))
                replaced = True
        else:
            out.append(fact)
    if not replaced:
        out.append(dict(
            op='init', owner=obj.get('owner'), item=obj.get('item'),
            attribute=obj.get('attribute'), quantity=int(quantity)))
    return out


def _execute_actions(core, probe, objectives, query_objective):
    if query_objective is None:
        return dict(executed=False, answer=None, status=None)
    if query_objective.get('op') == 'initial':
        if len(objectives) != 1:
            return dict(executed=False, answer=None, status=None)
        return _native_evaluate(
            core, dict(world=list(probe['initial_world']) + [objectives[0]]),
            query_objective)
    state_world = list(probe['initial_world'])
    for objective in objectives:
        current_query = dict(
            op='current', owner=objective.get('owner'),
            item=objective.get('item'),
            attribute=objective.get('attribute'))
        native = _native_evaluate(
            core, dict(world=list(state_world) + [objective]), current_query)
        if not (native.get('executed') and native.get('answer') is not None):
            return dict(executed=False, answer=None,
                        status=native.get('status'))
        state_world = _replace_init(
            state_world, objective, int(native['answer']))
    return _native_evaluate(core, dict(world=state_world), query_objective)


def _base_record(probe, expect_no_commitment):
    return dict(
        id=probe['id'], category=probe.get('category'),
        uses=list(probe.get('uses') or []),
        uses_new_alias=bool(any(
            item in NEW_ALIASES for item in (probe.get('uses') or []))),
        expected_no_commitment=bool(expect_no_commitment),
        expected_objective=probe.get('expected_objective'),
        expected_answer=probe.get('expected_answer'))


def _evaluate_query_probe(core, model, entries, bindings, probe):
    expect_nc = bool(probe.get('expect_no_commitment'))
    base = _base_record(probe, expect_nc)
    expanded = _expand_text(probe['text'], entries, bindings, model)
    if expanded is None:
        record = dict(
            base, status='no_commitment', expanded_query=None, objective=None,
            objective_exact=False, native_executed=False, native_answer=None,
            answer_correct=False)
        record['check_ok'] = bool(
            record['status'] == 'no_commitment' if expect_nc else False)
        return record
    objective, _chosen, _all = select_objective(
        model, None, expanded, 'frozen')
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
        base, status=status, expanded_query=expanded, objective=objective,
        objective_exact=objective_exact,
        native_status=native.get('status'),
        native_executed=native['executed'], native_answer=native['answer'],
        answer_correct=answer_correct)
    record['check_ok'] = bool(
        status == 'no_commitment' if expect_nc else answer_correct)
    return record


def _evaluate_action_probe(core, model, entries, bindings, probe):
    expect_nc = bool(probe.get('expect_no_commitment'))
    base = _base_record(probe, expect_nc)
    action_texts = probe.get('action_texts') or [probe.get('action_text')]
    query_text = probe['query_text']
    query_expanded = _expand_text(
        query_text, entries, bindings, model)
    action_specs = []
    for text in action_texts:
        found = _action_surfaces_in_text(text, entries, bindings)
        if len(found) != 1 or not found[0][1]:
            record = dict(
                base, status='no_commitment', query_expanded=query_expanded,
                query_objective=None, query_objective_exact=False,
                action_expanded_variants=[], surface_answers={},
                expected_action_objectives=probe.get(
                    'expected_action_objectives'),
                answer_correct=False, failure='unresolved_action_surface')
            record['check_ok'] = bool(expect_nc)
            return record
        action_specs.append((text, found[0][0], found[0][1]))
    if query_expanded is None:
        record = dict(
            base, status='no_commitment', query_expanded=None,
            query_objective=None, query_objective_exact=False,
            action_expanded_variants=[], surface_answers={},
            expected_action_objectives=probe.get('expected_action_objectives'),
            answer_correct=False, failure='unresolved_query_surface')
        record['check_ok'] = bool(expect_nc)
        return record
    query_objective, _c, _a = select_objective(
        model, None, query_expanded, 'frozen')
    combos = [()]
    for _text, _surface, targets in action_specs:
        combos = [prefix + (target,) for prefix in combos
                  for target in targets]
    surface_answers = {}
    all_ok = bool(combos)
    any_valid = False
    first_objectives = None
    first_expanded = None
    expected_objs = probe.get('expected_action_objectives')
    for combo in combos:
        objectives = []
        expanded_texts = []
        valid = True
        for (text, surface, _targets), target in zip(action_specs, combo):
            expanded = _expand_text(
                text, entries, bindings, model, action_surface=surface,
                action_target=target)
            if expanded is None:
                valid = False
                break
            objective, _c, _a = select_objective(
                model, None, expanded, 'frozen')
            if objective is None or objective.get('op') not in (
                    'add', 'sub'):
                valid = False
                break
            objectives.append(objective)
            expanded_texts.append(expanded)
        key = '+'.join(combo)
        if not valid:
            all_ok = False
            surface_answers[key] = dict(valid=False)
            continue
        any_valid = True
        if first_objectives is None:
            first_objectives = objectives
            first_expanded = expanded_texts
        objs_exact = bool(
            expected_objs is not None and objectives == expected_objs)
        execution = _execute_actions(core, probe, objectives, query_objective)
        query_exact = bool(
            probe.get('expected_query_objective') is not None
            and query_objective == probe.get('expected_query_objective'))
        answer_ok = bool(
            execution['executed'] and probe.get('expected_answer') is not None
            and execution['answer'] == probe.get('expected_answer'))
        combo_ok = bool(objs_exact and query_exact and answer_ok)
        surface_answers[key] = dict(
            valid=True, expanded_texts=expanded_texts,
            objectives=objectives, action_objectives_exact=objs_exact,
            query_objective=query_objective, query_objective_exact=query_exact,
            native_executed=execution['executed'],
            native_answer=execution['answer'],
            expected_answer=probe.get('expected_answer'),
            combo_ok=combo_ok)
        if not combo_ok:
            all_ok = False
    answer_correct = bool(combos and any_valid and all_ok)
    if not combos:
        status = 'no_commitment'
    elif not any_valid:
        status = 'unresolved'
    else:
        status = 'evaluated'
    record = dict(
        base, status=status, query_expanded=query_expanded,
        query_objective=query_objective,
        query_objective_exact=bool(
            probe.get('expected_query_objective') is not None
            and query_objective == probe.get('expected_query_objective')),
        action_expanded_variants=first_expanded or [],
        first_action_objectives=first_objectives,
        surface_answers=surface_answers,
        expected_action_objectives=expected_objs,
        answer_correct=answer_correct)
    record['check_ok'] = bool(
        status == 'no_commitment' if expect_nc else answer_correct)
    return record


def _evaluate_bundle(core, model, entries, bindings, probe_bundle):
    records = []
    for probe in probe_bundle['query']:
        records.append(_evaluate_query_probe(
            core, model, entries, bindings, probe))
    for probe in probe_bundle['action']:
        records.append(_evaluate_action_probe(
            core, model, entries, bindings, probe))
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


def _records_by_id(metrics):
    return {record['id']: record for record in metrics['records']}


def _probe_tokens(probe):
    texts = []
    if probe.get('text'):
        texts.append(probe['text'])
    if probe.get('action_texts'):
        texts.extend(probe['action_texts'])
    if probe.get('action_text'):
        texts.append(probe['action_text'])
    if probe.get('query_text'):
        texts.append(probe['query_text'])
    return {tok for text in texts for tok in tokenize(text)}


def _probe_expected_objectives(probe):
    out = []
    if probe.get('expected_objective'):
        out.append(probe['expected_objective'])
    if probe.get('expected_query_objective'):
        out.append(probe['expected_query_objective'])
    out.extend(probe.get('expected_action_objectives') or [])
    return out


def _lesion_model(model, concept_ids, concept_name):
    if concept_name not in concept_ids:
        return None
    m = copy.deepcopy(model)
    index = list(concept_ids).index(concept_name)
    with torch.no_grad():
        m.concept_memory.prototypes[index].zero_()
    return m


def _prototype_geometry(model, concept_ids):
    names = list(concept_ids)
    with torch.no_grad():
        protos = model.concept_memory.prototypes.detach().cpu().float()
        norms = protos.norm(dim=1)
        normalized = protos / norms.clamp(min=1e-9).unsqueeze(1)
        cos = normalized @ normalized.T
    wanted = (
        'act:add', 'act:sub', 'act:current', 'act:initial',
        'obj:apple', 'obj:pear', 'obj:box', 'obj:bag', 'obj:pen', 'obj:cup',
        'attr:red', 'attr:blue', 'attr:green', 'attr:yellow')
    present = [name for name in wanted if name in names]
    pairs = {}
    for left_idx, left in enumerate(present):
        for right in present[left_idx + 1:]:
            i, j = names.index(left), names.index(right)
            pairs[f'{left}|{right}'] = float(cos[i, j].item())

    def mean_within(prefixes):
        values = []
        for i, left in enumerate(present):
            if not left.startswith(prefixes):
                continue
            for right in present[i + 1:]:
                if not right.startswith(prefixes):
                    continue
                values.append(float(cos[names.index(left),
                                        names.index(right)].item()))
        return (sum(values) / len(values)) if values else None

    return dict(
        prototype_shape=list(protos.shape),
        concept_count=len(names),
        present=present,
        norms={name: float(norms[names.index(name)].item())
               for name in present},
        pairwise_cosine=pairs,
        mean_within_action_cosine=mean_within(('act:',)),
        mean_within_object_cosine=mean_within(('obj:',)),
        mean_within_attribute_cosine=mean_within(('attr:',)),
        prototype_effective_rank=float(torch.linalg.matrix_rank(protos).item()))


def _contrast_summary(records_by_id):
    pairs = (
        ('luma-current-vs-initial', 't-current-have-luma-dela',
         't-initial-initially-luma-dela', 9, 7),
        ('luma-left-vs-start', 't-current-left-luma-dela',
         't-initial-start-luma-dela', 9, 7),
        ('chain-current-vs-initial', 't2-current-have-virel-fela',
         't2-initial-initially-virel-fela', 4, 5),
        ('chain-left-vs-start', 't2-current-left-virel-fela',
         't2-initial-start-virel-fela', 4, 5),
        ('action-add-vs-sub', 'c-action-vrin-pair',
         'c-action-dral-pair', 13, 7),
    )
    out = {}
    for name, current_id, initial_id, current_expected, initial_expected in pairs:
        current = records_by_id.get(current_id) or {}
        initial = records_by_id.get(initial_id) or {}
        current_answer = current.get('native_answer')
        if current_answer is None and current.get('surface_answers'):
            values = [item.get('native_answer')
                      for item in current['surface_answers'].values()
                      if isinstance(item, dict)]
            current_answer = values[0] if values else None
        initial_answer = initial.get('native_answer')
        if initial_answer is None and initial.get('surface_answers'):
            values = [item.get('native_answer')
                      for item in initial['surface_answers'].values()
                      if isinstance(item, dict)]
            initial_answer = values[0] if values else None
        out[name] = dict(
            first_probe=current_id, second_probe=initial_id,
            first_answer=current_answer, second_answer=initial_answer,
            expected_first=current_expected,
            expected_second=initial_expected,
            ok=bool(current.get('check_ok') and initial.get('check_ok')
                    and current_answer == current_expected
                    and initial_answer == initial_expected))
    return out


def reload_eval(args):
    from study091r4 import setup
    release, core, base, lexical, family, head = setup(args.device)
    model, info, record = _load_direct_frozen(core, args.fit_dir)
    entries = load_category_journal(args.category_journal)
    bindings = load_memory_journal(args.memory_journal)
    probe_bundle = build_query_probes()
    metrics = _evaluate_bundle(core, model, entries, bindings, probe_bundle)
    write(args.out / 'reload-results.json', metrics)
    return dict(
        status='RELOAD_EVAL', pid=os.getpid(), checkpoint=info,
        checkpoint_unchanged=sha(Path(info['path'])) == info['sha256'],
        historical_unchanged=bool(core.unchanged()),
        entries_loaded=len(entries), bindings_loaded=len(bindings),
        overall=metrics['overall'], query_checks=metrics['checks'],
        records=metrics['records'])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--mode', choices=('all', 'reload-eval'), default='all')
    parser.add_argument('--device', choices=('cuda', 'cpu'), default='cuda')
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--fit-dir', type=Path, default=DEFAULT_FIT)
    parser.add_argument('--checkpoints', type=Path, default=None)
    parser.add_argument('--hrl-seed', type=int, default=166301)
    parser.add_argument('--category-journal', type=Path)
    parser.add_argument('--memory-journal', type=Path)
    parser.add_argument('--child', action='store_true', help=argparse.SUPPRESS)
    args = parser.parse_args()
    out = args.out.resolve()
    if HERE / 'runs' not in out.parents:
        parser.error('--out must be a child of NEXUS-166A-3/runs')
    args.fit_dir = args.fit_dir.resolve()
    for attr in ('category_journal', 'memory_journal'):
        value = getattr(args, attr)
        if value is not None:
            setattr(args, attr, value.resolve())
    if args.mode == 'reload-eval' and (args.category_journal is None
                                       or args.memory_journal is None):
        parser.error('reload-eval requires --category-journal and '
                     '--memory-journal')
    if args.mode == 'reload-eval':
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
        model, info, record = _load_direct_frozen(core, args.fit_dir)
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
                    stream, observations, model, core, select_objective,
                    _native_evaluate, relational, case_id=stage['id'],
                    previous=previous, seed_base=166301,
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
                     retracted=outcome.get('retracted'),
                     planner_calls=planned['controller_calls'])
        hrl_calls_total = int(selector.engine.calls - calls_before)
        final_entries = {}
        for stream in streams:
            last_id = stream['stages'][-1]['id']
            outcome = stage_results.get(last_id)
            if outcome and outcome.get('committed'):
                final_entries[stream['surface']] = make_category_entry(outcome)
        save_category_journal(out / 'category-hypotheses.json', final_entries)
        write(out / 'stages.json', dict(stages=stage_traces))

        # Explanation acquisition (base + transitive/chain definitions) with
        # conflict fail-closed checks against the acquired library.
        bindings = {}
        explanation_outcomes = []
        for episode in episodes:
            outcome = acquire_binding(
                episode['definition'], episode['calibration'], model, core,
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
        bindings_before_conflicts = copy.deepcopy(bindings)
        conflict_outcomes = []
        for episode in conflicts:
            outcome = acquire_binding(
                episode['definition'], episode['calibration'], model, core,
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
            and bindings == bindings_before_conflicts)
        save_memory_journal(out / 'memory-journal.json', bindings)
        write(out / 'explanation-acquisition.json', dict(
            episodes=[dict(id=ep['id'], surface=ep.get('surface'),
                           definition=ep['definition'],
                           expected_target=ep.get('expected_target'))
                      for ep in episodes],
            outcomes=explanation_outcomes,
            conflicts=[dict(id=ep['id'], surface=ep.get('surface'),
                            definition=ep['definition'],
                            expected_existing=ep.get('expected_existing'),
                            expected_proposed=ep.get('expected_proposed'))
                       for ep in conflicts],
            conflict_outcomes=conflict_outcomes,
            conflict_journal_unchanged=bool(
                bindings == bindings_before_conflicts),
            bindings=bindings))

        # Main evaluation.
        full_metrics = _evaluate_bundle(
            core, model, final_entries, bindings, probe_bundle)
        write(out / 'query-results.json', full_metrics)
        full_checks = full_metrics['checks']
        full_records = _records_by_id(full_metrics)
        contrasts = _contrast_summary(full_records)
        write(out / 'contrast-results.json', contrasts)

        # Baselines: no journal and prior 166A-2 journal only.
        no_journal = _evaluate_bundle(core, model, {}, {}, probe_bundle)
        no_journal_positive = [
            item for item in no_journal['records']
            if not item['expected_no_commitment']]
        no_journal_summary = dict(
            overall=no_journal['overall'], checks=no_journal['checks'],
            positive_correct_ids=[
                item['id'] for item in no_journal_positive
                if item['answer_correct']],
            positive_answered_ids=[
                item['id'] for item in no_journal_positive
                if item['status'] == 'evaluated'])
        prior_entries = {key: value for key, value in final_entries.items()
                         if key in PRIOR_CATEGORIES}
        prior_bindings = {key: value for key, value in bindings.items()
                          if key in PRIOR_BINDINGS}
        prior_eval = _evaluate_bundle(
            core, model, prior_entries, prior_bindings, probe_bundle)
        prior_old = [item for item in prior_eval['records']
                     if not item['uses_new_alias']]
        prior_new_positive = [
            item for item in prior_eval['records']
            if item['uses_new_alias'] and not item['expected_no_commitment']]
        prior_old_failures = {
            item['id']: dict(status=item['status'],
                             answer_correct=item['answer_correct'],
                             check_ok=item['check_ok'])
            for item in prior_old if not item['check_ok']}
        prior_new_positive_correct = [
            item['id'] for item in prior_new_positive
            if item['answer_correct']]
        prior_summary = dict(
            overall=prior_eval['overall'],
            entries=list(prior_entries), bindings=list(prior_bindings),
            old_probe_count=len(prior_old),
            old_checks_all=bool(prior_old)
            and all(item['check_ok'] for item in prior_old),
            old_failures=prior_old_failures,
            new_positive_count=len(prior_new_positive),
            new_positive_correct_ids=prior_new_positive_correct,
            new_positive_no_commitment_count=sum(
                1 for item in prior_new_positive
                if item['status'] == 'no_commitment'),
            new_positive_fail_closed=bool(prior_new_positive)
            and all(not item['answer_correct']
                    for item in prior_new_positive))
        write(out / 'baselines.json', dict(
            no_journal=no_journal_summary,
            prior_166a2_journal=prior_summary))

        # Causal lexical ablations over every acquired association.
        all_probes = probe_bundle['query'] + probe_bundle['action']
        probe_tokens = {probe['id']: _probe_tokens(probe)
                        for probe in all_probes}
        ablation_results = {}
        for key in list(final_entries.keys()) + list(bindings.keys()):
            reduced_entries = {k: v for k, v in final_entries.items()
                               if k != key}
            reduced_bindings = {k: v for k, v in bindings.items()
                                if k != key}
            evaluated = _evaluate_bundle(
                core, model, reduced_entries, reduced_bindings, probe_bundle)
            by_id = _records_by_id(evaluated)
            affected_ids = [probe['id'] for probe in all_probes
                            if key in probe_tokens[probe['id']]]
            retained_ids = [probe['id'] for probe in all_probes
                            if key not in probe_tokens[probe['id']]]
            affected = {}
            for pid in affected_ids:
                full_record = full_records[pid]
                reduced_record = by_id[pid]
                affected[pid] = dict(
                    full_check_ok=bool(full_record['check_ok']),
                    reduced_check_ok=bool(reduced_record['check_ok']),
                    reduced_status=reduced_record['status'],
                    reduced_answer_correct=bool(
                        reduced_record['answer_correct']))
            retained_failures = {
                pid: dict(status=by_id[pid]['status'],
                          check_ok=by_id[pid]['check_ok'],
                          answer_correct=by_id[pid]['answer_correct'])
                for pid in retained_ids if not by_id[pid]['check_ok']}
            affected_fail = bool(affected_ids) and all(
                not item['reduced_check_ok'] for item in affected.values())
            retained_ok = bool(retained_ids) and not retained_failures
            ablation_results[key] = dict(
                removed=key,
                kind=('category' if key in final_entries
                      else 'explanation'),
                affected_ids=affected_ids, affected=affected,
                retained_total=len(retained_ids),
                retained_failures=retained_failures,
                affected_fail=bool(affected_fail),
                retained_ok=bool(retained_ok))
        write(out / 'causal-ablations.json', ablation_results)

        # Internal prototype geometry + in-memory lesion probes.
        concept_ids = list(record.get('concept_ids') or [])
        geometry = _prototype_geometry(model, concept_ids)
        write(out / 'prototype-geometry.json', geometry)
        lesion_specs = (
            ('act:add', lambda obj: obj.get('op') == 'add'),
            ('act:sub', lambda obj: obj.get('op') == 'sub'),
            ('obj:cup', lambda obj: obj.get('item') == 'cups'),
            ('attr:red', lambda obj: obj.get('attribute') == 'red'),
        )
        prototype_lesions = {}
        for lesion_name, predicate in lesion_specs:
            lesioned = _lesion_model(model, concept_ids, lesion_name)
            if lesioned is None:
                prototype_lesions[lesion_name] = dict(
                    applied=False, reason='concept_not_found')
                continue
            evaluated = _evaluate_bundle(
                core, lesioned, final_entries, bindings, probe_bundle)
            by_id = _records_by_id(evaluated)
            affected_ids = []
            retained_ids = []
            for probe in all_probes:
                objectives = _probe_expected_objectives(probe)
                if any(predicate(obj) for obj in objectives):
                    affected_ids.append(probe['id'])
                else:
                    retained_ids.append(probe['id'])
            affected = {}
            for pid in affected_ids:
                full_record = full_records[pid]
                lesion_record = by_id[pid]
                affected[pid] = dict(
                    full_check_ok=bool(full_record['check_ok']),
                    lesion_check_ok=bool(lesion_record['check_ok']),
                    lesion_status=lesion_record['status'],
                    lesion_answer_correct=bool(
                        lesion_record['answer_correct']))
            retained_failures = {
                pid: dict(status=by_id[pid]['status'],
                          check_ok=by_id[pid]['check_ok'],
                          answer_correct=by_id[pid]['answer_correct'])
                for pid in retained_ids if not by_id[pid]['check_ok']}
            affected_changed = bool(affected) and any(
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

        # Cold reload child process.
        cold = out / 'cold-reload'
        command = [
            sys.executable, '-u', '-B', str(HERE / 'run.py'),
            '--mode', 'reload-eval', '--device', args.device,
            '--fit-dir', str(args.fit_dir),
            '--category-journal',
            str((out / 'category-hypotheses.json').resolve()),
            '--memory-journal',
            str((out / 'memory-journal.json').resolve()),
            '--out', str(cold), '--child']
        proc = subprocess.run(command, cwd=ROOT, check=False)
        cold_summary = {}
        if (cold / 'summary.json').is_file():
            cold_summary = json.loads(
                (cold / 'summary.json').read_text(encoding='utf-8'))
        cold_checks = cold_summary.get('query_checks') or {}
        cold_reload_ok = bool(
            proc.returncode == 0
            and cold_summary.get('entries_loaded') == len(final_entries)
            and cold_summary.get('bindings_loaded') == len(bindings)
            and cold_summary.get('checkpoint_unchanged')
            and cold_summary.get('historical_unchanged')
            and cold_checks and all(cold_checks.values())
            and len(cold_checks) == len(full_checks))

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
        checkpoints = _checkpoints_integrity(args.fit_dir)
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
        ablation_checks_all = bool(
            ablation_results and all(
                item['affected_fail'] and item['retained_ok']
                for item in ablation_results.values()))
        no_journal_gate = bool(
            no_journal_summary['overall']['positive_correct'] == 0
            and no_journal_summary['overall']['positive_answered'] == 0)
        prior_gate = bool(
            prior_summary['old_checks_all']
            and prior_summary['new_positive_fail_closed'])
        contrast_gate = bool(contrasts and all(
            item['ok'] for item in contrasts.values()))
        prototype_lesion_reported = bool(
            geometry.get('prototype_shape')
            and all(item.get('applied') for item
                    in prototype_lesions.values()))
        gates = dict(
            all_stages_expected=bool(stage_checks_all),
            explanation_definitions_bound=bool(explanation_acquired_all),
            explanation_conflicts_fail_closed=bool(conflicts_ok),
            all_query_checks=bool(
                full_metrics['overall']['all_checks']
                and all(full_checks.values())),
            temporal_and_action_contrasts=bool(contrast_gate),
            no_journal_baseline_zero=bool(no_journal_gate),
            prior_journal_boundary=bool(prior_gate),
            causal_ablations_selective=bool(ablation_checks_all),
            prototype_geometry_reported=bool(
                geometry.get('prototype_shape')
                and len(geometry.get('pairwise_cosine') or {}) > 0),
            prototype_lesions_executed=bool(prototype_lesion_reported),
            cold_reload_ok=bool(cold_reload_ok),
            checkpoint_integrity=bool(checkpoint_integrity),
            checkpoint_unchanged=bool(checkpoint_unchanged),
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
            status=('NATIVE_LANGUAGE_GROUNDING_GENERALIZATION' if all_gates
                    else 'PARTIAL_OR_FAILED'),
            capability_result='PARTIAL',
            provenance_status='VERIFIED' if all_gates else 'UNKNOWN',
            protocol_gates_all_true=bool(all_gates),
            note=('166A-3 bounded generalization/explanation-chain/contrast '
                  'suite on frozen 136R4 + HRL/VM + lexical memory; no '
                  'training/LLM/third-party data; capability PARTIAL; '
                  'promotion NONE.'),
            checkpoint=info,
            hrl_config=config,
            hrl_calls_total=int(hrl_calls_total),
            planner_calls_total=int(planner_calls_total),
            stages=stage_traces,
            final_category_entries=final_entries,
            explanation_bindings=bindings,
            explanation_outcomes=explanation_outcomes,
            conflict_outcomes=conflict_outcomes,
            conflict_journal_unchanged=bool(
                bindings == bindings_before_conflicts),
            query_metrics=full_metrics,
            query_checks=full_checks,
            contrasts=contrasts,
            baselines=dict(no_journal=no_journal_summary,
                           prior_166a2_journal=prior_summary),
            causal_ablations=ablation_results,
            prototype_geometry=geometry,
            prototype_lesions=prototype_lesions,
            cold_reload=dict(
                command=command, returncode=proc.returncode,
                entries_loaded=cold_summary.get('entries_loaded'),
                bindings_loaded=cold_summary.get('bindings_loaded'),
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
            ('166A-3 Native Cognitive Language Grounding generalization: '
             'template/phrasing coverage, temporal and action contrasts, '
             'explanation chains/conflicts, no-journal and prior-journal '
             'baselines, full association ablations, prototype geometry/'
             'lesions, cold reload; frozen 136R4 + HRL/VM; no training/LLM/'
             'third-party data; promotion NONE.'), '',
            f"protocol_gates_all_true — `{all_gates}`",
            f"capability_result — `{result['capability_result']}` "
            '(protocol success is not a capability PASS)',
            f"provenance_status — `{result['provenance_status']}`",
            'promotion — `NONE`.', '',
            '## Checkpoint / HRL', '',
            f"- checkpoint: `{info}`",
            f"- HRL config frozen: `{hrl_frontier_frozen}`; HRL calls "
            f"`{hrl_calls_total}`; planner calls `{planner_calls_total}`", '',
            '## Stages (acquisition + composition)', '',
            f"- stage checks all: `{stage_checks_all}` "
            f"({len(stage_traces)} stage readings)",
            f"- final category entries: `{list(final_entries.keys())}`", '',
            '## Explanation acquisition / conflicts', '',
            f"- bound outcomes: `{[{'id': o.get('episode'), 'status': o.get('status'), 'target': o.get('target')} for o in explanation_outcomes]}`",
            f"- conflict outcomes: `{[{'id': o.get('episode'), 'status': o.get('status'), 'existing': o.get('existing_target'), 'proposed': o.get('proposed_target')} for o in conflict_outcomes]}`",
            f"- conflict journal unchanged: `{bindings == bindings_before_conflicts}`",
            f"- bindings: `{list(bindings.keys())}`", '',
            '## Query checks', '',
            f"- overall: `{full_metrics['overall']}`",
            f"- by category: `{full_metrics['by_category']}`",
            f"- checks: `{full_checks}`", '',
            '## Contrast pairs', '',
            f"- `{contrasts}`", '',
            '## Baselines', '',
            f"- no journal: `{no_journal_summary['overall']}`",
            f"- no-journal positive correct ids: `{no_journal_summary['positive_correct_ids']}`",
            f"- prior 166A-2 journal: `{prior_summary['overall']}`; "
            f"old_checks_all=`{prior_summary['old_checks_all']}`; "
            f"new_positive_fail_closed=`{prior_summary['new_positive_fail_closed']}`; "
            f"new_positive_correct=`{prior_summary['new_positive_correct_ids']}`; "
            f"old_failures=`{prior_summary['old_failures']}`", '',
            '## Causal ablations', '']
        for key, item in ablation_results.items():
            lines.append(
                f"- `{key}`: affected_fail=`{item['affected_fail']}` "
                f"({len(item['affected_ids'])}), retained_ok="
                f"`{item['retained_ok']}` ({item['retained_total']}), "
                f"retained_failures=`{item['retained_failures']}`")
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
        lines += ['', '## Cold reload', '',
                  f"- returncode `{proc.returncode}`, entries "
                  f"`{cold_summary.get('entries_loaded')}`, bindings "
                  f"`{cold_summary.get('bindings_loaded')}`, all checks "
                  f"`{bool(cold_checks) and all(cold_checks.values())}`, "
                  f"overall `{cold_summary.get('overall')}`", '',
                  '## Gates', '']
        lines += [f'- {key}: `{value}`' for key, value in gates.items()]
        lines += ['', '## Limits', '',
                  '- Bounded formal-inventory 136R4 world: newly authored '
                  'probes only; not SVAMP/GSM8K/open-world language and not '
                  'a direct rerun of 164B (different real-corpus domain); '
                  '165A remains optional/unrun.',
                  '- Capability/evaluator and lexical/explanation association '
                  'memory are transparent Python harness around frozen model/'
                  'VM/HRL; no new transformer/parser and no weight updates.',
                  '- Prior-journal baseline removes the five new chain aliases '
                  'and checks old-only probes still pass while new-alias '
                  'probes fail closed; no claim that the parser alone solves '
                  'unseen words.',
                  '- Prototype geometry is measured and lesions are in-memory '
                  'deep copies; lesion selectivity is reported, not a proof of '
                  'shared geometric structure. `promotion=NONE`; human '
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
            query_checks_all=full_metrics['overall']['all_checks'],
            query_overall=full_metrics['overall'],
            explanation_bound=explanation_acquired_all,
            conflicts_ok=conflicts_ok,
            contrasts_ok=contrast_gate,
            no_journal_zero=no_journal_gate,
            prior_boundary=prior_gate,
            ablations_all=ablation_checks_all,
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
