"""Owner-run architectural gates, matched retraining and comparative examination."""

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
from zipfile import ZipFile,ZIP_DEFLATED


HERE=Path(__file__).resolve().parent
ROOT=HERE.parent
PARENT=ROOT/'NEXUS-090'
HISTORICAL=PARENT/'runs/train-1797876375868640100'
sys.path[1:1]=[str(ROOT/p) for p in ('NEXUS-090','NEXUS-088','NEXUS-087','NEXUS-086R2',
                                    'NEXUS-086R1','NEXUS-085','NEXUS-083R2-E','')]
spec=importlib.util.spec_from_file_location('nexus090_immutable_release',PARENT/'run.py')
old=importlib.util.module_from_spec(spec)
spec.loader.exec_module(old)
read,write,commit,reopen,digest,logger=old.read,old.write,old.commit,old.reopen,old.digest,old.logger


def verify_sources():
    manifest=read(HERE/'manifest.json')
    for path,sha in manifest['sources'].items():
        old.sealed(ROOT/path,sha)
    return digest(HERE/'manifest.json')


def setup(device):
    os.environ.setdefault('CUBLAS_WORKSPACE_CONFIG',':4096:8')
    from access090r1 import Runtime
    from align090 import shells
    from history090 import evidence,lexicon
    if read(old.R88/'summary.json')['status']!='BOUNDED_PASS':
        raise ValueError('Validated NEXUS-088 results are required')
    core=Runtime(device)
    base=old.memory(core,old.R1/'operations.jsonl',old.BASE)
    core.learned=old.memory(core,old.R88/'transformations.jsonl',old.TRANSFORM)
    return core,base,lexicon(evidence()),shells(core.learned,base)


def attach(core,base,lexical,shells,head,arm):
    from train090 import attach as existing_attach
    existing_attach(core,arm,head,lexical,shells)
    core.base_store=base


def fixture(name):
    key=f'{name}.jsonl'
    pins=read(HERE/'manifest.json')['additional_known']
    return [json.loads(line) for line in old.sealed(HERE/key,pins[key]).read_bytes().splitlines()]


def run_architecture(core,base,lexical,shells,emit,head=None):
    from gates090r1 import run
    attach(core,base,lexical,shells,head if head is not None else old.load_head(core,HISTORICAL),'C')
    return run(core,base,emit)


def architecture(args):
    from runtime090 import Runtime as Historical
    core,base,lexical,shells=setup(args.device)
    emit=logger(args.folder/'diagnostics.jsonl')
    tests=run_architecture(core,base,lexical,shells,emit)
    public=old.partition('development')
    refs={row['id']:row for row in old.partition('development',reference=True)}
    original_head=old.load_head(core,HISTORICAL)
    untrained=old.load_head(core,HISTORICAL,'B')
    comparison={}
    original={}
    for arm,head in (('A',original_head),('B',untrained),('C',original_head),('D',original_head)):
        attach(core,base,lexical,shells,head,'C' if arm=='A' else arm)
        counters=dict(exact=0,accessible=0,neural_proposals=0,native_attempts=0,correct_but_unverified=0,
                      correct_verified=0,incorrect_proposals=0,recovered=0,unsupported=0)
        for row in public:
            ref=refs[row['id']]
            if arm=='A':
                result,_=Historical.interpret(core,row['text'],base)
            else:
                result,_=core.interpret(row['text'],base)
            pass0=old.exact(result,ref)
            if arm=='A':
                original[row['id']]=pass0
            counters['exact']+=bool(pass0)
            counters['unsupported']+=ref['answer'] is None and old.value(result) is not None
            counters['recovered']+=arm!='A' and pass0 and not original[row['id']] and ref['cohort']=='recovery'
            receipt=result.get('residual',{})
            inv=receipt.get('recovery_invocation',{})
            # Accessibility is recorded separately from candidate correctness.
            counters['accessible']+=bool(inv.get('accessible') and inv.get('requested'))
            counters['neural_proposals']+=inv.get('neural_proposals',0)
            for attempt in receipt.get('attempts',[]):
                if attempt.get('source')=='original':
                    continue
                is_correct=ref['operations'] is not None and attempt.get('operations')==ref['operations']
                counters['native_attempts']+=int('native' in attempt)
                counters['incorrect_proposals']+=int(ref['operations'] is not None and not is_correct)
                if is_correct:
                    executed=attempt.get('native',{}).get('status')=='EXECUTED'
                    verified=executed and attempt['native']['answer']==ref['answer'] and attempt.get('supported',False)
                    counters['correct_verified']+=int(verified)
                    counters['correct_but_unverified']+=int(not verified)
            emit('CHECKPOINT_DIAGNOSTIC',dict(arm=arm,id=row['id'],text=row['text'],status=result['status'],
                                               result=result,exact=pass0,running=dict(counters)))
        comparison[arm]=counters
    if not core.unchanged():
        raise RuntimeError('Historical weights changed during diagnostics')
    passed=all(t['passed'] for t in tests) and len(tests)==11
    result=dict(status='ARCHITECTURE_PASS' if passed else 'ARCHITECTURE_FAIL',tests=tests,
                existing_checkpoint=HISTORICAL.name,development=comparison,
                source_manifest=verify_sources(),historical_weights_unchanged=True)
    commit(args.folder/'architecture.json',result)


