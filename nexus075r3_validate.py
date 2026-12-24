"""Development validation only. Every inference uses the interactive handle_turn API."""
import argparse
import json
import sys
import time
from pathlib import Path
import traceback
import torch
from nexus.checkpoint import file_hash
from nexus075r3_core import Nexus075R3Core
import nexus072_benchmark_compare as legacy

ROOT=Path(__file__).resolve().parent
CASES=[
('Reservoir Delta contains 49 liters. Each day it loses 4 liters. How many liters after 3 days?',37),
('Aster has 24 apples. Aster uses 3 apples. How many apples remain?',21),
('Lena has 20 coins. Lena spends 5 coins. How many coins now?',15),
('Riva starts with 17 shells. Riva collects 4 shells. How many shells now?',21),
('warehouse holds 36 crates. warehouse gains 4 crates. How many crates remain?',40),
('VEGA holds 90 liters. VEGA drains 7 liters every hour. How many liters after 5 hours?',55),
('Zed has 3 boxes of 7 books each. Zed gains 2 books every day. How many books after 4 days?',29),
('Zed has 12 books. If Zed has more than 6 books, Zed loses 3 books. How many books remain?',9),
('Zed has 5 books. If Zed has more than 6 books, Zed loses 3 books. How many books remain?',5),
('Nora has 13 books. Nora has 8 pens. Nora gains 4 pens. How many pens does Nora have?',12),
('Tank Alpha starts with 100 liters. Tank Alpha gains 50 liters. Tank Alpha loses 30 liters. How many liters remain?',120),
('Depot North starts with 20 crates. Depot North gains 10 crates every cycle. How many crates after 3 cycles?',50),
('mira has 23 coins. mira spends 6 coins. How many coins now?',17),
('Orla has 18 apples. Orla eats 3 apples. How many apples remain?',15),
('Tank Nova contains 33 liters of oil. Tank Nova contains 17 liters of water. Tank Nova loses 4 liters of water. How many liters of water remain?',13),
('Vera has 19 coins. Otis has 7 coins. Vera gives Otis 4 coins. How many coins does Otis have?',11),
('Reservoir Iris contains 62 liters. Each day it loses 5 liters. How many liters after 4 days?',42),
('Pia has 4 boxes of 9 pens each. Pia loses 2 pens. How many pens now?',34),
('Uma has 6 gems. Uma gains 3 gems. Uma gains 3 gems. How many gems remain?',12),
('Ravi has 30 books. Ravi loses 2 books every day. How many books after 7 days?',16),
]
NEG=[
'Vega has 9 liters. Vega loses 3 liters every hour. How many liters after 2 days?',
'Vega has 9 liters. Vega gains 3 books. How many liters remain?',
'Vega has 9 liters. Vega gains 3 liters. How many liters and how many bottles?',
'Vega has 9 liters. Vega gains 3 liters. How many apples remain?',
'Vega has 9 liters. Vega loses 3 liters. How many liters does Zora have?',
'Vega has 9 liters. Vega loses 3 liters. The meter reports 1 liter. How many liters remain?',
'Vega has 9 liters. Vega loses 3 liters. If it drops below 7 liters, the alarm activates. How many liters remain?',
'Vega has 9 liters. Vega loses 3 liters. How many liters after 3 days?',
'Vega loses 3 liters. How many liters remain?',
'Vega has 9 liters. Vega gains 2 liters. How many liters remain? How many crates remain?',
'Vega has 9 liters. Vega gains 2 liters. Vega loses 3 liters and 1 bottle. How many liters remain?',
'What is 4 + 7 and why?',
]

def resolved(r):
    return r['overall_status']=='VERIFIED_RESOLVED'

def values(r):
    return list((r['objectives'][0].get('answer') or {}).get('requested_values',{}).values()) if resolved(r) else []

