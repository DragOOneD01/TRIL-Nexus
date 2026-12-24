"""Owner-run NEXUS-083R2-ACADEMY experiment."""

import argparse
from pathlib import Path
import subprocess
import sys
import time
from zipfile import ZipFile,ZIP_DEFLATED

from academy_io import HERE,ROOT,VERSION,protect,check,read,write,digest


def metrics_at(arm, summary):
    step=int(Path(summary['selected']).stem.rsplit('-',1)[1])
    return read(arm/f'dev-{step:06}.json')['metrics']


def leakage_check(corpus):
    seal=read(corpus/'final_exam/seal.json')
    for path,sha in seal['sha256'].items():
        if digest(corpus/'final_exam'/path)!=sha:
            raise ValueError(f'Final examination seal was altered: {path}')
    return seal


def compare(args,device,data):
    import torch
    from academy_train import cache_references,run_arm,performance
    from academy_objectives import load_model,TeachingHeads
    args.run.mkdir(parents=True,exist_ok=False)
    if device.type=='cuda':
        torch.cuda.reset_peak_memory_stats(device)
    torch.manual_seed(83131)
    base=load_model(device)
    heads=TeachingHeads(base.width).to(device)
    baseline=data.language_eval(base,heads,'dev',args.batch)
    write(args.run/'baseline_dev.json',baseline)
    del base,heads
    cache=cache_references(args.run,data.rel[:384],device)
    results={}
    for method in ('control','experimental'):
        result=run_arm(args.run/method,data,device,method,args.updates,args.batch,args.eval_every,cache,baseline)
        if result is None:
            print('Pilot paused. Use resume with the original pilot directory and budget.')
            return
        results[method]=result
    finish_comparison(args.run,baseline,results)


def finish_comparison(folder,baseline,results):
    from academy_train import performance
    original=performance(baseline)
    c,x=(results[k]['best_dev'] for k in ('control','experimental'))
    components={}
    recommend=False
    if c is not None and x is not None:
        control=metrics_at(folder/'control',results['control'])
        experiment=metrics_at(folder/'experimental',results['experimental'])
        def summarize(metric,field):
            return sum(axis.get(field,0) for axis in metric['axes'].values())
        components=dict(
            dev_composite_advantage=x-c,
            baseline_composite_advantage=x-original,
            experiment_unsupported=summarize(experiment,'unsupported'),
            control_unsupported=summarize(control,'unsupported'),
            experiment_contextual_same_form=summarize(experiment,'contextual_same_form'),
            experiment_lexical_same_form=summarize(experiment,'lexical_same_form'))
        recommend=(x-c>=.015 and x>original
                   and components['experiment_unsupported']<=components['control_unsupported'])
    result=dict(version=VERSION,status='INTENSIVE_READY' if recommend else 'HOLD_AFTER_PILOT',
                chosen='experimental' if recommend else None,control_dev=c,experimental_dev=x,baseline_dev=original,
                components=components,matched_budgets=True,promotion='PENDING',phase_f='PENDING')
    write(folder/'summary.json',result)
    print(result['status'],flush=True)


def selected(folder):
    current=read(folder/'summary.json')
    if not current['selected']:
        raise ValueError(f'No checkpoint cleared retention at {folder}')
    checkpoint=folder/current['selected']
    if digest(checkpoint)!=current['selected_sha256']:
        raise ValueError('Selected checkpoint altered')
    return checkpoint


def intensive(args,device,data,resume=False):
    import torch
    from academy_train import run_arm
    decision=read(args.pilot/'summary.json')
    if decision['status']!='INTENSIVE_READY':
        raise ValueError('The bounded comparison did not support intensive continuation. See its saved summary.')
    checkpoint=selected(args.pilot/decision['chosen'])
    cache=read(args.pilot/'native_training_references.json')['verified']
    baseline=read(args.pilot/'baseline_dev.json')
    initial=torch.load(checkpoint,map_location='cpu',weights_only=True)
    run_arm(args.run,data,device,decision['chosen'],args.updates,args.batch,args.eval_every,cache,baseline,
            initial=initial,resume=resume,patience=3)


