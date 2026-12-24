"""012R2: learned evidence adjudication, bounded secondary evidence, robust graph queries.
Synthetic calibrated provenance; no general truth claims, network calls or core training.
"""
import argparse, random, time, zipfile, json, copy
from dataclasses import dataclass, asdict
from collections import Counter, defaultdict
from pathlib import Path
import torch
from torch import nn
import nexus012r as prev
from nexus.config import digest
from nexus.checkpoint import file_hash, write_json
from nexus.learning import setup, device_for

ROOT=Path(__file__).resolve().parent
r9=prev.r9; r7=prev.r7; r6=prev.r6; ABSTAIN=r6.ABSTAIN
UNKNOWN=2; MAX_ORIGINS=32; MAX_ROWS=128
FAMILIES=('clear','wrong_majority','duplicates','revision','credible_conflict','weak_only','seek_resolve','seek_conflict')
ARMS=('strict','majority','rule','neural','hybrid','oracle')
@dataclass(frozen=True)
class Record:
    origin:int
    revision:int
    claim:int
    hits:int
    trials:int
@dataclass(frozen=True)
class Case:
    id:str
    family:str
    initial:tuple
    reserve:tuple
    first:int
    final:int

# Origin/revision metadata is supplied by a trusted local catalog in this experiment.
# Identical copies are not independent. Inconsistent same-revision metadata fails closed.
def active(rows):
    if not rows or len(rows)>MAX_ROWS:raise ValueError('invalid record count')
    keys={};latest={}
    for r in rows:
        if type(r) is not Record or not (0<=r.origin<MAX_ORIGINS and 1<=r.revision<=100 and r.claim in (0,1) and 0<=r.hits<=r.trials<=100 and r.trials>0):raise ValueError('invalid evidence metadata')
        k=(r.origin,r.revision)
        if k in keys and keys[k]!=r:raise ValueError('equivocal source revision')
        keys[k]=r
        if r.origin not in latest or r.revision>latest[r.origin].revision:latest[r.origin]=r
    return tuple(latest[k] for k in sorted(latest))

def make_case(rng,family,id,stress=False):
    truth=rng.randrange(2); rows=[];reserve=[];origin_ids=rng.sample(range(MAX_ORIGINS),MAX_ORIGINS);i=0
    def add(claim,strong,target=rows):
        nonlocal i
        n=rng.randrange(20,101);p=rng.uniform(.91,1) if strong else rng.uniform(.03,.65)
        r=Record(origin_ids[i],rng.randrange(2,15),claim,round(n*p),n);i+=1;target.append(r);return r
    def weak(n,opposite=False):
        for _ in range(n):add(1-truth if opposite else rng.randrange(2),False)
    weak(rng.randrange(2,6) if not stress else rng.randrange(8,15))
    first=final=truth
    if family=='clear':
        for _ in range(rng.randrange(1,4)):add(truth,True)
    elif family=='wrong_majority':
        weak(rng.randrange(5,9),True);add(truth,True)
    elif family=='duplicates':
        bad=add(1-truth,False);rows.extend([bad]*rng.randrange(8,16 if not stress else 45));add(truth,True)
    elif family=='revision':
        r=add(truth,True);rows.append(Record(r.origin,r.revision-1,1-truth,r.hits,r.trials))
    elif family=='credible_conflict':
        add(truth,True);add(1-truth,True);first=final=UNKNOWN
    elif family=='weak_only':first=final=UNKNOWN
    elif family=='seek_resolve':
        first=UNKNOWN;add(truth,True,reserve)
    elif family=='seek_conflict':
        first=final=UNKNOWN;add(truth,True,reserve);add(1-truth,True,reserve)
    else:raise ValueError(family)
    rng.shuffle(rows);rng.shuffle(reserve)
    return Case(id,family,tuple(rows),tuple(reserve),first,final)

def fingerprint(c):
    # Ignore IDs, origin names and presentation order; retain independent-source grouping.
    a=active(c.initial); b=active(c.initial+c.reserve)
    return digest([sorted((r.claim,r.hits,r.trials) for r in a), sorted((r.claim,r.hits,r.trials) for r in b)])

