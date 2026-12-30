"""NEXUS-143 owner entry: progressive semantic differentiation across roles.

Step A: read-only inventory + role/attribution audit (reuses NEXUS-142 wrapper).
Stages:
- `zorb` (attribute): underdetermined -> partial {blue,green} -> resolved_unique
  {blue} -> contradictory observation -> inconsistent + retracted;
- `quill` (item): underdetermined -> partial {boxes,cups} -> resolved_unique
  {cups} -> confirmed {cups} (retained);
- `blims` (action): underdetermined -> effect_resolved add {gets,receives} ->
  confirmed -> contradictory observation -> inconsistent + retracted; shows
  synonymy ceiling.
Queries: stage-1 partial hypotheses diverge -> no commitment; stage-2 unique
hypotheses answer correctly; final journal refuses retracted zorb and keeps
quill; cold reload uses final journal only.

External Python capability code enumerates/updates hypotheses; frozen model
parses substituted utterances; native VM executes/verifies. No claim of native
HRL hypothesis generation. Read-only direct-frozen NEXUS-136R4 checkpoint.
No training/LLM/internet; promotion NONE.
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
    'NEXUS-143', 'NEXUS-142R2', 'NEXUS-142R1', 'NEXUS-142', 'NEXUS-141',
    'NEXUS-140', 'NEXUS-139R1', 'NEXUS-139', 'NEXUS-136R4', 'NEXUS-136R3',
    'NEXUS-136R2', 'NEXUS-136R1', 'NEXUS-136', 'NEXUS-135', 'NEXUS-134',
    'NEXUS-133R1', 'NEXUS-133', 'NEXUS-132', 'NEXUS-118R1', 'NEXUS-118',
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
from probes143 import build_streams, build_query_probes
from inventory143 import (
    run_inventory, write_inventory_report, ROLE_AUDIT,
)
from induce143 import (
    induce_stage, journal_entry, save_journal, load_journal,
    evaluate_query_probes, ATTRIBUTE_SURFACES, ITEM_SURFACES, ACTION_SURFACES,
)
from train136 import restore, select_objective, _native_evaluate


VERSION = 'NEXUS-143'
DEFAULT_FIT = ROOT / 'NEXUS-136R4/runs/concept-acquisition-v1'
CHECKPOINT_REL = Path('arms/direct-frozen/step-2048.pt')
ARMS = (
    'concept_first-frozen', 'concept_first-trainable',
    'direct-frozen', 'direct-trainable',
)
STEPS = (256, 512, 1024, 2048)
REUSED_FILES = (
    ROOT / 'NEXUS-142/inventory142.py',
    ROOT / 'NEXUS-141/inventory141.py',
    ROOT / 'NEXUS-141/induce141.py',
    ROOT / 'NEXUS-140/inventory140.py',
    ROOT / 'NEXUS-139/inventory139.py',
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
    lines += [f'## {title}', '',
              f"- Objective exact: {overall.get('objective_exact', 0)}/{overall.get('total', 0)}",
              f"- Answer correct: {overall.get('answer_correct', 0)}/{overall.get('total', 0)}",
              f"- No commitment: {overall.get('no_commitment', 0)}/{overall.get('total', 0)}", '']
    lines += ['| Probe | Category | Role | Status | Expanded query | Hypothesis answers | Consensus | Expected | Correct |',
              '|---|---|---|---|---|---|---:|---:|---:|']
    for row in records:
        lines.append(
            f"| `{row.get('id')}` | {row.get('category')} | "
            f"{row.get('role')} | `{row.get('status')}` | "
            f"`{row.get('expanded_query')}` | "
            f"`{row.get('hypothesis_answers')}` | "
            f"`{row.get('consensus_answer')}` | "
            f"`{row.get('expected_answer')}` | "
            f"{row.get('answer_correct')} |")
    lines.append('')


def report(folder, data):
    lines = [f"# {VERSION} — {data.get('status')}", '',
             'Production promotion — none.',
             'Progressive semantic differentiation across attribute, item and action roles with cumulative revision/retraction, on direct-frozen NEXUS-136R4.',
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
        lines += ['## Integrity, stage and query gates', '',
                  f"- Historical core unchanged: `{gates.get('historical_core_unchanged')}`",
                  f"- All 16 checkpoint sidecars intact: `{gates.get('checkpoint_integrity')}`",
                  f"- NEXUS-090R1 access: `{data.get('native_access_passed', 0)}`/`{data.get('native_access_total', 0)}`",
                  f"- Native retention match: `{data.get('retention_match')}`",
                  f"- Stage status expectations matched: `{gates.get('stage_status_match')}`",
                  f"- Stage effect expectations matched: `{gates.get('stage_effects_match')}`",
                  f"- Stage surface-set expectations matched: `{gates.get('stage_surfaces_match')}`",
                  f"- Stage commit expectations matched: `{gates.get('stage_committed_match')}`",
                  f"- Stage retraction expectations matched: `{gates.get('stage_retracted_match')}`",
                  f"- Recency-only controls matched expected flips: `{gates.get('recency_controls_match')}`",
                  f"- Stage-1 partial hypotheses diverged (no forced answer): `{gates.get('stage1_partial_divergence')}`",
                  f"- Stage-2 resolved hypotheses answered both queries: `{gates.get('stage2_queries_correct')}`",
                  f"- Final retracted word refused: `{gates.get('final_retracted_word_refused')}`",
                  f"- Final retained word query correct: `{gates.get('final_retained_query_correct')}`",
                  f"- Cold reload matches final expectations: `{gates.get('cold_reload_matches_final')}`",
                  f"- Journal contains no answer/expected keys: `{gates.get('journal_no_answer_keys')}`", '']
    stages = data.get('stages') or []
    if stages:
        lines += ['## Progressive evidence stages', '',
                  '| Stage | Word | Role | Obs | Expected status | Status | Compatible surfaces | Effects | Committed | Retracted |',
                  '|---|---|---|---:|---|---|---|---|---:|---:|']
        for item in stages:
            result = item.get('result') or {}
            lines.append(
                f"| {item.get('stage')} | `{item.get('surface')}` | "
                f"{item.get('role')} | {item.get('observation_count')} | "
                f"`{item.get('expected_status')}` | `{result.get('status')}` | "
                f"`{result.get('compatible_surfaces')}` | "
                f"`{result.get('compatible_effects')}` | "
                f"{result.get('committed')} | {result.get('retracted')} |")
        lines.append('')
        for item in stages:
            observations = item.get('observations') or []
            if not observations:
                continue
            lines += [f"### Evidence at `{item.get('stage')}`", '',
                      '| Obs | Query / action utterance | World / initial state | Observed |',
                      '|---|---|---|---:|']
            for observation in observations:
                utterance = (observation.get('query_text')
                             or observation.get('action_text'))
                world = (observation.get('world')
                         if 'world' in observation
                         else observation.get('initial_world'))
                observed = (observation.get('observed_answer')
                            if 'observed_answer' in observation
                            else observation.get('observed_final'))
                lines.append(
                    f"| {observation.get('id')} | `{utterance}` | "
                    f"`{world}` | {observed} |")
            lines.append('')
    recency = data.get('recency_controls') or []
    if recency:
        lines += ['## Recency-only controls', '',
                  '| Stream | Expected surface/effect | Result status | Compatible surfaces | Effects | Matches |',
                  '|---|---|---|---|---|---:|']
        for item in recency:
            result = item.get('result') or {}
            lines.append(
                f"| `{item.get('stream')}` | "
                f"`{item.get('expected_surfaces')}` / "
                f"`{item.get('expected_effects')}` | "
                f"`{result.get('status')}` | "
                f"`{result.get('compatible_surfaces')}` | "
                f"`{result.get('compatible_effects')}` | "
                f"{item.get('matches')} |")
        lines.append('')
    queries = data.get('queries') or {}
    if queries:
        _query_block(lines, 'Held-out queries — baseline (no induction)',
                     queries.get('baseline'))
        _query_block(lines, 'Held-out queries — stage-1 partial hypotheses (should diverge, no forced answer)',
                     queries.get('stage1_partial'))
        _query_block(lines, 'Held-out queries — stage-2 resolved hypotheses',
                     queries.get('stage2_resolved'))
        _query_block(lines, 'Held-out queries — final journal before cold reload',
                     queries.get('final_before'))
        _query_block(lines, 'Held-out queries — final journal after cold reload',
                     queries.get('final_after'))
    attribution = data.get('attribution') or {}
    if attribution:
        lines += ['## Role and attribution audit', '']
        for key, value in attribution.items():
            lines.append(f'- **{key}**: {value}')
        lines.append('')
    lines += ['## Scope and limits', '',
              '- Evidence remains structured independent observations (world/utilization and observed answer/final); unconstrained natural-conversation evidence extraction is NOT demonstrated.',
              '- Hypothesis spaces are the frozen model lexicons: 4 attributes, 6 items, 4 transitive action surfaces. Hypothesis enumeration/update is external Python capability code; frozen model parses substituted utterances and native VM executes/verifies. No native HRL hypothesis generation is claimed.',
              '- Attribute/item native semantics are distinguishable, allowing unique resolution; action synonyms `gets`/`receives` and `loses`/`eats` share native quantity effects, so quantity evidence cannot distinguish lexical synonyms (ceiling reported).',
              '- Stage-1 partial hypotheses are retained and only answer when all compatible hypotheses agree; divergent partial sets produce no commitment.',
              '- `zorb` and `blims` final contradictions retract provisional commitments; `quill` remains resolved in final journal; cold reload uses final journal only.',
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
    induced = load_journal(args.induced_journal)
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
        parser.error('--out must be a child of NEXUS-143/runs')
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
        stage_traces = []
        stage_results = {}
        for stream in streams:
            previous = None
            for stage in stream['stages']:
                observations = stream['observations'][:stage['count']]
                outcome = induce_stage(
                    stream, observations, model, core, select_objective,
                    _native_evaluate, previous=previous)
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
                observation_trace = []
                for observation in observations:
                    if stream['role'] == 'action':
                        observation_trace.append(dict(
                            id=observation.get('id'),
                            action_text=observation.get('action_text'),
                            initial_world=observation.get('initial_world'),
                            observed_final=observation.get('observed_final')))
                    else:
                        observation_trace.append(dict(
                            id=observation.get('id'),
                            query_text=observation.get('query_text'),
                            world=observation.get('world'),
                            observed_answer=observation.get('observed_answer')))
                trace = dict(
                    stage=stage['id'], stream=stream['id'],
                    surface=stream['surface'], role=stream['role'],
                    observation_count=len(observations),
                    observations=observation_trace,
                    expected_status=stage['expected_status'],
                    expected_effects=list(stage['expected_effects']),
                    expected_surfaces=list(stage['expected_surfaces']),
                    expected_committed=bool(stage['expected_committed']),
                    expected_retracted=bool(stage['expected_retracted']),
                    result=outcome, checks=checks)
                stage_traces.append(trace)
                stage_results[stage['id']] = outcome
                previous = outcome
                emit('STAGE', stage_id=stage['id'],
                     role=stream['role'], status=outcome['status'],
                     compatible_surfaces=outcome['compatible_surfaces'],
                     compatible_effects=outcome['compatible_effects'],
                     committed=outcome.get('committed'),
                     retracted=outcome.get('retracted'))
        # Recency-only controls: last contradictory observation alone.
        recency_controls = []
        for stream_id, expected_surfaces, expected_effects in (
            ('zorb', ['green'], []),
            ('blims', ['eats', 'loses'], ['sub']),
        ):
            stream = next(s for s in streams if s['id'] == stream_id)
            outcome = induce_stage(
                stream, [stream['observations'][-1]], model, core,
                select_objective, _native_evaluate, previous=None)
            matches = bool(
                outcome['compatible_surfaces'] == expected_surfaces
                and outcome['compatible_effects'] == expected_effects)
            recency_controls.append(dict(
                stream=stream_id,
                expected_surfaces=expected_surfaces,
                expected_effects=expected_effects,
                result=outcome, matches=matches))
            emit('RECENCY_CONTROL', stream_id=stream_id,
                 status=outcome['status'],
                 surfaces=outcome['compatible_surfaces'],
                 matches=matches)
        # Final journal keeps only final committed/resolved streams.
        final_entries = {}
        for stream in streams:
            last_stage_id = stream['stages'][-1]['id']
            final_result = stage_results.get(last_stage_id)
            if final_result and final_result.get('committed'):
                final_entries[stream['surface']] = journal_entry(final_result)
        save_journal(args.out / 'induced-journal.json', final_entries)
        write(args.out / 'stages.json', dict(
            stages=stage_traces, recency_controls=recency_controls))
        # Query evaluation stages.
        stage1_entries = {}
        stage2_entries = {}
        for stream in streams:
            if stream['role'] not in ('attribute', 'item'):
                continue
            s1 = stage_results.get(stream['id'] + '-stage-1')
            s2 = stage_results.get(stream['id'] + '-stage-2')
            if s1 and s1.get('compatible_surfaces'):
                stage1_entries[stream['surface']] = journal_entry(s1)
            if s2 and s2.get('compatible_surfaces'):
                stage2_entries[stream['surface']] = journal_entry(s2)
        baseline = evaluate_query_probes(
            core, model, query_probes, {}, select_objective,
            _native_evaluate, 'baseline')
        stage1_partial = evaluate_query_probes(
            core, model, query_probes, stage1_entries, select_objective,
            _native_evaluate, 'induced')
        stage2_resolved = evaluate_query_probes(
            core, model, query_probes, stage2_entries, select_objective,
            _native_evaluate, 'induced')
        final_before = evaluate_query_probes(
            core, model, query_probes, final_entries, select_objective,
            _native_evaluate, 'induced')
        write(args.out / 'query-results.json', dict(
            baseline=baseline, stage1_partial=stage1_partial,
            stage2_resolved=stage2_resolved, final_before=final_before))
        stage1_records = {row['id']: row for row in stage1_partial['records']}
        stage2_records = {row['id']: row for row in stage2_resolved['records']}
        final_records = {row['id']: row for row in final_before['records']}
        stage1_partial_divergence = all(
            (stage1_records.get(qid) or {}).get('status')
            == 'hypothesis_divergence'
            and (stage1_records.get(qid) or {}).get('consensus_answer') is None
            and not (stage1_records.get(qid) or {}).get('answer_correct')
            for qid in ('q-zorb-pears', 'q-quill-cups'))
        stage2_queries_correct = all(
            bool((stage2_records.get(qid) or {}).get('answer_correct'))
            for qid in ('q-zorb-pears', 'q-quill-cups'))
        final_retracted_word_refused = bool(
            (final_records.get('q-zorb-pears') or {}).get('status')
            == 'no_commitment'
            and (final_records.get('q-zorb-pears') or {})
            .get('consensus_answer') is None)
        final_retained_query_correct = bool(
            (final_records.get('q-quill-cups') or {}).get('answer_correct'))
        # Cold reload final journal only.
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
        cold_records = {row['id']: row
                        for row in (final_after or {}).get('records', [])}
        cold_reload_matches_final = bool(
            (cold_records.get('q-zorb-pears') or {}).get('status')
            == 'no_commitment'
            and (cold_records.get('q-quill-cups') or {}).get('answer_correct'))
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
        gates = dict(
            all_components_present=inventory['all_components_present'],
            all_interface_markers=inventory['all_markers_ok'],
            checkpoint_integrity=bool(checkpoint_integrity and checkpoint_unchanged),
            historical_core_unchanged=historical_unchanged,
            native_access_regressions=native_access_pass,
            native_retention=retention_match,
            stage_status_match=all(t['checks']['status'] for t in stage_traces),
            stage_effects_match=all(t['checks']['effects'] for t in stage_traces),
            stage_surfaces_match=all(t['checks']['surfaces'] for t in stage_traces),
            stage_committed_match=all(t['checks']['committed'] for t in stage_traces),
            stage_retracted_match=all(t['checks']['retracted'] for t in stage_traces),
            recency_controls_match=all(item['matches']
                                       for item in recency_controls),
            stage1_partial_divergence=stage1_partial_divergence,
            stage2_queries_correct=stage2_queries_correct,
            final_retracted_word_refused=final_retracted_word_refused,
            final_retained_query_correct=final_retained_query_correct,
            cold_reload_matches_final=cold_reload_matches_final,
            journal_no_answer_keys=journal_no_answer_keys,
            cold_reload_pid=(cold_summary.get('pid') not in (None, os.getpid())),
            cold_reload_checkpoint_unchanged=cold_summary.get('checkpoint_unchanged'),
            cold_reload_historical_unchanged=cold_summary.get('historical_unchanged'),
        )
        attribution = dict(
            hypothesis_enumeration_owner='external_python_capability_code',
            native_hrl_did_hypothesis_enumeration=False,
            native_hrl_contract_planner_used=False,
            native_role=('frozen direct-frozen model parses substituted '
                         'queries/action utterances; native VM/Frontier executes '
                         'and verifies candidate objectives'),
            role_audit=ROLE_AUDIT,
            note=('NEXUS-143 extends progressive differentiation to attribute '
                  'and item roles; pipeline results are not a claim of native '
                  'core hypothesis generation.'),
        )
        result.update(
            status='DIAGNOSTIC',
            inventory=dict(
                all_components_present=inventory['all_components_present'],
                all_markers_ok=inventory['all_markers_ok'],
                all_checkpoints_unchanged=inventory['all_checkpoints_unchanged'],
                direct_frozen=inventory['direct_frozen'],
                components=inventory['components'],
                role_audit=ROLE_AUDIT),
            checkpoint=info,
            checkpoint_unchanged=checkpoint_unchanged,
            historical_unchanged=historical_unchanged,
            checkpoints=checkpoints,
            stages=stage_traces,
            recency_controls=recency_controls,
            induced_journal=final_entries,
            queries=dict(
                baseline=baseline, stage1_partial=stage1_partial,
                stage2_resolved=stage2_resolved,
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
            note=('NEXUS-143 role-aware progressive semantic differentiation '
                  'with direct-frozen NEXUS-136R4; no training; no LLM; no '
                  'internet; promotion NONE.'))
        emit('EVALUATED', gates=gates,
             journal_words=sorted(final_entries))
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
