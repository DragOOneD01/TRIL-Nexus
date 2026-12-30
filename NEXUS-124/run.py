"""NEXUS-124 owner entry point: Evidence-Grounded Intermediate Competency Discovery.

Bounded isolated symbolic mechanism over the native 015G formal VM:
1. acquire seed competencies with the whole-root library;
2. for each target case, try the target with the seed library;
3. if it fails, enumerate a bounded pool of new unary intermediate procedures
   composed from the current library/base primitives; test whether adding one
   as a library leaf makes the target visible examples solvable;
4. exactly one new behavioral class -> commit, retry target, run no-h ablation
   and optional independent transfer; multiple classes -> preserve ambiguity
   and do not commit; no class -> abstain and do not fabricate a procedure.

Holdout examples are scoring-only and never used by discovery or commitment.
No HRL integration, no neural weights, no external LLM; promotion remains NONE.
"""

import argparse
import hashlib
import json
from pathlib import Path
import sys
import time
import traceback
from zipfile import ZIP_DEFLATED, ZIP_STORED, ZipFile


HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path[1:1] = [str(ROOT), str(ROOT / 'NEXUS-120'), str(ROOT / 'NEXUS-124')]

import nexus015g as G
from tasks124 import ALL_TASKS, CONTROL_CASES, SEED_TASKS
from synth120 import (
    MAX_SIZE, NODE_BUDGET, _call_names, _definition, _expressions_by_size,
    add_library_entry, base_memory, evaluate_holdout, load_library,
    save_library, solve_task,
)


VERSION = 'NEXUS-124'
AUX_MAX_SIZE = 3
PROBE_INPUTS = (0, 1, 2, 3, 4)
SAMPLE_INPUTS = (0, 1, 2, 3)
VM_LIMIT = 200000
VM_SECONDS = 3
AUX_NAME = '__aux_candidate__'


def log(folder):
    def emit(stage, fields=None, **kwargs):
        payload = dict(stage=stage)
        if fields:
            payload.update(fields)
        payload.update(kwargs)
        line = json.dumps(payload, ensure_ascii=True, allow_nan=False)
        with (folder / 'diagnostics.jsonl').open('a', encoding='utf-8') as stream:
            stream.write(line + '\n')
        print(line, flush=True)
    return emit


def sha_file(path):
    digest = hashlib.sha256()
    with Path(path).open('rb') as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b''):
            digest.update(chunk)
    return digest.hexdigest()


def write_json(path, data):
    with Path(path).open('x', encoding='utf-8', newline='\n') as stream:
        json.dump(data, stream, indent=2, ensure_ascii=False, allow_nan=False)


def contains_var(expr, name='a'):
    if not isinstance(expr, tuple):
        return False
    if expr[0] == 'var':
        return expr[1] == name
    if expr[0] == 'call':
        return any(contains_var(arg, name) for arg in expr[2])
    if expr[0] == 'match':
        return (any(contains_var(value, name) for value in expr[1])
                or any(contains_var(body, name) for _patterns, body in expr[2]))
    return False


def evaluate_expression(expr, x, mem, selector):
    local_mem = dict(mem)
    local_mem['__candidate__'] = _definition(
        ['a'], expr, 'NEXUS-124:candidate',
        sorted(_call_names(expr) - {'S', 'add'}))
    try:
        value, _steps = G.VM(local_mem, selector, VM_LIMIT, VM_SECONDS).run(
            ('call', '__candidate__', [('num', int(x))]))
    except G.Blocked:
        return None
    return value if type(value) is int else None


def evaluate_library_call(name, x, mem, selector):
    try:
        value, _steps = G.VM(mem, selector, VM_LIMIT, VM_SECONDS).run(
            ('call', name, [('num', int(x))]))
    except G.Blocked:
        return None
    return value if type(value) is int else None


def probe_values(expr, mem, selector):
    values = []
    for x in PROBE_INPUTS:
        value = evaluate_expression(expr, x, mem, selector)
        if value is None:
            return None
        values.append(value)
    return tuple(values)


def library_behaviors(library, mem, selector):
    behaviors = set()
    for name in library:
        values = []
        for x in PROBE_INPUTS:
            value = evaluate_library_call(name, x, mem, selector)
            if value is None:
                values = None
                break
            values.append(value)
        if values is not None:
            behaviors.add(tuple(values))
    return behaviors


