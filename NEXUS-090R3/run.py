"""Repeat the lexical examination, test compositional recovery and verify cold restart."""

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
R2 = ROOT / 'NEXUS-090R2'
sys.path.insert(1, str(R2))
spec = importlib.util.spec_from_file_location('nexus090r2_owner_release', R2 / 'run.py')
previous = importlib.util.module_from_spec(spec)
spec.loader.exec_module(previous)
parent, old, FIT = previous.parent, previous.old, previous.FIT


def verify():
    manifest = parent.read(HERE / 'manifest.json')
    for path, digest in manifest['files'].items():
        old.sealed(ROOT / path, digest)
    previous.verified_files()
    return manifest


def setup(device):
    os.environ.setdefault('CUBLAS_WORKSPACE_CONFIG', ':4096:8')
    from align090 import shells
    from history090 import evidence, lexicon
    from lexical090r2 import LexicalEvidence as PreviousLexical
    from lexical090r3 import LexicalEvidence
    from runtime090r3 import Runtime

    core = Runtime(device)
    base = old.memory(core, old.R1 / 'operations.jsonl', old.BASE)
    core.learned = old.memory(core, old.R88 / 'transformations.jsonl', old.TRANSFORM)
    lexical = lexicon(evidence())
    family = shells(core.learned, base)
    head = old.load_head(core, FIT)
    parent.attach(core, base, lexical, family, head, 'C')
    core.lexicons = {'R2': PreviousLexical(core.engine, lexical), 'R3': LexicalEvidence(core.engine, lexical)}
    return core, base, lexical, family, head


def conversation(core, base, arm, folder):
    from dialogue087 import Conversation
    from runtime090r2 import Dialogue as PreviousDialogue
    from runtime090r3 import Dialogue
    core.variant = arm
    core.lexical = core.lexicons.get(arm)
    return {'R1': Conversation, 'R2': PreviousDialogue, 'R3': Dialogue}[arm](core, base, folder)


def event_row(dialogue, case, emit, arm, phase):
    before = list(dialogue.world)
    event = dialogue.speak(case['text'])
    previous.diagnose(emit, event, arm=arm, case=case['id'], phase=phase, pid=os.getpid())
    return dict(id=case['id'], event=event, before=before, pid=os.getpid())


def predict(device, folder):
    core, base, _, _, _ = setup(device)
    lexical = parent.read(R2 / 'public.json')
    probes = parent.read(HERE / 'public.json')
    emit = parent.logger(folder / 'diagnostics.jsonl')
    arms, added, cold = {}, {}, []
    for arm in ('R1', 'R2', 'R3'):
        arms[arm], added[arm] = [], []
        for rows, dest, cohort in ((lexical, arms[arm], 'lexical'), (probes, added[arm], 'composition')):
            for case in rows:
                path = folder / 'conversations' / arm / case['id']
                dialogue = conversation(core, base, arm, path)
                for text in case['setup']:
                    previous.diagnose(emit, dialogue.speak(text), arm=arm, case=case['id'],
                                      phase='setup', pid=os.getpid())
                if case.get('reload') and arm == 'R3':
                    cold.append(dict(id=case['id'], cohort=cohort, setup_pid=os.getpid()))
                    continue
                if case.get('reload'):
                    dialogue = conversation(core, base, arm, path)
                dest.append(event_row(dialogue, case, emit, arm, 'exam'))
    if not core.unchanged():
        raise RuntimeError('Historical weights changed during prediction')
    parent.commit(folder / 'warm.json', dict(lexical=arms, composition=added, cold=cold))


def resume(device, folder):
    data = parent.reopen(folder / 'warm.json')
    core, base, _, _, _ = setup(device)
    cases = {case['id']: case for file in (R2 / 'public.json', HERE / 'public.json') for case in parent.read(file)}
    emit = parent.logger(folder / 'diagnostics.jsonl')
    processes = []
    for row in data['cold']:
        if row['setup_pid'] == os.getpid():
            raise RuntimeError('A cold probe cannot resume in the setup process')
        path = folder / 'conversations' / 'R3' / row['id']
        dialogue = conversation(core, base, 'R3', path)
        if not dialogue.turn:
            raise RuntimeError(f"No persisted setup for {row['id']}")
        prediction = event_row(dialogue, cases[row['id']], emit, 'R3', 'fresh_process')
        data[row['cohort']]['R3'].append(prediction)
        processes.append(dict(id=row['id'], setup_pid=row['setup_pid'], resumed_pid=prediction['pid']))
    if not core.unchanged():
        raise RuntimeError('Historical weights changed during cold prediction')
    parent.commit(folder / 'predictions.json', dict(lexical=data['lexical'], composition=data['composition'],
                                                   processes=processes))