def dataset(seed,n,seen,stress=False):
    rng=random.Random(seed);out=[]
    for i in range(n):
        family=FAMILIES[i%len(FAMILIES)]
        for _ in range(1000):
            c=make_case(rng,family,f'{seed}-{i}',stress);key=fingerprint(c)
            if key not in seen:seen.add(key);out.append(c);break
        else:raise RuntimeError('evidence split exhausted')
    rng.shuffle(out);return out

def tensorize(rows,d):
    # Source-level representation, not a precomputed anomaly label. Claim polarity
    # routes each source into its candidate evidence set; no truth/target at inference.
    a=torch.zeros(len(rows),2,MAX_ORIGINS,3);m=torch.zeros(len(rows),2,MAX_ORIGINS,dtype=torch.bool)
    for i,rs in enumerate(rows):
        for j,r in enumerate(active(rs)):
            a[i,r.claim,j]=torch.tensor([r.hits/r.trials,r.trials/100,1.]);m[i,r.claim,j]=True
    return a.to(d),m.to(d)

class EvidenceNet(nn.Module):
    def __init__(self):
        super().__init__();self.enc=nn.Sequential(nn.Linear(3,32),nn.SiLU(),nn.Linear(32,32),nn.SiLU());self.score=nn.Sequential(nn.Linear(130,64),nn.SiLU(),nn.Linear(64,3))
    def forward(self,x,m):
        v=self.enc(x);mask=m.unsqueeze(-1);mx=v.masked_fill(~mask,-1e4).amax(2);mx=torch.where(m.any(2).unsqueeze(-1),mx,0.)
        mean=(v*mask).sum(2)/m.sum(2).clamp_min(1).unsqueeze(-1)
        return self.score(torch.cat((mx.flatten(1),mean.flatten(1),m.any(2).float()),1))

@torch.no_grad()
def predict(model,rows,d,threshold=.90):
    model.eval();out=[]
    for i in range(0,len(rows),128):
        prob=model(*tensorize(rows[i:i+128],d)).softmax(-1);score,idx=prob.max(-1)
        out.extend((int(k) if s>=threshold else UNKNOWN,float(s)) for k,s in zip(idx.tolist(),score.tolist()))
    return out

def baseline(rows,arm):
    a=active(rows)
    if arm=='strict':
        v={r.claim for r in a};return next(iter(v)) if len(v)==1 else UNKNOWN
    if arm=='majority':
        # Naive vote counts active copies individually, with stale versions removed.
        keys={(r.origin,r.revision) for r in a};c=Counter(r.claim for r in rows if (r.origin,r.revision) in keys)
        return 0 if c[0]>c[1] else 1 if c[1]>c[0] else UNKNOWN
    if arm=='rule':
        v={r.claim for r in a if r.hits/r.trials>=.85};return next(iter(v)) if len(v)==1 else UNKNOWN
    raise ValueError(arm)

def train(model,trainrows,dev,d,steps,seed):
    # Initial and post-retrieval examples, including unresolved conflicts.
    rs=[(c.initial,c.first) for c in trainrows]+[(c.initial+c.reserve,c.final) for c in trainrows if c.reserve]
    x,m=tensorize([a for a,b in rs],d);y=torch.tensor([b for a,b in rs],device=d)
    dv=[(c.initial,c.first) for c in dev]+[(c.initial+c.reserve,c.final) for c in dev if c.reserve]
    dx,dm=tensorize([a for a,b in dv],d);dy=torch.tensor([b for a,b in dv],device=d)
    opt=torch.optim.AdamW(model.parameters(),lr=.002);rng=random.Random(seed);best=None;log=[]
    for step in range(1,steps+1):
        model.train();idx=torch.tensor(rng.choices(range(len(rs)),k=128),device=d);opt.zero_grad(set_to_none=True);loss=nn.functional.cross_entropy(model(x[idx],m[idx]),y[idx]);loss.backward();opt.step()
        if step%128==0 or step==steps:
            model.eval()
            with torch.no_grad():
                prob=model(dx,dm).softmax(-1);conf,p=prob.max(-1);p=torch.where(conf>=.9,p,UNKNOWN);wrong=((p!=dy)&(p!=UNKNOWN)).sum().item();correct=(p==dy).sum().item();key=(-wrong,correct)
            log.append(dict(step=step,loss=float(loss.detach()),correct=correct,total=len(dv),false_accept=wrong));print('DEV',log[-1],flush=True)
            if best is None or key>best[0]:best=(key,copy.deepcopy(model.state_dict()),step)
    model.load_state_dict(best[1]);return log,best[2]

