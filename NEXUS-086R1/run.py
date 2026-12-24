"""NEXUS-086 owner-run experiment, sealed custodian assessment and English console."""

import argparse
from hashlib import sha256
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
PARENT = ROOT / 'NEXUS-085/runs/1797857588395944200'
RECOVERY = ROOT / 'NEXUS-086/runs/1797858655106228100'
SEED_SHA = 'ebcb9998595777696eb4d3340c4c4b7390fb1ae41ea6107e8118b62ef45ff958'
sys.path.insert(1, str(ROOT / 'NEXUS-085'))


def read(path):
    return json.loads(path.read_bytes())


def verified(path, expected):
    data = path.read_bytes()
    if sha256(data).hexdigest() != expected:
        raise ValueError(f'Artifact seal mismatch at {path}')
    return data


def load(name):
    data = verified(HERE / name, read(HERE / 'manifest.json')['data'][name])
    return [json.loads(line) for line in data.splitlines()]


def write(path, obj):
    with path.open('x', encoding='utf-8', newline='\n') as stream:
        json.dump(obj, stream, indent=2, allow_nan=False)
        stream.write('\n')


def emit_to(path):
    start = time.monotonic()

    def emit(stage, event):
        record = dict(stage=stage, elapsed=round(time.monotonic() - start, 3), **event)
        line = json.dumps(record, ensure_ascii=True, allow_nan=False, separators=(',', ':'))
        with path.open('a', encoding='utf-8', newline='\n') as stream:
            stream.write(line + '\n')
        print(line, flush=True)

    return emit


def seed_path():
    if read(PARENT / 'summary.json')['status'] != 'BOUNDED_PASS':
        raise ValueError('NEXUS-085 validated parent receipt unavailable')
    path = HERE / 'memory/nexus085-parent.jsonl'
    verified(path, SEED_SHA)
    return path


def load_store(runtime, path):
    from grammar085 import Store
    memory = runtime.native.parent.memory
    return Store(runtime.engine, memory, memory.Journal.restore(path))


def journal_rows(path):
    return [json.loads(line) for line in path.read_bytes().splitlines()]


def freeze(journal, path, source):
    journal.save(path)
    prior = journal_rows(source)
    if journal_rows(path)[:len(prior)] != prior:
        raise ValueError('Prior journal revisions changed')
    digest = sha256(path.read_bytes()).hexdigest()
    write(path.with_suffix('.seal.json'), dict(sha256=digest, prior_records=len(prior)))


def reopen(path):
    verified(path, read(path.with_suffix('.seal.json'))['sha256'])
    return path


def evidence_restore(induction, path):
    evidence = read(reopen(path))
    for kind, cue, items in evidence['observations']:
        induction.evidence[kind, tuple(cue)].update(items)
    induction.retired.update(evidence['retired'])


def remaining_stage_one(lessons, induction):
    retry = {
        key: observation
        for observations in induction.evidence.values() for key, observation in observations.items()
        if not observation['accepted']
    }
    return [dict(row, id=row['id'] + '-R1',
                 provenance=row['provenance'] + ' / reviewed native contradiction')
            for row in lessons if row['id'] in retry]


def public():
    rows = load('public/questions.jsonl')
    if (len(rows) != 48 or len({r['id'] for r in rows}) != 48 or
            any(set(r) != {'id','text'} for r in rows)):
        raise ValueError('Candidate exam inputs require 48 opaque IDs and raw text')
    return rows


def predictions(runtime, store, rows, output, emit):
    result = []
    for row in rows:
        prediction, _ = runtime.interpret(row['text'], store)
        result.append(dict(id=row['id'], **prediction))
        emit('PREDICTION', dict(id=row['id'], text=row['text'], **prediction))
    write(output, result)
    write(output.with_suffix('.seal.json'), dict(sha256=sha256(output.read_bytes()).hexdigest()))