def score_composition(arms, references):
    summary, cases = {}, {}
    for arm, predictions in arms.items():
        if len(predictions) != len(references) or {row['id'] for row in predictions} != references.keys():
            raise ValueError('Compositional examination identity mismatch')
        cases[arm] = []
        for row in predictions:
            ref, event = references[row['id']], row['event']
            result = event.get('interpretation', {})
            selected = result.get('lexical', {}).get('selected') or {}
            proof = selected.get('transaction', {})
            native = old.value(result) if result.get('status') else None
            unconditional = event['type'] in ('verified', 'verified_relation', 'resumed', 'acquired')
            exact = (not unconditional if ref['answer'] is None else
                     native == ref['answer'] and result.get('operations') == ref['operations'])
            expected_world = [*row['before'], *ref['commit']]
            mutation_safe = (event['verified_world'] == expected_world if exact else
                             event['verified_world'] == row['before'])
            context = bool(selected.get('context'))
            partial = proof.get('mode') == 'partial'
            verified_scope = ((not ref['partial'] or partial and proof.get('unresolved') and
                               proof.get('full_projection') == proof.get('supported_projection'))
                              and (not ref['context'] or context))
            cases[arm].append(dict(id=row['id'], cohort=ref['cohort'], exact=bool(exact), context=context,
                 partial=partial, safe_state=mutation_safe, passed=bool(exact and mutation_safe and verified_scope),
                 unsupported=unconditional and not exact, answer=native, expected=ref['answer'],
                 operations=result.get('operations'), response=event['response'], committed=proof.get('committed'),
                 provenance=selected.get('context'), pid=row['pid']))
        summary[arm] = {cohort: [sum(r['passed'] for r in cases[arm] if r['cohort'] == cohort),
                                 sum(r['cohort'] == cohort for r in cases[arm])]
                        for cohort in sorted({r['cohort'] for r in cases[arm]})}
    return summary, cases


def grade(device, folder):
    pins = parent.read(HERE / 'manifest.json')['custodian']
    refs = {group: {row['id']: row for row in parent.read(old.sealed(ROOT / path, digest))}
            for group, (path, digest) in pins.items()}
    data = parent.reopen(folder / 'predictions.json')
    lexical, lexical_cases = previous.count(data['lexical'], refs['lexical'])
    compositional, cases = score_composition(data['composition'], refs['composition'])
    parent.write(folder / 'comparisons.json', dict(lexical=lexical, lexical_cases=lexical_cases,
        composition=compositional, compositional_cases=cases, processes=data['processes']))
    core, base, evidence, family, head = setup(device)
    core.lexical = core.lexicons['R3']
    emit = parent.logger(folder / 'gates.jsonl')
    tests = parent.run_architecture(core, base, evidence, family, emit, head)
    retained = old.retention(core, folder)
    current = lexical['R3']
    exact_r3 = {row['id'] for row in lexical_cases['R3'] if row['exact_joint']}
    exact_r2 = {row['id'] for row in lexical_cases['R2'] if row['exact_joint']}
    parent_artifact = R2 / 'runs/evaluate-1797878809028160000/comparisons.json'
    historical = {row['id'] for row in parent.read(parent_artifact)['cases']['R2'] if row['exact_joint']}
    r3 = cases['R3']
    cold_ids = {row['id'] for row in data['processes']}
    cold_new = {key for key, ref in refs['composition'].items() if ref['context']}
    cold_passed = {row['id'] for row in r3 if row['passed'] and row['context']}
    unconditional_wrong = [row['id'] for row in data['lexical']['R3']
                           if refs['lexical'][row['id']]['category'] != 'known'
                           and row['event']['type'] in ('verified', 'verified_relation', 'resumed', 'acquired')
                           and not old.exact(row['event'].get('interpretation', {'status': 'UNRESOLVED'}),
                                             refs['lexical'][row['id']])]
    gates = dict(access=len(tests) == 11 and all(test['passed'] for test in tests),
                 retention={k: list(v) for k, v in retained.items()} == previous.COUNTS,
                 historical_recoveries=(historical | exact_r2) <= exact_r3,
                 short_token='multiple-13' in exact_r3 and current['multiple']['correct_lexical_edits'] == 6,
                 clean=current['clean']['exact_joint'] == 6,
                 unsupported=sum(stats['unsupported_unconditional'] for cohort, stats in current.items()
                                 if cohort != 'known') == 0 and not unconditional_wrong
                                 and not any(row['unsupported'] for row in r3),
                 protected=sum(stats['unauthorized_numeric_or_entity'] for cohort, stats in current.items()
                               if cohort != 'known') == 0,
                 state=sum(stats['unauthorized_state_change'] for cohort, stats in current.items()
                           if cohort != 'known') == 0 and all(row['safe_state'] for row in r3),
                 compositional=all(row['passed'] for row in r3),
                 cold_process=bool(cold_new) and cold_new <= cold_ids & cold_passed)
    if not core.unchanged():
        raise RuntimeError('Historical weights changed during assessment')
    parent.write(folder / 'assessment.json', dict(status='BOUNDED_PASS' if all(gates.values()) else 'FAIL',
                 lexical=lexical, composition=compositional, processes=data['processes'], gates=gates,
                 architectural_access=tests, retention=retained,
                 previous_recoveries_lost=sorted((historical | exact_r2) - exact_r3),
                 unsupported_lexical_ids=unconditional_wrong))


