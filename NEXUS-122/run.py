"""NEXUS-122 owner entry point: whole-root procedure library order experiment.

Extends the frozen NEXUS-121 whole-root library setup to 16 affine tasks and
seven fixed acquisition orders. Each solved task stores its complete verified
procedure as a reusable unary library entry; each arm resets its own library
and memory. Native 015G VM execution/verification only. No neural weights, no
frozen neural model, no external LLM, no sealed exam. Promotion remains NONE.
"""

import argparse
import hashlib
import json
from pathlib import Path
import random
import sys
import time
import traceback
from zipfile import ZIP_DEFLATED, ZIP_STORED, ZipFile


HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path[1:1] = [str(ROOT), str(ROOT / 'NEXUS-120'), str(ROOT / 'NEXUS-122')]

import nexus015g as G
from tasks122 import TASKS
from synth120 import (
    MAX_SIZE, NODE_BUDGET, add_library_entry, base_memory,
    evaluate_holdout, load_library, save_library, solve_task,
)


VERSION = 'NEXUS-122'
SIMPLE_ORDER = [
    'shift2', 'shift3', 'shift4', 'double', 'triple',
    'double_plus_one', 'triple_plus_one', 'four_x',
    'double_plus_three', 'double_plus_five', 'five_x',
    'quadruple_plus_one', 'quadruple_plus_two', 'six_x',
    'eight_x', 'five_x_plus_one',
]
ARM_SPECS = (
    ('simple_to_complex', SIMPLE_ORDER),
    ('complex_to_simple', list(reversed(SIMPLE_ORDER))),
    ('random_1', None),
    ('random_2', None),
    ('random_3', None),
    ('random_4', None),
    ('random_5', None),
)
RANDOM_SEEDS = {
    'random_1': 122001,
    'random_2': 122002,
    'random_3': 122003,
    'random_4': 122004,
    'random_5': 122005,
}
SAMPLE_INPUTS = (0, 1, 2, 3)
VM_LIMIT = 200000
VM_SECONDS = 3


def _orders():
    task_ids = [task['id'] for task in TASKS]
    if set(task_ids) != set(SIMPLE_ORDER) or len(task_ids) != len(SIMPLE_ORDER):
        raise ValueError('Task oracle does not match NEXUS-122 order definition')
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


def evaluate_library_call(mem, selector, name, x):
    """Execute one whole-root library entry on a literal input."""
    try:
        result, _steps = G.VM(mem, selector, VM_LIMIT, VM_SECONDS).run(
            ('call', name, [('num', int(x))]))
    except G.Blocked:
        return None
    return result if type(result) is int else None


def run_arm(arm, order, folder, emit):
    task_by_id = {task['id']: task for task in TASKS}
    mem = base_memory()
    library = {}
    selector = G.Selector()
    records = []
    start = time.perf_counter()
    for position, task_id in enumerate(order, start=1):
        task = task_by_id[task_id]
        solved = solve_task(task['visible'], sorted(library), mem, selector)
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
            library_entries_after=len(library),
        ))
        emit('TASK', dict(
            arm=arm, position=position, task=task_id,
            found=solved['found'], nodes=solved['nodes'], size=solved['size'],
            used_library=solved['used_library'],
            holdout=f"{holdout['correct']}/{holdout['total']}",
            library_entry=entry_name,
            seconds=round(solved['seconds'], 6)))
    elapsed = time.perf_counter() - start
    arm_folder = folder / 'arms' / arm
    arm_folder.mkdir(parents=True, exist_ok=False)

    # Snapshot library-entry outputs before saving so reload can be compared.
    pre_save_selector = G.Selector()
    pre_save_outputs = {
        name: [evaluate_library_call(mem, pre_save_selector, name, x)
               for x in SAMPLE_INPUTS]
        for name in sorted(library)
    }
    save_library(arm_folder / 'library.json', library)
    reloaded_library, reloaded_mem = load_library(arm_folder / 'library.json')
    reload_selector = G.Selector()
    entries_match = (len(reloaded_library) == len(library)
                     and set(reloaded_library) == set(library))
    reload_checks = []
    for record in records:
        if not record['found']:
            continue
        task = task_by_id[record['task_id']]
        visible = evaluate_holdout(
            record['ast'], task['visible'], reloaded_mem, reload_selector)
        holdout = evaluate_holdout(
            record['ast'], task['holdout'], reloaded_mem, reload_selector)
        reload_checks.append(dict(
            task_id=record['task_id'],
            visible=f"{visible['correct']}/{visible['total']}",
            holdout=f"{holdout['correct']}/{holdout['total']}",
            ok=(visible['correct'] == visible['total']
                and holdout['correct'] == holdout['total'])))
    entry_checks = []
    for name in sorted(reloaded_library):
        before = pre_save_outputs.get(name)
        after = [evaluate_library_call(reloaded_mem, reload_selector, name, x)
                 for x in SAMPLE_INPUTS]
        values_ok = (before is not None
                     and all(value is not None for value in before)
                     and all(value is not None for value in after)
                     and before == after)
        entry_checks.append(dict(
            name=name,
            task_id=reloaded_library[name].get('task_id'),
            sample_inputs=list(SAMPLE_INPUTS),
            before_outputs=before,
            after_outputs=after,
            ok=bool(values_ok)))
    persistence_ok = (bool(reload_checks)
                      and entries_match
                      and all(item['ok'] for item in reload_checks)
                      and all(item['ok'] for item in entry_checks))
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
        library=[
            dict(name=entry['name'], task_id=entry['task_id'],
                 ast=entry['ast'],
                 used_previous_library=entry['used_previous_library'])
            for entry in library.values()
        ],
        records=records,
        library_persistence=dict(
            entries=len(reloaded_library),
            entries_match=entries_match,
            reload_checks=reload_checks,
            entry_checks=entry_checks,
            all_reloaded_correct=persistence_ok),
    )