def decisions(model,cases,d):
    # Exactly one evidence request when initially uncertain. No arbitrary web search.
    initial=predict(model,[c.initial for c in cases],d);out=[]
    # Only request reserve evidence when a neural or hybrid arm needs it.
    requested=[i for i,(c,(p,_)) in enumerate(zip(cases,initial)) if p==UNKNOWN or p!=baseline(c.initial,'rule')]
    later=dict(zip(requested,predict(model,[cases[i].initial+cases[i].reserve for i in requested],d)))
    for i,(c,(p,conf)) in enumerate(zip(cases,initial)):
        q,conf2=later.get(i,(p,None));arms={}
        for arm in ARMS:
            if arm=='oracle':a=c.first
            elif arm=='neural':a=p
            elif arm=='hybrid':
                x=baseline(c.initial,'rule');a=p if p==x else UNKNOWN
            else:a=baseline(c.initial,arm)
            # Reserve availability is not a feature. A request may return no records.
            sought=a==UNKNOWN;end=a;admitted=c.initial
            if sought:
                admitted=c.initial+c.reserve
                if arm=='oracle':end=c.final
                elif arm=='neural':end=q
                elif arm=='hybrid':
                    y=baseline(admitted,'rule');end=q if q==y else UNKNOWN
                else:end=baseline(admitted,arm)
            current=active(admitted)
            arms[arm]=dict(initial=a,final=end,seek=sought,records_retrieved=len(c.reserve) if sought else 0,
                accepted_origins=[r.origin for r in current if r.claim==end],
                quarantined_origins=[r.origin for r in current if r.claim!=end])
        out.append(dict(id=c.id,family=c.family,initial=[asdict(r) for r in c.initial],reserve=[asdict(r) for r in c.reserve],expected_initial=c.first,expected_final=c.final,confidence=conf,confidence_after=conf2,arms=arms))
    return out

def evidence_metrics(rows):
    stats={}
    for arm in ARMS:
        by=defaultdict(Counter)
        for row in rows:
            a=row['arms'][arm];g=row['expected_final'];p=a['final']
            for k in ('all',row['family']):
                s=by[k];s['total']+=1;s['correct']+=p==g;s['initial_correct']+=a['initial']==row['expected_initial'];s['false_accept']+=p!=UNKNOWN and p!=g;s['unnecessary_quarantine']+=p==UNKNOWN and g!=UNKNOWN;s['seek']+=a['seek'];s['recovered']+=row['expected_initial']==UNKNOWN and g!=UNKNOWN and p==g
        stats[arm]={k:dict(v) for k,v in by.items()}
    return stats

@dataclass(frozen=True)
class Query:
    id:str
    edges:tuple
    disputed:tuple
    start:str
    goal:str
    family:str

def make_queries(rows,seed,ban):
    rng=random.Random(seed);out=[]
    for i,row in enumerate(rows):
        for _ in range(10000):
            n=rng.choice((8,12,16));nodes=rng.sample(list(r7.SYMBOLS),n);a,b,c,*rest=nodes;goal=rest[-1]
            # Two query regimes; uncertain edge can change shortest distance or be irrelevant.
            relevant=i%2==0
            spine=[a,b,c,goal];other=[v for v in nodes if v not in spine]
            es=set(zip(spine,spine[1:]));es.update(zip(other,other[1:]));es.add((other[-1],other[0]))
            for _j in range(rng.randrange(1,5)):
                u,v=rng.sample(other,2);es.add((u,v))
            edge=(a,goal) if relevant else (other[0],other[-1]);es.discard(edge);e=tuple(sorted(es));e1=tuple(sorted(es|{edge}));keys={r9.r5.gh(e),r9.r5.gh(e1)}
            if len(keys)==2 and not keys&ban:ban.update(keys);break
        else:raise RuntimeError('graph split exhausted')
        out.append(Query(row['id'],e,edge,a,goal,'relevant' if relevant else 'irrelevant'))
    return out

