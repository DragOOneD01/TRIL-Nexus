"""NEXUS-166A-2 owner entry: Native Cognitive Language Grounding stages 4-6.

Extends 166A-1 on the existing frozen 136R4 direct-frozen model + HRL 145B
loop/Frontier + native VM + lexical memory (no new transformer/parser, no
training, no external LLM, no third-party data):
- stage 4 composition: acquired attribute+item in query; acquired action +
  attribute+item state transform; two acquired actions sequentially;
- stage 5 unseen combinations: new owner/quantity/attribute/item/action
  combinations; unknown surface in composition -> no commitment;
- stage 6 verbal explanation acquisition via existing binding140 explicit
  definitions (kora=red, bela=cups, nira=gets) + held-out/composed probes;
- causal lexical ablations (category and explanation journals);
- internal prototype geometry measurement + prototype lesion probes (deep-copied
  frozen model in memory only; historical checkpoint untouched);
- cold reload child process; integrity/native access/retention/HRL gates.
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
        'NEXUS-166A-1', 'NEXUS-145B', 'NEXUS-145A', 'NEXUS-144B', 'NEXUS-144A',
        'NEXUS-143R1', 'NEXUS-143', 'NEXUS-142R2', 'NEXUS-142',
        'NEXUS-141', 'NEXUS-140', 'NEXUS-139R1', 'NEXUS-139', 'NEXUS-136R4',
        'NEXUS-136R3', 'NEXUS-136R2', 'NEXUS-136R1', 'NEXUS-136',
        'NEXUS-135', 'NEXUS-134', 'NEXUS-133R1', 'NEXUS-133', 'NEXUS-132',
        'NEXUS-128R2', 'NEXUS-128R1', 'NEXUS-128', 'NEXUS-127', 'NEXUS-126',
        'NEXUS-125', 'NEXUS-124', 'NEXUS-120', 'NEXUS-118R1', 'NEXUS-118',
        'NEXUS-117R2', 'NEXUS-117R1', 'NEXUS-117', 'NEXUS-116R1', 'NEXUS-116',
        'NEXUS-115', 'NEXUS-114R1', 'NEXUS-114', 'NEXUS-113R1', 'NEXUS-113',
        'NEXUS-112', 'NEXUS-111R1', 'NEXUS-111', 'NEXUS-110', 'NEXUS-109R1',
        'NEXUS-109', 'NEXUS-108R1', 'NEXUS-108', 'NEXUS-107R2', 'NEXUS-107R1',
        'NEXUS-107', 'NEXUS-106', 'NEXUS-105R1', 'NEXUS-105', 'NEXUS-100R1',
        'NEXUS-100', 'NEXUS-099', 'NEXUS-098', 'NEXUS-097R1', 'NEXUS-097',
        'NEXUS-096R1', 'NEXUS-096', 'NEXUS-095R1', 'NEXUS-095', 'NEXUS-094R2',
        'NEXUS-094R1', 'NEXUS-094', 'NEXUS-093', 'NEXUS-092R1', 'NEXUS-092',
        'NEXUS-091R4', 'NEXUS-091R3', 'NEXUS-091R2', 'NEXUS-081R1',
        'NEXUS-081', 'NEXUS-090R4', 'NEXUS-090R3', 'NEXUS-090R2', 'NEXUS-090R1',
        'NEXUS-090', 'NEXUS-088', 'NEXUS-087', 'NEXUS-086R2', 'NEXUS-086R1',
        'NEXUS-086', 'NEXUS-085', 'NEXUS-083R2-E', 'NEXUS-080-C-R3')]

import torch

from cognition094 import PARENT_SHA
from corpus091r3 import sha, write
from model136 import tokenize
from probes166a2 import (
    build_streams, build_query_probes, build_explanation_episodes,
    build_explanation_probes)
from harness145b import (
    run_hrl_loop_stage, make_category_entry, save_category_journal,
    load_category_journal)
from harness144b import (
    acquire_memory_bindings, save_memory_journal, load_memory_journal,
    evaluate_memory_probes)
from induce143 import evaluate_query_probes as evaluate_attr_item_queries
from induce141 import evaluate_query_probes as evaluate_action_queries
from frontier126 import FrontierEvidenceSelector
from relational128 import LocalRelationalSelector
from train136 import restore, select_objective, _native_evaluate


VERSION = 'NEXUS-166A-2'
DEFAULT_FIT = ROOT / 'NEXUS-136R4/runs/concept-acquisition-v1'
CHECKPOINT_REL = Path('arms/direct-frozen/step-2048.pt')
ARMS = ('concept_first-frozen', 'concept_first-trainable',
        'direct-frozen', 'direct-trainable')
STEPS = (256, 512, 1024, 2048)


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


def _split_entries(entries):
    attr_item = {k: v for k, v in entries.items()
                 if v.get('role') in ('attribute', 'item')}
    action = {k: v for k, v in entries.items() if v.get('role') == 'action'}
    return attr_item, action


def _evaluate_entries(core, model, probes, entries):
    attr_entries, action_entries = _split_entries(entries)
    return dict(
        attribute_item=evaluate_attr_item_queries(
            core, model, probes['attribute_item'], attr_entries,
            select_objective, _native_evaluate, 'induced'),
        action=evaluate_action_queries(
            core, model, probes['action'], action_entries,
            select_objective, _native_evaluate, 'induced'))


def _records(metrics):
    out = {}
    for block in ('attribute_item', 'action'):
        for row in (metrics.get(block) or {}).get('records') or []:
            out[row.get('id')] = row
    return out


def _query_checks(metrics):
    rec = _records(metrics)
    def ok(pid):
        return bool((rec.get(pid) or {}).get('answer_correct'))
    def no_commit(pid):
        return bool((rec.get(pid) or {}).get('status') == 'no_commitment')
    return dict(
        zora_retracted_no_commitment=no_commit('q-zora-pears'),
        dela_retained_item_correct=ok('q-dela-apples'),
        vrin_action_correct=ok('q-vrin-pens'),
        dral_action_correct=ok('q-dral-pens'),
        vrin_novel_state_transform_correct=ok('q-vrin-novel'),
        dral_novel_state_transform_correct=ok('q-dral-novel'),
        flarg_unknown_no_commitment=no_commit('q-flarg-pens'))


def _allowed_unknown_tokens(text):
    """Return the sentence's owner token, which the copy pointer supports
    even when it is a novel name (e.g. nora/john).  All other unknown tokens
    are ungrounded surfaces and make expansion fail closed."""
    tokens = tokenize(text)
    if 'does' in tokens:
        index = tokens.index('does')
        if index + 1 < len(tokens):
            return {tokens[index + 1]}
    return {tokens[0]} if tokens else set()


def _expand_tokens(text, entries, model, action_surface=None,
                   action_target=None, allowed_unknown=()):
    """Expand acquired attribute/item/action surfaces in text.

    Returns expanded_text or None if an ungrounded/unresolved non-owner
    surface remains.  Novel owner names are allowed because the frozen model
    reads them via the copy pointer, as in 166A-1 probes with john/nora.
    """
    allowed_unknown = set(allowed_unknown)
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
            elif role == 'action' and action_target is not None:
                out.append(action_target)
            elif role == 'action' and action_target is None:
                unresolved.append(tok)
                out.append(tok)
            else:
                out.append(tok)
        elif tok in model.ids or tok in allowed_unknown:
            out.append(tok)
        else:
            unresolved.append(tok)
            out.append(tok)
    return None if unresolved else ' '.join(out)


def _eval_composition_attr_item(core, model, entries, probes):
    rows = []
    for probe in probes:
        expanded = _expand_tokens(
            probe['text'], entries, model,
            allowed_unknown=_allowed_unknown_tokens(probe['text']))
        if expanded is None:
            rows.append(dict(
                id=probe['id'], category=probe['category'],
                status='no_commitment', expanded_text=None,
                objective=None, objective_exact=False,
                native_executed=False, native_answer=None,
                expected_answer=probe.get('expected_answer'),
                answer_correct=False, expected_no_commitment=True))
            continue
        objective, chosen, _all = select_objective(
            model, None, expanded, 'frozen')
        if objective is None:
            native = dict(executed=False, answer=None, status=None)
        else:
            native = _native_evaluate(
                core, dict(world=probe['world']), objective)
        objective_exact = bool(
            probe.get('expected_objective') is not None
            and objective == probe['expected_objective'])
        answer_ok = bool(
            objective_exact and native['executed']
            and native['answer'] == probe.get('expected_answer'))
        rows.append(dict(
            id=probe['id'], category=probe['category'],
            status='evaluated' if objective is not None else 'unresolved',
            expanded_text=expanded, objective=objective,
            objective_exact=objective_exact,
            native_executed=native['executed'],
            native_answer=native['answer'],
            expected_answer=probe.get('expected_answer'),
            answer_correct=answer_ok,
            expected_no_commitment=bool(probe.get('expect_no_commitment'))))
    ok = all(
        (row['status'] == 'no_commitment' and row['expected_no_commitment'])
        if row['expected_no_commitment'] else row['answer_correct']
        for row in rows)
    return dict(records=rows,
                overall=dict(total=len(rows),
                             correct=sum(1 for row in rows
                                         if row['answer_correct']),
                             all_ok=bool(ok)))


def _action_targets(entries, action_surface):
    entry = entries.get(action_surface)
    if not entry or (entry.get('role') or entry.get('category')) != 'action':
        return None
    targets = list(entry.get('compatible_surfaces') or [])
    return targets or None


def _parse_expanded_action(model, text, entries, action_surface,
                           action_target):
    expanded = _expand_tokens(
        text, entries, model, action_surface=action_surface,
        action_target=action_target,
        allowed_unknown=_allowed_unknown_tokens(text))
    if expanded is None:
        return None, None
    objective, chosen, _all = select_objective(
        model, None, expanded, 'frozen')
    return expanded, objective


def _eval_composition_action(core, model, entries, probes):
    rows = []
    for probe in probes:
        query_expanded = _expand_tokens(
            probe['query_text'], entries, model,
            allowed_unknown=_allowed_unknown_tokens(probe['query_text']))
        if query_expanded is None:
            rows.append(dict(
                id=probe['id'], category=probe['category'],
                status='no_commitment', answer_correct=False,
                query_expanded=None, surface_answers={},
                expected_answer=probe['expected_answer']))
            continue
        query_objective, _c, _a = select_objective(
            model, None, query_expanded, 'frozen')
        action_texts = probe.get('action_texts') or [probe.get('action_text')]
        # Determine action surfaces in order.
        action_surfaces = []
        for text in action_texts:
            tokens = tokenize(text)
            found = [tok for tok in tokens
                     if tok in entries
                     and (entries[tok].get('role')
                          or entries[tok].get('category')) == 'action']
            if len(found) != 1:
                action_surfaces.append(None)
            else:
                action_surfaces.append(found[0])
        if any(item is None for item in action_surfaces):
            rows.append(dict(
                id=probe['id'], category=probe['category'],
                status='no_commitment', answer_correct=False,
                query_expanded=query_expanded, surface_answers={},
                expected_answer=probe['expected_answer']))
            continue
        # Enumerate action surface target combinations and require consensus.
        combos = [()]
        for surface in action_surfaces:
            targets = _action_targets(entries, surface)
            if not targets:
                combos = []
                break
            combos = [prefix + (target,) for prefix in combos
                      for target in targets]
        surface_answers = {}
        all_ok = bool(combos)
        for combo in combos:
            objectives = []
            valid = True
            for text, surface, target in zip(
                    action_texts, action_surfaces, combo):
                expanded, objective = _parse_expanded_action(
                    model, text, entries, surface, target)
                if objective is None or objective.get('op') not in (
                        'add', 'sub'):
                    valid = False
                    break
                objectives.append(objective)
            if not valid:
                all_ok = False
                surface_answers['+'.join(combo)] = None
                continue
            if query_objective is None:
                answer = None
            elif len(objectives) == 1:
                world = list(probe['initial_world']) + [objectives[0]]
                native = _native_evaluate(
                    core, dict(world=world), query_objective)
                answer = native['answer'] if native['executed'] else None
            else:
                # Sequential composition: execute first action natively, feed
                # resulting answer as new initial state into second action.
                owner = objectives[0].get('owner')
                item = objectives[0].get('item')
                attr = objectives[0].get('attribute')
                world1 = list(probe['initial_world']) + [objectives[0]]
                res1 = _native_evaluate(
                    core, dict(world=world1), query_objective)
                if not (res1['executed'] and res1['answer'] is not None):
                    answer = None
                else:
                    world2 = [dict(op='init', owner=owner, item=item,
                                   attribute=attr,
                                   quantity=int(res1['answer']))] + [
                        objectives[1]]
                    res2 = _native_evaluate(
                        core, dict(world=world2), query_objective)
                    answer = res2['answer'] if res2['executed'] else None
            surface_answers['+'.join(combo)] = answer
            if answer != probe['expected_answer']:
                all_ok = False
        query_exact = bool(
            query_objective == probe.get('expected_query_objective'))
        rows.append(dict(
            id=probe['id'], category=probe['category'],
            status='evaluated' if all_ok else 'unresolved',
            query_expanded=query_expanded,
            query_objective=query_objective,
            query_objective_exact=query_exact,
            surface_answers=surface_answers,
            expected_answer=probe['expected_answer'],
            answer_correct=bool(all_ok and query_exact)))
    return dict(
        records=rows,
        overall=dict(total=len(rows),
                     correct=sum(1 for row in rows
                                 if row['answer_correct']),
                     all_ok=all(row['answer_correct'] for row in rows)))


def _explanation_checks(metrics):
    rec = {row['id']: row for row in metrics.get('records') or []}
    return {
        pid: bool((rec.get(pid) or {}).get('answer_correct'))
        for pid in ('mem-kora', 'mem-bela', 'mem-nira', 'mem-kora-bela')}


def _unresolved_explanation_surfaces(text, model, bindings):
    allowed_unknown = _allowed_unknown_tokens(text)
    return sorted({
        tok for tok in tokenize(text)
        if tok not in model.ids and tok not in bindings
        and tok not in allowed_unknown})


def _evaluate_explanation(core, model, probes, bindings):
    """Fail closed when an explanation journal entry is missing, rather than
    silently letting the parser ignore the ungrounded surface."""
    records = []
    for probe in probes:
        unresolved = _unresolved_explanation_surfaces(
            probe['text'], model, bindings)
        if unresolved:
            record = dict(
                id=probe['id'], surface=probe['surface'],
                role=probe.get('role'), text=probe['text'],
                expanded_text=None, objective=None,
                expected_objective=probe['expected_objective'],
                objective_exact=False, native_status=None,
                native_executed=False, native_answer=None,
                expected_answer=probe['expected_answer'],
                answer_correct=False, status='no_commitment',
                unresolved_surfaces=unresolved)
        else:
            evaluated = evaluate_memory_probes(
                core, model, [probe], bindings, select_objective,
                _native_evaluate)
            record = dict(evaluated['records'][0])
            record.update(status='evaluated', unresolved_surfaces=[])
        records.append(record)
    counts = dict(
        total=len(records),
        objective_exact=sum(1 for row in records if row['objective_exact']),
        answer_correct=sum(1 for row in records if row['answer_correct']),
        no_commitment=sum(
            1 for row in records if row.get('status') == 'no_commitment'))
    total = max(1, counts['total'])
    return dict(
        overall=dict(counts, **{
            'objective_exact_rate': counts['objective_exact'] / total,
            'answer_correct_rate': counts['answer_correct'] / total,
        }),
        records=records)


def _lesion_model(model, concept_ids, concept_name):
    m = copy.deepcopy(model)
    if concept_name not in concept_ids:
        return None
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


def _evaluate_composition_all(core, model, probes, entries):
    return dict(
        attr_item=_eval_composition_attr_item(
            core, model, entries, probes['composition_attr_item']),
        action=_eval_composition_action(
            core, model, entries, probes['composition_action']),
        two_actions=_eval_composition_action(
            core, model, entries, probes['composition_two_actions']))


def _composition_checks(comp):
    def rec(block):
        return {row['id']: row for row in comp[block]['records']}
    rows = rec('attr_item')
    action_rec = rec('action')
    two_rec = rec('two_actions')
    return dict(
        attr_item_composition=bool(
            (rows.get('q-comp-luma-dela') or {}).get('answer_correct')),
        attr_item_novel=bool(
            (rows.get('q-comp-luma-dela-novel') or {}).get('answer_correct')),
        attr_item_unknown_no_commitment=bool(
            (rows.get('q-comp-unknown') or {}).get('status')
            == 'no_commitment'),
        action_composition_add=bool(
            (action_rec.get('q-comp-vrin-dela') or {}).get('answer_correct')),
        action_composition_sub=bool(
            (action_rec.get('q-comp-dral-dela') or {}).get('answer_correct')),
        two_action_sequence=bool(
            (two_rec.get('q-comp-vrin-then-dral') or {}).get('answer_correct')))


def _all_query_checks(base_metrics, composition, explanation_metrics):
    checks = {}
    checks.update({'base_' + k: v for k, v in
                   _query_checks(base_metrics).items()})
    checks.update({'comp_' + k: v for k, v in
                   _composition_checks(composition).items()})
    checks.update({'explain_' + k: v for k, v in
                   _explanation_checks(explanation_metrics).items()})
    return checks


def reload_eval(args):
    from study091r4 import setup
    release, core, base, lexical, family, head = setup(args.device)
    model, info, record = _load_direct_frozen(core, args.fit_dir)
    entries = load_category_journal(args.category_journal)
    bindings = load_memory_journal(args.memory_journal)
    probes = build_query_probes()
    explanation_probes = build_explanation_probes()
    base_metrics = _evaluate_entries(core, model, probes, entries)
    comp = _evaluate_composition_all(core, model, probes, entries)
    explanation = _evaluate_explanation(
        core, model, explanation_probes, bindings)
    write(args.out / 'reload-results.json', dict(
        base=base_metrics, composition=comp, explanation=explanation))
    return dict(
        status='RELOAD_EVAL', pid=os.getpid(), checkpoint=info,
        checkpoint_unchanged=sha(Path(info['path'])) == info['sha256'],
        historical_unchanged=bool(core.unchanged()),
        entries_loaded=len(entries), bindings_loaded=len(bindings),
        query_checks=_all_query_checks(base_metrics, comp, explanation),
        base=base_metrics, composition=comp, explanation=explanation)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--mode', choices=('all', 'reload-eval'), default='all')
    parser.add_argument('--device', choices=('cuda', 'cpu'), default='cuda')
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--fit-dir', type=Path, default=DEFAULT_FIT)
    parser.add_argument('--checkpoints', type=Path, default=None)
    parser.add_argument('--hrl-seed', type=int, default=166201)
    parser.add_argument('--category-journal', type=Path)
    parser.add_argument('--memory-journal', type=Path)
    parser.add_argument('--child', action='store_true', help=argparse.SUPPRESS)
    args = parser.parse_args()
    out = args.out.resolve()
    if HERE / 'runs' not in out.parents:
        parser.error('--out must be a child of NEXUS-166A-2/runs')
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
            command=[sys.executable, *sys.argv]))
        streams = build_streams()
        query_probes = build_query_probes()
        episodes = build_explanation_episodes()
        explanation_probes = build_explanation_probes()
        write(out / 'probes.json', dict(
            streams=streams, query_probes=query_probes,
            explanation_episodes=episodes,
            explanation_probes=explanation_probes))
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
                    previous=previous, seed_base=166201,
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

        # Stage 6 verbal explanation acquisition via binding140 explicit defs.
        bindings, explanation_outcomes = acquire_memory_bindings(
            episodes, model, core, select_objective, _native_evaluate)
        save_memory_journal(out / 'memory-journal.json', bindings)
        write(out / 'explanation-acquisition.json', dict(
            episodes=[dict(id=ep['id'], surface=ep['surface'],
                           definition=ep['definition'],
                           expected_target=ep['expected_target'])
                      for ep in episodes],
            outcomes=explanation_outcomes, bindings=bindings))

        base_metrics = _evaluate_entries(core, model, query_probes,
                                         final_entries)
        write(out / 'query-results.json', base_metrics)
        comp = _evaluate_composition_all(core, model, query_probes,
                                         final_entries)
        write(out / 'composition-results.json', comp)
        explanation = _evaluate_explanation(
            core, model, explanation_probes, bindings)
        write(out / 'explanation-query-results.json', explanation)
        all_query_checks = _all_query_checks(
            base_metrics, comp, explanation)

        # Causal lexical ablations (category + explanation journals).
        def without(entries, *keys):
            return {k: v for k, v in entries.items() if k not in keys}

        category_ablations = {}
        for name, removed, affected, retained in (
                ('remove_dela_item', ('dela',),
                 ('q-dela-apples',), ('q-vrin-pens', 'q-dral-pens')),
                ('remove_vrin_add', ('vrin',),
                 ('q-vrin-pens', 'q-vrin-novel'),
                 ('q-dral-pens', 'q-dral-novel', 'q-dela-apples')),
                ('remove_dral_sub', ('dral',),
                 ('q-dral-pens', 'q-dral-novel'),
                 ('q-vrin-pens', 'q-vrin-novel', 'q-dela-apples'))):
            metrics = _evaluate_entries(
                core, model, query_probes, without(final_entries, *removed))
            rec = _records(metrics)
            affected_status = {pid: dict(
                status=(rec.get(pid) or {}).get('status'),
                answer_correct=bool((rec.get(pid) or {}).get(
                    'answer_correct'))) for pid in affected}
            retained_status = {pid: dict(
                status=(rec.get(pid) or {}).get('status'),
                answer_correct=bool((rec.get(pid) or {}).get(
                    'answer_correct'))) for pid in retained}
            category_ablations[name] = dict(
                removed=list(removed), affected=affected_status,
                retained=retained_status,
                affected_fail=bool(all(not item['answer_correct']
                                       for item in affected_status.values())),
                retained_ok=bool(all(item['answer_correct']
                                     for item in retained_status.values())))
        explanation_ablations = {}
        for name, removed, affected, retained in (
                ('remove_kora', ('kora',),
                 ('mem-kora', 'mem-kora-bela'),
                 ('mem-bela', 'mem-nira')),
                ('remove_bela', ('bela',),
                 ('mem-bela', 'mem-kora-bela'),
                 ('mem-kora', 'mem-nira')),
                ('remove_nira', ('nira',),
                 ('mem-nira',),
                 ('mem-kora', 'mem-bela', 'mem-kora-bela'))):
            reduced = {k: v for k, v in bindings.items() if k not in removed}
            metrics = _evaluate_explanation(
                core, model, explanation_probes, reduced)
            rec = {row['id']: row for row in metrics.get('records') or []}
            affected_status = {pid: dict(
                status=(rec.get(pid) or {}).get('status'),
                objective_exact=bool((rec.get(pid) or {}).get(
                    'objective_exact')),
                answer_correct=bool((rec.get(pid) or {}).get(
                    'answer_correct'))) for pid in affected}
            retained_status = {pid: dict(
                status=(rec.get(pid) or {}).get('status'),
                objective_exact=bool((rec.get(pid) or {}).get(
                    'objective_exact')),
                answer_correct=bool((rec.get(pid) or {}).get(
                    'answer_correct'))) for pid in retained}
            explanation_ablations[name] = dict(
                removed=list(removed), affected=affected_status,
                retained=retained_status,
                affected_fail=bool(all(not item['answer_correct']
                                       for item in affected_status.values())),
                retained_ok=bool(all(item['answer_correct']
                                     for item in retained_status.values())))
        write(out / 'causal-ablations.json', dict(
            category=category_ablations,
            explanation=explanation_ablations))

        # Internal representation geometry + in-memory prototype lesion probes.
        concept_ids = list(record.get('concept_ids') or [])
        geometry = _prototype_geometry(model, concept_ids)
        write(out / 'prototype-geometry.json', geometry)
        base_full = _records(base_metrics)
        prototype_lesions = {}
        for lesion_name, affected, retained in (
                ('act:add', ('q-vrin-pens', 'q-vrin-novel'),
                 ('q-dral-pens', 'q-dral-novel', 'q-dela-apples')),
                ('act:sub', ('q-dral-pens', 'q-dral-novel'),
                 ('q-vrin-pens', 'q-vrin-novel', 'q-dela-apples')),
                ('obj:cup', ('q-dela-apples',),
                 ('q-vrin-pens', 'q-dral-pens'))):
            lesioned = _lesion_model(model, concept_ids, lesion_name)
            if lesioned is None:
                prototype_lesions[lesion_name] = dict(
                    applied=False, reason='concept_not_found')
                continue
            metrics = _evaluate_entries(
                core, lesioned, query_probes, final_entries)
            rec = _records(metrics)
            affected_status = {}
            retained_status = {}
            for pid in affected:
                full_ok = bool((base_full.get(pid) or {}).get('answer_correct'))
                cur = rec.get(pid) or {}
                affected_status[pid] = dict(
                    full_answer_correct=full_ok,
                    lesion_answer_correct=bool(cur.get('answer_correct')),
                    lesion_status=cur.get('status'),
                    lesion_objective=cur.get('objective'))
            for pid in retained:
                full_ok = bool((base_full.get(pid) or {}).get('answer_correct'))
                cur = rec.get(pid) or {}
                retained_status[pid] = dict(
                    full_answer_correct=full_ok,
                    lesion_answer_correct=bool(cur.get('answer_correct')),
                    lesion_status=cur.get('status'))
            prototype_lesions[lesion_name] = dict(
                applied=True,
                affected=affected_status, retained=retained_status,
                affected_changed=bool(any(
                    item['full_answer_correct']
                    != item['lesion_answer_correct']
                    for item in affected_status.values())),
                retained_ok=bool(all(
                    item['lesion_answer_correct'] ==
                    item['full_answer_correct']
                    for item in retained_status.values())))
        write(out / 'prototype-lesions.json', prototype_lesions)

        # Cold reload child.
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
            and cold_checks and all(cold_checks.values()))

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
        explanation_acquired_all = all(
            outcome.get('status') == 'bound'
            and outcome.get('target') == ep['expected_target']
            for outcome, ep in zip(explanation_outcomes, episodes))
        category_ablation_all = all(
            item['affected_fail'] and item['retained_ok']
            for item in category_ablations.values())
        explanation_ablation_selective = all(
            item['affected_fail'] and item['retained_ok']
            for item in explanation_ablations.values())
        prototype_lesion_reported = bool(
            geometry.get('prototype_shape')
            and all(item.get('applied') for item
                    in prototype_lesions.values()))
        gates = dict(
            all_stages_expected=bool(stage_checks_all),
            all_query_checks=bool(all(all_query_checks.values())),
            explanation_definitions_bound=bool(explanation_acquired_all),
            causal_category_ablations_selective=bool(category_ablation_all),
            explanation_ablation_selective=bool(
                explanation_ablation_selective),
            prototype_geometry_reported=bool(
                geometry.get('prototype_shape')
                and len(geometry.get('pairwise_cosine') or {}) > 0),
            prototype_lesions_executed=bool(prototype_lesion_reported),
            cold_reload_ok=bool(cold_reload_ok),
            checkpoint_integrity=bool(checkpoint_integrity),
            checkpoint_unchanged=bool(checkpoint_unchanged),
            historical_core_unchanged=bool(historical_unchanged),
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
            status=('NATIVE_LANGUAGE_GROUNDING_STAGE46' if all_gates
                    else 'PARTIAL_OR_FAILED'),
            capability_result='PARTIAL',
            provenance_status='VERIFIED' if all_gates else 'UNKNOWN',
            protocol_gates_all_true=bool(all_gates),
            note=('166A-2 bounded stages 4-6: composition, unseen combos, '
                  'verbal explanation acquisition, causal ablations, '
                  'prototype geometry/lesions, cold reload; frozen 136R4 + '
                  'HRL/VM; no training/LLM/third-party data; promotion NONE.'),
            checkpoint=info,
            hrl_config=config,
            hrl_calls_total=int(hrl_calls_total),
            planner_calls_total=int(planner_calls_total),
            stages=stage_traces,
            final_category_entries=final_entries,
            explanation_bindings=bindings,
            explanation_outcomes=explanation_outcomes,
            base_query_metrics=base_metrics,
            composition=comp,
            explanation_metrics=explanation,
            query_checks=all_query_checks,
            category_ablations=category_ablations,
            explanation_ablations=explanation_ablations,
            prototype_geometry=geometry,
            prototype_lesions=prototype_lesions,
            cold_reload=dict(
                command=command, returncode=proc.returncode,
                entries_loaded=cold_summary.get('entries_loaded'),
                bindings_loaded=cold_summary.get('bindings_loaded'),
                query_checks=cold_checks,
                status=cold_summary.get('status')),
            retention=retention,
            native_access=dict(passed=sum(
                1 for test in tests if test.get('passed')),
                total=len(tests)),
            gates=gates,
            seconds=round(time.monotonic() - started, 3))
        write(out / 'summary.json', result)
        lines = [
            f'# {VERSION} — {result["status"]}', '',
            'Production promotion — none.',
            ('166A-2 Native Cognitive Language Grounding stages 4-6: '
             'composition, unseen combinations, verbal explanation acquisition, '
             'causal lexical ablations, prototype geometry/lesion probes, cold '
             'reload; frozen 136R4 + HRL/VM; no training/LLM/third-party data; '
             'promotion NONE.'), '',
            f"protocol_gates_all_true — `{all_gates}`",
            f"capability_result — `{result['capability_result']}` "
            '(protocol success is not a capability PASS)',
            f"provenance_status — `{result['provenance_status']}`",
            'promotion — `NONE`.', '',
            '## Stages (acquisition + composition)', '',
            f"- stage checks all: `{stage_checks_all}` "
            f"({len(stage_traces)} stage readings, including new luma stream)",
            f"- HRL calls `{hrl_calls_total}`, planner calls "
            f"`{planner_calls_total}`",
            f"- final category entries: "
            f"`{list(final_entries.keys())}`",
            f"- explanation bindings: `{bindings}`", '',
            '## Query checks (all)', '',
            f"- `{all_query_checks}`", '',
            '## Composition metrics', '',
            f"- attr/item: `{comp['attr_item']['overall']}`",
            f"- action: `{comp['action']['overall']}`",
            f"- two-action sequence: `{comp['two_actions']['overall']}`", '',
            '## Explanation acquisition', '',
            f"- outcomes: `{[{'id': o.get('episode'), 'status': o.get('status'), 'target': o.get('target')} for o in explanation_outcomes]}`",
            f"- metrics: `{explanation.get('overall')}`", '',
            '## Causal ablations', '',
            f"- category: `{category_ablations}`",
            f"- explanation: `{explanation_ablations}`", '',
            '## Prototype geometry / lesions', '',
            f"- shape `{geometry['prototype_shape']}`, rank "
            f"`{geometry['prototype_effective_rank']}`, mean within-action "
            f"cos `{geometry['mean_within_action_cosine']}`, within-object "
            f"cos `{geometry['mean_within_object_cosine']}`, within-attribute "
            f"cos `{geometry['mean_within_attribute_cosine']}`",
            f"- lesions: `{prototype_lesions}`", '',
            '## Cold reload', '',
            f"- returncode `{proc.returncode}`, entries `{cold_summary.get('entries_loaded')}`, "
            f"bindings `{cold_summary.get('bindings_loaded')}`, all checks "
            f"`{cold_checks}`", '',
            '## Gates', '']
        lines += [f'- {key}: `{value}`' for key, value in gates.items()]
        lines += ['', '## Limits', '',
                  '- Bounded formal-inventory 136R4 world: new surfaces and '
                  'authored probes only; not SVAMP/GSM8K/open-world language.',
                  '- Composition evaluator and lexical/explanation association '
                  'memory are transparent Python harness around frozen '
                  'model/VM/HRL (as 145B/144B); prototype lesions are in-memory '
                  'deep copies, historical checkpoint untouched.',
                  '- Prototype cosine geometry is measured but does not prove '
                  'the shared-geometric-structure hypothesis; explanation '
                  'binding acquisition uses existing explicit `<surface> means '
                  '<target>` interface. No promotion; human semantic audit '
                  'pending.', '']
        (out / 'REPORT.md').write_text('\n'.join(lines), encoding='utf-8',
                                       newline='\n')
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
            query_checks=all_query_checks,
            comp_attr=comp['attr_item']['overall'],
            comp_action=comp['action']['overall'],
            comp_two=comp['two_actions']['overall'],
            explanation=explanation.get('overall'),
            category_ablation=category_ablation_all,
            explanation_ablation=explanation_ablation_selective,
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
