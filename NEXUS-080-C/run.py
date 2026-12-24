"""Owner-run NEXUS-080-C experiment. No optimizer or historical writes."""
import argparse
from collections import Counter, defaultdict
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
import time
import traceback
from zipfile import ZipFile, ZIP_DEFLATED

import learner as native
from native import ROOT, memory
from nexus.checkpoint import file_hash

HERE=Path(__file__).resolve().parent
PARENT=ROOT/'NEXUS-080/runs/1797711419574692400/summary.json'


def write(path,value):
    with path.open('x',encoding='utf-8') as fp:
        json.dump(value,fp,indent=2,ensure_ascii=False)


class Examiner:
    def __init__(self,mode,accept):
        argv=[sys.executable,'-B',str(HERE/'evaluator.py'),mode]
        if accept:
            argv.append(str(accept.resolve()))
        self.process=subprocess.Popen(argv,stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True,encoding='utf-8')

    def request(self,op,**kwargs):
        self.process.stdin.write(json.dumps(dict(op=op,**kwargs))+'\n')
        self.process.stdin.flush()
        body=self.process.stdout.readline()
        if not body:
            raise RuntimeError('Evaluator exited before reply')
        response=json.loads(body)
        if 'error' in response:
            raise RuntimeError(response['error'])
        return response['reply']

    def close(self):
        self.process.stdin.close()
        self.process.wait(timeout=10)
        self.process.stdout.close()


def source_manifest():
    refs=[*HERE.glob('*.py'), PARENT, native.ACTION_MEMORY,
          ROOT/'NEXUS-079/address.py', ROOT/'NEXUS-078/native.py',ROOT/'nexus076r2.py',
          ROOT/'nexus021r1.py',ROOT/'nexus012r6.py',ROOT/'nexus010.py']
    return {str(path):file_hash(path) for path in refs}


def fresh(args):
    learner=native.Learner(args.device)
    relations=native.Relations(memory.Journal.restore(args.memory))
    empty=native.Relations()
    requests=json.loads(args.public.read_text(encoding='utf-8'))
    results=[]
    for req in requests:
        results.append(dict(id=req['id'],committed=learner.apply(req,relations),
                            empty=learner.apply(req,empty),corrupted=learner.apply(req,relations,corrupt=True)))
    write(args.output,dict(pid=os.getpid(),results=results,integrity=learner.engine.integrity()))


def replay_historical(args,folder):
    """Run actual historical entry points sequentially, with unique old-version run folders."""
    executions={}
    scripts=[('078','NEXUS-078/run.py',['--mechanism-only']),
             ('080-A/B','NEXUS-080/run.py',[])]
    for name,relative,extra in scripts:
        command=[sys.executable,'-B',str(ROOT/relative),'--device',args.device,*extra]
        print('Replaying historical entry point',name,flush=True)
        result=subprocess.run(command,capture_output=True,text=True,encoding='utf-8',timeout=900,cwd=ROOT)
        log=folder/f'retention_{name.replace("/","_")}.log'
        with log.open('x',encoding='utf-8') as fp:
            fp.write(result.stdout+'\n'+result.stderr)
        outputs = [line.split(' ',1)[1] for line in result.stdout.splitlines()
                   if line.startswith(('PARTIAL ', 'FAIL ', 'BLOCKED ')) and ':\\' in line]
        summary=Path(outputs[-1])/'summary.json' if outputs else None
        record=dict(returncode=result.returncode,command=command,log=log.name,summary=str(summary) if summary else None)
        if summary and summary.is_file():
            observed=json.loads(summary.read_text(encoding='utf-8'))
            record['reported_status']=observed.get('status')
            if name=='078':
                metrics=observed.get('metrics',{})
                record['acquisition']=metrics.get('complete')
                record['reload']=metrics.get('reload_keyed')
                record['integrity']=observed.get('checkpoint_integrity')
            else:
                record['typed']=observed.get('A',{}).get('groups',{}).get('all')
                record['controlled_recovery']=observed.get('A',{}).get('recovery')
                record['retention']=observed.get('retention')
                record['integrity']=observed.get('protected_integrity')
        executions[name]=record
    return executions


