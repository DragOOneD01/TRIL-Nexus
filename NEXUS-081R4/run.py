"""Owner-run NEXUS-081R4 frozen recovery and baseline diagnostics."""
import argparse
from datetime import datetime,timezone
import importlib.util
import json
from pathlib import Path
import sys
import time
import traceback
from zipfile import ZipFile,ZIP_DEFLATED

import torch

HERE=Path(__file__).resolve().parent
sys.path[1:1]=[str(HERE.parent/x) for x in ('NEXUS-081R3','NEXUS-081R2','NEXUS-081R1')]
from bridge081 import Cognitive, ROOT, file_hash, write
from decoder081r4 import Session, prefix_probe
from diagnostics081r2 import read
from exam081r3 import edition
from examiner081 import same
from grading081r4 import baseline_grades, recovery_grades
from recover081r4 import ARMS, assess, prepare
from translator081 import Translator

VERSION='NEXUS-081R4'
MANIFEST=read(HERE/'parent_manifest.json')
BASELINE=ROOT/MANIFEST['baseline_run']


def frozen_model(cognitive,arm):
    path=ROOT/MANIFEST['selected'][arm]
    if path.with_suffix('.sha256').read_text(encoding='ascii').strip()!=MANIFEST['artifacts'][MANIFEST['selected'][arm]]:
        raise ValueError('Pinned checkpoint has an invalid SHA companion')
    state=torch.load(path,map_location='cpu',weights_only=True)
    identity=(state['version'],state['arm'],state['step'])
    if identity!=('NEXUS-081R3-R1',arm,512 if arm=='control' else 640):
        raise ValueError('Unexpected frozen translator identity')
    model=Translator(state['vocabulary'],cognitive.engine.academy).to(cognitive.rt.d)
    model.load_state_dict(state['model'])
    model.eval().requires_grad_(False)
    if sum(p.numel() for p in model.parameters())!=394030:
        raise ValueError('Translator parameter count differs from the frozen baseline')
    return model


def sealed(name):
    expected=read(HERE/'independent_exam_manifest.json')['sha256'][name]
    path=HERE/name
    if file_hash(path)!=expected:
        raise ValueError('Independent examination seal mismatch: '+name)
    return read(path)


def baseline(cognitive,folder,report):
    report['cohorts']={}
    for cohort in ('historical','synthetic'):
        rows=edition(cohort)
        archived=read(BASELINE/cohort/'translation_and_cycle_traces.json')
        if {r['id'] for r in archived}!={r['id'] for r in rows} or len(archived)!=len(rows)*2*5:
            raise ValueError('Archived baseline predictions do not cover the sealed case and condition IDs')
        grades=baseline_grades(rows,archived,cognitive)
        write(folder/f'{cohort}-saved-predictions-grades.json',grades)
        report['cohorts'][cohort]=dict(cases=len(rows),source=str(BASELINE/cohort),
                                      native_reference_recomputed=cognitive is not None,counts=grades['counts'])
    report['status']='MEASURED_SAVED_PREDICTIONS'


@torch.no_grad()
def recovery(cognitive,model,folder,args,report):
    requests=[r for r in sealed('recovery_public.json') if r['cohort']==args.cohort]
    write(folder/'inference_public.json',requests)
    outputs=[]
    decoded={}
    for i,request in enumerate(requests):
        if i%4==0:
            print(f"{args.cohort} {i}/{len(requests)}",flush=True)
        started=time.monotonic()
        prepared=prepare(model,request)
        setup_seconds=time.monotonic()-started
        alternate=next((x for x in (requests[(i+j)%len(requests)] for j in range(1,len(requests)))
                        if x['facts'] and x['facts']!=request['facts']),None)
        for arm in ARMS:
            trace=assess(cognitive,request,prepared,arm,shuffled_source=alternate)
            result=tuple(tuple(f) for f in trace['native']['outputs'])
            if result not in decoded:
                decoded[result]=model.reverse(result).get('text')
            trace['realization']=decoded[result]
            outputs.append(dict(id=request['id'],arm=arm,setup_seconds=setup_seconds,trace=trace))
    write(folder/'sealed_recovery_predictions.json',outputs)
    private=sealed('recovery_private.json')
    grades=recovery_grades(cognitive,requests,private,outputs)
    write(folder/'recovery_grades.json',grades)
    report.update(status='MEASURED_FROZEN_RECOVERY',cohort=args.cohort,counts=grades['counts'],
                  scoped_gates=grades['scoped_gates'],
                  proposal_budget=3,feedback_budget=1,human_cases=0)
    return outputs


def restoration(cognitive,model,folder,args,report):
    previous=args.previous.resolve()
    if not previous.is_relative_to(HERE/'runs') or previous.name!='summary.json':
        raise ValueError('Use the summary.json from a completed recovery run in this release')
    prior=read(previous)
    state=(prior['status'],prior.get('cohort'),prior.get('translator_arm'),prior['device'])
    if state!=('MEASURED_FROZEN_RECOVERY',args.cohort,args.arm,args.device):
        raise ValueError('Recovery settings do not match the previous run')
    before=read(previous.parent/'sealed_recovery_predictions.json')
    after=recovery(cognitive,model,folder,args,report)
    def key(rows):
        return {(r['id'],r['arm']):(r['trace']['selected_status'],r['trace']['used_frames'],
                                  r['trace'].get('realization')) for r in rows}
    old,new=key(before),key(after)
    changed=[list(k) for k in sorted(old.keys()|new.keys()) if old.get(k)!=new.get(k)]
    report.update(restored_from=str(previous),fresh_process_changes=changed,
                  fresh_process_cells=len(old),status='MEASURED_FRESH_RESTORE')


