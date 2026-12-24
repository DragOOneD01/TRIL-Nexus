"""012R3: selective neural evidence assessment under overlap, drift and dependence.
All evidence is simulated. Source cards expose history, not future claims. Truth and
latent reliability are used only for training/evaluation and privileged oracle.
No internet access or changes to cognitive checkpoints.
"""
import argparse, copy, json, math, random, time, zipfile
from collections import Counter, defaultdict
from dataclasses import dataclass, asdict
from pathlib import Path
import torch
from torch import nn
import nexus012r2 as prev
from nexus.config import digest
from nexus.checkpoint import file_hash, write_json
from nexus.learning import setup, device_for
ROOT=Path(__file__).resolve().parent
r9,r7,r6=prev.r9,prev.r7,prev.r6
UNKNOWN=2; ABSTAIN=r6.ABSTAIN
FAMILIES=('overlap','drift','context','duplicates','hidden_copies','sparse','mixed','misleading_history')
ARMS=('majority','fixed_rule','bayes','neural','hybrid','oracle')
MAX_ROWS=48; BUDGETS=(0,1,3)
RISK=.02
@dataclass(frozen=True)
class Card:
    origin:int
    group:int # -1 means dependence unreported
    hits:int
    trials:int
    recent_hits:int
    recent_trials:int
    context_hits:int
    context_trials:int
@dataclass(frozen=True)
class Record:
    card:Card
    claim:int
@dataclass(frozen=True)
class Case:
    id:str
    family:str
    initial:tuple
    reserve:tuple
    truth:int
    latent:tuple # (origin, true group, current accuracy); oracle only

def clip(x,a=.03,b=.97):return max(a,min(b,x))
def sample_hits(rng,p,n):return sum(rng.random()<p for _ in range(n))
def make_case(rng,family,id,stress=False):
    truth=rng.randrange(2); initial=[];reserve=[];latent=[];origin=0
    def group(g,target,copies=1,hidden=False):
        nonlocal origin
        hist=rng.uniform(.44,.94); recent=clip(hist+rng.gauss(0,.12)); context=clip(recent+rng.gauss(0,.13))
        if family in ('drift','mixed'):recent=clip(hist+rng.choice((-1,1))*rng.uniform(.16,.42));context=clip(recent+rng.gauss(0,.09))
        if family in ('context','mixed'):context=clip(recent+rng.choice((-1,1))*rng.uniform(.18,.4))
        if family=='misleading_history':hist=rng.uniform(.72,.98);recent=clip(hist-rng.uniform(.25,.55));context=clip(recent+rng.gauss(0,.08))
        # Unobserved change makes perfect truth prediction impossible.
        p=clip(context+rng.gauss(0,.07 if not stress else .13)); claim=truth if rng.random()<p else 1-truth
        nh=rng.randint(12,80);nr=rng.randint(4,32);nc=rng.randint(4,28)
        if family=='sparse':nh,nr,nc=rng.randint(2,12),rng.randint(1,6),rng.randint(0,4)
        h=sample_hits(rng,hist,nh); rr=sample_hits(rng,recent,nr);cc=sample_hits(rng,context,nc)
        for j in range(copies):
            # Republished claims share history/cue, but some copies perturb metadata.
            hh=max(0,min(nh,h+(rng.choice((-1,0,1)) if j and hidden else 0)))
            card=Card(origin,-1 if hidden else g,hh,nh,rr,nr,cc,nc)
            target.append(Record(card,claim));latent.append((origin,g,p));origin+=1
    n=rng.randint(3,8) if not stress else rng.randint(8,12)
    for g in range(n):
        copies=rng.randint(2,4) if family in ('duplicates','hidden_copies','mixed') and g<3 else 1
        hidden=family=='hidden_copies' or (family=='mixed' and rng.random()<.5)
        group(g,initial,copies,hidden)
    for g in range(n,n+4):group(g,reserve,1,False)
    rng.shuffle(initial);rng.shuffle(reserve)
    return Case(id,family,tuple(initial),tuple(reserve),truth,tuple(latent))

