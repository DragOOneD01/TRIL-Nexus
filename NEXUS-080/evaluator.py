"""Independent typed-world examiner and physical executor, with sealed grading."""
from collections import defaultdict
import hashlib
from itertools import product
import json
from pathlib import Path
import random
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'NEXUS-078'))
from evaluator import generate

MEMORY=ROOT/'NEXUS-079/runs/1797699152637207600/semantic_memory.jsonl'
PORTS=('R','S')
PROGRAM_DEPTH=3


def table(edges):
    return {(r,a):b for r,a,b in edges}


def transition(physical,start,port):
    middle=physical.get((port,start))
    return physical.get((port,middle)) if middle else None


def examiner():
    # The examiner derives legal physical action names from independently
    # acquired records. The candidate receives only scoped memory references.
    by_port={}
    for line in MEMORY.read_text(encoding='utf-8').splitlines():
        record=json.loads(line)
        links=dict(record['graph'])
        facts=dict(record['typed'])
        if facts.get('status')=='verified' and facts['port'] in PORTS:
            by_port.setdefault(facts['port'],links)
    rng=random.Random(800229)
    names=list('uv')
    rng.shuffle(names)
    labels=dict(zip(PORTS,names))
    refs={labels[port]:by_port[port] for port in PORTS}
    candidates=defaultdict(list)
    scenes={}
    # Brute-force uniqueness lives exclusively in the private evaluator.
    for seed in range(80400,80436):
        edges=generate(seed)[0]['scene']
        physical=table(edges)
        nodes=sorted({a for _,a,_ in edges})
        scene_id=hashlib.sha256(json.dumps(edges).encode()).hexdigest()[:14]
        scenes[scene_id]=edges
        for start in nodes:
            reached=defaultdict(list)
            for depth in range(1,PROGRAM_DEPTH+1):
                for program in product(PORTS,repeat=depth):
                    state=start
                    trace=[]
                    for port in program:
                        state=transition(physical,state,port)
                        trace.append(state)
                    reached[state].append((program,trace))
            for goal,programs in reached.items():
                shortest=[(ops,trace) for ops,trace in programs if len(ops)==len(programs[0][0])]
                if start!=goal and len(shortest)==1:
                    ops,trace=shortest[0]
                    if len(ops)>=2:
                        candidates[''.join(ops) if len(ops)==2 else 'depth3'].append((scene_id,start,goal,ops,trace))
    cases={}
    private={}
    ids=[]
    for group,n in [('RS',16),('SR',16),('RR',8),('SS',8),('depth3',16)]:
        rng.shuffle(candidates[group])
        if len(candidates[group])<n:
            raise ValueError(f'Exam construction insufficient: {group}')
        for index,(scene,start,goal,program,trace) in enumerate(candidates[group][:n]):
            ident=f'{rng.getrandbits(64):016x}'
            other=next(a for _,a,_ in scenes[scene] if a!=start)
            focus='beta' if len(ids)%2 else 'alpha'
            cases[ident]=dict(id=ident,scene_id=scene,scene=scenes[scene],operations=refs,
                initial={focus:start,'beta' if focus=='alpha' else 'alpha':other},
                objective=dict(entity=focus,state=goal),budget=3)
            private[ident]=dict(group=group,expected=[labels[x] for x in program],states=trace)
            ids.append(ident)
    for i,base in enumerate(ids[:24]):
        old=cases[base]
        ident=f'{rng.getrandbits(64):016x}'
        if i%2:
            current=old['initial'][old['objective']['entity']]
            scene=[edge for edge in old['scene'] if edge[1]!=current]
            cases[ident]=dict(old,id=ident,scene=scene,scene_id=ident)
            private[ident]=dict(group='unsatisfied',expected=None)
        else:
            cases[ident]=dict(old,id=ident,objective=dict(entity=old['objective']['entity'],state=None))
            private[ident]=dict(group='insufficient',expected=None)
    records=[]
    sealed=False
    def execute(case,proposal):
        if not isinstance(proposal,list) or not 1<=len(proposal)<=case['budget']:
            return dict(status='INVALID',reason='empty or outside budget',executed=[])
        states=dict(case['initial'])
        physical=table(case['scene'])
        executed=[]
        for i,step in enumerate(proposal):
            if (not isinstance(step,dict) or set(step)!={'operation','entity','occurrence','before','after'} or
                step['operation'] not in refs or step['entity'] not in states or step['occurrence']!=i+1):
                return dict(status='INVALID',reason='operation, argument or occurrence invalid',executed=executed)
            ent=step['entity']
            after=transition(physical,states[ent],next(port for port in PORTS if labels[port]==step['operation']))
            if after is None:
                return dict(status='INVALID',reason='precondition unsatisfied',executed=executed)
            before=states[ent]
            states[ent]=after
            executed.append(dict(operation=step['operation'],entity=ent,occurrence=i+1,before=before,after=after))
        value=states[case['objective']['entity']]
        trace_valid=proposal==executed
        success=(trace_valid and value==case['objective']['state'] and all(
            states[k]==v for k,v in case['initial'].items() if k!=case['objective']['entity']))
        return dict(status='VERIFIED' if success else 'INCORRECT',executed=executed,states=states,
                    trace_valid=trace_valid,objective_met=bool(success))
    def respond(message):
        nonlocal sealed
        op=message['op']
        if op=='seal':
            sealed=True
            return True
        if (op=='grade')!=sealed:
            raise ValueError('Public and private phases do not overlap')
        if op=='public':
            return list(cases.values())
        if op=='execute':
            case=cases[message['id']]
            result=execute(case,message['proposal'])
            records.append(dict(id=case['id'],arm=message['arm'],**result))
            return result
        if op=='grade':
            return dict(answers=private,executions=records)
        raise ValueError('Unsupported protocol operation')
    for line in sys.stdin:
        try:
            print(json.dumps(dict(reply=respond(json.loads(line)))),flush=True)
        except (ValueError, KeyError) as exc:
            print(json.dumps(dict(error=str(exc))),flush=True)


if __name__=='__main__':
    examiner()