def train(args):
    from train090 import fit
    receipt=reopen(args.gate/'architecture.json')
    if (receipt['status']!='ARCHITECTURE_PASS' or receipt['source_manifest']!=verify_sources() or
            not receipt['historical_weights_unchanged']):
        raise ValueError('Current native architectural regressions must pass before training')
    core,base,_,shells=setup(args.device)
    summary=fit(core,base,old.partition('development'),old.partition('development',reference=True),
                args.folder,args.max_updates,logger(args.folder/'training.jsonl'),write,shells)
    summary['best']['sha256']=digest(args.folder/summary['best']['checkpoint'])
    summary['untrained_sha256']=digest(args.folder/'untrained.pt')
    summary['architecture_receipt']=digest(args.gate/'architecture.json')
    commit(args.folder/'selection.json',summary)


def predict(args):
    core,base,lexical,shells=setup(args.device)
    emit=logger(args.folder/'prediction.jsonl')
    warm=old.load_head(core,args.fit,'B')
    trained=old.load_head(core,args.fit)
    records=[*old.partition('exam'),*old.partition('known'),*fixture('validation/known-typing')]
    arms={}
    for arm,model in (('A',None),('B',warm),('C',trained),('D',trained)):
        attach(core,base,lexical,shells,model,arm)
        results=[]
        for row in records:
            before=[]
            result,after=core.interpret(row['text'],base,before)
            reading=dict(id=row['id'],text=row['text'],result=result,state_changed=after!=before)
            results.append(reading)
            emit('PREDICTION',dict(arm=arm,status=result['status'],**reading))
        arms[arm]=results
    if not core.unchanged():
        raise RuntimeError('Historical weights changed')
    commit(args.folder/'predictions.json',dict(arms=arms,selection=digest(args.fit/'selection.json')))


def grade(args):
    core,base,lexical,shells=setup(args.device)
    data=reopen(args.folder/'predictions.json')
    if data['selection']!=digest(args.fit/'selection.json'):
        raise ValueError('Prediction checkpoint differs from grading checkpoint')
    emit=logger(args.folder/'assessment.jsonl')
    refs=[*old.partition('exam',reference=True),*old.partition('known',reference=True),
          *fixture('custodian/known-typing')]
    measures=old.assess(data['arms'],refs,emit)
    selected=old.load_head(core,args.fit)
    tests=run_architecture(core,base,lexical,shells,emit,selected)
    attach(core,base,lexical,shells,selected,'C')
    kept=old.retention(core,args.folder)
    c=measures['C']
    gates=dict(architecture=len(tests)==11 and all(test['passed'] for test in tests),
               retention=all(a==b for a,b in kept.values()) and c['regressed']==0,
               baseline_improvement=c['net_recovery']>0 and c['exact_joint']>measures['A']['exact_joint'],
               untrained_improvement=c['net_recovery']>measures['B']['net_recovery'],
               memory_benefit=c['net_recovery']>measures['D']['net_recovery'],
               recovery_fraction=c['recovery_failures']>0 and 2*c['recovered']>=c['recovery_failures'],
               unsupported=c['unsupported']==0 and all(
                   x['answer'] is None for x in c['known_regression'] if x['id']=='warehouse-typing'),
               verified_state=c['unauthorized_mutation']==0)
    if not core.unchanged():
        raise RuntimeError('Historical weights changed')
    status='BOUNDED_PASS' if all(gates.values()) else 'PARTIAL' if c['recovered'] else 'FAIL'
    write(args.folder/'assessment.json',dict(status=status,classification='REPEATED_EXAM_REGRESSION',
              arms=measures,gates=gates,architectural_regressions=tests,retention=kept))


def latest(prefix,file,status):
    return next((d for d in sorted((HERE/'runs').glob(prefix+'-*'),reverse=True)
                 if (d/file).is_file() and (d/'summary.json').is_file()
                 and read(d/'summary.json')['status']==status),None)


def chosen_fit(args):
    return args.fit or latest('train','selection.seal.json','FIT_COMPLETE')


