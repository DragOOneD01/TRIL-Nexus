"""Owner-run paired baseline, bounded learning pilot and sealed examination."""
import argparse
from collections import defaultdict, Counter
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import time
import traceback
from zipfile import ZipFile, ZIP_DEFLATED

import torch

import cognition
import curriculum
import experiment
from cognition import ROOT, Cognitive, file_hash

HERE=Path(__file__).resolve().parent


def write(path,payload):
    with path.open('x',encoding='utf-8') as fp:
        json.dump(payload,fp,indent=2,ensure_ascii=False)


def snapshot(model):
    return {key:value.detach().cpu().clone() for key,value in model.state_dict().items()}


class Examiner:
    def __init__(self,path):
        argv=[sys.executable,'-B',str(HERE/'examiner.py')]
        if path:
            argv.append(str(path.resolve()))
        self.proc=subprocess.Popen(argv,stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True,encoding='utf-8')
    def send(self,op):
        self.proc.stdin.write(json.dumps(dict(op=op))+'\n')
        self.proc.stdin.flush()
        line=self.proc.stdout.readline()
        if not line:
            raise RuntimeError('Examiner could not load input')
        response=json.loads(line)
        if 'error' in response:
            raise RuntimeError(response['error'])
        return response['reply']
    def close(self):
        self.proc.stdin.close()
        self.proc.wait(timeout=10)
        self.proc.stdout.close()


def sources():
    artifacts=[*HERE.glob('*.py'),cognition.BASELINE,cognition.ACTION_MEMORY,cognition.RELATION_MEMORY,
               curriculum.HISTORICAL,ROOT/'NEXUS-078/native.py',ROOT/'NEXUS-079/address.py',
               ROOT/'nexus021r1.py',ROOT/'nexus009.py',ROOT/'nexus005r6.py',ROOT/'nexus015g.py']
    return {str(p):file_hash(p) for p in artifacts}


def paired(model,cognitive,folder,report):
    rows=[]
    for case in curriculum.historical():
        # Raw receives only the question. No typed graph is passed to the decoder.
        raw=experiment.infer(model,cognitive,case['text'],use_memory=True)
        typed=cognitive.run(case['plan'])
        witness=experiment.typed_witness(cognitive,case)
        label=case['expected']
        typed_correct=typed.get('status')=='EXECUTED' and typed.get('answer')==label
        compare=experiment.score(case,raw,witness)
        rows.append(dict(id=case['id'],text=case['text'],typed_input=case['plan'],typed=typed,raw=raw,
                         expected=label,typed_correct=typed_correct,raw_grade=compare,
                         localization=('typed binding, composition or execution requires investigation' if not typed_correct
                                       else 'raw semantic binding unresolved or different' if not compare['joint']
                                       else 'joint semantic and execution match')))
    report['paired']=dict(total=len(rows),typed=sum(r['typed_correct'] for r in rows),
                         raw=sum(r['raw_grade']['joint'] for r in rows),rows=rows)
    write(folder/'paired_diagnostic.json',report['paired'])


def assess_sealed(cognitive,model,origin,models,folder,accept,report):
    examiner=Examiner(accept)
    try:
        cases=examiner.send('public')
        write(folder/'sealed_public_exam.json',cases)
        rows=[]
        settings=[('baseline',origin,False,'on'),('memory-only',origin,True,'on')]
        for name,state in models.items():
            settings.extend(((name+'-neural-only',state,False,'on'),(name+'-integrated',state,True,'on')))
            if name in ('grounded','checkpoint'):
                settings.extend(((name+'-feedback-off',state,True,'off'),(name+'-single',state,True,'single')))
        for arm,weights,mem,feedback in settings:
            model.load_state_dict(weights)
            model.eval()
            print('Held-out arm',arm,flush=True)
            for req in cases:
                output=experiment.infer(model,cognitive,req['text'],use_memory=mem,feedback=feedback)
                rows.append(dict(id=req['id'],arm=arm,output=output))
        write(folder/'sealed_native_outputs.json',rows)
        report['sealed_native_sha256']=file_hash(folder/'sealed_native_outputs.json')
        examiner.send('seal')
        labels=examiner.send('grade')
        write(folder/'grader_only.json',labels)
        report['exam']=experiment.grade_sealed(cognitive,labels,rows)
        grade=report['exam']
        baseline={row['id']:row for row in grade['rows'] if row['arm']=='baseline'}
        comparisons=defaultdict(Counter)
        for row in grade['rows']:
            prior=baseline[row['id']]
            if row['arm']=='baseline':
                continue
            comparisons[row['arm']].update(
                joint_wins=int(row['joint'] and not prior['joint']),
                joint_losses=int(prior['joint'] and not row['joint']),
                answer_wins=int(row['answer'] and not prior['answer']),
                answer_losses=int(prior['answer'] and not row['answer']))
        report['paired_training_effect']=comparisons
    finally:
        examiner.close()