def build_candidate_pool(library, mem):
    """Bounded pool of new unary procedures over current library/base grammar."""
    selector = G.Selector()
    by_size = _expressions_by_size(sorted(library), AUX_MAX_SIZE)
    existing = library_behaviors(library, mem, selector)
    identity = tuple(PROBE_INPUTS)
    seen = set(existing)
    pool = []
    for size in range(2, AUX_MAX_SIZE + 1):
        for expr in by_size.get(size, []):
            if not contains_var(expr, 'a'):
                continue
            values = probe_values(expr, mem, selector)
            if values is None:
                continue
            if len(set(values)) <= 1 or values == identity:
                continue
            if values in seen:
                continue
            seen.add(values)
            pool.append(dict(
                ast=expr,
                size=size,
                probe_outputs=list(values),
                uses_library=sorted(_call_names(expr) & set(library)),
            ))
    return pool


def solve_with_mem(task, library_names, mem):
    selector = G.Selector()
    started = time.perf_counter()
    solved = solve_task(
        task['visible'], library_names, mem, selector,
        max_size=MAX_SIZE, node_budget=NODE_BUDGET)
    elapsed = time.perf_counter() - started
    holdout = evaluate_holdout(solved['ast'], task['holdout'], mem, selector)
    return dict(
        found=solved['found'],
        reason=solved['reason'],
        nodes=solved['nodes'],
        ast=solved['ast'],
        expression_size=solved['size'],
        used_library=solved['used_library'],
        seconds=elapsed,
        holdout=holdout,
    )


def test_candidates(target, library, mem, pool):
    enabling = []
    tested = 0
    total_nodes = 0
    total_seconds = 0.0
    selector = G.Selector()
    for candidate in pool:
        temp_mem = dict(mem)
        temp_mem[AUX_NAME] = _definition(
            ['a'], candidate['ast'], 'NEXUS-124:aux-candidate',
            candidate['uses_library'])
        started = time.perf_counter()
        solved = solve_task(
            target['visible'], sorted(library) + [AUX_NAME], temp_mem,
            selector, max_size=MAX_SIZE, node_budget=NODE_BUDGET)
        elapsed = time.perf_counter() - started
        tested += 1
        total_nodes += solved['nodes']
        total_seconds += elapsed
        if solved['found']:
            enabling.append(dict(
                candidate=candidate,
                target_ast_preview=solved['ast'],
                target_size_preview=solved['size'],
                target_nodes=solved['nodes'],
                target_seconds=solved['seconds'],
            ))
    return enabling, dict(tested=tested, nodes=total_nodes, seconds=total_seconds)


def reload_checks_for_case(folder, library, mem, final_solutions):
    pre_selector = G.Selector()
    pre_outputs = {
        name: [evaluate_library_call(name, x, mem, pre_selector)
               for x in SAMPLE_INPUTS]
        for name in sorted(library)
    }
    save_library(folder / 'library.json', library)
    reloaded_library, reloaded_mem = load_library(folder / 'library.json')
    selector = G.Selector()
    entries_match = (len(reloaded_library) == len(library)
                     and set(reloaded_library) == set(library))
    entry_checks = []
    for name in sorted(reloaded_library):
        before = pre_outputs.get(name)
        after = [evaluate_library_call(name, x, reloaded_mem, selector)
                 for x in SAMPLE_INPUTS]
        values_ok = (before is not None
                     and all(value is not None for value in before)
                     and all(value is not None for value in after)
                     and before == after)
        entry_checks.append(dict(
            name=name,
            task_id=reloaded_library[name].get('task_id'),
            sample_inputs=list(SAMPLE_INPUTS),
            before_outputs=before,
            after_outputs=after,
            ok=bool(values_ok)))
    solution_checks = []
    for item in final_solutions:
        if not item['found'] or item['ast'] is None:
            continue
        task = item['task']
        visible = evaluate_holdout(
            item['ast'], task['visible'], reloaded_mem, selector)
        holdout = evaluate_holdout(
            item['ast'], task['holdout'], reloaded_mem, selector)
        solution_checks.append(dict(
            role=item['role'],
            task_id=task['id'],
            visible=f"{visible['correct']}/{visible['total']}",
            holdout=f"{holdout['correct']}/{holdout['total']}",
            ok=(visible['correct'] == visible['total']
                and holdout['correct'] == holdout['total'])))
    ok = (entries_match
          and all(item['ok'] for item in entry_checks)
          and all(item['ok'] for item in solution_checks))
    return dict(
        entries=len(reloaded_library),
        entries_match=entries_match,
        entry_checks=entry_checks,
        solution_checks=solution_checks,
        all_reloaded_correct=bool(ok),
    )


