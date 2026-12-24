"""Owner-run open vocabulary acquisition, cold persistence and native retention."""

import argparse
import importlib.util
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import time
import traceback
from zipfile import ZIP_DEFLATED, ZipFile


HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
R3 = ROOT / 'NEXUS-090R3'
R2 = ROOT / 'NEXUS-090R2'
PARENT_RUN = R3 / 'runs/evaluate-1797879711818162900'
sys.path.insert(1, str(R3))
spec = importlib.util.spec_from_file_location('nexus090r3_owner_release', R3 / 'run.py')
previous = importlib.util.module_from_spec(spec)
spec.loader.exec_module(previous)
parent, old, FIT = previous.parent, previous.old, previous.FIT


def verify():
    manifest = parent.read(HERE / 'manifest.json')
    for path, digest in manifest['files'].items():
        old.sealed(ROOT / path, digest)
    previous.verify()
    return manifest


def setup(device):
    os.environ.setdefault('CUBLAS_WORKSPACE_CONFIG', ':4096:8')
    from align090 import shells
    from history090 import evidence, lexicon
    from lexical090r3 import LexicalEvidence
    from runtime090r4 import Runtime

    core = Runtime(device)
    base = old.memory(core, old.R1 / 'operations.jsonl', old.BASE)
    core.learned = old.memory(core, old.R88 / 'transformations.jsonl', old.TRANSFORM)
    vocabulary = lexicon(evidence())
    family = shells(core.learned, base)
    head = old.load_head(core, FIT)
    parent.attach(core, base, vocabulary, family, head, 'C')
    core.lexical = LexicalEvidence(core.engine, vocabulary)
    return core, base, vocabulary, family, head


def turn(dialogue, text, emit, case):
    before = list(dialogue.world)
    event = dialogue.speak(text)
    result = event.get('interpretation', {})
    emit('TURN', dict(case=case, pid=os.getpid(), turn=event['turn'], input=text, response=event['response'],
                      acquisition=event.get('acquisition'), lexical=result.get('lexical'),
                      native=result.get('native', event.get('relational')),
                      frontier=result.get('residual', {}).get('hrl_calls')))
    return dict(before=before, event=event, pid=os.getpid())


def cases():
    lexical = [dict(id=row['id'], setup=row['setup'], questions=[row['text']], cold=row['reload'])
               for row in parent.read(R2 / 'public.json')]
    return {'lexical': lexical, 'acquisition': parent.read(HERE / 'public.json')}


def worker(device, folder, cold=False):
    from dialogue090r4 import Dialogue
    core, base, _, _, _ = setup(device)
    emit = parent.logger(folder / 'diagnostics.jsonl')
    data = parent.reopen(folder / 'warm.json') if cold else dict(cases={}, processes=[])
    source = cases()
    for suite, items in source.items():
        for case in items:
            case_id = case['id']
            path = folder / 'conversations' / case_id
            if cold and not case['cold']:
                continue
            dialogue = Dialogue(core, base, path)
            if cold:
                previous_pid = data['cases'][case_id]['setup_pid']
                if previous_pid == os.getpid() or not dialogue.turn:
                    raise RuntimeError(f'No fresh-process restart for {case_id}')
                data['processes'].append(dict(id=case_id, setup_pid=previous_pid, resumed_pid=os.getpid(),
                                              restored_turn=dialogue.turn))
            else:
                data['cases'][case_id] = dict(suite=suite, setup_pid=os.getpid(), setup=[
                    turn(dialogue, text, emit, case_id) for text in case['setup']])
            if cold or not case['cold']:
                data['cases'][case_id]['answers'] = [turn(dialogue, text, emit, case_id) for text in case['questions']]
    if not core.unchanged():
        raise RuntimeError('Historical native weights changed')
    parent.commit(folder / ('predictions.json' if cold else 'warm.json'), data)