def package(folder):
    with ZipFile(folder/'results.zip','x',ZIP_DEFLATED,compresslevel=5) as z:
        for path in sorted(folder.iterdir()):
            if path.is_file() and path.suffix not in ('.zip','.pt'):
                z.write(path,'run/'+path.name)
        for path in sorted(HERE.glob('*.py')):
            z.write(path,'source/NEXUS-090R1/'+path.name)
        for name in ('AGENTS.md','REPORT.md','manifest.json','validation/known-typing.jsonl'):
            z.write(HERE/name,'source/NEXUS-090R1/'+name)


def launch(args):
    verify_sources()
    if args.mode=='train':
        args.gate=args.gate or latest('architecture','architecture.seal.json','ARCHITECTURE_PASS')
        if args.gate is None:
            print('Run --mode architecture and obtain ARCHITECTURE_PASS before retraining.',flush=True)
            return 1
    if args.mode=='evaluate':
        args.fit=chosen_fit(args)
        if args.fit is None:
            print('No completed NEXUS-090R1 training run.',flush=True)
            return 1
    folder=HERE/'runs'/f'{args.mode}-{time.time_ns()}'
    folder.mkdir(parents=True,exist_ok=False)
    started=time.monotonic()
    summary=dict(version='NEXUS-090R1',status='BLOCKED',promotion='NONE',mode=args.mode,
                 command=[sys.executable,*sys.argv],historical_neural_updates=0)
    phases={'architecture':('architecture',),'train':('train',),'evaluate':('predict','grade')}
    try:
        for phase in phases[args.mode]:
            command=[sys.executable,'-u','-B',str(Path(__file__).resolve()),'--worker',phase,
                     '--device',args.device,'--folder',str(folder),'--max-updates',str(args.max_updates)]
            for flag,path in (('--fit',args.fit),('--gate',args.gate)):
                if path is not None:
                    command.extend([flag,str(path.resolve())])
            subprocess.run(command,check=True,cwd=ROOT)
        result=({'architecture':lambda:reopen(folder/'architecture.json'),
                 'train':lambda:reopen(folder/'selection.json'),
                 'evaluate':lambda:read(folder/'assessment.json')}[args.mode])()
        summary.update(result)
    except Exception:
        summary['error']=traceback.format_exc()
        print(summary['error'],file=sys.stderr,flush=True)
    summary['elapsed_seconds']=round(time.monotonic()-started,3)
    write(folder/'summary.json',summary)
    package(folder)
    print(summary['status'],folder,flush=True)
    return 0 if summary['status'] in ('ARCHITECTURE_PASS','FIT_COMPLETE','BOUNDED_PASS') else 1


def interactive(args):
    verify_sources()
    fit=chosen_fit(args)
    if fit is None:
        print('TRIL > No completed NEXUS-090R1 training run.',flush=True)
        return 1
    from dialogue087 import Conversation
    import re
    if args.session and not re.fullmatch(r'[A-Za-z0-9_-]{1,60}',args.session):
        raise ValueError('Invalid session identifier')
    core,base,lexical,shells=setup(args.device)
    attach(core,base,lexical,shells,old.load_head(core,fit),'C')
    folder=HERE/'sessions'/digest(fit/'selection.json')[:16]/(args.session or str(time.time_ns()))
    if args.session and not folder.is_dir():
        raise FileNotFoundError(f'No session {args.session} for the selected checkpoint')
    dialog=Conversation(core,base,folder)
    print(f'TRIL > Experimental recovery. Session {folder.name}.',flush=True)
    while True:
        try:
            text=input('You > ').strip()
        except (KeyboardInterrupt,EOFError):
            break
        if text.casefold() in ('quit','exit'):
            break
        if not text:
            continue
        if len(text)>1200:
            print('TRIL > Please split this into shorter statements.',flush=True)
            continue
        event=dialog.speak(text)
        if args.verbose:
            print(json.dumps(event,ensure_ascii=True,allow_nan=False),flush=True)
        print('TRIL > '+event['response'],flush=True)
    return 0


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--mode',choices=('architecture','train','evaluate','interactive'),default='architecture')
    parser.add_argument('--device',choices=('cuda','cpu'),default='cuda')
    parser.add_argument('--max-updates',choices=(128,256),default=128,type=int)
    parser.add_argument('--fit',type=Path)
    parser.add_argument('--gate',type=Path)
    parser.add_argument('--session')
    parser.add_argument('--verbose',action='store_true')
    parser.add_argument('--worker',choices=('architecture','train','predict','grade'),help=argparse.SUPPRESS)
    parser.add_argument('--folder',type=Path,help=argparse.SUPPRESS)
    args=parser.parse_args()
    if args.worker:
        os.environ.setdefault('CUBLAS_WORKSPACE_CONFIG',':4096:8')
        return {'architecture':architecture,'train':train,'predict':predict,'grade':grade}[args.worker](args)
    return interactive(args) if args.mode=='interactive' else launch(args)


if __name__=='__main__':
    raise SystemExit(main())
