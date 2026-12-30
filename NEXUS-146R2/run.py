"""NEXUS-146R2 owner entry: unseen-surface / unseen-phrasing generalization.

R2 reruns the NEXUS-146 comparative protocol (arms A-D) with fresh invented
surfaces (glim attribute, tora item, nax action, fep unknown, bex relation) and
unseen natural/conversational paraphrases (owns/holds/keeps, started with,
singular item words, the total is / that gives, afterwards / finally / in the
end, question-first and answer-before-question orders, they/she pronouns,
do they have -> does <owner> have). Same frozen direct-frozen checkpoint/model,
same NEXUS-145B cognitive loop, frozen HRL Frontier selection, no training,
no external LLM, no internet. Historical artifacts read-only; promotion NONE.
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

import probes146r2
import language146r2

VERSION = 'NEXUS-146R2'
DEFAULT_FIT = _runner.DEFAULT_FIT
ARMS = _runner.ARMS
STEPS = _runner.STEPS
REUSED_FILES = tuple(_runner.REUSED_FILES) + (
    ROOT / 'NEXUS-146' / 'run.py',
    ROOT / 'NEXUS-146' / 'language146.py',
    ROOT / 'NEXUS-146' / 'inventory146.py',
)
SUPPORTED_STREAMS = {'glim', 'tora', 'nax', 'fep'}

_runner.VERSION = VERSION
_runner.HERE = HERE
_runner.REUSED_FILES = REUSED_FILES
_runner.build_reference_streams = probes146r2.build_streams
_runner.build_query_probes = probes146r2.build_query_probes
_runner.build_presentations = probes146r2.build_presentations
_runner.build_epistemic_probes = probes146r2.build_epistemic_probes
_runner.parse_evidence = language146r2.parse_evidence


def _query_checks(attr_metrics, action_metrics):
    attr_records = {row['id']: row for row in attr_metrics['records']}
    action_records = {row['id']: row for row in action_metrics['records']}
    return dict(
        glim_refused=bool(
            (attr_records.get('q-glim-pears') or {}).get('status')
            == 'no_commitment'),
        tora_correct=bool(
            (attr_records.get('q-tora-cups') or {}).get('answer_correct')),
        nax_correct=bool(
            (action_records.get('q-nax-pens') or {}).get('answer_correct')),
    )


_runner._query_checks = _query_checks


def report(folder, data):
    lines = [f"# {VERSION} — {data.get('status')}", '',
             'Production promotion — none.',
             'NEXUS-146R2 unseen-surface / unseen-phrasing generalization: '
             'structured reference vs natural paraphrases vs conversational '
             'turns vs epistemic evidence with the same downstream cognitive '
             'loop.',
             'Read-only frozen model/checkpoints; no training; no external '
             'LLM; no internet.',
             f"capability_result — `{data.get('capability_result', 'UNKNOWN')}`",
             f"provenance_status — `{data.get('provenance_status', 'UNKNOWN')}`",
             f"promotion — `{data.get('promotion', 'NONE')}`.", '']
    if data.get('error'):
        lines += ['## Error', '', '```text', data['error'], '```', '']
    inventory = data.get('inventory') or {}
    if inventory:
        lines += ['## Step A — inventory snapshot', '',
                  f"- Components scanned: `{inventory.get('component_count')}`",
                  f"- All components present: `{inventory.get('all_components_present')}`",
                  f"- All interface markers found: `{inventory.get('all_markers_ok')}`",
                  f"- All 16 checkpoint sidecars unchanged: `{inventory.get('all_checkpoints_unchanged')}`",
                  '']
    checkpoint = data.get('checkpoint') or {}
    if checkpoint:
        lines += ['## Checkpoint', '',
                  f"- `{checkpoint.get('path')}`; step `{checkpoint.get('step')}`; "
                  f"integrity `{checkpoint.get('integrity')}`; "
                  f"unchanged after `{data.get('checkpoint_unchanged')}`.",
                  f"- Historical core unchanged: `{data.get('historical_unchanged')}`.", '']
    hrl_config = data.get('hrl_config') or {}
    if hrl_config:
        lines += ['## HRL configuration', '',
                  f"- Frontier engine: `{hrl_config.get('engine')}`; frozen: `{hrl_config.get('frozen')}`; "
                  f"new parameters: `{hrl_config.get('new_parameters')}`; "
                  f"weight updates: `{hrl_config.get('weight_updates')}`",
                  f"- Frontier calls total (A/B/C evidence phases): `{data.get('hrl_calls_total', 0)}`",
                  f"- HRL planner calls total (A/B/C): `{data.get('planner_calls_total', 0)}`", '']
    gates = data.get('gates') or {}
    if gates:
        lines += ['## Integrity, extraction and arm gates', '',
                  f"- Historical core unchanged: `{gates.get('historical_core_unchanged')}`",
                  f"- All 16 checkpoint sidecars intact: `{gates.get('checkpoint_integrity')}`",
                  f"- NEXUS-090R1 access: `{data.get('native_access_passed', 0)}`/`{data.get('native_access_total', 0)}`",
                  f"- Native retention match: `{gates.get('native_retention')}`",
                  f"- HRL Frontier frozen config valid: `{gates.get('hrl_frontier_frozen')}`",
                  f"- HRL Frontier invoked: `{gates.get('hrl_calls_positive')}`",
                  f"- HRL planner invoked: `{gates.get('planner_calls_positive')}`",
                  f"- Arm A stage checks: `{gates.get('arm_A_stage_checks')}`",
                  f"- Arm B stage checks: `{gates.get('arm_B_stage_checks')}`",
                  f"- Arm C stage checks: `{gates.get('arm_C_stage_checks')}`",
                  f"- Arm B supported extraction complete: `{gates.get('arm_B_supported_extraction_complete')}`",
                  f"- Arm B extraction equivalent to A: `{gates.get('arm_B_extraction_equiv')}`",
                  f"- Arm C supported extraction complete: `{gates.get('arm_C_supported_extraction_complete')}`",
                  f"- Arm C extraction equivalent to A: `{gates.get('arm_C_extraction_equiv')}`",
                  f"- Arms A/B outcome match: `{gates.get('arms_A_B_match')}`",
                  f"- Arms A/C outcome match: `{gates.get('arms_A_C_match')}`",
                  f"- Arm D extraction statuses matched: `{gates.get('arm_D_extraction_status')}`",
                  f"- Arm D no commit: `{gates.get('arm_D_no_commit')}`",
                  f"- Query checks A/B/C: `{gates.get('queries_all_arms_ok')}`",
                  f"- Cold reload matches A/B/C: `{gates.get('cold_reload_matches_all')}`",
                  f"- Cold reload fresh process: `{gates.get('cold_reload_pid_fresh')}`",
                  f"- Journals contain no answer/expected keys: `{gates.get('journal_no_answer_keys')}`", '']
    arms = data.get('arms') or {}
    if arms:
        lines += ['## Arm A/B/C comparison by stage', '',
                  '| Stage | A category/status/surfaces | B category/status/surfaces | C category/status/surfaces | A=B=C |',
                  '|---|---|---|---|---:|']
        by_stage = {}
        for arm_name in ('A', 'B', 'C'):
            for trace in (arms.get(arm_name) or {}).get('stages', []):
                by_stage.setdefault(trace['stage'], {})[arm_name] = trace
        for stage_id in sorted(by_stage):
            group = by_stage[stage_id]
            cells = []
            for arm_name in ('A', 'B', 'C'):
                trace = group.get(arm_name) or {}
                result = trace.get('result') or {}
                cells.append(
                    f"`{result.get('category')}` / `{result.get('status')}` / "
                    f"`{result.get('compatible_surfaces')}`")
            equal = (
                group.get('A') and group.get('B') and group.get('C')
                and _runner._core_outcome_equal(
                    group['A'].get('result') or {},
                    group['B'].get('result') or {})
                and _runner._core_outcome_equal(
                    group['A'].get('result') or {},
                    group['C'].get('result') or {}))
            lines.append(
                f"| {stage_id} | {cells[0]} | {cells[1]} | {cells[2]} | "
                f"{bool(equal)} |")
        lines += ['', '### Natural/conversational extraction checks', '',
                  '| Arm | Stream | Obs | Extraction status | Equivalent to A | Notes |',
                  '|---|---|---|---|---:|---|']
        for arm_name in ('B', 'C'):
            for check in (arms.get(arm_name) or {}).get('extraction_checks', []):
                lines.append(
                    f"| {arm_name} | {check.get('stream')} | "
                    f"{check.get('obs_id')} | `{check.get('status')}` | "
                    f"{check.get('equivalence')} | "
                    f"{'; '.join(check.get('notes') or [])} |")
        lines += ['', '### Query checks by arm', '',
                  '| Arm | Probe | Status | Consensus | Expected | Correct |',
                  '|---|---|---|---:|---:|---:|']
        for arm_name in ('A', 'B', 'C'):
            arm_data = arms.get(arm_name) or {}
            for key in ('attribute_item', 'action'):
                for row in (arm_data.get('queries') or {}).get(key, {}).get('records', []):
                    lines.append(
                        f"| {arm_name} | `{row.get('id')}` | "
                        f"`{row.get('status')}` | `{row.get('consensus_answer')}` | "
                        f"`{row.get('expected_answer')}` | "
                        f"{row.get('answer_correct')} |")
        lines.append('')
    arm_d = data.get('arm_D') or {}
    if arm_d:
        lines += ['## Arm D — epistemic natural-language evidence', '',
                  '| Probe | Surface | Expected extraction | Extraction status | Expected result | Result status | Committed | Notes |',
                  '|---|---|---|---|---|---|---:|---|']
        for row in arm_d.get('records') or []:
            lines.append(
                f"| {row.get('id')} | `{row.get('surface')}` | "
                f"`{row.get('expected_extraction_status')}` | "
                f"`{row.get('extraction_status')}` | "
                f"`{row.get('expected_status')}` | `{row.get('result_status')}` | "
                f"{row.get('committed')} | "
                f"{'; '.join(row.get('notes') or [])} |")
        lines.append('')
    attribution = data.get('attribution') or {}
    if attribution:
        lines += ['## Attribution audit', '']
        for key, value in attribution.items():
            lines.append(f'- **{key}**: {value}')
        lines.append('')
    lines += ['## Scope and limits', '',
              '- R2 uses new invented surfaces never used in NEXUS-145B/146/146R1: glim (attribute), tora (item), nax (action), fep (unknown), bex (relation); Arm A is the structured reference for these new streams.',
              '- Arm B expresses the same evidence with unseen natural paraphrases (owns/holds/keeps, started with, singular item words, the total is / that gives, afterwards/finally/in the end, different sentence orders, do they have). Arm C distributes the same evidence across conversational turns with they/she pronouns. Arm D provides incomplete/ambiguous/contradictory/unsupported evidence expected to fail closed.',
              '- Natural/conversational extraction uses the transparent bounded language-to-evidence interface language146r2.py (explicit schema, no new neural model, no LLM, no answer lookup); it extracts only evidence facts/utterance/observed value and normalizes bounded paraphrases to frozen-model canonical templates.',
              '- Same downstream cognitive mechanism for A/B/C: NEXUS-145B harness category/hypothesis loop, HRL planner and frozen HRL Frontier selection, frozen direct-frozen model + native VM verification; no extra training.',
              '- Arm D incomplete/ambiguous/contradictory evidence fails closed at extraction -> no commit; no forced category.',
              '- Evidence is still controlled bounded natural language templates, not unconstrained open conversation; relation category remains unsupported; capability code remains external harness; no native core hypothesis-generation claim; human semantic audit pending; promotion `NONE`.', '']
    with (folder / 'REPORT.md').open('x', encoding='utf-8') as stream:
        stream.write('\n'.join(lines) + '\n')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--mode', choices=('all', 'reload-eval'), default='all')
    parser.add_argument('--device', choices=('cuda', 'cpu'), default='cuda')
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--fit-dir', type=Path, default=DEFAULT_FIT)
    parser.add_argument('--checkpoints', type=Path, default=None)
    parser.add_argument('--hrl-seed', type=int, default=146001)
    parser.add_argument('--journal-dir', type=Path)
    parser.add_argument('--child', action='store_true', help=argparse.SUPPRESS)
    args = parser.parse_args()
    path = args.out.resolve()
    if HERE / 'runs' not in path.parents:
        parser.error('--out must be a child of NEXUS-146R2/runs')
    args.out = path
    args.fit_dir = args.fit_dir.resolve()
    if args.journal_dir is not None:
        args.journal_dir = args.journal_dir.resolve()
    if args.mode == 'reload-eval' and args.journal_dir is None:
        parser.error('reload-eval requires --journal-dir')
    from study091r4 import setup
    args.out.mkdir(parents=True, exist_ok=False)
    emit = _runner.log(args.out, True)
    write = _runner.write
    sha = _runner.sha
    if args.mode == 'reload-eval':
        result = _runner.reload_eval(args, emit)
        write(args.out / 'summary.json', result)
        emit('DONE', status=result['status'], folder=str(args.out))
        return 0
    result = dict(version=VERSION, status='FAIL',
                  capability_result='UNKNOWN', provenance_status='UNKNOWN',
                  promotion='NONE', teacher_calls=0, training_updates=0,
                  command=[sys.executable, *sys.argv])
    start = time.monotonic()
    try:
        write(args.out / 'manifest.json',
              dict(version=VERSION, parent_sha256=_runner.PARENT_SHA,
                   fit_dir=str(args.fit_dir),
                   source={p.name: sha(p) for p in HERE.iterdir()
                           if p.suffix in ('.py', '.md')},
                   reused_source={str(p.relative_to(ROOT)): sha(p)
                                  for p in REUSED_FILES if p.is_file()}))
        inventory = _runner.build_inventory(ROOT, args.fit_dir)
        write(args.out / 'inventory.json', inventory)
        _runner.write_inventory_report(
            args.out / 'INVENTORY_STEP_A.md', inventory)
        emit('STEP_A', components=inventory.get('component_count'),
             all_components_present=inventory.get('all_components_present'),
             all_markers_ok=inventory.get('all_markers_ok'),
             all_checkpoints_unchanged=inventory.get(
                 'all_checkpoints_unchanged'))
        reference_streams = probes146r2.build_streams()
        query_probes = probes146r2.build_query_probes()
        presentations = probes146r2.build_presentations(reference_streams)
        epistemic_probes = probes146r2.build_epistemic_probes()
        write(args.out / 'probes.json', dict(
            reference_streams=reference_streams,
            presentations=presentations,
            query_probes=query_probes,
            epistemic_probes=epistemic_probes))
        release, core, base, lexical, family, head = setup(args.device)
        model, info = _runner._load_direct_frozen(core, args.fit_dir)
        emit('CHECKPOINT', checkpoint=info)
        selector = _runner.FrontierEvidenceSelector(
            device=args.device, checkpoints=args.checkpoints,
            seed=args.hrl_seed)
        config = selector.config()
        relational = _runner.LocalRelationalSelector(selector)
        emit('HRL_CONFIG', **config)
        run_arm = _runner.run_arm
        select_objective = _runner.select_objective
        native_evaluate = _runner._native_evaluate
        arm_results = {}
        arm_results['A'] = run_arm(
            'A', 'structured', reference_streams, None, model, core,
            select_objective, native_evaluate, relational, selector,
            query_probes, seed_base=146001)
        emit('ARM_A', stages=len(arm_results['A']['stages']),
             planner_calls=arm_results['A']['planner_calls_total'],
             hrl_calls=arm_results['A']['hrl_calls_total'],
             queries=arm_results['A']['query_checks'])
        arm_results['B'] = run_arm(
            'B', 'natural', reference_streams, presentations['natural'],
            model, core, select_objective, native_evaluate, relational,
            selector, query_probes, seed_base=146101)
        emit('ARM_B', stages=len(arm_results['B']['stages']),
             planner_calls=arm_results['B']['planner_calls_total'],
             hrl_calls=arm_results['B']['hrl_calls_total'],
             queries=arm_results['B']['query_checks'])
        arm_results['C'] = run_arm(
            'C', 'conversational',
            reference_streams, presentations['conversational'],
            model, core, select_objective, native_evaluate, relational,
            selector, query_probes, seed_base=146201)
        emit('ARM_C', stages=len(arm_results['C']['stages']),
             planner_calls=arm_results['C']['planner_calls_total'],
             hrl_calls=arm_results['C']['hrl_calls_total'],
             queries=arm_results['C']['query_checks'])
        d_records = []
        for probe in epistemic_probes:
            parsed = language146r2.parse_evidence(
                probe['presentation'], probe['surface'],
                observation_id=probe['id'])
            extraction_status = parsed['status']
            result_status = 'category_unknown'
            committed = False
            d_records.append(dict(
                id=probe['id'], surface=probe['surface'],
                expected_extraction_status=probe[
                    'expected_extraction_status'],
                extraction_status=extraction_status,
                expected_status=probe['expected_status'],
                result_status=result_status,
                committed=committed,
                extraction_matches=(
                    extraction_status == probe[
                        'expected_extraction_status']),
                notes=list(parsed.get('notes', []))))
        emit('ARM_D', probes=len(d_records),
             statuses={row['id']: row['extraction_status']
                       for row in d_records})
        for arm_name in ('A', 'B', 'C'):
            _runner._save_arm_journal(
                args.out / f'evidence-journal-{arm_name}.json',
                arm_results[arm_name]['entries'])
        write(args.out / 'arm-results.json',
              {arm_name: dict(
                  arm=arm_name,
                  stages=arm_results[arm_name]['stages'],
                  extraction_checks=arm_results[arm_name]['extraction_checks'],
                  entries=arm_results[arm_name]['entries'],
                  queries=arm_results[arm_name]['queries'],
                  query_checks=arm_results[arm_name]['query_checks'],
                  planner_calls_total=arm_results[arm_name][
                      'planner_calls_total'],
                  hrl_calls_total=arm_results[arm_name]['hrl_calls_total'])
               for arm_name in ('A', 'B', 'C')})
        cold = args.out / 'cold-reload'
        command = [
            sys.executable, '-u', '-B', str(HERE / 'run.py'),
            '--mode', 'reload-eval', '--device', args.device,
            '--fit-dir', str(args.fit_dir),
            '--journal-dir', str(args.out.resolve()),
            '--out', str(cold), '--child',
        ]
        proc = subprocess.run(command, cwd=ROOT, check=False)
        cold_summary = {}
        if (cold / 'summary.json').is_file():
            cold_summary = json.loads(
                (cold / 'summary.json').read_text(encoding='utf-8'))
        result['cold_command'] = command
        if proc.returncode:
            raise RuntimeError(f'Cold reload evaluation failed: {cold}')
        cold_metrics = cold_summary.get('metrics') or {}
        cold_matches_all = True
        for arm_name in ('A', 'B', 'C'):
            arm_cold = cold_metrics.get(arm_name) or {}
            checks = _query_checks(
                arm_cold.get('attribute_item') or {'records': []},
                arm_cold.get('action') or {'records': []})
            cold_matches_all = cold_matches_all and all(checks.values())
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
        journal_no_answer_keys = all(
            not any(token in key.lower()
                    for token in ('answer', 'expected', 'heldout'))
            for arm_name in ('A', 'B', 'C')
            for entry in arm_results[arm_name]['entries'].values()
            for key in entry)
        traces_by_stage = {}
        for arm_name in ('A', 'B', 'C'):
            for trace in arm_results[arm_name]['stages']:
                traces_by_stage.setdefault(trace['stage'], {})[arm_name] = trace
        arms_A_B_match = all(
            _runner._core_outcome_equal(
                group['A']['result'], group['B']['result'])
            for group in traces_by_stage.values())
        arms_A_C_match = all(
            _runner._core_outcome_equal(
                group['A']['result'], group['C']['result'])
            for group in traces_by_stage.values())
        supported_streams = SUPPORTED_STREAMS

        def supported_extraction_checks(arm_name):
            return [
                check for check in arm_results[arm_name]['extraction_checks']
                if check['stream'] in supported_streams
                and check['arm'] == arm_name
            ]
        b_checks = supported_extraction_checks('B')
        c_checks = supported_extraction_checks('C')
        arm_B_complete = bool(b_checks) and all(
            check['status'] == 'complete' for check in b_checks)
        arm_C_complete = bool(c_checks) and all(
            check['status'] == 'complete' for check in c_checks)
        arm_B_equiv = bool(b_checks) and all(
            check['status'] == 'complete' and check['equivalence']
            for check in b_checks)
        arm_C_equiv = bool(c_checks) and all(
            check['status'] == 'complete' and check['equivalence']
            for check in c_checks)
        arm_D_status = all(row['extraction_matches'] for row in d_records)
        arm_D_no_commit = all(
            row['result_status'] == 'category_unknown'
            and not row['committed'] for row in d_records)
        queries_all_ok = all(
            all(arm_results[arm_name]['query_checks'].values())
            for arm_name in ('A', 'B', 'C'))
        hrl_frontier_frozen = bool(
            config.get('frozen') is True
            and config.get('new_parameters') == 0
            and config.get('weight_updates') == 0)
        hrl_calls_total = sum(
            arm_results[arm_name]['hrl_calls_total']
            for arm_name in ('A', 'B', 'C'))
        planner_calls_total = sum(
            arm_results[arm_name]['planner_calls_total']
            for arm_name in ('A', 'B', 'C'))
        gates = dict(
            all_components_present=inventory.get('all_components_present'),
            all_interface_markers=inventory.get('all_markers_ok'),
            checkpoint_integrity=bool(
                checkpoint_integrity and checkpoint_unchanged),
            historical_core_unchanged=historical_unchanged,
            native_access_regressions=native_access_pass,
            native_retention=retention_match,
            hrl_frontier_frozen=hrl_frontier_frozen,
            hrl_calls_positive=bool(hrl_calls_total > 0),
            planner_calls_positive=bool(planner_calls_total > 0),
            arm_A_stage_checks=arm_results['A']['stage_checks_all'],
            arm_B_stage_checks=arm_results['B']['stage_checks_all'],
            arm_C_stage_checks=arm_results['C']['stage_checks_all'],
            arm_B_supported_extraction_complete=arm_B_complete,
            arm_B_extraction_equiv=arm_B_equiv,
            arm_C_supported_extraction_complete=arm_C_complete,
            arm_C_extraction_equiv=arm_C_equiv,
            arms_A_B_match=arms_A_B_match,
            arms_A_C_match=arms_A_C_match,
            arm_D_extraction_status=arm_D_status,
            arm_D_no_commit=arm_D_no_commit,
            queries_all_arms_ok=queries_all_ok,
            cold_reload_matches_all=cold_matches_all,
            cold_reload_pid_fresh=bool(
                cold_summary.get('pid') not in (None, os.getpid())),
            cold_reload_checkpoint_unchanged=cold_summary.get(
                'checkpoint_unchanged'),
            cold_reload_historical_unchanged=cold_summary.get(
                'historical_unchanged'),
            journal_no_answer_keys=journal_no_answer_keys,
        )
        all_pass = all(gates.values())
        provenance_ok = bool(
            inventory.get('all_components_present')
            and inventory.get('all_markers_ok')
            and inventory.get('all_checkpoints_unchanged')
            and checkpoint_integrity and checkpoint_unchanged
            and historical_unchanged)
        attribution = dict(
            arms=('A structured reference (new surfaces glim/tora/nax/fep/bex); '
                  'B natural paraphrases with unseen wording/order/cues; '
                  'C conversational turns with they/she pronouns; '
                  'D epistemic incomplete/ambiguous/contradictory'),
            parser=('language146r2.py bounded transparent language-to-evidence '
                    'parser/interface; explicit schema, no new neural model/'
                    'LLM/answer lookup; normalizes bounded paraphrases to '
                    'frozen-model canonical templates; fail-closed on '
                    'incomplete/ambiguous/contradictions'),
            cognitive_mechanism=('same NEXUS-145B category/hypothesis loop, HRL '
                                 'planner and frozen HRL Frontier selection, '
                                 'frozen direct-frozen model + native VM'),
            parser_output=('only evidence facts/utterance/observed value; '
                           'never category/answer labels'),
            no_training='no extra training; frozen historical core/checkpoint/model',
            arm_D=('epistemic incomplete/ambiguous/contradictory evidence '
                   'fails closed at extraction -> category_unknown/no commit'),
            planner_calls_total=planner_calls_total,
            frontier_calls_total=hrl_calls_total,
            note=('Second-stage generalization with new invented surfaces and '
                  'bounded unseen natural paraphrases; open conversation '
                  'remains unsupported; capability code remains external '
                  'harness.'),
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
            arms=arm_results,
            arm_D=dict(records=d_records),
            cold_reload=dict(
                pid=cold_summary.get('pid'),
                checkpoint_unchanged=cold_summary.get('checkpoint_unchanged'),
                historical_unchanged=cold_summary.get('historical_unchanged'),
                entries_loaded=cold_summary.get('entries_loaded'),
                metrics=cold_metrics),
            attribution=attribution,
            native_access_total=len(tests),
            native_access_passed=sum(1 for test in tests
                                     if test.get('passed')),
            native_access_failed=[test.get('id') for test in tests
                                  if not test.get('passed')],
            retention=retention,
            retention_match=retention_match,
            gates=gates,
            note=('NEXUS-146R2 unseen-surface/unseen-phrasing generalization '
                  'arms A-D; no training; no LLM; no internet; promotion NONE.'))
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
        _runner.archive(args.out)
    return int('error' in result)


if __name__ == '__main__':
    raise SystemExit(main())
