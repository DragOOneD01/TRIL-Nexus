"""NEXUS-091R3 independent supervision, matched training and autonomous diagnostics."""

import argparse
from collections import Counter
import importlib.util
import json
import os
from pathlib import Path
from shutil import copyfileobj
import subprocess
import sys
import time
import traceback
from zipfile import ZIP_DEFLATED, ZipFile


HERE=Path(__file__).resolve().parent
ROOT=HERE.parent
sys.path[1:1]=[str(ROOT/name) for name in ('NEXUS-091R2','NEXUS-081R1','')]
from corpus091r3 import load,plan_corpora,seal_corpus,sha,write


def emit_to(folder):
    def emit(stage,**data):
        record=dict(stage=stage,**data)
        line=json.dumps(record,ensure_ascii=True,allow_nan=False,separators=(',',':'))
        with (folder/'diagnostics.jsonl').open('a',encoding='utf-8',newline='\n') as stream:
            stream.write(line+'\n')
        print(line,flush=True)
    return emit


def setup(device):
    os.environ.setdefault('CUBLAS_WORKSPACE_CONFIG',':4096:8')
    historical=ROOT/'NEXUS-090R3'/'run.py'
    sys.path.insert(1,str(historical.parent))
    spec=importlib.util.spec_from_file_location('nexus091r3_retained_native',historical)
    module=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    module.verify()
    core,base,lexical,family,head=module.setup(device)
    core.lexical=core.lexicons['R3']
    return module.parent,core,base,lexical,family,head


def train(args,manifest):
    import torch
    from fit091r3 import fit,initialize,measure,recover_fit,save
    from lessons091r2 import lesson
    folder=args.out
    emit=emit_to(folder)
    b,c,classification=plan_corpora()
    write(folder/'classification.json',classification)
    breakdown=Counter((r['category'],r['previous_verdict']) for r in classification)
    write(folder/'recovery.json',dict(original_proposals=len(classification),previously_admitted=967,
         previously_selected=675, independently_fidelity_eligible=len(c),
         by_previous_verdict=[dict(category=k[0],previous=k[1],count=v) for k,v in sorted(breakdown.items())]))
    release,core,base,lexical,family,head=setup(args.device)
    baseline=measure(None,core,base,[lesson('dev',i) for i in range(24)])
    write(folder/'A-frozen-native.json',baseline)
    access=release.run_architecture(core,base,lexical,family,
        lambda stage,row:emit(stage,**row),head)
    write(folder/'A-native-access.json',access)
    if len(access)!=11 or not all(row['passed'] for row in access):
        raise RuntimeError('The retained native baseline failed its access gates')
    initial=folder/'common-initial.pt'
    if args.reuse_b:
        initial=args.reuse_b/'common-initial.pt'
    elif args.resume:
        parent_run=args.resume.parent.parent
        receipt=parent_run/'initial-reference.json'
        initial=Path(load(receipt)['path']) if receipt.is_file() else parent_run/'common-initial.pt'
        if receipt.is_file() and sha(initial)!=load(receipt)['sha256']:
            raise ValueError('The referenced initial checkpoint has changed')
        if args.arm not in ('B','C'):
            raise ValueError('Resume an explicit arm')
    else:
        torch.manual_seed(91129)
        native_seed=manifest['initial_translator']
        model=initialize(c,ROOT/native_seed['path'],native_seed['sha256'],core.engine.academy,core.rt.d)
        digest=save(initial,model,None,None,0,None)
        write(folder/'trainable.json',dict(initial_checkpoint_sha256=digest,seed_checkpoint=native_seed,
            linguistic_parameter_count=sum(p.numel() for p in model.parameters() if p.requires_grad),
            components={name:p.numel() for name,p in model.named_parameters() if p.requires_grad},
            fixed=['Academy R13','090R3 language evidence','010/087 memory','native Frontier and Formal VM']))
        del model
    write(folder/'initial-reference.json',dict(path=str(initial.resolve()),sha256=sha(initial)))
    study=[next(row for row in b if row['family']==kind and row['id'].endswith(suffix))
           for kind,suffix in (('declaration','00'),('transition','01'),
                               ('objective','02'),('composition','03'))
           if any(row['family']==kind and row['id'].endswith(suffix) for row in b)]
    study=[*study,*[row for row in b[::31] if row not in study][:16]]
    results={}
    arms=('B','C') if args.arm=='both' else (args.arm,)
    bground={}
    for arm in arms:
        path=folder/arm
        path.mkdir()
        plan=b if arm=='B' else c
        arm_emit=lambda stage,**metrics:emit(stage,arm=arm,**metrics)
        try:
            if arm=='B' and args.reuse_b:
                previous=args.reuse_b/'B'
                receipt=load(previous/'dataset.seal.json')
                checksum=sha(previous/'dataset.json')
                if checksum!=receipt['sha256']:
                    raise ValueError('The recovered B corpus differs from its seal')
                checked=load(previous/'dataset.json')
                if [row['id'] for row in checked]!=[row['id'] for row in b]:
                    raise ValueError('The recovered B corpus differs from independently admitted B')
                bground.update({row['id']:row['certificate'] for row in checked})
                results[arm]=recover_fit(previous,core,base,initial,checksum,args.updates,study)
                write(path/'fit.json',results[arm])
                arm_emit('RECOVERED_COMPLETED_ARM',actual_updates=results[arm]['actual_updates'],
                         checkpoint=results[arm]['selected'])
                continue
            if args.resume:
                previous=args.resume.parent
                receipt=load(previous/'dataset.seal.json')
                checksum=sha(previous/'dataset.json')
                if checksum!=receipt['sha256']:
                    raise ValueError('Resume corpus differs from its seal')
                records=load(previous/'dataset.json')
                if [row['id'] for row in records]!=[row['id'] for row in plan]:
                    raise ValueError('Resume corpus differs from independently admitted lessons')
                for name in ('dataset.json','dataset.seal.json'):
                    with (previous/name).open('rb') as src,(path/name).open('xb') as dst:
                        copyfileobj(src,dst)
            else:
                records,checksum=seal_corpus(path,core,plan,arm_emit,bground)
            results[arm]=fit(path,core,base,initial,records,checksum,args.updates,study,arm_emit,args.resume)
        except Exception:
            if arm=='B':
                raise
            results[arm]=dict(status='BLOCKED',error=traceback.format_exc())
            print(results[arm]['error'],flush=True)
    if not core.unchanged():
        raise RuntimeError('Frozen historical cognition changed')
    write(folder/'training.json',results)
    return results