def fingerprint(c):
    def sig(rs):return sorted((r.claim,*features(r.card),r.card.group<0) for r in rs)
    return digest([sig(c.initial),sig(c.reserve)])
def dataset(seed,n,seen,stress=False):
    rng=random.Random(seed);out=[]
    for i in range(n):
        for _ in range(100):
            c=make_case(rng,FAMILIES[i%len(FAMILIES)],f'{seed}-{i}',stress);k=fingerprint(c)
            if k not in seen:seen.add(k);out.append(c);break
        else:raise RuntimeError('split exhausted')
    rng.shuffle(out);return out

def features(c):
    # Counts and smoothed fractions, no precomputed reliability class.
    return ((c.hits+1)/(c.trials+2),c.trials/80,(c.recent_hits+1)/(c.recent_trials+2),c.recent_trials/32,(c.context_hits+1)/(c.context_trials+2),c.context_trials/28,float(c.group<0))
def active(rows):
    if not rows or len(rows)>MAX_ROWS:raise ValueError('record count')
    origins={}; groups={};out=[]
    for r in rows:
        c=r.card
        if r.claim not in (0,1) or c.group < -1 or c.origin<0 or any(not 0<=h<=n<=100 for h,n in [(c.hits,c.trials),(c.recent_hits,c.recent_trials),(c.context_hits,c.context_trials)]):raise ValueError('metadata')
        if c.origin in origins and origins[c.origin]!=r:raise ValueError('origin equivocation')
        origins[c.origin]=r
    for r in sorted(origins.values(),key=lambda x:x.card.origin):
        g=r.card.group
        if g<0:out.append(r);continue
        if g in groups and groups[g].claim!=r.claim:raise ValueError('group equivocation')
        groups.setdefault(g,r)
    return tuple(out)+tuple(groups.values())

def encode(rows,d):
    x=torch.zeros(len(rows),2,MAX_ROWS,7);m=torch.zeros(len(rows),2,MAX_ROWS,dtype=torch.bool)
    for i,rs in enumerate(rows):
        for j,r in enumerate(active(rs)):
            x[i,r.claim,j]=torch.tensor(features(r.card));m[i,r.claim,j]=True
    return x.to(d),m.to(d)
class EvidenceNet(nn.Module):
    def __init__(self):
        super().__init__();self.enc=nn.Sequential(nn.Linear(7,32),nn.SiLU(),nn.Linear(32,32),nn.SiLU());self.score=nn.Sequential(nn.Linear(97,64),nn.SiLU(),nn.Linear(64,1))
    def forward(self,x,m):
        v=self.enc(x);mask=m.unsqueeze(-1);n=m.sum(2).unsqueeze(-1);s=(v*mask).sum(2);mx=v.masked_fill(~mask,-1e4).amax(2);mx=torch.where(n>0,mx,0.);mean=s/n.clamp_min(1)
        a=self.score(torch.cat((s/4,mean,mx,n.float()/8),-1)).squeeze(-1)
        return a[:,1]-a[:,0] # exact polarity symmetry

def estimated_p(c):
    # Bayesian shrinkage approximation: history as weak prior, recent/context as
    # stronger evidence of current competence; all inputs available before query.
    h,n=c.hits,c.trials;r,t=c.recent_hits,c.recent_trials;k,u=c.context_hits,c.context_trials
    return clip((2+.12*h+.45*r+k)/(4+.12*n+.45*t+u))
def sigmoid(x):return 1/(1+math.exp(-max(-60,min(60,x))))
def logodds(p):return math.log(p/(1-p))
def probability(rows,arm,latent=None):
    a=active(rows)
    if arm=='majority':return (1+sum(r.claim for r in a))/(2+len(a))
    if arm=='fixed_rule':
        v={r.claim for r in a if r.card.trials and r.card.hits/r.card.trials>=.85};return .99 if v=={1} else .01 if v=={0} else .5
    if arm=='bayes':
        # Dependence mitigation for unreported copies: share weight for identical
        # recent/context metadata and claim. Approximate, not ground-truth grouping.
        counts=Counter((r.claim,r.card.recent_hits,r.card.recent_trials,r.card.context_hits,r.card.context_trials) for r in a if r.card.group<0)
        return sigmoid(sum((2*r.claim-1)*logodds(estimated_p(r.card))/(counts[(r.claim,r.card.recent_hits,r.card.recent_trials,r.card.context_hits,r.card.context_trials)] if r.card.group<0 else 1) for r in a))
    if arm=='oracle':
        if latent is None:raise ValueError('oracle metadata missing')
        mp={o:(g,p) for o,g,p in latent};seen=set();s=0.
        for r in rows:
            g,p=mp[r.card.origin]
            if g not in seen:seen.add(g);s+=(2*r.claim-1)*logodds(p)
        return sigmoid(s)
    raise ValueError(arm)

