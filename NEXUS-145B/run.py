"""NEXUS-145B owner entry: autonomous semantic-category discovery loop.

Unknown surface -> try categories {attribute,item,action,relation,unknown_concept}
(no role/type field supplied by probes) -> retrieve category knowledge from
public observation worlds / frozen action lexicon -> formulate/verify natively
with frozen direct-frozen model + VM -> frozen HRL contract planner schedules
generate -> retrieve -> verify -> select/reconcile -> frozen HRL Frontier
candidate-local selection groups full-goal candidates by category -> category
resolved / category ambiguous / category unknown + acquire/revise/retract ->
isolated journal -> cold reload.

Relation/unknown categories have no native verifier and remain unsupported /
no-commit. No specialized neural classifier, no training, no external LLM, no
internet; historical artifacts read-only; promotion NONE.
"""

import argparse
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
sys.path[1:1] = [str(ROOT / name) for name in (
    'NEXUS-145B', 'NEXUS-145A', 'NEXUS-144B', 'NEXUS-144A', 'NEXUS-143R1',
    'NEXUS-143', 'NEXUS-142R2', 'NEXUS-142', 'NEXUS-141', 'NEXUS-140',
    'NEXUS-139R1', 'NEXUS-139', 'NEXUS-136R4', 'NEXUS-136R3', 'NEXUS-136R2',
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
    'NEXUS-080-C-R3', '')]
os.environ.setdefault('CUBLAS_WORKSPACE_CONFIG', ':4096:8')

from cognition094 import PARENT_SHA
from corpus091r3 import sha, write
from probes145b import build_streams, build_query_probes
from inventory145b import build_inventory, write_inventory_report
from harness145b import (
    run_hrl_loop_stage, make_category_entry, save_category_journal,
    load_category_journal,
)
from induce143 import evaluate_query_probes as evaluate_attr_item_queries
from induce141 import evaluate_query_probes as evaluate_action_queries
from frontier126 import FrontierEvidenceSelector
from relational128 import LocalRelationalSelector
from train136 import restore, select_objective, _native_evaluate


