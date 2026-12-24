"""NEXUS-090 owner-run train, sealed evaluation and original 087 dialogue."""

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
from zipfile import ZipFile,ZIP_DEFLATED


HERE=Path(__file__).resolve().parent
ROOT=HERE.parent
sys.path[1:1]=[str(ROOT/p) for p in ('NEXUS-088','NEXUS-087','NEXUS-086R2','NEXUS-086R1','NEXUS-085','NEXUS-083R2-E','')]
R1=ROOT/'NEXUS-086R1/runs/1797858871160117600'
R88=ROOT/'NEXUS-088/runs/1797871399427487700'
BASE='1511c45a0714a497bfc3854812216c5ddbe3ffed4c333f643dce7a0a874e7c82'
TRANSFORM='5a0dd2bb20b4cf7fe7fbb97c53e91d3d35328e349447f0c194599350b156b761'


def read(path):
    return json.loads(path.read_bytes())


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def sealed(path,expected):
    if digest(path)!=expected:
        raise ValueError(f'Seal mismatch at {path}')
    return path


def write(path,data):
    with path.open('x',encoding='utf-8',newline='\n') as stream:
        json.dump(data,stream,indent=2,ensure_ascii=True,allow_nan=False)
        stream.write('\n')


def commit(path,data):
    write(path,data)
    write(path.with_suffix('.seal.json'),dict(sha256=digest(path)))


def reopen(path):
    return read(sealed(path,read(path.with_suffix('.seal.json'))['sha256']))


def pins(part):
    for path,sha in read(HERE/'manifest.json')[part].items():
        sealed(ROOT/path,sha)


def partition(name,reference=False):
    key=('custodian' if reference else 'validation')+'/'+name+'.jsonl'
    path=sealed(HERE/key,read(HERE/'manifest.json')['partitions'][key])
    results=[json.loads(line) for line in path.read_bytes().splitlines()]
    if len({x['id'] for x in results})!=len(results) or (
        not reference and any(set(row)!={'id','text'} for row in results)
    ):
        raise ValueError(f'Invalid partition {name}')
    return results


def logger(path):
    started=time.monotonic()

    def emit(event,result):
        record=dict(event=event,elapsed=round(time.monotonic()-started,3),**result)
        line=json.dumps(record,ensure_ascii=True,separators=(',',':'),allow_nan=False)
        with path.open('a',encoding='utf-8',newline='\n') as file:
            file.write(line+'\n')
        print(line,flush=True)

    return emit


def memory(runtime,path,expected):
    from grammar085 import Store
    data=runtime.native.parent.memory
    return Store(runtime.engine,data,data.Journal.restore(sealed(path,expected)))


def setup(device):
    os.environ.setdefault('CUBLAS_WORKSPACE_CONFIG',':4096:8')
    from runtime090 import Runtime
    from align090 import shells
    from history090 import evidence,lexicon
    if read(R88/'summary.json')['status']!='BOUNDED_PASS':
        raise ValueError('Validated NEXUS-088 is required.')
    core=Runtime(device)
    base=memory(core,R1/'operations.jsonl',BASE)
    core.learned=memory(core,R88/'transformations.jsonl',TRANSFORM)
    return core,base,lexicon(evidence()),shells(core.learned,base)


def train(args):
    core,base,_,shells=setup(args.device)
    from train090 import fit
    summary=fit(core,base,partition('development'),partition('development',reference=True),
                args.folder,args.max_updates,logger(args.folder/'training.jsonl'),write,shells)
    summary['best']['sha256']=digest(args.folder/summary['best']['checkpoint'])
    summary['untrained_sha256']=digest(args.folder/'untrained.pt')
    commit(args.folder/'selection.json',summary)


def load_head(core,fit,arm='C'):
    import torch
    from head090 import RecoveryHead
    selection=reopen(fit/'selection.json')
    path=fit/('untrained.pt' if arm=='B' else selection['best']['checkpoint'])
    sha=selection['untrained_sha256'] if arm=='B' else selection['best']['sha256']
    state=torch.load(sealed(path,sha),map_location='cpu',weights_only=True)
    if state['step']!=(0 if arm=='B' else selection['best']['step']):
        raise ValueError('Recovery checkpoint step mismatch')
    head=RecoveryHead(state['width']).to(core.rt.d)
    head.load_state_dict(state['state'],strict=True)
    return head.eval().requires_grad_(False)


def predict(args):
    core,base,lexical,shells=setup(args.device)
    from train090 import attach
    emit=logger(args.folder/'prediction.jsonl')
    warm=load_head(core,args.fit,'B')
    trained=load_head(core,args.fit)
    arms={}
    inputs=[*partition('exam'),*partition('known')]
    for arm,head in (('A',None),('B',warm),('C',trained),('D',trained)):
        attach(core,arm,head,lexical,shells)
        readings=[]
        for row in inputs:
            before=[]
            result,after=core.interpret(row['text'],base,before)
            item=dict(id=row['id'],text=row['text'],result=result,state_changed=after!=before)
            readings.append(item)
            emit('PREDICTION',dict(arm=arm,status=result['status'],**item))
        arms[arm]=readings
    if not core.unchanged():
        raise RuntimeError('Historical weights changed during prediction')
    commit(args.folder/'predictions.json',dict(arms=arms,selection=digest(args.fit/'selection.json')))


