"""NEXUS-080-A/B. Frozen native composition, independent evaluator and gated transfer."""
import argparse
from collections import Counter, defaultdict
from copy import deepcopy
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import time
import traceback
from zipfile import ZipFile, ZIP_DEFLATED

import composition as comp
from composition import ROOT, memory, parent, previous
import nexus019r1 as geometry
import nexus021r1 as hrl
import nexus076r2_validate as retention
from nexus.checkpoint import file_hash

HERE=Path(__file__).resolve().parent
OLD=ROOT/'NEXUS-079/runs/1797699152637207600'
MEM=OLD/'semantic_memory.jsonl'


def write(path,value):
    with path.open('x',encoding='utf-8') as fp:
        json.dump(value,fp,indent=2,ensure_ascii=False)


class Remote:
    def __init__(self,path):
        self.proc=subprocess.Popen([sys.executable,'-B',str(path)],stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,text=True,encoding='utf-8')
    def send(self,op,**kwargs):
        self.proc.stdin.write(json.dumps(dict(op=op,**kwargs))+'\n')
        self.proc.stdin.flush()
        line=self.proc.stdout.readline()
        if not line:
            raise RuntimeError('Examiner terminated before reply')
        r=json.loads(line)
        if 'error' in r:
            raise RuntimeError(r['error'])
        return r['reply']
    def close(self):
        self.proc.stdin.close()
        self.proc.wait(timeout=10)
        self.proc.stdout.close()


def historical_addressing(engine,journal,report):
    public=json.loads((OLD/'public.json').read_text(encoding='utf-8'))
    tags=public['stages']
    address=previous.Addressing(engine,journal)
    prior=[]
    for req in public['requests']:
        if tags[req['id']]=='C6':
            attempted=address.apply(req)
            matches,cues=address.index.retrieve(req['utterance'])
            prior.append(dict(attempt=attempted,cues=cues,occurrences=[
                dict(position=pos,record=row.id,variants=[
                    dict(id=s.id,scope=dict(s.graph)['scope'],expression=dict(s.graph)['expression'],
                         provenance=dict(s.typed).get('episode')) for s in address.index.records[row.key]])
                for pos,row in matches],
                composition_called=False,reason='079 AddressIndex.meanings requires exactly one candidate'))
    report['A1_079_original']=prior
    print('079 C6 reproduction',sum(x['attempt']['value'] is None for x in prior),'abstentions',flush=True)
    return public,address


def one(remote,case,plan,arm):
    if not plan:
        return dict(status='ABSTAINED',executed=[])
    return remote.send('execute',id=case['id'],proposal=plan,arm=arm)


def negative_controls(remote,case,program):
    if len(program)<2:
        return {}
    def renumber(seq):
        return [dict(step,occurrence=i+1) for i,step in enumerate(seq)]
    target=case['objective']['entity']
    other=next(k for k in case['initial'] if k!=target)
    switched=next(op for op in case['operations'] if op!=program[0]['operation'])
    return {name:remote.send('execute',id=case['id'],proposal=plan,arm='negative-'+name) for name,plan in {
        'empty':[], 'invalid_operation':[dict(program[0],operation='unknown')],
        'deleted':renumber(program[1:]), 'reversed':renumber(reversed(program)),
        'wrong_argument':[dict(step,entity=other) for step in program],
        'wrong_intermediate':[dict(program[0],after=program[0]['before']),*program[1:]],
        'corrupted_association':[dict(program[0],operation=switched),*program[1:]],
    }.items()}


