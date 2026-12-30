"""NEXUS-125 owner entry point: Competency Utility Selection with HRL Frontier.

Integrated continuation of NEXUS-124:
- reuses the frozen NEXUS-124 seed/candidate/evidence primitives read-only;
- computes observable decision-time utility profiles for valid intermediate h;
- builds a host-declared contract graph encoding candidate utility tiers;
- uses the frozen HRL Frontier (nexus039 FrozenFrontierEngine / R7-R006) to
  predict reachability distances and select the candidate;
- commits only the HRL-selected h, retries the target, runs no-h ablation,
  evaluates an independent transfer suite, and checks persistence.

No new selector, no Python fallback if HRL Frontier reports no reachable
candidate, no future-transfer information in selection, no neural weight
updates, no external LLM; promotion remains NONE.
"""

import argparse
import hashlib
import importlib.util
import json
from pathlib import Path
import sys
import time
import traceback
from zipfile import ZIP_DEFLATED, ZIP_STORED, ZipFile


HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path[1:1] = [
    str(ROOT), str(ROOT / 'NEXUS-120'), str(ROOT / 'NEXUS-124'),
    str(ROOT / 'NEXUS-125'),
]

import nexus015g as G
from tasks125 import ALL_TASKS, SELECTION_CASES, TRANSFER_TASKS
from synth120 import (
    MAX_SIZE, NODE_BUDGET, _call_names, _definition, add_library_entry,
)
from frontier125 import FrontierUtilitySelector


VERSION = 'NEXUS-125'
PROBE_INPUTS = (0, 1, 2, 3, 4)
VM_LIMIT = 200000
VM_SECONDS = 3


def load_module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


R124 = load_module('nexus124_run_for_125', ROOT / 'NEXUS-124/run.py')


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


def ast_nodes(expr):
    if not isinstance(expr, tuple):
        return 1
    kind = expr[0]
    if kind in ('var', 'num'):
        return 1
    if kind == 'call':
        return 1 + sum(ast_nodes(arg) for arg in expr[2])
    if kind == 'match':
        return (1 + sum(ast_nodes(value) for value in expr[1])
                + sum(ast_nodes(body) for _patterns, body in expr[2]))
    return 1


def evaluate_expression_steps(expr, x, mem, selector):
    local_mem = dict(mem)
    local_mem['__candidate__'] = _definition(
        ['a'], expr, 'NEXUS-125:candidate',
        sorted(_call_names(expr) - {'S', 'add'}))
    try:
        value, steps = G.VM(local_mem, selector, VM_LIMIT, VM_SECONDS).run(
            ('call', '__candidate__', [('num', int(x))]))
    except G.Blocked:
        return None, None
    if type(value) is not int:
        return None, None
    return value, int(steps)


def expression_probe_values(expr, mem, selector):
    values = []
    for x in PROBE_INPUTS:
        value, _steps = evaluate_expression_steps(expr, x, mem, selector)
        if value is None:
            return None
        values.append(value)
    return tuple(values)


def reuse_proxy(candidate_ast, library, mem):
    """Decision-time structural proxy from bounded compositions with current library.

    No future transfer task is visible here. The proxy counts distinct probe
    behaviors produced by bounded compositions of h with current library/base
    primitives that are not already present in the current library. It is a
    transparent but deliberately weak proxy, not a promise of future utility.
    """
    selector = G.Selector()
    existing = R124.library_behaviors(library, mem, selector)
    h_values = expression_probe_values(candidate_ast, mem, selector)
    compositions = [
        ('call', 'add', [candidate_ast, candidate_ast]),
        ('call', 'S', [candidate_ast]),
        ('call', 'add', [candidate_ast, ('var', 'a')]),
        ('call', 'add', [candidate_ast, ('num', 1)]),
    ]
    for name in sorted(library):
        compositions.append((
            'call', 'add',
            [candidate_ast, ('call', name, [('var', 'a')])],
        ))
    behaviors = set()
    for expr in compositions:
        values = expression_probe_values(expr, mem, selector)
        if values is not None and values not in existing and values != h_values:
            behaviors.add(values)
    return len(behaviors)


