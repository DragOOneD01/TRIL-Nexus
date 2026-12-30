"""NEXUS-144B owner entry: bounded autonomous hypothesis generation loop.

Flow tested (bounded, inference-only over frozen resources):
unknown observation -> retrieve candidate concepts from public observation
worlds (attribute/item values present in observed inventory facts) -> propose
hypotheses -> native verification with frozen direct-frozen model + native VM ->
HRL contract planner scheduling -> HRL Frontier candidate-local selection and
progressive reconcile/retract -> isolated journal -> cold reload.
A memory phase uses explicit-definition acquisition (NEXUS-140 binding) and
retrieves fresh aliases from persistent journal before/after cold reload.

No external LLM, no internet, no training, no historical checkpoint/source
changes. Hypothesis capability code remains external Python harness; HRL
planner schedules the loop and HRL Frontier selects; native VM verifies.
`promotion` remains `NONE`.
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
    'NEXUS-144B', 'NEXUS-144A', 'NEXUS-143R1', 'NEXUS-143', 'NEXUS-142R2',
    'NEXUS-142', 'NEXUS-141', 'NEXUS-140', 'NEXUS-139R1', 'NEXUS-139',
    'NEXUS-136R4', 'NEXUS-136R3', 'NEXUS-136R2', 'NEXUS-136R1', 'NEXUS-136',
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
    'NEXUS-091R4', 'NEXUS-091R3', 'NEXUS-091R2', 'NEXUS-081R1', 'NEXUS-081',
    'NEXUS-090R4', 'NEXUS-090R3', 'NEXUS-090R2', 'NEXUS-090R1', 'NEXUS-090',
    'NEXUS-088', 'NEXUS-087', 'NEXUS-086R2', 'NEXUS-086R1', 'NEXUS-086',
    'NEXUS-085', 'NEXUS-083R2-E', 'NEXUS-080-C-R3', '')]
os.environ.setdefault('CUBLAS_WORKSPACE_CONFIG', ':4096:8')

from cognition094 import PARENT_SHA
from corpus091r3 import sha, write
from probes144b import (
    build_streams, build_evidence_query_probes,
    build_memory_seed_episodes, build_memory_probes,
)
from inventory144b import build_inventory, write_inventory_report
from harness144b import (
    run_hrl_loop_stage, acquire_memory_bindings, save_memory_journal,
    load_memory_journal, evaluate_memory_probes,
)
from induce143 import (
    journal_entry, evaluate_query_probes as evaluate_evidence_queries,
)
from frontier126 import FrontierEvidenceSelector
from relational128 import LocalRelationalSelector
from train136 import restore, select_objective, _native_evaluate


VERSION = 'NEXUS-144B'
DEFAULT_FIT = ROOT / 'NEXUS-136R4/runs/concept-acquisition-v1'
CHECKPOINT_REL = Path('arms/direct-frozen/step-2048.pt')
ARMS = (
    'concept_first-frozen', 'concept_first-trainable',
    'direct-frozen', 'direct-trainable',
)
STEPS = (256, 512, 1024, 2048)
REUSED_FILES = (
    ROOT / 'NEXUS-144A/inventory144a.py',
    ROOT / 'NEXUS-139/binding139.py',
    ROOT / 'NEXUS-140/binding140.py',
    ROOT / 'NEXUS-143/induce143.py',
    ROOT / 'NEXUS-128/relational128.py',
    ROOT / 'NEXUS-126/frontier126.py',
    ROOT / 'nexus021r1.py',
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


def make_journal_entry(result):
    entry = journal_entry(result)
    entry['effect_resolved'] = bool(result.get('effect_resolved'))
    return entry


def save_evidence_journal(path, entries):
    with Path(path).open('x', encoding='utf-8') as stream:
        json.dump(dict(version=VERSION, induced=entries), stream,
                  indent=2, ensure_ascii=True, sort_keys=True)
        stream.write('\n')


def report(folder, data):
    lines = [f"# {VERSION} — {data.get('status')}", '',
             'Production promotion — none.',
             'Bounded autonomous-hypothesis loop: retrieval from public observation worlds, HRL contract-planned verification, HRL Frontier selection/reconciliation, persistent lexical memory and cold reload.',
             'Read-only model/checkpoints; no training; no external LLM; no internet.',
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
                  '',]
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
        lines += ['## Integrity, stage and loop gates', '',
                  f"- Historical core unchanged: `{gates.get('historical_core_unchanged')}`",
                  f"- All 16 checkpoint sidecars intact: `{gates.get('checkpoint_integrity')}`",
                  f"- NEXUS-090R1 access: `{data.get('native_access_passed', 0)}`/`{data.get('native_access_total', 0)}`",
                  f"- Native retention match: `{data.get('retention_match')}`",
                  f"- HRL Frontier frozen config valid: `{gates.get('hrl_frontier_frozen')}`",
                  f"- HRL Frontier invoked: `{gates.get('hrl_calls_positive')}`",
                  f"- HRL contract planner invoked: `{gates.get('planner_calls_positive')}`",
                  f"- Stage status expectations matched: `{gates.get('stage_status_match')}`",
                  f"- Stage effect expectations matched: `{gates.get('stage_effects_match')}`",
                  f"- Stage surface-set expectations matched: `{gates.get('stage_surfaces_match')}`",
                  f"- Stage commit expectations matched: `{gates.get('stage_committed_match')}`",
                  f"- Stage retraction expectations matched: `{gates.get('stage_retracted_match')}`",
                  f"- Evidence query check correct/refused: `{gates.get('evidence_queries_ok')}`",
                  f"- Memory acquisition all expected targets bound: `{gates.get('memory_acquisition_ok')}`",
                  f"- Memory probes before reload correct: `{gates.get('memory_before_ok')}`",
                  f"- Memory probes after cold reload correct: `{gates.get('memory_after_ok')}`",
                  f"- Cold reload fresh process: `{gates.get('cold_reload_pid_fresh')}`",
                  f"- Journals contain no answer/expected keys: `{gates.get('journal_no_answer_keys')}`", '']
    stages = data.get('stages') or []
    if stages:
        lines += ['## Evidence streams — retrieval-driven hypotheses + HRL loop', '',
                  '| Stage | Word | Role | Obs | Retrieved candidates | Expected status | Status | Compatible surfaces | Committed | Retracted | HRL planner calls | Frontier calls |',
                  '|---|---|---|---:|---|---|---|---|---:|---:|---:|---:|']
        for item in stages:
            result = item.get('result') or {}
            planner = item.get('planner') or {}
            selection = result.get('hrl_selection') or {}
            lines.append(
                f"| {item.get('stage')} | `{item.get('surface')}` | "
                f"{item.get('role')} | {item.get('observation_count')} | "
                f"`{item.get('retrieved_candidates')}` | "
                f"`{item.get('expected_status')}` | `{result.get('status')}` | "
                f"`{result.get('compatible_surfaces')}` | "
                f"{result.get('committed')} | {result.get('retracted')} | "
                f"{planner.get('controller_calls', 0)} | "
                f"{selection.get('calls_delta', 0)} |")
        lines.append('')
        for item in stages:
            result = item.get('result') or {}
            selection = result.get('hrl_selection') or {}
            if not selection.get('reachable_counts'):
                continue
            planner = item.get('planner') or {}
            lines += [f"### HRL selection at `{item.get('stage')}`", '',
                      f"- Planner selected operations: `{[e.get('selected') for e in planner.get('events', [])]}`",
                      f"- HRL status: `{selection.get('status')}`; reachable counts: "
                      f"`{selection.get('reachable_counts')}`; goal count: "
                      f"`{selection.get('goal_count')}`; full-goal candidates: "
                      f"`{selection.get('full_goal_candidates')}`; tie: `{selection.get('tie')}`", '']
    queries = data.get('evidence_queries') or {}
    if queries:
        overall = queries.get('overall') or {}
        lines += ['## Evidence query check', '',
                  f"- Objective exact: {overall.get('objective_exact', 0)}/{overall.get('total', 0)}",
                  f"- Answer correct: {overall.get('answer_correct', 0)}/{overall.get('total', 0)}",
                  f"- No commitment: {overall.get('no_commitment', 0)}/{overall.get('total', 0)}", '',
                  '| Probe | Status | Role | Expanded query | Hypothesis answers | Consensus | Expected | Correct |',
                  '|---|---|---|---|---|---:|---:|---:|']
        for row in queries.get('records') or []:
            lines.append(
                f"| `{row.get('id')}` | `{row.get('status')}` | "
                f"{row.get('role')} | `{row.get('expanded_query')}` | "
                f"`{row.get('hypothesis_answers')}` | "
                f"`{row.get('consensus_answer')}` | "
                f"`{row.get('expected_answer')}` | {row.get('answer_correct')} |")
        lines.append('')
    memory = data.get('memory') or {}
    if memory:
        lines += ['## Persistent lexical memory phase', '',
                  '### Acquired bindings', '',
                  '| Episode | Surface -> target | Status | Calibration native answer |',
                  '|---|---|---|---:|']
        for item in memory.get('acquisition') or []:
            calibration = item.get('calibration') or {}
            lines.append(
                f"| {item.get('episode')} | `{item.get('surface')}` -> "
                f"`{item.get('target')}` | `{item.get('status')}` | "
                f"`{calibration.get('native_answer')}` |")
        lines += ['', '### Memory probes before cold reload', '',
                  '| Probe | Surface | Expanded text | Objective exact | Native answer | Expected | Correct |',
                  '|---|---|---|---:|---:|---:|---:|']
        for row in (memory.get('before') or {}).get('records') or []:
            lines.append(
                f"| `{row.get('id')}` | `{row.get('surface')}` | "
                f"`{row.get('expanded_text')}` | {row.get('objective_exact')} | "
                f"`{row.get('native_answer')}` | `{row.get('expected_answer')}` | "
                f"{row.get('answer_correct')} |")
        lines += ['', '### Memory probes after cold reload', '',
                  '| Probe | Surface | Expanded text | Objective exact | Native answer | Expected | Correct |',
                  '|---|---|---|---:|---:|---:|---:|']
        for row in (memory.get('after') or {}).get('records') or []:
            lines.append(
                f"| `{row.get('id')}` | `{row.get('surface')}` | "
                f"`{row.get('expanded_text')}` | {row.get('objective_exact')} | "
                f"`{row.get('native_answer')}` | `{row.get('expected_answer')}` | "
                f"{row.get('answer_correct')} |")
        lines.append('')
    attribution = data.get('attribution') or {}
    if attribution:
        lines += ['## Attribution audit', '']
        for key, value in attribution.items():
            lines.append(f'- **{key}**: {value}')
        lines.append('')
    lines += ['## Scope and limits', '',
              '- Evidence remains structured independent observations (world + query + observed answer); unconstrained natural-conversation extraction is not demonstrated.',
              '- Evidence-stream hypothesis candidates are retrieved from public observation worlds (attribute/item values present in observed inventory facts), not from a fixed role enumeration. Verification is native; HRL Frontier selection/reconciliation is used.',
              '- Memory aliases are acquired from explicit definitions through NEXUS-140 binding and retrieved from isolated journal before/after cold reload; no held-out answers stored.',
              '- Capability implementations (retrieval, proposal, native verification, reconciliation) remain external Python harness code; frozen HRL contract planner schedules operations and frozen HRL Frontier selects; no native core hypothesis-generation claim.',
              '- No training, no external LLM, no internet; historical checkpoints/core read-only; human semantical audit pending; promotion `NONE`.', '']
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
    bindings = load_memory_journal(args.memory_journal)
    probes = build_memory_probes()
    metrics = evaluate_memory_probes(
        core, model, probes, bindings, select_objective, _native_evaluate)
    write(args.out / 'reload-results.json', dict(memory=metrics))
    checkpoint_unchanged = sha(Path(info['path'])) == info['sha256']
    historical_unchanged = bool(core.unchanged())
    return dict(
        status='RELOAD_EVAL', pid=os.getpid(),
        checkpoint=info, checkpoint_unchanged=checkpoint_unchanged,
        historical_unchanged=historical_unchanged,
        metrics=dict(memory=metrics), bindings_loaded=len(bindings))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--mode', choices=('all', 'reload-eval'), default='all')
    parser.add_argument('--device', choices=('cuda', 'cpu'), default='cuda')
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--fit-dir', type=Path, default=DEFAULT_FIT)
    parser.add_argument('--checkpoints', type=Path, default=None)
    parser.add_argument('--hrl-seed', type=int, default=144001)
    parser.add_argument('--memory-journal', type=Path)
    parser.add_argument('--child', action='store_true', help=argparse.SUPPRESS)
    args = parser.parse_args()
    path = args.out.resolve()
    if HERE / 'runs' not in path.parents:
        parser.error('--out must be a child of NEXUS-144B/runs')
    args.out = path
    args.fit_dir = args.fit_dir.resolve()
    if args.memory_journal is not None:
        args.memory_journal = args.memory_journal.resolve()
    if args.mode == 'reload-eval' and args.memory_journal is None:
        parser.error('reload-eval requires --memory-journal')
    from study091r4 import setup
    args.out.mkdir(parents=True, exist_ok=False)
    emit = log(args.out, True)
    if args.mode == 'reload-eval':
        result = reload_eval(args, emit)
        write(args.out / 'summary.json', result)
        emit('DONE', status=result['status'], folder=str(args.out))
        return 0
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
        inventory = build_inventory(ROOT, args.fit_dir)
        write(args.out / 'inventory.json', inventory)
        write_inventory_report(args.out / 'INVENTORY_STEP_A.md', inventory)
        emit('STEP_A', components=inventory.get('component_count'),
             all_components_present=inventory.get('all_components_present'),
             all_markers_ok=inventory.get('all_markers_ok'),
             all_checkpoints_unchanged=inventory.get('all_checkpoints_unchanged'))
        streams = build_streams()
        evidence_query_probes = build_evidence_query_probes()
        memory_seed = build_memory_seed_episodes()
        memory_probes = build_memory_probes()
        write(args.out / 'probes.json', dict(
            streams=streams,
            evidence_query_probes=evidence_query_probes,
            memory_seed=memory_seed,
            memory_probes=memory_probes))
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
                    previous=previous, seed_base=144001,
                    stage_index=stage_index)
                outcome = planned['result']
                planner_calls_total += int(planned['controller_calls'])
                checks = dict(
                    status=(outcome['status'] == stage['expected_status']),
                    effects=(outcome['compatible_effects']
                             == sorted(stage['expected_effects'])),
                    surfaces=(outcome['compatible_surfaces']
                              == sorted(stage['expected_surfaces'])),
                    committed=(bool(outcome.get('committed'))
                               == bool(stage['expected_committed'])),
                    retracted=(bool(outcome.get('retracted'))
                               == bool(stage['expected_retracted'])),
                )
                retrieved_candidates = sorted({
                    fact.get('attribute' if stream['role'] == 'attribute'
                             else 'item')
                    for observation in observations
                    for fact in observation.get('world', [])
                    if fact.get('op') == 'init'
                })
                trace = dict(
                    stage=stage['id'], stream=stream['id'],
                    surface=stream['surface'], role=stream['role'],
                    observation_count=len(observations),
                    observation_ids=[obs.get('id') for obs in observations],
                    retrieved_candidates=retrieved_candidates,
                    expected_status=stage['expected_status'],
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
                emit('STAGE', stage_id=stage['id'], role=stream['role'],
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
                final_entries[stream['surface']] = make_journal_entry(
                    final_result)
        save_evidence_journal(
            args.out / 'evidence-hypotheses.json', final_entries)
        write(args.out / 'stages.json', dict(stages=stage_traces))
        evidence_queries = evaluate_evidence_queries(
            core, model, evidence_query_probes, final_entries,
            select_objective, _native_evaluate, 'induced')
        write(args.out / 'evidence-query-results.json', evidence_queries)
        evidence_records = {row['id']: row
                            for row in evidence_queries['records']}
        evidence_queries_ok = bool(
            (evidence_records.get('q-vora-pears') or {}).get('status')
            == 'no_commitment'
            and bool((evidence_records.get('q-shen-cups') or {})
                     .get('answer_correct')))
        # Persistent lexical memory phase (explicit definitions -> binding140).
        bindings, outcomes = acquire_memory_bindings(
            memory_seed, model, core, select_objective, _native_evaluate)
        memory_acquisition_ok = all(
            outcome.get('status') == 'bound'
            and outcome.get('target') == episode['expected_target']
            for episode, outcome in zip(memory_seed, outcomes))
        save_memory_journal(args.out / 'memory-bindings.json', bindings)
        memory_before = evaluate_memory_probes(
            core, model, memory_probes, bindings, select_objective,
            _native_evaluate)
        memory_before_ok = bool(
            memory_before['overall']['answer_correct']
            == memory_before['overall']['total'])
        # Cold reload child.
        cold = args.out / 'cold-reload'
        command = [
            sys.executable, '-u', '-B', str(HERE / 'run.py'),
            '--mode', 'reload-eval', '--device', args.device,
            '--fit-dir', str(args.fit_dir),
            '--memory-journal',
            str((args.out / 'memory-bindings.json').resolve()),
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
        memory_after = (cold_summary.get('metrics') or {}).get('memory')
        memory_after_ok = bool(
            memory_after
            and memory_after['overall']['answer_correct']
            == memory_after['overall']['total'])
        # Native access/retention gates.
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
            for collection in (final_entries, bindings)
            for entry in collection.values() for key in entry)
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
            stage_effects_match=all(t['checks']['effects'] for t in stage_traces),
            stage_surfaces_match=all(t['checks']['surfaces'] for t in stage_traces),
            stage_committed_match=all(t['checks']['committed'] for t in stage_traces),
            stage_retracted_match=all(t['checks']['retracted'] for t in stage_traces),
            evidence_queries_ok=evidence_queries_ok,
            memory_acquisition_ok=memory_acquisition_ok,
            memory_before_ok=memory_before_ok,
            memory_after_ok=memory_after_ok,
            cold_reload_pid_fresh=bool(
                cold_summary.get('pid') not in (None, os.getpid())),
            cold_reload_checkpoint_unchanged=cold_summary.get(
                'checkpoint_unchanged'),
            cold_reload_historical_unchanged=cold_summary.get(
                'historical_unchanged'),
            journal_no_answer_keys=journal_no_answer_keys,
        )
        attribution = dict(
            hypothesis_source_evidence=('retrieved from public observation '
                                        'worlds (attribute/item values present '
                                        'in observed inventory facts), not a '
                                        'fixed role enumeration'),
            hypothesis_source_memory=('explicit-definition aliases acquired via '
                                      'NEXUS-140 binding and retrieved from '
                                      'isolated journal before/after reload'),
            loop_planner=('frozen HRL contract planner (nexus021r1.graph + '
                          'composer.paths) schedules retrieve -> propose -> '
                          'native verify -> select/reconcile'),
            selection_owner='frozen FrozenFrontierEngine via LocalRelationalSelector',
            native_execution='frozen direct-frozen model + native VM/Frontier',
            capability_implementation=('external Python harness; no claim of '
                                       'native core hypothesis generation'),
            planner_calls_total=planner_calls_total,
            frontier_calls_total=hrl_calls_total,
            note=('Bounded integration of existing binding/memory/HRL/VM '
                  'mechanisms; still structured evidence, not open-world '
                  'natural conversation extraction.'),
        )
        result.update(
            status='DIAGNOSTIC',
            inventory=dict(
                component_count=inventory.get('component_count'),
                all_components_present=inventory.get('all_components_present'),
                all_markers_ok=inventory.get('all_markers_ok'),
                all_checkpoints_unchanged=inventory.get('all_checkpoints_unchanged'),
                direct_frozen=inventory.get('direct_frozen')),
            checkpoint=info,
            checkpoint_unchanged=checkpoint_unchanged,
            historical_unchanged=historical_unchanged,
            checkpoints=checkpoints,
            hrl_config=config,
            hrl_calls_total=hrl_calls_total,
            planner_calls_total=planner_calls_total,
            stages=stage_traces,
            evidence_queries=evidence_queries,
            induced_journal=final_entries,
            memory=dict(
                acquisition=outcomes,
                bindings={key: value.get('target')
                          for key, value in bindings.items()},
                before=memory_before,
                after=memory_after,
                bindings_loaded=cold_summary.get('bindings_loaded')),
            cold_reload=dict(
                pid=cold_summary.get('pid'),
                checkpoint_unchanged=cold_summary.get('checkpoint_unchanged'),
                historical_unchanged=cold_summary.get('historical_unchanged'),
                bindings_loaded=cold_summary.get('bindings_loaded')),
            attribution=attribution,
            native_access_total=len(tests),
            native_access_passed=sum(1 for test in tests
                                     if test.get('passed')),
            native_access_failed=[test.get('id') for test in tests
                                  if not test.get('passed')],
            retention=retention,
            retention_match=retention_match,
            gates=gates,
            note=('NEXUS-144B bounded autonomous-hypothesis loop with '
                  'retrieval-driven candidates, HRL planner/selection, '
                  'persistent memory and cold reload; no training; no LLM; '
                  'no internet; promotion NONE.'))
        emit('EVALUATED', gates=gates,
             planner_calls=planner_calls_total,
             frontier_calls=hrl_calls_total,
             memory_bindings=sorted(bindings))
    except Exception:
        result.update(status='FAIL', error=traceback.format_exc())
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