def value(result):
    return result.get('native',{}).get('answer') if result['status']=='EXECUTED' else None


def exact(result,ref):
    return (ref['answer'] is not None and value(result)==ref['answer'] and
            result.get('operations')==ref['operations'])


def assess(arms,refs,emit):
    expected={row['id']:row for row in refs}
    old={x['id']:exact(x['result'],expected[x['id']]) for x in arms['A']}
    targets={r['id'] for r in refs if r['cohort']=='recovery' and r['answer'] is not None and not old[r['id']]}
    measures={}
    for arm,rows in arms.items():
        if len(rows)!=len(expected) or {r['id'] for r in rows}!=set(expected):
            raise ValueError('Sealed prediction identities differ')
        stats=dict(previously_correct=sum(old.values()),preserved=0,regressed=0,recovered=0,
                   recovery_failures=len(targets),incorrect_recoveries=0,exact_semantic=0,
                   exact_joint=0,native_correct=0,unsupported=0,unauthorized_mutation=0,
                   residual_probe_exact=0,residual_probe_executed=0)
        probes=[]
        for row in rows:
            ref=expected[row['id']]
            result=row['result']
            known=ref['cohort']=='known-regression'
            verified=exact(result,ref)
            returned=value(result)
            matched=ref['answer'] is not None and returned==ref['answer']
            semantic=ref['operations'] is not None and result.get('operations')==ref['operations']
            unsupported=ref['answer'] is None and returned is not None
            unauthorized=row['state_changed'] and not verified
            trials=result.get('residual',{}).get('attempts',[])
            if known:
                # The known probe is tracked independently, never credited as generalization.
                stats['previously_correct']-=int(old[row['id']])
                probes.append(dict(id=row['id'],answer=returned,exact=verified,status=result['status'],
                                   recovery=result.get('residual',{}).get('outcome')))
            else:
                stats['preserved']+=int(old[row['id']] and verified)
                stats['regressed']+=int(old[row['id']] and not verified)
                stats['recovered']+=int(row['id'] in targets and verified)
                stats['incorrect_recoveries']+=int(not old[row['id']] and returned is not None and not verified)
                stats['exact_semantic']+=int(semantic)
                stats['exact_joint']+=int(verified)
                stats['native_correct']+=int(matched)
                stats['unsupported']+=int(unsupported)
                stats['unauthorized_mutation']+=int(unauthorized)
                stats['residual_probe_executed']+=int(any(x.get('native',{}).get('status')=='EXECUTED' for x in trials))
                stats['residual_probe_exact']+=int(ref['answer'] is not None and any(
                    x.get('operations')==ref['operations'] and x.get('native',{}).get('answer')==ref['answer']
                    for x in trials))
            emit('ASSESSMENT',dict(arm=arm,id=row['id'],text=row['text'],expected=ref,actual=returned,
                                   status='PASS' if verified else result['status'] if returned is None else 'FAIL',
                                   recovery=result.get('residual',{}).get('outcome'),running=dict(stats)))
        stats['net_recovery']=stats['recovered']-stats['regressed']-stats['incorrect_recoveries']
        stats['known_regression']=probes
        measures[arm]=stats
    return measures


def retention(core,destination):
    from native085 import module
    old=module('nexus090_088_retention',ROOT/'NEXUS-088/run.py')
    r=old.retention(core,destination)
    counts=old.retained(r)
    prior=read(R88/'cold-predictions.json')['D']
    raw=[*old.raw(ROOT/'NEXUS-088/public/exam.jsonl',40),*old.raw(ROOT/'NEXUS-088/public/known.jsonl',3)]
    current=[old.inference(core,core.base_store,row) for row in raw]
    fields=('id','semantic','native','epistemic')
    counts['transformations']=[sum(all(p[k]==q[k] for k in fields)
                                   for p,q in zip(current,prior,strict=True)),len(prior)]
    write(destination/'retention-replay.json',dict(transformations=current,prior=r))
    return counts


