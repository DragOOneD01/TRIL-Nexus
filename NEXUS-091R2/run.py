"""Owner-run teacher paraphrases, automated Frontier admission, and native learning."""

import argparse
from hashlib import sha256
import importlib.util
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
sys.path[1:1] = [str(ROOT/name) for name in ('NEXUS-091', 'NEXUS-091R1', 'NEXUS-081R1')]
VERSION = 'NEXUS-091R2'


def load(path):
    return json.loads(path.read_bytes())


def write(path, value):
    with path.open('x', encoding='utf-8', newline='\n') as stream:
        json.dump(value, stream, indent=2, ensure_ascii=True, allow_nan=False)
        stream.write('\n')


def sha(path):
    return sha256(path.read_bytes()).hexdigest()


def emit_for(folder):
    def emit(stage, **data):
        row = dict(stage=stage, **data)
        line = json.dumps(row, ensure_ascii=True, allow_nan=False, separators=(',', ':'))
        with (folder/'diagnostics.jsonl').open('a', encoding='utf-8', newline='\n') as stream:
            stream.write(line+'\n')
        print(line, flush=True)
    return emit


def verify():
    manifest = load(HERE/'manifest.json')
    for path, digest in manifest['files'].items():
        if sha(ROOT/path) != digest:
            raise ValueError(f'Protected input changed: {path}')
    return manifest


def opened(folder, name):
    result = folder/name
    expected = load(result.with_suffix('.seal.json'))['sha256']
    if sha(result) != expected:
        raise ValueError(f'Experiment receipt differs from its seal: {result}')
    return load(result)


def seal(folder, name, data):
    result = folder/name
    write(result, data)
    write(result.with_suffix('.seal.json'), dict(sha256=sha(result)))


def require(args, attr):
    value = getattr(args, attr)
    if value is None:
        raise ValueError(f"The mode {args.mode} requires --{attr.replace('_', '-')}")
    return value


def retained_runtime(device):
    path = ROOT/'NEXUS-090R3'/'run.py'
    sys.path.insert(1, str(path.parent))
    spec = importlib.util.spec_from_file_location('nexus091r2_retained_parent', path)
    previous = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(previous)
    previous.verify()
    core, base, lexical, family, head = previous.setup(device)
    core.lexical = core.lexicons['R3']
    return previous.parent, core, base, lexical, family, head


def run_worker(args, manifest):
    folder = args.out
    emit = emit_for(folder)
    if args.worker == 'teacher':
        from collect091r2 import generate
        generate(folder, HERE/'teacher-cache', args.attempts, args.teacher_timeout, emit)
        return
    from native091 import setup
    # Set the workspace option before the first native CUDA operations.
    os.environ.setdefault('CUBLAS_WORKSPACE_CONFIG', ':4096:8')
    release, core, base, lexical, family, head = (
        retained_runtime(args.device) if args.worker == 'exam' else setup(args.device))
    if args.worker == 'admit':
        if not load(folder/'teacher-residency.json')['unloaded']:
            raise ValueError('The generation process did not unload the teacher')
        from collect091r2 import admit
        decision = admit(folder, core, base, args.examples, emit)
        decision['dataset_sha256'] = sha(folder/'dataset.json')
        seal(folder, 'admission.json', decision)
    elif args.worker == 'fit':
        from fit091r2 import fit
        data = args.corpus or folder
        receipt = opened(data, 'admission.json')
        if receipt['status'] != 'CORPUS_READY':
            raise ValueError('The verified curriculum did not reach its declared size')
        source = manifest['translator']
        decision = fit(folder, data/'dataset.json', receipt['dataset_sha256'], ROOT/source['path'],
                       source['sha256'], core, base, args.updates, args.resume, emit)
        seal(folder, 'fit.json', decision)
    elif args.worker == 'exam':
        from fit091r2 import measure, read_model
        source = require(args, 'fit_dir')
        fit = opened(source, 'fit.json')
        model, _ = read_model(source/fit['selected'], core)
        result = measure(model, core, base, 'exam', 128)
        gates = release.run_architecture(core, base, lexical, family,
                                         lambda stage, row: emit(stage, **row), head)
        retained = release.old.retention(core, folder)
        decision = dict(status='BOUNDED_EXAM_MEASURED', metrics=result, access=gates, retention=retained,
                        adapted_scope='inventory utterances and compositions', teacher_calls=0,
                        full_091_examination='PENDING', promotion='NONE')
        seal(folder, 'exam.json', decision)
    if not core.unchanged():
        raise RuntimeError('Frozen historical cognition changed')


def package(folder):
    with ZipFile(folder/'results.zip', 'x', ZIP_DEFLATED, compresslevel=5) as archive:
        for path in sorted(folder.iterdir()):
            if path.is_file() and path.suffix not in ('.zip', '.pt'):
                archive.write(path, 'run/'+path.name)
        for path in sorted(HERE.iterdir()):
            if path.is_file():
                archive.write(path, 'source/NEXUS-091R2/'+path.name)