def utility_profile(item, library, mem):
    candidate = item['candidate']
    ast = candidate['ast']
    selector = G.Selector()
    steps = 0
    valid_steps = True
    for x in PROBE_INPUTS:
        value, step_count = evaluate_expression_steps(ast, x, mem, selector)
        if value is None or step_count is None:
            valid_steps = False
            break
        steps += step_count
    proxy = reuse_proxy(ast, library, mem)
    solve_nodes = int(item['target_nodes'])
    profile = dict(
        candidate=candidate,
        estimated_solve_nodes=solve_nodes,
        complexity=int(candidate['size']),
        full_ast_nodes=int(ast_nodes(ast)),
        dependencies=len(candidate['uses_library']),
        execution_steps=steps if valid_steps else None,
        reuse_proxy=int(proxy),
    )
    profile['utility_key'] = [
        profile['estimated_solve_nodes'],
        profile['complexity'],
        profile['full_ast_nodes'],
        profile['dependencies'],
        -profile['reuse_proxy'],
        profile['execution_steps'] if valid_steps else 10 ** 9,
        repr(ast),
    ]
    return profile


def profile_public(profile):
    return dict(
        candidate_ast=profile['candidate']['ast'],
        candidate_size=profile['candidate']['size'],
        candidate_probe_outputs=profile['candidate']['probe_outputs'],
        candidate_uses_library=profile['candidate']['uses_library'],
        estimated_solve_nodes=profile['estimated_solve_nodes'],
        complexity=profile['complexity'],
        full_ast_nodes=profile['full_ast_nodes'],
        dependencies=profile['dependencies'],
        execution_steps=profile['execution_steps'],
        reuse_proxy=profile['reuse_proxy'],
        utility_key=profile['utility_key'],
    )