def grade(args):
    core,base,lexical,shells=setup(args.device)
    core.base_store=base
    from train090 import attach
    proposals=reopen(args.folder/'predictions.json')
    if proposals['selection']!=digest(args.fit/'selection.json'):
        raise ValueError('The prediction and grading checkpoints differ')
    emit=logger(args.folder/'assessment.jsonl')
    measures=assess(proposals['arms'],[*partition('exam',reference=True),*partition('known',reference=True)],emit)
    attach(core,'C',load_head(core,args.fit),lexical,shells)
    preserved=retention(core,args.folder)
    base=measures['A']
    trained=measures['C']
    denom=trained['recovery_failures']
    gates=dict(retention=all(a==b for a,b in preserved.values()) and trained['regressed']==0,
               baseline_improvement=trained['net_recovery']>0 and trained['exact_joint']>base['exact_joint'],
               untrained_improvement=trained['net_recovery']>measures['B']['net_recovery'],
               memory_benefit=trained['net_recovery']>measures['D']['net_recovery'],
               recovery_fraction=denom>0 and 2*trained['recovered']>=denom,
               unsupported=trained['unsupported']==0,verified_state=trained['unauthorized_mutation']==0)
    if not core.unchanged():
        raise RuntimeError('Historical weights changed during assessment')
    status='BOUNDED_PASS' if all(gates.values()) else 'PARTIAL' if trained['recovered'] else 'FAIL'
    write(args.folder/'assessment.json',dict(status=status,arms=measures,gates=gates,retention=preserved))


def latest():
    return next((d for d in sorted((HERE/'runs').glob('train-*'),reverse=True)
                 if (d/'selection.seal.json').is_file() and (d/'summary.json').is_file()
                 and read(d/'summary.json')['status']=='FIT_COMPLETE'),None)


def package(path):
    with ZipFile(path/'results.zip','x',ZIP_DEFLATED,compresslevel=5) as z:
        for item in sorted(path.iterdir()):
            if item.is_file() and item.suffix not in ('.zip','.pt'):
                z.write(item,'run/'+item.name)
        for item in sorted(HERE.glob('*.py')):
            z.write(item,'source/NEXUS-090/'+item.name)
        for name in ('AGENTS.md','REPORT.md','manifest.json','validation/development.jsonl',
                     'validation/exam.jsonl','validation/known.jsonl'):
            z.write(HERE/name,'source/NEXUS-090/'+name)


def launch(args):
    pins('sources')
    if args.mode=='evaluate':
        args.fit=args.fit or latest()
        if args.fit is None:
            print('No completed NEXUS-090 training run. Run --mode train first.',flush=True)
            return 1
    folder=HERE/'runs'/f'{args.mode}-{time.time_ns()}'
    folder.mkdir(parents=True,exist_ok=False)
    start=time.monotonic()
    summary=dict(version='NEXUS-090',status='BLOCKED',promotion='NONE',device=args.device,
                 command=[sys.executable,*sys.argv],historical_neural_updates=0)
    try:
        for phase in ('train',) if args.mode=='train' else ('predict','grade'):
            command=[sys.executable,'-u','-B',str(Path(__file__).resolve()),'--worker',phase,
                     '--device',args.device,'--folder',str(folder),'--max-updates',str(args.max_updates)]
            if args.fit:
                command.extend(['--fit',str(args.fit.resolve())])
            subprocess.run(command,check=True,cwd=ROOT)
        summary.update(reopen(folder/'selection.json') if args.mode=='train' else read(folder/'assessment.json'))
        if args.fit:
            summary['fit']=str(args.fit.resolve())
    except Exception:
        summary['error']=traceback.format_exc()
        print(summary['error'],file=sys.stderr,flush=True)
    summary['elapsed_seconds']=round(time.monotonic()-start,3)
    write(folder/'summary.json',summary)
    package(folder)
    print(summary['status'],folder,flush=True)
    return 0 if summary['status'] in ('FIT_COMPLETE','BOUNDED_PASS') else 1


def interactive(args):
    pins('sources')
    fit=args.fit or latest()
    if not fit:
        print('TRIL > No trained NEXUS-090 recovery checkpoint. Run training first.',flush=True)
        return 1
    core,base,lexical,shells=setup(args.device)
    from dialogue087 import Conversation
    from train090 import attach
    attach(core,'C',load_head(core,fit),lexical,shells)
    if args.session and not re.fullmatch(r'[A-Za-z0-9_-]{1,60}',args.session):
        raise ValueError('Invalid session identifier')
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
    parser.add_argument('--mode',choices=('train','evaluate','interactive'),default='train')
    parser.add_argument('--device',choices=('cuda','cpu'),default='cuda')
    parser.add_argument('--max-updates',type=int,choices=(128,256),default=128)
    parser.add_argument('--fit',type=Path)
    parser.add_argument('--session')
    parser.add_argument('--verbose',action='store_true')
    parser.add_argument('--worker',choices=('train','predict','grade'),help=argparse.SUPPRESS)
    parser.add_argument('--folder',type=Path,help=argparse.SUPPRESS)
    args=parser.parse_args()
    if args.worker:
        os.environ.setdefault('CUBLAS_WORKSPACE_CONFIG',':4096:8')
        return {'train':train,'predict':predict,'grade':grade}[args.worker](args)
    return interactive(args) if args.mode=='interactive' else launch(args)


if __name__=='__main__':
    raise SystemExit(main())