def recovery_controls(cognitive,model,folder,report):
    # Separate witnessed diagnostics. This is not the independent raw examination.
    cases=curriculum.split('dev',8,8)
    evidence=[experiment.typed_witness(cognitive,row) for row in cases]
    rows=[]
    measures=defaultdict(Counter)
    for i,(row,witness) in enumerate(zip(cases,evidence)):
        for mode,observation in [('on',witness),('off',None),('single',None),
                                 ('shuffled',evidence[(i+1)%len(cases)]),('withheld',None)]:
            control_mode='on' if mode=='withheld' else mode
            result=experiment.infer(model,cognitive,row['text'],feedback=control_mode,
                                    witness=observation,perturb=True)
            measured=experiment.score(row,result,witness)
            initial=result.get('initial',[])
            first=initial[0] if initial else {}
            first_exec=first.get('execution',{})
            wrong=first_exec.get('status')=='EXECUTED' and bool(witness) and (
                first_exec.get('snapshots')!=witness['snapshots'] or first_exec.get('answer')!=witness['answer'])
            measures[mode].update(total=1,injected=int('injected' in first),
                executable_contradictions=int(wrong),recovered=int(wrong and measured['joint']),
                verified_joint=int(measured['joint']))
            rows.append(dict(id=row['id'],arm=mode,score=measured,trace=result))
    report['recovery']=measures
    write(folder/'recovery_traces.json',rows)


def retention(args,folder):
    # Sequential original suites with independent run directories. The owner
    # explicitly requests this option because it adds the historical workload.
    records={}
    for rel,extra in (('NEXUS-078/run.py',['--mechanism-only']),
                      ('NEXUS-080/run.py',[]),('NEXUS-080-C/run.py',['--mode','pilot'])):
        command=[sys.executable,'-B',str(ROOT/rel),'--device',args.device,*extra]
        answer=subprocess.run(command,cwd=ROOT,capture_output=True,text=True,encoding='utf-8',timeout=900)
        name=rel.split('/')[0]
        (folder/f'retention-{name}.log').write_text(answer.stdout+answer.stderr,encoding='utf-8')
        locations=[line.split(' ',1)[1] for line in answer.stdout.splitlines()
                   if line.startswith(('PARTIAL ','FAIL ','BLOCKED ')) and ':\\' in line]
        summary=Path(locations[-1])/'summary.json' if locations else None
        entry=dict(returncode=answer.returncode,path=str(summary) if summary else None)
        if summary and summary.is_file():
            observed=json.loads(summary.read_text(encoding='utf-8'))
            entry.update(status=observed.get('status'),retention=observed.get('retention'),
                         typed=observed.get('A',{}).get('groups'),metrics=observed.get('metrics'))
        records[name]=entry
    return records