def typed_exam(planner,out,report):
    remote=Remote(HERE/'evaluator.py')
    try:
        cases=remote.send('public')
        write(out/'sealed_public_exam.json',cases)
        report['public_exam_sha256']=file_hash(out/'sealed_public_exam.json')
        rows=[]
        for i,case in enumerate(cases):
            plan,trace=planner.plan(case)
            verdict=one(remote,case,plan,'full')
            row=dict(id=case['id'],plan=plan,trace=trace,verdict=verdict)
            if i<24:
                controls={}
                for name,kwargs in [
                    ('binding_off',dict(binding=False)),('composition_off',dict(composition=False)),
                    ('empty_memory',dict(empty=True)),('corrupt_memory',dict(corrupt='association')),
                    ('feedback_on',dict(feedback=True)),('feedback_off',dict(feedback=False))]:
                    p,t=planner.plan(case,**kwargs)
                    controls[name]=dict(plan=p,trace=t,outcome=one(remote,case,p,name))
                row['ablations']=controls
                row['negative_controls']=negative_controls(remote,case,plan)
                # Independent of the gold program. A wrong association
                # changes the action selected from the same public memory.
                corrupt=controls['corrupt_memory']
                initial=corrupt['outcome']
                if initial['status']!='VERIFIED':
                    repaired,retrace=planner.plan(case)
                    recovered=one(remote,case,repaired,'recovered')
                    row['recovery']=dict(initial=initial,initial_plan=corrupt['plan'],
                        evidence='observed effects or unresolved goal; re-read original scoped journal',
                        corrected_plan=repaired,trace=retrace,final=recovered,
                        actual_initial_execution=bool(initial.get('executed')))
                else:
                    row['recovery']=dict(initial=initial,reason='perturbation did not yield detected failure')
            rows.append(row)
            if (i+1)%16==0:
                print(f'Typed examination {i+1}/{len(cases)}',flush=True)
        write(out/'sealed_native_outputs.json',rows)
        remote.send('seal')
        private=remote.send('grade')
        write(out/'grader_only.json',private)
        stats=defaultdict(Counter)
        recover=Counter()
        ablations=defaultdict(Counter)
        negatives=defaultdict(Counter)
        costs=Counter()
        feedback=Counter()
        for row in rows:
            expected=private['answers'][row['id']]
            determinate=expected['expected'] is not None
            raw=row['verdict']
            for name in ('all',expected['group']):
                stats[name].update(total=1,determinate=int(determinate),
                    valid_composition=int(determinate and raw['status']=='VERIFIED' and
                                          [s['operation'] for s in raw['executed']]==expected['expected']),
                    intermediate_correct=int(determinate and [s['after'] for s in raw['executed']]==expected['states']),
                    safe_abstention=int(not determinate and raw['status']=='ABSTAINED'),
                    unsupported_execution=int(not determinate and raw['status']!='ABSTAINED'))
            traces=[row['trace']]
            for name,item in row.get('ablations',{}).items():
                traces.append(item['trace'])
                ablations[name].update(total=1,verified=int(item['outcome']['status']=='VERIFIED'),
                    abstained=int(item['outcome']['status']=='ABSTAINED'))
            if 'ablations' in row:
                x,y=(row['ablations'][key] for key in ('feedback_on','feedback_off'))
                feedback.update(paired=1,wins=int(x['outcome']['status']=='VERIFIED' and y['outcome']['status']!='VERIFIED'),
                                losses=int(y['outcome']['status']=='VERIFIED' and x['outcome']['status']!='VERIFIED'))
                for a,b in zip(x['trace']['recurrent'],y['trace']['recurrent']):
                    if (a['operation'],a['before'])==(b['operation'],b['before']) and 'embedding_hash' in a and 'embedding_hash' in b:
                        feedback.update(comparable_trials=1,embedding_changed=int(a['embedding_hash']!=b['embedding_hash']),
                                        next_state_changed=int(a['chosen_symbol']!=b['chosen_symbol']))
            for name,result in row.get('negative_controls',{}).items():
                negatives[name].update(total=1,invalid=int(result['status']=='INVALID'),
                    incorrect=int(result['status']=='INCORRECT'),false_success=int(result['status']=='VERIFIED'))
            if 'recovery' in row:
                z=row['recovery']
                corrected=z.get('final',{}).get('status')=='VERIFIED'
                recover.update(total=1,observed_contradiction=int(z.get('actual_initial_execution',False)),
                               correct=int(corrected and z.get('actual_initial_execution',False)),
                               recovered_or_retried=int(corrected))
                if 'trace' in z:
                    traces.append(z['trace'])
            for trace in traces:
                costs.update(controller_calls=trace['controller_calls'],frontier_steps=trace['frontier_steps'],
                             memory_calls=trace['memory_calls'],recurrent_trials=len(trace['recurrent']))
        report['A']=dict(groups=stats,recovery=recover,negative_controls=negatives,ablation=ablations,
            feedback=feedback,cost=costs,binding_traces=planner.maps and list(planner.maps.values()))
        a=stats['all']
        report['A']['gates']=dict(determinate=a['determinate']>=64 and a['valid_composition']/a['determinate']>=.9,
            propagation=a['intermediate_correct']/a['determinate']>=.9,
            recovery=recover['total']>=24 and recover['correct']/recover['total']>=.9,
            verification=bool(negatives) and sum(x['false_success'] for x in negatives.values())==0,
            safe=a['safe_abstention']>=24 and a['unsupported_execution']==0)
    finally:
        remote.close()