def run_case(case, seed_library, seed_mem, pool, folder, frontier_selector, emit):
    target = ALL_TASKS[case['target_id']]
    library = dict(seed_library)
    mem = dict(seed_mem)
    case_folder = folder / 'cases' / case['id']
    case_folder.mkdir(parents=True, exist_ok=False)
    start = time.perf_counter()
    baseline = R124.solve_with_mem(target, sorted(library), mem)
    emit('CASE_BASELINE', dict(
        case=case['id'], category=case['category'], target=target['id'],
        found=baseline['found'], reason=baseline['reason'],
        nodes=baseline['nodes']))
    result = dict(
        id=case['id'],
        category=case['category'],
        target_id=target['id'],
        description=case['description'],
        baseline=baseline,
        hrl_invoked=False,
        hrl=None,
        committed_h=None,
        utility=False,
        transfer=None,
        dimensions=dict(
            execution_valid=None,
            empirical_valid=False,
            cognitive_utility=False,
            transfer=None,
            abstained=False,
        ),
    )
    if baseline['found']:
        result.update(
            status='NO_GAP_BASELINE_SOLVED',
            reason='target already solved by seed library',
            total_nodes=baseline['nodes'],
            seconds=time.perf_counter() - start,
        )
        result['library_persistence'] = R124.reload_checks_for_case(
            case_folder, library, mem, [])
        result['library_entries'] = len(library)
        return result

    enabling, hypothesis_stats = R124.test_candidates(
        target, library, mem, pool)
    emit('CASE_HYPOTHESES', dict(
        case=case['id'], pool=len(pool), tested=hypothesis_stats['tested'],
        enabling=len(enabling), hypothesis_nodes=hypothesis_stats['nodes']))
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
                 uses_library=item['candidate']['uses_library'],
                 target_nodes=item['target_nodes'])
            for item in enabling
        ],
    )
    if not enabling:
        result.update(
            status='ABSTAIN_NO_HYPOTHESIS',
            reason='no new intermediate procedure enables target within bounds',
            utility_profiles=[],
            total_nodes=baseline['nodes'] + hypothesis_stats['nodes'],
            seconds=time.perf_counter() - start,
        )
        result['dimensions']['abstained'] = True
        result['library_persistence'] = R124.reload_checks_for_case(
            case_folder, library, mem, [])
        result['library_entries'] = len(library)
        emit('CASE_RESULT', dict(
            case=case['id'], status=result['status'], enabling=0,
            hrl_invoked=False, utility=False))
        return result

    profiles = [utility_profile(item, library, mem) for item in enabling]
    result['utility_profiles'] = [profile_public(profile) for profile in profiles]
    result['hrl_invoked'] = True
    hrl_result = frontier_selector.select(profiles, case['id'])
    result['hrl'] = hrl_result
    emit('HRL_SELECTION', dict(
        case=case['id'], status=hrl_result['status'],
        distances=hrl_result['distances'],
        selected_profile_index=hrl_result['selected_profile_index'],
        selected_distance=hrl_result.get('selected_distance'),
        tie=hrl_result.get('tie'),
        calls_delta=hrl_result.get('calls_delta')))
    if hrl_result['selected_profile_index'] is None:
        result.update(
            status=hrl_result['status'],
            reason='frozen HRL Frontier reported no reachable candidate',
            total_nodes=baseline['nodes'] + hypothesis_stats['nodes'],
            seconds=time.perf_counter() - start,
            dimensions=dict(
                execution_valid=None,
                empirical_valid=False,
                cognitive_utility=False,
                transfer=None,
                abstained=True,
            ),
        )
        result['library_persistence'] = R124.reload_checks_for_case(
            case_folder, library, mem, [])
        result['library_entries'] = len(library)
        emit('CASE_RESULT', dict(
            case=case['id'], status=result['status'], enabling=len(enabling),
            hrl_invoked=True, utility=False))
        return result

    selected_profile = profiles[hrl_result['selected_profile_index']]
    selected = selected_profile['candidate']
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
    result['committed_h'] = h_entry

    retry = R124.solve_with_mem(target, sorted(library), mem)
    retry_calls_h = bool(
        retry['found'] and h_name in _call_names(retry['ast']))
    ablation = R124.solve_with_mem(target, sorted(seed_library), seed_mem)
    utility = bool(
        not ablation['found'] and retry['found'] and retry_calls_h)

    transfer_records = []
    transfer_nodes = 0
    for transfer in TRANSFER_TASKS:
        transfer_baseline = R124.solve_with_mem(
            transfer, sorted(seed_library), seed_mem)
        transfer_with_h = R124.solve_with_mem(
            transfer, sorted(library), mem)
        calls_h = bool(
            transfer_with_h['found']
            and h_name in _call_names(transfer_with_h['ast']))
        success = bool(
            not transfer_baseline['found']
            and transfer_with_h['found']
            and calls_h)
        transfer_nodes += transfer_baseline['nodes'] + transfer_with_h['nodes']
        transfer_records.append(dict(
            target_id=transfer['id'],
            baseline=transfer_baseline,
            with_h=transfer_with_h,
            calls_h=calls_h,
            success=success,
        ))
        emit('CASE_TRANSFER', dict(
            case=case['id'], target=transfer['id'], success=success,
            calls_h=calls_h,
            baseline_found=transfer_baseline['found'],
            with_h_found=transfer_with_h['found']))
    transfer_solved = sum(int(item['success']) for item in transfer_records)
    transfer_total = len(transfer_records)
    transfer_result = dict(
        total=transfer_total,
        solved=transfer_solved,
        all_success=bool(transfer_total and transfer_solved == transfer_total),
        nodes=transfer_nodes,
        records=transfer_records,
    )

    status = 'HRL_SELECTED_AND_SOLVED' if utility else 'HRL_SELECTED_NO_UTILITY'
    total_nodes = (baseline['nodes'] + hypothesis_stats['nodes']
                   + retry['nodes'] + ablation['nodes'] + transfer_nodes)
    result.update(
        status=status,
        reason=('HRL Frontier selected an intermediate procedure; utility established'
                if utility else
                'HRL Frontier selected an intermediate procedure; utility not established'),
        retry=retry,
        retry_calls_h=retry_calls_h,
        ablation=ablation,
        utility=utility,
        transfer=transfer_result,
        transfer_solved=transfer_solved,
        transfer_total=transfer_total,
        dimensions=dict(
            execution_valid=True,
            empirical_valid=bool(retry['found']),
            cognitive_utility=utility,
            transfer=bool(transfer_result['all_success']),
            abstained=False,
        ),
        total_nodes=total_nodes,
        seconds=time.perf_counter() - start,
    )
    final_solutions = [dict(
        role='target', task=target, found=retry['found'], ast=retry['ast'])]
    for record in transfer_records:
        final_solutions.append(dict(
            role='transfer', task=ALL_TASKS[record['target_id']],
            found=record['with_h']['found'], ast=record['with_h']['ast']))
    result['library_persistence'] = R124.reload_checks_for_case(
        case_folder, library, mem, final_solutions)
    result['library_entries'] = len(library)
    emit('CASE_RESULT', dict(
        case=case['id'], status=status, selected_h=h_name,
        utility=utility, transfer_solved=transfer_solved,
        transfer_total=transfer_total, total_nodes=total_nodes))
    return result


