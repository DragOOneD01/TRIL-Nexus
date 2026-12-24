"""NEXUS-093 owner-run preflight, one training trajectory, cold exam and contact."""

import argparse
import gc
import json
import os
from pathlib import Path
import subprocess
import sys
import time
import traceback
from zipfile import ZIP_DEFLATED,ZIP_STORED,ZipFile


HERE=Path(__file__).resolve().parent
ROOT=HERE.parent
sys.path[1:1]=[str(ROOT/p) for p in ('NEXUS-092R1','NEXUS-092','NEXUS-091R4','NEXUS-091R3',
                                     'NEXUS-091R2','NEXUS-081R1','')]
os.environ.setdefault('CUBLAS_WORKSPACE_CONFIG',':4096:8')
from cognition093 import PARENT,PARENT_SHA,R1,R1_REPORT,inventory
from corpus091r3 import load,sha,write


def protected():
    selection=load(R1/'training.json')['arms']['C']['selected']
    if selection['sha256']!=PARENT_SHA or selection['step']!=512:
        raise ValueError('R1 development selection for C is not step 512')
    manifest=load(R1/'manifest.json')
    if sha(R1/'manifest.json')!='d1f9ae70a2998a124874dc31415a49e818fe03592833a39c4cdd374ad78b0c90':
        raise ValueError('Protected R1 source manifest changed')
    pins={ROOT/name:digest for name,digest in manifest['protected'].items()}
    pins.update({ROOT/'NEXUS-092R1'/name:digest for name,digest in manifest['source'].items()})
    pins.update({PARENT:PARENT_SHA})
    for path in (R1_REPORT,R1/'training.json',PARENT.with_suffix('.sha256'),ROOT/'AGENTS.md',
                 ROOT/'NEXUS-087/dialogue087.py',ROOT/'nexus010.py',ROOT/'NEXUS-090R1/access090r1.py'):
        pins[path]=sha(path)
    verify(pins)
    return pins


def verify(pins):
    for path,digest in pins.items():
        if sha(path)!=digest:
            raise ValueError(f'Protected input differs: {path}')


def archive(folder,references):
    with ZipFile(folder/'results.zip','x',ZIP_DEFLATED,compresslevel=5) as zip:
        for prefix,source in [('run',folder),*references]:
            for path in sorted(source.rglob('*')):
                if path.is_file() and path.suffix!='.zip':
                    zip.write(path,prefix+'/'+path.relative_to(source).as_posix(),
                              compress_type=ZIP_STORED if path.suffix=='.pt' else ZIP_DEFLATED)
        for path in HERE.iterdir():
            if path.suffix in ('.py','.md'):
                zip.write(path,'source/NEXUS-093/'+path.name)


def log(folder,display):
    def emit(stage,**fields):
        line=json.dumps(dict(stage=stage,**fields),ensure_ascii=True,allow_nan=False)
        with (folder/'diagnostics.jsonl').open('a',encoding='utf-8') as stream:
            stream.write(line+'\n')
        if display:
            print(line,flush=True)
    return emit


def report(folder,data):
    lines=[f"# NEXUS-093 — {data['status']}",'','Production promotion — none.',
           'Parent linguistic candidate — 092R1 C, development-selected step 512.']
    if 'families' in data:
        lines+=['','| Cold examination family | Semantic | Grounded | Total |',
                '|---|---:|---:|---:|']
        for kind,counts in data['families'].items():
            lines.append(f"| {kind} | {counts['semantic']} | {counts['grounded']} | {counts['total']} |")
        lines+=['',f"General grounded response rate — {data['general_grounded_rate']:.1%}.",
                f"Dynamic gates — {data['dynamic']}.",
                'See summary.json for Frontier and linguistic retention and per-case reports for route/provenance.',
                'Human independent examination — unavailable.']
    if data.get('error'):
        lines+=['','See summary.json for the blocking error.']
    with (folder/'REPORT.md').open('x',encoding='utf-8') as stream:
        stream.write('\n'.join(lines)+'\n')


def checkpoint(core,fit):
    from train093 import restore
    result=load(fit/'training.json')
    picked=result['selection']
    if result['status']!='TRAINED_DIAGNOSTIC':
        raise ValueError('A development-selected checkpoint is required')
    model,_=restore(Path(picked['path']),core,picked['sha256'])
    return model.eval()


