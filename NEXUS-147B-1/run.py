"""NEXUS-147B-1 owner entry: unknown -> investigation objective + integrity ledger.

Phase 1 bounded diagnostic on the frozen direct-frozen NEXUS-136R4 stack:
- native issue/state -> structured evidence needs -> frozen HRL Frontier
  selection -> bounded acquisition -> native re-verification;
- evidence integrity ledger (VERIFIED/UNVERIFIED/MISSING/INVALID) with hash,
  source, content-claim, missing-reference, circular-reference, contradiction
  and withdrawal handling;
- cold reload of persisted evidence/investigation state in a fresh process.

No training, no external LLM, no internet; historical artifacts read-only;
promotion NONE. Language grounding for aggregate requests and new native
operations are NOT claimed here (proposed NEXUS-147B-2).
"""

import argparse
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
import time
import traceback
from zipfile import ZIP_DEFLATED, ZIP_STORED, ZipFile


HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

_R0 = ROOT / 'NEXUS-146' / 'run.py'
_spec = importlib.util.spec_from_file_location('_nexus146_runner', _R0)
_runner = importlib.util.module_from_spec(_spec)
sys.modules[_spec.name] = _runner
_spec.loader.exec_module(_runner)

if str(ROOT / 'NEXUS-147A') not in sys.path:
    sys.path.insert(1, str(ROOT / 'NEXUS-147A'))

import evidence_integrity147b as integrity
import evidence_planning147b as planning
import probes147b
import harness147b
from inventory147a import build_inventory as build_inventory147a
from inventory147a import inventory_markdown


VERSION = 'NEXUS-147B-1'
DEFAULT_FIT = _runner.DEFAULT_FIT
WARM_FILES = ('evidence-store.json', 'ledger.json', 'plans.json')


def _sha(path):
    return _runner.sha(path)


def _public_probe(result):
    ledger_states = {
        section: {key: row['state']
                  for key, row in result['ledger'][section]['states'].items()}
        for section in ('initial', 'final')
    }
    return dict(
        id=result['id'],
        family=result['family'],
        checks=result['checks'],
        plan=result['plan'],
        selection=result['selection'],
        ledger_states=ledger_states,
        ledger_meta=dict(
            missing_ids=result['ledger']['final']['missing_ids'],
            cycles=result['ledger']['final']['cycles'],
            contradictions=len(result['ledger']['final']['contradictions']),
            withdrawn=result['ledger']['final']['withdrawn'],
        ),
    )


def _forbidden_keys(value, forbidden=('expected', 'gold', 'heldout')):
    found = []
    if isinstance(value, dict):
        for key, item in value.items():
            lowered = str(key).lower()
            if any(token in lowered for token in forbidden):
                found.append(str(key))
            found.extend(_forbidden_keys(item, forbidden))
    elif isinstance(value, (list, tuple)):
        for item in value:
            found.extend(_forbidden_keys(item, forbidden))
    return found


def _load_json(path):
    return json.loads(Path(path).read_text(encoding='utf-8'))


def reload_eval(args, emit):
    store = _load_json(args.folder / 'evidence-store.json')
    ledger = _load_json(args.folder / 'ledger.json')
    digest = _load_json(args.folder / 'state-digest.json')
    mismatches = []
    for name, expected in (digest.get('files') or {}).items():
        if _sha(args.folder / name) != expected:
            mismatches.append(f'file_hash:{name}')
    for fid, spec in store.get('fixtures', {}).items():
        audit = integrity.audit_evidence(spec['records'],
                                         spec.get('withdrawn', []))
        if audit != ledger['fixtures'].get(fid):
            mismatches.append(f'fixture:{fid}')
    for pid, spec in store.get('probes', {}).items():
        initial = integrity.audit_evidence(
            spec['initial']['records'], spec['initial'].get('withdrawn', []))
        final = integrity.audit_evidence(
            spec['final']['records'], spec['final'].get('withdrawn', []))
        stored = ledger['probes'].get(pid) or {}
        if initial != stored.get('initial'):
            mismatches.append(f'probe_initial:{pid}')
        if final != stored.get('final'):
            mismatches.append(f'probe_final:{pid}')
    summary = dict(
        status='RELOAD_EVAL',
        pid=os.getpid(),
        folder=str(args.folder),
        audit_matches=not mismatches,
        mismatches=mismatches,
        checked_fixtures=len(store.get('fixtures', {})),
        checked_probes=len(store.get('probes', {})),
        plans_present=(args.folder / 'plans.json').is_file(),
    )
    return summary