def report(folder, data):
    lines = [f"# {VERSION} — {data.get('status')}", '',
             'Production promotion — none.',
             'Competency Utility Selection integrated with frozen HRL Frontier (R7/R006 reachability via nexus039 FrozenFrontierEngine); no neural weight updates, no external LLM.',
             f"Teacher calls — {data.get('teacher_calls', 0)}; neural training updates — {data.get('training_updates', 0)}.", '']
    if data.get('error'):
        lines += ['## Error', '', '```text', data['error'], '```', '']
    hrl = data.get('hrl_config') or {}
    lines += ['## HRL Frontier integration', '',
              f"- Engine: `{hrl.get('engine')}`; device: `{hrl.get('device')}`; frozen: `{hrl.get('frozen')}`; new parameters: `{hrl.get('new_parameters')}`; weight updates: `{hrl.get('weight_updates')}`.",
              f"- Threshold: `{hrl.get('threshold')}`; unreach: `{hrl.get('unreach')}`; abstain: `{hrl.get('abstain')}`; controller calls: `{data.get('hrl_calls_total', 0)}`.",
              '- Selection rule: observable utility profiles rank candidate capabilities; the host contract graph encodes the ranking as path lengths; frozen HRL Frontier predicts reachability distances and the minimum reachable candidate is selected. No Python fallback exists if Frontier reports no reachable candidate.', '']
    lines += ['## Seed competencies', '',
              f"Seed library entries: `{data.get('seed', {}).get('library_entries')}`; nodes: `{data.get('seed', {}).get('nodes')}`; persistence: `{data.get('seed', {}).get('persistence', {}).get('all_reloaded_correct')}`.", '']
    lines += ['## Cases', '',
              '| Case | Category | Valid h | HRL selected | Status | Utility | Transfer | HRL distances | Total nodes | Persistence |',
              '|---|---|---:|---|---|---:|---:|---|---:|---|']
    for case in data.get('cases', []):
        hrl_case = case.get('hrl') or {}
        selected = case.get('committed_h')
        selected_label = selected['name'] if selected else '—'
        transfer = case.get('transfer')
        transfer_label = ('—' if transfer is None
                          else f"{transfer['solved']}/{transfer['total']}")
        lines.append(
            f"| {case['id']} | {case['category']} | {case.get('enabling_count', 0)} | "
            f"{selected_label} | {case['status']} | {case['utility']} | "
            f"{transfer_label} | {hrl_case.get('distances', '—')} | "
            f"{case.get('total_nodes', 0)} | "
            f"{case.get('library_persistence', {}).get('all_reloaded_correct')} |")
    lines.append('')
    for case in data.get('cases', []):
        lines += [f"## Case: {case['id']}", '',
                  f"- Category: `{case['category']}`; target: `{case['target_id']}`.",
                  f"- Status: `{case['status']}` — {case.get('reason', '')}.",
                  f"- Baseline: found={case['baseline']['found']}, reason={case['baseline']['reason']}, nodes={case['baseline']['nodes']}.",
                  f"- Hypothesis search: tested={case.get('hypotheses_tested', 0)}, nodes={case.get('hypotheses_nodes', 0)}, enabling={case.get('enabling_count', 0)}.",
                  f"- HRL Frontier: `{case.get('hrl')}`.",
                  f"- Dimensions: `{case.get('dimensions')}`.", '']
        if case.get('utility_profiles'):
            lines += ['### Decision-time utility profiles', '',
                      '| Candidate AST | Probe outputs | Est. solve nodes | Complexity | Full AST nodes | Deps | Exec steps | Reuse proxy | Utility key |',
                      '|---|---|---:|---:|---:|---:|---:|---:|---|']
            for profile in case['utility_profiles']:
                ast = str(profile['candidate_ast']).replace('|', '\\|')
                lines.append(
                    f"| `{ast}` | {profile['candidate_probe_outputs']} | "
                    f"{profile['estimated_solve_nodes']} | {profile['complexity']} | "
                    f"{profile['full_ast_nodes']} | {profile['dependencies']} | "
                    f"{profile['execution_steps']} | {profile['reuse_proxy']} | "
                    f"`{profile['utility_key']}` |")
            lines.append('')
        if case.get('committed_h'):
            h = case['committed_h']
            ast = str(h['ast']).replace('|', '\\|')
            lines += ['### HRL-selected intermediate procedure', '',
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
            lines += ['### Independent transfer suite', '',
                      f"- Transfer solved: `{t['solved']}/{t['total']}`; all success: `{t['all_success']}`; nodes: `{t['nodes']}`.", '',
                      '| Transfer target | Baseline found | With h found | Calls h | Success | Holdout with h |',
                      '|---|---:|---:|---:|---:|---:|']
            for item in t['records']:
                w = item['with_h']
                lines.append(
                    f"| {item['target_id']} | {item['baseline']['found']} | "
                    f"{w['found']} | {item['calls_h']} | {item['success']} | "
                    f"{w['holdout']['correct']}/{w['holdout']['total']} |")
            lines.append('')
        lines += ['### Persistence', '',
                  f"- `{case.get('library_persistence', {}).get('all_reloaded_correct')}`.", '']
    lines += ['## Scope note', '',
              'Selection uses the existing frozen HRL Frontier models (no newly trained selector). Observable utility profiles come only from target visible examples, current library behavior and VM execution; transfer tasks are never passed to the selector. The host graph encodes utility ranking as path lengths, preserving the NEXUS-021R1/039 contract-planning pattern; if HRL reports no reachable candidate the system abstains rather than falling back to Python choice. The intermediate procedure remains a bounded macro competency; promotion remains NONE.', '']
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
                    'NEXUS-122/tasks122.py', 'NEXUS-123/run.py',
                    'NEXUS-124/run.py', 'NEXUS-124/tasks124.py',
                    'nexus039_frontier_core.py'):
            path = ROOT / rel
            if path.is_file():
                zip.write(path, 'source/' + VERSION + '/reused/' + path.name)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--device', choices=('cuda', 'cpu'), default='cuda')
    parser.add_argument('--checkpoints', type=Path, default=None)
    parser.add_argument('--hrl-seed', type=int, default=125001)
    args = parser.parse_args()
    path = args.out.resolve()
    if HERE / 'runs' not in path.parents:
        parser.error('--out must be a child of NEXUS-125/runs')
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
                'NEXUS-124/run.py': sha_file(ROOT / 'NEXUS-124/run.py'),
                'NEXUS-124/tasks124.py': sha_file(ROOT / 'NEXUS-124/tasks124.py'),
                'nexus039_frontier_core.py': sha_file(ROOT / 'nexus039_frontier_core.py'),
            },
            formal_vm_sha256=sha_file(ROOT / 'nexus015g.py'),
            tasks_seed=3,
            selection_cases=len(SELECTION_CASES),
            transfer_tasks=len(TRANSFER_TASKS),
            aux_max_size=R124.AUX_MAX_SIZE,
            probe_inputs=list(PROBE_INPUTS),
            max_expression_size=MAX_SIZE,
            node_budget=NODE_BUDGET,
        )
        write_json(args.out / 'manifest.json', manifest)
        seed, seed_library, seed_mem = R124.run_seed(args.out, emit)
        result['seed'] = seed
        pool = R124.build_candidate_pool(seed_library, seed_mem)
        emit('CANDIDATE_POOL', dict(size=len(pool)))
        result['candidate_pool'] = pool
        frontier_selector = FrontierUtilitySelector(
            device=args.device, checkpoints=args.checkpoints,
            seed=args.hrl_seed)
        result['hrl_config'] = frontier_selector.config()
        emit('HRL_CONFIG', result['hrl_config'])
        cases = []
        for case in SELECTION_CASES:
            case_result = run_case(
                case, seed_library, seed_mem, pool, args.out,
                frontier_selector, emit)
            cases.append(case_result)
        result['hrl_calls_total'] = int(frontier_selector.engine.calls)
        result.update(
            status='DIAGNOSTIC',
            cases=cases,
            note=('NEXUS-125 competency utility selection integrated with frozen '
                  'HRL Frontier; no new selector; no neural weight updates; '
                  'promotion NONE.'),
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