def resume_pilot(args,device,data):
    from academy_train import run_arm
    baseline=read(args.run/'baseline_dev.json')
    cache=read(args.run/'native_training_references.json')['verified']
    results={}
    for method in ('control','experimental'):
        folder=args.run/method
        if (folder/'summary.json').exists():
            results[method]=read(folder/'summary.json')
        else:
            snapshot=folder.exists() and any(folder.glob('step-*.pt'))
            if folder.exists() and not snapshot:
                raise ValueError('This pilot arm has no persisted optimizer state')
            results[method]=run_arm(folder,data,device,method,args.updates,args.batch,args.eval_every,cache,
                                    baseline,resume=snapshot)
            if results[method] is None:
                return
    finish_comparison(args.run,baseline,results)


def subprocess_stage(folder,stem,expected,device,params):
    for old in sorted(folder.glob(stem+'-*'),reverse=True):
        state=old/'summary.json'
        if state.is_file() and read(state).get('status')==expected:
            return old
    target=folder/f'{stem}-{time.time_ns()}'
    cmd=[sys.executable,'-B',str(HERE/'alignment_stage.py'),'--device',str(device),'--out',str(target),*params]
    subprocess.run(cmd,check=True)
    if read(target/'summary.json').get('status')!=expected:
        raise RuntimeError(f'Unexpected stage result in {target}')
    return target


def retention_comparison(folder):
    baseline=ROOT/'NEXUS-082/runs/retention-20261220T155554-1797782154220976800'
    measures={
        '078':('metrics/complete/correct','metrics/reload_keyed/correct','metrics/recovery/total'),
        '079':('metrics/C2/D_recovery/correct','metrics/C3/D_verified/correct'),
        '080-A-B':('A/groups/all/valid_composition','A/groups/all/safe_abstention','A/recovery/correct'),
        '080-C':('research_gates/acquisition','research_gates/recovery','research_gates/insufficient'),
    }
    def value(report,path):
        for key in path.split('/'):
            if not isinstance(report,dict):
                return None
            report=report.get(key)
        return report
    result={}
    for suite,paths in measures.items():
        name=f'retention-{suite}.json'
        before=read(baseline/name)
        fresh=folder/name
        after=read(fresh) if fresh.exists() else {}
        compared={}
        for path in paths:
            old,new=value(before,path),value(after,path)
            if old is not None:
                compared[path]=dict(expected=old,measured=new,passed=new is not None and new>=old)
        result[suite]=dict(prior_status=before['status'],status=after.get('status','UNAVAILABLE'),
                           measures=compared,passed=bool(compared) and all(x['passed'] for x in compared.values()))
    return result