def interactive(core,base,args,emit):
    from cognition093 import Contact
    model=checkpoint(core,args.fit_dir)
    dialog=Contact(core,base,args.session or args.out/'dialogue',inventory(),model,args.route)
    while True:
        try:
            text=input('You > ').strip()
        except (EOFError,KeyboardInterrupt):
            break
        if text.casefold() in ('/quit','quit','exit'):
            break
        if text:
            event=dialog.speak(text)
            emit('TURN',**{k:v for k,v in event.items() if k!='stage'})
            print('TRIL > '+event['response'],flush=True)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--mode',choices=('all','preflight','train','exam','interactive','reopen'),default='all')
    parser.add_argument('--device',choices=('cuda','cpu'),default='cuda')
    parser.add_argument('--updates',type=int,choices=(128,256,512,1024,2048),default=2048)
    parser.add_argument('--seed',type=int,default=930031)
    parser.add_argument('--out',type=Path,required=True)
    parser.add_argument('--prepared',type=Path)
    parser.add_argument('--fit-dir',type=Path)
    parser.add_argument('--resume',type=Path)
    parser.add_argument('--session',type=Path)
    parser.add_argument('--query',help=argparse.SUPPRESS)
    parser.add_argument('--route',choices=('native','integrated'),default='integrated')
    parser.add_argument('--debug',action='store_true')
    parser.add_argument('--child',action='store_true',help=argparse.SUPPRESS)
    args=parser.parse_args()
    for key in ('out','fit_dir','prepared','resume','session'):
        item=getattr(args,key)
        if item is not None:
            path=item.resolve()
            if HERE/'runs' not in path.parents:
                parser.error(f'--{key.replace("_","-")} must be a child of NEXUS-093/runs')
            setattr(args,key,path)
    if args.mode in ('exam','interactive','reopen') and args.fit_dir is None:
        parser.error('This mode requires --fit-dir')
    if args.mode in ('exam','train') and args.prepared is None:
        parser.error('This mode requires --prepared')
    from study091r4 import setup
    if args.mode=='reopen':
        if args.session is None or not args.query:
            parser.error('Reopening requires a session and a query')
        from cognition093 import Contact
        _,core,base,_,_,_=setup(args.device)
        dialogue=Contact(core,base,args.session,inventory(),checkpoint(core,args.fit_dir))
        write(args.out,dict(pid=os.getpid(),event=dialogue.speak(args.query)))
        return 0
    args.out.mkdir(parents=True,exist_ok=False)
    emit=log(args.out,args.mode!='interactive' or args.debug)
    result=dict(version='NEXUS-093',status='FAIL',promotion='NONE',teacher_calls=0,
                command=[sys.executable,*sys.argv])
    start=time.monotonic()
    refs=[]
    try:
        pins=protected()
        write(args.out/'manifest.json',dict(parent=str(PARENT.relative_to(ROOT)),parent_sha256=PARENT_SHA,
             protected={str(p.relative_to(ROOT)):digest for p,digest in pins.items()},
             source={p.name:sha(p) for p in HERE.iterdir() if p.suffix in ('.py','.md')}))
        release,core,base,lexical,family,head=setup(args.device)
        if args.mode=='interactive':
            interactive(core,base,args,emit)
            verify(pins)
            return 0
        write(args.out/'competencies.json',inventory())
        prepared=args.prepared or args.out/'prepared'
        if args.prepared:
            refs.append(('prepared',prepared))
        if args.mode in ('all','preflight','train'):
            if not args.prepared:
                from lessons093 import prepare
                prepare(prepared)
            from exam093 import preflight
            preflight(core,base,args.out,prepared,emit)
            result.update(status='PREFLIGHT_ONLY',prepared=str(prepared))
        if args.mode in ('all','train'):
            from train093 import fit
            result.update(fit(core,args.out,prepared,args,emit))
            write(args.out/'training.json',result)
        if args.mode=='exam':
            from exam093 import examine
            result.update(examine(release,core,base,lexical,family,head,args.out,args.fit_dir,prepared,emit))
            refs.append(('fit',args.fit_dir))
        if args.mode=='all':
            del release,core,base,lexical,family,head
            gc.collect()
            import torch
            if args.device=='cuda':
                torch.cuda.empty_cache()
            cold=args.out/'cold-exam'
            command=[sys.executable,'-u','-B',str(HERE/'run.py'),'--mode','exam','--device',args.device,
                     '--fit-dir',str(args.out),'--prepared',str(prepared),'--out',str(cold),'--child']
            proc=subprocess.run(command,cwd=ROOT,check=False)
            if (cold/'summary.json').is_file():
                result.update({k:v for k,v in load(cold/'summary.json').items() if k!='command'})
            result['cold_command']=command
            if proc.returncode:
                raise RuntimeError(f'Cold examination failed. See {cold}')
        verify(pins)
    except Exception:
        result.update(status='FAIL',error=traceback.format_exc())
        emit('ERROR',detail=result['error'])
    result['seconds']=time.monotonic()-start
    write(args.out/'summary.json',result)
    report(args.out,result)
    emit('DONE',status=result['status'],folder=str(args.out))
    if not args.child:
        archive(args.out,refs)
    return int('error' in result)


if __name__=='__main__':
    raise SystemExit(main())