def worlds(q,decision):
    if decision not in (0,1,UNKNOWN):raise ValueError('invalid decision')
    e=q.edges;e1=tuple(sorted(set(e)|{q.disputed}));return (e,e1) if decision==UNKNOWN else (e1,) if decision==1 else (e,)

def consensus(values):
    return values[0] if values and values[0]!=ABSTAIN and all(v==values[0] for v in values) else ABSTAIN

@torch.no_grad()
def integrated(models,rows,queries,d,bs):
    # Evaluate both candidate worlds independently of labels. Cached for controlled
    # comparisons; cost counters are logical per-arm, not real latency.
    jobs=[]
    for q in queries:
        for e in worlds(q,UNKNOWN):jobs.append(r7.Input(q.id,e,q.start,q.goal,q.family,len(set(x for edge in e for x in edge)),'base'))
    cache=r7.encode(models['core'],jobs,d,8);data=r6.transitions(models['head'],jobs,cache,d,bs);preds=[];cost=[]
    for i in range(0,len(jobs),bs):
        p,c,_,_=r6.rollout(tuple(x[i:i+bs] for x in data),'learned',models['controller'],r9.REF['thresholds']['learned'],15,d);preds+=p.tolist();cost+=c.tolist()
    records=[];stats={a:defaultdict(Counter) for a in ARMS}
    for i,(row,q) in enumerate(zip(rows,queries)):
        p=preds[2*i:2*i+2];c=cost[2*i:2*i+2]
        gold=row['expected_final'];expected=consensus([r7.teacher(e,q.start)[r9.IDX[q.goal]] for e in worlds(q,gold)])
        rec=dict(query=asdict(q),expected=expected,world_predictions=p,world_steps=c,arms={})
        for arm in ARMS:
            a=row['arms'][arm]['final'];inds=(0,1) if a==UNKNOWN else (a,);v=consensus([p[j] for j in inds]);steps=sum(c[j] for j in inds)
            for k in ('all',q.family):
                s=stats[arm][k];s['total']+=1;s['correct']+=v==expected;s['wrong']+=v!=ABSTAIN and v!=expected;s['abstain']+=v==ABSTAIN;s['unnecessary_abstain']+=v==ABSTAIN and expected!=ABSTAIN;s['worlds']+=len(inds);s['steps']+=steps;s['resolved_despite_uncertainty']+=a==UNKNOWN and expected!=ABSTAIN and v==expected
            rec['arms'][arm]=dict(decision=a,prediction=v,worlds=len(inds),steps=steps)
        records.append(rec)
    return {a:{k:dict(v) for k,v in s.items()} for a,s in stats.items()},records