def final(args,device,data):
    import torch
    from academy_objectives import load_model,TeachingHeads
    from academy_train import retained,keep_retention,performance
    args.run.mkdir(parents=True,exist_ok=True)
    if (args.run/'summary.json').exists():
        raise ValueError('Final evaluation already completed at this path')
    checkpoint=selected(args.training)
    exam=args.corpus/'final_exam'
    leakage_check(args.corpus)
    identity=dict(candidate=digest(checkpoint),exam=digest(exam/'seal.json'),device=str(device))
    identity_path=args.run/'identity.json'
    if identity_path.exists() and read(identity_path)!=identity:
        raise ValueError('A different final evaluation is already staged here')
    if not identity_path.exists():
        write(identity_path,identity)
    linguistic=args.run/'linguistic_exam.json'
    if not linguistic.exists():
        state=torch.load(checkpoint,map_location='cpu',weights_only=True)
        torch.manual_seed(83131)
        base=load_model(device)
        heads=TeachingHeads(base.width).to(device)
        original=data.language_eval(base,heads,'exam',args.batch)
        del base
        improved=load_model(device,state['academy'])
        heads.load_state_dict(state['heads'])
        after=data.language_eval(improved,heads,'exam',args.batch)
        del improved,heads
        write(linguistic,dict(original=original,improved=after,retention=retained(after,original)))
    base_fit=ROOT/'NEXUS-083R2-E/runs/study-v1'
    refit=subprocess_stage(args.run,'refit','FROZEN_STUDY_AFFINE_FIT',device,
                          ['--stage','fit','--candidate',str(checkpoint)])
    scores={}
    for name,candidate,fit_dir in (('original',None,base_fit),('improved-fixed',checkpoint,base_fit),
                                  ('improved-refit',checkpoint,refit)):
        base=args.run/name
        base.mkdir(exist_ok=True)
        paths={}
        common=['--exam',str(exam),'--fit-dir',str(fit_dir)]
        for track in ('oracle','autonomous'):
            path=subprocess_stage(base,track,'FROZEN_PREDICTIONS_SAVED',device,
                                  ['--stage','predict','--track',track,*common,
                                   *(['--candidate',str(candidate)] if candidate else [])])
            paths[track]=path
        review=base/'predictions'
        review.mkdir(exist_ok=True)
        # A new assessor workspace separates predictions from the learner; on retry reuse the saved bytes.
        import shutil
        for track,path in paths.items():
            target=review/track
            if not target.exists():
                temporary=review/f'{track}-{time.time_ns()}-copy'
                shutil.copytree(path,temporary)
                temporary.rename(target)
        result=subprocess_stage(base,'score','MEASURED_E1_E2_E3',device,
                                ['--stage','assess','--pred-dir',str(review),*common])
        grades=read(result/'native_and_semantic_grades.json')
        scores[name]={arm:dict(all=g['cohorts']['all'],cohorts=g['cohorts'],pairs=g['paired']['all'],
                               failure_components=g['failure_components']) for arm,g in grades.items()}
    retention=subprocess_stage(args.run,'retention','MEASURED',device,['--stage','retention'])
    official=read(retention/'summary.json')
    native=official['native_retention']
    suites=official.get('suites',{})
    suite_comparison=retention_comparison(retention)
    regressions={k:v for k,v in native.get('075R3',{}).items() if k!='P6_periodic_conditional'}
    native_ok=(native.get('021R1',{}).get('correct')==32 and native.get('015IR3',{}).get('pass') is True
               and bool(regressions) and all(regressions.values()))
    latest=scores['improved-refit']['autonomous/contextual']
    lexical=scores['improved-refit']['autonomous/ordered_lexical']
    learned=read(linguistic)
    all_=latest['all']
    para=latest['pairs']['paraphrase']
    criteria=dict(semantic=all_['semantic_correct']/all_['total']>=.80,
                  native=all_['native_correct']/all_['total']>=.80,
                  paraphrase=para['both_correct']/para['total']>=.80,
                  cohorts=all(r['native_correct']/r['total']>=.75 for key,r in latest['cohorts'].items() if key!='all'),
                  unsupported=all_['unsupported_on_insufficient']==0,
                  contextual_advantage=all_['semantic_correct']>lexical['all']['semantic_correct'],
                  linguistic_gain=performance(learned['improved'])>performance(learned['original']),
                  academy_retention=keep_retention(learned['retention']),
                  native_core_retention=native_ok,
                  acquisition_retention=all(value['passed'] for value in suite_comparison.values()))
    write(args.run/'summary.json',dict(version=VERSION,status='MEASURED_FINAL',phase_f='PENDING_OWNER_REVIEW',
          applicable_readiness_metrics_met=all(criteria.values()),criteria=criteria,scores=scores,
          native_suites=suites,retention_comparison=suite_comparison,native_retention_report=str(retention),
          human_exam='UNAVAILABLE',promotion='PENDING'))
    with (args.run/'FINAL_RUN_REPORT.md').open('x',encoding='utf-8') as f:
        f.write('# Academy final measured comparison\n\n')
        f.write('| Checkpoint and alignment | Autonomous exact semantics | Native behavior | Unsupported cases |\n')
        f.write('|---|---:|---:|---:|\n')
        for label,arms in scores.items():
            k=arms['autonomous/contextual']['all']
            f.write(f'| {label} | {k["semantic_correct"]}/{k["total"]} | {k["native_correct"]}/{k["total"]} | {k["unsupported_on_insufficient"]} |\n')
        f.write('\nPhase F remains pending review. The corpus is synthetic for the final alignment examination. '
                'The human examination is unavailable. See summary.json for lexical controls, readiness and native retention.\n')
    archive_path=args.run/'report.zip'
    with ZipFile(archive_path,'x',ZIP_DEFLATED,compresslevel=4) as archive:
        for f in HERE.iterdir():
            if f.is_file() and f.suffix in ('.md','.py','.json'):
                archive.write(f,'source/'+f.name)
        for f in sorted(args.run.rglob('*')):
            if f.is_file() and f.name!='report.zip' and 'predictions' not in f.relative_to(args.run).parts:
                archive.write(f,'run/'+f.relative_to(args.run).as_posix())
        archive.write(checkpoint,'selected_academy/'+checkpoint.name)
        if args.pilot:
            for f in sorted(args.pilot.rglob('*.json')):
                archive.write(f,'pilot/'+f.relative_to(args.pilot).as_posix())
        for f in sorted(args.training.rglob('*.json')):
            archive.write(f,'intensive/'+f.relative_to(args.training).as_posix())
    print('MEASURED_FINAL',args.run,flush=True)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--mode',choices=('prepare','compare','intensive','resume','final'),required=True)
    p.add_argument('--device',choices=('cpu','cuda'),default='cuda')
    p.add_argument('--corpus',type=Path,required=True)
    p.add_argument('--run',type=Path)
    p.add_argument('--pilot',type=Path)
    p.add_argument('--training',type=Path)
    p.add_argument('--updates',type=int)
    p.add_argument('--batch',type=int,default=6)
    p.add_argument('--eval-every',type=int,default=48)
    args=p.parse_args()
    if args.mode!='prepare' and not args.run:
        p.error('--run is required')
    if args.mode=='intensive' and not args.pilot:
        p.error('--pilot is required')
    if args.mode=='final' and not args.training:
        p.error('--training is required')
    args.updates=args.updates or (192 if args.mode=='compare' or args.mode=='resume' and not args.pilot else 4096)
    if not 1<=args.updates<=20000 or not 1<=args.batch<=16 or args.eval_every<1:
        p.error('Invalid resource budget')
    pins=protect()
    try:
        if args.mode=='prepare':
            from academy_corpus import prepare
            from academy_examination import seal
            prepared=prepare(args.corpus)
            if not (args.corpus/'final_exam/seal.json').exists():
                seal(args.corpus/'final_exam')
            exam=leakage_check(args.corpus)
            print(prepared['status'],prepared['counts'],'sealed final',exam['cases'],flush=True)
            return
        import torch
        from academy_train import Dataset
        device=torch.device(args.device)
        if device.type=='cuda' and not torch.cuda.is_available():
            raise RuntimeError('Requested CUDA unavailable')
        torch.set_num_threads(2)
        leakage_check(args.corpus)
        data=Dataset(args.corpus)
        if args.mode=='compare':
            compare(args,device,data)
        elif args.mode=='intensive':
            intensive(args,device,data)
        elif args.mode=='resume':
            intensive(args,device,data,resume=True) if args.pilot else resume_pilot(args,device,data)
        else:
            final(args,device,data)
    finally:
        check(pins)


if __name__=='__main__':
    main()