def run_seed(folder, emit):
    mem = base_memory()
    library = {}
    records = []
    start = time.perf_counter()
    for task in SEED_TASKS:
        selector = G.Selector()
        solved = solve_task(
            task['visible'], sorted(library), mem, selector,
            max_size=MAX_SIZE, node_budget=NODE_BUDGET)
        holdout = evaluate_holdout(solved['ast'], task['holdout'], mem, selector)
        entry = None
        if solved['found']:
            entry = add_library_entry(
                library, mem, task['id'], solved['ast'], solved['used_library'])
        records.append(dict(
            task_id=task['id'],
            found=solved['found'],
            reason=solved['reason'],
            nodes=solved['nodes'],
            ast=solved['ast'],
            expression_size=solved['size'],
            used_library=solved['used_library'],
            seconds=solved['seconds'],
            holdout=holdout,
            library_entry=entry,
        ))
        emit('SEED', dict(
            task=task['id'], found=solved['found'], nodes=solved['nodes'],
            used_library=solved['used_library'], library_entry=entry))
    elapsed = time.perf_counter() - start
    if any(not record['found'] for record in records):
        raise RuntimeError('Seed competency acquisition failed')
    seed_folder = folder / 'seed'
    seed_folder.mkdir(parents=True, exist_ok=False)
    persistence = reload_checks_for_case(seed_folder, library, mem, [])
    return dict(
        records=records,
        library_entries=len(library),
        library=[
            dict(name=entry['name'], task_id=entry['task_id'], ast=entry['ast'])
            for entry in library.values()
        ],
        nodes=sum(record['nodes'] for record in records),
        seconds=elapsed,
        persistence=persistence,
    ), library, mem


