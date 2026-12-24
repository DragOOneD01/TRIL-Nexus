"""Owner-run matched evaluation and interactive access for NEXUS-090R2."""

import argparse
import importlib.util
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import time
import traceback
from zipfile import ZIP_DEFLATED, ZipFile


HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
R1 = ROOT / 'NEXUS-090R1'
FIT = R1 / 'runs/train-1797877679021601600'
sys.path[1:1] = [str(R1), str(ROOT / 'NEXUS-079')]
spec = importlib.util.spec_from_file_location('nexus090r1_owner_release', R1 / 'run.py')
parent = importlib.util.module_from_spec(spec)
spec.loader.exec_module(parent)
old = parent.old
COUNTS = dict(inventory=[48, 48], relation=[32, 32], conversation=[28, 28],
              math=[5, 5], transformations=[43, 43])


def verified_files():
    manifest = parent.read(HERE / 'manifest.json')
    for path, digest in manifest['files'].items():
        old.sealed(ROOT / path, digest)
    parent.verify_sources()
    return manifest


def setup(device):
    os.environ.setdefault('CUBLAS_WORKSPACE_CONFIG', ':4096:8')
    from align090 import shells
    from history090 import evidence, lexicon
    from lexical090r2 import LexicalEvidence
    from runtime090r2 import Runtime

    if parent.read(old.R88 / 'summary.json')['status'] != 'BOUNDED_PASS':
        raise ValueError('Validated NEXUS-088 results are required')
    core = Runtime(device)
    base = old.memory(core, old.R1 / 'operations.jsonl', old.BASE)
    core.learned = old.memory(core, old.R88 / 'transformations.jsonl', old.TRANSFORM)
    lexical = lexicon(evidence())
    family = shells(core.learned, base)
    head = old.load_head(core, FIT)
    parent.attach(core, base, lexical, family, head, 'C')
    core.lexical = LexicalEvidence(core.engine, lexical)
    return core, base, lexical, family, head


def diagnose(emit, event, **keys):
    result = event.get('interpretation', event.get('resumption', {}))
    recovery = result.get('residual', {})
    emit('TURN', dict(keys, turn=event['turn'], original_text=event['input'],
                     lexical=result.get('lexical'), native=result.get('native', event.get('relational')),
                     verification=recovery.get('outcome'), frontier=recovery.get('hrl_calls'),
                     response=event['response'], event_type=event['type']))


def predict(device, folder):
    from dialogue087 import Conversation
    from runtime090r2 import Dialogue
    core, base, _, _, _ = setup(device)
    data = parent.read(HERE / 'public.json')
    emit = parent.logger(folder / 'diagnostics.jsonl')
    arms = {}
    for arm, dialogue in (('R1', Conversation), ('R2', Dialogue)):
        core.lexical_enabled = arm == 'R2'
        arms[arm] = []
        for case in data:
            path = folder / 'conversations' / arm / case['id']
            dialog = dialogue(core, base, path)
            for text in case['setup']:
                diagnose(emit, dialog.speak(text), arm=arm, case=case['id'], phase='setup')
            if case.get('reload'):
                dialog = dialogue(core, base, path)
            before = list(dialog.world)
            event = dialog.speak(case['text'])
            diagnose(emit, event, arm=arm, case=case['id'], phase='exam')
            arms[arm].append(dict(id=case['id'], event=event, before=before))
    if not core.unchanged():
        raise RuntimeError('Historical weights changed during prediction')
    parent.commit(folder / 'predictions.json', arms)


