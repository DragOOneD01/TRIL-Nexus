"""NEXUS-092 owner-run preparation, staged comparison, cold exam and contact."""

import argparse
import gc
import json
import os
from pathlib import Path
import subprocess
import sys
import time
import traceback
from zipfile import ZIP_DEFLATED, ZIP_STORED, ZipFile


HERE=Path(__file__).resolve().parent
ROOT=HERE.parent
sys.path[1:1]=[str(ROOT/name) for name in ('NEXUS-091R4','NEXUS-091R3','NEXUS-091R2','NEXUS-081R1','')]
os.environ.setdefault('CUBLAS_WORKSPACE_CONFIG',':4096:8')
from corpus091r3 import load, sha, write


def emit_to(folder):
    def emit(stage,**data):
        line=json.dumps(dict(stage=stage,**data),ensure_ascii=True,allow_nan=False)
        with (folder/'diagnostics.jsonl').open('a',encoding='utf-8') as stream:
            stream.write(line+'\n')
        print(line,flush=True)
    return emit


def verify(folder):
    from train092 import PARENT,PARENT_SHA
    r4=ROOT/'NEXUS-091R4/manifest.json'
    parent_files=load(r4)['files']
    for path, digest in parent_files.items():
        if sha(ROOT/path)!=digest:
            raise ValueError(f'Protected input differs from its manifest: {path}')
    if sha(PARENT)!=PARENT_SHA:
        raise ValueError(f'Common starting checkpoint differs from its pinned digest: {PARENT}')
    write(folder/'source-manifest.json',dict(parent=str(PARENT.relative_to(ROOT)),parent_sha256=PARENT_SHA,
        historical_manifest_sha256=sha(r4),historical_sources=parent_files,
        source={p.name:sha(p) for p in HERE.iterdir() if p.suffix in ('.py','.md')}))


def prepare(core, folder, emit):
    from audit092 import audit
    from curriculum092 import corpus, inventory, normalize, original_rows, pattern
    from holdout092 import partition
    folder.mkdir()
    dev,exam=partition()
    original=original_rows()
    excluded={normalize(r['text']) for r in [*dev,*exam]}
    counts=inventory(original)
    write(folder/'curriculum-inventory.json',counts)
    audit(core,original,dev,folder,emit)
    corpus(core,folder,counts,emit,excluded)
    write(folder/'development.json',dev)
    write(folder/'exam.json',exam)
    data=load(folder/'curriculum.json')
    train_sequences={pattern(r) for r in [*data['original'],*data['mechanical']]}
    test_sequences={pattern(r) for r in exam}
    seal=dict(development=sha(folder/'development.json'),exam=sha(folder/'exam.json'),
              development_cases=len(dev),exam_cases=len(exam),
              original_and_recomposed_literal_overlap=0,
              shared_operation_sequences=sorted(train_sequences&test_sequences),
              withheld_operation_sequences=sorted(test_sequences-train_sequences),
              depths=dict(exam=sorted({len(r['operations']) for r in exam}),
                          dev=sorted({len(r['operations']) for r in dev})),
              isolation='Distinct names, objects, combinations and authored constructions; shared operation families.',
              independent_human='UNAVAILABLE')
    write(folder/'split-seal.json',seal)
    emit('PREPARED',folder=str(folder),**seal)


def package(folder, references):
    with ZipFile(folder/'results.zip','x',ZIP_DEFLATED,compresslevel=5) as archive:
        for label,target in [('run',folder),*references]:
            for path in sorted(target.rglob('*')):
                if path.is_file() and path.suffix!='.zip':
                    arc=f'{label}/'+path.relative_to(target).as_posix()
                    archive.write(path,arc,compress_type=ZIP_STORED if path.suffix=='.pt' else ZIP_DEFLATED)
        for path in sorted(HERE.iterdir()):
            if path.suffix in ('.py','.md'):
                archive.write(path,'source/NEXUS-092/'+path.name)