VERSION = 'NEXUS-145B'
DEFAULT_FIT = ROOT / 'NEXUS-136R4/runs/concept-acquisition-v1'
CHECKPOINT_REL = Path('arms/direct-frozen/step-2048.pt')
ARMS = (
    'concept_first-frozen', 'concept_first-trainable',
    'direct-frozen', 'direct-trainable',
)
STEPS = (256, 512, 1024, 2048)
REUSED_FILES = (
    ROOT / 'NEXUS-145A/inventory145a.py',
    ROOT / 'NEXUS-136R4/model136.py',
    ROOT / 'NEXUS-136R3/model136.py',
    ROOT / 'NEXUS-136R1/corpus136.py',
    ROOT / 'NEXUS-136/train136.py',
    ROOT / 'NEXUS-143/induce143.py',
    ROOT / 'NEXUS-141/induce141.py',
    ROOT / 'NEXUS-128/relational128.py',
    ROOT / 'NEXUS-126/frontier126.py',
    ROOT / 'nexus021r1.py',
    ROOT / 'nexus039_frontier_core.py',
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
        raise FileNotFoundError(f'Direct-frozen checkpoint missing: {path}')
    model, adapter, record = restore(path, core)
    if record.get('hrl_mode') != 'frozen' or record.get('arm') != 'direct-frozen':
        raise ValueError('Expected direct-frozen checkpoint')
    digest = sha(path)
    sidecar = path.with_suffix('.sha256').read_text(encoding='ascii').strip()
    info = dict(path=str(path), sha256=digest, step=record.get('step'),
                arm=record.get('arm'), hrl_mode=record.get('hrl_mode'),
                integrity=digest == sidecar)
    return model, info


def _checkpoints_integrity(fit_dir):
    rows = {}
    for arm in ARMS:
        for step in STEPS:
            path = (fit_dir / 'arms' / arm / f'step-{step:04d}.pt').resolve()
            key = f'{arm}-step-{step}'
            if not path.is_file():
                rows[key] = dict(path=str(path), exists=False, unchanged=False,
                                 sha256=None)
                continue
            digest = sha(path)
            sidecar_path = path.with_suffix('.sha256')
            receipt = (sidecar_path.read_text(encoding='ascii').strip()
                       if sidecar_path.is_file() else None)
            rows[key] = dict(path=str(path), exists=True, sha256=digest,
                             unchanged=bool(receipt is not None
                                            and digest == receipt))
    return rows


def _split_entries(entries):
    attr_item = {key: value for key, value in entries.items()
                 if value.get('role') in ('attribute', 'item')}
    action = {key: value for key, value in entries.items()
              if value.get('role') == 'action'}
    return attr_item, action


def report(folder, data):
    lines = [f"# {VERSION} — {data.get('status')}", '',
             'Production promotion — none.',
             'Autonomous semantic-category discovery loop without harness-supplied role: category hypotheses, retrieval, native verification, HRL planner/selection, progressive revision/retraction and cold reload.',
             'Read-only model/checkpoints; no training; no external LLM; no internet.',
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
                  f"new parameters: `{hrl_config.get('new_parameters')}`; weight updates: `{hrl_config.get('weight_updates')}`",
                  f"- Frontier calls total (evidence phase): `{data.get('hrl_calls_total', 0)}`",
                  f"- HRL contract planner controller calls total: `{data.get('planner_calls_total', 0)}`", '']
    gates = data.get('gates') or {}
    if gates:
        lines += ['## Integrity, category and loop gates', '',
                  f"- Historical core unchanged: `{gates.get('historical_core_unchanged')}`",
                  f"- All 16 checkpoint sidecars intact: `{gates.get('checkpoint_integrity')}`",
                  f"- NEXUS-090R1 access: `{data.get('native_access_passed', 0)}`/`{data.get('native_access_total', 0)}`",
                  f"- Native retention match: `{data.get('retention_match')}`",
                  f"- HRL Frontier frozen config valid: `{gates.get('hrl_frontier_frozen')}`",
                  f"- HRL Frontier invoked: `{gates.get('hrl_calls_positive')}`",
                  f"- HRL contract planner invoked: `{gates.get('planner_calls_positive')}`",
                  f"- Stage status expectations matched: `{gates.get('stage_status_match')}`",
                  f"- Stage category expectations matched: `{gates.get('stage_category_match')}`",
                  f"- Stage effect expectations matched: `{gates.get('stage_effects_match')}`",
                  f"- Stage surface-set expectations matched: `{gates.get('stage_surfaces_match')}`",
                  f"- Stage commit expectations matched: `{gates.get('stage_committed_match')}`",
                  f"- Stage retraction expectations matched: `{gates.get('stage_retracted_match')}`",
                  f"- Attribute/item query check correct/refused: `{gates.get('attribute_item_queries_ok')}`",
                  f"- Action query check correct: `{gates.get('action_queries_ok')}`",
                  f"- Cold reload matches query expectations: `{gates.get('cold_reload_matches')}`",
                  f"- Cold reload fresh process: `{gates.get('cold_reload_pid_fresh')}`",
                  f"- Journal contains no answer/expected keys: `{gates.get('journal_no_answer_keys')}`", '']
    stages = data.get('stages') or []
    if stages:
        lines += ['## Category discovery stages (no role supplied to runtime)', '',
                  '| Stage | Surface | Obs | Retrieved category candidates | Expected category | Resolved category | Status | Expected status | Compatible surfaces | Effects | Committed | Retracted | Planner calls | Frontier calls |',
                  '|---|---|---:|---|---|---|---|---|---|---|---:|---:|---:|---:|']
        for item in stages:
            result = item.get('result') or {}
            planner = item.get('planner') or {}
            selection = result.get('hrl_selection') or {}
            lines.append(
                f"| {item.get('stage')} | `{item.get('surface')}` | "
                f"{item.get('observation_count')} | "
                f"`{item.get('retrieved_candidates')}` | "
                f"`{item.get('expected_category')}` | "
                f"`{result.get('category')}` | `{result.get('status')}` | "
                f"`{item.get('expected_status')}` | "
                f"`{result.get('compatible_surfaces')}` | "
                f"`{result.get('compatible_effects')}` | "
                f"{result.get('committed')} | {result.get('retracted')} | "
                f"{planner.get('controller_calls', 0)} | "
                f"{selection.get('calls_delta', 0)} |")
        lines.append('')
        for item in stages:
            result = item.get('result') or {}
            selection = result.get('hrl_selection') or {}
            planner = item.get('planner') or {}
            if not selection.get('reachable_counts'):
                continue
            lines += [f"### HRL selection at `{item.get('stage')}`", '',
                      f"- Planner selected operations: `{[e.get('selected') for e in planner.get('events', [])]}`",
                      f"- HRL status: `{selection.get('status')}`; reachable counts: "
                      f"`{selection.get('reachable_counts')}`; goal count: "
                      f"`{selection.get('goal_count')}`; full-goal categories: "
                      f"`{selection.get('full_goal_categories')}`; full-goal candidates: "
                      f"`{selection.get('full_goal_candidates')}`; tie: `{selection.get('tie')}`",
                      f"- Unsupported categories: `{result.get('unsupported_categories')}`", '']
    queries = data.get('queries') or {}
    if queries:
        attr = queries.get('attribute_item') or {}
        action = queries.get('action') or {}
        for title, metrics in (
            ('Attribute/item query check (after category discovery)', attr),
            ('Action query check (after category discovery)', action),
        ):
            if not metrics:
                continue
            overall = metrics.get('overall') or {}
            lines += [f'## {title}', '',
                      f"- Objective exact: {overall.get('objective_exact', 0)}/{overall.get('total', 0)}",
                      f"- Answer correct: {overall.get('answer_correct', 0)}/{overall.get('total', 0)}",
                      f"- No commitment: {overall.get('no_commitment', 0)}/{overall.get('total', 0)}", '',
                      '| Probe | Status | Role/Category | Expanded text | Hypothesis answers | Consensus | Expected | Correct |',
                      '|---|---|---|---|---|---:|---:|---:|']
            for row in metrics.get('records') or []:
                lines.append(
                    f"| `{row.get('id')}` | `{row.get('status')}` | "
                    f"{row.get('role', row.get('category', 'action'))} | "
                    f"`{row.get('expanded_query') or row.get('expanded_action')}` | "
                    f"`{row.get('hypothesis_answers')}` | "
                    f"`{row.get('consensus_answer')}` | "
                    f"`{row.get('expected_answer')}` | "
                    f"{row.get('answer_correct')} |")
            lines.append('')
    attribution = data.get('attribution') or {}
    if attribution:
        lines += ['## Attribution audit', '']
        for key, value in attribution.items():
            lines.append(f'- **{key}**: {value}')
        lines.append('')
    lines += ['## Scope and limits', '',
              '- NEXUS-145B uses a common observation format with NO role field supplied to runtime; category hypotheses attribute/item/action/relation/unknown_concept are tried by capability code.',
              '- Attribute/item candidates retrieved from public observation worlds; action candidates from frozen model action surface lexicon. Relation and unknown_concept have no native verifier and remain unsupported/no-commit.',
              '- Verification uses frozen direct-frozen model + native VM; HRL contract planner schedules generate_category_hypotheses -> retrieve_knowledge -> formulate_verify -> select_reconcile; HRL Frontier candidate-local selection groups full-goal candidates by category; exactly one category -> category_resolved, multiple -> category_ambiguous, none -> category_unknown; no Python fallback.',
              '- Category candidate retrieval/verification/reconciliation capability implementations remain external Python harness code; no native core hypothesis-generation claim; no specialized neural classifier.',
              '- Evidence is structured observations; unconstrained natural-conversation extraction remains a separate gap. No training/LLM/internet; historical checkpoints/core read-only; promotion `NONE`; human semantic audit pending.', '']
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
        for path in REUSED_FILES:
            if path.is_file():
                rel = path.resolve().relative_to(ROOT.resolve()).as_posix()
                zip.write(path, 'source/' + VERSION + '/reused/' + rel)


def reload_eval(args, emit):
    from study091r4 import setup
    release, core, base, lexical, family, head = setup(args.device)
    model, info = _load_direct_frozen(core, args.fit_dir)
    entries = load_category_journal(args.category_journal)
    probes = build_query_probes()
    attr_entries, action_entries = _split_entries(entries)
    attr_metrics = evaluate_attr_item_queries(
        core, model, probes['attribute_item'], attr_entries,
        select_objective, _native_evaluate, 'induced')
    action_metrics = evaluate_action_queries(
        core, model, probes['action'], action_entries,
        select_objective, _native_evaluate, 'induced')
    metrics = dict(attribute_item=attr_metrics, action=action_metrics)
    write(args.out / 'reload-results.json', metrics)
    checkpoint_unchanged = sha(Path(info['path'])) == info['sha256']
    historical_unchanged = bool(core.unchanged())
    return dict(
        status='RELOAD_EVAL', pid=os.getpid(),
        checkpoint=info, checkpoint_unchanged=checkpoint_unchanged,
        historical_unchanged=historical_unchanged,
        metrics=metrics, entries_loaded=len(entries))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--mode', choices=('all', 'reload-eval'), default='all')
    parser.add_argument('--device', choices=('cuda', 'cpu'), default='cuda')
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--fit-dir', type=Path, default=DEFAULT_FIT)
    parser.add_argument('--checkpoints', type=Path, default=None)
    parser.add_argument('--hrl-seed', type=int, default=145001)
    parser.add_argument('--category-journal', type=Path)
    parser.add_argument('--child', action='store_true', help=argparse.SUPPRESS)
    args = parser.parse_args()
    path = args.out.resolve()
    if HERE / 'runs' not in path.parents:
        parser.error('--out must be a child of NEXUS-145B/runs')
    args.out = path
    args.fit_dir = args.fit_dir.resolve()
    if args.category_journal is not None:
        args.category_journal = args.category_journal.resolve()
    if args.mode == 'reload-eval' and args.category_journal is None:
        parser.error('reload-eval requires --category-journal')
    from study091r4 import setup
    args.out.mkdir(parents=True, exist_ok=False)
    emit = log(args.out, True)
    if args.mode == 'reload-eval':
        result = reload_eval(args, emit)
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
              dict(version=VERSION, parent_sha256=PARENT_SHA,
                   fit_dir=str(args.fit_dir),
                   source={p.name: sha(p) for p in HERE.iterdir()
                           if p.suffix in ('.py', '.md')},
                   reused_source={str(p.relative_to(ROOT)): sha(p)
                                  for p in REUSED_FILES if p.is_file()}))
        inventory = build_inventory(ROOT, args.fit_dir)
        write(args.out / 'inventory.json', inventory)
        write_inventory_report(args.out / 'INVENTORY_STEP_A.md', inventory)
        emit('STEP_A', components=inventory.get('component_count'),
             all_components_present=inventory.get('all_components_present'),
             all_markers_ok=inventory.get('all_markers_ok'),
             all_checkpoints_unchanged=inventory.get('all_checkpoints_unchanged'))
        streams = build_streams()
        query_probes = build_query_probes()
        write(args.out / 'probes.json', dict(
            streams=streams, query_probes=query_probes))
        release, core, base, lexical, family, head = setup(args.device)
        model, info = _load_direct_frozen(core, args.fit_dir)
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
                    previous=previous, seed_base=145001,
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
                               == bool(stage['expected_retracted'])),
                )
                retrieved_candidates = {
                    category: values
                    for category, values in
                    (outcome.get('category_candidates') or {}).items()
                    if values
                }
                trace = dict(
                    stage=stage['id'], stream=stream['id'],
                    surface=stream['surface'],
                    observation_count=len(observations),
                    observation_ids=[obs.get('id') for obs in observations],
                    retrieved_candidates=retrieved_candidates,
                    expected_status=stage['expected_status'],
                    expected_category=stage['expected_category'],
                    expected_effects=list(stage['expected_effects']),
                    expected_surfaces=list(stage['expected_surfaces']),
                    expected_committed=bool(stage['expected_committed']),
                    expected_retracted=bool(stage['expected_retracted']),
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
                     compatible_surfaces=outcome['compatible_surfaces'],
                     committed=outcome.get('committed'),
                     retracted=outcome.get('retracted'),
                     planner_calls=planned['controller_calls'],
                     hrl_calls=(outcome.get('hrl_selection') or {}).get(
                         'calls_delta', 0))
        hrl_calls_total = int(selector.engine.calls - calls_before)
        final_entries = {}
        for stream in streams:
            last_stage_id = stream['stages'][-1]['id']
            final_result = stage_results.get(last_stage_id)
            if final_result and final_result.get('committed'):
                final_entries[stream['surface']] = make_category_entry(
                    final_result)
        save_category_journal(
            args.out / 'category-hypotheses.json', final_entries)
        write(args.out / 'stages.json', dict(stages=stage_traces))
        attr_entries, action_entries = _split_entries(final_entries)
        attr_queries = evaluate_attr_item_queries(
            core, model, query_probes['attribute_item'], attr_entries,
            select_objective, _native_evaluate, 'induced')
        action_queries = evaluate_action_queries(
            core, model, query_probes['action'], action_entries,
            select_objective, _native_evaluate, 'induced')
        write(args.out / 'query-results.json', dict(
            attribute_item=attr_queries, action=action_queries))
        attr_records = {row['id']: row for row in attr_queries['records']}
        action_records = {row['id']: row for row in action_queries['records']}
        attribute_item_queries_ok = bool(
            (attr_records.get('q-vora-pears') or {}).get('status')
            == 'no_commitment'
            and bool((attr_records.get('q-shen-cups') or {})
                     .get('answer_correct')))
        action_queries_ok = bool(
            (action_records.get('q-frin-pens') or {}).get('answer_correct'))
        # Cold reload child.
        cold = args.out / 'cold-reload'
        command = [
            sys.executable, '-u', '-B', str(HERE / 'run.py'),
            '--mode', 'reload-eval', '--device', args.device,
            '--fit-dir', str(args.fit_dir),
            '--category-journal',
            str((args.out / 'category-hypotheses.json').resolve()),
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
        cold_attr = {row['id']: row for row in
                     (cold_metrics.get('attribute_item') or {}).get('records', [])}
        cold_action = {row['id']: row for row in
                       (cold_metrics.get('action') or {}).get('records', [])}
        cold_reload_matches = bool(
            (cold_attr.get('q-vora-pears') or {}).get('status')
            == 'no_commitment'
            and bool((cold_attr.get('q-shen-cups') or {})
                     .get('answer_correct'))
            and bool((cold_action.get('q-frin-pens') or {})
                     .get('answer_correct')))
        # Native gates.
        access_emit = lambda event, payload: emit(
            'ARCHITECTURAL_GATE', gate_event=event,
            gate_id=payload.get('id'), passed=payload.get('passed'))
        tests = release.run_architecture(core, base, lexical, family,
                                         access_emit, head)
        write(args.out / 'native-access.json', dict(tests=tests))
        native_access_pass = bool(
            len(tests) == 11 and all(test.get('passed') for test in tests))
        retained = release.old.retention(core, args.out)
        retention = {key: list(value) for key, value in retained.items()}
        expected_retention = dict(
            inventory=[48, 48], relation=[32, 32], conversation=[28, 28],
            math=[5, 5], transformations=[43, 43])
        retention_match = retention == expected_retention
        checkpoints = _checkpoints_integrity(args.fit_dir)
        checkpoint_integrity = all(item['unchanged']
                                   for item in checkpoints.values())
        checkpoint_unchanged = bool(
            info['integrity'] and sha(Path(info['path'])) == info['sha256'])
        historical_unchanged = bool(core.unchanged())
        journal_no_answer_keys = all(
            not any(token in key.lower()
                    for token in ('answer', 'expected', 'heldout'))
            for entry in final_entries.values() for key in entry)
        hrl_frontier_frozen = bool(
            config.get('frozen') is True
            and config.get('new_parameters') == 0
            and config.get('weight_updates') == 0)
        gates = dict(
            all_components_present=inventory.get('all_components_present'),
            all_interface_markers=inventory.get('all_markers_ok'),
            checkpoint_integrity=bool(checkpoint_integrity and checkpoint_unchanged),
            historical_core_unchanged=historical_unchanged,
            native_access_regressions=native_access_pass,
            native_retention=retention_match,
            hrl_frontier_frozen=hrl_frontier_frozen,
            hrl_calls_positive=bool(hrl_calls_total > 0),
            planner_calls_positive=bool(planner_calls_total > 0),
            stage_status_match=all(t['checks']['status'] for t in stage_traces),
            stage_category_match=all(t['checks']['category'] for t in stage_traces),
            stage_effects_match=all(t['checks']['effects'] for t in stage_traces),
            stage_surfaces_match=all(t['checks']['surfaces'] for t in stage_traces),
            stage_committed_match=all(t['checks']['committed'] for t in stage_traces),
            stage_retracted_match=all(t['checks']['retracted'] for t in stage_traces),
            attribute_item_queries_ok=attribute_item_queries_ok,
            action_queries_ok=action_queries_ok,
            cold_reload_matches=cold_reload_matches,
            cold_reload_pid_fresh=bool(
                cold_summary.get('pid') not in (None, os.getpid())),
            cold_reload_checkpoint_unchanged=cold_summary.get(
                'checkpoint_unchanged'),
            cold_reload_historical_unchanged=cold_summary.get(
                'historical_unchanged'),
            journal_no_answer_keys=journal_no_answer_keys,
        )
        all_core_pass = all(gates.values())
        provenance_ok = bool(
            inventory.get('all_components_present')
            and inventory.get('all_markers_ok')
            and inventory.get('all_checkpoints_unchanged')
            and checkpoint_integrity
            and checkpoint_unchanged
            and historical_unchanged)
        attribution = dict(
            role_supplied_to_runtime=False,
            category_hypotheses='attribute,item,action,relation,unknown_concept tried by capability code from common observations',
            candidate_retrieval='attribute/item values from public observation worlds; action surfaces from frozen model action lexicon; relation/unknown unsupported',
            verifier='frozen direct-frozen model + native VM; structural cross-check uses known utterance words (no evaluator labels)',
            planner='frozen HRL contract planner schedules generate_category_hypotheses -> retrieve_knowledge -> formulate_verify -> select_reconcile',
            selection='frozen HRL Frontier candidate-local selection; full-goal candidates grouped by category; ties retained; no Python fallback',
            capability_implementation='external Python harness; no claim of native core hypothesis generation or specialized classifier',
            planner_calls_total=planner_calls_total,
            frontier_calls_total=hrl_calls_total,
            unsupported_categories='relation and unknown_concept have no native verifier and remain no-commit',
            note=('Tests autonomous semantic-category discovery across existing '
                  'mechanisms without harness-supplied role; structured '
                  'observations only; natural-conversation extraction remains '
                  'separate.'),
        )
        result.update(
            status='DIAGNOSTIC' if all_core_pass else 'PARTIAL_OR_FAILED',
            capability_result='PASS' if all_core_pass else 'PARTIAL',
            provenance_status='VERIFIED' if provenance_ok else 'UNKNOWN',
            inventory=dict(
                component_count=inventory.get('component_count'),
                all_components_present=inventory.get('all_components_present'),
                all_markers_ok=inventory.get('all_markers_ok'),
                all_checkpoints_unchanged=inventory.get('all_checkpoints_unchanged')),
            checkpoint=info,
            checkpoint_unchanged=checkpoint_unchanged,
            historical_unchanged=historical_unchanged,
            checkpoints=checkpoints,
            hrl_config=config,
            hrl_calls_total=hrl_calls_total,
            planner_calls_total=planner_calls_total,
            stages=stage_traces,
            queries=dict(attribute_item=attr_queries, action=action_queries),
            induced_journal=final_entries,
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
            note=('NEXUS-145B autonomous semantic-category discovery loop '
                  '(no role supplied); no training; no LLM; no internet; '
                  'promotion NONE.'))
        emit('EVALUATED', gates=gates,
             capability_result=result['capability_result'],
             provenance_status=result['provenance_status'],
             planner_calls=planner_calls_total,
             frontier_calls=hrl_calls_total)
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