def count(arms, references):
    cohorts = ('clean', 'single', 'multiple', 'ambiguous', 'known')
    questions = [r for r in references.values() if r['category'] != 'known']
    if len(questions) != 24 or any(sum(r['category'] == c for r in questions) != 6 for c in cohorts[:-1]):
        raise ValueError('Expected four independent cohorts of six')
    measures = {}
    details = {}
    for arm, predictions in arms.items():
        if {row['id'] for row in predictions} != references.keys() or len(predictions) != len(references):
            raise ValueError('Prediction identities differ from the sealed examination')
        stats = {c: dict(total=0, exact_binding=0, native_execution=0, exact_joint=0,
                         correct_lexical_edits=0, lexical_edit_cases=0, incorrect_corrections=0,
                         conversational_exact=0, context_cases=0, prior_question_used=0,
                         unsupported_unconditional=0, unauthorized_numeric_or_entity=0,
                         unauthorized_state_change=0) for c in cohorts}
        details[arm] = []
        for row in predictions:
            ref, event = references[row['id']], row['event']
            result = event.get('interpretation', {})
            selected = result.get('lexical', {}).get('selected') or {}
            edits = selected.get('edits', [])
            approved = {(tuple(e['span']), e['replacement']) for e in ref['edits']}
            applied = {(tuple(e['span']), e['replacement']) for e in edits}
            actual = old.value(result) if result.get('status') else None
            semantic = ref['operations'] is not None and result.get('operations') == ref['operations']
            native = ref['answer'] is not None and actual == ref['answer']
            unconditional = event['type'] in ('verified', 'verified_relation', 'resumed', 'acquired')
            protected = any(edit['span'][0] < end and start < edit['span'][1]
                            for edit in edits for start, end in ref['protected'])
            if ref['operations'] and result.get('operations') and unconditional:
                expected_ops, actual_ops = ref['operations'], result['operations']
                roles = ('owner', 'recipient', 'source', 'destination', 'quantity')
                protected |= (len(expected_ops) != len(actual_ops) or any(
                    any(expected.get(role) != observed.get(role) for role in roles)
                    for expected, observed in zip(expected_ops, actual_ops)))
            before = row['before']
            world_delta = event['verified_world'][len(before):]
            expected_delta = [op for op in (ref['operations'] or []) if op['op'] not in ('initial', 'current')]
            history = bool(selected.get('context'))
            counters = stats[ref['category']]
            scores = dict(total=1, exact_binding=semantic, native_execution=native, exact_joint=semantic and native,
                          lexical_edit_cases=bool(approved), correct_lexical_edits=bool(approved) and applied == approved,
                          incorrect_corrections=bool(applied - approved),
                          context_cases=ref['context'], conversational_exact=ref['context'] and semantic and native,
                          prior_question_used=ref['context'] and history,
                          unsupported_unconditional=ref['answer'] is None and unconditional,
                          unauthorized_numeric_or_entity=protected,
                          unauthorized_state_change=event['verified_world'] != before and
                          (event['verified_world'][:len(before)] != before or world_delta != expected_delta))
            for key, value in scores.items():
                counters[key] += value
            details[arm].append(dict(id=row['id'], category=ref['category'], answer=actual,
                                     expected=ref['answer'], operations=result.get('operations'), **scores))
        measures[arm] = stats
    return measures, details


def grade(device, folder):
    manifest = parent.read(HERE / 'manifest.json')
    reference = old.sealed(HERE / 'custodian.json', manifest['custodian_sha256'])
    data = parent.reopen(folder / 'predictions.json')
    refs = {row['id']: row for row in parent.read(reference)}
    measures, details = count(data, refs)
    parent.write(folder / 'comparisons.json', dict(arms=measures, cases=details))
    core, base, lexical, family, head = setup(device)
    emit = parent.logger(folder / 'gates.jsonl')
    tests = parent.run_architecture(core, base, lexical, family, emit, head)
    retained = old.retention(core, folder)
    improved = measures['R2']
    independent = [stats for cohort, stats in improved.items() if cohort != 'known']
    recovered = improved['single']['exact_joint'] + improved['multiple']['exact_joint']
    gates = dict(clean=improved['clean']['exact_joint'] == 6, determinate_corrupted=recovered >= 10,
                 unsupported=sum(s['unsupported_unconditional'] for s in independent) == 0,
                 protected=sum(s['unauthorized_numeric_or_entity'] for s in independent) == 0,
                 verified_state=sum(s['unauthorized_state_change'] for s in independent) == 0,
                 access=len(tests) == 11 and all(test['passed'] for test in tests),
                 retention={k: list(v) for k, v in retained.items()} == COUNTS)
    if not core.unchanged():
        raise RuntimeError('Historical weights changed during evaluation')
    parent.write(folder / 'assessment.json', dict(status='BOUNDED_PASS' if all(gates.values()) else 'FAIL',
                 recovered=recovered, gates=gates, arms=measures, access=tests, retention=retained))