def worker(args):
    os.environ.setdefault('CUBLAS_WORKSPACE_CONFIG', ':4096:8')
    from grammar085 import Induction
    from native086 import Runtime, module

    emit = emit_to(args.folder / f'trace-{args.worker}.jsonl')
    runtime = Runtime(args.device)
    stage_one = args.folder / 'session-one.jsonl'
    learned = args.folder / 'operations.jsonl'
    evidence_path = args.folder / 'session-one-evidence.json'
    seed = seed_path()
    mode = args.worker
    if mode in ('session-one', 'session-two'):
        resume = mode == 'session-one' and args.resume
        start = reopen(RECOVERY / 'session-one.jsonl') if resume else (
            seed if mode == 'session-one' else reopen(stage_one))
        store = load_store(runtime, start)
        induction = Induction(store)
        if mode == 'session-two':
            evidence_restore(induction, evidence_path)
        lessons = [row for row in load('education/demonstrations.jsonl') if row['session'] == mode]
        if resume:
            evidence_restore(induction, RECOVERY / 'session-one-evidence.json')
            lessons = remaining_stage_one(lessons, induction)
            emit('RESUME', dict(parent=str(RECOVERY), reassessed_ids=[row['id'] for row in lessons]))
        runtime.teach(lessons, induction, emit)
        target = stage_one if mode == 'session-one' else learned
        freeze(store.journal, target, start)
        if mode == 'session-one':
            write(evidence_path, dict(observations=[[k,list(c),v] for (k,c),v in induction.evidence.items()],
                                      retired=sorted(induction.retired)))
            write(evidence_path.with_suffix('.seal.json'), dict(sha256=sha256(evidence_path.read_bytes()).hexdigest()))
        correction = load('education/correction-probe.jsonl')
        predictions(runtime, store, correction, args.folder / f'correction-{mode}.json', emit)
        phase = 'before' if mode == 'session-one' else 'after'
        exam_store = load_store(runtime, seed) if mode == 'session-one' else store
        predictions(runtime, exam_store, public(), args.folder / f'{phase}.json', emit)
    else:
        store = load_store(runtime, reopen(learned))
        predictions(runtime, store, public(), args.folder / 'restart.json', emit)
        legacy = module('nexus086_085_runner', ROOT / 'NEXUS-085/run.py')
        rows = legacy.public_questions() if hasattr(legacy, 'public_questions') else legacy.load('public/questions.jsonl')
        outputs = legacy.predict(rows, runtime.native.observe(rows), runtime.native, store)
        write(args.folder / 'retention-085.json', outputs)
        write(args.folder / 'math-retention.json', runtime.rt.math_probes())
    if not runtime.unchanged():
        raise RuntimeError('Frozen weights changed')
    emit('INTEGRITY', dict(weights_unchanged=True, artifacts=runtime.rt.paths))


def final_value(row):
    native = row.get('native', {})
    return native.get('answer') if native.get('status') == 'EXECUTED' else None


def assess(predictions_path, refs, emit, phase):
    rows = read(reopen(predictions_path))
    index = {x['id']: x for x in refs}
    if len(index) != len(rows) or set(index) != {row['id'] for row in rows}:
        raise ValueError('Custodian case identities differ')
    totals, results = {}, []
    for row in rows:
        ref = index[row['id']]
        value = final_value(row)
        expect = ref['plan'] is not None
        exact = expect and row.get('plan') == ref['plan']
        correct = expect and value == ref['answer']
        joint = exact and correct
        unsupported = not expect and value is not None
        metrics = dict(total=1, determinate=int(expect), exact=int(exact), numerical=int(correct),
                       joint=int(joint), coincidental=int(correct and not exact), unsupported=int(unsupported))
        for label in ('all', ref['cohort']):
            counter = totals.setdefault(label, dict.fromkeys(metrics, 0))
            for key, amount in metrics.items():
                counter[key] += amount
        status = ('PASS' if joint else 'UNRESOLVED' if value is None else 'FAIL') if expect else (
            'FAIL' if unsupported else 'PASS')
        running = dict(totals['all'])
        running['joint_accuracy'] = running['joint'] / running['determinate'] if running['determinate'] else None
        result = dict(id=row['id'], phase=phase, status=status, reference=ref, actual=value,
                      exact=exact, joint=joint, unsupported=unsupported, running_accuracy=running)
        emit('ASSESSMENT', result)
        results.append(result)
    return totals, results


def active(path):
    return {entry['id']: entry for entry in journal_rows(path)}


def verify_sources():
    for path, digest in read(HERE / 'manifest.json')['sources'].items():
        verified(ROOT / path, digest)