def dialogue_adapter(core, model, emit):
    from access090r1 import Runtime as Access
    original=core.interpret
    def advisory(text,store,state=(),statement=False,*,independent=None,collector=None):
        if independent is not None or collector is not None:
            return original(text,store,state,statement,independent=independent,collector=collector)
        proposed=model.propose(text)
        result,world=original(text,store,state,statement)
        if proposed and result['status']!='EXECUTED':
            def collector(*args):
                initial=dict(result,hypotheses=[*(result.get('hypotheses') or []),proposed])
                return initial,state
            result,world=Access.interpret(core,text,store,state,statement,collector=collector)
        emit('LEARNED_ADVISORY',text=text,proposed=proposed,status=result['status'],
             binding=result.get('operations'),access=result.get('residual',{}).get('access'),
             verification=result.get('residual',{}).get('outcome'))
        return result,world
    return advisory,original


def render(model,original,base,event,emit):
    from lessons091r2 import output_frame,QUESTIONS
    result=event.get('interpretation',{})
    goal=next((x for x in result.get('operations',[]) if x['op'] in QUESTIONS),None)
    number=result.get('native',{}).get('answer')
    if not goal or type(number) is not int or event['type']!='verified':
        return event['response']
    if goal['op']=='initial':
        emit('REALIZATION',proposed=None,verified=False,reason='Preserve the native initial-time qualifier')
        return event['response']
    frame=output_frame(goal['owner'],goal['item'],goal.get('attribute'),number)
    prediction=model.realize([frame])
    checked,_=original(prediction,base,(),True) if prediction else ({},[])
    valid=checked.get('status')=='EXECUTED' and checked.get('operations')==[dict(frame,op='init')]
    emit('REALIZATION',proposed=prediction,verified=valid)
    return prediction if valid else event['response']