def run_case(case, seed_library, seed_mem, pool, folder, emit):
    target = ALL_TASKS[case['target_id']]
    transfer = ALL_TASKS.get(case.get('transfer_id'))
    library = dict(seed_library)
    mem = dict(seed_mem)
    case_folder = folder / 'cases' / case['id']
    case_folder.mkdir(parents=True, exist_ok=False)

    start = time.perf_counter()
    baseline = solve_with_mem(target, sorted(library), mem)
    emit('CASE_BASELINE', dict(
        case=case['id'], category=case['category'], target=target['id'],
        found=baseline['found'], reason=baseline['reason'],
        nodes=baseline['nodes']))
    result = dict(
        id=case['id'],
        category=case['category'],
        target_id=target['id'],
        transfer_id=case.get('transfer_id'),
        description=case['description'],
        baseline=baseline,
    )
    if baseline['found']:
        result.update(
            status='NO_GAP_BASELINE_SOLVED',
            reason='target already solved by seed library',
            committed_h=None,
            utility=False,
            transfer=None,
            dimensions=dict(
                execution_valid=None, empirical_valid=False,
                cognitive_utility=False, transfer=None, abstained=False),
            total_nodes=baseline['nodes'],
            seconds=time.perf_counter() - start,
        )
        result['library_persistence'] = reload_checks_for_case(
            case_folder, library, mem, [])
        result['library_entries'] = len(library)
        return result

    enabling, hypothesis_stats = test_candidates(
        target, library, mem, pool)
    emit('CASE_HYPOTHESES', dict(
        case=case['id'], pool=len(pool),
        tested=hypothesis_stats['tested'],
        enabling=len(enabling),
        hypothesis_nodes=hypothesis_stats['nodes']))
    result.update(
        candidate_pool_size=len(pool),
        hypotheses_tested=hypothesis_stats['tested'],
        hypotheses_nodes=hypothesis_stats['nodes'],
        hypotheses_seconds=hypothesis_stats['seconds'],
        enabling_count=len(enabling),
        enabling_hypotheses=[
            dict(ast=item['candidate']['ast'],
                 size=item['candidate']['size'],
                 probe_outputs=item['candidate']['probe_outputs'],
                 uses_library=item['candidate']['uses_library'])
            for item in enabling
        ],
    )
    if len(enabling) != 1:
        if len(enabling) == 0:
            status = 'ABSTAIN_NO_HYPOTHESIS'
            reason = 'no new intermediate procedure enables target within bounds'
        else:
            status = 'AMBIGUOUS_HYPOTHESES'
            reason = 'multiple distinct intermediate procedures enable target'
        result.update(
            status=status,
            reason=reason,
            committed_h=None,
            utility=False,
            transfer=None,
            dimensions=dict(
                execution_valid=None,
                empirical_valid=False,
                cognitive_utility=False,
                transfer=None,
                abstained=True,
            ),
            total_nodes=baseline['nodes'] + hypothesis_stats['nodes'],
            seconds=time.perf_counter() - start,
        )
        result['library_persistence'] = reload_checks_for_case(
            case_folder, library, mem, [])
        result['library_entries'] = len(library)
        emit('CASE_RESULT', dict(
            case=case['id'], status=status, enabling=len(enabling),
            utility=False, total_nodes=result['total_nodes']))
        return result

    selected = enabling[0]['candidate']
    h_task_id = f"{case['id']}_aux"
    used_previous = bool(_call_names(selected['ast']) & set(library))
    h_name = add_library_entry(
        library, mem, h_task_id, selected['ast'], used_previous)
    h_entry = dict(
        name=h_name,
        ast=library[h_name]['ast'],
        task_id=library[h_name]['task_id'],
        used_previous_library=library[h_name]['used_previous_library'],
        probe_outputs=selected['probe_outputs'],
        size=selected['size'],
    )

    retry = solve_with_mem(target, sorted(library), mem)
    retry_calls_h = bool(
        retry['found'] and h_name in _call_names(retry['ast']))
    ablation = solve_with_mem(target, sorted(seed_library), seed_mem)
    utility = bool(
        not ablation['found'] and retry['found'] and retry_calls_h)

    transfer_result = None
    transfer_success = None
    transfer_nodes = 0
    if transfer is not None:
        transfer_baseline = solve_with_mem(
            transfer, sorted(seed_library), seed_mem)
        transfer_with_h = solve_with_mem(
            transfer, sorted(library), mem)
        transfer_calls_h = bool(
            transfer_with_h['found']
            and h_name in _call_names(transfer_with_h['ast']))
        transfer_success = bool(
            not transfer_baseline['found']
            and transfer_with_h['found']
            and transfer_calls_h)
        transfer_nodes = (transfer_baseline['nodes']
                          + transfer_with_h['nodes'])
        transfer_result = dict(
            target_id=transfer['id'],
            baseline=transfer_baseline,
            with_h=transfer_with_h,
            calls_h=transfer_calls_h,
            success=transfer_success,
            nodes=transfer_nodes,
        )
        emit('CASE_TRANSFER', dict(
            case=case['id'], target=transfer['id'],
            success=transfer_success, calls_h=transfer_calls_h,
            nodes=transfer_nodes))

    status = 'DISCOVERED_AND_SOLVED' if utility else 'DISCOVERED_NO_UTILITY'
    total_nodes = (baseline['nodes'] + hypothesis_stats['nodes']
                   + retry['nodes'] + ablation['nodes'] + transfer_nodes)
    result.update(
        status=status,
        reason='unique intermediate procedure found' if utility else 'candidate found but utility not established',
        committed_h=h_entry,
        retry=retry,
        retry_calls_h=retry_calls_h,
        ablation=ablation,
        utility=utility,
        transfer=transfer_result,
        dimensions=dict(
            execution_valid=True,
            empirical_valid=bool(retry['found']),
            cognitive_utility=utility,
            transfer=transfer_success,
            abstained=False,
        ),
        total_nodes=total_nodes,
        seconds=time.perf_counter() - start,
    )
    final_solutions = [dict(role='target', task=target, **{
        key: retry[key] for key in ('found', 'ast')})]
    if transfer_result is not None:
        final_solutions.append(dict(
            role='transfer', task=transfer,
            found=transfer_result['with_h']['found'],
            ast=transfer_result['with_h']['ast']))
    result['library_persistence'] = reload_checks_for_case(
        case_folder, library, mem, final_solutions)
    result['library_entries'] = len(library)
    emit('CASE_RESULT', dict(
        case=case['id'], status=status, committed=h_name,
        utility=utility, transfer=transfer_success,
        total_nodes=total_nodes))
    return result


