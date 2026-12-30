"""NEXUS-121R2 owner entry point: acquisition order with real abstraction library.

Fix over NEXUS-121R1: persisted abstraction definition hashes now use a
canonical JSON form of the AST that is stable across JSON reload (tuple/list
argument normalization). Same five acquisition orders, eight tasks, grammar,
budget and abstraction-learning rule as NEXUS-121R1. Native 015G VM only; no
neural weights, no external LLM; promotion remains NONE.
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
    str(ROOT), str(ROOT / 'NEXUS-120'),
    str(ROOT / 'NEXUS-121R1'), str(ROOT / 'NEXUS-121R2'),
]

import nexus015g as G
from tasks120 import TASKS
from synth120 import (
    MAX_SIZE, NODE_BUDGET, base_memory, evaluate_holdout, solve_task,
)
from synth121r1 import (
    ABSTRACTION_MIN_SUPPORT, ABSTRACTION_SAMPLE_INPUTS,
    compress_expression, evaluate_abstraction, expand_expression, expr_size,
)
from synth121r2 import ast_hash, learn_abstractions, load_library, save_library


VERSION = 'NEXUS-121R2'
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
        raise ValueError('Task oracle does not match NEXUS-121R2 order definition')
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
    raw_solutions = {}
    records = []
    start = time.perf_counter()
    for position, task_id in enumerate(order, start=1):
        task = task_by_id[task_id]
        library_names = sorted(library)
        solved = solve_task(task['visible'], library_names, mem, selector)
        holdout = evaluate_holdout(solved['ast'], task['holdout'], mem, selector)
        added = []
        raw_ast = None
        compressed_ast = None
        if solved['found']:
            raw_ast = expand_expression(solved['ast'], library)
            raw_solutions[task_id] = raw_ast
            added = learn_abstractions(library, mem, raw_solutions)
            compressed_ast = compress_expression(raw_ast, library)
        records.append(dict(
            position=position,
            task_id=task_id,
            description=task['description'],
            found=solved['found'],
            reason=solved['reason'],
            nodes=solved['nodes'],
            ast=solved['ast'],
            raw_ast=raw_ast,
            compressed_ast=compressed_ast,
            expression_size=solved['size'],
            used_library=solved['used_library'],
            seconds=solved['seconds'],
            holdout=holdout,
            library_entries_after=len(library),
            added_abstractions=[
                dict(name=entry['name'],
                     support_task_ids=entry['support_task_ids'],
                     base_size=expr_size(entry['ast']))
                for entry in added
            ],
        ))
        emit('TASK', dict(
            arm=arm, position=position, task=task_id,
            found=solved['found'], nodes=solved['nodes'], size=solved['size'],
            used_library=solved['used_library'],
            holdout=f"{holdout['correct']}/{holdout['total']}",
            abstractions=[entry['name'] for entry in added],
            seconds=round(solved['seconds'], 6)))
    elapsed = time.perf_counter() - start
    arm_folder = folder / 'arms' / arm
    arm_folder.mkdir(parents=True, exist_ok=False)

    # Snapshot abstraction outputs before saving so reload can be compared.
    pre_save_selector = G.Selector()
    abstraction_pre_save = {
        name: [evaluate_abstraction(name, x, mem, pre_save_selector)
               for x in ABSTRACTION_SAMPLE_INPUTS]
        for name in sorted(library)
    }
    save_library(arm_folder / 'library.json', library)
    reloaded_library, reloaded_mem = load_library(arm_folder / 'library.json')
    reload_selector = G.Selector()
    base_mem = base_memory()
    base_selector = G.Selector()
    reload_checks = []
    for record in records:
        if not record['found']:
            continue
        task = task_by_id[record['task_id']]
        solved_visible = evaluate_holdout(
            record['ast'], task['visible'], reloaded_mem, reload_selector)
        solved_holdout = evaluate_holdout(
            record['ast'], task['holdout'], reloaded_mem, reload_selector)
        raw_visible = evaluate_holdout(
            record['raw_ast'], task['visible'], base_mem, base_selector)
        raw_holdout = evaluate_holdout(
            record['raw_ast'], task['holdout'], base_mem, base_selector)
        compressed_visible = evaluate_holdout(
            record['compressed_ast'], task['visible'], reloaded_mem, reload_selector)
        compressed_holdout = evaluate_holdout(
            record['compressed_ast'], task['holdout'], reloaded_mem, reload_selector)

        def count(result):
            return f"{result['correct']}/{result['total']}"

        ok = all(result['correct'] == result['total']
                 for result in (solved_visible, solved_holdout,
                                raw_visible, raw_holdout,
                                compressed_visible, compressed_holdout))
        reload_checks.append(dict(
            task_id=record['task_id'],
            solved_visible=count(solved_visible),
            solved_holdout=count(solved_holdout),
            raw_visible=count(raw_visible),
            raw_holdout=count(raw_holdout),
            compressed_visible=count(compressed_visible),
            compressed_holdout=count(compressed_holdout),
            ok=ok))
    abstraction_checks = []
    for name in sorted(reloaded_library):
        entry = reloaded_library[name]
        before = abstraction_pre_save.get(name)
        after = [evaluate_abstraction(name, x, reloaded_mem, reload_selector)
                 for x in ABSTRACTION_SAMPLE_INPUTS]
        actual_hash = ast_hash(entry['ast'])
        original_hash = ast_hash(library[name]['ast'])
        hash_ok = (actual_hash == entry.get('definition_sha256')
                   and actual_hash == original_hash)
        values_ok = (before is not None
                     and all(value is not None for value in before)
                     and all(value is not None for value in after)
                     and before == after)
        abstraction_checks.append(dict(
            name=name,
            support_task_ids=entry.get('support_task_ids', []),
            sample_inputs=list(ABSTRACTION_SAMPLE_INPUTS),
            before_outputs=before,
            after_outputs=after,
            hash_ok=bool(hash_ok),
            values_ok=bool(values_ok),
            ok=bool(hash_ok and values_ok)))
    entries_match = (len(reloaded_library) == len(library)
                     and set(reloaded_library) == set(library))
    persistence_ok = (bool(reload_checks)
                      and entries_match
                      and all(item['ok'] for item in reload_checks)
                      and all(item['ok'] for item in abstraction_checks))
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
        abstractions=[
            dict(name=entry['name'],
                 support_task_ids=entry['support_task_ids'],
                 ast=entry['ast'],
                 definition_sha256=entry['definition_sha256'])
            for entry in library.values()
        ],
        records=records,
        library_persistence=dict(
            entries=len(reloaded_library),
            entries_match=entries_match,
            reload_checks=reload_checks,
            abstraction_checks=abstraction_checks,
            all_reloaded_correct=persistence_ok),
    )


def report(folder, data):
    lines = [f"# {VERSION} — {data.get('status')}", '',
             'Production promotion — none.',
             'Acquisition order with real shared-subexpression abstraction library; canonical AST hashes across reload; native 015G VM only; no neural weights.',
             f"Teacher calls — {data.get('teacher_calls', 0)}; neural training updates — {data.get('training_updates', 0)}.", '']
    if data.get('error'):
        lines += ['## Error', '', '```text', data['error'], '```', '']
    arms = data.get('arms') or {}
    lines += ['## Summary', '',
              '| Arm | Order | Solved | Holdout | Nodes | Seconds | Reused tasks | Abstractions | Persistence |',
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
                  f"- Abstractions: `{[(a['name'], a['support_task_ids']) for a in item['abstractions']]}`.",
                  f"- Library persistence: `{item['library_persistence']['all_reloaded_correct']}`.", '']
        if item['abstractions']:
            lines += ['| Abstraction | Support tasks | Body AST |',
                      '|---|---|---|']
            for abstraction in item['abstractions']:
                body = str(abstraction['ast']).replace('|', '\\|')
                support = ', '.join(abstraction['support_task_ids'])
                lines.append(
                    f"| {abstraction['name']} | {support} | `{body}` |")
            lines.append('')
        lines += ['| Pos | Task | Found | Size | Nodes | Lib used | Holdout | Abstractions added | Solved AST |',
                  '|---:|---|---:|---:|---:|---|---:|---|---|']
        for row in item['records']:
            ast = str(row['ast']).replace('|', '\\|') if row['ast'] is not None else '—'
            added = ','.join(x['name'] for x in row['added_abstractions']) or '—'
            lines.append(
                f"| {row['position']} | {row['task_id']} | {row['found']} | "
                f"{row['expression_size']} | {row['nodes']} | {row['used_library']} | "
                f"{row['holdout']['correct']}/{row['holdout']['total']} | {added} | `{ast}` |")
        lines.append('')
    lines += ['## Scope note', '',
              'Abstractions are shared base subexpressions (size >= 2, containing `a`) '
              'extracted only after appearing in at least two distinct solved tasks; '
              'they are composed as reusable unary procedures, not stored as a lookup table of task answers. '
              'Some shared subexpressions can coincide with a task root, and this is exact structural sharing '
              'rather than full anti-unification or DreamCoder-scale library learning. '
              'NEXUS-121R2 fixes only the persisted-definition hash encoding; the failed NEXUS-121R1 run is preserved. '
              'This is a bounded synthetic acquisition-order experiment over a small typed grammar and the native 015G formal VM. '
              'It does not claim general program synthesis or neural geometric structures. '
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
        for rel in ('NEXUS-120/tasks120.py', 'NEXUS-120/synth120.py',
                    'NEXUS-121R1/synth121r1.py', 'NEXUS-121R1/run.py'):
            path = ROOT / rel
            if path.is_file():
                zip.write(path, 'source/' + VERSION + '/reused/' + path.name)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    path = args.out.resolve()
    if HERE / 'runs' not in path.parents:
        parser.error('--out must be a child of NEXUS-121R2/runs')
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
                'NEXUS-121R1/synth121r1.py': sha_file(ROOT / 'NEXUS-121R1/synth121r1.py'),
                'NEXUS-121R1/run.py': sha_file(ROOT / 'NEXUS-121R1/run.py'),
            },
            formal_vm_sha256=sha_file(ROOT / 'nexus015g.py'),
            tasks=len(TASKS),
            max_expression_size=MAX_SIZE,
            node_budget=NODE_BUDGET,
            abstraction_min_support=ABSTRACTION_MIN_SUPPORT,
            abstraction_sample_inputs=list(ABSTRACTION_SAMPLE_INPUTS),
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
            note=('NEXUS-121R2 shared-subexpression abstraction library order experiment; '
                  'canonical persisted AST hashes; native formal VM; no neural weights; promotion NONE.'),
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