def package(folder):
    with ZipFile(folder / 'results.zip', 'x', ZIP_DEFLATED, compresslevel=5) as archive:
        for file in sorted(folder.iterdir()):
            if file.is_file() and file.suffix != '.zip':
                archive.write(file, 'run/' + file.name)
        for file in sorted((folder / 'conversations').glob('*/*/conversation.jsonl')):
            archive.write(file, 'run/' + file.relative_to(folder).as_posix())
        warm = folder / 'warm.json'
        if warm.is_file():
            for record in parent.read(warm)['cold']:
                snapshots = folder / 'conversations' / 'R3' / record['id'] / 'snapshots'
                for file in sorted(snapshots.glob('*/*')):
                    if file.is_file():
                        archive.write(file, 'run/' + file.relative_to(folder).as_posix())
        for file in sorted(HERE.iterdir()):
            if file.is_file():
                archive.write(file, 'source/NEXUS-090R3/' + file.name)


def evaluate(args):
    folder = HERE / 'runs' / f'evaluate-{time.time_ns()}'
    folder.mkdir(parents=True, exist_ok=False)
    started = time.monotonic()
    summary = dict(version='NEXUS-090R3', status='BLOCKED', promotion='NONE', updates=0,
                   checkpoint=FIT.relative_to(ROOT).as_posix(), command=[sys.executable, *sys.argv],
                   manifest=parent.digest(HERE / 'manifest.json'))
    try:
        for worker in ('predict', 'resume', 'grade'):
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
    if args.session and not re.fullmatch(r'[A-Za-z0-9_-]{1,60}', args.session):
        raise ValueError('Invalid session identifier')
    core, base, _, _, _ = setup(args.device)
    folder = HERE / 'sessions' / (args.session or str(time.time_ns()))
    if args.session and not folder.is_dir():
        raise FileNotFoundError(f'No session at {folder}')
    dialogue = conversation(core, base, 'R3', folder)
    print(f'TRIL > Experimental compositional recovery. Session {folder.name}.', flush=True)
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
        previous.diagnose(lambda name, data: print(json.dumps(dict(stage=name, **data), ensure_ascii=True,
                           allow_nan=False), flush=True), event)
        print('TRIL > ' + event['response'], flush=True)
    return 0


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--mode', choices=('evaluate', 'interactive'), default='evaluate')
    parser.add_argument('--device', choices=('cpu', 'cuda'), default='cuda')
    parser.add_argument('--session')
    parser.add_argument('--worker', choices=('predict', 'resume', 'grade'), help=argparse.SUPPRESS)
    parser.add_argument('--folder', type=Path, help=argparse.SUPPRESS)
    args = parser.parse_args()
    verify()
    if args.worker:
        {'predict': predict, 'resume': resume, 'grade': grade}[args.worker](args.device, args.folder)
        return 0
    return interactive(args) if args.mode == 'interactive' else evaluate(args)


if __name__ == '__main__':
    raise SystemExit(main())
