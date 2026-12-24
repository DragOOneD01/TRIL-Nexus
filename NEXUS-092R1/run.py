"""NEXUS-092R1 preparation, matched training, cold exam and English contact."""

import argparse
import gc
import os
from pathlib import Path
import subprocess
import sys
import time
import traceback
from zipfile import ZIP_DEFLATED, ZIP_STORED, ZipFile


HERE=Path(__file__).resolve().parent
ROOT=HERE.parent
sys.path[1:1]=[str(ROOT/p) for p in ('NEXUS-092','NEXUS-091R4','NEXUS-091R3','NEXUS-091R2','NEXUS-081R1','')]
os.environ.setdefault('CUBLAS_WORKSPACE_CONFIG',':4096:8')
from corpus091r3 import load,sha,write
from data092r1 import LEGACY,OLD_PREP,PARENT,PARENT_SHA


def protected():
    selection=load(LEGACY/'training.json')
    if selection['arms']['B']['selected']['sha256']!=PARENT_SHA or selection['arms']['B']['selected']['step']!=2048:
        raise ValueError('Historical selection no longer identifies B step 2048')
    checks=load(LEGACY/'source-manifest.json')
    known={ROOT/'NEXUS-092'/name:digest for name,digest in checks['source'].items()}
    known.update({ROOT/name:digest for name,digest in checks['historical_sources'].items()})
    known[PARENT]=PARENT_SHA
    for path in [LEGACY/'training.json', LEGACY/'summary.json', LEGACY/'progression.json',
                 OLD_PREP/'curriculum.json',OLD_PREP/'split-seal.json']:
        known[path]=sha(path)
    for path,digest in known.items():
        if sha(path)!=digest:
            raise ValueError(f'Protected predecessor differs from its manifest: {path}')
    return known


def package(folder, references):
    with ZipFile(folder/'results.zip','x',ZIP_DEFLATED,compresslevel=5) as archive:
        for label,target in [('run',folder),*references]:
            for path in sorted(target.rglob('*')):
                if path.is_file() and path.suffix!='.zip':
                    arc=f'{label}/'+path.relative_to(target).as_posix()
                    archive.write(path,arc,compress_type=ZIP_STORED if path.suffix=='.pt' else ZIP_DEFLATED)
        for source in (HERE,ROOT/'NEXUS-092'):
            for path in sorted(source.iterdir()):
                if path.suffix in ('.py','.md'):
                    archive.write(path,f'source/{source.name}/{path.name}')