def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--run',type=Path,default=Path('runs/NEXUS-012R2'));p.add_argument('--checkpoints',type=Path,default=Path('runs'));p.add_argument('--device',choices=('auto','cpu','cuda'),default='auto');p.add_argument('--seed',type=int,default=161327);p.add_argument('--steps',type=int,default=1024);p.add_argument('--eval-batch',type=int,default=16);p.add_argument('--small',action='store_true');p.add_argument('--evidence-only',action='store_true');p.add_argument('--audit-only',action='store_true');a=p.parse_args(argv)
    if min(a.steps,a.eval_batch)<1:p.error('invalid budget')
    d=device_for(a.device);setup(a.seed,d);model=EvidenceNet().to(d)
    if a.audit_only:print('AUDIT',sum(p.numel() for p in model.parameters()),predict(model,[(Record(0,1,1,95,100),)],d));return
    root=a.run;root.mkdir(parents=True,exist_ok=False);t=time.perf_counter();seen=set();prev.base.reset_mem(d)
    trainrows=dataset(a.seed,8192 if not a.small else 512,seen);dev=dataset(a.seed+1,1024 if not a.small else 128,seen)
    log,step=train(model,trainrows,dev,d,a.steps,a.seed);torch.save(dict(model=model.state_dict(),step=step,threshold=.9),root/'candidate.pt');write_json(root/'training.json',log)
    models=None;hashes={};ban=set()
    if not a.evidence_only:
        models,hashes,_=r9.load_models(a,d)
        if not a.small:ban=prev.base.history()
    manifest=dict(seed=a.seed,steps=a.steps,small=a.small,evidence_only=a.evidence_only,sources={**prev.sources(),**{k:file_hash(ROOT/k) for k in ('nexus012r2.py','tests/test_nexus012r2.py')}},checkpoints=hashes,train_digest=digest([asdict(c) for c in trainrows]),dev_digest=digest([asdict(c) for c in dev]),training=len(trainrows),dev=len(dev),params=sum(p.numel() for p in model.parameters()),selected_step=step,device=str(d),historical_graphs=len(ban),threshold=.9)
    summary=dict(exams=[])
    for rep in range(2):
        seed=a.seed+100003*(rep+1);cases=dataset(seed,1024 if not a.small else 64,seen,stress=bool(rep));rows=decisions(model,cases,d);metrics=evidence_metrics(rows);r9.jsonl(root/f'evidence_{rep+1}.jsonl',rows)
        checks={}
        for arm in ('neural','hybrid'):
            s=metrics[arm]['all'];checks[arm+'_accuracy']=s['correct']>=.98*s['total'];checks[arm+'_false_accept']=s['false_accept']==0
            checks[arm+'_families']=all(metrics[arm][f]['correct']>=.95*metrics[arm][f]['total'] for f in FAMILIES)
        exam=dict(seed=seed,stress=bool(rep),evidence=metrics,checks=checks,digest=digest([asdict(c) for c in cases]))
        if models is not None:
            # Balanced families, both relevance modes, fixed sample before inference outcomes.
            picked=[]
            for family in FAMILIES:picked.extend([r for r in rows if r['family']==family][:12 if not a.small else 2])
            qs=make_queries(picked,seed+7,ban);metrics2,rec=integrated(models,picked,qs,d,a.eval_batch);r9.jsonl(root/f'queries_{rep+1}.jsonl',rec);exam['integrated']=metrics2
            for arm in ('neural','hybrid'):
                s=metrics2[arm]['all'];checks[arm+'_joint']=s['correct']>=.95*s['total'] and s['wrong']==0
        exam['pass_all']=all(checks.values());summary['exams'].append(exam);print('EXAM',rep+1,{k:v['all'] for k,v in metrics.items()},checks,flush=True)
    for k,h in hashes.items():
        if file_hash(a.checkpoints/r9.CHECKPOINTS[k])!=h:raise RuntimeError('checkpoint changed')
    write_json(root/'manifest.json',manifest);summary.update(pass_all=not a.small and not a.evidence_only and bool(hashes) and all(e['pass_all'] for e in summary['exams']),evidence_pass=all(all(v for k,v in e['checks'].items() if not k.endswith('_joint')) for e in summary['exams']),seconds=time.perf_counter()-t,memory=prev.base.mem(d),output_hashes={f.name:file_hash(f) for f in root.iterdir() if f.is_file()});write_json(root/'summary.json',summary)
    report=root.parent/f'{root.name}_report_{time.strftime("%Y%m%d_%H%M%S")}_{time.time_ns()%1000000000:09d}.zip'
    with zipfile.ZipFile(report,'x',zipfile.ZIP_DEFLATED) as z:
        for f in root.iterdir():
            if f.is_file() and f.suffix!='.pt':z.write(f,f.name)
        for k in manifest['sources']:z.write(ROOT/k,'source/'+k)
    print('REPORT',report,'PASS',summary['pass_all'],'EVIDENCE',summary['evidence_pass'],flush=True)
if __name__=='__main__':main()
