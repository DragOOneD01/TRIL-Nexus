"""NEXUS-085 owner-run curriculum, cold reload, controls and custodian assessment."""

import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
import time
import traceback
from zipfile import ZIP_DEFLATED, ZipFile


HERE = Path(__file__).resolve().parent
ROOT = HERE.parent


def read(path):
    return json.loads(path.read_bytes())


def load(name):
    path = HERE / name
    expected = read(HERE / 'manifest.json')['data'][name]
    data = path.read_bytes()
    if sha256(data).hexdigest() != expected:
        raise ValueError(f'Seal mismatch at {path}')
    return [json.loads(line) for line in data.splitlines()]


def write(path, data):
    with path.open('x', encoding='utf-8', newline='\n') as stream:
        json.dump(data, stream, indent=2, allow_nan=False)
        stream.write('\n')


def verify_sources():
    manifest = read(HERE / 'manifest.json')
    for stated, digest in manifest['sources'].items():
        path = ROOT / stated
        if sha256(path.read_bytes()).hexdigest() != digest:
            raise ValueError(f'Protected source or run receipt changed at {path}')


def teach(rows, native, induction):
    from grammar085 import spans, words

    receipts = []
    for row, record in zip(rows, native.observe(rows), strict=True):
        tokens = record['tokens']
        ((lo, hi, punctuation),) = spans(tokens)
        kind = row['kind']
        if kind == 'coverage':
            induction.add(kind, words(tokens[lo:hi]), row, row['coverage'],
                          native.context(record, lo, hi))
            receipts.append(dict(id=row['id'], certified_public_coverage=row['coverage']))
            continue
        i, j = row['mentions']
        names = words([tokens[i], tokens[j]])
        if not lo <= i < j < hi or i + 1 == j or j - i - 1 > 5 or set(names) != set(row['arguments']):
            raise ValueError(f'Bad educational grounding in {row["id"]}')
        if (kind == 'relation' and (punctuation != '.' or j + 1 != hi)) or (
                kind == 'objective' and (punctuation != '?' or j + 1 >= hi)):
            raise ValueError(f'Unsupported educational component boundary in {row["id"]}')
        accepted, receipt = native.corroborate(row, names)
        direction = [names.index(a) for a in row['arguments']]
        cue = words(tokens[i + 1:j])
        survivors = ([0, 1] if i % 2 == 0 else [1, 0] for i in
                     sorted({world & 1 for world in receipt['compatible']}))
        induction.add(kind, cue, row, direction, native.context(record, i + 1, j),
                      words(tokens[lo:i]), accepted, survivors)
        if kind == 'objective':
            induction.add('bound', words(tokens[j + 1:hi]), row, row['bound'],
                          native.context(record, j + 1, hi), accepted=accepted)
        receipts.append(dict(id=row['id'], accepted=accepted, cue=cue, direction=direction, native=receipt))
    return receipts


def predict(rows, records, native, store):
    from grammar085 import interpret

    predictions = []
    for row, record in zip(rows, records, strict=True):
        candidate, retrieval = interpret(record, store, native.similarity)
        result = trace = None
        if candidate is not None and native.agenda(False)['order']:
            result, trace = native.execute(record['tokens'], candidate)
        predictions.append(dict(id=row['id'], tokens=record['tokens'],
                                candidates=[] if candidate is None else [candidate],
                                selected=None if candidate is None else 0,
                                native=result, trace=trace, retrieval=retrieval))
    return predictions


def public_questions():
    rows = load('public/questions.jsonl')
    if len(rows) != 32 or len({row['id'] for row in rows}) != 32 or any(
            set(row) != {'id', 'text'} for row in rows):
        raise ValueError('Exam worker accepts 32 opaque IDs and raw English inputs')
    return rows