@torch.no_grad()
def prefix_diagnostic(model,folder,report):
    rows=[]
    for row in edition('historical'):
        session=Session.open(model,row['text'])
        if session is None:
            continue
        free=session.extend()
        diagnostic=prefix_probe(session,row['graph'])
        if diagnostic:
            fork=diagnostic['fork']+1
            clean=diagnostic['gold_prefix_resume']
            corrupt=diagnostic['one_error_resume']
            expected=session.ids_for(row['graph'])
            diagnostic.update(clean_suffix_exact=clean['ids'][fork:]==expected[fork:],
                              corrupt_suffix_exact=corrupt['ids'][fork:]==expected[fork:],
                              free_exact=same(free['frames'],row['graph']))
        rows.append(dict(id=row['id'],family=row['family'],free=free,diagnostic=diagnostic,
                         free_exact=same(free['frames'],row['graph'])))
    write(folder/'prefix_controls.json',rows)
    eligible=[r['diagnostic'] for r in rows if r['diagnostic']]
    report.update(status='MEASURED_DIAGNOSTIC',total=len(rows),eligible=len(eligible),
                  autonomous_exact=sum(r['free_exact'] for r in rows),
                  clean_suffix_exact=sum(r['clean_suffix_exact'] for r in eligible),
                  corrupt_suffix_exact=sum(r['corrupt_suffix_exact'] for r in eligible))


def measure_resources():
    spec=importlib.util.spec_from_file_location('r4_history_resources',ROOT/'NEXUS-077/reproduce.py')
    module=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.resource_peak()


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--mode',required=True,choices=('baseline-saved','baseline','recovery','restoration','prefix','retention'))
    parser.add_argument('--device',choices=('cuda','cpu'),default='cuda')
    parser.add_argument('--arm',choices=('control','progressive'),default='progressive')
    parser.add_argument('--cohort',choices=('controlled','natural'),default='natural')
    parser.add_argument('--previous',type=Path)
    args=parser.parse_args()
    if (args.mode=='restoration')!=(args.previous is not None):
        parser.error('--previous is required only in restoration mode')
    folder=HERE/'runs'/f'{args.mode}-{datetime.now(timezone.utc):%Y%m%dT%H%M%S}-{time.time_ns()}'
    folder.mkdir(parents=True,exist_ok=False)
    report=dict(version=VERSION,mode=args.mode,status='BLOCKED',promotion='PENDING',optimizer_updates=0,
                human_exam='UNAVAILABLE',command=[sys.executable,*sys.argv],device=args.device)
    begin=time.monotonic()
    before={}
    try:
        for path,digest in MANIFEST['artifacts'].items():
            if file_hash(ROOT/path)!=digest:
                raise ValueError('Protected dependency mismatch: '+path)
        before={str(ROOT/p):digest for p,digest in MANIFEST['artifacts'].items()}
        cognitive=None if args.mode=='baseline-saved' else Cognitive(args.device)
        if cognitive is not None:
            before.update(cognitive.rt.paths)
        if args.mode in ('baseline','baseline-saved'):
            baseline(cognitive,folder,report)
        elif args.mode=='retention':
            from native_stages081 import retention
            retention(cognitive,folder,args,report)
        else:
            model=frozen_model(cognitive,args.arm)
            report.update(translator_arm=args.arm,translator_parameters=394030)
            initial=cognitive.engine.hash_model(model)
            if args.mode=='recovery':
                recovery(cognitive,model,folder,args,report)
            elif args.mode=='restoration':
                restoration(cognitive,model,folder,args,report)
            else:
                prefix_diagnostic(model,folder,report)
            report['translator_weights_unchanged']=initial==cognitive.engine.hash_model(model)
            if not report['translator_weights_unchanged']:
                report['status']='BLOCKED'
        if cognitive is not None:
            engine=cognitive.engine
            report['native_weights_unchanged']=all(engine.hash_model(m)==cognitive.rt.before[k]
                                                      for k,m in cognitive.rt.allmodels.items())
            report['academy_and_epistemic_unchanged']=engine.extra_before==[
                engine.hash_model(m) for m in (engine.academy.model,engine.verifier)]
            if not (report['native_weights_unchanged'] and report['academy_and_epistemic_unchanged']):
                report['status']='BLOCKED'
    except Exception as exc:
        report.update(status='BLOCKED',error=str(exc),traceback=traceback.format_exc())
        print(report['traceback'],file=sys.stderr)
    finally:
        if before:
            changed=[p for p,digest in before.items() if not Path(p).is_file() or file_hash(Path(p))!=digest]
            write(folder/'integrity.json',dict(before=before,changed=changed))
            report['parent_integrity']='FAIL' if changed else 'UNCHANGED'
            if changed:
                report['status']='BLOCKED'
        report.update(elapsed_seconds=time.monotonic()-begin,**measure_resources())
        if torch.cuda.is_available():
            report.update(cuda_peak_allocated=torch.cuda.max_memory_allocated(),
                          cuda_peak_reserved=torch.cuda.max_memory_reserved())
        write(folder/'summary.json',report)
        with ZipFile(folder/'report.zip','x',ZIP_DEFLATED,compresslevel=4) as archive:
            for path in sorted(folder.rglob('*')):
                if path.is_file() and path.name!='report.zip':
                    archive.write(path,'run/'+path.relative_to(folder).as_posix())
            for path in sorted(HERE.iterdir()):
                if path.is_file() and path.suffix in ('.md','.py','.json'):
                    archive.write(path,'source/'+path.name)
        print(report['status'],folder,flush=True)
    return int(report['status']=='BLOCKED')


if __name__=='__main__':
    sys.exit(main())
