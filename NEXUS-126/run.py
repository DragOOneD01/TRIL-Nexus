"""NEXUS-126 owner entry point: Structural Competency Utility via HRL Frontier.

No Python utility ranking and no path-length encoding of answer order.
Python computes bounded structural evidence (newly accessible behaviors B,
complexity-reducing behaviors C, or their union D) on public probes only.
Frozen HRL Frontier predicts reachability for every candidate/evidence pair;
the candidate with the most HRL-predicted reachable evidence wins. Ties or
zero reachable evidence produce no commitment, with no Python fallback.

Fresh transfer suite from tasks126 is never passed to structural computation
or to the HRL selector. No new parameters, no weight updates, no external LLM;
promotion remains NONE.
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
    str(ROOT / 'NEXUS-125'), str(ROOT / 'NEXUS-126'),
]

from synth120 import _call_names, add_library_entry
import structural126
from tasks125 import ALL_TASKS, SELECTION_CASES
from tasks126 import TRANSFER_TASKS
from frontier126 import FrontierEvidenceSelector


VERSION = 'NEXUS-126'
ARMS = ('B', 'C', 'D')
VM_SECONDS = 3


def load_module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


R124 = load_module('nexus124_run_for_126', ROOT / 'NEXUS-124/run.py')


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


def build_evidence_sets(arm, structural_map, enabling):
    sets = []
    for item in enabling:
        evidence = structural_map[repr(item['candidate']['ast'])]
        if arm == 'B':
            sets.append(set(evidence['added']))
        elif arm == 'C':
            sets.append(set(evidence['shrunk']))
        elif arm == 'D':
            sets.append(
                {('B', behavior) for behavior in evidence['added']}
                | {('C', behavior) for behavior in evidence['shrunk']})
        else:
            raise ValueError(f'Unknown arm {arm}')
    if not sets:
        return sets, []
    universe = sorted(set().union(*sets), key=repr) if any(sets) else []
    return sets, universe


def effects_for_candidate(case, arm, candidate, seed_library, seed_mem,
                          folder, emit):
    library = dict(seed_library)
    mem = dict(seed_mem)
    target = ALL_TASKS[case['target_id']]
    role = f'{case["id"]}_{arm}'
    h_task_id = f'{role}_aux'
    used_previous = bool(_call_names(candidate['ast']) & set(library))
    h_name = add_library_entry(
        library, mem, h_task_id, candidate['ast'], used_previous)
    h_entry = dict(
        name=h_name,
        ast=library[h_name]['ast'],
        task_id=library[h_name]['task_id'],
        used_previous_library=library[h_name]['used_previous_library'],
        probe_outputs=candidate['probe_outputs'],
        size=candidate['size'],
    )
    retry = R124.solve_with_mem(target, sorted(library), mem)
    retry_calls_h = bool(
        retry['found'] and h_name in _call_names(retry['ast']))
    ablation = R124.solve_with_mem(target, sorted(seed_library), seed_mem)
    utility = bool(not ablation['found'] and retry['found'] and retry_calls_h)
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
            case=case['id'], arm=arm, target=transfer['id'],
            success=success, calls_h=calls_h,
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
    # Transfer task objects live in tasks126, not tasks125 ALL_TASKS.
    transfer_by_id = {task['id']: task for task in TRANSFER_TASKS}
    final_solutions = [dict(
        role='target', task=target, found=retry['found'], ast=retry['ast'])]
    for record in transfer_records:
        final_solutions.append(dict(
            role='transfer', task=transfer_by_id[record['target_id']],
            found=record['with_h']['found'], ast=record['with_h']['ast']))
    arm_folder = folder / 'cases' / case['id'] / arm
    arm_folder.mkdir(parents=True, exist_ok=False)
    persistence = R124.reload_checks_for_case(
        arm_folder, library, mem, final_solutions)
    return dict(
        status='HRL_SELECTED_AND_SOLVED' if utility else 'HRL_SELECTED_NO_UTILITY',
        reason=('HRL Frontier selected evidence-supported intermediate procedure; utility established'
                if utility else
                'HRL Frontier selected candidate; utility not established'),
        committed_h=h_entry,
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
        total_nodes=retry['nodes'] + ablation['nodes'] + transfer_nodes,
        library_persistence=persistence,
        library_entries=len(library),
    )


def run_case(case, seed_library, seed_mem, pool, frontier_selector,
             structural_cache, structural_total, folder, emit):
    target = ALL_TASKS[case['target_id']]
    case_folder = folder / 'cases' / case['id']
    case_folder.mkdir(parents=True, exist_ok=False)
    start = time.perf_counter()
    baseline = R124.solve_with_mem(target, sorted(seed_library), seed_mem)
    emit('CASE_BASELINE', dict(
        case=case['id'], target=target['id'], found=baseline['found'],
        nodes=baseline['nodes'], reason=baseline['reason']))
    case_result = dict(
        id=case['id'],
        category=case['category'],
        target_id=target['id'],
        description=case['description'],
        baseline=baseline,
        arms={},
    )
    if baseline['found']:
        case_result['note'] = 'target already solved by seed library'
        return case_result
    enabling, hypothesis_stats = R124.test_candidates(
        target, seed_library, seed_mem, pool)
    emit('CASE_HYPOTHESES', dict(
        case=case['id'], tested=hypothesis_stats['tested'],
        enabling=len(enabling), nodes=hypothesis_stats['nodes']))
    case_result.update(
        hypotheses_tested=hypothesis_stats['tested'],
        hypotheses_nodes=hypothesis_stats['nodes'],
        hypotheses_seconds=hypothesis_stats['seconds'],
        enabling_count=len(enabling),
        enabling_hypotheses=[
            dict(
                ast=item['candidate']['ast'],
                size=item['candidate']['size'],
                probe_outputs=item['candidate']['probe_outputs'],
                uses_library=item['candidate']['uses_library'],
                target_nodes=item['target_nodes'],
            )
            for item in enabling
        ],
    )
    if not enabling:
        for arm in ARMS:
            arm_folder = case_folder / arm
            arm_folder.mkdir(parents=True, exist_ok=False)
            persistence = R124.reload_checks_for_case(
                arm_folder, seed_library, seed_mem, [])
            case_result['arms'][arm] = dict(
                arm=arm,
                status='ABSTAIN_NO_HYPOTHESIS',
                reason='no new intermediate procedure enables target within bounds',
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
                    abstained=True,
                ),
                total_nodes=baseline['nodes'] + hypothesis_stats['nodes'],
                library_persistence=persistence,
                library_entries=len(seed_library),
            )
        case_result['seconds'] = time.perf_counter() - start
        return case_result

    structural_map = {}
    structural_rows = []
    for item in enabling:
        ast = item['candidate']['ast']
        key = repr(ast)
        if key in structural_cache:
            structural_total['cache_hits'] += 1
            evidence = structural_cache[key]
            cache_hit = True
        else:
            evidence = structural126.structural_evidence(
                ast, seed_library, seed_mem,
                structural_total['base_behaviors_map'])
            structural_cache[key] = evidence
            structural_total['cache_misses'] += 1
            stats = evidence['stats']
            structural_total['expressions'] += stats['expressions']
            structural_total['probe_evaluations'] += stats['probe_evaluations']
            structural_total['vm_steps'] += stats['vm_steps']
            structural_total['seconds'] += stats['seconds']
            cache_hit = False
        structural_map[key] = evidence
        structural_rows.append(dict(
            candidate_ast=ast,
            candidate_size=item['candidate']['size'],
            probe_outputs=item['candidate']['probe_outputs'],
            added_count=evidence['added_count'],
            shrunk_count=evidence['shrunk_count'],
            shortening_gain=evidence['shortening_gain'],
            cache_hit=cache_hit,
            evaluation_stats=evidence['stats'],
        ))
    case_result['structural_evidence'] = structural_rows

    for arm in ARMS:
        evidence_sets, universe = build_evidence_sets(arm, structural_map, enabling)
        if not universe:
            arm_folder = case_folder / arm
            arm_folder.mkdir(parents=True, exist_ok=False)
            persistence = R124.reload_checks_for_case(
                arm_folder, seed_library, seed_mem, [])
            case_result['arms'][arm] = dict(
                arm=arm,
                status='NO_STRUCTURAL_EVIDENCE',
                reason='no structural evidence items in this arm',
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
                    abstained=True,
                ),
                total_nodes=baseline['nodes'] + hypothesis_stats['nodes'],
                library_persistence=persistence,
                library_entries=len(seed_library),
            )
            continue
        hrl_result = frontier_selector.evaluate(
            evidence_sets, universe, case['id'], arm)
        emit('HRL_ARM', dict(
            case=case['id'], arm=arm, status=hrl_result['status'],
            reachable_counts=hrl_result['reachable_counts'],
            selected_index=hrl_result['selected_index'],
            universe=hrl_result['universe_size'],
            calls_delta=hrl_result['calls_delta']))
        arm_result = dict(
            arm=arm,
            hrl_invoked=True,
            hrl=hrl_result,
            evidence_universe_size=len(universe),
            committed_h=None,
            utility=False,
            transfer=None,
        )
        if hrl_result['selected_index'] is None:
            arm_folder = case_folder / arm
            arm_folder.mkdir(parents=True, exist_ok=False)
            persistence = R124.reload_checks_for_case(
                arm_folder, seed_library, seed_mem, [])
            arm_result.update(
                status=hrl_result['status'],
                reason='HRL Frontier did not yield a unique reachable candidate',
                dimensions=dict(
                    execution_valid=None,
                    empirical_valid=False,
                    cognitive_utility=False,
                    transfer=None,
                    abstained=True,
                ),
                total_nodes=baseline['nodes'] + hypothesis_stats['nodes'],
                library_persistence=persistence,
                library_entries=len(seed_library),
            )
            case_result['arms'][arm] = arm_result
            continue
        selected_index = hrl_result['selected_index']
        candidate = enabling[selected_index]['candidate']
        effects = effects_for_candidate(
            case, arm, candidate, seed_library, seed_mem, folder, emit)
        arm_result.update(effects)
        arm_result['total_nodes'] = (
            baseline['nodes'] + hypothesis_stats['nodes']
            + effects['total_nodes'])
        arm_result['structural_evidence_counts'] = structural_map[repr(
            candidate['ast'])]['added_count'], structural_map[repr(
            candidate['ast'])]['shrunk_count']
        case_result['arms'][arm] = arm_result
        emit('CASE_RESULT', dict(
            case=case['id'], arm=arm, status=arm_result['status'],
            selected_h=arm_result['committed_h']['name'],
            utility=arm_result['utility'],
            transfer=f"{arm_result['transfer_solved']}/{arm_result['transfer_total']}",
            total_nodes=arm_result['total_nodes']))
    case_result['seconds'] = time.perf_counter() - start
    return case_result


def report(folder, data):
    lines = [f"# {VERSION} — {data.get('status')}", '',
             'Production promotion — none.',
             'Structural Competency Utility with frozen HRL Frontier reachability over evidence graphs; no Python utility ranking, no path-length answer encoding, no Python fallback choice, no neural weight updates, no external LLM.',
             f"Teacher calls — {data.get('teacher_calls', 0)}; neural training updates — {data.get('training_updates', 0)}.", '']
    if data.get('error'):
        lines += ['## Error', '', '```text', data['error'], '```', '']
    hrl = data.get('hrl_config') or {}
    lines += ['## HRL Frontier integration', '',
              f"- Engine: `{hrl.get('engine')}`; device: `{hrl.get('device')}`; frozen: `{hrl.get('frozen')}`; new parameters: `{hrl.get('new_parameters')}`; weight updates: `{hrl.get('weight_updates')}`.",
              f"- Frontier calls total: `{data.get('hrl_calls_total', 0)}`; graph capacity: `{hrl.get('graph_capacity')}`.",
              '- Decision: Python supplies observable structural evidence edges (which candidate has which public evidence item); frozen HRL Frontier predicts reachability for every candidate/evidence pair; the candidate with the largest number of HRL-predicted reachable evidence items is selected. Ties and zero reachable evidence produce no selection and no Python fallback.', '']
    struct = data.get('structural_total', {})
    lines += ['## Structural evidence cost', '',
              f"- Baseline behavior count: `{struct.get('baseline_behaviors', 0)}`; cache misses: `{struct.get('cache_misses', 0)}`; cache hits: `{struct.get('cache_hits', 0)}`; expressions evaluated: `{struct.get('expressions', 0)}`; probe evaluations: `{struct.get('probe_evaluations', 0)}`; VM steps: `{struct.get('vm_steps', 0)}`; seconds: `{struct.get('seconds', 0.0):.4f}`.",
              f"- Space max size: `{struct.get('space_max_size')}`; public probe inputs: `{struct.get('probe_inputs')}`.",
              '- Shared costs are reported separately; total arm nodes below include baseline, hypothesis tests, retry, ablation and transfer but not the shared structural-enumeration VM steps.', '']
    lines += ['## Seed competencies', '',
              f"Seed library entries: `{data.get('seed', {}).get('library_entries')}`; nodes: `{data.get('seed', {}).get('nodes')}`; persistence: `{data.get('seed', {}).get('persistence', {}).get('all_reloaded_correct')}`.", '']
    lines += ['## Summary', '',
              '| Case | Arm | Valid h | Evidence universe | HRL reachable counts | Status | Selected h | Utility | Transfer | Total nodes | Persistence |',
              '|---|---|---:|---:|---|---|---:|---:|---|---:|---|']
    for case in data.get('cases', []):
        for arm in ARMS:
            item = case.get('arms', {}).get(arm)
            if not item:
                continue
            hrl_case = item.get('hrl') or {}
            selected = item.get('committed_h')
            selected_label = selected['name'] if selected else '—'
            transfer = item.get('transfer')
            transfer_label = ('—' if transfer is None
                              else f"{transfer['solved']}/{transfer['total']}")
            lines.append(
                f"| {case['id']} | {arm} | {case.get('enabling_count', 0)} | "
                f"{item.get('evidence_universe_size', hrl_case.get('universe_size', 0))} | "
                f"{hrl_case.get('reachable_counts', '—')} | {item['status']} | "
                f"{selected_label} | {item.get('utility')} | {transfer_label} | "
                f"{item.get('total_nodes', 0)} | "
                f"{item.get('library_persistence', {}).get('all_reloaded_correct')} |")
    lines.append('')
    for case in data.get('cases', []):
        lines += [f"## Case: {case['id']}", '',
                  f"- Category: `{case['category']}`; target: `{case['target_id']}`.",
                  f"- Baseline: found={case['baseline']['found']}, reason={case['baseline']['reason']}, nodes={case['baseline']['nodes']}.",
                  f"- Hypothesis search: tested={case.get('hypotheses_tested', 0)}, nodes={case.get('hypotheses_nodes', 0)}, enabling={case.get('enabling_count', 0)}.", '']
        if case.get('structural_evidence'):
            lines += ['### Structural evidence', '',
                      '| Candidate AST | Probe outputs | Added behaviors | Shrunk-size behaviors | Shortening gain | Cache hit | Expr evaluated | VM steps |',
                      '|---|---|---:|---:|---:|---|---:|---:|']
            for row in case['structural_evidence']:
                ast = str(row['candidate_ast']).replace('|', '\\|')
                st = row['evaluation_stats']
                lines.append(
                    f"| `{ast}` | {row['probe_outputs']} | {row['added_count']} | "
                    f"{row['shrunk_count']} | {row['shortening_gain']} | "
                    f"{row['cache_hit']} | {st['expressions']} | {st['vm_steps']} |")
            lines.append('')
        for arm in ARMS:
            item = case.get('arms', {}).get(arm)
            if not item:
                continue
            hrl_case = item.get('hrl') or {}
            lines += [f"### Arm {arm}", '',
                      f"- Status: `{item['status']}` — {item.get('reason', '')}.",
                      f"- HRL: status={hrl_case.get('status')}, reachable_counts={hrl_case.get('reachable_counts')}, selected_index={hrl_case.get('selected_index')}, calls_delta={hrl_case.get('calls_delta')}.",
                      f"- Dimensions: `{item.get('dimensions')}`.", '']
            if item.get('committed_h'):
                h = item['committed_h']
                ast = str(h['ast']).replace('|', '\\|')
                lines += [f"- Selected h: `{h['name']}`; probe outputs: {h['probe_outputs']}; AST: `{ast}`.",
                          f"- Target retry: found={item['retry']['found']}, calls_h={item['retry_calls_h']}, nodes={item['retry']['nodes']}, holdout={item['retry']['holdout']['correct']}/{item['retry']['holdout']['total']}.",
                          f"- Ablation without h: found={item['ablation']['found']}, nodes={item['ablation']['nodes']}; utility={item['utility']}.", '']
            if item.get('transfer'):
                t = item['transfer']
                lines += ['Independent fresh transfer:', '',
                          '| Transfer target | Baseline found | With h found | Calls h | Success | Holdout with h |',
                          '|---|---:|---:|---:|---:|---:|']
                for row in t['records']:
                    w = row['with_h']
                    lines.append(
                        f"| {row['target_id']} | {row['baseline']['found']} | "
                        f"{w['found']} | {row['calls_h']} | {row['success']} | "
                        f"{w['holdout']['correct']}/{w['holdout']['total']} |")
                lines.append('')
            lines += ['Persistence: `' + str(
                item.get('library_persistence', {}).get('all_reloaded_correct')) + '`.', '']
    lines += ['## Scope note', '',
              'Python implements the harness, VM execution and bounded evidence enumeration; it does not rank candidates or encode a candidate ordering in graph path lengths. HRL Frontier predicts reachability over candidate-to-evidence edges; ties or no reachable evidence produce abstention without fallback. Evidence uses public probe inputs only; fresh transfer tasks are never passed to the selector. The intermediate procedure is a bounded macro competency, not a new primitive or semantic analogy; promotion remains NONE.', '']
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
                    'NEXUS-124/run.py', 'NEXUS-124/tasks124.py',
                    'NEXUS-125/tasks125.py',
                    'nexus039_frontier_core.py'):
            path = ROOT / rel
            if path.is_file():
                zip.write(path, 'source/' + VERSION + '/reused/' + path.name)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--device', choices=('cuda', 'cpu'), default='cuda')
    parser.add_argument('--checkpoints', type=Path, default=None)
    parser.add_argument('--hrl-seed', type=int, default=126001)
    args = parser.parse_args()
    path = args.out.resolve()
    if HERE / 'runs' not in path.parents:
        parser.error('--out must be a child of NEXUS-126/runs')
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
                'NEXUS-124/run.py': sha_file(ROOT / 'NEXUS-124/run.py'),
                'NEXUS-124/tasks124.py': sha_file(ROOT / 'NEXUS-124/tasks124.py'),
                'NEXUS-125/tasks125.py': sha_file(ROOT / 'NEXUS-125/tasks125.py'),
                'nexus039_frontier_core.py': sha_file(ROOT / 'nexus039_frontier_core.py'),
            },
            formal_vm_sha256=sha_file(ROOT / 'nexus015g.py'),
            selection_cases=len(SELECTION_CASES),
            fresh_transfer_tasks=len(TRANSFER_TASKS),
            space_max_size=structural126.SPACE_MAX_SIZE,
            probe_inputs=list(structural126.PROBE_INPUTS),
            hrl_max_goals_per_batch=12,
        )
        write_json(args.out / 'manifest.json', manifest)
        seed, seed_library, seed_mem = R124.run_seed(args.out, emit)
        result['seed'] = seed
        pool = R124.build_candidate_pool(seed_library, seed_mem)
        emit('CANDIDATE_POOL', dict(size=len(pool)))
        result['candidate_pool'] = pool
        frontier_selector = FrontierEvidenceSelector(
            device=args.device, checkpoints=args.checkpoints,
            seed=args.hrl_seed)
        result['hrl_config'] = frontier_selector.config()
        emit('HRL_CONFIG', result['hrl_config'])

        base_behaviors, base_stats = structural126.enumerate_behaviors(
            seed_library, seed_mem)
        structural_total = dict(
            base_behaviors=len(base_behaviors),
            base_stats=base_stats,
            cache_misses=0,
            cache_hits=0,
            expressions=base_stats['expressions'],
            probe_evaluations=base_stats['probe_evaluations'],
            vm_steps=base_stats['vm_steps'],
            seconds=base_stats['seconds'],
            space_max_size=structural126.SPACE_MAX_SIZE,
            probe_inputs=list(structural126.PROBE_INPUTS),
            base_behaviors_map=base_behaviors,
        )
        emit('STRUCTURAL_BASELINE', dict(
            behaviors=len(base_behaviors), expressions=base_stats['expressions'],
            vm_steps=base_stats['vm_steps'], seconds=base_stats['seconds']))
        cache = {}
        cases = []
        for case in SELECTION_CASES:
            case_result = run_case(
                case, seed_library, seed_mem, pool, frontier_selector,
                cache, structural_total, args.out, emit)
            cases.append(case_result)
        base_behaviors_map = structural_total.pop('base_behaviors_map')
        result['structural_total'] = structural_total
        result['hrl_calls_total'] = int(frontier_selector.engine.calls)
        result.update(
            status='DIAGNOSTIC',
            cases=cases,
            note=('NEXUS-126 structural competency utility via frozen HRL '
                  'Frontier reachability over evidence graphs; no Python '
                  'utility ranking; no path-length answer encoding; promotion NONE.'),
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
