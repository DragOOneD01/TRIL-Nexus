"""NEXUS-120 owner entry point: typed synthesis + procedure library learning.

Runs matched `no_library` and `library` arms on the same frozen task sequence
using the native nexus015g formal VM for candidate execution/verification.
No neural weights, frozen models, external LLM or runtime lookup are used.
Promotion remains NONE.
"""

import argparse
import json
import os
from pathlib import Path
import sys
import time
import traceback
from zipfile import ZIP_DEFLATED, ZIP_STORED, ZipFile


HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(1, str(ROOT))

import nexus015g as G
from tasks120 import TASKS
from synth120 import (
    MAX_SIZE, NODE_BUDGET, add_library_entry, base_memory,
    evaluate_holdout, load_library, save_library, solve_task,
)


VERSION = 'NEXUS-120'
ARMS = ('no_library', 'library')


def log(folder):
    def emit(stage, fields=None, **kwargs):
        payload = dict(stage=stage)
        if fields:
            payload.update(fields)
        payload.update(kwargs)
        line = json.dumps(payload, ensure_ascii=True, allow_nan=False)
        with (folder / 'diagnostics.jsonl').open('a', encoding='utf-8') as stream:
            stream.write(line + '\n')
        print(line, flush=True)
    return emit


def _safe_ast(expr):
    return expr


def run_arm(arm, emit):
    mem = base_memory()
    library = {}
    selector = G.Selector()
    results = []
    start = time.perf_counter()
    for task in TASKS:
        library_names = sorted(library) if arm == 'library' else []
        solved = solve_task(task['visible'], library_names, mem, selector)
        holdout = evaluate_holdout(solved['ast'], task['holdout'], mem, selector)
        entry_name = None
        if arm == 'library' and solved['found']:
            entry_name = add_library_entry(
                library, mem, task['id'], solved['ast'], solved['used_library'])
        record = dict(
            task_id=task['id'],
            description=task['description'],
            found=solved['found'],
            reason=solved['reason'],
            nodes=solved['nodes'],
            ast=_safe_ast(solved['ast']),
            expression_size=solved['size'],
            used_library=solved['used_library'],
            seconds=solved['seconds'],
            holdout=holdout,
            library_entry=entry_name,
        )
        results.append(record)
        emit('TASK', dict(
            arm=arm, task=task['id'], found=solved['found'],
            nodes=solved['nodes'], size=solved['size'],
            used_library=solved['used_library'],
            holdout=f"{holdout['correct']}/{holdout['total']}",
            seconds=round(solved['seconds'], 6)))
    elapsed = time.perf_counter() - start
    solved_count = sum(1 for row in results if row['found'])
    holdout_correct = sum(row['holdout']['correct'] for row in results)
    holdout_total = sum(row['holdout']['total'] for row in results)
    return dict(
        arm=arm,
        tasks=len(results),
        solved=solved_count,
        failed=[row['task_id'] for row in results if not row['found']],
        holdout_correct=holdout_correct,
        holdout_total=holdout_total,
        nodes=sum(row['nodes'] for row in results),
        seconds=elapsed,
        library_entries=len(library),
        records=results,
    ), library, mem