def launch(args):
    folder = args.out
    folder.mkdir(parents=True, exist_ok=False)
    phases = {'pilot': ('teacher','admit','fit'), 'fit': ('fit',), 'exam': ('exam',)}[args.mode]
    started = time.monotonic()
    report = dict(status='BLOCKED', version=VERSION, promotion='NONE', command=[sys.executable,*sys.argv])
    try:
        for worker in phases:
            command = [sys.executable,'-u','-B',str(__file__),'--worker',worker,'--mode',args.mode,
                       '--out',str(folder),'--device',args.device,'--examples',str(args.examples),
                       '--attempts',str(args.attempts),'--updates',str(args.updates),
                       '--teacher-timeout',str(args.teacher_timeout)]
            for flag, path in (('--fit-dir',args.fit_dir),('--corpus',args.corpus),('--resume',args.resume)):
                if path is not None:
                    command.extend([flag,str(path)])
            subprocess.run(command, cwd=ROOT, check=True)
            if worker == 'admit':
                report['admission'] = opened(folder,'admission.json')
                if report['admission']['status'] != 'CORPUS_READY':
                    report['status'] = report['admission']['status']
                    break
            elif worker in ('fit','exam'):
                report.update(opened(folder,worker+'.json'))
    except KeyboardInterrupt:
        report['status'] = 'INTERRUPTED'
    except Exception:
        report['error'] = traceback.format_exc()
        print(report['error'], flush=True)
    report['elapsed_seconds'] = round(time.monotonic()-started, 3)
    seal(folder,'summary.json',report)
    package(folder)
    print(report['status'],folder,flush=True)
    return int(report['status'] not in ('FIT_MEASURED','NO_HELD_OUT_GAIN','BOUNDED_EXAM_MEASURED'))


def interactive(args):
    _,core,base,_,_,_ = retained_runtime(args.device)
    from access090r1 import Runtime as Access
    from fit091r2 import read_model
    from lessons091r2 import output_frame, QUESTIONS
    from runtime090r3 import Dialogue
    source = require(args,'fit_dir')
    fit = opened(source,'fit.json')
    model,_ = read_model(source/fit['selected'],core)
    model.eval()
    folder = args.out
    folder.mkdir(parents=True, exist_ok=False)
    original = core.interpret
    emit = emit_for(folder)

    def interpret(text, store, state=(), statement=False):
        proposal = model.propose(text)
        base_result, updated = original(text,store,state,statement)
        if proposal and base_result['status'] != 'EXECUTED':
            def collector(_text,_store,_state,_statement):
                result = dict(base_result)
                result['hypotheses'] = [*result.get('hypotheses', []), proposal]
                return result, state
            base_result, updated = Access.interpret(core,text,store,state,statement,collector=collector)
        emit('LEARNED_PROPOSAL', input=text, proposed=proposal, status=base_result['status'],
             binding=base_result.get('operations'), frontier=base_result.get('residual',{}).get('access'))
        return base_result, updated

    core.interpret = interpret
    talk = Dialogue(core,base,folder)
    while True:
        try:
            text = input('You > ').strip()
        except (KeyboardInterrupt,EOFError):
            return 0
        if text.casefold() in ('quit','exit'):
            return 0
        if not text or len(text)>1200:
            continue
        event = talk.speak(text)
        response = event['response']
        interpreted = event.get('interpretation',{})
        goal = next((op for op in interpreted.get('operations',[]) if op['op'] in QUESTIONS),None)
        number = interpreted.get('native',{}).get('answer')
        if event['type']=='verified' and goal and type(number) is int:
            value = output_frame(goal['owner'],goal['item'],goal.get('attribute'),number)
            rendered = model.realize([value])
            expected = dict(value,op='init')
            tested,_ = original(rendered,base,(),True) if rendered else ({},[])
            if tested.get('status')=='EXECUTED' and tested.get('operations')==[expected]:
                response = rendered
            emit('REALIZATION', proposed=rendered, verified=response==rendered)
        emit('DIALOGUE', memory=event['verified_world'], response=response)
        print('TRIL > '+response,flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--mode',choices=('pilot','fit','exam','interactive'),default='pilot')
    parser.add_argument('--out',required=True,type=Path)
    parser.add_argument('--device',choices=('cpu','cuda'),default='cuda')
    parser.add_argument('--examples',choices=(256,512,1024),default=1024,type=int)
    parser.add_argument('--attempts',choices=(512,1024,1536,2048,3072),default=2048,type=int)
    parser.add_argument('--updates',choices=(64,128,256,512),default=256,type=int)
    parser.add_argument('--teacher-timeout',default=180,type=int)
    parser.add_argument('--fit-dir',type=Path)
    parser.add_argument('--corpus',type=Path)
    parser.add_argument('--resume',type=Path)
    parser.add_argument('--worker',choices=('teacher','admit','fit','exam'),help=argparse.SUPPRESS)
    args = parser.parse_args()
    for key in ('out','fit_dir','corpus','resume'):
        if getattr(args,key) is not None:
            setattr(args,key,getattr(args,key).resolve())
    if not args.out.is_relative_to(HERE/'runs'):
        parser.error('--out must lie inside NEXUS-091R2/runs')
    if args.mode in ('exam','interactive') and args.fit_dir is None:
        parser.error('This mode requires --fit-dir')
    if args.mode=='fit' and args.corpus is None:
        parser.error('Standalone fit requires --corpus')
    if args.attempts < args.examples or not 30 <= args.teacher_timeout <= 600:
        parser.error('Use a proposal budget at least as large as the corpus and a timeout of 30–600 seconds')
    manifest = verify()
    if args.worker:
        return run_worker(args,manifest)
    return interactive(args) if args.mode=='interactive' else launch(args)


if __name__=='__main__':
    raise SystemExit(main())