def order_cards(cards):
    # Policy sees source cards only, never their undisclosed claim.
    return sorted(cards,key=lambda c:(-abs(estimated_p(c)-.5),c.origin))
def prefixes(c):
    order=order_cards([r.card for r in c.reserve]);mp={r.card.origin:r for r in c.reserve};rs=c.initial;out=[rs]
    for card in order[:max(BUDGETS)]:rs=rs+(mp[card.origin],);out.append(rs)
    return out
@torch.no_grad()
def neural_prob(model,rows,d):
    model.eval();out=[]
    for i in range(0,len(rows),256):out+=model(*encode(rows[i:i+256],d)).sigmoid().tolist()
    return out

def train(model,cases,dev,d,steps,seed):
    rng=random.Random(seed);rs=[];y=[]
    for c in cases:
        pp=prefixes(c);rs.extend(pp);y.extend([c.truth]*len(pp))
    # Encode on CPU then transfer minibatches, avoiding huge VRAM residency.
    x,m=encode(rs,torch.device('cpu'));y=torch.tensor(y,dtype=torch.float32)
    dx,dm=encode([r for c in dev for r in prefixes(c)],torch.device('cpu'));dy=torch.tensor([c.truth for c in dev for _ in prefixes(c)],dtype=torch.float32)
    opt=torch.optim.AdamW(model.parameters(),lr=.002);best=None;log=[]
    for step in range(1,steps+1):
        model.train();idx=torch.tensor(rng.choices(range(len(rs)),k=128));opt.zero_grad(set_to_none=True);loss=nn.functional.binary_cross_entropy_with_logits(model(x[idx].to(d),m[idx].to(d)),y[idx].to(d));loss.backward();opt.step()
        if step%128==0 or step==steps:
            model.eval()
            with torch.no_grad():
                z=torch.cat([model(dx[i:i+256].to(d),dm[i:i+256].to(d)).cpu() for i in range(0,len(dx),256)]);v=float(nn.functional.binary_cross_entropy_with_logits(z,dy));acc=float(((z>=0)==dy.bool()).float().mean())
            rec=dict(step=step,loss=float(loss.detach()),dev_nll=v,dev_accuracy=acc);log.append(rec);print('DEV',rec,flush=True)
            if best is None or v<best[0]:best=(v,copy.deepcopy(model.state_dict()),step)
    model.load_state_dict(best[1]);return log,best[2]

def scores(model,cases,d):
    pp=[prefixes(c) for c in cases];flat=[r for p in pp for r in p];np=iter(neural_prob(model,flat,d));out=[]
    for c,p in zip(cases,pp):
        vals={a:[] for a in ARMS}
        for rs in p:
            for a in ('majority','fixed_rule','bayes','oracle'):vals[a].append(probability(rs,a,c.latent if a=='oracle' else None))
            n=next(np);b=vals['bayes'][-1];vals['neural'].append(n)
            # Conservative agreement: confidence is limited by the weaker model.
            vals['hybrid'].append(min(n,b) if n>=.5 and b>=.5 else max(n,b) if n<.5 and b<.5 else .5)
        out.append(vals)
    return out

def decide(probs,threshold,budget):
    for i,p in enumerate(probs[:budget+1]):
        if max(p,1-p)>=threshold:return int(p>=.5),i,p
    return UNKNOWN,budget,probs[budget]
