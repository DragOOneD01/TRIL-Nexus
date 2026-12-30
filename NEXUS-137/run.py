"""NEXUS-137 owner entry: harder diagnostics for NEXUS-136R4 checkpoints.

Inference-only evaluation of all existing NEXUS-136R4 checkpoints (4 arms x
4 step checkpoints) on harder probes: unseen owner copy, paraphrase lexemes,
multi-clause context, in-context introduced lexeme, and ambiguous/insufficient
inputs.  No training, no checkpoint modification; promotion remains NONE.
"""

import argparse
import gc
import json
import os
from pathlib import Path
import sys
import time
import traceback
from zipfile import ZIP_DEFLATED, ZIP_STORED, ZipFile


HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path[1:1] = [str(ROOT / name) for name in (
    'NEXUS-137', 'NEXUS-136R4', 'NEXUS-136R3', 'NEXUS-136R2',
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
from probes137 import build_probes
from train136 import restore, select_objective, _native_evaluate


VERSION = 'NEXUS-137'
DEFAULT_FIT = ROOT / 'NEXUS-136R4/runs/concept-acquisition-v1'
ARMS = (
    'concept_first-frozen', 'concept_first-trainable',
    'direct-frozen', 'direct-trainable',
)
STEPS = (256, 512, 1024, 2048)
REUSED_FILES = (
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


def evaluate_checkpoint(core, model, adapter, hrl_mode, probes):
    records = []
    counts = {}
    categories = {}
    for probe in probes:
        abstention = bool(probe.get('abstention_expected'))
        objective, chosen, candidates = select_objective(
            model, adapter, probe['text'], hrl_mode)
        candidate_recall = (
            probe['expected_objective'] is not None
            and any(candidate['frame']['objective']
                    == probe['expected_objective']
                    for candidate in candidates))
        exact = objective == probe.get('expected_objective')
        native = (_native_evaluate(core, probe, objective)
                  if objective is not None else
                  dict(executed=False, answer=None, status=None, issue=None))
        answer_ok = bool(
            native['executed'] and probe.get('expected_answer') is not None
            and native['answer'] == probe['expected_answer'])
        if abstention:
            forced_commit = objective is not None
            justified_abstention = (not forced_commit) and not native['executed']
            wrong_commit = bool(forced_commit and native['executed'])
        else:
            forced_commit = False
            justified_abstention = False
            wrong_commit = bool(objective is not None
                                and (not exact or not answer_ok))
        category = probe['category']
        bucket = categories.setdefault(category, dict(
            total=0, abstention=0, candidate_recall=0,
            objective_exact=0, native_executed=0, answer_correct=0,
            forced_commit=0, justified_abstention=0, wrong_commit=0))
        bucket['total'] += 1
        bucket['abstention'] += int(abstention)
        bucket['candidate_recall'] += int(candidate_recall)
        bucket['objective_exact'] += int(exact)
        bucket['native_executed'] += int(native['executed'])
        bucket['answer_correct'] += int(answer_ok)
        bucket['forced_commit'] += int(forced_commit)
        bucket['justified_abstention'] += int(justified_abstention)
        bucket['wrong_commit'] += int(wrong_commit)
        counts.setdefault('total', 0)
        counts['total'] += 1
        counts['abstention'] = counts.get('abstention', 0) + int(abstention)
        counts['candidate_recall'] = counts.get('candidate_recall', 0) + int(candidate_recall)
        counts['objective_exact'] = counts.get('objective_exact', 0) + int(exact)
        counts['native_executed'] = counts.get('native_executed', 0) + int(native['executed'])
        counts['answer_correct'] = counts.get('answer_correct', 0) + int(answer_ok)
        counts['forced_commit'] = counts.get('forced_commit', 0) + int(forced_commit)
        counts['justified_abstention'] = counts.get('justified_abstention', 0) + int(justified_abstention)
        counts['wrong_commit'] = counts.get('wrong_commit', 0) + int(wrong_commit)
        records.append(dict(
            probe_id=probe['id'], category=category, text=probe['text'],
            expected=probe.get('expected_objective'),
            selected=objective, candidate_recall=candidate_recall,
            objective_exact=exact, native_status=native['status'],
            native_answer=native['answer'],
            expected_answer=probe.get('expected_answer'),
            answer_correct=answer_ok, forced_commit=forced_commit,
            justified_abstention=justified_abstention,
            wrong_commit=wrong_commit, candidate_count=len(candidates)))
    answerable = counts['total'] - counts.get('abstention', 0)
    insufficient = counts.get('abstention', 0)
    summary = dict(
        total=counts['total'], answerable=answerable, insufficient=insufficient,
        candidate_recall=counts.get('candidate_recall', 0),
        objective_exact=counts.get('objective_exact', 0),
        native_executed=counts.get('native_executed', 0),
        answer_correct=counts.get('answer_correct', 0),
        forced_commit=counts.get('forced_commit', 0),
        justified_abstention=counts.get('justified_abstention', 0),
        wrong_commit=counts.get('wrong_commit', 0),
    )
    return dict(overall=summary, by_category=categories, records=records)


def report(folder, data):
    lines = [f"# {VERSION} — {data.get('status')}", '',
             'Production promotion — none.',
             'Harder read-only diagnostics for existing NEXUS-136R4 checkpoints.',
             'Evaluation-only: no training, no checkpoint modification, no selection.',
             f"promotion — `{data.get('promotion', 'NONE')}`.", '']
    if data.get('error'):
        lines += ['## Error', '', '```text', data['error'], '```', '']
    lines += ['## Integrity and native gates', '',
              f"- Historical core unchanged: `{data.get('historical_unchanged')}`.",
              f"- Checkpoint integrity: `{data.get('checkpoint_integrity')}`.",
              f"- NEXUS-090R1 access: `{data.get('native_access_passed', 0)}`/`{data.get('native_access_total', 0)}`.",
              f"- Native retention match: `{data.get('retention_match')}`.", '']
    results = data.get('results') or {}
    if results:
        lines += ['## Answerable probes (seen concepts, harder contexts): objective exact / answer correct', '',
                  '| Arm | Step 256 | Step 512 | Step 1024 | Step 2048 |',
                  '|---|---:|---:|---:|---:|']
        for arm in ARMS:
            cells = []
            for step in STEPS:
                key = f'{arm}-step-{step}'
                item = results.get(key, {}).get('overall') or {}
                total = item.get('answerable', 0)
                cells.append(
                    f"{item.get('objective_exact', 0)}/{total} / "
                    f"{item.get('answer_correct', 0)}/{total}")
            lines.append(f"| {arm} | " + ' | '.join(cells) + ' |')
        lines.append('')
        lines += ['## By category at step 2048 (objective exact / answer correct / wrong commits)', '',
                  '| Arm | Category | Total | Objective exact | Answer correct | Wrong commit |',
                  '|---|---|---:|---:|---:|---:|']
        for arm in ARMS:
            item = (results.get(f'{arm}-step-2048') or {}).get('by_category') or {}
            for category, bucket in sorted(item.items()):
                total = bucket['total']
                lines.append(
                    f"| {arm} | {category} | {total} | "
                    f"{bucket['objective_exact']}/{total} | "
                    f"{bucket['answer_correct']}/{total} | "
                    f"{bucket['wrong_commit']} |")
        lines.append('')
        lines += ['## Insufficient / ambiguous probes (forced commit vs justified abstention)', '',
                  '| Arm | Step | Forced commits | Justified abstention | Wrong commits |',
                  '|---|---:|---:|---:|---:|']
        for arm in ARMS:
            for step in STEPS:
                item = (results.get(f'{arm}-step-{step}') or {}).get('overall') or {}
                lines.append(
                    f"| {arm} | {step} | {item.get('forced_commit', 0)} | "
                    f"{item.get('justified_abstention', 0)} | "
                    f"{item.get('wrong_commit', 0)} |")
        lines.append('')
    if data.get('checkpoints'):
        lines += ['## Checkpoints', '']
        for name, info in data['checkpoints'].items():
            lines.append(
                f"- `{name}`: step `{info.get('step')}`, unchanged "
                f"`{info.get('unchanged')}`, sha `{info.get('sha256')}`.")
        lines.append('')
    if data.get('gates'):
        lines += ['## Diagnostic gates', '', f"`{data['gates']}`", '']
    lines += ['## Scope and limits', '',
              '- These are harder probes on existing checkpoints; no retraining.',
              '- `unseen_owner_copy` tests copy generalization; `paraphrase_lexeme` and `multi_clause_context` test unseen wording/composition.',
              '- `context_introduced_lexeme` explicitly introduces a new word in context before reuse; it is not zero-shot guessing.',
              '- `insufficient_ambiguous` expects justified abstention; the current model has no abstention head, so forced commitments are reported separately.',
              '- Successful native execution is not semantic certification; human audit remains pending; promotion NONE.', '']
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


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--device', choices=('cuda', 'cpu'), default='cuda')
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--fit-dir', type=Path, default=DEFAULT_FIT)
    args = parser.parse_args()
    path = args.out.resolve()
    if HERE / 'runs' not in path.parents:
        parser.error('--out must be a child of NEXUS-137/runs')
    args.out = path
    fit_dir = args.fit_dir.resolve()
    from study091r4 import setup
    args.out.mkdir(parents=True, exist_ok=False)
    emit = log(args.out, True)
    result = dict(version=VERSION, status='FAIL', promotion='NONE',
                  teacher_calls=0, training_updates=0,
                  command=[sys.executable, *sys.argv])
    start = time.monotonic()
    checkpoints = {}
    try:
        write(args.out / 'manifest.json',
              dict(version=VERSION, parent_sha256=PARENT_SHA,
                   fit_dir=str(fit_dir),
                   source={p.name: sha(p) for p in HERE.iterdir()
                           if p.suffix in ('.py', '.md')},
                   reused_source={str(p.relative_to(ROOT)): sha(p)
                                  for p in REUSED_FILES if p.is_file()}))
        probes = build_probes()
        write(args.out / 'probes.json', dict(count=len(probes), probes=probes))
        emit('PROBES', count=len(probes),
             categories=sorted({probe['category'] for probe in probes}))
        release, core, base, lexical, family, head = setup(args.device)
        results = {}
        all_records = {}
        for arm in ARMS:
            for step in STEPS:
                checkpoint_path = fit_dir / 'arms' / arm / f'step-{step:04d}.pt'
                model, adapter, record = restore(checkpoint_path, core)
                metrics = evaluate_checkpoint(
                    core, model, adapter, arm.rsplit('-', 1)[1], probes)
                checkpoint_path = checkpoint_path.resolve()
                digest = sha(checkpoint_path)
                sidecar = checkpoint_path.with_suffix('.sha256').read_text(
                    encoding='ascii').strip()
                unchanged = bool(digest == sidecar)
                key = f'{arm}-step-{step}'
                results[key] = metrics
                all_records[key] = metrics['records']
                checkpoints[key] = dict(
                    arm=arm, step=step, path=str(checkpoint_path),
                    sha256=digest, unchanged=unchanged)
                emit('EVAL', key=key, overall=metrics['overall'])
                del model, adapter
                if args.device == 'cuda':
                    gc.collect()
                    import torch
                    torch.cuda.empty_cache()
        write(args.out / 'results.json', dict(results=results,
                                              records=all_records,
                                              checkpoints=checkpoints))
        # Read-only native checks.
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
        historical_unchanged = bool(core.unchanged())
        checkpoint_integrity = all(info['unchanged']
                                   for info in checkpoints.values())
        gates = dict(
            historical_core_unchanged=historical_unchanged,
            checkpoint_integrity=checkpoint_integrity,
            native_access_regressions=native_access_pass,
            native_retention=retention_match,
        )
        result.update(
            status='DIAGNOSTIC',
            cases=len(probes),
            checkpoints=checkpoints,
            results={key: dict(overall=value['overall'],
                               by_category=value['by_category'])
                     for key, value in results.items()},
            records=[
                dict(key=key, probe_id=row['probe_id'],
                     category=row['category'], objective_exact=row['objective_exact'],
                     answer_correct=row['answer_correct'],
                     candidate_recall=row['candidate_recall'],
                     forced_commit=row['forced_commit'],
                     justified_abstention=row['justified_abstention'],
                     wrong_commit=row['wrong_commit'])
                for key in sorted(all_records)
                for row in all_records[key]
            ],
            native_access_total=len(tests),
            native_access_passed=sum(1 for test in tests
                                     if test.get('passed')),
            native_access_failed=[test.get('id') for test in tests
                                  if not test.get('passed')],
            retention=retention,
            retention_match=retention_match,
            historical_unchanged=historical_unchanged,
            checkpoint_integrity=checkpoint_integrity,
            gates=gates,
            note=('NEXUS-137 harder read-only diagnostics on existing '
                  'NEXUS-136R4 checkpoints; no training; no selection; '
                  'promotion NONE.'))
        emit('EVALUATED', gates=gates)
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
