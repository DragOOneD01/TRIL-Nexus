"""NEXUS-141 owner entry: semantic induction from observed consequences.

Step A: read-only inventory (reuses NEXUS-140/139 inventory wrapper).
Induction: new action words (`daxes`, `blorps`, plus inconsistent controls
`zaps`, `plinks`) are never defined explicitly.  Observations are independent
initial states + action utterances + observed final quantities.  Candidate
action hypotheses from the frozen model lexicon are substituted, parsed by the
frozen direct-frozen model and verified by native HRL/Frontier execution
against every observation.  The induced effect class (not full lexical
verb meaning) is persisted in an isolated journal.
Queries: held-out situations using induced words are answered by consensus
over compatible hypotheses before and after a cold reload.

Read-only use of the winning NEXUS-136R4 direct-frozen step-2048 checkpoint.
No training; no checkpoint changes; no external LLM; no internet; promotion NONE.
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
    'NEXUS-141', 'NEXUS-140', 'NEXUS-139R1', 'NEXUS-139', 'NEXUS-136R4',
    'NEXUS-136R3', 'NEXUS-136R2', 'NEXUS-136R1', 'NEXUS-136', 'NEXUS-135',
    'NEXUS-134', 'NEXUS-133R1', 'NEXUS-133', 'NEXUS-132', 'NEXUS-118R1',
    'NEXUS-118', 'NEXUS-117R2', 'NEXUS-117R1', 'NEXUS-117', 'NEXUS-116R1',
    'NEXUS-116', 'NEXUS-115', 'NEXUS-114R1', 'NEXUS-114', 'NEXUS-113R1',
    'NEXUS-113', 'NEXUS-112', 'NEXUS-111R1', 'NEXUS-111', 'NEXUS-110',
    'NEXUS-109R1', 'NEXUS-109', 'NEXUS-108R1', 'NEXUS-108', 'NEXUS-107R2',
    'NEXUS-107R1', 'NEXUS-107', 'NEXUS-106', 'NEXUS-105R1', 'NEXUS-105',
    'NEXUS-100R1', 'NEXUS-100', 'NEXUS-099', 'NEXUS-098', 'NEXUS-097R1',
    'NEXUS-097', 'NEXUS-096R1', 'NEXUS-096', 'NEXUS-095R1', 'NEXUS-095',
    'NEXUS-094R2', 'NEXUS-094R1', 'NEXUS-094', 'NEXUS-093', 'NEXUS-092R1',
    'NEXUS-092', 'NEXUS-091R4', 'NEXUS-091R3', 'NEXUS-091R2', 'NEXUS-081R1',
    'NEXUS-081', 'NEXUS-090R4', 'NEXUS-090R3', 'NEXUS-090R2', 'NEXUS-090R1',
    'NEXUS-090', 'NEXUS-088', 'NEXUS-087', 'NEXUS-086R2', 'NEXUS-086R1',
    'NEXUS-086', 'NEXUS-085', 'NEXUS-083R2-E', 'NEXUS-080-C-R3', '')]
os.environ.setdefault('CUBLAS_WORKSPACE_CONFIG', ':4096:8')

from cognition094 import PARENT_SHA
from corpus091r3 import sha, write
from probes141 import build_induction_episodes, build_query_probes
from inventory141 import run_inventory, write_inventory_report
from induce141 import (
    evaluate_query_probes, induce_action, journal_entry, load_journal,
    save_journal,
)
from train136 import restore, select_objective, _native_evaluate


VERSION = 'NEXUS-141'
DEFAULT_FIT = ROOT / 'NEXUS-136R4/runs/concept-acquisition-v1'
CHECKPOINT_REL = Path('arms/direct-frozen/step-2048.pt')
ARMS = (
    'concept_first-frozen', 'concept_first-trainable',
    'direct-frozen', 'direct-trainable',
)
STEPS = (256, 512, 1024, 2048)
REUSED_FILES = (
    ROOT / 'NEXUS-140/inventory140.py',
    ROOT / 'NEXUS-139/inventory139.py',
    ROOT / 'NEXUS-139/binding139.py',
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


def _rate(n, d):
    return f'{n}/{d} ({n / d:.1%})' if d else 'n/a'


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
            rows[key] = dict(path=str(path), exists=True,
                             sha256=digest,
                             unchanged=bool(receipt is not None
                                            and digest == receipt))
    return rows


def _query_block(lines, title, metrics):
    if not metrics:
        return
    overall = metrics.get('overall') or {}
    lines += [f'## {title}', '',
              f"- Objective exact: {_rate(overall.get('objective_exact', 0), overall.get('total', 0))}",
              f"- Action objective exact: {_rate(overall.get('action_objective_exact', 0), overall.get('total', 0))}",
              f"- Native executed: {_rate(overall.get('native_executed', 0), overall.get('total', 0))}",
              f"- Answer correct: {_rate(overall.get('answer_correct', 0), overall.get('total', 0))}", '']
    lines += ['| Probe | Category | Status | Expanded action | Action obj exact | Query obj exact | Hypothesis answers | Consensus | Expected | Correct |',
              '|---|---|---|---|---:|---:|---|---:|---:|---:|']
    for row in metrics.get('records') or []:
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
             'Semantic induction from observed consequences with direct-frozen NEXUS-136R4: no explicit definitions for new action words; native execution verifies hypotheses against observed final quantities.',
             'Read-only model/checkpoint; isolated induced journal; no training; no external LLM; no internet.',
             f"promotion — `{data.get('promotion', 'NONE')}`.", '']
    if data.get('error'):
        lines += ['## Error', '', '```text', data['error'], '```', '']
    inventory = data.get('inventory') or {}
    if inventory:
        lines += ['## Step A — component inventory', '',
                  f"- All components present: `{inventory.get('all_components_present')}`",
                  f"- All interface markers found: `{inventory.get('all_markers_ok')}`",
                  f"- All 16 checkpoint sidecars unchanged: `{inventory.get('all_checkpoints_unchanged')}`",
                  f"- Full inventory: `INVENTORY_STEP_A.md` and `inventory.json`", '']
    checkpoint = data.get('checkpoint') or {}
    if checkpoint:
        lines += ['## Checkpoint', '',
                  f"- `{checkpoint.get('path')}`; step `{checkpoint.get('step')}`; "
                  f"integrity `{checkpoint.get('integrity')}`; "
                  f"unchanged after `{data.get('checkpoint_unchanged')}`.",
                  f"- Historical core unchanged: `{data.get('historical_unchanged')}`.", '']
    gates = data.get('gates') or {}
    if gates:
        lines += ['## Integrity and native gates', '',
                  f"- Historical core unchanged: `{gates.get('historical_core_unchanged')}`",
                  f"- All 16 checkpoint sidecars intact: `{gates.get('checkpoint_integrity')}`",
                  f"- NEXUS-090R1 access: `{data.get('native_access_passed', 0)}`/`{data.get('native_access_total', 0)}`",
                  f"- Native retention match: `{data.get('retention_match')}`",
                  f"- Induction expected status matched: `{gates.get('induction_expected_status')}`",
                  f"- Induction expected effects matched: `{gates.get('induction_expected_effects')}`",
                  f"- Effect-only claim (no full verb meaning claimed): `{gates.get('effect_only_no_full_meaning_claim')}`",
                  f"- Inconsistent observations created no commitment: `{gates.get('inconsistent_no_commitment')}`",
                  f"- Journal contains no answer/expected keys: `{gates.get('journal_no_answer_keys')}`", '']
    induction = data.get('induction') or {}
    if induction:
        lines += ['## Consequence-based action induction (no explicit definitions)', '',
                  '| Episode | Word | Expected status | Status | Compatible surfaces | Compatible effects | Unique surface? | Full verb meaning claimed? |',
                  '|---|---|---|---|---|---|---:|---:|']
        for item in induction.get('episodes') or []:
            lines.append(
                f"| {item.get('episode')} | `{item.get('word')}` | "
                f"`{item.get('expected_status')}` | `{item.get('status')}` | "
                f"`{item.get('compatible_surfaces')}` | "
                f"`{item.get('compatible_effects')}` | "
                f"{item.get('unique_surface')} | "
                f"{item.get('full_verb_meaning_claimed')} |")
        lines.append('')
        for item in induction.get('episodes') or []:
            lines += [f"### Observations for `{item.get('word')}`", '',
                      '| Obs | Action utterance | Initial state | Observed final |', 
                      '|---|---|---|---:|']
            for observation in item.get('observations') or []:
                lines.append(
                    f"| {observation.get('id')} | `{observation.get('action_text')}` | "
                    f"`{observation.get('initial_world')}` | "
                    f"{observation.get('observed_final')} |")
            lines.append('')
    queries = data.get('queries') or {}
    if queries:
        _query_block(lines, 'Held-out queries — baseline (no induction)',
                     queries.get('baseline'))
        _query_block(lines, 'Held-out queries — induced before cold reload',
                     queries.get('induced_before'))
        _query_block(lines, 'Held-out queries — induced after cold reload',
                     queries.get('induced_after'))
    lines += ['## Scope and limits', '',
              '- No explicit `X means Y` definition is supplied for the new action words; hypotheses are induced from independent initial states + observed final quantities and native consequence checks.',
              '- Observation initial/final quantities are treated as independent evidence (parser advisory); the action utterance and query are parsed by the frozen model after candidate substitution.',
              '- Hypothesis space is bounded to the frozen model known transitive action surfaces (`gets`, `receives`, `loses`, `eats`); this is not general program synthesis or open-ended concept discovery.',
              '- Induction resolves a quantitative effect class (`add`/`sub`), not full lexical verb meaning: `daxes` compatible with `gets`/`receives` does not prove receive vs buy vs find.',
              '- Color attributes are present in observation utterances because the frozen model grammar requires an attribute concept; this is a controlled extension of the example wording.',
              '- The exact ChatGPT query wording (`have now?`) is evaluated separately from the canonical trained template (`have left?`).',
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
                zip.write(path, 'source/' + VERSION + '/reused/' + path.name)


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
        metrics=dict(induced=metrics),
        journal_loaded=len(induced))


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
        parser.error('--out must be a child of NEXUS-141/runs')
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
        induction_episodes = build_induction_episodes()
        query_probes = build_query_probes()
        write(args.out / 'probes.json', dict(
            induction_episodes=induction_episodes,
            query_probes=query_probes))
        release, core, base, lexical, family, head = setup(args.device)
        model, info = _load_direct_frozen(core, args.fit_dir)
        emit('CHECKPOINT', checkpoint=info)
        # Consequence-based induction.
        induction_traces = []
        journal_entries = {}
        for episode in induction_episodes:
            outcome = induce_action(
                episode, model, core, select_objective, _native_evaluate)
            observations = []
            for observation in episode['observations']:
                observations.append(dict(
                    id=observation.get('id'),
                    action_text=observation.get('action_text'),
                    initial_world=observation.get('initial_world'),
                    observed_final=observation.get('observed_final'),
                    initial_text=observation.get('initial_text'),
                    final_text=observation.get('final_text')))
            trace = dict(
                episode=episode['id'],
                expected_status=episode['expected_status'],
                expected_effects=list(episode['expected_effects']),
                observations=observations, **outcome)
            induction_traces.append(trace)
            if outcome['effect_resolved']:
                journal_entries[outcome['word']] = journal_entry(outcome)
            emit('INDUCED', word=outcome['word'], status=outcome['status'],
                 compatible_surfaces=outcome['compatible_surfaces'],
                 compatible_effects=outcome['compatible_effects'],
                 unique_surface=outcome['unique_surface'])
        expected_status_match = all(
            item['status'] == item['expected_status']
            for item in induction_traces)
        expected_effects_match = all(
            item['compatible_effects'] == sorted(item['expected_effects'])
            for item in induction_traces)
        effect_only_no_full_meaning_claim = all(
            item.get('full_verb_meaning_claimed') is False
            for item in induction_traces)
        inconsistent_no_commitment = all(
            item['status'] != 'effect_resolved'
            for item in induction_traces
            if item['expected_status'] == 'inconsistent')
        save_journal(args.out / 'induced-journal.json', journal_entries)
        write(args.out / 'induction.json', dict(
            episodes=induction_traces,
            expected_status_match=expected_status_match,
            expected_effects_match=expected_effects_match,
            effect_only_no_full_meaning_claim=effect_only_no_full_meaning_claim,
            inconsistent_no_commitment=inconsistent_no_commitment))
        # Query evaluation: baseline vs induced.
        baseline = evaluate_query_probes(
            core, model, query_probes, {}, select_objective,
            _native_evaluate, 'baseline')
        induced_before = evaluate_query_probes(
            core, model, query_probes, journal_entries, select_objective,
            _native_evaluate, 'induced')
        write(args.out / 'query-results.json', dict(
            baseline=baseline, induced_before=induced_before))
        emit('INDUCTION_EVAL',
             expected_status_match=expected_status_match,
             expected_effects_match=expected_effects_match,
             baseline=baseline['overall'],
             induced_before=induced_before['overall'])
        # Cold reload in a fresh child process.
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
        induced_after = (cold_summary.get('metrics') or {}).get('induced')
        # Read-only native access and retention gates.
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
            for entry in journal_entries.values() for key in entry)
        gates = dict(
            all_components_present=inventory['all_components_present'],
            all_interface_markers=inventory['all_markers_ok'],
            checkpoint_integrity=bool(checkpoint_integrity and checkpoint_unchanged),
            historical_core_unchanged=historical_unchanged,
            native_access_regressions=native_access_pass,
            native_retention=retention_match,
            induction_expected_status=expected_status_match,
            induction_expected_effects=expected_effects_match,
            effect_only_no_full_meaning_claim=effect_only_no_full_meaning_claim,
            inconsistent_no_commitment=inconsistent_no_commitment,
            journal_no_answer_keys=journal_no_answer_keys,
            cold_reload_pid=(cold_summary.get('pid') not in (None, os.getpid())),
            cold_reload_checkpoint_unchanged=cold_summary.get('checkpoint_unchanged'),
            cold_reload_historical_unchanged=cold_summary.get('historical_unchanged'),
        )
        result.update(
            status='DIAGNOSTIC',
            inventory=dict(
                all_components_present=inventory['all_components_present'],
                all_markers_ok=inventory['all_markers_ok'],
                all_checkpoints_unchanged=inventory['all_checkpoints_unchanged'],
                direct_frozen=inventory['direct_frozen'],
                components=inventory['components']),
            checkpoint=info,
            checkpoint_unchanged=checkpoint_unchanged,
            historical_unchanged=historical_unchanged,
            checkpoints=checkpoints,
            induction=dict(
                episodes=induction_traces,
                expected_status_match=expected_status_match,
                expected_effects_match=expected_effects_match,
                effect_only_no_full_meaning_claim=effect_only_no_full_meaning_claim,
                inconsistent_no_commitment=inconsistent_no_commitment),
            induced_journal=journal_entries,
            queries=dict(
                baseline=baseline,
                induced_before=induced_before,
                induced_after=induced_after),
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
            note=('NEXUS-141 consequence-based action-semantics induction '
                  'with direct-frozen NEXUS-136R4; no training; no LLM; '
                  'no internet; promotion NONE.'))
        emit('EVALUATED', gates=gates,
             induced_words=sorted(journal_entries))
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