def metrics(cases,sc,arm,threshold,budget):
    s=Counter(total=len(cases));probs=[]
    for c,v in zip(cases,sc):
        pred,cost,p=decide(v[arm],threshold,budget);s['queries']+=cost;s['accepted']+=pred!=UNKNOWN;s['correct']+=pred==c.truth;s['false_accept']+=pred!=UNKNOWN and pred!=c.truth;s['abstain']+=pred==UNKNOWN;s['recovered']+=pred==c.truth and cost>0
        probs.append((v[arm][0]-c.truth)**2)
    s=dict(s);s.update(coverage=s['accepted']/max(1,s['total']),risk=s['false_accept']/max(1,s['accepted']),brier_initial=sum(probs)/max(1,len(probs)));return s

def calibrate(cases,sc):
    # Separate thresholds per strategy and budget. No exam tuning. If no threshold
    # satisfies empirical selective risk, disable acceptance (1.01).
    out={}
    for a in ARMS:
        out[a]={}
        for b in BUDGETS:
            opts=[]
            for t in (.5,.6,.7,.8,.85,.9,.925,.95,.965,.975,.985,.99,.995,.999,1.01):
                m=metrics(cases,sc,a,t,b)
                if m['risk']<=RISK:opts.append((m['accepted'],-m['false_accept'],-m['queries'],t))
            out[a][str(b)]=max(opts)[-1]
    return out

def evaluate(cases,sc,thresholds):
    stats={};rows=[]
    for a in ARMS:
        stats[a]={}
        for b in BUDGETS:
            t=thresholds[a][str(b)];stats[a][str(b)]={'all':metrics(cases,sc,a,t,b)}
            for f in FAMILIES:
                ix=[i for i,c in enumerate(cases) if c.family==f];stats[a][str(b)][f]=metrics([cases[i] for i in ix],[sc[i] for i in ix],a,t,b)
    for c,v in zip(cases,sc):
        rows.append(dict(case=asdict(c),probabilities=v,decisions={a:{str(b):decide(v[a],thresholds[a][str(b)],b) for b in BUDGETS} for a in ARMS}))
    return stats,rows

def graph_cases(cases,seed,ban,n):
    rng=random.Random(seed);out=[]
    # Each graph uses three independently generated evidence cases. Some disputed
    # edges affect the answer; others are deliberately irrelevant.
    for i in range(n):
        selected=cases[3*i:3*i+3]
        if len(selected)!=3:raise ValueError('insufficient evidence cases')
        for _ in range(1000):
            nodes=rng.sample(list(r7.SYMBOLS),rng.choice((8,12,16)));sp=nodes[:5];other=nodes[5:]
            e=set(zip(sp,sp[1:]));e.update(zip(other,other[1:]));e.add((other[-1],other[0]))
            # Three distinct disputed edges; 0-3 of them may change distance.
            k=i%4;relevant=[(sp[0],sp[2]),(sp[2],sp[4]),(sp[0],sp[4])];irrelevant=[(other[0],other[-1]),(other[1],other[0]),(other[-1],other[1])]
            disputed=tuple(relevant[:k]+irrelevant[:3-k]);e.difference_update(disputed)
            worlds=[tuple(sorted(e|{edge for j,edge in enumerate(disputed) if mask>>j&1})) for mask in range(8)]
            keys={r9.r5.gh(w) for w in worlds}
            if len(keys)==8 and not keys&ban:ban.update(keys);break
        else:raise RuntimeError('graph split exhausted')
        out.append(dict(id=f'{seed}-graph-{i}',cases=[c.id for c in selected],edges=tuple(sorted(e)),disputed=disputed,worlds=worlds,start=sp[0],goal=sp[-1],relevant=k,truth_mask=sum(c.truth<<j for j,c in enumerate(selected))))
    return out

def compatible(decisions):
    return [mask for mask in range(1<<len(decisions)) if all(p==UNKNOWN or p==(mask>>j&1) for j,p in enumerate(decisions))]