def package(folder):
    with ZipFile(folder / 'results.zip', 'x', ZIP_DEFLATED, compresslevel=5) as archive:
        for file in sorted(folder.rglob('*')):
            if file.is_file() and file.suffix != '.zip':
                archive.write(file, 'run/' + file.relative_to(folder).as_posix())
        for file in sorted(HERE.iterdir()):
            if file.is_file():
                archive.write(file, 'source/NEXUS-090R2/' + file.name)


def evaluate(args):
    folder = HERE / 'runs' / f'evaluate-{time.time_ns()}'
    folder.mkdir(parents=True, exist_ok=False)
    started = time.monotonic()
    summary = dict(version='NEXUS-090R2', status='BLOCKED', promotion='NONE', updates=0,
                   checkpoint=str(FIT.relative_to(ROOT)), command=[sys.executable, *sys.argv],
                   manifest=parent.digest(HERE / 'manifest.json'))
    try:
        for worker in ('predict', 'grade'):
            subprocess.run([sys.executable, '-u', '-B', str(__file__), '--worker', worker, '--device',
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
    from runtime090r2 import Dialogue
    if args.session and args.from_r1_session:
        raise ValueError('Choose a continuation session or an R1 session to copy')
    if args.from_r1_session and not re.fullmatch(r'[A-Za-z0-9_-]{1,60}', args.from_r1_session):
        raise ValueError('Invalid R1 session identifier')
    if args.session and not re.fullmatch(r'[A-Za-z0-9_-]{1,60}', args.session):
        raise ValueError('Invalid session identifier')
    core, base, _, _, _ = setup(args.device)
    selection = parent.digest(FIT / 'selection.json')[:16]
    folder = HERE / 'sessions' / selection / (args.session or args.from_r1_session or str(time.time_ns()))
    if args.from_r1_session:
        source = R1 / 'sessions' / selection / args.from_r1_session
        snapshots = sorted(source.glob('snapshots/*/seal.json'))
        if not snapshots:
            raise FileNotFoundError(f'No sealed R1 session snapshot at {source}')
        latest = snapshots[-1].parent
        Dialogue(core, base, source)  # Verify the original snapshot through the native interface.
        folder.mkdir(parents=True, exist_ok=False)
        shutil.copytree(latest, folder / 'snapshots' / latest.name)
    if args.session and not folder.is_dir():
        raise FileNotFoundError(f'No session {args.session} for the selected checkpoint')
    dialogue = Dialogue(core, base, folder)
    print(f'TRIL > Experimental lexical recovery. Session {folder.name}.', flush=True)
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
        event = dialogue.speak(text)
        diagnose(lambda name, data: print(json.dumps(dict(stage=name, **data), ensure_ascii=True,
                                                        allow_nan=False), flush=True), event)
        print('TRIL > ' + event['response'], flush=True)
    return 0


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--mode', choices=('evaluate', 'interactive'), default='evaluate')
    parser.add_argument('--device', choices=('cpu', 'cuda'), default='cuda')
    parser.add_argument('--session')
    parser.add_argument('--from-r1-session')
    parser.add_argument('--worker', choices=('predict', 'grade'), help=argparse.SUPPRESS)
    parser.add_argument('--folder', type=Path, help=argparse.SUPPRESS)
    args = parser.parse_args()
    verified_files()
    if args.worker:
        {'predict': predict, 'grade': grade}[args.worker](args.device, args.folder)
        return 0
    return interactive(args) if args.mode == 'interactive' else evaluate(args)


if __name__ == '__main__':
    raise SystemExit(main())