def phase_b(engine,planner,legacy,addresser,report):
    if not all(report['A']['gates'].values()):
        report['B']=dict(status='NOT RUN',reason='Phase A gate failed; integrated Phase B withheld')
        return
    study,hold,donors,cases=geometry.manifest(80019)
    bank=geometry.encode(engine.rt.r6,study,engine.rt.d,8)['last']
    patch=geometry.rectangles(bank,hold,donors)
    cases=cases[:64]
    base=[geometry.native(x['base_edges'],x['query'],x['direction'],2) for x in cases]
    without=geometry.rollout(engine.rt.r6,base,engine.rt.d,engine.rt.arm)
    import torch
    with_geometry=geometry.rollout(engine.rt.r6,base,engine.rt.d,engine.rt.arm,
                                  torch.stack([patch[x['target']] for x in cases]),[x['slot'] for x in cases])
    symbolic_world=[geometry.native(x['target_edges'],x['query'],x['direction'],2) for x in cases]
    native_reference=geometry.rollout(engine.rt.r6,symbolic_world,engine.rt.d,engine.rt.arm)
    scored=[dict(id=x['id'],**geometry.compare(y,z,x['expected'],b))
            for x,y,z,b in zip(cases,with_geometry,native_reference,without)]
    raw=[]
    for req in legacy['requests']:
        if legacy['stages'][req['id']]!='C6':
            continue
        raw.append(planner.examine_raw(addresser,req))
    report['B']=dict(status='PARTIAL',relational_cartography=scored,
        reference_count=sum(x['oracle_correct'] for x in scored),geometry_count=sum(x['correct'] for x in scored),
        no_geometry_count=sum(x['base_correct'] for x in scored),raw=raw,
        limitation='019R1 target coordinates are supplied in the separate diagnostic; no integrated semantic effect is claimed.')


def retain_addressing(public,address,report):
    old_exam=json.loads((OLD/'grader_only.json').read_text(encoding='utf-8'))
    remote=Remote(ROOT/'NEXUS-079/evaluator.py')
    counts=defaultdict(Counter)
    try:
        remote.send('public')
        for req in public['requests']:
            key=req['id']
            tag=public['stages'][key]
            if tag not in ('C2','C3','C4','C5','C5-withheld'):
                continue
            def observe(card):
                return remote.send('observe',id=key,arm='080-retention',card=card)
            outcome=address.apply(req,query=observe if req.get('cards') else None)
            counts[tag].update(total=1,correct=int(outcome['value']==old_exam[key]['expected']))
            if tag=='C2':
                result=address.apply(req,corrupt=True)
                counts['memory-recovery'].update(total=1,correct=int(result['value']==old_exam[key]['expected']))
    finally:
        remote.close()
    report['retention']['079_replayed']=counts


def protected():
    paths=[*HERE.glob('*.py'),MEM,OLD/'summary.json',OLD/'grader_only.json',
           ROOT/'NEXUS-077/summary.json',ROOT/'NEXUS-078/summary.json',ROOT/'NEXUS-079/address.py',
           ROOT/'NEXUS-078/native.py',ROOT/'nexus076r2.py',ROOT/'nexus021r1.py',
           ROOT/'nexus019r1.py',ROOT/'nexus009.py',ROOT/'nexus010.py']
    return {str(path):file_hash(path) for path in paths}


def main():
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--device',choices=('cuda','cpu'),default='cuda')
    cli.add_argument('--mechanism-only',action='store_true')
    args=cli.parse_args()
    folder=HERE/'runs'/str(time.time_ns())
    folder.mkdir(parents=True,exist_ok=False)
    report=dict(version='NEXUS-080-A/B',status='NOT RUN',promotion=False,
                optimizer_updates=0,new_parameters=0,retention={},command=sys.argv)
    start=time.perf_counter()
    before=protected()
    try:
        engine=parent.Engine(args.device)
        journal=memory.Journal.restore(MEM)
        prior,address=historical_addressing(engine,journal,report)
        planner=comp.Planner(engine,journal)
        typed_exam(planner,folder,report)
        phase_b(engine,planner,prior,address,report)
        if not args.mechanism_only:
            print('Replaying historical integrated and addressing probes',flush=True)
            retention.retain(engine.core,folder,report)
            retain_addressing(prior,address,report)
        report['integrity']=engine.integrity()
        report['status']='PARTIAL' if all(report['A']['gates'].values()) else 'FAIL'
    except KeyboardInterrupt:
        report['status']='NOT RUN' if 'A' not in report else 'PARTIAL'
        report['interrupted']=True
        print('Interrupted during evaluation',flush=True)
    except Exception:
        report['error']=traceback.format_exc()
        print(report['error'],flush=True)
    finally:
        after=protected()
        frozen=after==before and bool(report.get('integrity',{}).get('files')) and bool(
            report.get('integrity',{}).get('additional')) and all(report.get('integrity',{}).get('weights',{}).values())
        report['protected_integrity']=frozen
        if after!=before or ('integrity' in report and not frozen):
            report['status']='FAIL'
        write(folder/'historical_integrity.json',dict(before=before,after=after,integrity=report.get('integrity')))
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
                if path.is_file() and path.suffix in ('.md','.py'):
                    archive.write(path,'implementation/'+path.name)
        print(report['status'],folder,flush=True)
    return int(report['status']!='PARTIAL')


if __name__=='__main__':
    raise SystemExit(main())