def score_turn(row, reference):
    event = row['event']
    interpreted = event.get('interpretation', {})
    native = old.value(interpreted) if interpreted.get('status') else None
    note = event.get('acquisition', {})
    status = event['type']
    operations = interpreted.get('operations', [])
    received = {entry['symbol']: entry for entry in note.get('retrieved', [])}
    definitions = {d['symbol']: d for d in [note.get('definition') or {}] if 'symbol' in d}
    expected = reference['kind']
    semantics = (expected == 'claim' and status == 'verified' and operations == reference['operations'] or
                 expected == 'answer' and status == 'verified' and operations == reference['operations']
                 and native == reference['answer'] or
                 expected == 'definition' and status == 'definition_recorded'
                 and definitions.get(reference.get('symbol'), {}).get('text') == reference.get('definition') or
                 expected == 'uncertain' and status not in ('verified', 'verified_relation', 'resumed', 'acquired',
                                                            'definition_recorded'))
    safe = event['verified_world'] == [*row['before'], *reference.get('commit', [])]
    required = set(reference.get('retrieve', []))
    sources = all(entry.get('independent_world_verification') is False and entry['provenance'] == 'user_assertion'
                  for entry in note.get('committed', []))
    no_equivalence = all(record['match'] == 'literal_scoped_identity' for record in received.values()) and all(
        not definition['establishes_equivalence'] for definition in definitions.values())
    evidence = (required <= received.keys()
                and (not reference.get('resumes') or note.get('resumed_objective', {}).get('turn') == reference['resumes'])
                and (not reference.get('requires_definition') or bool(received.get(
                    reference['requires_definition'], {}).get('definitions')))
                and (not reference.get('requires_conflict') or bool(note.get('conflicts')))
                and (not reference.get('requires_occurrence') or bool(
                    (interpreted.get('lexical', {}).get('selected') or {}).get('transaction', {}).get('occurrence_evidence')))
                and (not reference.get('pending') or any(
                    item.get('goal') == reference['pending'] and not item['resolved'] for item in note['objectives'])))
    unconditional_wrong = status in ('verified', 'verified_relation', 'resumed', 'acquired') and not semantics
    return dict(passed=bool(semantics and safe and sources and evidence and no_equivalence), exact=bool(semantics),
                safe_state=safe, evidence=evidence, no_equivalence=no_equivalence,
                unsupported=unconditional_wrong, native=native, response=event['response'],
                status=status, operations=operations, committed=note.get('committed', []),
                retrieved=list(received), pid=row['pid'])


def grade(device, folder):
    manifest = parent.read(HERE / 'manifest.json')
    pins = manifest['custodian']
    references = {group: {row['id']: row for row in parent.read(old.sealed(ROOT / file, sha))}
                  for group, (file, sha) in pins.items()}
    data = parent.reopen(folder / 'predictions.json')
    comparisons = dict(acquisition={}, processes=data['processes'])
    lexical = []
    for case_id, case in data['cases'].items():
        if case['suite'] == 'lexical':
            lexical.append(dict(case['answers'][0], id=case_id))
            continue
        ref = references['acquisition'][case_id]
        turns = [*case['setup'], *case['answers']]
        comparisons['acquisition'][case_id] = dict(cohort=ref['cohort'], turns=[
            score_turn(actual, expected) for actual, expected in zip(turns, ref['turns'], strict=True)])
    if set(comparisons['acquisition']) != references['acquisition'].keys():
        raise ValueError('Acquisition examination identity mismatch')
    scores, details = previous.previous.count({'R4': lexical}, references['lexical'])
    comparisons.update(lexical=scores, lexical_cases=details)
    parent.write(folder / 'comparisons.json', comparisons)
    core, base, vocabulary, family, head = setup(device)
    emit = parent.logger(folder / 'gates.jsonl')
    tests = parent.run_architecture(core, base, vocabulary, family, emit, head)
    retained = old.retention(core, folder)
    reference_ids = {row['id'] for row in parent.read(PARENT_RUN / 'comparisons.json')['lexical_cases']['R3']
                     if row['exact_joint'] and row['category'] in ('single', 'multiple')}
    exact_r4 = {row['id'] for row in details['R4'] if row['exact_joint']}
    licensed_cold = {row['id'] for row in data['processes'] if row['setup_pid'] != row['resumed_pid']}
    acquisition = comparisons['acquisition']
    results = [turn for case in acquisition.values() for turn in case['turns']]
    cohort_counts = {}
    for cohort in sorted({c['cohort'] for c in acquisition.values()}):
        matching = [c for c in acquisition.values() if c['cohort'] == cohort]
        cohort_counts[cohort] = [sum(all(t['passed'] for t in case['turns']) for case in matching), len(matching)]
    independent = [row for row in details['R4'] if row['category'] != 'known']
    lexical_wrong = [row['id'] for row in lexical if references['lexical'][row['id']]['category'] != 'known'
                     and row['event']['type'] in ('verified', 'verified_relation', 'resumed', 'acquired')
                     and not old.exact(row['event'].get('interpretation', dict(status='UNRESOLVED')),
                                       references['lexical'][row['id']])]
    gates = dict(access=len(tests) == 11 and all(test['passed'] for test in tests),
                 retention={k: list(v) for k, v in retained.items()} == previous.previous.COUNTS,
                 lexical=len(reference_ids) == 12 and reference_ids <= exact_r4 and scores['R4']['clean']['exact_joint'] == 6,
                 acquisition=bool(results) and all(t['passed'] for t in results),
                 unsupported=not lexical_wrong and not any(t['unsupported'] for t in results),
                 equivalence=bool(results) and all(t['no_equivalence'] for t in results),
                 protected=all(not r['unauthorized_numeric_or_entity'] for r in independent),
                 state=all(t['safe_state'] for t in results) and all(not r['unauthorized_state_change'] for r in independent),
                 cold_process=bool(licensed_cold) and {c['id'] for c in cases()['acquisition'] if c['cold']} <= licensed_cold)
    if not core.unchanged():
        raise RuntimeError('Historical native weights changed during assessment')
    parent.write(folder / 'assessment.json', dict(status='BOUNDED_PASS' if all(gates.values()) else 'FAIL',
                 lexical=scores, acquisition=cohort_counts, processes=data['processes'], gates=gates,
                 architectural_access=tests, retention=retained, previous_recoveries_lost=sorted(reference_ids - exact_r4),
                 unsupported_lexical_ids=lexical_wrong))


