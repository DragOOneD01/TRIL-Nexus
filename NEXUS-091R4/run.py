"""Operation discrimination, semantic completeness and frozen Frontier diagnostics."""

import argparse
import json
from pathlib import Path
import subprocess
import sys
import time
import traceback
from zipfile import ZIP_DEFLATED, ZipFile


HERE=Path(__file__).resolve().parent
ROOT=HERE.parent
sys.path[1:1]=[str(ROOT/name) for name in ('NEXUS-091R3','NEXUS-091R2','NEXUS-081R1','')]
from corpus091r3 import load,sha,write


def emit_to(folder):
    def emit(stage,**data):
        line=json.dumps(dict(stage=stage,**data),ensure_ascii=True,allow_nan=False,separators=(',',':'))
        with (folder/'diagnostics.jsonl').open('a',encoding='utf-8',newline='\n') as stream:
            stream.write(line+'\n')
        print(line,flush=True)
    return emit


def verify():
    manifest=load(HERE/'manifest.json')
    for path,expected in manifest['files'].items():
        if sha(ROOT/path)!=expected:
            raise ValueError(f'Protected input changed: {path}')
    return manifest


def package(folder):
    with ZipFile(folder/'results.zip','x',ZIP_DEFLATED,compresslevel=5) as zip:
        for path in sorted(folder.rglob('*')):
            if path.is_file() and path.suffix!='.zip':
                zip.write(path,'run/'+path.relative_to(folder).as_posix())
        for path in sorted(HERE.iterdir()):
            if path.is_file():
                zip.write(path,'source/NEXUS-091R4/'+path.name)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--mode',choices=('train','exam','all','interactive'),default='all')
    parser.add_argument('--device',choices=('cpu','cuda'),default='cuda')
    parser.add_argument('--out',required=True,type=Path)
    parser.add_argument('--audit',type=Path,default=HERE/'runs/phase-a-v1/phase-a.json')
    parser.add_argument('--fit-dir',type=Path)
    parser.add_argument('--checkpoint',type=Path)
    parser.add_argument('--resume',type=Path)
    parser.add_argument('--seed',type=int,default=91401)
    parser.add_argument('--arms',choices=('ABC','AB','AC'),default='ABC')
    parser.add_argument('--max-updates',type=int,choices=(128,256,512,1024),default=1024)
    args=parser.parse_args()
    for key in ('out','audit','fit_dir','checkpoint','resume'):
        if getattr(args,key) is not None:
            setattr(args,key,getattr(args,key).resolve())
    if not args.out.is_relative_to(HERE/'runs'):
        parser.error('--out must lie inside NEXUS-091R4/runs')
    if args.mode=='exam' and not args.fit_dir:
        parser.error('--mode exam requires --fit-dir')
    if args.mode=='interactive' and not args.checkpoint:
        parser.error('--mode interactive requires --checkpoint')
    if args.resume and args.max_updates!=1024:
        parser.error('Resume continues the common 512-step stage to 1024')
    verify()
    args.out.mkdir(parents=True,exist_ok=False)
    from study091r4 import setup,study
    if args.mode=='interactive':
        from evaluate091r4 import interactive
        return interactive(args,setup,emit_to(args.out))
    started=time.monotonic()
    result=dict(version='NEXUS-091R4',status='FAIL',promotion='NONE',teacher_calls=0,
                command=[sys.executable,*sys.argv])
    try:
        if args.mode in ('train','all'):
            _,core,base,_,_,_=setup(args.device)
            result.update(study(args.out,core,base,args,emit_to(args.out)))
            write(args.out/'training.json',result)
            if args.mode=='all':
                import gc
                import torch
                del core,base
                gc.collect()
                if args.device=='cuda':
                    torch.cuda.empty_cache()
                cold=args.out.with_name(args.out.name+'-cold')
                subprocess.run([sys.executable,'-u','-B',str(__file__),'--mode','exam','--device',args.device,
                    '--fit-dir',str(args.out),'--out',str(cold)],cwd=ROOT,check=True)
                result['cold_report']=str(cold/'summary.json')
                result['status']=load(cold/'summary.json')['status']
        else:
            from evaluate091r4 import examine
            result.update(examine(args,setup,emit_to(args.out)))
    except KeyboardInterrupt:
        result['status']='INTERRUPTED'
    except Exception:
        result['error']=traceback.format_exc()
        print(result['error'],flush=True)
    result['elapsed_seconds']=round(time.monotonic()-started,3)
    write(args.out/'summary.json',result)
    package(args.out)
    print(result['status'],args.out,flush=True)
    return int(bool(result.get('error')))


if __name__=='__main__':
    raise SystemExit(main())
