"""NEXUS-127 owner entry point: Relational Compression Utility via multi-hop HRL.

Uses the NEXUS-126 structural estimator unchanged, but replaces direct
candidate->evidence graphs with a common C-evidence goal universe plus actual
one-step public-probe behavior relations (S, add with public leaves/doubling).
Frozen HRL Frontier predicts multi-hop reachability; candidate with most
HRL-reachable common goals is selected. Direct-edge and BFS witnesses are
audit-only, never production fallbacks. Fresh transfer suite tasks127 is
never visible to graph construction or selection.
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
    str(ROOT / 'NEXUS-125'), str(ROOT / 'NEXUS-126'), str(ROOT / 'NEXUS-127'),
]

from synth120 import _call_names, add_library_entry
import structural126
from tasks125 import ALL_TASKS, SELECTION_CASES
from tasks127 import TRANSFER_TASKS
from frontier126 import FrontierEvidenceSelector
from relational127 import RelationalUtilitySelector


VERSION = 'NEXUS-127'
PERMUTATION_SEEDS = (1, 2)


def load_module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


R124 = load_module('nexus124_run_for_127', ROOT / 'NEXUS-124/run.py')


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


def transfer_evaluation(case, arm, h_ast, seed_library, seed_mem):
    library = dict(seed_library)
    mem = dict(seed_mem)
    h_name = add_library_entry(
        library, mem, f'{case["id"]}_rel_aux', h_ast,
        bool(_call_names(h_ast) & set(library)))
    records = []
    transfer_nodes = 0
    for transfer in TRANSFER_TASKS:
        baseline = R124.solve_with_mem(
            transfer, sorted(seed_library), seed_mem)
        with_h = R124.solve_with_mem(
            transfer, sorted(library), mem)
        calls_h = bool(
            with_h['found'] and h_name in _call_names(with_h['ast']))
        success = bool(
            not baseline['found'] and with_h['found'] and calls_h)
        transfer_nodes += baseline['nodes'] + with_h['nodes']
        records.append(dict(
            target_id=transfer['id'],
            baseline=baseline,
            with_h=with_h,
            calls_h=calls_h,
            success=success,
        ))
    return library, mem, h_name, dict(
        solved=sum(int(item['success']) for item in records),
        total=len(records),
        nodes=transfer_nodes,
        all_success=bool(records and all(item['success'] for item in records)),
        records=records,
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--device', choices=('cuda', 'cpu'), default='cuda')
    parser.add_argument('--checkpoints', type=Path, default=None)
    parser.add_argument('--hrl-seed', type=int, default=127001)
    args = parser.parse_args()
    path = args.out.resolve()
    if HERE / 'runs' not in path.parents:
        parser.error('--out must be a child of NEXUS-127/runs')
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
                'NEXUS-120/synth120.py': sha_file(ROOT / 'NEXUS-120/synth120.py'),
                'NEXUS-124/run.py': sha_file(ROOT / 'NEXUS-124/run.py'),
                'NEXUS-125/tasks125.py': sha_file(ROOT / 'NEXUS-125/tasks125.py'),
                'NEXUS-126/structural126.py': sha_file(ROOT / 'NEXUS-126/structural126.py'),
                'NEXUS-126/frontier126.py': sha_file(ROOT / 'NEXUS-126/frontier126.py'),
                'nexus039_frontier_core.py': sha_file(ROOT / 'nexus039_frontier_core.py'),
            },
            formal_vm_sha256=sha_file(ROOT / 'nexus015g.py'),
            selection_cases=len(SELECTION_CASES),
            fresh_transfer_tasks=len(TRANSFER_TASKS),
            space_max_size=structural126.SPACE_MAX_SIZE,
            probe_inputs=list(structural126.PROBE_INPUTS),
            relation_ops='S; double; add with public leaves (a,0,1,2, seed library)',
            permutation_seeds=list(PERMUTATION_SEEDS),
            witness_role='direct-edge and BFS witnesses are audit-only, never production fallback',
        )
        write_json(args.out / 'manifest.json', manifest)
        seed, seed_library, seed_mem = R124.run_seed(args.out, emit)
        result['seed'] = seed
        pool = R124.build_candidate_pool(seed_library, seed_mem)
        emit('CANDIDATE_POOL', dict(size=len(pool)))
        selector = FrontierEvidenceSelector(
            device=args.device, checkpoints=args.checkpoints,
            seed=args.hrl_seed)
        config = selector.config()
        config['witness_not_fallback'] = True
        result['hrl_config'] = config
        emit('HRL_CONFIG', config)
        relational = RelationalUtilitySelector(selector)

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
        )
        cache = {}
        cases = []
        for case in SELECTION_CASES:
            target = ALL_TASKS[case['target_id']]
            case_folder = args.out / 'cases' / case['id']
            case_folder.mkdir(parents=True, exist_ok=False)
            baseline = R124.solve_with_mem(target, sorted(seed_library), seed_mem)
            case_result = dict(
                id=case['id'], category=case['category'],
                target_id=target['id'], description=case['description'],
                baseline=baseline,
            )
            emit('CASE_BASELINE', dict(
                case=case['id'], target=target['id'],
                found=baseline['found'], nodes=baseline['nodes']))
            if baseline['found']:
                case_result['note'] = 'target already solved by seed library'
                cases.append(case_result)
                continue
            enabling, hyp_stats = R124.test_candidates(
                target, seed_library, seed_mem, pool)
            case_result.update(
                enabling_count=len(enabling),
                hypotheses_tested=hyp_stats['tested'],
                hypotheses_nodes=hyp_stats['nodes'],
                enabling_hypotheses=[
                    dict(ast=item['candidate']['ast'],
                         size=item['candidate']['size'],
                         probe_outputs=item['candidate']['probe_outputs'])
                    for item in enabling
                ],
            )
            if not enabling:
                arm_folder = case_folder / 'R'
                arm_folder.mkdir(parents=True, exist_ok=False)
                persistence = R124.reload_checks_for_case(
                    arm_folder, seed_library, seed_mem, [])
                case_result['arm'] = dict(
                    status='ABSTAIN_NO_HYPOTHESIS',
                    reason='no new intermediate procedure enables target within bounds',
                    selected_h=None,
                    utility=False,
                    transfer=None,
                    total_nodes=baseline['nodes'] + hyp_stats['nodes'],
                    library_persistence=persistence,
                )
                cases.append(case_result)
                continue
            structural_map = {}
            for item in enabling:
                ast = item['candidate']['ast']
                key = repr(ast)
                if key in cache:
                    structural_total['cache_hits'] += 1
                    evidence = cache[key]
                else:
                    evidence = structural126.structural_evidence(
                        ast, seed_library, seed_mem, base_behaviors)
                    cache[key] = evidence
                    structural_total['cache_misses'] += 1
                    stats = evidence['stats']
                    structural_total['expressions'] += stats['expressions']
                    structural_total['probe_evaluations'] += stats['probe_evaluations']
                    structural_total['vm_steps'] += stats['vm_steps']
                    structural_total['seconds'] += stats['seconds']
                structural_map[key] = evidence
            candidate_sets = [
                set(structural_map[repr(item['candidate']['ast'])]['shrunk'])
                for item in enabling
            ]
            universe = sorted(set().union(*candidate_sets), key=repr)
            graph = relational.build_graph(
                candidate_sets, universe, seed_library, seed_mem)
            relations = graph['relation_edges']
            hrl = relational.evaluate(
                candidate_sets, universe, relations, case['id'],
                permutation_seed=0)
            perm_runs = []
            if len(candidate_sets) > 1:
                for perm_seed in PERMUTATION_SEEDS:
                    perm = relational.evaluate(
                        candidate_sets, universe, relations, case['id'],
                        permutation_seed=perm_seed)
                    perm_runs.append(dict(
                        seed=perm_seed,
                        status=perm['status'],
                        selected_index=perm['selected_index'],
                        reachable_counts=perm['reachable_counts'],
                    ))
            perm_stable = all(
                item['selected_index'] == hrl['selected_index']
                and item['reachable_counts'] == hrl['reachable_counts']
                for item in perm_runs)
            emit('HRL_RELATIONAL', dict(
                case=case['id'], status=hrl['status'],
                reachable_counts=hrl['reachable_counts'],
                direct_witness_counts=hrl['direct_witness_counts'],
                bfs_witness_counts=hrl['bfs_witness_counts'],
                relation_edges=graph['relation_edge_count'],
                selected_index=hrl['selected_index'],
                permutation_stable=perm_stable,
                calls_delta=hrl['calls_delta']))
            case_result['relational_graph'] = dict(
                universe=[list(behavior) for behavior in universe],
                universe_size=len(universe),
                leaf_behaviors=[list(behavior) for behavior in graph['leaf_behaviors']],
                relation_edges=[[list(left), list(right)]
                                for left, right in relations],
                relation_edge_count=graph['relation_edge_count'],
                hrl=hrl,
                permutation_runs=perm_runs,
                permutation_stable=perm_stable if perm_runs else None,
                metadata=dict(
                    witnesses_audit_only=True,
                    direct_counts_equal=(hrl['reachable_counts']
                                         == hrl['direct_witness_counts']),
                    bfs_counts_equal=(hrl['reachable_counts']
                                      == hrl['bfs_witness_counts']),
                ),
            )
            if hrl['selected_index'] is None:
                arm_folder = case_folder / 'R'
                arm_folder.mkdir(parents=True, exist_ok=False)
                persistence = R124.reload_checks_for_case(
                    arm_folder, seed_library, seed_mem, [])
                case_result['arm'] = dict(
                    status=hrl['status'],
                    reason='frozen HRL Frontier did not yield a unique reachable candidate',
                    selected_h=None,
                    utility=False,
                    transfer=None,
                    total_nodes=baseline['nodes'] + hyp_stats['nodes'],
                    library_persistence=persistence,
                )
                cases.append(case_result)
                continue
            selected_item = enabling[hrl['selected_index']]
            selected_candidate = selected_item['candidate']
            library, mem, h_name, transfer = transfer_evaluation(
                case, 'R', selected_candidate['ast'],
                seed_library, seed_mem)
            retry = R124.solve_with_mem(target, sorted(library), mem)
            retry_calls_h = bool(
                retry['found'] and h_name in _call_names(retry['ast']))
            ablation = R124.solve_with_mem(
                target, sorted(seed_library), seed_mem)
            utility = bool(
                not ablation['found'] and retry['found'] and retry_calls_h)
            transfer_by_id = {task['id']: task for task in TRANSFER_TASKS}
            final_solutions = [dict(
                role='target', task=target, found=retry['found'], ast=retry['ast'])]
            for record in transfer['records']:
                final_solutions.append(dict(
                    role='transfer', task=transfer_by_id[record['target_id']],
                    found=record['with_h']['found'],
                    ast=record['with_h']['ast']))
            arm_folder = case_folder / 'R'
            arm_folder.mkdir(parents=True, exist_ok=False)
            persistence = R124.reload_checks_for_case(
                arm_folder, library, mem, final_solutions)
            selected_h = dict(
                name=h_name,
                ast=library[h_name]['ast'],
                probe_outputs=selected_candidate['probe_outputs'],
                size=selected_candidate['size'],
            )
            total_nodes = (baseline['nodes'] + hyp_stats['nodes']
                           + retry['nodes'] + ablation['nodes'] + transfer['nodes'])
            case_result['arm'] = dict(
                status='HRL_RELATIONAL_SELECTED_AND_SOLVED' if utility else 'HRL_RELATIONAL_SELECTED_NO_UTILITY',
                reason=('HRL multi-hop selection gave utility-established intermediate procedure'
                        if utility else 'HRL selection did not establish utility'),
                selected_h=selected_h,
                retry=retry,
                retry_calls_h=retry_calls_h,
                ablation=ablation,
                utility=utility,
                transfer=transfer,
                dimensions=dict(
                    execution_valid=True,
                    empirical_valid=bool(retry['found']),
                    cognitive_utility=utility,
                    transfer=bool(transfer['all_success']),
                    abstained=False,
                ),
                total_nodes=total_nodes,
                library_persistence=persistence,
                library_entries=len(library),
            )
            emit('CASE_RESULT', dict(
                case=case['id'], status=case_result['arm']['status'],
                selected_h=h_name, utility=utility,
                transfer=f"{transfer['solved']}/{transfer['total']}",
                total_nodes=total_nodes))
            cases.append(case_result)
        result.update(
            status='DIAGNOSTIC',
            cases=cases,
            structural_total=structural_total,
            hrl_calls_total=int(selector.engine.calls),
            note=('NEXUS-127 relational multi-hop compression utility via frozen '
                  'HRL Frontier; no Python ranking; audit witnesses only; '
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


def report(folder, data):
    lines = [f"# {VERSION} — {data.get('status')}", '',
             'Production promotion — none.',
             'Relational multi-hop compression utility over frozen HRL Frontier; no Python ranking or path-length answer encoding; direct-edge and BFS witnesses are audit-only; no training/checkpoint changes; no external LLM.',
             f"Teacher calls — {data.get('teacher_calls', 0)}; neural training updates — {data.get('training_updates', 0)}.", '']
    if data.get('error'):
        lines += ['## Error', '', '```text', data['error'], '```', '']
    hrl = data.get('hrl_config') or {}
    lines += ['## HRL Frontier integration', '',
              f"- Engine: `{hrl.get('engine')}`; frozen: `{hrl.get('frozen')}`; new parameters: `{hrl.get('new_parameters')}`; weight updates: `{hrl.get('weight_updates')}`; calls: `{data.get('hrl_calls_total', 0)}`.",
              '- Graph: common union of C evidence anchors; candidate→own anchors; behavior→behavior edges from actual public-probe one-step operations (S, doubling, add with public leaf). HRL predicts multi-hop reachability from each candidate to every common goal; most HRL-reachable goals wins; ties/no reachable goals produce no selection and no Python fallback.', '']
    struct = data.get('structural_total') or {}
    lines += ['## Structural evidence cost', '',
              f"- Baseline behaviors: `{struct.get('base_behaviors')}`; cache misses: `{struct.get('cache_misses')}`; cache hits: `{struct.get('cache_hits')}`; expressions: `{struct.get('expressions')}`; VM steps: `{struct.get('vm_steps')}`; seconds: `{struct.get('seconds', 0.0):.4f}`.", '']
    lines += ['## Summary', '',
              '| Case | Valid h | C-goals | Relation edges | HRL counts | Direct witness | BFS witness | Selected h | Status | Utility | Transfer | Total nodes | Persistence |',
              '|---|---:|---:|---:|---|---|---|---|---|---:|---|---:|---|']
    for case in data.get('cases', []):
        arm = case.get('arm') or {}
        graph = case.get('relational_graph') or {}
        hrl_case = graph.get('hrl') or {}
        selected = arm.get('selected_h')
        selected_label = selected['name'] if selected else '—'
        transfer = arm.get('transfer')
        transfer_label = ('—' if transfer is None
                          else f"{transfer['solved']}/{transfer['total']}")
        lines.append(
            f"| {case['id']} | {case.get('enabling_count', 0)} | "
            f"{graph.get('universe_size', 0)} | {graph.get('relation_edge_count', 0)} | "
            f"{hrl_case.get('reachable_counts', '—')} | "
            f"{hrl_case.get('direct_witness_counts', '—')} | "
            f"{hrl_case.get('bfs_witness_counts', '—')} | "
            f"{selected_label} | {arm.get('status', '—')} | "
            f"{arm.get('utility', False)} | {transfer_label} | "
            f"{arm.get('total_nodes', 0)} | "
            f"{arm.get('library_persistence', {}).get('all_reloaded_correct')} |")
    lines.append('')
    for case in data.get('cases', []):
        arm = case.get('arm') or {}
        graph = case.get('relational_graph') or {}
        hrl_case = graph.get('hrl') or {}
        lines += [f"## Case: {case['id']}", '',
                  f"- Category: `{case['category']}`; target: `{case['target_id']}`.",
                  f"- Baseline: found={case['baseline']['found']}, nodes={case['baseline']['nodes']}, reason={case['baseline']['reason']}.",
                  f"- Enabling candidates: {case.get('enabling_count', 0)}; hypothesis nodes: {case.get('hypotheses_nodes', 0)}.",
                  f"- Relational graph: universe={graph.get('universe_size')}, relation edges={graph.get('relation_edge_count')}, permutation stable={graph.get('permutation_stable')}.",
                  f"- HRL: status={hrl_case.get('status')}, reachable_counts={hrl_case.get('reachable_counts')}, direct_witness={hrl_case.get('direct_witness_counts')}, bfs_witness={hrl_case.get('bfs_witness_counts')}.",
                  f"- Audit comparisons: `{graph.get('metadata')}`.",
                  f"- Status: `{arm.get('status')}` — {arm.get('reason', '')}.",
                  f"- Utility: `{arm.get('utility')}`; dimensions: `{arm.get('dimensions')}`.", '']
        if arm.get('selected_h'):
            h = arm['selected_h']
            ast = str(h['ast']).replace('|', '\\|')
            lines += [f"- Selected h: `{h['name']}`; probe outputs={h['probe_outputs']}; AST=`{ast}`.",
                      f"- Target retry: found={arm['retry']['found']}, calls_h={arm['retry_calls_h']}, holdout={arm['retry']['holdout']['correct']}/{arm['retry']['holdout']['total']}; ablation found={arm['ablation']['found']}.", '']
        if arm.get('transfer'):
            t = arm['transfer']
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
            arm.get('library_persistence', {}).get('all_reloaded_correct')) + '`.', '']
    lines += ['## Scope note', '',
              'NEXUS-127 keeps the NEXUS-126 estimator and frozen HRL checkpoints; only the evidence graph changes to actual multi-hop public-probe behavior relations. Direct-edge and BFS witnesses exist solely for audit comparison, never as production fallback. Fresh tasks127 transfer suite is not visible to graph construction or HRL selection. Promotion remains NONE.', '']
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
        for rel in ('NEXUS-120/synth120.py', 'NEXUS-124/run.py',
                    'NEXUS-125/tasks125.py', 'NEXUS-126/structural126.py',
                    'NEXUS-126/frontier126.py', 'nexus039_frontier_core.py'):
            path = ROOT / rel
            if path.is_file():
                zip.write(path, 'source/' + VERSION + '/reused/' + path.name)


if __name__ == '__main__':
    raise SystemExit(main())