def run(core,rep):
    def turn(scope,text,**kw):
        r=core.handle_turn(text,scope=scope,**kw)
        rep['turns'].append(dict(scope=scope,text=text,report=r))
        return r
    tests=rep['tests']
    comparisons=[]
    for i,(prompt,target) in enumerate(CASES):
        core.control=False
        full=turn(f'full{i}',prompt)
        core.control=True
        without=turn(f'off{i}',prompt)
        core.control=False
        # The unmodified R2 extraction is a separate, literal regex-only control.
        import nexus075r2_binding_verifier as raw
        b=raw.extract_typed_quantitative_binding(prompt,raw.ScopedCognitiveMemory075R2('control'))
        literal=raw.execute_binding_via_015g_vm(core.rt,b)
        o=full['objectives'][0]
        changed=bool(o.get('revision_round') and o['recovery_trace'] and
                     o['recovery_trace'][0]['faulty_output']['plan']!=o['answer']['plan'])
        comparisons.append(dict(index=i,target=target,actual=values(full),removed=values(without),
            regex_only=literal,natural_revision=changed,correct=values(full)==[target]))
        tests[f'quantity_{i}']=values(full)==[target]
    rep['comparison']=comparisons
    core.control='remove_coreference'
    ablated=turn('remove_coreference',CASES[0][0])
    core.control=False
    tests['remove_only_coreference']=comparisons[0]['correct'] and not resolved(ablated)
    tests['graph_effect']=any(c['correct'] and c['removed']!=c['actual'] and
        list(c['regex_only'].get('final_values',{}).values())!=c['actual'] for c in comparisons)
    tests['natural_recovery']=any(c['correct'] and c['natural_revision'] for c in comparisons)
    for i,p in enumerate(NEG):
        r=turn(f'neg{i}',p)
        tests[f'abstain_{i}']=not resolved(r) and not r['history']
    for i,(p,n) in enumerate([
        ('Tank Orion starts with 100 liters. Tank Orion gains 30 liters. How many liters now?',130),
        ('Now Tank Orion loses 45 liters. How many liters remain?',85),
        ('How many liters did Tank Orion have initially?',100),
        ('How many liters does Tank Orion have now?',85)]):
        r=turn('dialog',p)
        tests[f'memory_{i}']=values(r)==[n]
    tests['scope']=not resolved(turn('separate','How many liters does Tank Orion have now?'))
    tests['intermediate']=any(t['result']==130 for entry in r['history'] for t in entry['intermediate'])
    tests['initial_inventory']=values(turn('dialog','What was the initial inventory?'))==[100]
    tests['current_inventory']=values(turn('dialog','What is the current inventory?'))==[85]
    tests['math']=turn('math','(7 + 5) * 3')['objectives'][0]['answer']['answer']==36
    tests['geometry']=resolved(turn('geo','/cartography'))
    for mode in ('neural','random'):
        selected=[]
        for i,p in enumerate(['What is (7 + 5) * 3?',CASES[1][0],CASES[10][0],legacy.PROBES[0][1],legacy.PROBES[1][1]]):
            trial=turn(f'{mode}{i}',p,mode=mode)
            selected.extend(e['teacher_dist_diag'][e['selected']] for o in trial['objectives'] for e in o['events'] if e.get('selected'))
        rep[mode+'_relevance']=sum(0<d<16 for d in selected)/max(1,len(selected))
    tests['hrl_advantage']=rep['neural_relevance']>rep['random_relevance']
    for i,(p,f,want) in enumerate([
        (CASES[10][0],'missing_operation',[120]),(CASES[10][0],'incorrect_quantity',[120]),
        (CASES[11][0],'incomplete_temporal',[50]),(legacy.PROBES[3][1],'incorrect_entity_binding',[9,11])]):
        r=turn(f'fault{i}',p,inject_binding_fault=f)
        o=r['objectives'][0]
        tests[f'injected_{i}']=values(r)==want and o.get('revision_round')==1 and bool(o['recovery_trace'][0]['faulty_output']['trace'])
    for pid,p,targets in legacy.PROBES:
        r=turn(pid,p)
        a=r['objectives'][0]['answer']
        tests[pid]=resolved(r) and (values(r)==[9,11] if pid.startswith('P4') else legacy._check_hit(str(a),targets,pid))
    r=turn('multi','Every authorized member possesses a silver seal. Daren does not possess a silver seal. '
        '1. Determine whether Daren can be an authorized member. 2. What is the population of the unknown city of Xylar?')
    tests['multi']=r['overall_status']=='PARTIALLY_RESOLVED' and len(turn('multi','6 * 7')['retained_unresolved_in_scope'])==1
    # Public witness environment only. Hidden labels are never passed to inference.
    with (ROOT/'runs/NEXUS-012R6/exam_1.jsonl').open(encoding='utf8') as fp:
        for i in range(3):
            row=json.loads(next(fp))
            window={k:row[k] for k in ('id','neural','bayes','preds','witness_predictions','witnesses')}
            r=turn(f'w{i}','Verify the supplied evidence.',extra_state={'witness_window':window})
            a=r['objectives'][0]['answer']
            tests[f'witness_{i}']=resolved(r) and a['prediction']==row['expected']
    for source,value in [('a',2),('a',16),('b',16)]:
        core.evidence_memory.record('ledger',source,value,'input')
    r=turn('ledger','Verify the supplied evidence.',extra_state={'scope':'ledger','sources':['a','b']})
    tests['quarantine']=r['objectives'][0]['answer']['quarantined_sources']==['a']
    tests['008_executed']=any(o.get('verification',{}).get('relations') for row in rep['turns'] for o in row['report']['objectives'])

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--device',default='cuda')
    args=parser.parse_args()
    start=time.perf_counter()
    folder=ROOT/'runs/NEXUS-075R3-TRUNK'/str(time.time_ns())
    folder.mkdir(parents=True,exist_ok=False)
    rep=dict(version='NEXUS-075R3',promotion=False,status='INCOMPLETE',turns=[],tests={},
             command=sys.argv,parent='015IR3/1797421359369708400 + 021R1/1797440035396950500',
             new_parameters=0,training_steps=0)
    try:
        paths=list(ROOT.glob('nexus075r[23]*.py'))+[ROOT/'runs/NEXUS-071R4R13-ACADEMY/selected.pt',
            ROOT/'runs/NEXUS-012R6/premise_verifier.pt',ROOT/'runs/NEXUS-075R2-TRUNK/validation_report_075r2.json']
        rep['inputs']={str(p.relative_to(ROOT)):file_hash(p) for p in paths}
        core=Nexus075R3Core(device=args.device)
        rep.update(device=core.device_str,runtime=core.rt_report)
        run(core,rep)
        core.rt.finish()
        rep['tests']['integrity']=all(file_hash(ROOT/k)==h for k,h in rep['inputs'].items())
        rep['status']='DEVELOPMENT_ONLY' if all(rep['tests'].values()) else 'PARTIAL'
    except Exception:
        rep['error']=traceback.format_exc()
        print(rep['error'])
    finally:
        rep.update(seconds=time.perf_counter()-start,peak_cuda_bytes=torch.cuda.max_memory_allocated())
        with (folder/'summary.json').open('x',encoding='utf8') as fp:
            json.dump(rep,fp,ensure_ascii=False,indent=2,default=str)
        print(folder,rep['status'],sum(rep['tests'].values()),'/',len(rep['tests']))
        print('Failed', [k for k,v in rep['tests'].items() if not v])
    return int(rep['status']!='DEVELOPMENT_ONLY')

if __name__=='__main__':
    raise SystemExit(main())