def report(folder, data):
    lines = [f"# {VERSION} — {data.get('status')}", '',
             'Production promotion — none.',
             'Whole-root procedure library acquisition-order experiment on the native 015G formal VM; 16 tasks, 7 fixed orders; no neural weights.',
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
                  '| Pos | Task | Found | Size | Nodes | Lib used | Holdout | Library entry | Solved AST |',
                  '|---:|---|---:|---:|---:|---|---:|---|---|']
        for row in item['records']:
            ast = str(row['ast']).replace('|', '\\|') if row['ast'] is not None else '—'
            lines.append(
                f"| {row['position']} | {row['task_id']} | {row['found']} | "
                f"{row['expression_size']} | {row['nodes']} | {row['used_library']} | "
                f"{row['holdout']['correct']}/{row['holdout']['total']} | "
                f"{row['library_entry'] or '—'} | `{ast}` |")
        lines.append('')
        if item['library']:
            lines += ['### Learned whole-root procedures', '',
                      '| Name | Task | Used previous library | AST |',
                      '|---|---|---:|---|']
            for entry in item['library']:
                ast = str(entry['ast']).replace('|', '\\|')
                lines.append(
                    f"| {entry['name']} | {entry['task_id']} | "
                    f"{entry['used_previous_library']} | `{ast}` |")
            lines.append('')
    lines += ['## Scope note', '',
              'Whole-root library entries are complete verified unary procedures stored as '
              '`learned_<task_id>(a)` and reused by later tasks through the bounded size-5 '
              'typed grammar. They are not shared-subexpression abstractions and not a '
              'phrase-to-answer lookup; all candidate execution and verification use the '
              'native 015G VM. This is a bounded synthetic experiment; it does not claim '
              'general program synthesis, DreamCoder-scale library learning or neural '
              'geometric structures. Promotion remains NONE.', '']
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
        for rel in ('NEXUS-120/tasks120.py', 'NEXUS-120/synth120.py',
                    'NEXUS-121/run.py'):
            path = ROOT / rel
            if path.is_file():
                zip.write(path, 'source/' + VERSION + '/reused/' + path.name)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    path = args.out.resolve()
    if HERE / 'runs' not in path.parents:
        parser.error('--out must be a child of NEXUS-122/runs')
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
                'NEXUS-121/run.py': sha_file(ROOT / 'NEXUS-121/run.py'),
            },
            formal_vm_sha256=sha_file(ROOT / 'nexus015g.py'),
            tasks=len(TASKS),
            max_expression_size=MAX_SIZE,
            node_budget=NODE_BUDGET,
            sample_inputs=list(SAMPLE_INPUTS),
            random_seeds=RANDOM_SEEDS,
        )
        write_json(args.out / 'manifest.json', manifest)
        orders = _orders()
        emit('ORDERS', dict(orders=orders))
        arms = {}
        for arm_name, _ in ARM_SPECS:
            arms[arm_name] = run_arm(arm_name, orders[arm_name], args.out, emit)
        result.update(
            status='DIAGNOSTIC',
            orders=orders,
            arms=arms,
            note=('NEXUS-122 whole-root procedure library order experiment; '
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


if __name__ == '__main__':
    raise SystemExit(main())