def interactive(args):
    from fit091r3 import load_model
    _,core,base,_,_,_=setup(args.device)
    from runtime090r3 import Dialogue
    model,_=load_model(args.checkpoint,core)
    model.eval()
    args.out.mkdir(parents=True,exist_ok=False)
    emit=emit_to(args.out)
    core.interpret,original=dialogue_adapter(core,model,emit)
    dialogue=Dialogue(core,base,args.out)
    while True:
        try:
            text=input('You > ').strip()
        except (KeyboardInterrupt,EOFError):
            return 0
        if text.casefold() in ('quit','exit'):
            return 0
        if not text or len(text)>1200:
            continue
        event=dialogue.speak(text)
        response=render(model,original,base,event,emit)
        emit('DIALOGUE',memory=event['verified_world'],response=response)
        print('TRIL > '+response,flush=True)


def verify():
    manifest=load(HERE/'manifest.json')
    for name,digest in manifest['files'].items():
        if sha(ROOT/name)!=digest:
            raise ValueError(f'Protected input changed: {name}')
    return manifest


def package(folder):
    with ZipFile(folder/'results.zip','x',ZIP_DEFLATED,compresslevel=5) as z:
        for path in sorted(folder.rglob('*')):
            if path.is_file() and path.suffix!='.zip':
                z.write(path,'run/'+path.relative_to(folder).as_posix())
        for path in sorted(HERE.iterdir()):
            if path.is_file():
                z.write(path,'source/NEXUS-091R3/'+path.name)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--mode',choices=('train','exam','all','interactive'),default='all')
    p.add_argument('--out',required=True,type=Path)
    p.add_argument('--device',choices=('cpu','cuda'),default='cuda')
    p.add_argument('--updates',type=int,choices=(64,128,256,512),default=128)
    p.add_argument('--arm',choices=('B','C','both'),default='both')
    p.add_argument('--resume',type=Path)
    p.add_argument('--reuse-b',type=Path)
    p.add_argument('--fit-dir',type=Path)
    p.add_argument('--checkpoint',type=Path)
    args=p.parse_args()
    for field in ('out','fit_dir','resume','checkpoint','reuse_b'):
        if getattr(args,field):
            setattr(args,field,getattr(args,field).resolve())
    if not args.out.is_relative_to(HERE/'runs'):
        p.error('--out must lie inside NEXUS-091R3/runs')
    if args.mode=='interactive' and not args.checkpoint:
        p.error('Interactive mode requires an explicit --checkpoint')
    if args.mode=='exam' and not args.fit_dir:
        p.error('Exam mode requires --fit-dir')
    manifest=verify()
    if args.mode=='interactive':
        return interactive(args)
    args.out.mkdir(parents=True,exist_ok=False)
    started=time.monotonic()
    report=dict(version='NEXUS-091R3',status='FAIL',promotion='NONE',teacher_calls=0,
                command=[sys.executable,*sys.argv])
    try:
        if args.mode in ('train','all'):
            trained=train(args,manifest)
            report['optimization']={k:dict(actual_updates=v.get('actual_updates',0),selected=v.get('selected'),
                 selected_sha256=v.get('selected_sha256')) for k,v in trained.items()}
            if args.mode=='train':
                report['status']='DIAGNOSTIC_TRAINING_COMPLETE'
            else:
                subprocess.run([sys.executable,'-u','-B',str(__file__),'--mode','exam','--device',args.device,
                    '--fit-dir',str(args.out),'--out',str(args.out.parent/(args.out.name+'-cold'))],cwd=ROOT,check=True)
                report['cold_report']=str(args.out.parent/(args.out.name+'-cold')/'summary.json')
                report['status']=load(Path(report['cold_report']))['status']
        else:
            from exam091r3 import examine
            report.update(examine(args,setup,dialogue_adapter,render,emit_to))
    except KeyboardInterrupt:
        report['status']='INTERRUPTED'
    except Exception:
        report['error']=traceback.format_exc()
        print(report['error'],flush=True)
    report['elapsed_seconds']=round(time.monotonic()-started,3)
    write(args.out/'summary.json',report)
    package(args.out)
    print(report['status'],args.out,flush=True)
    return int(bool(report.get('error')))


if __name__=='__main__':
    raise SystemExit(main())