def save_report(folder,result):
    rows=[f"# NEXUS-092 — {result['status']}",'',
          f"External teacher calls observed in this run path — {result['teacher_calls']}.",
          'Production promotion — none.']
    if 'arms' in result and 'parent' in result:
        rows += ['',f"Development-selected arm — {result['selected_by_development']}.",
                 f"Cold synthetic examples — {result['exam_total']}. Independent human examination — unavailable.",
                 f"Historical exact cases — {result['historical_exact']}. Retention — {result['retention_met']}.",
                 '', '| Arm | Declaration | Transition | Two-op binding | Exact two-op | Extended | Objective | Added / lost |',
                 '|---|---:|---:|---:|---:|---:|---:|---:|']
        for name,arm in result['arms'].items():
            v=arm['values']
            measures=' | '.join(f'{v[k]:.1%}' for k in ('declaration','transition','independent_binding','two','extended','objective'))
            rows.append(f"| {name} | {measures} | {len(arm['newly_solved'])} / {len(arm['regressed'])} |")
        a,b,c=(result['arms'][arm] for arm in 'ABC')
        rows += ['', '## Research questions', '',
            f"1. Independent bindings, parent / A / B / C — {result['parent']['independent_binding']:.1%} / "
            + ' / '.join(f"{r['values']['independent_binding']:.1%}" for r in (a,b,c)) + '.',
            '2. Initialization versus transitions — see operation confusion by position and family in the detailed results.',
            f"3. Curriculum comparison, exact two-op B versus A — {b['values']['two']:.1%} versus {a['values']['two']:.1%}. "
            'This comparison includes exposure to recomposed material.',
            f"4. Added pointer supervision, exact two-op C versus B — {c['values']['two']:.1%} versus {b['values']['two']:.1%}.",
            '5. Longer compositions — compare the extended column with the parent in summary.json.',
            '6. Cold reload — the table comes from a distinct Python process using the development selections.',
            '7. Contribution to HRL — added and lost counts use the paired historical route. Historical fallback is counted separately.',
            '8. Generalization evidence covers held-out synthetic English. Independent human generalization remains unknown.',
            '9. The representation audit measures what the original interfaces can encode. Forced-prefix and free-running '
            'gaps localize failures. This budget cannot establish a learning-capacity limit.']
    if result.get('error'):
        rows += ['', 'Failure details are in summary.json and diagnostics.jsonl.']
    with (folder/'REPORT.md').open('x',encoding='utf-8') as handle:
        handle.write('\n'.join(rows)+'\n')


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--mode',choices=('prepare','train','exam','all','interactive'),default='all')
    parser.add_argument('--device',choices=('cpu','cuda'),default='cuda')
    parser.add_argument('--out',required=True,type=Path)
    parser.add_argument('--prepared',type=Path)
    parser.add_argument('--fit-dir',type=Path)
    parser.add_argument('--resume',type=Path)
    parser.add_argument('--updates',type=int,choices=(128,256,512,1024,2048,4096),default=2048)
    parser.add_argument('--seed',type=int,default=920113)
    parser.add_argument('--route',choices=('native','integrated'),default='integrated')
    parser.add_argument('--child',action='store_true',help=argparse.SUPPRESS)
    args=parser.parse_args()
    runs=HERE/'runs'
    for name in ('out','prepared','fit_dir','resume'):
        path=getattr(args,name)
        if path is not None:
            path=path.resolve()
            if runs not in path.parents:
                parser.error(f'--{name.replace("_","-")} must be a child of {runs}')
            setattr(args,name,path)
    if args.mode in ('exam','interactive') and not args.fit_dir:
        parser.error('This mode requires --fit-dir')
    if args.mode in ('exam','train') and not args.prepared:
        parser.error('This mode requires --prepared')
    if args.resume and (args.mode not in ('all','train') or not args.prepared):
        parser.error('Continuation requires the original --prepared corpus')
    if args.resume and load(args.resume/'training.json')['updates']>=args.updates:
        parser.error('Continuation budget must exceed the completed update count')
    args.out.mkdir(parents=True,exist_ok=False)
    emit=emit_to(args.out)
    result=dict(version='NEXUS-092',status='FAIL',promotion='NONE',teacher_calls=0,
                command=[sys.executable,*sys.argv])
    start=time.monotonic()
    references=[]
    try:
        verify(args.out)
        from study091r4 import setup
        release,core,base,lexical,family,head=setup(args.device)
        prepared=args.prepared or args.out/'prepared'
        if args.mode=='interactive':
            from contact092 import interactive
            from examine092 import pinned_model
            selected=pinned_model(args.fit_dir,core,emit)
            interactive(core,base,selected,args.route,args.out,emit)
            return 0
        if args.mode=='prepare' or (args.mode=='all' and not args.prepared):
            prepare(core,prepared,emit)
            result.update(status='PREPARED',prepared=str(prepared))
        if args.mode in ('all','train'):
            from train092 import training
            result.update(training(core,base,args,args.out,prepared,emit))
            result.update(training_pid=os.getpid(),exam_sha256=load(prepared/'split-seal.json')['exam'])
            write(args.out/'training.json',result)
        if args.mode=='exam':
            from examine092 import examine
            references=[('fit',args.fit_dir),('prepared',prepared)]
            result.update(examine(release,core,base,lexical,family,head,args.fit_dir,prepared,args.out,emit))
        if args.mode=='all':
            del release,core,base,lexical,family,head
            gc.collect()
            import torch
            if args.device=='cuda':
                torch.cuda.empty_cache()
            child=args.out/'cold-exam'
            command=[sys.executable,'-u','-B',str(HERE/'run.py'),'--mode','exam','--device',args.device,
                     '--out',str(child),'--prepared',str(prepared),'--fit-dir',str(args.out)]
            code=subprocess.run([*command,'--child'],cwd=ROOT,check=False).returncode
            if (child/'summary.json').is_file():
                result.update(load(child/'summary.json'))
                result.update(command=[sys.executable,*sys.argv],exam_command=command)
            if code:
                raise RuntimeError(f'Cold exam process returned {code}; see {child}')
        if args.mode in ('all','train') and args.prepared:
            references.append(('prepared',prepared))
        if args.resume:
            references.append(('prior-fit',args.resume))
    except Exception:
        result.update(status='FAIL',error=traceback.format_exc())
        emit('ERROR',detail=result['error'])
    result['seconds']=time.monotonic()-start
    write(args.out/'summary.json',result)
    save_report(args.out,result)
    emit('DONE',status=result['status'],folder=str(args.out))
    if not args.child:
        package(args.out,references)
    return int('error' in result)


if __name__=='__main__':
    raise SystemExit(main())