def report(folder, data):
    lines = [f"# {VERSION} — {data.get('status')}", '',
             'Production promotion — none.',
             'Bounded typed synthesis + procedure library learning on the native formal VM; no neural weights.',
             f"Teacher calls — {data.get('teacher_calls', 0)}; neural training updates — {data.get('training_updates', 0)}.", '']
    if data.get('error'):
        lines += ['## Error', '', '```text', data['error'], '```', '']
    for arm in ARMS:
        item = (data.get('arms') or {}).get(arm)
        if not item:
            continue
        lines += [f"## Arm: {arm}", '',
                  f"- Solved: {item['solved']}/{item['tasks']}; failed: {item['failed']}.",
                  f"- Holdout: {item['holdout_correct']}/{item['holdout_total']}.",
                  f"- Search nodes: {item['nodes']}; seconds: {item['seconds']:.4f}; "
                  f"library entries: {item['library_entries']}.", '',
                  '| Task | Found | Size | Nodes | Library used | Holdout | AST |',
                  '|---|---:|---:|---:|---|---:|---|']
        for row in item['records']:
            ast = str(row['ast']).replace('|', '\\|') if row['ast'] is not None else '—'
            lines.append(
                f"| {row['task_id']} | {row['found']} | {row['expression_size']} | "
                f"{row['nodes']} | {row['used_library']} | "
                f"{row['holdout']['correct']}/{row['holdout']['total']} | `{ast}` |")
        lines.append('')
    lines += ['## Scope note', '',
              'This is a bounded synthetic experiment over a small typed grammar and '
              'the native 015G formal VM. It does not claim general program synthesis, '
              'full DreamCoder-scale abstraction learning or production promotion. '
              'Promotion remains NONE.', '']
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


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    path = args.out.resolve()
    if HERE / 'runs' not in path.parents:
        parser.error('--out must be a child of NEXUS-120/runs')
    args.out = path
    args.out.mkdir(parents=True, exist_ok=False)
    emit = log(args.out)
    result = dict(version=VERSION, status='FAIL', promotion='NONE',
                  teacher_calls=0, training_updates=0,
                  command=[sys.executable, *sys.argv])
    start = time.monotonic()
    try:
        manifest = dict(
            version=VERSION,
            source={p.name: hashlib_sha(p) for p in HERE.iterdir()
                    if p.suffix in ('.py', '.md')},
            formal_vm_sha256=hashlib_sha(ROOT / 'nexus015g.py'),
            tasks=len(TASKS),
            max_expression_size=MAX_SIZE,
            node_budget=NODE_BUDGET,
        )
        write_json(args.out / 'manifest.json', manifest)
        arms = {}
        for arm in ARMS:
            arm_result, library, mem = run_arm(arm, emit)
            arms[arm] = arm_result
            if arm == 'library':
                save_library(args.out / 'library.json', library)
                reloaded_library, reloaded_mem = load_library(args.out / 'library.json')
                selector = G.Selector()
                reload_checks = []
                for row, task in zip(arm_result['records'], TASKS):
                    if row['found']:
                        get_hold = evaluate_holdout(
                            row['ast'], task['holdout'], reloaded_mem, selector)
                        get_visible = evaluate_holdout(
                            row['ast'], task['visible'], reloaded_mem, selector)
                        reload_checks.append(dict(
                            task_id=row['task_id'],
                            visible=f"{get_visible['correct']}/{get_visible['total']}",
                            holdout=f"{get_hold['correct']}/{get_hold['total']}",
                            ok=(get_visible['correct'] == get_visible['total']
                                and get_hold['correct'] == get_hold['total'])))
                result['library_persistence'] = dict(
                    entries=len(reloaded_library),
                    reload_checks=reload_checks,
                    all_reloaded_correct=bool(reload_checks)
                    and all(item['ok'] for item in reload_checks))
        result.update(
            status='DIAGNOSTIC',
            arms=arms,
            note=('NEXUS-120 bounded typed synthesis + procedure library learning; '
                  'native formal VM; no neural weights; promotion NONE.'),
        )
    except Exception:
        result.update(status='FAIL', error=traceback.format_exc())
        emit('ERROR', dict(detail=result['error']))
    result['seconds'] = time.monotonic() - start
    write_json(args.out / 'summary.json', result)
    write_json(args.out / 'results.json', result)
    report(args.out, result)
    emit('DONE', dict(status=result['status'], folder=str(args.out)))
    archive(args.out)
    return int('error' in result)


def hashlib_sha(path):
    import hashlib
    digest = hashlib.sha256()
    with Path(path).open('rb') as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b''):
            digest.update(chunk)
    return digest.hexdigest()


def write_json(path, data):
    with Path(path).open('x', encoding='utf-8', newline='\n') as stream:
        json.dump(data, stream, indent=2, ensure_ascii=False, allow_nan=False)


if __name__ == '__main__':
    raise SystemExit(main())
