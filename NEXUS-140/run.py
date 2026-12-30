"""NEXUS-140 owner entry: harder Steps A/B/C with direct-frozen NEXUS-136R4.

Harder confirmation beyond NEXUS-139:
- Step A: read-only inventory (reuses NEXUS-139 inventory).
- Step B: context-anchored lexical binding with noisy definitions and
  multi-definition contexts, plus fail-closed negative definitions
  (ambiguous alternatives, unknown/self target, missing surface, conflict
  with an already-bound surface).  Evaluates held-out reuse, cold reload.
- Step C: larger library (base 16 + 16 chain definitions, depth up to 3) and
  12 held-out compositions, compared against no-library/no-binding baselines
  and cold reload.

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
from probes140 import (
    build_base_episodes, build_negative_episodes, build_chain_episodes,
    build_composition_probes, stepb_queries as flatten_stepb,
)
from inventory140 import run_inventory, write_inventory_report
from binding140 import acquire_binding
from binding139 import expand_text, load_bindings
from train136 import restore, select_objective, _native_evaluate


VERSION = 'NEXUS-140'
DEFAULT_FIT = ROOT / 'NEXUS-136R4/runs/concept-acquisition-v1'
CHECKPOINT_REL = Path('arms/direct-frozen/step-2048.pt')
ARMS = (
    'concept_first-frozen', 'concept_first-trainable',
    'direct-frozen', 'direct-trainable',
)
STEPS = (256, 512, 1024, 2048)
REUSED_FILES = (
    ROOT / 'NEXUS-139/inventory139.py',
    ROOT / 'NEXUS-139/binding139.py',
    ROOT / 'NEXUS-139/probes139.py',
    ROOT / 'NEXUS-139/stepc139.py',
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


def save_journal(path, bindings):
    path = Path(path)
    with path.open('x', encoding='utf-8') as stream:
        json.dump(dict(version=VERSION, bindings=bindings), stream,
                  indent=2, ensure_ascii=True, sort_keys=True)
        stream.write('\n')


def evaluate_queries(core, model, queries, bindings):
    records = []
    counts = dict(total=0, candidate_recall=0, objective_exact=0,
                  native_executed=0, answer_correct=0)
    for query in queries:
        text = expand_text(query['text'], bindings)
        objective, chosen, candidates = select_objective(
            model, None, text, 'frozen')
        candidate_recall = any(
            candidate['frame']['objective'] == query['expected_objective']
            for candidate in candidates)
        exact = objective == query['expected_objective']
        native = (_native_evaluate(core, query, objective)
                  if objective is not None else
                  dict(executed=False, answer=None, status=None, issue=None))
        answer_ok = bool(
            native['executed']
            and native['answer'] == query['expected_answer'])
        counts['total'] += 1
        counts['candidate_recall'] += int(candidate_recall)
        counts['objective_exact'] += int(exact)
        counts['native_executed'] += int(native['executed'])
        counts['answer_correct'] += int(answer_ok)
        records.append(dict(
            episode=query.get('episode'), group=query.get('group'),
            id=query['id'], text=query['text'],
            expanded_text=text, expected=query['expected_objective'],
            selected=objective, candidate_recall=candidate_recall,
            objective_exact=exact, native_status=native['status'],
            native_answer=native['answer'],
            expected_answer=query['expected_answer'],
            answer_correct=answer_ok))
    total = max(1, counts['total'])
    return dict(
        overall=dict(counts, **{
            'candidate_recall_rate': counts['candidate_recall'] / total,
            'objective_exact_rate': counts['objective_exact'] / total,
            'native_executed_rate': counts['native_executed'] / total,
            'answer_correct_rate': counts['answer_correct'] / total,
        }),
        records=records)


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


def _metrics_block(lines, title, metrics):
    if not metrics:
        return
    overall = metrics.get('overall') or {}
    lines += [f'## {title}', '',
              f"- Candidate recall: {_rate(overall.get('candidate_recall', 0), overall.get('total', 0))}",
              f"- Objective exact: {_rate(overall.get('objective_exact', 0), overall.get('total', 0))}",
              f"- Native executed: {_rate(overall.get('native_executed', 0), overall.get('total', 0))}",
              f"- Answer correct: {_rate(overall.get('answer_correct', 0), overall.get('total', 0))}", '']
    lines += ['| Query | Expanded | Objective exact | Answer correct |',
              '|---|---|---|---:|---:|']
    for row in metrics.get('records') or []:
        lines.append(
            f"| `{row['id']}` | `{row['expanded_text']}` | "
            f"{row['objective_exact']} | {row['answer_correct']} |")
    lines.append('')


def report(folder, data):
    lines = [f"# {VERSION} — {data.get('status')}", '',
             'Production promotion — none.',
             'Harder Steps A/B/C with direct-frozen NEXUS-136R4: noisy/multi-definition binding, fail-closed negatives, deeper chains and larger composition library.',
             'Read-only model/checkpoint; isolated persistent binding journals; no training; no external LLM; no internet.',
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
                  f"- Negative definitions created no binding: `{gates.get('negatives_no_binding')}`",
                  f"- Negative definitions matched expected fail-closed status: `{gates.get('negatives_expected_status')}`",
                  f"- Library unchanged after negative probes: `{gates.get('negative_library_unchanged')}`", '']
    stepb = data.get('stepb') or {}
    if stepb:
        lines += ['## Step B — noisy/multi-definition binding (direct-frozen)', '',
                  '| Episode | Group | Surface -> concept word | Status | Calibration objective | Native answer |',
                  '|---|---|---|---|---:|---:|']
        for item in stepb.get('acquisition') or []:
            calibration = item.get('calibration') or {}
            lines.append(
                f"| {item.get('episode')} | {item.get('group')} | "
                f"`{item.get('surface')}` -> `{item.get('target')}` | "
                f"`{item.get('status')}` | "
                f"`{calibration.get('objective')}` | "
                f"`{calibration.get('native_answer')}` |")
        lines += ['', '### Fail-closed negative definitions (with library)', '',
                  '| Episode | Definition | Status | Expected | Existing -> proposed |',
                  '|---|---|---|---|---|']
        for item in stepb.get('negative_acquisition') or []:
            lines.append(
                f"| {item.get('episode')} | `{item.get('definition')}` | "
                f"`{item.get('status')}` | `{item.get('expected_status')}` | "
                f"`{item.get('existing_target')}` -> `{item.get('proposed_target')}` |")
        lines.append('')
        _metrics_block(lines, 'Step B baseline (no bindings)', stepb.get('baseline'))
        _metrics_block(lines, 'Step B bound — held-out reuse before reload',
                       stepb.get('bound_before'))
        _metrics_block(lines, 'Step B bound — held-out reuse after cold reload',
                       stepb.get('bound_after'))
    stepc = data.get('stepc') or {}
    if stepc:
        lines += ['## Step C — deeper chains and larger library', '',
                  '### Chain definitions without prior library (baseline)', '',
                  '| Episode | Definition | Status |', '|---|---|---|']
        for item in stepc.get('baseline_acquisition') or []:
            lines.append(
                f"| {item.get('episode')} | `{item.get('definition')}` | "
                f"`{item.get('status')}` |")
        lines += ['', '### Chain definitions with library', '',
                  '| Episode | Definition | Surface -> resolved target | Status | Calibration objective | Native answer |',
                  '|---|---|---|---|---:|---:|']
        for item in stepc.get('acquisition') or []:
            calibration = item.get('calibration') or {}
            lines.append(
                f"| {item.get('episode')} | `{item.get('definition')}` | "
                f"`{item.get('surface')}` -> `{item.get('target')}` | "
                f"`{item.get('status')}` | `{calibration.get('objective')}` | "
                f"`{calibration.get('native_answer')}` |")
        lines.append('')
        _metrics_block(lines, 'Step C composition baseline (no bindings/library)',
                       stepc.get('baseline'))
        _metrics_block(lines, 'Step C composition with library — before reload',
                       stepc.get('bound_before'))
        _metrics_block(lines, 'Step C composition with library — after cold reload',
                       stepc.get('bound_after'))
    lines += ['## Scope and limits', '',
              '- Step A is inventory only: no training, no network, no inference.',
              '- Step B definitions are explicit context; binding is anchored to the local `surface means target` entry and verified natively; no held-out answers are stored.',
              '- Negative definitions test fail-closed behavior: ambiguity, unknown/self target, missing surface and conflict with an existing binding.',
              '- Step C is a bounded lexical alias library (depth up to 3) with compositional queries; it is not DreamCoder-scale program synthesis or autonomous concept induction.',
              '- All model/checkpoint usage is read-only; persistent journals live only inside this fresh run folder.',
              '- Human semantic audit remains pending; `promotion` remains `NONE`.', '']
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
    stepb_bindings = load_bindings(args.bindings)
    stepc_bindings = (load_bindings(args.library)
                      if args.library is not None else stepb_bindings)
    base_episodes = build_base_episodes()
    composition = build_composition_probes()
    stepb_metrics = evaluate_queries(
        core, model, flatten_stepb(base_episodes), stepb_bindings)
    stepc_metrics = evaluate_queries(
        core, model, composition, stepc_bindings)
    metrics = dict(stepb=stepb_metrics, stepc=stepc_metrics)
    write(args.out / 'reload-results.json', metrics)
    checkpoint_unchanged = sha(Path(info['path'])) == info['sha256']
    historical_unchanged = bool(core.unchanged())
    return dict(
        status='RELOAD_EVAL', pid=os.getpid(),
        checkpoint=info, checkpoint_unchanged=checkpoint_unchanged,
        historical_unchanged=historical_unchanged,
        metrics=metrics,
        bindings_loaded=dict(stepb=len(stepb_bindings),
                             stepc=len(stepc_bindings)))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--mode', choices=('all', 'reload-eval'), default='all')
    parser.add_argument('--device', choices=('cuda', 'cpu'), default='cuda')
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--fit-dir', type=Path, default=DEFAULT_FIT)
    parser.add_argument('--bindings', type=Path)
    parser.add_argument('--library', type=Path)
    parser.add_argument('--child', action='store_true', help=argparse.SUPPRESS)
    args = parser.parse_args()
    path = args.out.resolve()
    if HERE / 'runs' not in path.parents:
        parser.error('--out must be a child of NEXUS-140/runs')
    args.out = path
    args.fit_dir = args.fit_dir.resolve()
    if args.bindings is not None:
        args.bindings = args.bindings.resolve()
    if args.library is not None:
        args.library = args.library.resolve()
    if args.mode == 'reload-eval' and args.bindings is None:
        parser.error('reload-eval requires --bindings')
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
        # Step A: read-only inventory.
        inventory = run_inventory(ROOT, args.fit_dir)
        write(args.out / 'inventory.json', inventory)
        write_inventory_report(args.out / 'INVENTORY_STEP_A.md', inventory)
        emit('STEP_A', components=len(inventory['components']),
             all_components_present=inventory['all_components_present'],
             all_markers_ok=inventory['all_markers_ok'],
             all_checkpoints_unchanged=inventory['all_checkpoints_unchanged'])
        base_episodes = build_base_episodes()
        negative_episodes = build_negative_episodes()
        chain_episodes = build_chain_episodes()
        composition = build_composition_probes()
        write(args.out / 'probes.json', dict(
            base_episodes=base_episodes,
            negative_episodes=negative_episodes,
            chain_episodes=chain_episodes,
            composition=composition))
        release, core, base, lexical, family, head = setup(args.device)
        model, info = _load_direct_frozen(core, args.fit_dir)
        emit('CHECKPOINT', checkpoint=info)
        # Step B: noisy/multi-definition binding.
        stepb_bindings = {}
        stepb_acquisition = []
        for episode in base_episodes:
            outcome = acquire_binding(
                episode['definition'], episode['calibration'],
                model, core, select_objective, _native_evaluate,
                library=stepb_bindings)
            trace = dict(episode=episode['id'], group=episode.get('group'),
                         definition=episode['definition'], **outcome)
            stepb_acquisition.append(trace)
            if outcome.get('status') == 'bound':
                stepb_bindings[outcome['surface']] = dict(
                    target=outcome['target'],
                    provenance=outcome['provenance'],
                    calibration=outcome['calibration'],
                    library_used=False)
                emit('BOUND_B', episode=episode['id'],
                     surface=outcome['surface'], target=outcome['target'])
            else:
                emit('UNRESOLVED_B', episode=episode['id'],
                     status=outcome.get('status'))
        bindings_after_base = dict(stepb_bindings)
        # Step B negatives: fail-closed checks with the current library.
        negative_acquisition = []
        for episode in negative_episodes:
            outcome = acquire_binding(
                episode['definition'], episode['calibration'],
                model, core, select_objective, _native_evaluate,
                library=stepb_bindings)
            outcome = dict(outcome)
            outcome.pop('heldout', None)
            trace = dict(episode=episode['id'],
                         definition=episode['definition'],
                         expected_status=episode['expected_status'],
                         **outcome)
            negative_acquisition.append(trace)
            emit('NEGATIVE', episode=episode['id'],
                 status=trace.get('status'),
                 expected_status=episode['expected_status'])
        negatives_no_binding = all(
            item.get('status') != 'bound' for item in negative_acquisition)
        negatives_expected_status = all(
            item.get('status') == item.get('expected_status')
            for item in negative_acquisition)
        negative_library_unchanged = stepb_bindings == bindings_after_base
        save_journal(args.out / 'stepb-bindings.json', stepb_bindings)
        write(args.out / 'stepb-acquisition.json', dict(
            acquisition=stepb_acquisition,
            negative_acquisition=negative_acquisition,
            negative_checks=dict(
                no_binding=negatives_no_binding,
                expected_status=negatives_expected_status,
                library_unchanged=negative_library_unchanged)))
        stepb_baseline = evaluate_queries(
            core, model, flatten_stepb(base_episodes), {})
        stepb_bound_before = evaluate_queries(
            core, model, flatten_stepb(base_episodes), stepb_bindings)
        write(args.out / 'stepb-results.json', dict(
            acquisition=stepb_acquisition,
            negative_acquisition=negative_acquisition,
            baseline=stepb_baseline, bound_before=stepb_bound_before))
        emit('STEP_B_EVAL', baseline=stepb_baseline['overall'],
             bound_before=stepb_bound_before['overall'],
             negatives_no_binding=negatives_no_binding,
             negatives_expected_status=negatives_expected_status)
        # Step C: deeper chain definitions + larger composition library.
        chain_baseline_acquisition = []
        for episode in chain_episodes:
            outcome = acquire_binding(
                episode['definition'], episode['calibration'],
                model, core, select_objective, _native_evaluate, library=None)
            chain_baseline_acquisition.append(dict(
                episode=episode['id'], definition=episode['definition'],
                **outcome))
        library = dict(stepb_bindings)
        chain_acquisition = []
        for episode in chain_episodes:
            outcome = acquire_binding(
                episode['definition'], episode['calibration'],
                model, core, select_objective, _native_evaluate,
                library=library)
            trace = dict(episode=episode['id'],
                         definition=episode['definition'], **outcome)
            chain_acquisition.append(trace)
            if outcome.get('status') == 'bound':
                library[outcome['surface']] = dict(
                    target=outcome['target'],
                    provenance=outcome['provenance'],
                    calibration=outcome['calibration'],
                    library_used=True)
                emit('BOUND_C', episode=episode['id'],
                     surface=outcome['surface'], target=outcome['target'])
            else:
                emit('UNRESOLVED_C', episode=episode['id'],
                     status=outcome.get('status'))
        save_journal(args.out / 'library-bindings.json', library)
        write(args.out / 'stepc-acquisition.json', dict(
            baseline_acquisition=chain_baseline_acquisition,
            acquisition=chain_acquisition))
        stepc_baseline = evaluate_queries(
            core, model, composition, {})
        stepc_bound_before = evaluate_queries(
            core, model, composition, library)
        write(args.out / 'stepc-results.json', dict(
            baseline_acquisition=chain_baseline_acquisition,
            acquisition=chain_acquisition,
            baseline=stepc_baseline,
            bound_before=stepc_bound_before))
        emit('STEP_C_EVAL', baseline=stepc_baseline['overall'],
             bound_before=stepc_bound_before['overall'])
        # Cold reload in a fresh child process.
        cold = args.out / 'cold-reload'
        command = [
            sys.executable, '-u', '-B', str(HERE / 'run.py'),
            '--mode', 'reload-eval', '--device', args.device,
            '--fit-dir', str(args.fit_dir),
            '--bindings', str((args.out / 'stepb-bindings.json').resolve()),
            '--library', str((args.out / 'library-bindings.json').resolve()),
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
        cold_metrics = cold_summary.get('metrics') or {}
        stepb_bound_after = cold_metrics.get('stepb')
        stepc_bound_after = cold_metrics.get('stepc')
        gates = dict(
            all_components_present=inventory['all_components_present'],
            all_interface_markers=inventory['all_markers_ok'],
            checkpoint_integrity=bool(checkpoint_integrity and checkpoint_unchanged),
            historical_core_unchanged=historical_unchanged,
            native_access_regressions=native_access_pass,
            native_retention=retention_match,
            cold_reload_pid=(cold_summary.get('pid') not in (None, os.getpid())),
            cold_reload_checkpoint_unchanged=cold_summary.get('checkpoint_unchanged'),
            cold_reload_historical_unchanged=cold_summary.get('historical_unchanged'),
            negatives_no_binding=negatives_no_binding,
            negatives_expected_status=negatives_expected_status,
            negative_library_unchanged=negative_library_unchanged,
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
            stepb=dict(
                acquisition=stepb_acquisition,
                negative_acquisition=negative_acquisition,
                baseline=stepb_baseline,
                bound_before=stepb_bound_before,
                bound_after=stepb_bound_after),
            stepc=dict(
                baseline_acquisition=chain_baseline_acquisition,
                acquisition=chain_acquisition,
                baseline=stepc_baseline,
                bound_before=stepc_bound_before,
                bound_after=stepc_bound_after),
            bindings=dict(
                stepb={key: value['target']
                       for key, value in stepb_bindings.items()},
                library={key: value['target']
                         for key, value in library.items()}),
            cold_reload=dict(
                pid=cold_summary.get('pid'),
                checkpoint_unchanged=cold_summary.get('checkpoint_unchanged'),
                historical_unchanged=cold_summary.get('historical_unchanged'),
                bindings_loaded=cold_summary.get('bindings_loaded')),
            native_access_total=len(tests),
            native_access_passed=sum(1 for test in tests
                                     if test.get('passed')),
            native_access_failed=[test.get('id') for test in tests
                                  if not test.get('passed')],
            retention=retention,
            retention_match=retention_match,
            gates=gates,
            note=('NEXUS-140 harder Steps A/B/C with direct-frozen '
                  'NEXUS-136R4; no training; no LLM; no internet; '
                  'promotion NONE.'))
        emit('EVALUATED', gates=gates,
             stepb_bindings=len(stepb_bindings), library_bindings=len(library))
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
