"""NEXUS-142R2 owner entry: progressive evidence differentiation + attribution.

R2 fix:
- `maves-obs-1` observed final is now 9 (initial 7 + quantity 2), fixing the
  R1 probe arithmetic typo (10) that made stage 2 inconsistent instead of the
  intended confirmation of `add({gets,receives})` and prevented stage-3
  retraction from firing.
- Includes R1 fixes: diagnostics field `stage_id` (no `emit` keyword collision)
  and archive reused files by relative path (no duplicate zip names).

All NEXUS-142 progressive/inventory modules are reused read-only; NEXUS-142
and NEXUS-142R1 are not modified and their failed/inconclusive runs remain
preserved.

Step A: read-only inventory + explicit NEXUS-141 attribution/competence audit.
Stages: unknown verbs receive cumulative observations; provisional hypotheses
are narrowed, confirmed, or retracted when contradicting evidence arrives.
Two arms compare operation scheduling:
- external: Python runs probe -> reconcile -> finalize directly;
- hrl_planned: the frozen HRL contract planner (nexus021r1.graph +
  native composer.paths) selects the same capability operations.
In both arms candidate enumeration/update logic remains external capability
code; the native core/model executes/verifies natively.  No claim that native
HRL generated hypotheses.
Queries: provisional vs final journal and cold reload; maves query must be
refused after contradiction; vorns queries use the consistent final journal.

Read-only direct-frozen NEXUS-136R4 checkpoint. No training/LLM/internet.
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
    'NEXUS-142R2', 'NEXUS-142R1', 'NEXUS-142', 'NEXUS-141', 'NEXUS-140',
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
from probes142 import build_streams, build_query_probes
from inventory142 import (
    run_inventory, write_inventory_report, COMPETENCE_AUDIT,
    ATTRIBUTION_AUDIT,
)
from progressive142 import (
    run_external_stage, run_hrl_planned_stage, CATALOG,
    journal_from_stage, save_progressive_journal, load_progressive_journal,
)
from induce141 import (
    KNOWN_ACTION_SURFACES, evaluate_query_probes,
)
from train136 import restore, select_objective, _native_evaluate


VERSION = 'NEXUS-142R2'
DEFAULT_FIT = ROOT / 'NEXUS-136R4/runs/concept-acquisition-v1'
CHECKPOINT_REL = Path('arms/direct-frozen/step-2048.pt')
ARMS = (
    'concept_first-frozen', 'concept_first-trainable',
    'direct-frozen', 'direct-trainable',
)
STEPS = (256, 512, 1024, 2048)
REUSED_FILES = (
    ROOT / 'NEXUS-142/progressive142.py',
    ROOT / 'NEXUS-142/inventory142.py',
    ROOT / 'NEXUS-141/induce141.py',
    ROOT / 'NEXUS-141/probes141.py',
    ROOT / 'NEXUS-140/inventory140.py',
    ROOT / 'NEXUS-139/inventory139.py',
    ROOT / 'NEXUS-139/binding139.py',
    ROOT / 'nexus021r1.py',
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


def _query_block(lines, title, metrics):
    if not metrics:
        return
    overall = metrics.get('overall') or {}
    records = metrics.get('records') or []
    no_commitment = sum(1 for row in records
                        if row.get('status') == 'no_commitment')
    lines += [f'## {title}', '',
              f"- Objective exact: {overall.get('objective_exact', 0)}/{overall.get('total', 0)}",
              f"- Action objective exact: {overall.get('action_objective_exact', 0)}/{overall.get('total', 0)}",
              f"- Native executed: {overall.get('native_executed', 0)}/{overall.get('total', 0)}",
              f"- Answer correct: {overall.get('answer_correct', 0)}/{overall.get('total', 0)}",
              f"- No commitment: {no_commitment}/{overall.get('total', 0)}", '']
    lines += ['| Probe | Category | Status | Expanded action | Action exact | Query exact | Hypothesis answers | Consensus | Expected | Correct |',
              '|---|---|---|---|---:|---:|---|---:|---:|---:|']
    for row in records:
        lines.append(
            f"| `{row.get('id')}` | {row.get('category')} | "
            f"`{row.get('status')}` | `{row.get('expanded_action')}` | "
            f"{row.get('action_objective_exact')} | "
            f"{row.get('query_objective_exact')} | "
            f"`{row.get('hypothesis_answers')}` | "
            f"`{row.get('consensus_answer')}` | "
            f"`{row.get('expected_answer')}` | "
            f"{row.get('answer_correct')} |")
    lines.append('')


def report(folder, data):
    lines = [f"# {VERSION} — {data.get('status')}", '',
             'Production promotion — none.',
             'Progressive evidence differentiation with cumulative hypothesis revision and explicit pipeline-vs-HRL attribution control, on direct-frozen NEXUS-136R4.',
             'Read-only model/checkpoint; isolated progressive journal; no training; no external LLM; no internet.',
             f"promotion — `{data.get('promotion', 'NONE')}`.", '']
    if data.get('error'):
        lines += ['## Error', '', '```text', data['error'], '```', '']
    inventory = data.get('inventory') or {}
    if inventory:
        lines += ['## Step A — inventory and audits', '',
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
    gates = data.get('gates') or {}
    if gates:
        lines += ['## Integrity, stage and attribution gates', '',
                  f"- Historical core unchanged: `{gates.get('historical_core_unchanged')}`",
                  f"- All 16 checkpoint sidecars intact: `{gates.get('checkpoint_integrity')}`",
                  f"- NEXUS-090R1 access: `{data.get('native_access_passed', 0)}`/`{data.get('native_access_total', 0)}`",
                  f"- Native retention match: `{data.get('retention_match')}`",
                  f"- Stage status expectations matched: `{gates.get('stage_status_match')}`",
                  f"- Stage effect expectations matched: `{gates.get('stage_effects_match')}`",
                  f"- Stage surface-set expectations matched: `{gates.get('stage_surfaces_match')}`",
                  f"- Stage commit expectations matched: `{gates.get('stage_committed_match')}`",
                  f"- Stage retraction expectations matched: `{gates.get('stage_retracted_match')}`",
                  f"- External and HRL-planned arm results identical on all stages: `{gates.get('arms_match_all')}`",
                  f"- HRL contract planner invoked (controller calls > 0): `{gates.get('hrl_planner_invoked')}`",
                  f"- External arm controller calls == 0: `{gates.get('external_arm_no_controller_calls')}`",
                  f"- Recency-only control diverged as expected: `{gates.get('recency_control_matches')}`",
                  f"- Provisional maves query answered before contradiction: `{gates.get('provisional_maves_answered')}`",
                  f"- Final maves query refused after contradiction: `{gates.get('final_maves_no_commitment')}`",
                  f"- Final vorns queries correct: `{gates.get('final_vorns_correct')}`",
                  f"- Journal contains no answer/expected keys: `{gates.get('journal_no_answer_keys')}`", '']
    stages = data.get('stages') or []
    if stages:
        lines += ['## Progressive evidence stages', '',
                  '| Stage | Word | Obs | Expected status | Status | Compatible surfaces | Effects | Committed | Retracted | Arms match | HRL calls | External calls |',
                  '|---|---|---:|---|---|---|---|---:|---:|---:|---:|---:|']
        for item in stages:
            result = item.get('result') or {}
            lines.append(
                f"| {item.get('stage')} | `{item.get('surface')}` | "
                f"{item.get('observation_count')} | "
                f"`{item.get('expected_status')}` | `{result.get('status')}` | "
                f"`{result.get('compatible_surfaces')}` | "
                f"`{result.get('compatible_effects')}` | "
                f"{result.get('committed')} | {result.get('retracted')} | "
                f"{item.get('arms_match')} | "
                f"{(item.get('hrl_planned') or {}).get('controller_calls')} | "
                f"{(item.get('external') or {}).get('controller_calls')} |")
        lines.append('')
        for item in stages:
            observations = item.get('observations') or []
            if not observations:
                continue
            lines += [f"### Evidence at `{item.get('stage')}`", '',
                      '| Obs | Action utterance | Initial state | Observed final |',
                      '|---|---|---|---:|']
            for observation in observations:
                lines.append(
                    f"| {observation.get('id')} | "
                    f"`{observation.get('action_text')}` | "
                    f"`{observation.get('initial_world')}` | "
                    f"{observation.get('observed_final')} |")
            lines.append('')
    recency = data.get('recency_control') or {}
    if recency:
        lines += ['## Recency-only control (maves final contradictory observation only)', '',
                  f"- Result: `{recency.get('result')}`",
                  f"- Matches expected recency-only flip: `{recency.get('matches')}`", '']
    queries = data.get('queries') or {}
    if queries:
        _query_block(lines, 'Held-out queries — baseline (no induction)',
                     queries.get('baseline'))
        _query_block(lines, 'Held-out queries — provisional stage-2 maves hypotheses',
                     queries.get('provisional'))
        _query_block(lines, 'Held-out queries — final journal before cold reload',
                     queries.get('final_before'))
        _query_block(lines, 'Held-out queries — final journal after cold reload',
                     queries.get('final_after'))
    attribution = data.get('attribution') or {}
    if attribution:
        lines += ['## Attribution audit (pipeline vs native HRL)', '']
        for key, value in attribution.items():
            lines.append(f'- **{key}**: {value}')
        lines.append('')
    lines += ['## Scope and limits', '',
              '- Evidence remains structured independent observations (initial state + action utterance + observed final quantity); unconstrained natural-conversation evidence extraction is NOT demonstrated.',
              '- Available native action lexicon represents only quantity add/sub effects (`gets`/`receives`, `loses`/`eats`); illustrative buy/find/pay hypotheses are not represented and are not tested.',
              '- Compatible hypotheses are retained as non-exclusive alternatives; effect class resolves only when all compatible hypotheses agree.',
              '- Hypothesis enumeration and hypothesis-set updates are external Python capability code in both arms; the HRL contract planner schedules operations in the `hrl_planned` arm, and the frozen native model/VM executes and verifies. Native HRL hypothesis generation is NOT claimed.',
              '- `maves` final contradictory evidence retracts the provisional add commitment; recency-only control shows the expected unsafe flip, while cumulative evidence refuses.',
              '- No training, no external LLM, no internet; all checkpoints read-only; human semantic audit remains pending; `promotion` remains `NONE`.', '']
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
    induced = load_progressive_journal(args.induced_journal)
    probes = build_query_probes()
    metrics = evaluate_query_probes(
        core, model, probes, induced, select_objective, _native_evaluate,
        'induced')
    write(args.out / 'reload-results.json', dict(induced=metrics))
    checkpoint_unchanged = sha(Path(info['path'])) == info['sha256']
    historical_unchanged = bool(core.unchanged())
    return dict(
        status='RELOAD_EVAL', pid=os.getpid(),
        checkpoint=info, checkpoint_unchanged=checkpoint_unchanged,
        historical_unchanged=historical_unchanged,
        metrics=dict(induced=metrics), journal_loaded=len(induced))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--mode', choices=('all', 'reload-eval'), default='all')
    parser.add_argument('--device', choices=('cuda', 'cpu'), default='cuda')
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--fit-dir', type=Path, default=DEFAULT_FIT)
    parser.add_argument('--induced-journal', type=Path)
    parser.add_argument('--child', action='store_true', help=argparse.SUPPRESS)
    args = parser.parse_args()
    path = args.out.resolve()
    if HERE / 'runs' not in path.parents:
        parser.error('--out must be a child of NEXUS-142R2/runs')
    args.out = path
    args.fit_dir = args.fit_dir.resolve()
    if args.induced_journal is not None:
        args.induced_journal = args.induced_journal.resolve()
    if args.mode == 'reload-eval' and args.induced_journal is None:
        parser.error('reload-eval requires --induced-journal')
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
        inventory = run_inventory(ROOT, args.fit_dir)
        write(args.out / 'inventory.json', inventory)
        write_inventory_report(args.out / 'INVENTORY_STEP_A.md', inventory)
        emit('STEP_A', components=len(inventory['components']),
             all_components_present=inventory['all_components_present'],
             all_markers_ok=inventory['all_markers_ok'],
             all_checkpoints_unchanged=inventory['all_checkpoints_unchanged'])
        streams = build_streams()
        query_probes = build_query_probes()
        write(args.out / 'probes.json', dict(
            streams=streams, query_probes=query_probes))
        release, core, base, lexical, family, head = setup(args.device)
        model, info = _load_direct_frozen(core, args.fit_dir)
        emit('CHECKPOINT', checkpoint=info)
        # Progressive stages on both arms.
        stage_traces = []
        stage_results = {}
        hrl_controller_calls_total = 0
        external_controller_calls_total = 0
        for stream in streams:
            previous = None
            for stage in stream['stages']:
                observations = stream['observations'][:stage['count']]
                state = dict(
                    surface=stream['surface'],
                    observations=observations,
                    hypothesis_space=list(KNOWN_ACTION_SURFACES),
                    previous=previous)
                external = run_external_stage(
                    state, model, core, select_objective, _native_evaluate)
                hrl_planned = run_hrl_planned_stage(
                    state, model, core, select_objective, _native_evaluate,
                    seed_base=142000, stage_index=len(stage_traces))
                arms_match = external['result'] == hrl_planned['result']
                outcome = external['result']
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
                trace = dict(
                    stage=stage['id'], stream=stream['id'],
                    surface=stream['surface'],
                    observation_count=len(observations),
                    observations=[
                        dict(id=obs.get('id'),
                             action_text=obs.get('action_text'),
                             initial_world=obs.get('initial_world'),
                             observed_final=obs.get('observed_final'))
                        for obs in observations],
                    expected_status=stage['expected_status'],
                    expected_effects=list(stage['expected_effects']),
                    expected_surfaces=list(stage['expected_surfaces']),
                    expected_committed=bool(stage['expected_committed']),
                    expected_retracted=bool(stage['expected_retracted']),
                    result=outcome,
                    external=dict(controller_calls=external['controller_calls'],
                                  events=external['events']),
                    hrl_planned=dict(
                        controller_calls=hrl_planned['controller_calls'],
                        events=hrl_planned['events']),
                    arms_match=arms_match, checks=checks)
                stage_traces.append(trace)
                stage_results[stage['id']] = outcome
                previous = outcome
                hrl_controller_calls_total += hrl_planned['controller_calls']
                external_controller_calls_total += external['controller_calls']
                emit('STAGE', stage_id=stage['id'],
                     status=outcome['status'],
                     compatible_surfaces=outcome['compatible_surfaces'],
                     compatible_effects=outcome['compatible_effects'],
                     committed=outcome.get('committed'),
                     retracted=outcome.get('retracted'),
                     arms_match=arms_match,
                     hrl_controller_calls=hrl_planned['controller_calls'])
        # Recency-only causal control on maves contradictory evidence.
        maves_stream = next(s for s in streams if s['id'] == 'maves')
        recency_obs = [maves_stream['observations'][-1]]
        recency_state = dict(
            surface='maves', observations=recency_obs,
            hypothesis_space=list(KNOWN_ACTION_SURFACES), previous=None)
        recency_outcome = run_external_stage(
            recency_state, model, core, select_objective, _native_evaluate)
        recency_result = recency_outcome['result']
        recency_matches = bool(
            recency_result['status'] == 'effect_resolved'
            and recency_result['compatible_effects'] == ['sub']
            and recency_result['compatible_surfaces'] == ['eats', 'loses'])
        recency_trace = dict(
            observations=[dict(
                id=recency_obs[0].get('id'),
                action_text=recency_obs[0].get('action_text'),
                initial_world=recency_obs[0].get('initial_world'),
                observed_final=recency_obs[0].get('observed_final'))],
            result=recency_result, matches=recency_matches)
        # Final journal only keeps final effect_resolved streams.
        final_entries = {}
        for stream in streams:
            last_stage_id = stream['stages'][-1]['id']
            final_result = stage_results.get(last_stage_id)
            if final_result and final_result.get('effect_resolved'):
                final_entries[stream['surface']] = journal_from_stage(
                    final_result)
        provisional_entries = {}
        maves_stage2 = stage_results.get('maves-stage-2')
        if maves_stage2 and maves_stage2.get('effect_resolved'):
            provisional_entries['maves'] = journal_from_stage(maves_stage2)
        vorns_final = stage_results.get('vorns-stage-3')
        if vorns_final and vorns_final.get('effect_resolved'):
            provisional_entries['vorns'] = journal_from_stage(vorns_final)
        save_progressive_journal(
            args.out / 'induced-journal.json', final_entries)
        write(args.out / 'stages.json', dict(
            stages=stage_traces, recency_control=recency_trace))
        # Query evaluation.
        baseline = evaluate_query_probes(
            core, model, query_probes, {}, select_objective,
            _native_evaluate, 'baseline')
        provisional = evaluate_query_probes(
            core, model, query_probes, provisional_entries,
            select_objective, _native_evaluate, 'induced')
        final_before = evaluate_query_probes(
            core, model, query_probes, final_entries,
            select_objective, _native_evaluate, 'induced')
        write(args.out / 'query-results.json', dict(
            baseline=baseline, provisional=provisional,
            final_before=final_before))
        provisional_records = {row['id']: row
                               for row in provisional['records']}
        final_records = {row['id']: row
                         for row in final_before['records']}
        provisional_maves_answered = bool(
            (provisional_records.get('q-maves-provisional') or {})
            .get('answer_correct'))
        final_maves_no_commitment = bool(
            (final_records.get('q-maves-provisional') or {})
            .get('status') == 'no_commitment'
            and (final_records.get('q-maves-provisional') or {})
            .get('consensus_answer') is None)
        final_vorns_correct = all(
            bool((final_records.get(qid) or {}).get('answer_correct'))
            for qid in ('q-vorns-pens', 'q-vorns-initial',
                        'q-vorns-apples'))
        # Cold reload in fresh child process using only final journal.
        cold = args.out / 'cold-reload'
        command = [
            sys.executable, '-u', '-B', str(HERE / 'run.py'),
            '--mode', 'reload-eval', '--device', args.device,
            '--fit-dir', str(args.fit_dir),
            '--induced-journal',
            str((args.out / 'induced-journal.json').resolve()),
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
        final_after = (cold_summary.get('metrics') or {}).get('induced')
        # Native access / retention gates.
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
        stage_status_match = all(t['checks']['status']
                                 for t in stage_traces)
        stage_effects_match = all(t['checks']['effects']
                                  for t in stage_traces)
        stage_surfaces_match = all(t['checks']['surfaces']
                                   for t in stage_traces)
        stage_committed_match = all(t['checks']['committed']
                                    for t in stage_traces)
        stage_retracted_match = all(t['checks']['retracted']
                                    for t in stage_traces)
        arms_match_all = all(t['arms_match'] for t in stage_traces)
        gates = dict(
            all_components_present=inventory['all_components_present'],
            all_interface_markers=inventory['all_markers_ok'],
            checkpoint_integrity=bool(checkpoint_integrity and checkpoint_unchanged),
            historical_core_unchanged=historical_unchanged,
            native_access_regressions=native_access_pass,
            native_retention=retention_match,
            stage_status_match=stage_status_match,
            stage_effects_match=stage_effects_match,
            stage_surfaces_match=stage_surfaces_match,
            stage_committed_match=stage_committed_match,
            stage_retracted_match=stage_retracted_match,
            arms_match_all=arms_match_all,
            hrl_planner_invoked=bool(hrl_controller_calls_total > 0),
            external_arm_no_controller_calls=bool(
                external_controller_calls_total == 0),
            recency_control_matches=recency_matches,
            provisional_maves_answered=provisional_maves_answered,
            final_maves_no_commitment=final_maves_no_commitment,
            final_vorns_correct=final_vorns_correct,
            journal_no_answer_keys=journal_no_answer_keys,
            cold_reload_pid=(cold_summary.get('pid') not in (None, os.getpid())),
            cold_reload_checkpoint_unchanged=cold_summary.get('checkpoint_unchanged'),
            cold_reload_historical_unchanged=cold_summary.get('historical_unchanged'),
        )
        attribution = dict(
            hypothesis_enumeration_owner='external_python_capability_code',
            native_hrl_did_hypothesis_enumeration=False,
            native_hrl_role=('contract planner schedules probe -> reconcile -> '
                             'finalize in hrl_planned arm; frozen native model/VM '
                             'executes and verifies candidates in both arms'),
            external_arm_controller_calls=external_controller_calls_total,
            hrl_planned_arm_controller_calls=hrl_controller_calls_total,
            stage_count=len(stage_traces),
            arms_result_match_all=arms_match_all,
            nexus141_audit=ATTRIBUTION_AUDIT,
            competence_audit=COMPETENCE_AUDIT,
            note=('Pipeline demonstrates progressive evidence differentiation '
                  'and retraction; native cognitive-core hypothesis generation '
                  'is NOT demonstrated.'),
        )
        result.update(
            status='DIAGNOSTIC',
            inventory=dict(
                all_components_present=inventory['all_components_present'],
                all_markers_ok=inventory['all_markers_ok'],
                all_checkpoints_unchanged=inventory['all_checkpoints_unchanged'],
                direct_frozen=inventory['direct_frozen'],
                components=inventory['components'],
                competence_audit=COMPETENCE_AUDIT,
                attribution_audit=ATTRIBUTION_AUDIT),
            checkpoint=info,
            checkpoint_unchanged=checkpoint_unchanged,
            historical_unchanged=historical_unchanged,
            checkpoints=checkpoints,
            stages=stage_traces,
            recency_control=recency_trace,
            induced_journal=final_entries,
            queries=dict(
                baseline=baseline, provisional=provisional,
                final_before=final_before, final_after=final_after),
            attribution=attribution,
            cold_reload=dict(
                pid=cold_summary.get('pid'),
                checkpoint_unchanged=cold_summary.get('checkpoint_unchanged'),
                historical_unchanged=cold_summary.get('historical_unchanged'),
                journal_loaded=cold_summary.get('journal_loaded')),
            native_access_total=len(tests),
            native_access_passed=sum(1 for test in tests
                                     if test.get('passed')),
            native_access_failed=[test.get('id') for test in tests
                                  if not test.get('passed')],
            retention=retention,
            retention_match=retention_match,
            gates=gates,
            note=('NEXUS-142R2 progressive evidence differentiation and '
                  'pipeline/HRL attribution control with direct-frozen '
                  'NEXUS-136R4; no training; no LLM; no internet; '
                  'promotion NONE.'))
        emit('EVALUATED', gates=gates,
             journal_words=sorted(final_entries),
             hrl_controller_calls=hrl_controller_calls_total)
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