def report(folder, data):
    lines = [
        f"# {VERSION} — {data.get('status')}", '',
        'Production promotion — none.',
        'NEXUS-147B-1 phase 1 diagnostic: unknown/insufficient evidence -> '
        'structured evidence need -> frozen HRL Frontier selection -> bounded '
        'acquisition -> native re-verification, plus evidence integrity ledger.',
        'Frozen direct-frozen NEXUS-136R4 stack; no training; no external LLM; '
        'no internet.', '',
        f"capability_result — `{data.get('capability_result', 'UNKNOWN')}`",
        f"provenance_status — `{data.get('provenance_status', 'UNKNOWN')}`",
        f"promotion — `{data.get('promotion', 'NONE')}`.", '']
    if data.get('error'):
        lines += ['## Error', '', '```text', data['error'], '```', '']
    inventory = data.get('inventory') or {}
    if inventory:
        lines += ['## Step A — inventory snapshot (NEXUS-147A inventory)', '',
                  f"- Components scanned: `{inventory.get('component_count')}`",
                  f"- All components present: `{inventory.get('all_components_present')}`",
                  f"- All interface markers found: `{inventory.get('all_markers_ok')}`",
                  f"- All 16 checkpoint sidecars unchanged: `{inventory.get('all_checkpoints_unchanged')}`",
                  '']
    checkpoint = data.get('checkpoint') or {}
    if checkpoint:
        lines += ['## Checkpoint', '',
                  f"- `{checkpoint.get('path')}`; step `{checkpoint.get('step')}`; "
                  f"integrity `{checkpoint.get('integrity')}`; unchanged after "
                  f"`{data.get('checkpoint_unchanged')}`.",
                  f"- Historical core unchanged: `{data.get('historical_unchanged')}`.",
                  '']
    hrl = data.get('hrl_config') or {}
    if hrl:
        lines += ['## HRL configuration', '',
                  f"- Frontier engine: `{hrl.get('engine')}`; frozen: "
                  f"`{hrl.get('frozen')}`; new parameters: "
                  f"`{hrl.get('new_parameters')}`; weight updates: "
                  f"`{hrl.get('weight_updates')}`",
                  f"- Frontier calls total (planning + category loop): "
                  f"`{data.get('hrl_calls_total', 0)}`",
                  f"- HRL planner calls total (category loop): "
                  f"`{data.get('planner_calls_total', 0)}`", '']
    gates = data.get('gates') or {}
    if gates:
        lines += ['## Gates', '']
        for key, value in gates.items():
            lines.append(f"- {key}: `{value}`")
        lines.append('')
    probes = data.get('probe_results') or []
    if probes:
        lines += ['## Evidence-planning probes', '',
                  '| Probe | Family | Issue/need | Selected need | HRL status | Plan | After result | All checks |',
                  '|---|---|---|---|---|---:|---:|---:|']
        for row in probes:
            plan = row.get('plan') or {}
            lines.append(
                f"| `{row.get('id')}` | `{row.get('family')}` | "
                f"`{plan.get('issue_kind') or plan.get('before_status')}` | "
                f"`{plan.get('selected_need_kind')}` | "
                f"`{(row.get('selection') or {}).get('status')}` | "
                f"`{plan.get('status')}` | `{plan.get('after_result')}` | "
                f"{all((row.get('checks') or {}).values())} |")
        lines.append('')
    fixtures = data.get('fixture_results') or []
    if fixtures:
        lines += ['## Evidence integrity fixtures', '',
                  '| Fixture | Expected states | Actual states | Missing | Contradictions | Checks |',
                  '|---|---|---|---:|---:|---:|']
        for row in fixtures:
            lines.append(
                f"| `{row.get('id')}` | `{row.get('expected_states')}` | "
                f"`{row.get('actual_states')}` | "
                f"{row.get('missing_count')} | {row.get('contradiction_count')} | "
                f"{all((row.get('checks') or {}).values())} |")
        lines.append('')
    attribution = data.get('attribution') or {}
    if attribution:
        lines += ['## Attribution audit', '']
        for key, value in attribution.items():
            lines.append(f'- **{key}**: {value}')
        lines.append('')
    lines += [
        '## Scope and limits', '',
        '- Phase 1 diagnostic only (B1): evidence needs derive from public native issue/state; frozen HRL Frontier selects among candidate needs; bounded evidence acquisition re-verifies the original objective; no evaluator expected labels enter runtime derivation.',
        '- Evidence integrity ledger is a separate verification/audit layer (VERIFIED/UNVERIFIED/MISSING/INVALID): hash/source/content-claim/reference-cycle/contradiction checks; hash integrity is not truth and external/independent verification stays separate.',
        '- The aggregate first-contact probe declares a structured required operation (`aggregate_total`) that is absent from the native operation schema; the system emits an honest UNKNOWN + missing_native_operation need and never fabricates arithmetic. Natural-language grounding of such requests and any new native aggregate operation/training are NOT implemented here (proposed B2).',
        '- Candidate evidence-need graphs and candidate generation remain transparent external Python harness code; HRL Frontier selection reads the supplied structural edges; reproduction/selection here is not a superiority claim.',
        '- No CellBoundary code copied or depended on; MIT-licensed principles only, revision reference c5b0a640 noted in DESIGN/147A.',
        '- No training, no external LLM, no internet; historical artifacts read-only; human semantic audit pending; promotion `NONE`.', '']
    with (folder / 'REPORT.md').open('x', encoding='utf-8') as stream:
        stream.write('\n'.join(lines) + '\n')