def worker(args):
    os.environ.setdefault('CUBLAS_WORKSPACE_CONFIG', ':4096:8')
    from grammar085 import Induction, Store
    from native085 import Native

    native = Native(args.device)
    folder = args.folder
    store = Store(native.engine, native.parent.memory)
    memory = folder / 'operations.jsonl'
    if args.worker == 'warm':
        curriculum = load('education/demonstrations.jsonl')
        induction = Induction(store)
        receipts = teach([row for row in curriculum if row['stage'] == 'main'], native, induction)
        receipts += teach([row for row in curriculum if row['stage'] == 'initial_error'], native, induction)
        probes = load('education/correction-probe.jsonl')
        probe_records = native.observe(probes)
        initial = predict(probes, probe_records, native, store)
        store.journal.save(folder / 'operations-before-correction.jsonl')
        receipts += teach([row for row in curriculum if row['stage'] == 'correction'], native, induction)
        corrected = predict(probes, probe_records, native, store)
        write(folder / 'correction.json', dict(initial=initial, corrected=corrected))
        store.journal.save(memory)
        write(folder / 'acquisition.json', dict(receipts=receipts, agenda=native.dispatch,
                                                journal_sha256=sha256(memory.read_bytes()).hexdigest()))
        rows = public_questions()
        records = native.observe(rows)
        fit = native.baseline_model()
        write(folder / 'phase-e.json', [dict(id=row['id'], tokens=record['tokens'],
                                             **native.baseline(record, fit))
                                        for row, record in zip(rows, records, strict=True)])
        empty = Store(native.engine, native.parent.memory)
        write(folder / 'before.json', predict(rows, records, native, empty))
        write(folder / 'after.json', predict(rows, records, native, store))
    else:
        if args.worker == 'restart-memory':
            receipt = read(folder / 'acquisition.json')
            if sha256(memory.read_bytes()).hexdigest() != receipt['journal_sha256']:
                raise ValueError('Acquired journal changed before cold reload')
            store = Store(native.engine, native.parent.memory, native.parent.memory.Journal.restore(memory))
        rows = public_questions()
        records = native.observe(rows)
        write(folder / f'{args.worker}.json', predict(rows, records, native, store))
    intact = all(native.engine.hash_model(m) == native.rt.before[name]
                 for name, m in native.rt.allmodels.items())
    extra = [native.engine.hash_model(m) for m in (native.engine.academy.model, native.engine.verifier)]
    if not intact or native.engine.extra_before != extra:
        raise RuntimeError('Historical in-memory weights changed')
    write(folder / f'integrity-{args.worker}.json',
          dict(parent_weights_unchanged=True, frozen_artifacts=native.rt.paths))


def signature(candidate):
    return (sorted(tuple(edge) for edge in candidate['edges']),
            tuple(candidate['query']), candidate['complete'])


def grade(predictions, references):
    if len(predictions) != len(references) or len({r['id'] for r in references}) != len(references):
        raise ValueError('Examination cardinality mismatch')
    refs = {r['id']: r for r in references}
    if set(refs) != {p['id'] for p in predictions}:
        raise ValueError('Examination identity mismatch')
    details = []
    for row in predictions:
        ref = refs[row['id']]
        if row['tokens'] != ref['tokens']:
            raise ValueError(f'Examination tokenization mismatch at {row["id"]}')
        measured = [signature(c) for c in row['candidates']]
        target = None if ref['semantic'] is None else signature(ref['semantic'])
        i = row['selected']
        result = row['native']
        exact = target is not None and i is not None and measured[i] == target
        match = target is not None and result == ref['native'] and bool(row['trace'])
        retrieved = row.get('retrieval', {}).get('retrieved', [])
        bound = measured[i] if i is not None else (None, None, None)
        details.append(dict(id=row['id'], cohort=ref['cohort'], determinate=target is not None,
                            candidate=target is not None and target in measured, exact=exact,
                            native_correct=match, joint=exact and match,
                            correct_from_wrong=match and not exact,
                            native_executed=bool(row['trace']),
                            unsupported=target is None and result is not None and result['status'] != 'UNRESOLVED',
                            retrieval=any(isinstance(cue, dict) for cue in retrieved),
                            relation_cue=any(isinstance(cue, dict) and cue['kind'] == 'relation'
                                             for cue in retrieved),
                            objective_cue=any(isinstance(cue, dict) and cue['kind'] == 'objective'
                                              for cue in retrieved),
                            exact_edges=target is not None and bound[0] == target[0],
                            exact_query=target is not None and bound[1] == target[1]))
    metrics = {}
    for group in ('all', *sorted({r['cohort'] for r in references})):
        items = [r for r in details if group == 'all' or group == r['cohort']]
        metrics[group] = dict(total=len(items), **{field: sum(r[field] for r in items)
                              for field in ('determinate', 'candidate', 'exact', 'native_correct', 'joint',
                                            'correct_from_wrong', 'native_executed', 'unsupported', 'retrieval',
                                            'relation_cue', 'objective_cue', 'exact_edges', 'exact_query')})
    return metrics, details