def report(folder,data):
    rows=[f"# NEXUS-092R1 — {data['status']}",'', 'Production promotion — none.',
          'Established starting point — NEXUS-092 B at stage 2048. See AUDIT.md for retrospective evidence.']
    if 'comparisons' in data:
        rows+=['',f"Selected on development — {data['selected_by_development']}.",
               f"Frontier retention — {data['retention_met']}. Fresh session exact counts — {data['cold_context']}.",
               'Human examination — unavailable.',
               '', '| Arm | Declaration | Transition | Binding | Two operations | Extended | Objective | Historical exact | Historical objective | HRL net |',
               '|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|']
        for arm,result in data['comparisons'].items():
            counts=result['counts']
            fields=[f'{counts[k][0]}/{counts[k][1]}' for k in ('declaration','transition','binding','two',
                    'extended','objective_scope','historical_exact','historical_objectives')]
            rows+=['| '+' | '.join([arm,*fields,str(result['net_gain'])])+' |']
        chosen=data['comparisons'][data['selected_by_development']]
        rows+=['','## Conclusions','',
               '1. In 092, level 4 needed at least 65% exact extended interpretations at two consecutive readings. '
               'The last reading was 0/12. Dedication to level 4 excluded levels 5 and 6.',
               '2. Window receipts show whether all competencies retained exposure and whether development '
               'stagnation persisted despite resampling.',
               f"3. Held historical counts for the selected arm are {chosen['counts']['historical_exact']} "
               f"with objective recall {chosen['counts']['historical_objectives']}. Replay and adaptive scheduling "
               'are bundled in B, so the comparison does not isolate replay causally.',
               f"4. Independent arguments across both operations — {chosen['counts']['binding']}.",
               f"5. Exact transfer to two operations and longer compositions — {chosen['counts']['two']} "
               f"and {chosen['counts']['extended']}.",
               f"6. Exact objective scope on new cases — {chosen['counts']['objective_scope']}.",
               '7. The cold by-factor breakdown measures held-out synthetic English. Independent human generalization remains unknown.',
               f"8. Native exact execution — {chosen['typed_exact']}/{data['audit_cases']}. "
               f"Paired integrated net gain over the historical interface — {chosen['net_gain']}.",
               f"9. With scoped journal reload, exact states and answers — "
               f"{data['cold_context']['exact']}/{data['cold_context']['total']}. Greeting and old conversation traces are separate.",
               '10. The results describe this checkpoint, budget and held partitions. A capacity limit or a replay-only effect '
               'would require different controls.']
    if data.get('error'):
        rows+=['','See summary.json for the failure trace.']
    with (folder/'REPORT.md').open('x',encoding='utf-8') as stream:
        stream.write('\n'.join(rows)+'\n')


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--mode',choices=('prepare','train','exam','all','interactive'),default='all')
    parser.add_argument('--device',choices=('cuda','cpu'),default='cuda')
    parser.add_argument('--updates',type=int,choices=(128,256,512,1024,2048,4096),default=4096)
    parser.add_argument('--seed',type=int,default=926703)
    parser.add_argument('--out',required=True,type=Path)
    parser.add_argument('--prepared',type=Path)
    parser.add_argument('--fit-dir',type=Path)
    parser.add_argument('--resume',type=Path)
    parser.add_argument('--resume-step',type=int,choices=(128,256,512,1024,2048,4096))
    parser.add_argument('--route',choices=('native','integrated'),default='integrated')
    parser.add_argument('--child',action='store_true',help=argparse.SUPPRESS)
    args=parser.parse_args()
    for key in ('out','fit_dir','resume','prepared'):
        path=getattr(args,key)
        if path is not None:
            path=path.resolve()
            if HERE/'runs' not in path.parents:
                parser.error(f'--{key.replace("_","-")} must be a child of NEXUS-092R1/runs')
            setattr(args,key,path)
    if args.mode in ('exam','interactive') and args.fit_dir is None:
        parser.error('This mode requires --fit-dir')
    if args.mode in ('train','exam') and args.prepared is None:
        parser.error('This mode requires --prepared')
    if args.resume and (args.prepared is None or args.mode not in ('train','all')):
        parser.error('Continuation requires the original --prepared corpus and a training mode')
    if args.resume_step and not args.resume:
        parser.error('--resume-step requires --resume')
    args.out.mkdir(parents=True,exist_ok=False)
    import json
    def emit(stage,**fields):
        line=json.dumps(dict(stage=stage,**fields),ensure_ascii=True,allow_nan=False)
        with (args.out/'diagnostics.jsonl').open('a',encoding='utf-8') as stream:
            stream.write(line+'\n')
        print(line,flush=True)

    data=dict(version='NEXUS-092R1',status='FAIL',promotion='NONE',teacher_calls=0,
              command=[sys.executable,*sys.argv])
    start=time.monotonic()
    refs=[]
    try:
        pins=protected()
        write(args.out/'manifest.json',dict(parent=str(PARENT.relative_to(ROOT)),parent_sha256=PARENT_SHA,
             protected={str(p.relative_to(ROOT)):digest for p,digest in pins.items()},
             source={p.name:sha(p) for p in HERE.iterdir() if p.suffix in ('.py','.md')}))
        from study091r4 import setup
        release,core,base,lexical,family,head=setup(args.device)
        prepared=args.prepared or args.out/'prepared'
        if args.mode=='interactive':
            from contact092 import interactive
            from exam092r1 import pick,selected
            fit=load(args.fit_dir/'training.json')
            model=selected(fit,pick(fit),core,emit)
            interactive(core,base,model,args.route,args.out,emit)
            return 0
        if args.mode=='prepare' or (args.mode=='all' and not args.prepared):
            from data092r1 import prepare
            from metrics092r1 import lexical_controls
            from train092r1 import parent
            prepare(core,prepared,emit)
            warm,_=parent(core)
            lexical_controls(warm,core,base,prepared)
            del warm
            data.update(status='PREPARED',prepared=str(prepared))
        if args.mode in ('train','all'):
            from train092r1 import fit
            data.update(fit(core,base,args,args.out,prepared,emit))
            write(args.out/'training.json',data)
            if args.prepared:
                refs.append(('prepared',prepared))
            if args.resume:
                refs.append(('prior-run',args.resume))
        if args.mode=='exam':
            from exam092r1 import examine
            data.update(examine(release,core,base,lexical,family,head,args.fit_dir,prepared,args.out,emit))
            refs=[('training',args.fit_dir),('prepared',prepared)]
        if args.mode=='all':
            del release,core,base,lexical,family,head
            gc.collect()
            import torch
            if args.device=='cuda':
                torch.cuda.empty_cache()
            child=args.out/'cold-exam'
            command=[sys.executable,'-u','-B',str(HERE/'run.py'),'--mode','exam','--device',args.device,
                     '--out',str(child),'--prepared',str(prepared),'--fit-dir',str(args.out),'--child']
            process=subprocess.run(command,cwd=ROOT,check=False)
            if (child/'summary.json').is_file():
                data.update({k:v for k,v in load(child/'summary.json').items() if k!='command'})
            data['exam_command']=command
            if process.returncode:
                raise RuntimeError(f'Cold examination process failed; inspect {child}')
        if any(sha(p)!=digest for p,digest in pins.items()):
            raise RuntimeError('A protected input changed during this run')
    except Exception:
        data.update(status='FAIL',error=traceback.format_exc())
        emit('ERROR',detail=data['error'])
    data['seconds']=time.monotonic()-start
    write(args.out/'summary.json',data)
    report(args.out,data)
    emit('DONE',status=data['status'],folder=str(args.out))
    if not args.child:
        package(args.out,refs)
    return int('error' in data)


if __name__=='__main__':
    raise SystemExit(main())
