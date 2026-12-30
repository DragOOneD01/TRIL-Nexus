"""NEXUS-121 owner entry point: acquisition-order experiment.

Compares five fixed orders of the same eight NEXUS-120 tasks with the same
typed grammar, search budget and empty initial library (only the native add
prelude). Each arm learns its own isolated procedure library from verified
solutions using the native 015G formal VM.

No frozen neural model, no neural training, no external LLM, no sealed exam.
Promotion remains NONE.
"""

import argparse
import hashlib
import json
import os
from pathlib import Path
import random
import sys
import time
import traceback
from zipfile import ZIP_DEFLATED, ZIP_STORED, ZipFile


HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path[1:1] = [str(ROOT), str(ROOT / 'NEXUS-120')]

import nexus015g as G
from tasks120 import TASKS
from synth120 import (
    MAX_SIZE, NODE_BUDGET, add_library_entry, base_memory,
    evaluate_holdout, load_library, save_library, solve_task,
)


VERSION = 'NEXUS-121'
SIMPLE_ORDER = [
    'shift2', 'shift3', 'double', 'triple',
    'double_plus_one', 'triple_plus_one', 'four_x', 'double_plus_three',
]
ARM_SPECS = (
    ('simple_to_complex', SIMPLE_ORDER),
    ('complex_to_simple', list(reversed(SIMPLE_ORDER))),
    ('random_1', None),
    ('random_2', None),
    ('random_3', None),
)
RANDOM_SEEDS = {'random_1': 121001, 'random_2': 121002, 'random_3': 121003}


def _orders():
    task_ids = [task['id'] for task in TASKS]
    if set(task_ids) != set(SIMPLE_ORDER):
        raise ValueError('Task oracle does not match NEXUS-121 order definition')
    result = {}
    for arm, order in ARM_SPECS:
        if order is None:
            order = list(task_ids)
            random.Random(RANDOM_SEEDS[arm]).shuffle(order)
        if set(order) != set(task_ids) or len(order) != len(task_ids):
            raise ValueError(f'Invalid permutation for {arm}')
        result[arm] = order
    if len({tuple(order) for order in result.values()}) != len(result):
        raise ValueError('Acquisition orders must be distinct')
    return result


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


def sha_file(path):
    digest = hashlib.sha256()
    with Path(path).open('rb') as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b''):
            digest.update(chunk)
    return digest.hexdigest()


def write_json(path, data):
    with Path(path).open('x', encoding='utf-8', newline='\n') as stream:
        json.dump(data, stream, indent=2, ensure_ascii=False, allow_nan=False)


def run_arm(arm, order, folder, emit):
    task_by_id = {task['id']: task for task in TASKS}
    mem = base_memory()
    library = {}
    selector = G.Selector()
    records = []
    start = time.perf_counter()
    for position, task_id in enumerate(order, start=1):
        task = task_by_id[task_id]
        library_names = sorted(library)
        solved = solve_task(task['visible'], library_names, mem, selector)
        holdout = evaluate_holdout(solved['ast'], task['holdout'], mem, selector)
        entry_name = None
        if solved['found']:
            entry_name = add_library_entry(
                library, mem, task_id, solved['ast'], solved['used_library'])
        records.append(dict(
            position=position,
            task_id=task_id,
            description=task['description'],
            found=solved['found'],
            reason=solved['reason'],
            nodes=solved['nodes'],
            ast=solved['ast'],
            expression_size=solved['size'],
            used_library=solved['used_library'],
            seconds=solved['seconds'],
            holdout=holdout,
            library_entry=entry_name,
        ))
        emit('TASK', dict(
            arm=arm, position=position, task=task_id,
            found=solved['found'], nodes=solved['nodes'], size=solved['size'],
            used_library=solved['used_library'],
            holdout=f"{holdout['correct']}/{holdout['total']}",
            seconds=round(solved['seconds'], 6)))
    elapsed = time.perf_counter() - start
    arm_folder = folder / 'arms' / arm
    arm_folder.mkdir(parents=True, exist_ok=False)
    save_library(arm_folder / 'library.json', library)
    reloaded_library, reloaded_mem = load_library(arm_folder / 'library.json')
    reload_selector = G.Selector()
    reload_checks = []
    for record, task_id in zip(records, order):
        task = task_by_id[task_id]
        if record['found']:
            visible = evaluate_holdout(
                record['ast'], task['visible'], reloaded_mem, reload_selector)
            holdout = evaluate_holdout(
                record['ast'], task['holdout'], reloaded_mem, reload_selector)
            reload_checks.append(dict(
                task_id=task_id,
                visible=f"{visible['correct']}/{visible['total']}",
                holdout=f"{holdout['correct']}/{holdout['total']}",
                ok=(visible['correct'] == visible['total']
                    and holdout['correct'] == holdout['total'])))
    solved_count = sum(1 for row in records if row['found'])
    return dict(
        arm=arm,
        order=order,
        tasks=len(records),
        solved=solved_count,
        failed=[row['task_id'] for row in records if not row['found']],
        holdout_correct=sum(row['holdout']['correct'] for row in records),
        holdout_total=sum(row['holdout']['total'] for row in records),
        nodes=sum(row['nodes'] for row in records),
        seconds=elapsed,
        library_entries=len(library),
        reused_tasks=sum(1 for row in records if row['used_library']),
        records=records,
        library_persistence=dict(
            entries=len(reloaded_library),
            reload_checks=reload_checks,
            all_reloaded_correct=bool(reload_checks)
            and all(item['ok'] for item in reload_checks)),
    )