def summarize(folder, summary, emit):
    refs = load('custodian/reference.jsonl')
    summary['conditions'] = {}
    for phase in ('before','after','restart'):
        metrics, details = assess(folder / f'{phase}.json', refs, emit, phase)
        summary['conditions'][phase] = metrics
        write(folder / f'grade-{phase}.json', details)
    correction_ref = load('custodian/correction-reference.jsonl')
    initial, _ = assess(folder / 'correction-session-one.json', correction_ref, emit, 'initial-correction-probe')
    corrected, _ = assess(folder / 'correction-session-two.json', correction_ref, emit, 'corrected-probe')
    previous, current = active(folder / 'session-one.jsonl'), active(folder / 'operations.jsonl')
    replacements = [key for key, entry in current.items() if key in previous and previous[key] != entry]
    flipped = []
    for key in replacements:
        a = json.loads(dict(previous[key]['typed'])['operation'])
        b = json.loads(dict(current[key]['typed'])['operation'])
        if (a['status'] == b['status'] == 'verified' and a['binding_constraint'] != b['binding_constraint']
                and b['withdrawn']):
            flipped.append(key)
    correction_pass = (len(flipped) == 1 and flipped == replacements and
                       initial['all']['joint'] == 0 and corrected['all']['joint'] == 1 and
                       final_value(read(folder / 'correction-session-one.json')[0]) is not None)
    prior = read(PARENT / 'restart-memory.json')
    retained = read(folder / 'retention-085.json')
    fields = ('id','tokens','candidates','selected','native')
    same = [a['id'] for a,b in zip(prior,retained,strict=True) if all(a[k] == b[k] for k in fields)]
    math = read(folder / 'math-retention.json')
    summary['retention'] = dict(nexus085_unchanged=len(same), nexus085_total=len(prior),
                                mathematics_pass=sum(row['correct'] for row in math), mathematics_total=len(math))
    summary['correction'] = dict(initial=initial['all'], corrected=corrected['all'],
                                 flipped=flipped, unrelated_revisions=[k for k in replacements if k not in flipped])
    cold = summary['conditions']['restart']
    compare = ('id','plan','status')
    stable = all(all(a.get(k)==b.get(k) for k in compare) and final_value(a)==final_value(b) for a,b in
                 zip(read(folder / 'after.json'),read(folder / 'restart.json'),strict=True))
    summary['gates'] = dict(joint=cold['all']['joint']>=32, composition=cold['composition']['joint']>=6,
                            safe=cold['all']['unsupported']==0, linguistic_retention=len(same)==len(prior)==32,
                            mathematical_retention=bool(math) and all(row['correct'] for row in math),
                            persistent=stable and cold['all']['joint']>summary['conditions']['before']['all']['joint'],
                            correction=correction_pass)
    summary['contact'] = 'READY FOR FIRST CONTACT' if all(summary['gates'].values()) else 'EXPERIMENTAL'
    summary['unsupported_competencies'] = [key for key, passed in summary['gates'].items() if not passed]


def research(args):
    started = time.monotonic()
    path = HERE / 'runs' / str(time.time_ns())
    path.mkdir(parents=True, exist_ok=False)
    emit = emit_to(path / 'custodian.log')
    summary = dict(version='NEXUS-086R1', run_id=path.name, contact='EXPERIMENTAL',
                   device=args.device, neural_updates=0, command=[sys.executable,*sys.argv])
    if args.resume:
        summary['resumed_session_one'] = RECOVERY.name
    try:
        verify_sources()
        for phase in ('session-one','session-two','restart'):
            remaining = 255-(time.monotonic()-started)
            if remaining<=0:
                raise TimeoutError('Research worker budget elapsed')
            command = [sys.executable, '-u', '-B', str(Path(__file__).resolve()), '--device',
                       args.device, '--worker', phase, '--folder', str(path)]
            if args.resume and phase == 'session-one':
                command.append('--resume')
            emit('STAGE', dict(worker=phase))
            error_path = path / f'{phase}.log'
            try:
                with error_path.open('x', encoding='utf-8') as log:
                    subprocess.run(command, cwd=ROOT, timeout=remaining, check=True, stderr=log)
            except (subprocess.CalledProcessError, subprocess.TimeoutExpired) as exc:
                details = error_path.read_text(encoding='utf-8', errors='replace').strip()
                raise RuntimeError(f'{phase} failed. Log: {error_path}\n{details}') from exc
        summarize(path, summary, emit)
        verify_sources()
    except Exception:
        summary.update(contact='EXPERIMENTAL', error=traceback.format_exc())
        emit('ERROR', dict(error=summary['error']))
    summary['elapsed_seconds'] = round(time.monotonic()-started, 3)
    write(path / 'summary.json', summary)
    with ZipFile(path / 'results.zip','x',ZIP_DEFLATED) as archive:
        for item in sorted(path.iterdir()):
            if item.name != 'results.zip':
                archive.write(item, 'run/' + item.name)
        for item in release_files():
            if 'custodian' not in item.parts:
                archive.write(item, 'source/NEXUS-086R1/' + item.relative_to(HERE).as_posix())
    emit('DONE', dict(contact=summary['contact'], path=str(path)))
    return int('error' in summary)