def archive(folder):
    with ZipFile(folder / 'results.zip', 'x', ZIP_DEFLATED,
                 compresslevel=5) as bundle:
        for path in sorted(folder.rglob('*')):
            if path.is_file() and path.suffix != '.zip':
                bundle.write(
                    path, 'run/' + path.relative_to(folder).as_posix(),
                    compress_type=(ZIP_STORED if path.suffix == '.pt'
                                   else ZIP_DEFLATED))
        for path in HERE.iterdir():
            if path.suffix in ('.py', '.md'):
                bundle.write(path, 'source/' + VERSION + '/' + path.name)
        for relative in (
                'NEXUS-146/run.py', 'NEXUS-146/language146.py',
                'NEXUS-146/inventory146.py', 'NEXUS-145B/harness145b.py',
                'NEXUS-145B-R1/probes145b.py', 'NEXUS-147A/inventory147a.py',
                'NEXUS-136R4/model136.py', 'NEXUS-136R3/model136.py',
                'NEXUS-136R1/corpus136.py', 'NEXUS-136/train136.py',
                'NEXUS-143/induce143.py', 'NEXUS-141/induce141.py',
                'NEXUS-128/relational128.py', 'NEXUS-126/frontier126.py',
                'nexus021r1.py', 'nexus039_frontier_core.py'):
            path = ROOT / relative
            if path.is_file():
                bundle.write(path, 'source/' + VERSION + '/reused/' + relative)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--mode', choices=('all', 'reload-eval'), default='all')
    parser.add_argument('--device', choices=('cuda', 'cpu'), default='cuda')
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--fit-dir', type=Path, default=DEFAULT_FIT)
    parser.add_argument('--checkpoints', type=Path, default=None)
    parser.add_argument('--hrl-seed', type=int, default=146001)
    parser.add_argument('--folder', type=Path)
    parser.add_argument('--child', action='store_true', help=argparse.SUPPRESS)
    args = parser.parse_args()
    path = args.out.resolve()
    if HERE / 'runs' not in path.parents:
        parser.error('--out must be a child of NEXUS-147B-1/runs')
    args.out = path
    args.fit_dir = args.fit_dir.resolve()
    if args.folder is not None:
        args.folder = args.folder.resolve()
    if args.mode == 'reload-eval' and args.folder is None:
        parser.error('reload-eval requires --folder')
    from study091r4 import setup
    args.out.mkdir(parents=True, exist_ok=False)
    emit = _runner.log(args.out, True)
    write = _runner.write
    sha = _runner.sha
    if args.mode == 'reload-eval':
        result = reload_eval(args, emit)
        write(args.out / 'summary.json', result)
        emit('DONE', status=result['status'], folder=str(args.out))
        return 0
    result = dict(
        version=VERSION, status='FAIL', capability_result='UNKNOWN',
        provenance_status='UNKNOWN', promotion='NONE',
        teacher_calls=0, training_updates=0,
        command=[sys.executable, *sys.argv])
    start = time.monotonic()
    try:
        write(args.out / 'manifest.json', dict(
            version=VERSION, parent_sha256=_runner.PARENT_SHA,
            fit_dir=str(args.fit_dir),
            source={p.name: sha(p) for p in HERE.iterdir()
                    if p.suffix in ('.py', '.md')},
            reused_source={relative: sha(ROOT / relative)
                           for relative in (
                               'NEXUS-146/run.py',
                               'NEXUS-145B/harness145b.py',
                               'NEXUS-147A/inventory147a.py',
                               'NEXUS-136R4/model136.py',
                               'NEXUS-136R3/model136.py',
                               'NEXUS-136R1/corpus136.py',
                               'NEXUS-136/train136.py',
                               'NEXUS-126/frontier126.py',
                               'NEXUS-128/relational128.py',
                               'nexus039_frontier_core.py')
                           if (ROOT / relative).is_file()}))
        inventory = build_inventory147a(ROOT, args.fit_dir)
        write(args.out / 'inventory.json', inventory)
        with (args.out / 'INVENTORY_STEP_A.md').open('x', encoding='utf-8') as stream:
            stream.write(inventory_markdown(inventory))
        emit('STEP_A', components=inventory.get('component_count'),
             all_components_present=inventory.get('all_components_present'),
             all_markers_ok=inventory.get('all_markers_ok'),
             all_checkpoints_unchanged=inventory.get(
                 'all_checkpoints_unchanged'))
        probes = probes147b.build_probes()
        release, core, base, lexical, family, head = setup(args.device)
        model, info = _runner._load_direct_frozen(core, args.fit_dir)
        emit('CHECKPOINT', checkpoint=info)
        selector = _runner.FrontierEvidenceSelector(
            device=args.device, checkpoints=args.checkpoints,
            seed=args.hrl_seed)
        config = selector.config()
        relational = _runner.LocalRelationalSelector(selector)
        emit('HRL_CONFIG', **config)
        select_objective = _runner.select_objective
        native_evaluate = _runner._native_evaluate
        run_hrl_loop_stage = _runner.run_hrl_loop_stage
        make_category_entry = _runner.make_category_entry
        evaluate_attr_item_queries = _runner.evaluate_attr_item_queries
        supported_operations = planning.native_supported_operations()

        calls_before = selector.engine.calls
        planner_calls_total = 0
        fixture_results = []
        fixture_plans = {}
        store = dict(fixtures={}, probes={})
        ledger = dict(fixtures={}, probes={})
        plans = dict(fixtures={}, probes={})
        for fixture in probes['integrity_fixtures']:
            audit = integrity.audit_evidence(fixture['records'])
            actual_states = integrity.states_only(audit)
            checks = dict(
                states_match=bool(
                    actual_states == fixture['expected_states']),
                missing_match=bool(
                    audit['missing_ids'] == fixture['expected_missing']),
                contradictions_match=bool(
                    len(audit['contradictions'])
                    == fixture['expected_contradictions']),
            )
            row = dict(
                id=fixture['id'],
                expected_states=fixture['expected_states'],
                actual_states=actual_states,
                missing_count=len(audit['missing_ids']),
                contradiction_count=len(audit['contradictions']),
                checks=checks)
            fixture_results.append(row)
            store['fixtures'][fixture['id']] = dict(
                records=fixture['records'], withdrawn=[])
            ledger['fixtures'][fixture['id']] = audit
            fixture_plans[fixture['id']] = dict(
                checks=checks, states=actual_states,
                missing_ids=audit['missing_ids'],
                contradictions=len(audit['contradictions']))
            emit('INTEGRITY_FIXTURE', id=fixture['id'],
                 states=actual_states, checks=checks)

        probe_results = []
        for probe in probes['missing_world_fact']:
            outcome = harness147b.run_missing_world_probe(
                probe, model, core, selector, select_objective,
                native_evaluate)
            planner_calls_total += int(outcome.get('planner_calls', 0))
            probe_results.append(outcome)
            store['probes'][outcome['id']] = outcome['evidence_store']
            ledger['probes'][outcome['id']] = outcome['ledger']
            plans['probes'][outcome['id']] = dict(
                plan=outcome['plan'], checks=outcome['checks'],
                selection=outcome['selection'])
            emit('PROBE', id=outcome['id'], family=outcome['family'],
                 checks=outcome['checks'], plan=outcome['plan'])
        for probe in probes['ambiguity_resolution']:
            outcome = harness147b.run_ambiguity_probe(
                probe, model, core, selector, relational, select_objective,
                native_evaluate, run_hrl_loop_stage, make_category_entry,
                evaluate_attr_item_queries)
            planner_calls_total += int(outcome.get('planner_calls', 0))
            probe_results.append(outcome)
            store['probes'][outcome['id']] = outcome['evidence_store']
            ledger['probes'][outcome['id']] = outcome['ledger']
            plans['probes'][outcome['id']] = dict(
                plan=outcome['plan'], checks=outcome['checks'],
                selection=outcome['selection'])
            emit('PROBE', id=outcome['id'], family=outcome['family'],
                 checks=outcome['checks'], plan=outcome['plan'])
        for probe in probes['unsupported_unknown']:
            if 'required_operation' in probe:
                outcome = harness147b.run_unsupported_operation_probe(
                    probe, selector, supported_operations)
            else:
                outcome = harness147b.run_unknown_category_probe(
                    probe, model, core, selector, relational,
                    select_objective, native_evaluate, run_hrl_loop_stage)
            planner_calls_total += int(outcome.get('planner_calls', 0))
            probe_results.append(outcome)
            store['probes'][outcome['id']] = outcome['evidence_store']
            ledger['probes'][outcome['id']] = outcome['ledger']
            plans['probes'][outcome['id']] = dict(
                plan=outcome['plan'], checks=outcome['checks'],
                selection=outcome['selection'])
            emit('PROBE', id=outcome['id'], family=outcome['family'],
                 checks=outcome['checks'], plan=outcome['plan'])
        for probe in probes['contradiction_resolution']:
            outcome = harness147b.run_contradiction_probe(
                probe, model, core, selector, select_objective,
                native_evaluate)
            planner_calls_total += int(outcome.get('planner_calls', 0))
            probe_results.append(outcome)
            store['probes'][outcome['id']] = outcome['evidence_store']
            ledger['probes'][outcome['id']] = outcome['ledger']
            plans['probes'][outcome['id']] = dict(
                plan=outcome['plan'], checks=outcome['checks'],
                selection=outcome['selection'])
            emit('PROBE', id=outcome['id'], family=outcome['family'],
                 checks=outcome['checks'], plan=outcome['plan'])

        write(args.out / 'evidence-store.json', store)
        write(args.out / 'ledger.json', ledger)
        write(args.out / 'plans.json', plans)
        digest = dict(
            version=VERSION,
            files={name: sha(args.out / name) for name in WARM_FILES})
        write(args.out / 'state-digest.json', digest)

        cold = args.out / 'cold-reload'
        command = [
            sys.executable, '-u', '-B', str(HERE / 'run.py'),
            '--mode', 'reload-eval', '--folder', str(args.out.resolve()),
            '--out', str(cold), '--child',
        ]
        proc = subprocess.run(command, cwd=ROOT, check=False)
        cold_summary = {}
        if (cold / 'summary.json').is_file():
            cold_summary = _load_json(cold / 'summary.json')
        if proc.returncode:
            raise RuntimeError(f'Cold reload evaluation failed: {cold}')

        access_emit = lambda event, payload: emit(
            'ARCHITECTURAL_GATE', gate_event=event,
            gate_id=payload.get('id'), passed=payload.get('passed'))
        tests = release.run_architecture(
            core, base, lexical, family, access_emit, head)
        write(args.out / 'native-access.json', dict(tests=tests))
        native_access_pass = bool(
            len(tests) == 11 and all(test.get('passed') for test in tests))
        retained = release.old.retention(core, args.out)
        retention = {key: list(value) for key, value in retained.items()}
        expected_retention = dict(
            inventory=[48, 48], relation=[32, 32], conversation=[28, 28],
            math=[5, 5], transformations=[43, 43])
        retention_match = retention == expected_retention
        checkpoints = _runner._checkpoints_integrity(args.fit_dir)
        checkpoint_integrity = all(
            item['unchanged'] for item in checkpoints.values())
        checkpoint_unchanged = bool(
            info['integrity'] and sha(Path(info['path'])) == info['sha256'])
        historical_unchanged = bool(core.unchanged())
        hrl_calls_total = int(selector.engine.calls - calls_before)

        def family_checks(name):
            rows = [row for row in probe_results if row['family'] == name]
            return bool(rows) and all(
                all((row.get('checks') or {}).values()) for row in rows)

        unsupported_rows = [row for row in probe_results
                            if row['family'] == 'unsupported_unknown']
        unsupported_no_answer = bool(unsupported_rows) and all(
            (row['plan'] or {}).get('after_result') is None
            for row in unsupported_rows)
        fixture_checks = all(
            all((row['checks'] or {}).values()) for row in fixture_results)
        observed_states = {
            state for row in fixture_results
            for state in (row.get('actual_states') or {}).values()}
        all_four_states = observed_states == {
            'VERIFIED', 'UNVERIFIED', 'MISSING', 'INVALID'}
        persisted_no_expected = not (
            _forbidden_keys(store) + _forbidden_keys(ledger)
            + _forbidden_keys(plans))
        gates = dict(
            all_components_present=inventory.get('all_components_present'),
            all_interface_markers=inventory.get('all_markers_ok'),
            checkpoint_integrity=bool(
                checkpoint_integrity and checkpoint_unchanged),
            historical_core_unchanged=historical_unchanged,
            native_access_regressions=native_access_pass,
            native_retention=retention_match,
            hrl_frontier_frozen=bool(
                config.get('frozen') is True
                and config.get('new_parameters') == 0
                and config.get('weight_updates') == 0),
            hrl_calls_positive=bool(hrl_calls_total > 0),
            missing_world_fact_checks=family_checks(
                'missing_world_fact'),
            ambiguity_resolution_checks=family_checks(
                'ambiguity_resolution'),
            unsupported_unknown_checks=family_checks(
                'unsupported_unknown'),
            unsupported_no_answer=unsupported_no_answer,
            contradiction_resolution_checks=family_checks(
                'contradiction_resolution'),
            integrity_fixture_checks=fixture_checks,
            integrity_all_four_states=all_four_states,
            cold_reload_matches=bool(cold_summary.get('audit_matches')),
            cold_reload_fresh_process=bool(
                cold_summary.get('pid') not in (None, os.getpid())),
            persisted_state_no_expected_labels=persisted_no_expected,
        )
        all_pass = all(gates.values())
        provenance_ok = bool(
            inventory.get('all_components_present')
            and inventory.get('all_markers_ok')
            and inventory.get('all_checkpoints_unchanged')
            and checkpoint_integrity and checkpoint_unchanged
            and historical_unchanged)
        attribution = dict(
            evidence_need_derivation=(
                'derived from public native issue/state: missing_world_knowledge '
                'objective, partial category outcome, native operation schema, '
                'category_unknown outcome, integrity conflict; no evaluator '
                'expected labels in runtime derivation'),
            hrl_selection=(
                'candidate evidence needs -> structural candidate->goal edges -> '
                'frozen HRL Frontier reachability; unique maximum selects; ties/'
                'none -> no selection; graph construction remains external '
                'harness; no superiority claim'),
            integrity_ledger=(
                'separate audit layer: VERIFIED/UNVERIFIED/MISSING/INVALID; hash, '
                'source, content-claim, missing/circular reference, contradiction, '
                'withdrawal; hash integrity is not truth; external verification '
                'kept separate'),
            aggregate_probe=(
                'structured required_operation aggregate_total absent from native '
                'schema -> honest UNKNOWN + missing_native_operation need; no '
                'hardcoded arithmetic; natural-language grounding/new native '
                'operation belong to proposed B2'),
            cellboundary=(
                'principle-level inspiration only (evidence planning + integrity '
                'beyond hash), no code copied/dependency, MIT/revision c5b0a640 '
                'noted for future adaptation'),
            no_training='no training; frozen historical core/checkpoint/model',
            planner_calls_total=planner_calls_total,
            frontier_calls_total=hrl_calls_total,
        )
        result.update(
            status='DIAGNOSTIC' if all_pass else 'PARTIAL_OR_FAILED',
            capability_result='PASS' if all_pass else 'PARTIAL',
            provenance_status='VERIFIED' if provenance_ok else 'UNKNOWN',
            inventory=dict(
                component_count=inventory.get('component_count'),
                all_components_present=inventory.get('all_components_present'),
                all_markers_ok=inventory.get('all_markers_ok'),
                all_checkpoints_unchanged=inventory.get(
                    'all_checkpoints_unchanged')),
            checkpoint=info,
            checkpoint_unchanged=checkpoint_unchanged,
            historical_unchanged=historical_unchanged,
            checkpoints=checkpoints,
            hrl_config=config,
            hrl_calls_total=hrl_calls_total,
            planner_calls_total=planner_calls_total,
            fixture_results=fixture_results,
            probe_results=[_public_probe(row) for row in probe_results],
            cold_reload=dict(
                pid=cold_summary.get('pid'),
                audit_matches=cold_summary.get('audit_matches'),
                mismatches=cold_summary.get('mismatches'),
                checked_fixtures=cold_summary.get('checked_fixtures'),
                checked_probes=cold_summary.get('checked_probes')),
            attribution=attribution,
            native_access_total=len(tests),
            native_access_passed=sum(1 for test in tests
                                     if test.get('passed')),
            native_access_failed=[test.get('id') for test in tests
                                  if not test.get('passed')],
            retention=retention,
            retention_match=retention_match,
            gates=gates,
            note=('NEXUS-147B-1 phase-1 evidence planning + integrity ledger '
                  'diagnostic; no training; no LLM; no internet; promotion NONE.'))
        emit('EVALUATED', gates=gates,
             capability_result=result['capability_result'],
             provenance_status=result['provenance_status'])
    except Exception:
        result.update(status='FAIL', capability_result='FAIL',
                      provenance_status='UNKNOWN',
                      error=traceback.format_exc())
        emit('ERROR', detail=result['error'])
    result['seconds'] = time.monotonic() - start
    write(args.out / 'summary.json', result)
    report(args.out, result)
    emit('DONE', status=result['status'], folder=str(args.out))
    if not args.child:
        archive(args.out)
    return int('error' in result)


if __name__ == '__main__':
    raise SystemExit(main())
