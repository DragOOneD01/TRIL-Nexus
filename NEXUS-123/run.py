"""NEXUS-123 owner entry point: deferred competency acquisition.

Two-phase extension of the NEXUS-122 whole-root procedure library:
1. initial acquisition pass in a fixed order (same behavior as NEXUS-122);
2. deferred recovery sweeps over tasks that failed, using only the library
   accumulated from verified solves. Holdout examples are never used to decide
   retries.

Native 015G VM execution/verification only. No neural weights, no external
LLM, no sealed exam. Promotion remains NONE.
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
sys.path[1:1] = [
    str(ROOT), str(ROOT / 'NEXUS-120'), str(ROOT / 'NEXUS-122'),
    str(ROOT / 'NEXUS-123'),
]

import nexus015g as G
from tasks122 import TASKS
from synth120 import (
    MAX_SIZE, NODE_BUDGET, add_library_entry, base_memory,
    evaluate_holdout, load_library, save_library, solve_task,
)


VERSION = 'NEXUS-123'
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
MAX_RECOVERY_SWEEPS = len(TASKS)


def _orders():
    task_ids = [task['id'] for task in TASKS]
    if set(task_ids) != set(SIMPLE_ORDER) or len(task_ids) != len(SIMPLE_ORDER):
        raise ValueError('Task oracle does not match NEXUS-123 order definition')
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


def attempt_task(arm, task, position, phase, sweep, attempt_number,
                 mem, selector, library, emit):
    """Run one search attempt on visible examples and add a verified entry."""
    solved = solve_task(task['visible'], sorted(library), mem, selector)
    holdout = evaluate_holdout(solved['ast'], task['holdout'], mem, selector)
    entry_name = None
    if solved['found']:
        entry_name = add_library_entry(
            library, mem, task['id'], solved['ast'], solved['used_library'])
    record = dict(
        task_id=task['id'],
        position=position,
        phase=phase,
        sweep=sweep,
        attempt=attempt_number,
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
    )
    emit('ATTEMPT', dict(
        arm=arm, phase=phase, sweep=sweep, attempt=attempt_number,
        position=position, task=task['id'], found=solved['found'],
        nodes=solved['nodes'], size=solved['size'],
        used_library=solved['used_library'],
        holdout=f"{holdout['correct']}/{holdout['total']}",
        library_entry=entry_name, seconds=round(solved['seconds'], 6)))
    return record


def run_arm(arm, order, folder, emit):
    task_by_id = {task['id']: task for task in TASKS}
    mem = base_memory()
    library = {}
    selector = G.Selector()
    attempt_counts = {task_id: 0 for task_id in order}
    initial_records = []
    pending = []
    start = time.perf_counter()
    initial_start = time.perf_counter()
    for position, task_id in enumerate(order, start=1):
        task = task_by_id[task_id]
        attempt_counts[task_id] += 1
        record = attempt_task(
            arm, task, position, 'initial', 0, attempt_counts[task_id],
            mem, selector, library, emit)
        initial_records.append(record)
        if not record['found']:
            pending.append((position, task_id))
    initial_seconds = time.perf_counter() - initial_start

    recovery_attempts = []
    sweeps = 0
    stop_reason = 'no_pending'
    recovery_start = time.perf_counter()
    while pending:
        if sweeps >= MAX_RECOVERY_SWEEPS:
            stop_reason = 'max_recovery_sweeps'
            break
        sweeps += 1
        entries_before = len(library)
        next_pending = []
        for position, task_id in pending:
            task = task_by_id[task_id]
            attempt_counts[task_id] += 1
            record = attempt_task(
                arm, task, position, 'recovery', sweeps,
                attempt_counts[task_id], mem, selector, library, emit)
            recovery_attempts.append(record)
            if not record['found']:
                next_pending.append((position, task_id))
        pending = next_pending
        if not pending:
            stop_reason = 'all_pending_resolved'
            break
        if len(library) == entries_before:
            stop_reason = 'no_library_growth'
            break
    recovery_seconds = time.perf_counter() - recovery_start

    initial_by_task = {record['task_id']: record for record in initial_records}
    recovery_by_task = {}
    for record in recovery_attempts:
        recovery_by_task.setdefault(record['task_id'], []).append(record)
    final_records = []
    for position, task_id in enumerate(order, start=1):
        task = task_by_id[task_id]
        initial = initial_by_task[task_id]
        retries = recovery_by_task.get(task_id, [])
        success = initial if initial['found'] else None
        if success is None:
            success = next((record for record in retries if record['found']), None)
        all_attempts = [initial, *retries]
        final_records.append(dict(
            position=position,
            task_id=task_id,
            description=task['description'],
            initial_found=initial['found'],
            recovered=bool(not initial['found'] and success is not None),
            final_found=success is not None,
            final_ast=success['ast'] if success else None,
            final_expression_size=success['expression_size'] if success else None,
            final_used_library=success['used_library'] if success else False,
            final_holdout=success['holdout'] if success else dict(
                correct=0, total=len(task['holdout']), results=[]),
            library_entry=success['library_entry'] if success else None,
            attempts=len(all_attempts),
            initial_nodes=initial['nodes'],
            recovery_nodes=sum(record['nodes'] for record in retries),
            total_nodes=sum(record['nodes'] for record in all_attempts),
            initial_seconds=initial['seconds'],
            recovery_seconds=sum(record['seconds'] for record in retries),
            total_seconds=sum(record['seconds'] for record in all_attempts),
        ))

    wall_seconds = time.perf_counter() - start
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
    for record in final_records:
        if not record['final_found']:
            continue
        task = task_by_id[record['task_id']]
        visible = evaluate_holdout(
            record['final_ast'], task['visible'], reloaded_mem, reload_selector)
        holdout = evaluate_holdout(
            record['final_ast'], task['holdout'], reloaded_mem, reload_selector)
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

    recovered = [record for record in final_records if record['recovered']]
    final_solved = sum(1 for record in final_records if record['final_found'])
    initial_solved = sum(1 for record in final_records if record['initial_found'])
    initial_nodes = sum(record['initial_nodes'] for record in final_records)
    recovery_nodes = sum(record['recovery_nodes'] for record in final_records)
    return dict(
        arm=arm,
        order=order,
        tasks=len(final_records),
        initial_solved=initial_solved,
        initial_failed=[record['task_id'] for record in final_records
                        if not record['initial_found']],
        initial_holdout_correct=sum(
            initial_by_task[task_id]['holdout']['correct'] for task_id in order),
        initial_holdout_total=sum(
            initial_by_task[task_id]['holdout']['total'] for task_id in order),
        initial_reused_tasks=sum(
            1 for record in initial_records if record['used_library']),
        initial_nodes=initial_nodes,
        initial_seconds=initial_seconds,
        recovered_count=len(recovered),
        recovered_tasks=[record['task_id'] for record in recovered],
        recovered_holdout_correct=sum(
            record['final_holdout']['correct'] for record in recovered),
        solved=final_solved,
        failed=[record['task_id'] for record in final_records
                if not record['final_found']],
        holdout_correct=sum(
            record['final_holdout']['correct'] for record in final_records),
        holdout_total=sum(
            record['final_holdout']['total'] for record in final_records),
        reused_tasks=sum(
            1 for record in final_records if record['final_used_library']),
        recovery_attempts_count=len(recovery_attempts),
        recovery_sweeps=sweeps,
        recovery_stop_reason=stop_reason,
        recovery_nodes=recovery_nodes,
        recovery_seconds=recovery_seconds,
        total_nodes=initial_nodes + recovery_nodes,
        seconds=wall_seconds,
        library_entries=len(library),
        library=[
            dict(name=entry['name'], task_id=entry['task_id'],
                 ast=entry['ast'],
                 used_previous_library=entry['used_previous_library'])
            for entry in library.values()
        ],
        initial_records=initial_records,
        recovery_attempts=recovery_attempts,
        final_records=final_records,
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
             'Deferred competency acquisition: initial NEXUS-122 pass followed by recovery sweeps over failed tasks using only the accumulated whole-root library; native 015G VM; no neural weights.',
             f"Teacher calls — {data.get('teacher_calls', 0)}; neural training updates — {data.get('training_updates', 0)}.", '']
    if data.get('error'):
        lines += ['## Error', '', '```text', data['error'], '```', '']
    arms = data.get('arms') or {}
    lines += ['## Summary', '',
              '| Arm | Initial | Recovered | Final | Holdout | Initial nodes | Recovery nodes | Total nodes | Retry sweeps | Seconds | Reused final | Library | Persistence |',
              '|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|']
    for arm, item in arms.items():
        lines.append(
            f"| {arm} | {item['initial_solved']}/{item['tasks']} | "
            f"{item['recovered_count']} | {item['solved']}/{item['tasks']} | "
            f"{item['holdout_correct']}/{item['holdout_total']} | "
            f"{item['initial_nodes']} | {item['recovery_nodes']} | "
            f"{item['total_nodes']} | {item['recovery_sweeps']} | "
            f"{item['seconds']:.4f} | {item['reused_tasks']} | "
            f"{item['library_entries']} | "
            f"{item['library_persistence']['all_reloaded_correct']} |")
    lines.append('')
    for arm, item in arms.items():
        lines += [f"## Arm: {arm}", '',
                  f"- Order: `{ ' → '.join(item['order']) }`.",
                  f"- Initial failed: `{item['initial_failed']}`.",
                  f"- Recovered: `{item['recovered_tasks']}`.",
                  f"- Still failed: `{item['failed']}`.",
                  f"- Recovery sweeps: `{item['recovery_sweeps']}`; stop reason: `{item['recovery_stop_reason']}`; retry attempts: `{item['recovery_attempts_count']}`.",
                  f"- Cost: initial {item['initial_nodes']} nodes / {item['initial_seconds']:.4f}s; recovery {item['recovery_nodes']} nodes / {item['recovery_seconds']:.4f}s; total {item['total_nodes']} nodes.",
                  f"- Library persistence: `{item['library_persistence']['all_reloaded_correct']}`.", '',
                  '| Pos | Task | Initial | Recovered | Final | Attempts | Init nodes | Retry nodes | Total nodes | Lib used final | Holdout | Entry | Final AST |',
                  '|---:|---|---:|---:|---:|---:|---:|---:|---:|---|---:|---|---|']
        for row in item['final_records']:
            ast = str(row['final_ast']).replace('|', '\\|') if row['final_ast'] is not None else '—'
            lines.append(
                f"| {row['position']} | {row['task_id']} | {row['initial_found']} | "
                f"{row['recovered']} | {row['final_found']} | {row['attempts']} | "
                f"{row['initial_nodes']} | {row['recovery_nodes']} | "
                f"{row['total_nodes']} | {row['final_used_library']} | "
                f"{row['final_holdout']['correct']}/{row['final_holdout']['total']} | "
                f"{row['library_entry'] or '—'} | `{ast}` |")
        lines.append('')
        if item['recovery_attempts']:
            lines += ['### Recovery attempt trace', '',
                      '| Task | Sweep | Attempt | Found | Size | Nodes | Lib used | Holdout | Entry |',
                      '|---|---:|---:|---:|---:|---:|---|---:|---|']
            for row in item['recovery_attempts']:
                size = row['expression_size'] if row['expression_size'] is not None else '—'
                lines.append(
                    f"| {row['task_id']} | {row['sweep']} | {row['attempt']} | "
                    f"{row['found']} | {size} | {row['nodes']} | "
                    f"{row['used_library']} | "
                    f"{row['holdout']['correct']}/{row['holdout']['total']} | "
                    f"{row['library_entry'] or '—'} |")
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
              'Phase 1 reproduces the NEXUS-122 fixed-order acquisition pass. Phase 2 retries only failed tasks, in original order, after the accumulated library changes, until pending tasks are resolved or a sweep adds no new procedure. Holdout examples are scoring-only and never decide retries. No grammar expansion, no size-limit increase, no new procedures beyond verified whole-root library entries, no neural weights and no external LLM. This is a bounded synthetic experiment; it does not demonstrate autonomous prerequisite discovery or semantic analogy, and promotion remains NONE.', '']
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
                    'NEXUS-122/tasks122.py', 'NEXUS-122/run.py'):
            path = ROOT / rel
            if path.is_file():
                zip.write(path, 'source/' + VERSION + '/reused/' + path.name)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    path = args.out.resolve()
    if HERE / 'runs' not in path.parents:
        parser.error('--out must be a child of NEXUS-123/runs')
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
                'NEXUS-122/tasks122.py': sha_file(ROOT / 'NEXUS-122/tasks122.py'),
                'NEXUS-122/run.py': sha_file(ROOT / 'NEXUS-122/run.py'),
            },
            formal_vm_sha256=sha_file(ROOT / 'nexus015g.py'),
            tasks=len(TASKS),
            max_expression_size=MAX_SIZE,
            node_budget=NODE_BUDGET,
            max_recovery_sweeps=MAX_RECOVERY_SWEEPS,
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
            note=('NEXUS-123 deferred competency acquisition on the NEXUS-122 '
                  'whole-root procedure library; native formal VM; no neural '
                  'weights; promotion NONE.'),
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
