"""Private laboratory process. Its simulation and scoring are never imported by HRL."""
from collections import Counter
import json
import random
import sys

from protocol082 import ATOMS,BUDGET,MODES,NODES,SEED,receipt_key


def scene(rng,name):
    edges=[]
    for rel in ('R','S'):
        order=rng.sample(NODES,len(NODES))
        edges.extend((rel,a,b) for a,b in zip(order,order[1:]+order[:1]))
    rng.shuffle(edges)
    return dict(id=name,start=rng.choice(NODES),edges=edges)


def run_hidden(program,probe):
    """Private simulator of the physical apparatus, never a learner candidate solver."""
    table={(rel,'forward',a):b for rel,a,b in probe['edges']}
    table.update({(rel,'inverse',b):a for rel,a,b in probe['edges']})
    value=probe['start']
    for atom in program:
        value=table[(*ATOMS[atom],value)]
    return value


def programs_for_pair(rng,used):
    programs=[]
    for _ in range(100):
        p=tuple(rng.choices(tuple(ATOMS),k=2))
        if p in used or (p[0][0]==p[1][0] and p[0]!=p[1]):
            continue
        programs.append(p)
        used.add(p)
        if len(programs)==2:
            return programs
    raise RuntimeError('laboratory program allocation exhausted')


def make_worlds():
    rng=random.Random(SEED)
    used=set()
    worlds={}
    for i in range(4):
        a,b=programs_for_pair(rng,used)
        def twin(name,collide):
            for _ in range(400):
                p=scene(rng,name)
                if (run_hidden(a,p)==run_hidden(b,p))==collide:
                    return p
            raise RuntimeError('counterfactual laboratory scene generation exhausted')
        probes=[twin('probe-0',True),twin('probe-1',False),scene(rng,'probe-2'),scene(rng,'probe-3')]
        withheld=[twin('holdout-0',False),twin('holdout-1',False),twin('cold',False)]
        calibration=scene(rng,'calibration')
        calibration['target']=rng.choice([k for k in NODES if k!=calibration['start']])
        for j,program in enumerate((a,b)):
            key=f'A-{i}-{j}'
            public=dict(id=key,pair=f'A-{i}',objective='predict_two_step_device',
                        depth=2,calibration=calibration,probes=probes,holdouts=withheld)
            worlds[key]=(public,program)
    return worlds


class Laboratory:
    def __init__(self):
        self.worlds=make_worlds()
        self.queries={}
        self.sealed=False
        self.scored=False

    def request(self,req):
        op=req['op']
        if op=='public' and not self.sealed:
            return [world for world,_ in self.worlds.values()]
        if op=='observe' and not self.sealed:
            arm,ident,name=(req[k] for k in ('arm','world','probe'))
            if arm not in MODES or ident not in self.worlds:
                raise ValueError('unknown experiment arm or scope')
            public,program=self.worlds[ident]
            choices={p['id']:p for p in public['probes']}
            used=self.queries.setdefault(receipt_key(arm,ident),[])
            if name not in choices or name in used or len(used)>=BUDGET:
                raise ValueError('unknown, repeated or out-of-budget observation')
            used.append(name)
            return dict(outcome=run_hidden(program,choices[name]),source=f'lab/{ident}/{name}',
                        certified=True,paid=len(used))
        if op=='seal' and not self.sealed:
            rows=req['predictions']
            keys={(r['arm'],r['world']) for r in rows}
            expected={(a,w) for a in MODES for w in self.worlds}
            if keys!=expected or len(rows)!=len(expected):
                raise ValueError('missing or duplicate prediction scope')
            self.predictions=rows
            self.sealed=True
            return dict(sealed=True,rows=len(rows))
        if op=='grade' and self.sealed and not self.scored:
            cold={receipt_key(r['arm'],r['world']):r for r in req['cold']}
            expected={receipt_key(a,w) for a in MODES for w in self.worlds}
            if set(cold)!=expected or len(req['cold'])!=len(expected):
                raise ValueError('missing or duplicate cold-process result')
            scores=Counter()
            results=[]
            for row in self.predictions:
                public,program=self.worlds[row['world']]
                key=receipt_key(row['arm'],row['world'])
                restored=cold[key]
                answer=[run_hidden(program,p) for p in public['holdouts']]
                warm=row['predictions']
                cold_values=restored['predictions']
                warm_score=[x==y for x,y in zip(warm,answer[:2],strict=True)]
                cold_score=[x==y for x,y in zip(cold_values,answer,strict=True)]
                grade=dict(arm=row['arm'],world=row['world'],pair=public['pair'],
                           paid=len(self.queries.get(key,[])),warm=warm_score,cold=cold_score,
                           exact_program=tuple(row['program'] or ())==program,
                           retained=bool(row['program'] and restored['program']==row['program']
                                         and cold_values[:2]==warm),
                           cold_transfer=bool(row['program'] and restored['program']==row['program']
                                              and all(cold_score)),
                           committed=bool(row['program']),observed=self.queries.get(key,[]))
                results.append(grade)
                scores[row['arm']]+=sum(warm_score)
            self.scored=True
            return dict(rows=results,warm_correct=scores,worlds=len(self.worlds))
        raise ValueError('operation not permitted in this laboratory phase')


def main():
    lab=Laboratory()
    for line in sys.stdin:
        try:
            print(json.dumps(dict(reply=lab.request(json.loads(line))),allow_nan=False),flush=True)
        except (ValueError,TypeError,KeyError) as exc:
            print(json.dumps(dict(error=str(exc))),flush=True)


if __name__=='__main__':
    main()