def report(folder, data):
    lines = [f"# {VERSION} — {data.get('status')}", '',
             'Production promotion — none.',
             'Acquisition-order experiment: same 8 tasks, typed grammar, budget and empty initial library; native 015G VM only; no neural weights.',
             f"Teacher calls — {data.get('teacher_calls', 0)}; neural training updates — {data.get('training_updates', 0)}.", '']
    if data.get('error'):
        lines += ['## Error', '', '```text', data['error'], '```', '']
    arms = data.get('arms') or {}
    lines += ['## Summary', '',
              '| Arm | Order | Solved | Holdout | Nodes | Seconds | Reused tasks | Library | Persistence |',
              '|---|---|---:|---:|---:|---:|---:|---:|---|']
    for arm, item in arms.items():
        order = ' → '.join(item['order'])
        lines.append(
            f"| {arm} | {order} | {item['solved']}/{item['tasks']} | "
            f"{item['holdout_correct']}/{item['holdout_total']} | {item['nodes']} | "
            f"{item['seconds']:.4f} | {item['reused_tasks']} | {item['library_entries']} | "
            f"{item['library_persistence']['all_reloaded_correct']} |")
    lines.append('')
    for arm, item in arms.items():
        lines += [f"## Arm: {arm}", '',
                  f"- Order: `{ ' → '.join(item['order']) }`.",
                  f"- Failed: `{item['failed']}`.",
                  f"- Library persistence: `{item['library_persistence']['all_reloaded_correct']}`.", '',
                  '| Pos | Task | Found | Size | Nodes | Library used | Holdout | AST |',
                  '|---:|---|---:|---:|---:|---|---:|---|']
        for row in item['records']:
            ast = str(row['ast']).replace('|', '\\|') if row['ast'] is not None else '—'
            lines.append(
                f"| {row['position']} | {row['task_id']} | {row['found']} | "
                f"{row['expression_size']} | {row['nodes']} | {row['used_library']} | "
                f"{row['holdout']['correct']}/{row['holdout']['total']} | `{ast}` |")
        lines.append('')
    lines += ['## Scope note', '',
              'This is a bounded synthetic order experiment on a small typed grammar and the native 015G formal VM. '
              'It does not claim general program synthesis, DreamCoder-scale abstraction learning or neural geometric structures. '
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
        for path in (ROOT / 'NEXUS-120/tasks120.py', ROOT / 'NEXUS-120/synth120.py'):
            if path.is_file():
                zip.write(path, 'source/' + VERSION + '/reused/' + path.name)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    path = args.out.resolve()
    if HERE / 'runs' not in path.parents:
        parser.error('--out must be a child of NEXUS-121/runs')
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
            source={p.name: sha_file(p) for p in HERE.iterdir()
                    if p.suffix in ('.py', '.md')},
            reused_source={
                'NEXUS-120/tasks120.py': sha_file(ROOT / 'NEXUS-120/tasks120.py'),
                'NEXUS-120/synth120.py': sha_file(ROOT / 'NEXUS-120/synth120.py'),
            },
            formal_vm_sha256=sha_file(ROOT / 'nexus015g.py'),
            tasks=len(TASKS),
            max_expression_size=MAX_SIZE,
            node_budget=NODE_BUDGET,
            random_seeds=RANDOM_SEEDS,
        )
        write_json(args.out / 'manifest.json', manifest)
        orders = _orders()
        emit('ORDERS', dict(orders=orders))
        arms = {}
        for arm in ARM_SPECS:
            arm_name = arm[0]
            arms[arm_name] = run_arm(arm_name, orders[arm_name], args.out, emit)
        result.update(
            status='DIAGNOSTIC',
            orders=orders,
            arms=arms,
            note=('NEXUS-121 bounded acquisition-order experiment; native formal VM; '
                  'no neural weights; promotion NONE.'),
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


if __name__ == '__main__':
    raise SystemExit(main())