@torch.no_grad()
def integrated(models,graphs,rows,d,bs):
    jobs=[]
    for g in graphs:
        for w in g['worlds']:jobs.append(r7.Input(g['id'],w,g['start'],g['goal'],'multi_uncertainty',len(set(x for edge in w for x in edge)),'base'))
    cache=r7.encode(models['core'],jobs,d,8);data=r6.transitions(models['head'],jobs,cache,d,bs);preds=[];cost=[]
    for i in range(0,len(jobs),bs):
        p,c,_,_=r6.rollout(tuple(x[i:i+bs] for x in data),'learned',models['controller'],r9.REF['thresholds']['learned'],15,d);preds+=p.tolist();cost+=c.tolist()
    byid={r['case']['id']:r for r in rows};stats={a:defaultdict(Counter) for a in ARMS};out=[]
    for i,g in enumerate(graphs):
        pp=preds[i*8:i*8+8];cc=cost[i*8:i*8+8];gold=[r7.teacher(w,g['start'])[r9.IDX[g['goal']]] for w in g['worlds']];actual=gold[g['truth_mask']];rec=dict(graph=g,world_predictions=pp,world_gold=gold,world_steps=cc,expected=actual,arms={})
        for a in ARMS:
            rec['arms'][a]={}
            for b in BUDGETS:
                ds=[byid[x]['decisions'][a][str(b)] for x in g['cases']];dec=[p[0] for p in ds];inds=compatible(dec);v=prev.consensus([pp[j] for j in inds]);reference=prev.consensus([gold[j] for j in inds]);qcost=sum(p[1] for p in ds)
                s=stats[a][str(b)];s['total']+=1;s['correct']+=v==actual;s['wrong']+=v!=ABSTAIN and v!=actual;s['abstain']+=v==ABSTAIN;s['unsound']+=v!=ABSTAIN and v!=reference;s['excluded_true_world']+=g['truth_mask'] not in inds;s['worlds']+=len(inds);s['steps']+=sum(cc[j] for j in inds);s['queries']+=qcost;s['resolved_despite_uncertainty']+=UNKNOWN in dec and v==actual
                rec['arms'][a][str(b)]=dict(decisions=dec,worlds=inds,prediction=v,reference_consensus=reference,queries=qcost)
        out.append(rec)
    return {a:{b:dict(s) for b,s in v.items()} for a,v in stats.items()},out

def checks_for(stats,joint=None):
    # Preregistered experimental criteria: selective accuracy, meaningful coverage,
    # and end-to-end soundness. A fail is a result, not a reason to tune on exam.
    checks={}
    for a in ('neural','hybrid'):
        s=stats[a]['3']['all'];checks[a+'_risk']=s['risk']<=.03;checks[a+'_coverage']=s['coverage']>=.15
        if joint is not None:
            j=joint[a]['3'];checks[a+'_joint_wrong']=j['wrong']==0;checks[a+'_joint_sound']=j['unsound']==0;checks[a+'_joint_coverage']=j['correct']>=.25*j['total']
    return checks

def historical():
    ban=prev.prev.base.history()
    ref=json.loads((ROOT/'nexus012r3_reference.json').read_text(encoding='utf-8'))
    for entry in ref.values():
        if 'graphs' in entry:continue
        rows,ban=r9.mixed_dataset(entry['seed'],entry['groups'],ban)
        if digest([asdict(q) for q in rows])!=entry['digest']:raise ValueError('012 historical dataset mismatch')
    for entry in ref.values():ban.update(entry.get('graphs',[]))
    return ban