def report(folder, data):
    lines = [f"# {VERSION} — {data.get('status')}", '',
             'Production promotion — none.',
             'Evidence-Grounded Intermediate Competency Discovery: isolated bounded symbolic experiment over the native 015G formal VM; no neural weights, no external LLM, no HRL integration.',
             f"Teacher calls — {data.get('teacher_calls', 0)}; neural training updates — {data.get('training_updates', 0)}.", '']
    if data.get('error'):
        lines += ['## Error', '', '```text', data['error'], '```', '']
    lines += ['## Seed competencies', '',
              f"Seed library entries: `{data.get('seed', {}).get('library_entries')}`; nodes: `{data.get('seed', {}).get('nodes')}`; persistence: `{data.get('seed', {}).get('persistence', {}).get('all_reloaded_correct')}`.", '']
    lines += ['## Gap cases', '',
              '| Case | Category | Baseline | Hypotheses tested | Enabling h | Status | Utility | Transfer | Total nodes | Persistence |',
              '|---|---|---:|---:|---:|---|---:|---:|---:|---|']
    for case in data.get('cases', []):
        transfer = case.get('transfer')
        transfer_flag = '—' if transfer is None else transfer['success']
        lines.append(
            f"| {case['id']} | {case['category']} | "
            f"{case['baseline']['found']} | {case.get('hypotheses_tested', 0)} | "
            f"{case.get('enabling_count', 0)} | {case['status']} | "
            f"{case['utility']} | {transfer_flag} | "
            f"{case.get('total_nodes', 0)} | "
            f"{case.get('library_persistence', {}).get('all_reloaded_correct')} |")
    lines.append('')
    for case in data.get('cases', []):
        lines += [f"## Case: {case['id']}", '',
                  f"- Category: `{case['category']}`; target: `{case['target_id']}`; transfer: `{case.get('transfer_id')}`.",
                  f"- Status: `{case['status']}` — {case.get('reason', '')}.",
                  f"- Baseline: found={case['baseline']['found']}, reason={case['baseline']['reason']}, nodes={case['baseline']['nodes']}.",
                  f"- Hypothesis search: tested={case.get('hypotheses_tested', 0)}, nodes={case.get('hypotheses_nodes', 0)}, enabling={case.get('enabling_count', 0)}.",
                  f"- Dimensions: `{case.get('dimensions')}`.", '']
        if case.get('enabling_hypotheses'):
            lines += ['### Enabling hypotheses', '',
                      '| Size | Probe outputs | Uses library | AST |',
                      '|---:|---|---|---|']
            for hyp in case['enabling_hypotheses']:
                ast = str(hyp['ast']).replace('|', '\\|')
                lines.append(
                    f"| {hyp['size']} | {hyp['probe_outputs']} | "
                    f"{hyp['uses_library']} | `{ast}` |")
            lines.append('')
        if case.get('committed_h'):
            h = case['committed_h']
            ast = str(h['ast']).replace('|', '\\|')
            lines += ['### Committed intermediate procedure', '',
                      f"- Name: `{h['name']}`; size: {h['size']}; uses previous library: {bool(h['used_previous_library'])}; probe outputs: {h['probe_outputs']}.",
                      f"- AST: `{ast}`.", '']
        if case.get('retry'):
            r = case['retry']
            ast = str(r['ast']).replace('|', '\\|') if r['ast'] is not None else '—'
            lines += ['### Target retry and contribution', '',
                      f"- Retry: found={r['found']}, calls_h={case.get('retry_calls_h')}, nodes={r['nodes']}, holdout={r['holdout']['correct']}/{r['holdout']['total']}.",
                      f"- Ablation without h: found={case['ablation']['found']}, nodes={case['ablation']['nodes']}.",
                      f"- Utility: `{case['utility']}`.",
                      f"- Target AST: `{ast}`.", '']
        if case.get('transfer'):
            t = case['transfer']
            b = t['baseline']
            w = t['with_h']
            ast = str(w['ast']).replace('|', '\\|') if w['ast'] is not None else '—'
            lines += ['### Independent transfer', '',
                      f"- Transfer target: `{t['target_id']}`; baseline found={b['found']} ({b['nodes']} nodes); with_h found={w['found']} ({w['nodes']} nodes); calls_h={t['calls_h']}; success={t['success']}.",
                      f"- Transfer AST: `{ast}`.", '']
        lines += ['### Persistence', '',
                  f"- `{case.get('library_persistence', {}).get('all_reloaded_correct')}`.", '']
    lines += ['## Scope note', '',
              'The mechanism is isolated and symbolic. It enumerates bounded new unary procedures from the current library/base grammar, tests them only with native VM execution, commits only when exactly one behavioral class enables a target, and abstains or preserves ambiguity otherwise. Holdout is scoring-only; no task metadata, prerequisite map or target solution enters discovery. The intermediate procedure is a reusable macro competency over existing primitives, not a new primitive or semantic analogy; HRL integration and autonomous curriculum control are not implemented here. Promotion remains NONE.', '']
    with (folder / 'REPORT.md').open('x', encoding='utf-8') as stream:
        stream.write('\n'.join(lines) + '\n')