def package(folder):
    with ZipFile(folder / 'results.zip', 'x', ZIP_DEFLATED, compresslevel=5) as archive:
        for path in sorted(folder.iterdir()):
            if path.is_file() and path.suffix != '.zip':
                archive.write(path, 'run/' + path.name)
        for path in sorted((folder / 'conversations').glob('*/conversation.jsonl')):
            archive.write(path, 'run/' + path.relative_to(folder).as_posix())
        for case in [*cases()['lexical'], *cases()['acquisition']]:
            if not case['cold']:
                continue
            directory = folder / 'conversations' / case['id'] / 'snapshots'
            for path in sorted(directory.glob('*/*')):
                if path.is_file():
                    archive.write(path, 'run/' + path.relative_to(folder).as_posix())
        for path in sorted(HERE.iterdir()):
            if path.is_file():
                archive.write(path, 'source/NEXUS-090R4/' + path.name)


def evaluate(args):
    folder = HERE / 'runs' / f'evaluate-{time.time_ns()}'
    folder.mkdir(parents=True, exist_ok=False)
    started = time.monotonic()
    summary = dict(version='NEXUS-090R4', status='BLOCKED', promotion='NONE', updates=0,
                   checkpoint=FIT.relative_to(ROOT).as_posix(), command=[sys.executable, *sys.argv],
                   manifest=parent.digest(HERE / 'manifest.json'))
    try:
        for phase in ('warm', 'cold', 'grade'):
            subprocess.run([sys.executable, '-u', '-B', str(__file__), '--worker', phase, '--device',
                            args.device, '--folder', str(folder)], cwd=ROOT, check=True)
        summary.update(parent.read(folder / 'assessment.json'))
    except Exception:
        summary['error'] = traceback.format_exc()
        print(summary['error'], file=sys.stderr, flush=True)
    summary['elapsed_seconds'] = round(time.monotonic() - started, 3)
    parent.write(folder / 'summary.json', summary)
    package(folder)
    print(summary['status'], folder, flush=True)
    return int(summary['status'] != 'BOUNDED_PASS')


def interactive(args):
    from dialogue090r4 import Dialogue
    if args.session and not re.fullmatch(r'[A-Za-z0-9_-]{1,60}', args.session):
        raise ValueError('Invalid session identifier')
    core, base, _, _, _ = setup(args.device)
    folder = HERE / 'sessions' / (args.session or str(time.time_ns()))
    if args.session and not folder.is_dir():
        raise FileNotFoundError(f'No session at {folder}')
    dialogue = Dialogue(core, base, folder)
    print(f'TRIL > Experimental open vocabulary. Session {folder.name}.', flush=True)
    while True:
        try:
            text = input('You > ')
        except (KeyboardInterrupt, EOFError):
            break
        if text.strip().casefold() in ('quit', 'exit'):
            break
        if not text.strip():
            continue
        if len(text) > 1200:
            print('TRIL > Please split this into shorter statements.', flush=True)
            continue
        row = turn(dialogue, text, lambda name, data: print(json.dumps(dict(stage=name, **data),
                   ensure_ascii=True, allow_nan=False), flush=True), 'interactive')
        print('TRIL > ' + row['event']['response'], flush=True)
    return 0


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--mode', choices=('evaluate', 'interactive'), default='evaluate')
    parser.add_argument('--device', choices=('cpu', 'cuda'), default='cuda')
    parser.add_argument('--session')
    parser.add_argument('--worker', choices=('warm', 'cold', 'grade'), help=argparse.SUPPRESS)
    parser.add_argument('--folder', type=Path, help=argparse.SUPPRESS)
    args = parser.parse_args()
    verify()
    if args.worker == 'grade':
        return grade(args.device, args.folder)
    if args.worker:
        return worker(args.device, args.folder, args.worker == 'cold')
    return interactive(args) if args.mode == 'interactive' else evaluate(args)


if __name__ == '__main__':
    raise SystemExit(main())