def release_files():
    yield from sorted(HERE.glob('*.py'))
    for name in ('AGENTS.md','REPORT.md','manifest.json','summary.json'):
        yield HERE / name
    for name in ('memory','public','education','custodian'):
        yield from sorted((HERE / name).glob('*.jsonl'))


def latest_run():
    return next((d for d in sorted((HERE / 'runs').glob('*'), reverse=True)
                 if (d/'summary.json').is_file() and (d/'operations.seal.json').is_file()), None)


def response(result):
    answer = final_value(result)
    if answer is None:
        reason = result.get('reason') or result.get('native', {}).get('reason')
        if reason and reason.endswith('?'):
            return "I'm uncertain. " + reason
        prefix = ("I'm uncertain. " + reason.rstrip('.') + '. ') if reason else "I'm uncertain. "
        return prefix + 'Can you clarify the identities or starting amounts?'
    question = next((op for op in result['operations'] if op['op'] in ('initial','current')), None)
    if question is None:
        amended = any(op['op']=='amend' for op in result['operations'])
        return 'I corrected the starting inventory.' if amended else 'I recorded the verified inventory for this session.'
    description = ' '.join(filter(None, (question.get('attribute'),question['item'])))
    verb = 'started with' if question['op']=='initial' else 'has'
    return f"{question['owner'].capitalize()} {verb} {answer} {description}."


def interactive(args):
    os.environ.setdefault('CUBLAS_WORKSPACE_CONFIG', ':4096:8')
    from native086 import Runtime, module
    folder = args.folder or latest_run()
    if folder is None:
        incomplete = next((p for p in sorted((HERE / 'runs').glob('*'), reverse=True)
                           if (p / 'summary.json').is_file()), RECOVERY)
        print(f'TRIL > Experimental. No completed acquisition journal. See {incomplete / "summary.json"}.',
              flush=True)
        return 1
    contact = read(folder/'summary.json')['contact']
    runtime = Runtime(args.device)
    store = load_store(runtime, reopen(folder/'operations.jsonl'))
    legacy = module('nexus086_085_console', ROOT / 'NEXUS-085/run.py')
    memory = []
    session = HERE / 'sessions'
    session.mkdir(exist_ok=True)
    log = session / f'{time.time_ns()}.jsonl'
    print('TRIL > Ready.' if contact == 'READY FOR FIRST CONTACT' else 'TRIL > Experimental. Ready for a bounded session.',
          flush=True)
    while True:
        try:
            text = input('You > ').strip()
        except (EOFError,KeyboardInterrupt):
            break
        if text.casefold() in ('quit','exit'):
            break
        if text == '/reset':
            memory = []
            print('TRIL > Session inventory cleared.', flush=True)
            continue
        if not text:
            continue
        if len(text)>1200:
            print('TRIL > Please split this into shorter statements.', flush=True)
            continue
        result, memory = runtime.interpret(text, store, memory, statement=True)
        rendered = response(result)
        if result['status'] == 'UNRESOLVED':
            try:
                raw = dict(id='interaction',text=text)
                observation = runtime.native.observe([raw])
                fallback = legacy.predict([raw], observation, runtime.native, store)[0]
                result['relational_evidence'] = fallback
                native_result = fallback['native']
                if native_result and native_result['status']=='ANSWER':
                    rendered = f"The stated route takes {native_result['distance']} step(s)."
                elif native_result and native_result['status']=='UNREACHABLE':
                    rendered = 'There is no route within the requested limit on the stated complete map.'
            except ValueError:
                pass
        if args.diagnostics:
            print(json.dumps(result, ensure_ascii=True, allow_nan=False), flush=True)
        with log.open('a', encoding='utf-8') as stream:
            stream.write(json.dumps(dict(input=text,result=result,response=rendered),ensure_ascii=True)+'\n')
        print('TRIL > '+rendered, flush=True)
    return 0


def main():
    sys.stdout.reconfigure(line_buffering=True, write_through=True)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--mode', choices=('research','interactive'), default='research')
    parser.add_argument('--device', choices=('cuda','cpu'), default='cuda')
    parser.add_argument('--diagnostics', action='store_true')
    parser.add_argument('--resume', action='store_true', help='Resume the sealed stage-one state from NEXUS-086.')
    parser.add_argument('--worker', choices=('session-one','session-two','restart'), help=argparse.SUPPRESS)
    parser.add_argument('--folder', type=Path, help=argparse.SUPPRESS)
    args = parser.parse_args()
    if args.worker:
        worker(args)
        return 0
    return research(args) if args.mode=='research' else interactive(args)


if __name__ == '__main__':
    raise SystemExit(main())