def finalize_gates(report):
    paired=report.get('paired',{})
    exam=report.get('exam',{}).get('counts',{})
    selected=exam.get('grounded-integrated/all',exam.get('checkpoint-integrated/all',{}))
    initial=exam.get('baseline/all',{})
    total=selected.get('typed_reference_available',0)
    human=exam.get('grounded-integrated/independent-language',
                   exam.get('checkpoint-integrated/independent-language',{}))
    feedback=report.get('recovery',{}).get('on',{})
    report['gates']=dict(typed=(paired['typed']/paired['total']>=.95) if paired.get('total') else None,
        binding=(selected['exact']/total>=.85) if total else None,
        execution=(selected['joint']/total>=.85) if total else None,
        neural_gain=((selected.get('joint',0)>initial.get('joint',0)) if total else None),
        human_answer=(human.get('answer',0)/human['determinate']>=.80) if human.get('determinate') else None,
        recovery=(feedback.get('recovered',0)/feedback['executable_contradictions']>=.90)
                  if feedback.get('executable_contradictions') else None,
        unsupported=(selected.get('unsupported',0)==0) if selected else None,
        consequence_training=(report['learning']['grounded']['grounded_contrasts']>0)
                             if 'grounded' in report.get('learning',{}) else None)
    if report['mode']=='pilot' and (not report['gates']['neural_gain'] or not report['gates']['binding']
                                   or not report['gates']['execution'] or not report['gates']['consequence_training']):
        report['status']='FAIL'


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--mode',choices=('baseline','pilot','independent'),required=True)
    parser.add_argument('--device',choices=('cpu','cuda'),default='cuda')
    parser.add_argument('--updates',type=int,default=512,help='Total across supervised and grounded arms')
    parser.add_argument('--candidate',type=Path)
    parser.add_argument('--accept-file',type=Path)
    parser.add_argument('--retention',action='store_true',help='Run the original historical suites sequentially')
    args=parser.parse_args()
    if args.mode=='independent' and not (args.candidate and args.accept_file):
        parser.error('Independent requires --candidate and --accept-file')
    if not 2<=args.updates<=512:
        parser.error('Use a total budget from 2 to 512 updates')
    extra=[p.resolve() for p in (args.candidate,args.accept_file) if p]
    if any(not p.is_file() for p in extra):
        parser.error('Candidate or JSONL path does not exist')
    folder=HERE/'runs'/str(time.time_ns())
    folder.mkdir(parents=True,exist_ok=False)
    report=dict(version='NEXUS-080-C-R2',status='NOT RUN',promotion=False,
                mode=args.mode,command=sys.argv,optimizer_updates=0)
    start=time.perf_counter()
    before={**sources(),**{str(p):file_hash(p) for p in extra}}
    try:
        cognitive=Cognitive(args.device)
        torch.manual_seed(82603)
        model=experiment.model_for(cognitive)
        origin=snapshot(model)
        report['adapter_parameters']=sum(x.numel() for x in model.parameters())
        report['historical_parameters']=sum(x.numel() for m in cognitive.rt.allmodels.values() for x in m.parameters())+sum(
            x.numel() for m in (cognitive.engine.academy.model,cognitive.engine.verifier) for x in m.parameters())
        paired(model,cognitive,folder,report)
        models={}
        if args.mode=='pilot':
            report['learning']={}
            if report['paired']['typed']/report['paired']['total']<.95:
                report['typed_warning']='Typed floor missed; inspect per-case native failure before attributing raw failures to language.'
            for index,arm in enumerate(('supervised','grounded')):
                model.load_state_dict(origin)
                record=experiment.train(model,cognitive,arm,args.updates//2+(args.updates%2 if index else 0),folder)
                report['learning'][arm]=record
                report['optimizer_updates']+=record['updates']
                cp=Path(record['selected'])
                record['checkpoint_sha256']=file_hash(cp)
                models[arm]=torch.load(cp,map_location='cpu',weights_only=True)['model']
            write(folder/'learning_curves.json',report['learning'])
        if args.mode=='independent':
            cp=torch.load(args.candidate,map_location='cpu',weights_only=True)
            if cp['version']!='NEXUS-080-C-R2':
                raise ValueError('Unrecognized candidate version')
            models['checkpoint']=cp['model']
            report['fresh_checkpoint_evaluation']=True
        if models:
            assess_sealed(cognitive,model,origin,models,folder,args.accept_file,report)
            model.load_state_dict(models.get('grounded',models.get('checkpoint')))
            recovery_controls(cognitive,model,folder,report)
        integrity=cognitive.engine.integrity()
        report['native_integrity']=integrity
        report['status']='PARTIAL'
        finalize_gates(report)
        del cognitive,model
        import gc
        gc.collect()
        if torch.cuda.is_available():
            torch.cuda.empty_cache()
        report['retention']=retention(args,folder) if args.retention else {'status':'NOT RUN'}
        if not (integrity['files'] and integrity['additional'] and all(integrity['weights'].values())):
            report['status']='INTEGRITY_FAILURE'
    except KeyboardInterrupt:
        report['interrupted']=True
    except Exception:
        report['status']='BLOCKED'
        report['error']=traceback.format_exc()
        print(report['error'],flush=True)
    finally:
        after={p:file_hash(Path(p)) if Path(p).is_file() else None for p in before}
        write(folder/'integrity_manifest.json',dict(before=before,after=after,unchanged=after==before))
        if before!=after:
            report['status']='INTEGRITY_FAILURE'
        spec=importlib.util.spec_from_file_location('nexus077_resources',ROOT/'NEXUS-077/reproduce.py')
        resources=importlib.util.module_from_spec(spec)
        spec.loader.exec_module(resources)
        report.update(seconds=time.perf_counter()-start,peak_cuda_allocated_bytes=torch.cuda.max_memory_allocated(),
                      **resources.resource_peak())
        write(folder/'summary.json',report)
        with ZipFile(folder/'report.zip','x',ZIP_DEFLATED) as archive:
            for path in folder.iterdir():
                if path.is_file() and path.name!='report.zip':
                    archive.write(path,path.name)
            for path in HERE.iterdir():
                if path.is_file() and path.suffix in ('.md','.py','.json'):
                    archive.write(path,'implementation/'+path.name)
        print(report['status'],folder,flush=True)
    return int(report['status'] in ('FAIL','BLOCKED','INTEGRITY_FAILURE'))


if __name__=='__main__':
    raise SystemExit(main())

