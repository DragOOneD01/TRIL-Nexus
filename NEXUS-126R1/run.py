"""NEXUS-126R1 owner entry point: Causal HRL Utility Audit.

Audits the NEXUS-126 structural-evidence graphs and frozen HRL Frontier
selection without training, checkpoint changes, or estimator changes.

Controls:
- deterministic direct-edge witness (audit only, never a production fallback);
- candidate/symbol identifier permutation invariance;
- artificial duplicate-evidence sensitivity;
- contradictory-evidence reachability limitation;
- decisive-evidence removal / reconsideration;
- indirect multi-hop reachability probe.

Also re-evaluates frozen NEXUS-125 immediate-cost selections on the same fresh
NEXUS-126 transfer suite read-only, without recomputing old ranking.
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
    str(ROOT / 'NEXUS-126R1'),
]

from synth120 import _tupleize, add_library_entry
import structural126
from tasks125 import ALL_TASKS, SELECTION_CASES
from tasks126 import TRANSFER_TASKS
from frontier126 import FrontierEvidenceSelector
from audit126r1 import (
    GraphAuditor, direct_edge_witness, witness_choice,
)


VERSION = 'NEXUS-126R1'
ARMS = ('B', 'C', 'D')
PERMUTATION_SEEDS = (1, 2)


def load_module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


R124 = load_module('nexus124_run_for_126r1', ROOT / 'NEXUS-124/run.py')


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


def load_json(path):
    return json.loads(Path(path).read_text(encoding='utf-8'))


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


def evaluate_transfer_with_h(seed_library, seed_mem, h_ast, arm_label):
    library = dict(seed_library)
    mem = dict(seed_mem)
    h_name = add_library_entry(
        library, mem, arm_label, h_ast,
        bool(seed_library_keys(h_ast) & set(library)))
    records = []
    for transfer in TRANSFER_TASKS:
        baseline = R124.solve_with_mem(
            transfer, sorted(seed_library), seed_mem)
        with_h = R124.solve_with_mem(
            transfer, sorted(library), mem)
        calls_h = bool(
            with_h['found']
            and h_name in R124._call_names(with_h['ast']))
        success = bool(
            not baseline['found']
            and with_h['found']
            and calls_h)
        records.append(dict(
            target_id=transfer['id'],
            baseline=baseline,
            with_h=with_h,
            calls_h=calls_h,
            success=success,
        ))
    return dict(
        selected_h_name=h_name,
        solved=sum(int(item['success']) for item in records),
        total=len(records),
        records=records,
    )


def seed_library_keys(ast):
    return R124._call_names(ast)


def load_historical_125(seed_library, seed_mem):
    path = ROOT / 'NEXUS-125/runs/utility-v1/summary.json'
    if not path.is_file():
        return dict(available=False, reason=f'missing {path}')
    summary = load_json(path)
    if summary.get('version') != 'NEXUS-125':
        return dict(available=False, reason='unexpected NEXUS-125 summary version')
    by_target = {}
    for case in summary.get('cases', []):
        h = case.get('committed_h')
        if h is not None:
            by_target[case['target_id']] = dict(
                source_case=case['id'],
                h_task_id=h['task_id'],
                h_ast=_tupleize(h['ast']),
                h_name=h['name'],
            )
        else:
            by_target[case['target_id']] = None
    results = []
    for case in SELECTION_CASES:
        target_id = case['target_id']
        historical = by_target.get(target_id)
        if historical is None:
            results.append(dict(
                case_id=case['id'],
                target_id=target_id,
                status='NO_HISTORICAL_H',
                transfer=None,
            ))
            continue
        transfer = evaluate_transfer_with_h(
            seed_library, seed_mem, historical['h_ast'],
            f'historical125_{case["id"]}_aux')
        results.append(dict(
            case_id=case['id'],
            target_id=target_id,
            status='EVALUATED_READ_ONLY',
            historical_h_name=historical['h_name'],
            historical_ast=historical['h_ast'],
            transfer=transfer,
        ))
    return dict(
        available=True,
        source=str(path),
        source_sha256=sha_file(path),
        selection_policy='frozen NEXUS-125 selection; no ranking recomputed',
        cases=results,
    )


def load_126_reference():
    path = ROOT / 'NEXUS-126/runs/structural-v1/summary.json'
    if not path.is_file():
        return dict(available=False, reason=f'missing {path}')
    summary = load_json(path)
    reference = {}
    for case in summary.get('cases', []):
        arms = {}
        for arm, item in (case.get('arms') or {}).items():
            arms[arm] = dict(
                status=item.get('status'),
                transfer_solved=(item.get('transfer') or {}).get('solved'),
                transfer_total=(item.get('transfer') or {}).get('total'),
                committed_h=(item.get('committed_h') or {}).get('name'),
            )
        reference[case['id']] = arms
    return dict(
        available=True,
        source=str(path),
        source_sha256=sha_file(path),
        cases=reference,
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--device', choices=('cuda', 'cpu'), default='cuda')
    parser.add_argument('--checkpoints', type=Path, default=None)
    parser.add_argument('--hrl-seed', type=int, default=126011)
    args = parser.parse_args()
    path = args.out.resolve()
    if HERE / 'runs' not in path.parents:
        parser.error('--out must be a child of NEXUS-126R1/runs')
    args.out = path
    args.out.mkdir(parents=True, exist_ok=False)
    emit = log(args.out)
    result = dict(version=VERSION, status='FAIL', promotion='NONE',
                  teacher_calls=0, training_updates=0,
                  confirmation='no training; no checkpoint changes; no estimator changes',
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
                'NEXUS-124/tasks124.py': sha_file(ROOT / 'NEXUS-124/tasks124.py'),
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
            permutation_seeds=list(PERMUTATION_SEEDS),
            witness_role='audit control only; never production fallback',
        )
        write_json(args.out / 'manifest.json', manifest)
        seed, seed_library, seed_mem = R124.run_seed(args.out, emit)
        result['seed'] = seed
        pool = R124.build_candidate_pool(seed_library, seed_mem)
        emit('CANDIDATE_POOL', dict(size=len(pool)))
        selector = FrontierEvidenceSelector(
            device=args.device, checkpoints=args.checkpoints,
            seed=args.hrl_seed)
        result['hrl_config'] = selector.config()
        auditor = GraphAuditor(selector)
        result['hrl_config']['witness_not_fallback'] = True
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
        )
        cache = {}

        cases = []
        direct_equivalence = []
        permutation_checks = []
        duplicate_checks = []
        removal_checks = []
        for case in SELECTION_CASES:
            target = ALL_TASKS[case['target_id']]
            baseline = R124.solve_with_mem(target, sorted(seed_library), seed_mem)
            case_result = dict(
                id=case['id'],
                category=case['category'],
                target_id=target['id'],
                baseline=baseline,
                arms={},
            )
            if baseline['found']:
                case_result['note'] = 'target already solved by seed library'
                cases.append(case_result)
                continue
            enabling, hypothesis_stats = R124.test_candidates(
                target, seed_library, seed_mem, pool)
            case_result.update(
                enabling_count=len(enabling),
                hypotheses_nodes=hypothesis_stats['nodes'],
                hypotheses_tested=hypothesis_stats['tested'],
            )
            if not enabling:
                for arm in ARMS:
                    case_result['arms'][arm] = dict(
                        arm=arm,
                        status='ABSTAIN_NO_HYPOTHESIS',
                        audit=None,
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
            for arm in ARMS:
                evidence_sets, universe = build_evidence_sets(
                    arm, structural_map, enabling)
                if not universe:
                    case_result['arms'][arm] = dict(
                        arm=arm,
                        status='NO_STRUCTURAL_EVIDENCE',
                        audit=None,
                    )
                    continue
                actual = auditor.evaluate_direct(
                    evidence_sets, universe, case['id'], arm,
                    permutation_seed=0)
                witness_counts = direct_edge_witness(evidence_sets)
                witness_choice_index = witness_choice(witness_counts)
                counts_equal = (actual['reachable_counts'] == witness_counts)
                selection_match = (actual['selected_index'] == witness_choice_index)
                direct_equivalence.append(dict(
                    case=case['id'], arm=arm,
                    hrl_counts=actual['reachable_counts'],
                    witness_counts=witness_counts,
                    counts_equal=counts_equal,
                    hrl_selected=actual['selected_index'],
                    witness_selected=witness_choice_index,
                    selection_match=selection_match,
                ))
                arm_audit = dict(
                    arm=arm,
                    status=actual['status'],
                    selected_index=actual['selected_index'],
                    reachable_counts=actual['reachable_counts'],
                    universe_size=len(universe),
                    calls_delta=actual['calls_delta'],
                    deterministic_direct_counts=witness_counts,
                    counts_equal=counts_equal,
                    witness_selected=witness_choice_index,
                    selection_match=selection_match,
                    permutation=None,
                    duplicate=None,
                    removal=None,
                )
                if len(evidence_sets) > 1:
                    perm_results = []
                    for perm_seed in PERMUTATION_SEEDS:
                        perm = auditor.evaluate_direct(
                            evidence_sets, universe, case['id'], arm,
                            permutation_seed=perm_seed)
                        perm_results.append(dict(
                            seed=perm_seed,
                            status=perm['status'],
                            selected_index=perm['selected_index'],
                            reachable_counts=perm['reachable_counts'],
                            calls_delta=perm['calls_delta'],
                        ))
                    stable = all(
                        item['reachable_counts'] == actual['reachable_counts']
                        and item['selected_index'] == actual['selected_index']
                        for item in perm_results)
                    arm_audit['permutation'] = dict(
                        stable=stable, runs=perm_results)
                    permutation_checks.append(dict(
                        case=case['id'], arm=arm, stable=stable))
                    dup_runs = []
                    for dup_index in range(len(evidence_sets)):
                        dup = auditor.duplicate_probe(
                            evidence_sets, universe, case['id'], arm,
                            dup_index, permutation_seed=0)
                        dup_runs.append(dict(
                            duplicated_index=dup_index,
                            status=dup['status'],
                            selected_index=dup['selected_index'],
                            reachable_counts=dup['reachable_counts'],
                            flipped=(dup['selected_index'] != actual['selected_index']),
                            calls_delta=dup['calls_delta'],
                        ))
                    arm_audit['duplicate'] = dict(runs=dup_runs)
                    duplicate_checks.append(dict(
                        case=case['id'], arm=arm,
                        flipped=[run['flipped'] for run in dup_runs]))
                    if actual['selected_index'] is not None:
                        rem = auditor.removal_probe(
                            evidence_sets, universe, case['id'], arm,
                            actual['selected_index'], permutation_seed=0)
                        arm_audit['removal'] = dict(
                            removed_goal=rem['removed_goal'],
                            status=rem['status'],
                            selected_index=rem['selected_index'],
                            reachable_counts=rem['reachable_counts'],
                            changed_choice=(rem['selected_index'] != actual['selected_index']),
                            calls_delta=rem['calls_delta'],
                        )
                        removal_checks.append(dict(
                            case=case['id'], arm=arm,
                            changed_choice=(rem['selected_index'] != actual['selected_index'])))
                case_result['arms'][arm] = arm_audit
            cases.append(case_result)

        multihop = auditor.multihop_probe(permutation_seed=0)
        contradiction = auditor.contradictory_probe(permutation_seed=0)
        historical_125 = load_historical_125(seed_library, seed_mem)
        reference_126 = load_126_reference()
        result.update(
            status='DIAGNOSTIC',
            cases=cases,
            controls=dict(
                deterministic_edge_equivalence=direct_equivalence,
                all_direct_counts_equal=all(
                    item['counts_equal'] for item in direct_equivalence),
                all_direct_selections_match=all(
                    item['selection_match'] for item in direct_equivalence),
                permutation_checks=permutation_checks,
                all_permutations_stable=all(
                    item['stable'] for item in permutation_checks) if permutation_checks else None,
                duplicate_checks=duplicate_checks,
                removal_checks=removal_checks,
                multihop=multihop,
                contradiction=contradiction,
            ),
            historical_125=historical_125,
            reference_126=reference_126,
            structural_total=structural_total,
            hrl_calls_total=int(selector.engine.calls),
            note=('NEXUS-126R1 causal HRL utility audit; deterministic edge witness '
                  'is audit-only; no training/checkpoint/estimator changes; '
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
             'Causal HRL Utility Audit of NEXUS-126 structural evidence graphs; deterministic witness is audit-only, never a production fallback; no training, no checkpoint changes, no estimator changes.',
             f"Teacher calls — {data.get('teacher_calls', 0)}; neural training updates — {data.get('training_updates', 0)}.", '']
    if data.get('error'):
        lines += ['## Error', '', '```text', data['error'], '```', '']
    hrl = data.get('hrl_config') or {}
    lines += ['## HRL Frontier integration', '',
              f"- Engine: `{hrl.get('engine')}`; frozen: `{hrl.get('frozen')}`; new parameters: `{hrl.get('new_parameters')}`; weight updates: `{hrl.get('weight_updates')}`; Frontier calls: `{data.get('hrl_calls_total', 0)}`.",
              f"- Witness role: `{data.get('confirmation')}`.", '']
    controls = data.get('controls') or {}
    lines += ['## Causal controls', '',
              f"- Direct-edge witness equivalence: all counts equal = `{controls.get('all_direct_counts_equal')}`; all selections match = `{controls.get('all_direct_selections_match')}`.",
              f"- Identifier permutation stable (multi-candidate graphs): `{controls.get('all_permutations_stable')}`.",
              f"- Multi-hop probe distances (paths 1/2/3): `{controls.get('multihop', {}).get('distances')}`; direct-edge witness: `{controls.get('multihop', {}).get('direct_edge_witness')}`.",
              f"- Contradictory-evidence probe: status=`{controls.get('contradiction', {}).get('status')}`, counts=`{controls.get('contradiction', {}).get('reachable_counts')}`, contradiction_represented=`{controls.get('contradiction', {}).get('contradiction_represented')}`.", '']
    lines += ['### Direct-edge equivalence records', '',
              '| Case | Arm | HRL counts | Direct witness counts | Equal | HRL selected | Witness selected | Match |',
              '|---|---|---|---:|---:|---:|---:|---:|']
    for item in controls.get('deterministic_edge_equivalence', []):
        lines.append(
            f"| {item['case']} | {item['arm']} | {item['hrl_counts']} | "
            f"{item['witness_counts']} | {item['counts_equal']} | "
            f"{item['hrl_selected']} | {item['witness_selected']} | "
            f"{item['selection_match']} |")
    lines.append('')
    if controls.get('permutation_checks'):
        lines += ['### Permutation checks', '',
                  '| Case | Arm | Stable |', '|---|---|---|']
        for item in controls['permutation_checks']:
            lines.append(f"| {item['case']} | {item['arm']} | {item['stable']} |")
        lines.append('')
    if controls.get('duplicate_checks'):
        lines += ['### Duplicate-evidence probes', '',
                  '| Case | Arm | Flips per duplicated candidate |', '|---|---|---|']
        for item in controls['duplicate_checks']:
            lines.append(f"| {item['case']} | {item['arm']} | {item['flipped']} |")
        lines.append('')
    if controls.get('removal_checks'):
        lines += ['### Decisive-evidence removal probes', '',
                  '| Case | Arm | Choice changed |', '|---|---|---|']
        for item in controls['removal_checks']:
            lines.append(f"| {item['case']} | {item['arm']} | {item['changed_choice']} |")
        lines.append('')
    hist = data.get('historical_125') or {}
    lines += ['## Historical NEXUS-125 selections on fresh NEXUS-126 transfer suite', '',
              f"- Available: `{hist.get('available')}`; source: `{hist.get('source')}`; policy: `{hist.get('selection_policy')}`.", '']
    if hist.get('cases'):
        lines += ['| Case | Historical status | Historical h | Fresh transfer |', '|---|---|---|---:|']
        for item in hist['cases']:
            transfer = item.get('transfer')
            label = '—' if transfer is None else f"{transfer['solved']}/{transfer['total']}"
            lines.append(
                f"| {item['case_id']} | {item.get('status')} | "
                f"{item.get('historical_h_name') or '—'} | {label} |")
        lines.append('')
    ref = data.get('reference_126') or {}
    lines += ['## Frozen NEXUS-126 reference', '',
              f"- Available: `{ref.get('available')}`; source: `{ref.get('source')}`.", '']
    if ref.get('cases'):
        lines += ['| Case | Arm | Status | Selected h | Transfer |', '|---|---|---|---|---:|']
        for case_id, arms in ref['cases'].items():
            for arm, item in arms.items():
                transfer = (f"{item['transfer_solved']}/{item['transfer_total']}"
                            if item.get('transfer_solved') is not None else '—')
                lines.append(
                    f"| {case_id} | {arm} | {item.get('status')} | "
                    f"{item.get('committed_h') or '—'} | {transfer} |")
        lines.append('')
    struct = data.get('structural_total') or {}
    lines += ['## Structural evidence cost', '',
              f"- Baseline behaviors: `{struct.get('base_behaviors')}`; cache misses: `{struct.get('cache_misses')}`; cache hits: `{struct.get('cache_hits')}`; expressions: `{struct.get('expressions')}`; probe evaluations: `{struct.get('probe_evaluations')}`; VM steps: `{struct.get('vm_steps')}`; seconds: `{struct.get('seconds', 0.0):.4f}`.", '']
    lines += ['## Scope note', '',
              'This audit changes no NEXUS-126 estimator, selection, or checkpoint. The deterministic direct-edge witness is used only to estimate causal contribution and is not a production fallback. Historical NEXUS-125 selections are evaluated read-only on the fresh NEXUS-126 transfer suite without recomputing their ranking.', '']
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
                    'NEXUS-124/tasks124.py', 'NEXUS-125/tasks125.py',
                    'NEXUS-126/structural126.py', 'NEXUS-126/frontier126.py',
                    'nexus039_frontier_core.py'):
            path = ROOT / rel
            if path.is_file():
                zip.write(path, 'source/' + VERSION + '/reused/' + path.name)


if __name__ == '__main__':
    raise SystemExit(main())