def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--run',type=Path,default=Path('runs/NEXUS-012R3'));p.add_argument('--checkpoints',type=Path,default=Path('runs'));p.add_argument('--device',choices=('auto','cpu','cuda'),default='auto');p.add_argument('--seed',type=int,default=171337);p.add_argument('--steps',type=int,default=1536);p.add_argument('--eval-batch',type=int,default=16);p.add_argument('--small',action='store_true');p.add_argument('--evidence-only',action='store_true');p.add_argument('--audit-only',action='store_true');a=p.parse_args(argv)
    if min(a.steps,a.eval_batch)<1:p.error('invalid budget')
    d=device_for(a.device);setup(a.seed,d);model=EvidenceNet().to(d)
    if a.audit_only:
        c=make_case(random.Random(a.seed),'mixed','audit',True);print('AUDIT',sum(p.numel() for p in model.parameters()),neural_prob(model,[c.initial],d),flush=True);return
    root=a.run;root.mkdir(parents=True,exist_ok=False);t=time.perf_counter();seen=set();prev.prev.base.reset_mem(d)
    trainrows=dataset(a.seed,8192 if not a.small else 256,seen);dev=dataset(a.seed+1,2048 if not a.small else 64,seen);print('DATA',len(trainrows),len(dev),flush=True)
    log,step=train(model,trainrows,dev,d,a.steps,a.seed);ds=scores(model,dev,d);thresholds=calibrate(dev,ds);dm,_=evaluate(dev,ds,thresholds)
    torch.save(dict(model=model.state_dict(),step=step,thresholds=thresholds),root/'candidate.pt');write_json(root/'training.json',log);write_json(root/'calibration.json',dict(thresholds=thresholds,metrics=dm));print('CALIBRATION',{k:v['3']['all'] for k,v in dm.items()},flush=True)
    models=None;hashes={};ban=set()
    if not a.evidence_only:
        models,hashes,_=r9.load_models(a,d)
        if not a.small:ban=historical()
    historical_count=len(ban);sources={**prev.prev.sources(),**{k:file_hash(ROOT/k) for k in ('nexus012r2.py','tests/test_nexus012r2.py','nexus012r3.py','tests/test_nexus012r3.py','nexus012r3_reference.json')}}
    manifest=dict(seed=a.seed,steps=a.steps,small=a.small,evidence_only=a.evidence_only,sources=sources,checkpoints=hashes,train_digest=digest([asdict(c) for c in trainrows]),dev_digest=digest([asdict(c) for c in dev]),training=len(trainrows),dev=len(dev),params=sum(p.numel() for p in model.parameters()),selected_step=step,device=str(d),historical_graphs=historical_count,thresholds=thresholds,budgets=BUDGETS,calibration_risk=RISK)
    summary=dict(exams=[])
    for rep in range(2):
        seed=a.seed+100003*(rep+1);cases=dataset(seed,2048 if not a.small else 64,seen,stress=bool(rep));sc=scores(model,cases,d);stats,rows=evaluate(cases,sc,thresholds);r9.jsonl(root/f'evidence_{rep+1}.jsonl',rows);joint=None
        if models is not None:
            graphs=graph_cases(cases,seed+7,ban,96 if not a.small else 8);joint,rec=integrated(models,graphs,rows,d,a.eval_batch);r9.jsonl(root/f'queries_{rep+1}.jsonl',rec)
        checks=checks_for(stats,joint);exam=dict(seed=seed,stress=bool(rep),evidence=stats,integrated=joint,checks=checks,digest=digest([asdict(c) for c in cases]),pass_all=all(checks.values()));summary['exams'].append(exam);print('EXAM',rep+1,{k:v['3']['all'] for k,v in stats.items()},checks,flush=True)
    for k,h in hashes.items():
        if file_hash(a.checkpoints/r9.CHECKPOINTS[k])!=h:raise RuntimeError('checkpoint changed')
    write_json(root/'manifest.json',manifest);summary.update(pass_all=not a.small and not a.evidence_only and bool(hashes) and all(e['pass_all'] for e in summary['exams']),evidence_pass=all(all(v for k,v in e['checks'].items() if '_joint_' not in k) for e in summary['exams']),seconds=time.perf_counter()-t,memory=prev.prev.base.mem(d),output_hashes={f.name:file_hash(f) for f in root.iterdir() if f.is_file()});write_json(root/'summary.json',summary)
    report=root.parent/f'{root.name}_report_{time.strftime("%Y%m%d_%H%M%S")}_{time.time_ns()%1000000000:09d}.zip'
    with zipfile.ZipFile(report,'x',zipfile.ZIP_DEFLATED) as z:
        for f in root.iterdir():
            if f.is_file() and f.suffix!='.pt':z.write(f,f.name)
        for k in sources:z.write(ROOT/k,'source/'+k)
    print('REPORT',report,'PASS',summary['pass_all'],'EVIDENCE',summary['evidence_pass'],flush=True)
if __name__=='__main__':main()