def archive(folder):
    with ZipFile(folder / 'results.zip', 'x', ZIP_DEFLATED, compresslevel=5) as zip:
        for path in sorted(folder.rglob('*')):
            if path.is_file() and path.suffix != '.zip':
                zip.write(path, 'run/' + path.relative_to(folder).as_posix(),
                          compress_type=ZIP_STORED if path.suffix == '.pt' else ZIP_DEFLATED)
        for path in HERE.iterdir():
            if path.suffix in ('.py', '.md'):
                zip.write(path, 'source/' + VERSION + '/' + path.name)
        for rel in ('NEXUS-120/tasks120.py', 'NEXUS-120/synth120.py',
                    'NEXUS-122/tasks122.py', 'NEXUS-123/run.py'):
            path = ROOT / rel
            if path.is_file():
                zip.write(path, 'source/' + VERSION + '/reused/' + path.name)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    path = args.out.resolve()
    if HERE / 'runs' not in path.parents:
        parser.error('--out must be a child of NEXUS-124/runs')
    args.out = path
    args.out.mkdir(parents=True, exist_ok=False)
    emit = log(args.out)
    result = dict(version=VERSION, status='FAIL', promotion='NONE',
                  teacher_calls=0, training_updates=0,
                  command=[sys.executable, *sys.argv])
    start = time.monotonic()
    try:
        manifest = dict(
            version=VERSION,
            source={p.name: sha_file(p) for p in HERE.iterdir()
                    if p.suffix in ('.py', '.md')},
            reused_source={
                'NEXUS-120/tasks120.py': sha_file(ROOT / 'NEXUS-120/tasks120.py'),
                'NEXUS-120/synth120.py': sha_file(ROOT / 'NEXUS-120/synth120.py'),
                'NEXUS-122/tasks122.py': sha_file(ROOT / 'NEXUS-122/tasks122.py'),
                'NEXUS-123/run.py': sha_file(ROOT / 'NEXUS-123/run.py'),
            },
            formal_vm_sha256=sha_file(ROOT / 'nexus015g.py'),
            seed_tasks=len(SEED_TASKS),
            control_cases=len(CONTROL_CASES),
            max_expression_size=MAX_SIZE,
            node_budget=NODE_BUDGET,
            aux_max_size=AUX_MAX_SIZE,
            probe_inputs=list(PROBE_INPUTS),
            sample_inputs=list(SAMPLE_INPUTS),
        )
        write_json(args.out / 'manifest.json', manifest)
        seed, seed_library, seed_mem = run_seed(args.out, emit)
        result['seed'] = seed
        pool = build_candidate_pool(seed_library, seed_mem)
        emit('CANDIDATE_POOL', dict(size=len(pool)))
        result['candidate_pool'] = pool
        cases = []
        for case in CONTROL_CASES:
            case_result = run_case(
                case, seed_library, seed_mem, pool, args.out, emit)
            cases.append(case_result)
        result.update(
            status='DIAGNOSTIC',
            cases=cases,
            note=('NEXUS-124 evidence-grounded intermediate competency discovery; '
                  'isolated symbolic mechanism; native formal VM; promotion NONE.'),
        )
    except Exception:
        result.update(status='FAIL', error=traceback.format_exc())
        emit('ERROR', dict(detail=result['error']))
    result['seconds'] = time.monotonic() - start
    write_json(args.out / 'summary.json', result)
    write_json(args.out / 'results.json', result)
    report(args.out, result)
    emit('DONE', dict(status=result['status'], folder=str(args.out)))
    archive(args.out)
    return int('error' in result)


if __name__ == '__main__':
    raise SystemExit(main())