def grade(experience,baseline,reloaded,human,secret):
    findings=defaultdict(Counter)
    feedback=Counter()
    for episode in experience:
        truth=secret['lessons'][episode['id']]
        for arm,result in episode['arms'].items():
            expected=None if arm in ('before','withheld') else truth
            stats=findings[episode['domain']+'/'+arm]
            stats.update(total=1,correct=int(result['choice']==expected),committed=int(result['committed']),
                         wrong_commit=int(result['committed'] and result['choice']!=expected),
                         unsupported_decision=int(expected is None and result['choice'] is not None),
                         uncertain=int(result['choice'] is None))
            timeline=[row for event in result['trace'] for row in event.get('revision',[])]
            conflict=any(event.get('contradiction') for event in timeline)
            if conflict:
                stats.update(contradictions=1,recovered=int(result['choice']==truth and expected is not None))
        a,b=(episode['arms'][k] for k in ('feedback','no-feedback'))
        feedback.update(pairs=1,wins=int(a['choice']==truth and b['choice']!=truth),
                        losses=int(a['choice']!=truth and b['choice']==truth))
        def physical(output):
            traces={}
            for event in output['trace']:
                for turn in event.get('revision',[]):
                    for card,pair in enumerate(turn.get('recurrent_effects',[])):
                        for variant,result in enumerate(pair):
                            for step in result['steps']:
                                detail=step.get('native')
                                if isinstance(detail,dict) and 'embedding_hash' in detail:
                                    key=(turn['turn'],card,variant,step['position'],step['before'],step['port'])
                                    traces[key]=detail
            return traces
        left,right=physical(a),physical(b)
        for key in left.keys() & right.keys():
            a_trace,b_trace=left[key],right[key]
            feedback.update(comparable=1,embedding_changed=int(a_trace['embedding_hash']!=b_trace['embedding_hash']),
                            symbol_changed=int(a_trace['chosen_symbol']!=b_trace['chosen_symbol']))
    baseline={row['id']:row['result'] for row in baseline}
    for row in reloaded:
        target=secret['requests'][row['id']]
        for arm,result in [('before',baseline[row['id']]),*((k,row[k]) for k in ('committed','empty','corrupted'))]:
            group=findings[target['domain']+'/'+target['family']+'/'+arm]
            group.update(total=1,correct=int(result['states']==target['states']),uncertain=int(result['states'] is None),
                         correct_mapping=int(result.get('variant')==target['choice'] and result.get('domain')==target['domain']))
    findings['human/historical_interface'] = Counter(total=len(human))
    for row in human:
        expected=secret['human'][row['id']]
        stats=findings['human/historical_interface']
        stats['correct_native_vm']+=int(row['verified_vm_integer']==expected)
        stats['unresolved']+=int(row['verified_vm_integer'] is None)
    return dict(by_family=findings,feedback=feedback)


def research_gates(metrics):
    by=metrics['by_family']
    def aggregate(predicate):
        total=Counter()
        for name,counts in by.items():
            if predicate(name):
                total.update(counts)
        return total
    acquired=aggregate(lambda k:k.endswith('/feedback'))
    held=aggregate(lambda k:k.endswith('/committed') and k.count('/')==2)
    safe=aggregate(lambda k:k.endswith('/withheld'))
    humans=by['human/historical_interface']
    return dict(acquisition=bool(acquired['total']) and acquired['correct']/acquired['total']>=.90,
                native_held_out=bool(held['total']) and held['correct']/held['total']>=.90,
                fresh_application=bool(held['total']) and held['correct']/held['total']>=.95,
                recovery=bool(acquired['contradictions']) and acquired['recovered']/acquired['contradictions']>=.90,
                insufficient=bool(safe['total']) and safe['unsupported_decision']==0 and safe['uncertain']==safe['total'],
                human_acquisition='NOT RUN THROUGH RELATION MEMORY',
                human_historical_comparison=(humans['correct_native_vm']/humans['total']>=.80
                                            if humans['total'] else None))


