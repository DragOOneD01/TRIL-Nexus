"""NEXUS-128R3 owner entry: revision of NEXUS-128 — alternative solution for
progressive evidence hypothesis selection via frozen HRL Frontier.

R3 fix: NEXUS-128R2 action query check failed because `induce143.journal_entry`
omits the `effect_resolved` field expected by NEXUS-141 action query
evaluation. R3 adds `effect_resolved` from the HRL stage result when building
the final journal entry (`make_journal_entry`). Everything else is the same as
NEXUS-128R2; NEXUS-128R1/R2 and earlier are read-only.

Not NEXUS-144 (reserved for the natural-language problem): this is a revision
of the bounded NEXUS-128 candidate-local relational architecture.

Reuses NEXUS-142R2 and NEXUS-143R1 progressive evidence streams read-only and
replaces external Python all-match selection with selection through the frozen
HRL Frontier (`FrozenFrontierEngine` / `LocalRelationalSelector`):
- candidate anchors = public observations its native behavior reproduces;
- candidate-local goals = all public observation IDs;
- candidate-local relations = behavior-consistency links among reproduced
  observations;
- HRL predicts reachable goals per candidate; candidates reaching all goals
  are retained non-exclusively; ties retained; no Python ranking/fallback.

External harness still enumerates bounded role surfaces and runs native
behavior trials; frozen model parses and native VM executes/verifies. No
training, no external LLM, no internet; historical read-only; promotion NONE.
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
    'NEXUS-128R3', 'NEXUS-128R2', 'NEXUS-128R1', 'NEXUS-128', 'NEXUS-127',
    'NEXUS-126', 'NEXUS-125', 'NEXUS-124', 'NEXUS-120', 'NEXUS-143R1',
    'NEXUS-143', 'NEXUS-142R2', 'NEXUS-142', 'NEXUS-141', 'NEXUS-140',
    'NEXUS-139R1', 'NEXUS-139', 'NEXUS-136R4', 'NEXUS-136R3', 'NEXUS-136R2',
    'NEXUS-136R1', 'NEXUS-136', 'NEXUS-135', 'NEXUS-134', 'NEXUS-133R1',
    'NEXUS-133', 'NEXUS-132', 'NEXUS-118R1', 'NEXUS-118', 'NEXUS-117R2',
    'NEXUS-117R1', 'NEXUS-117', 'NEXUS-116R1', 'NEXUS-116', 'NEXUS-115',
    'NEXUS-114R1', 'NEXUS-114', 'NEXUS-113R1', 'NEXUS-113', 'NEXUS-112',
    'NEXUS-111R1', 'NEXUS-111', 'NEXUS-110', 'NEXUS-109R1', 'NEXUS-109',
    'NEXUS-108R1', 'NEXUS-108', 'NEXUS-107R2', 'NEXUS-107R1', 'NEXUS-107',
    'NEXUS-106', 'NEXUS-105R1', 'NEXUS-105', 'NEXUS-100R1', 'NEXUS-100',
    'NEXUS-099', 'NEXUS-098', 'NEXUS-097R1', 'NEXUS-097', 'NEXUS-096R1',
    'NEXUS-096', 'NEXUS-095R1', 'NEXUS-095', 'NEXUS-094R2', 'NEXUS-094R1',
    'NEXUS-094', 'NEXUS-093', 'NEXUS-092R1', 'NEXUS-092', 'NEXUS-091R4',
    'NEXUS-091R3', 'NEXUS-091R2', 'NEXUS-081R1', 'NEXUS-081', 'NEXUS-090R4',
    'NEXUS-090R3', 'NEXUS-090R2', 'NEXUS-090R1', 'NEXUS-090', 'NEXUS-088',
    'NEXUS-087', 'NEXUS-086R2', 'NEXUS-086R1', 'NEXUS-086', 'NEXUS-085',
    'NEXUS-083R2-E', 'NEXUS-080-C-R3', '')]
os.environ.setdefault('CUBLAS_WORKSPACE_CONFIG', ':4096:8')

from cognition094 import PARENT_SHA
from corpus091r3 import sha, write
from probes142 import (
    build_streams as build_streams_142,
    build_query_probes as build_queries_142,
)
from probes143 import (
    build_streams as build_streams_143,
    build_query_probes as build_queries_143,
)
from inventory128r3 import (
    run_inventory, write_inventory_report, REVISION_AUDIT,
)
from induce143 import (
    induce_stage, journal_entry, load_journal,
    evaluate_query_probes as evaluate_query_probes_143,
)
from induce141 import evaluate_query_probes as evaluate_query_probes_141
from frontier126 import FrontierEvidenceSelector
from relational128 import LocalRelationalSelector
from selector128r1 import evaluate_hrl_stage
from train136 import restore, select_objective, _native_evaluate


VERSION = 'NEXUS-128R3'
DEFAULT_FIT = ROOT / 'NEXUS-136R4/runs/concept-acquisition-v1'
CHECKPOINT_REL = Path('arms/direct-frozen/step-2048.pt')
ARMS = (
    'concept_first-frozen', 'concept_first-trainable',
    'direct-frozen', 'direct-trainable',
)
STEPS = (256, 512, 1024, 2048)
REUSED_FILES = (
    ROOT / 'NEXUS-128R1/selector128r1.py',
    ROOT / 'NEXUS-128R1/inventory128r1.py',
    ROOT / 'NEXUS-128/relational128.py',
    ROOT / 'NEXUS-126/frontier126.py',
    ROOT / 'NEXUS-127/relational127.py',
    ROOT / 'NEXUS-143/induce143.py',
    ROOT / 'NEXUS-143/inventory143.py',
    ROOT / 'NEXUS-143R1/probes143.py',
    ROOT / 'NEXUS-142R2/probes142.py',
    ROOT / 'NEXUS-141/induce141.py',
    ROOT / 'nexus039_frontier_core.py',
    ROOT / 'NEXUS-136R4/model136.py',
    ROOT / 'NEXUS-136R3/model136.py',
    ROOT / 'NEXUS-136R1/corpus136.py',
    ROOT / 'NEXUS-136/train136.py',
    ROOT / 'NEXUS-136/exam136.py',
    ROOT / 'NEXUS-136/lessons136.py',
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


def save_journal(path, entries):
    with Path(path).open('x', encoding='utf-8') as stream:
        json.dump(dict(version=VERSION, induced=entries), stream,
                  indent=2, ensure_ascii=True, sort_keys=True)
        stream.write('\n')


def make_journal_entry(result):
    entry = journal_entry(result)
    entry['effect_resolved'] = bool(result.get('effect_resolved'))
    return entry


def report(folder, data):
    lines = [f"# {VERSION} — {data.get('status')}", '',
             'Production promotion — none.',
             'Revision of NEXUS-128: alternative candidate-local HRL Frontier selection solution for progressive evidence hypotheses; not NEXUS-144 (natural-language numbering reserved).',
             'Read-only model/checkpoints and progressive streams; no training; no external LLM; no internet.',
             f"promotion — `{data.get('promotion', 'NONE')}`.", '']
    if data.get('error'):
        lines += ['## Error', '', '```text', data['error'], '```', '']
    inventory = data.get('inventory') or {}
    if inventory:
        lines += ['## Step A — inventory and revision audit', '',
                  f"- All components present: `{inventory.get('all_components_present')}`",
                  f"- All interface markers found: `{inventory.get('all_markers_ok')}`",
                  f"- All 16 checkpoint sidecars unchanged: `{inventory.get('all_checkpoints_unchanged')}`",
                  '- Full audit: `INVENTORY_STEP_A.md` and `inventory.json`', '']
    checkpoint = data.get('checkpoint') or {}
    if checkpoint:
        lines += ['## Checkpoint', '',
                  f"- `{checkpoint.get('path')}`; step `{checkpoint.get('step')}`; "
                  f"integrity `{checkpoint.get('integrity')}`; "
                  f"unchanged after `{data.get('checkpoint_unchanged')}`.",
                  f"- Historical core unchanged: `{data.get('historical_unchanged')}`.", '']
    hrl_config = data.get('hrl_config') or {}
    if hrl_config:
        lines += ['## HRL Frontier configuration', '',
                  f"- engine: `{hrl_config.get('engine')}`; frozen: `{hrl_config.get('frozen')}`; "
                  f"new parameters: `{hrl_config.get('new_parameters')}`; "
                  f"weight updates: `{hrl_config.get('weight_updates')}`; "
                  f"graph capacity: `{hrl_config.get('graph_capacity')}`",
                  f"- threshold: `{hrl_config.get('threshold')}`; unreach: `{hrl_config.get('unreach')}`; abstain: `{hrl_config.get('abstain')}`",
                  f"- Frontier calls total: `{data.get('hrl_calls_total', 0)}`", '']
    gates = data.get('gates') or {}
    if gates:
        lines += ['## Integrity, stage and selection gates', '',
                  f"- Historical core unchanged: `{gates.get('historical_core_unchanged')}`",
                  f"- All 16 checkpoint sidecars intact: `{gates.get('checkpoint_integrity')}`",
                  f"- NEXUS-090R1 access: `{data.get('native_access_passed', 0)}`/`{data.get('native_access_total', 0)}`",
                  f"- Native retention match: `{data.get('retention_match')}`",
                  f"- HRL Frontier frozen config valid: `{gates.get('hrl_frontier_frozen')}`",
                  f"- HRL Frontier invoked (controller/reachability calls > 0): `{gates.get('hrl_calls_positive')}`",
                  f"- Stage status expectations matched: `{gates.get('stage_status_match')}`",
                  f"- Stage effect expectations matched: `{gates.get('stage_effects_match')}`",
                  f"- Stage surface-set expectations matched: `{gates.get('stage_surfaces_match')}`",
                  f"- Stage commit expectations matched: `{gates.get('stage_committed_match')}`",
                  f"- Stage retraction expectations matched: `{gates.get('stage_retracted_match')}`",
                  f"- External baseline and HRL selection core results identical: `{gates.get('arms_match_all')}`",
                  f"- Final action queries correct/refused: `{gates.get('action_queries_ok')}`",
                  f"- Final attribute/item queries correct/refused: `{gates.get('attribute_item_queries_ok')}`",
                  f"- Journal contains no answer/expected keys: `{gates.get('journal_no_answer_keys')}`", '']
    stages = data.get('stages') or []
    if stages:
        lines += ['## Progressive stages — external baseline vs HRL Frontier selection', '',
                  '| Stage | Word | Role | Obs | Expected status | External status | HRL status | Compatible surfaces | Effects | Committed | Retracted | Arms match | HRL calls |',
                  '|---|---|---|---:|---|---|---|---|---|---:|---:|---:|---:|']
        for item in stages:
            hrl = item.get('hrl_result') or {}
            baseline = item.get('baseline_result') or {}
            selection = hrl.get('hrl_selection') or {}
            lines.append(
                f"| {item.get('stage')} | `{item.get('surface')}` | "
                f"{item.get('role')} | {item.get('observation_count')} | "
                f"`{item.get('expected_status')}` | "
                f"`{baseline.get('status')}` | `{hrl.get('status')}` | "
                f"`{hrl.get('compatible_surfaces')}` | "
                f"`{hrl.get('compatible_effects')}` | "
                f"{hrl.get('committed')} | {hrl.get('retracted')} | "
                f"{item.get('arms_match')} | {selection.get('calls_delta', 0)} |")
        lines.append('')
        for item in stages:
            hrl = item.get('hrl_result') or {}
            selection = hrl.get('hrl_selection') or {}
            if not selection.get('reachable_counts'):
                continue
            lines += [f"### HRL reachability at `{item.get('stage')}`", '',
                      f"- HRL status: `{selection.get('status')}`; reachable counts: "
                      f"`{selection.get('reachable_counts')}`; goal count: "
                      f"`{selection.get('goal_count')}`; full-goal candidates: "
                      f"`{selection.get('full_goal_candidates')}`; tie: "
                      f"`{selection.get('tie')}`",
                      f"- Readout policy: {selection.get('readout_policy')}", '']
    queries = data.get('queries') or {}
    if queries:
        for title, key in (
            ('Action query check (NEXUS-142R2 probes)', 'action'),
            ('Attribute/item query check (NEXUS-143R1 probes)', 'attribute_item'),
        ):
            metrics = queries.get(key)
            if not metrics:
                continue
            overall = metrics.get('overall') or {}
            lines += [f'## {title}', '',
                      f"- Objective exact: {overall.get('objective_exact', 0)}/{overall.get('total', 0)}",
                      f"- Answer correct: {overall.get('answer_correct', 0)}/{overall.get('total', 0)}",
                      f"- No commitment: {overall.get('no_commitment', 0)}/{overall.get('total', 0)}", '',
                      '| Probe | Status | Role | Expanded query | Hypothesis answers | Consensus | Expected | Correct |',
                      '|---|---|---|---|---|---:|---:|---:|']
            for row in metrics.get('records') or []:
                lines.append(
                    f"| `{row.get('id')}` | `{row.get('status')}` | "
                    f"{row.get('role', 'action')} | "
                    f"`{row.get('expanded_query') or row.get('expanded_action')}` | "
                    f"`{row.get('hypothesis_answers')}` | "
                    f"`{row.get('consensus_answer')}` | "
                    f"`{row.get('expected_answer')}` | "
                    f"{row.get('answer_correct')} |")
            lines.append('')
    attribution = data.get('attribution') or {}
    if attribution:
        lines += ['## Revision attribution', '']
        for key, value in attribution.items():
            lines.append(f'- **{key}**: {value}')
        lines.append('')
    lines += ['## Scope and limits', '',
              '- This is NEXUS-128R3, a revision of NEXUS-128, not NEXUS-144; natural-language numbering from 144 onward is untouched.',
              '- Hypothesis enumeration and native behavior trials remain external harness code (as in NEXUS-128); selection/reachability uses frozen HRL Frontier candidate-local relational graphs with no Python ranking/fallback.',
              '- Candidate anchors are public observations reproduced by that candidate native behavior; goals are all public observation IDs; relations are public behavior-consistency links among reproduced observations. Expected evaluator labels are not passed to selection.',
              '- Full-goal HRL ties are retained non-exclusively (revision readout for hypotheses); no full-goal candidate -> inconsistent/no commitment.',
              '- R3 fixed final journal entries to include `effect_resolved` from the HRL stage result so NEXUS-141 action query evaluation receives complete hypothesis entries.',
              '- Frozen HRL checkpoints, direct-frozen NEXUS-136R4 checkpoint and historical core are read-only; no training/LLM/internet; human audit pending; promotion `NONE`.', '']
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


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--device', choices=('cuda', 'cpu'), default='cuda')
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--fit-dir', type=Path, default=DEFAULT_FIT)
    parser.add_argument('--checkpoints', type=Path, default=None)
    parser.add_argument('--hrl-seed', type=int, default=128101)
    args = parser.parse_args()
    path = args.out.resolve()
    if HERE / 'runs' not in path.parents:
        parser.error('--out must be a child of NEXUS-128R3/runs')
    args.out = path
    args.fit_dir = args.fit_dir.resolve()
    from study091r4 import setup
    args.out.mkdir(parents=True, exist_ok=False)
    emit = log(args.out, True)
    result = dict(version=VERSION, status='FAIL', promotion='NONE',
                  teacher_calls=0, training_updates=0,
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
        inventory = run_inventory(ROOT, args.fit_dir)
        write(args.out / 'inventory.json', inventory)
        write_inventory_report(args.out / 'INVENTORY_STEP_A.md', inventory)
        emit('STEP_A', components=len(inventory['components']),
             all_components_present=inventory['all_components_present'],
             all_markers_ok=inventory['all_markers_ok'],
             all_checkpoints_unchanged=inventory['all_checkpoints_unchanged'])
        streams = []
        for stream in build_streams_142():
            item = dict(stream)
            item.setdefault('role', 'action')
            streams.append(item)
        for stream in build_streams_143():
            streams.append(dict(stream))
        queries_142 = build_queries_142()
        queries_143 = build_queries_143()
        write(args.out / 'probes.json', dict(
            streams=streams,
            action_query_probes=queries_142,
            attribute_item_query_probes=queries_143))
        release, core, base, lexical, family, head = setup(args.device)
        model, info = _load_direct_frozen(core, args.fit_dir)
        emit('CHECKPOINT', checkpoint=info)
        selector = FrontierEvidenceSelector(
            device=args.device, checkpoints=args.checkpoints,
            seed=args.hrl_seed)
        config = selector.config()
        relational = LocalRelationalSelector(selector)
        emit('HRL_CONFIG', **config)
        calls_before_all = selector.engine.calls
        stage_traces = []
        stage_results = {}
        for stream in streams:
            previous_baseline = None
            previous_hrl = None
            for stage in stream['stages']:
                observations = stream['observations'][:stage['count']]
                baseline_result = induce_stage(
                    stream, observations, model, core, select_objective,
                    _native_evaluate, previous=previous_baseline)
                hrl_result = evaluate_hrl_stage(
                    stream, observations, model, core, select_objective,
                    _native_evaluate, relational, case_id=stage['id'],
                    previous=previous_hrl)
                compare_keys = (
                    'status', 'compatible_surfaces', 'compatible_effects',
                    'unique_surface', 'resolved', 'effect_resolved',
                    'committed', 'provisional', 'retracted', 'changed',
                    'full_verb_meaning_claimed')
                arms_match = all(
                    baseline_result.get(key) == hrl_result.get(key)
                    for key in compare_keys)
                checks = dict(
                    status=(hrl_result['status'] == stage['expected_status']),
                    effects=(hrl_result['compatible_effects']
                             == sorted(stage['expected_effects'])),
                    surfaces=(hrl_result['compatible_surfaces']
                              == sorted(stage['expected_surfaces'])),
                    committed=(bool(hrl_result.get('committed'))
                               == bool(stage['expected_committed'])),
                    retracted=(bool(hrl_result.get('retracted'))
                               == bool(stage['expected_retracted'])),
                )
                trace = dict(
                    stage=stage['id'], stream=stream['id'],
                    surface=stream['surface'], role=stream.get('role', 'action'),
                    observation_count=len(observations),
                    observation_ids=[obs.get('id') for obs in observations],
                    expected_status=stage['expected_status'],
                    expected_effects=list(stage['expected_effects']),
                    expected_surfaces=list(stage['expected_surfaces']),
                    expected_committed=bool(stage['expected_committed']),
                    expected_retracted=bool(stage['expected_retracted']),
                    baseline_result=baseline_result,
                    hrl_result=hrl_result,
                    arms_match=arms_match, checks=checks)
                stage_traces.append(trace)
                stage_results[stage['id']] = hrl_result
                previous_baseline = baseline_result
                previous_hrl = hrl_result
                emit('STAGE', stage_id=stage['id'],
                     role=stream.get('role', 'action'),
                     status=hrl_result['status'],
                     compatible_surfaces=hrl_result['compatible_surfaces'],
                     compatible_effects=hrl_result['compatible_effects'],
                     committed=hrl_result.get('committed'),
                     retracted=hrl_result.get('retracted'),
                     arms_match=arms_match,
                     hrl_calls_delta=hrl_result['hrl_selection']['calls_delta'])
        hrl_calls_total = int(selector.engine.calls - calls_before_all)
        final_entries = {}
        for stream in streams:
            last_stage_id = stream['stages'][-1]['id']
            final_result = stage_results.get(last_stage_id)
            if final_result and final_result.get('committed'):
                final_entries[stream['surface']] = make_journal_entry(
                    final_result)
        save_journal(args.out / 'induced-journal.json', final_entries)
        write(args.out / 'stages.json', dict(stages=stage_traces))
        action_entries = {
            key: value for key, value in final_entries.items()
            if value.get('role') == 'action'}
        attribute_item_entries = {
            key: value for key, value in final_entries.items()
            if value.get('role') in ('attribute', 'item')}
        action_queries = evaluate_query_probes_141(
            core, model, queries_142, action_entries, select_objective,
            _native_evaluate, 'induced')
        attribute_item_queries = evaluate_query_probes_143(
            core, model, queries_143, attribute_item_entries,
            select_objective, _native_evaluate, 'induced')
        write(args.out / 'query-results.json', dict(
            action=action_queries, attribute_item=attribute_item_queries))
        action_records = {row['id']: row for row in action_queries['records']}
        attr_records = {row['id']: row
                        for row in attribute_item_queries['records']}
        action_queries_ok = bool(
            (action_records.get('q-maves-provisional') or {}).get('status')
            == 'no_commitment'
            and all(bool((action_records.get(qid) or {}).get('answer_correct'))
                    for qid in ('q-vorns-pens', 'q-vorns-initial',
                                'q-vorns-apples')))
        attribute_item_queries_ok = bool(
            (attr_records.get('q-zorb-pears') or {}).get('status')
            == 'no_commitment'
            and bool((attr_records.get('q-quill-cups') or {})
                     .get('answer_correct')))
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
            all_components_present=inventory['all_components_present'],
            all_interface_markers=inventory['all_markers_ok'],
            checkpoint_integrity=bool(checkpoint_integrity and checkpoint_unchanged),
            historical_core_unchanged=historical_unchanged,
            native_access_regressions=native_access_pass,
            native_retention=retention_match,
            hrl_frontier_frozen=hrl_frontier_frozen,
            hrl_calls_positive=bool(hrl_calls_total > 0),
            stage_status_match=all(t['checks']['status'] for t in stage_traces),
            stage_effects_match=all(t['checks']['effects'] for t in stage_traces),
            stage_surfaces_match=all(t['checks']['surfaces'] for t in stage_traces),
            stage_committed_match=all(t['checks']['committed'] for t in stage_traces),
            stage_retracted_match=all(t['checks']['retracted'] for t in stage_traces),
            arms_match_all=all(t['arms_match'] for t in stage_traces),
            action_queries_ok=action_queries_ok,
            attribute_item_queries_ok=attribute_item_queries_ok,
            journal_no_answer_keys=journal_no_answer_keys,
        )
        attribution = dict(
            base_architecture='NEXUS-128 candidate-local relational utility over frozen HRL Frontier',
            revision_role=('alternative solution for progressive evidence hypothesis selection; '
                           'revision of NEXUS-128, not NEXUS-144'),
            selection_owner='frozen FrozenFrontierEngine (R7/R006) via LocalRelationalSelector',
            hypothesis_enumeration_owner=('external harness enumerates bounded role surfaces '
                                          'and evaluates native behavior on public observations'),
            no_python_fallback=('HRL reachable-goal counts determine compatible set; no Python '
                                'ranking/path-length encoding/fallback'),
            tie_policy=('candidates reaching all goals retained non-exclusively; ties retained; '
                        'no full-goal candidate -> inconsistent/no commitment'),
            hrl_calls_total=hrl_calls_total,
            stage_count=len(stage_traces),
            arms_result_match_all=all(t['arms_match'] for t in stage_traces),
            revision_audit=REVISION_AUDIT,
            note=('This tests NEXUS-128 candidate-local HRL Frontier selection as an alternative '
                  'to external hypothesis selection; natural-language version 144+ untouched.'),
        )
        result.update(
            status='DIAGNOSTIC',
            inventory=dict(
                all_components_present=inventory['all_components_present'],
                all_markers_ok=inventory['all_markers_ok'],
                all_checkpoints_unchanged=inventory['all_checkpoints_unchanged'],
                direct_frozen=inventory['direct_frozen'],
                components=inventory['components'],
                revision_audit=REVISION_AUDIT),
            checkpoint=info,
            checkpoint_unchanged=checkpoint_unchanged,
            historical_unchanged=historical_unchanged,
            checkpoints=checkpoints,
            hrl_config=config,
            hrl_calls_total=hrl_calls_total,
            stages=stage_traces,
            induced_journal=final_entries,
            queries=dict(action=action_queries,
                         attribute_item=attribute_item_queries),
            attribution=attribution,
            native_access_total=len(tests),
            native_access_passed=sum(1 for test in tests
                                     if test.get('passed')),
            native_access_failed=[test.get('id') for test in tests
                                  if not test.get('passed')],
            retention=retention,
            retention_match=retention_match,
            gates=gates,
            note=('NEXUS-128R3 revision: candidate-local HRL Frontier hypothesis '
                  'selection over progressive evidence; fixed action journal '
                  'effect_resolved field; no training; no LLM; no internet; '
                  'promotion NONE.'))
        emit('EVALUATED', gates=gates,
             journal_words=sorted(final_entries),
             hrl_calls_total=hrl_calls_total)
    except Exception:
        result.update(status='FAIL', error=traceback.format_exc())
        emit('ERROR', detail=result['error'])
    result['seconds'] = time.monotonic() - start
    write(args.out / 'summary.json', result)
    report(args.out, result)
    emit('DONE', status=result['status'], folder=str(args.out))
    archive(args.out)
    return int('error' in result)


if __name__ == '__main__':
    raise SystemExit(main())