def correction_result(folder):
    from collections import Counter

    timelines = {}
    for name in ('operations-before-correction.jsonl', 'operations.jsonl'):
        values = [json.loads(line) for line in (folder / name).read_bytes().splitlines()]
        timelines[name] = {value['id']: json.loads(dict(value['typed'])['operation']) for value in values}
    first, last = timelines.values()
    changed = [key for key, op in last.items() if op['withdrawn'] and key in first]
    data = read(folder / 'correction.json')
    ref = load('custodian/correction-reference.jsonl')
    initial, _ = grade(data['initial'], ref)
    corrected, _ = grade(data['corrected'], ref)
    effects = Counter()
    for key in changed:
        op, revised = first[key], last[key]
        effects['revised'] += revised['revision'] > op['revision']
        effects['verified_direction_flips'] += (op['status'] == revised['status'] == 'verified' and
                                               op['binding_constraint'] != revised['binding_constraint'])
    unaffected = all(last[key] == value for key, value in first.items() if key not in changed)
    return dict(initial=initial['all'], corrected=corrected['all'], revisions=dict(effects),
                unaffected_preserved=unaffected,
                demonstrated=effects['verified_direction_flips'] > 0 and unaffected and
                initial['all']['joint'] == 0 and initial['all']['native_executed'] == 1 and
                corrected['all']['joint'] == 1)


def summarize(folder, summary):
    refs = load('custodian/reference.jsonl')
    phases = ('phase-e', 'before', 'after', 'restart-memory', 'restart-empty')
    summary['conditions'] = {}
    for name in phases:
        metrics, details = grade(read(folder / f'{name}.json'), refs)
        summary['conditions'][name] = metrics
        write(folder / f'grade-{name}.json', details)
    results = summary['conditions']
    cold = results['restart-memory']
    correction = correction_result(folder)
    summary['correction'] = correction
    gained = (cold['all']['joint'] > max(results['before']['all']['joint'],
                                        results['restart-empty']['all']['joint'],
                                        results['phase-e']['all']['joint']))
    persisted = all(read(folder / 'after.json')[i] == value for i, value in
                    enumerate(read(folder / 'restart-memory.json')))
    summary['gates'] = dict(joint=cold['all']['joint'] >= 22,
                            combination=cold['unseen-combination']['joint'] >= 6,
                            composition=cold['composition']['joint'] >= 6,
                            safe=cold['all']['unsupported'] == 0, improvement=gained,
                            correction=correction['demonstrated'], persistent_predictions_equal=persisted)
    status = 'BOUNDED_PASS' if all(summary['gates'].values()) else 'PARTIAL' if gained else 'FAIL'
    summary['status'] = status


def run(args):
    start = time.monotonic()
    folder = HERE / 'runs' / str(time.time_ns())
    folder.mkdir(parents=True, exist_ok=False)
    summary = dict(version='NEXUS-085', run_id=folder.name, status='BLOCKED', promotion='NONE',
                   device=args.device, neural_updates=0, command=[sys.executable, *sys.argv])
    exit_code = 0
    try:
        verify_sources()
        for phase in ('warm', 'restart-memory', 'restart-empty'):
            remaining = 255 - (time.monotonic() - start)
            if remaining <= 0:
                raise TimeoutError('Owner workload exceeded the experiment budget')
            command = [sys.executable, '-B', str(Path(__file__).resolve()), '--device', args.device,
                       '--worker', phase, '--folder', str(folder)]
            with (folder / f'{phase}.log').open('x', encoding='utf-8') as log:
                subprocess.run(command, cwd=ROOT, timeout=remaining, check=True,
                               stdout=log, stderr=subprocess.STDOUT)
        summarize(folder, summary)
        verify_sources()
    except Exception:
        summary['status'] = 'BLOCKED'
        summary['error'] = traceback.format_exc()
        print(summary['error'], file=sys.stderr)
        exit_code = 1
    summary['elapsed_seconds'] = round(time.monotonic() - start, 3)
    write(folder / 'summary.json', summary)
    with ZipFile(folder / 'results.zip', 'x', ZIP_DEFLATED) as archive:
        for path in sorted(folder.iterdir()):
            if path != folder / 'results.zip':
                archive.write(path, 'run/' + path.name)
        for name in ('run.py', 'grammar085.py', 'native085.py', 'AGENTS.md', 'REPORT.md', 'manifest.json',
                     'education/demonstrations.jsonl', 'education/correction-probe.jsonl', 'public/questions.jsonl'):
            archive.write(HERE / name, 'source/NEXUS-085/' + name)
    print(summary['status'], folder)
    return exit_code


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--device', choices=('cuda', 'cpu'), default='cuda')
    parser.add_argument('--worker', choices=('warm', 'restart-memory', 'restart-empty'), help=argparse.SUPPRESS)
    parser.add_argument('--folder', type=Path, help=argparse.SUPPRESS)
    args = parser.parse_args()
    if args.worker:
        worker(args)
        return 0
    return run(args)


if __name__ == '__main__':
    raise SystemExit(main())