def human_probe(core,question):
    turn=core.handle_turn(question['question'],scope='080c-human:'+question['id'])
    extracted=[]
    for objective in turn.get('objectives',[]):
        answer=objective.get('answer')
        if (objective.get('status')=='VERIFIED_RESOLVED' and isinstance(answer,dict)
            and answer.get('engine')=='015G_015IR3_FORMAL_VM' and type(answer.get('answer')) is int
            and answer.get('vm_steps',0)>0):
            extracted.append(answer['answer'])
    integer=extracted[0] if len(extracted)==1 and turn.get('overall_status')=='VERIFIED_RESOLVED' else None
    return dict(id=question['id'],verified_vm_integer=integer,trace=turn,
                acquisition_used=False,scope='historical raw-language interface comparison only')


def run(args,folder,report):
    before=source_manifest()
    report['source_before']=before
    learner=native.Learner(args.device)
    def counts():
        models=[*learner.engine.rt.allmodels.values(),learner.engine.academy.model,learner.engine.verifier]
        by_id={id(p):p for model in models for p in model.parameters()}
        return dict(total=sum(p.numel() for p in by_id.values()),
                    requiring_grad=sum(p.numel() for p in by_id.values() if p.requires_grad))
    report['parameters']=counts()
    examiner=Examiner('pilot' if args.mode=='pilot' else 'full',args.accept_file)
    stored=native.Relations()
    fresh_result=None
    try:
        cases=examiner.request('public')
        write(folder/'public_exam.json',cases)
        report['public_exam_sha256']=file_hash(folder/'public_exam.json')
        baseline=[dict(id=req['id'],result=learner.apply(req,native.Relations())) for req in cases['requests']]
        write(folder/'pre_acquisition.json',baseline)
        withheld={lesson['id']:lesson for lesson in cases['withheld']}
        trials=[]
        for lesson_index,lesson in enumerate(cases['lessons']):
            arms={}
            for arm,feedback,commit in [('before','no-feedback',False),('observation-only','no-feedback',False),
                    ('feedback','feedback',True),('no-feedback','no-feedback',False),
                    ('incorrect','incorrect',False),('biased-prior','feedback',False),
                    ('withheld','feedback',False)]:
                def observe(card):
                    return examiner.request('observe',id=lesson['id'],arm=arm,card=card)
                arms[arm]=learner.acquire(withheld[lesson['id']] if arm=='withheld' else lesson,
                    stored if commit else native.Relations(),None if arm=='before' else observe,
                    feedback,persist=commit,
                    prior=(.08 if lesson_index%3 else .92) if arm=='biased-prior' else .5)
            trials.append(dict(id=lesson['id'],domain=lesson['domain'],arms=arms))
            print('Acquisition episode completed',lesson['id'],flush=True)
        journal=folder/'relations.jsonl'
        stored.journal.save(journal)
        report['persistent_sha256']=file_hash(journal)
        write(folder/'sealed_acquisition.json',trials)
        human=[human_probe(learner.engine.core,row) for row in cases['questions']]
        write(folder/'sealed_human_outputs.json',human)
        public=folder/'reload_public.json'
        write(public,cases['requests'])
        # Unload the parent models before the fresh worker starts.
        report['initial_runtime_integrity']=learner.engine.integrity()
        del learner
        import gc
        gc.collect()
        import torch
        if torch.cuda.is_available():
            torch.cuda.empty_cache()
        argv=[sys.executable,'-B',str(HERE/'run.py'),'--mode','fresh','--device',args.device,
              '--memory',str(journal),'--public',str(public),'--output',str(folder/'fresh_runtime.json')]
        result=subprocess.run(argv,capture_output=True,text=True,encoding='utf-8',timeout=240)
        (folder/'fresh_execution.log').write_text(result.stdout+result.stderr,encoding='utf-8')
        if result.returncode:
            raise RuntimeError('Fresh process failed. See fresh_execution.log.')
        fresh_result=json.loads((folder/'fresh_runtime.json').read_text(encoding='utf-8'))
        if fresh_result['pid']==os.getpid() or file_hash(journal)!=report['persistent_sha256']:
            raise RuntimeError('Fresh process or memory integrity failure')
        examiner.request('seal')
        secret=examiner.request('grade')
        write(folder/'grader_only.json',secret)
        report['metrics']=grade(trials,baseline,fresh_result['results'],human,secret)
        report['research_gates']=research_gates(report['metrics'])
    finally:
        examiner.close()
    report['fresh_runtime_integrity']=fresh_result['integrity']
    report['memory_records']=len(stored.journal.active())
    report['source_after']=source_manifest()
    valid=report['source_before']==report['source_after']
    for key in ('initial_runtime_integrity','fresh_runtime_integrity'):
        item=report[key]
        valid=valid and item['files'] and item['additional'] and all(item['weights'].values())
    report['protected_integrity']=valid
    report['historical_retention']=replay_historical(args,folder) if args.mode=='full' else {
        'status':'NOT RUN','reason':'Pilot or independent-only mode'}
    report['status']='PARTIAL' if valid else 'INTEGRITY_FAILURE'
    report['limitations']=['Fixed structural hypothesis pairs', 'No trainable extension', 'Two occurrences supported',
        'Human examination uses preserved historical interface, not the experimental relation journal']


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--mode',choices=('pilot','full','independent','fresh'),default='pilot')
    parser.add_argument('--device',choices=('cuda','cpu'),default='cuda')
    parser.add_argument('--accept-file',type=Path)
    parser.add_argument('--memory',type=Path)
    parser.add_argument('--public',type=Path)
    parser.add_argument('--output',type=Path)
    args=parser.parse_args()
    if args.mode=='fresh':
        fresh(args)
        return 0
    if args.mode=='independent' and not args.accept_file:
        parser.error('Independent mode requires the sealed human JSONL file')
    folder=HERE/'runs'/str(time.time_ns())
    folder.mkdir(parents=True,exist_ok=False)
    report=dict(version='NEXUS-080-C',status='NOT RUN',mode=args.mode,command=sys.argv,
                new_trainable_parameters=0,optimizer_updates=0,promotion=False,
                independent_supplied=bool(args.accept_file))
    start=time.perf_counter()
    try:
        run(args,folder,report)
    except KeyboardInterrupt:
        report['interrupted']=True
    except Exception:
        report['status']='BLOCKED'
        report['error']=traceback.format_exc()
        print(report['error'],flush=True)
    finally:
        spec=importlib.util.spec_from_file_location('nexus077_resources',ROOT/'NEXUS-077/reproduce.py')
        resources=importlib.util.module_from_spec(spec)
        spec.loader.exec_module(resources)
        report.update(seconds=time.perf_counter()-start,**resources.resource_peak())
        write(folder/'summary.json',report)
        with ZipFile(folder/'report.zip','x',ZIP_DEFLATED) as archive:
            for path in folder.iterdir():
                if path.is_file() and path.name!='report.zip':
                    archive.write(path,path.name)
            for path in HERE.iterdir():
                if path.is_file() and path.suffix in ('.md','.py','.json'):
                    archive.write(path,'implementation/'+path.name)
        print(report['status'],folder,flush=True)
    return int(report['status'] in ('BLOCKED','INTEGRITY_FAILURE'))


if __name__=='__main__':
    raise SystemExit(main())

