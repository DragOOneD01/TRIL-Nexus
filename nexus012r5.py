"""012R5: learned evidence acquisition under a fixed epistemic safety gate.
Training uses privileged simulated outcomes for supervision, never at inference.
No network calls. Prefix scores are cached for controlled experiments; query
costs are logical source acquisitions, not end-to-end wall-clock speedups.
"""
import argparse, copy, itertools, json, math, random, time, zipfile
from collections import Counter
from dataclasses import asdict
from pathlib import Path
import torch
from torch import nn
import nexus012r4 as p
from nexus.checkpoint import file_hash, load, save, write_json
from nexus.learning import setup, device_for
from nexus.config import digest
r=p.r; ROOT=Path(__file__).resolve().parent
REF=json.loads((ROOT/'nexus012r5_reference.json').read_text(encoding='utf-8'))
ARMS=('invariant','round_robin','random','algorithmic','neural_imitation','neural_adaptive','neural_recovery','neural_no_gain','hybrid')
LEARNED=('neural_imitation','neural_adaptive','neural_recovery','neural_no_gain')
PRIMARY='neural_recovery'; BUDGETS=(0,3,9); STOP=3; ABSTAIN=p.ABSTAIN
STATES=tuple(itertools.product(range(4),repeat=3)); ZERO=(0,0,0)
HELD=('hidden_copies','misleading_history'); KNOWN=tuple(f for f in r.FAMILIES if f not in HELD)
TRAIN_THRESHOLD=.85; QUERY_COST=.025; WRONG_COST=8.

def advance(u,j):
    if j not in range(3) or u[j]>=3:raise ValueError('invalid query')
    return tuple(x+(i==j) for i,x in enumerate(u))

def available(u,left):return [j for j in range(3) if u[j]<3 and left>0]

def public_state(preds, current, next_cards, u):
    """Strict observation boundary. No future report, truth or latent source p."""
    n,b=current; v,conf,inv=p.candidate(preds,n,b,'robust_targeted')
    ds=[p.distribution(preds,x) for x in (n,b)]
    global_x=[conf,float(inv),float(v==ABSTAIN),p.entropy(ds[0])/3,p.entropy(ds[1])/3,max(ds[0].values()),max(ds[1].values()),sum(u)/9,len(set(preds))/8]
    local=[]; gains=[]; influence=[]
    for j,c in enumerate(next_cards):
        inf=sum(preds[i]!=preds[i^(1<<j)] for i in range(8))/8; influence.append(inf)
        acc=r.estimated_p(c) if c else .5
        g=[p.gain(preds,ps,j,acc) if c else 0. for ps in (n,b,list(map(p.soften,n)),list(map(p.soften,b)))]
        gains.append(max(g[2:])); local.append([n[j],b[j],abs(n[j]-.5)*2,abs(b[j]-.5)*2,abs(n[j]-b[j]),u[j]/3,float(c is not None),inf,acc,*g,*(r.features(c) if c else (0.,)*7)])
    return dict(prediction=v,confidence=conf,invariant=inv,global_x=global_x,local=local,gains=gains,influence=influence)

def state_at(preds,scores,cards,u):
    n=[scores[j]['neural'][u[j]] for j in range(3)]; b=[scores[j]['bayes'][u[j]] for j in range(3)]
    cs=[cards[j][u[j]] if u[j]<3 else None for j in range(3)]
    return public_state(preds,(n,b),cs,u)

def algo(s,u,left):
    a=available(u,left)
    return max(a,key=lambda j:(s['gains'][j],-u[j],-j)) if a else STOP

class Investigator(nn.Module):
    def __init__(self,use_gain=True):
        super().__init__();self.use_gain=use_gain;self.enc=nn.Sequential(nn.Linear(20,32),nn.SiLU(),nn.Linear(32,32),nn.SiLU());self.shared=nn.Sequential(nn.Linear(74,48),nn.SiLU(),nn.Linear(48,1));self.stop=nn.Sequential(nn.Linear(74,32),nn.SiLU(),nn.Linear(32,1))
    def forward(self,x,g):
        if not self.use_gain:x=torch.cat((x[...,:9],torch.zeros_like(x[...,9:13]),x[...,13:]),-1)
        h=self.enc(x); pooled=torch.cat((h.mean(1),h.amax(1),g),-1)
        # Shared action scorer: source permutation equivariance. Use local and
        # mean embedding, and global state; stop uses mean/max context.
        q=self.shared(torch.cat((h,h.mean(1,keepdim=True).expand_as(h),g[:,None,:].expand(-1,3,-1)),-1)).squeeze(-1)
        return torch.cat((q,self.stop(pooled)),1)

def tensor_state(s,left):return s['local'],s['global_x']+[left/9]

def targets(states,expected):
    """Privileged hindsight DP on TRAIN ONLY: not a realizable oracle policy."""
    vals={};qs={}
    for u in sorted(STATES,key=sum,reverse=True):
        s=states[u]; eligible=s['prediction']!=ABSTAIN and (s['invariant'] or s['confidence']>=TRAIN_THRESHOLD)
        terminal=(1. if s['prediction']==expected else -WRONG_COST) if eligible else 0.
        for left in range(10-sum(u)):
            q=[0.]*4;mask=[False]*4; q[STOP]=terminal;mask[STOP]=True
            for j in available(u,left):
                q[j]=vals[(advance(u,j),left-1)]-QUERY_COST;mask[j]=True
            vals[u,left]=max(qj for qj,m in zip(q,mask) if m);qs[u,left]=(q,mask)
    return qs

def history_states(states):
    seen={ZERO};u=ZERO
    for left in range(9,0,-1):
        j=algo(states[u],u,left);u=advance(u,j);seen.add(u)
    return seen

def education(rows):
    x=[];g=[];q=[];mask=[];imit=[];on=[]
    for row in rows:
        states=row['states'];target=targets(states,row['expected']);base=history_states(states)
        for (u,left),(v,m) in target.items():
            if not left or states[u]['invariant']:continue
            a,b=tensor_state(states[u],left);x.append(a);g.append(b);q.append(v);mask.append(m);imit.append(algo(states[u],u,left));on.append(u in base)
    if not x:raise ValueError('no informative training states')
    return tuple(torch.tensor(a,dtype=t) for a,t in zip((x,g,q,mask,imit,on),(torch.float32,torch.float32,torch.float32,torch.bool,torch.long,torch.bool)))

def fit(rows,dev,device,steps,seed):
    data=education(rows);val=education(dev);nets={};logs={}
    for arm in LEARNED:
        torch.manual_seed(seed);net=Investigator(use_gain=arm!='neural_no_gain').to(device);opt=torch.optim.AdamW(net.parameters(),lr=.002);rng=torch.Generator().manual_seed(seed);best=None;logs[arm]=[]
        idxs=torch.where(data[-1])[0] if arm=='neural_adaptive' else torch.arange(len(data[0]))
        def loss(batch):
            x,g,q,m,y,_=batch;out=net(x.to(device),g.to(device));m=m.to(device)
            if arm=='neural_imitation':return nn.functional.cross_entropy(out.masked_fill(~m,-1e9),y.to(device))
            return nn.functional.smooth_l1_loss(out[m],q.to(device)[m])
        for step in range(1,steps+1):
            net.train();idx=idxs[torch.randint(len(idxs),(128,),generator=rng)];opt.zero_grad(set_to_none=True);l=loss([t[idx] for t in data]);l.backward();opt.step()
            if step%128==0 or step==steps:
                net.eval()
                with torch.no_grad():v=sum(float(loss([t[i:i+512] for t in val]))*len(val[0][i:i+512]) for i in range(0,len(val[0]),512))/len(val[0])
                logs[arm].append(dict(step=step,dev_loss=v,train_loss=float(l.detach())))
                if best is None or v<best[0]:best=(v,copy.deepcopy(net.state_dict()),step)
        net.load_state_dict(best[1]);net.eval().requires_grad_(False);nets[arm]=net;print('TRAIN',arm,best[2],best[0],flush=True)
    return nets,logs,dict(training_states=len(data[0]),adaptive_states=int(data[-1].sum()),dev_states=len(val[0]))

@torch.no_grad()
def policy_table(rows,nets,d):
    # Scores depend ONLY on state observation and remaining budget. Batch all
    # states for evaluation efficiency; runtime policy reads just current state.
    for row in rows:
        keys=[(u,l) for u in STATES for l in range(1,10-sum(u))];data=[tensor_state(row['states'][u],l) for u,l in keys];x=torch.tensor([a for a,b in data],device=d);g=torch.tensor([b for a,b in data],device=d)
        row['policy']={arm:dict(zip(keys,net(x,g).cpu().tolist())) for arm,net in nets.items()}

def action(row,arm,u,left,rng):
    s=row['states'][u];a=available(u,left)
    if not a or arm=='invariant':return STOP
    if arm=='round_robin':return min(a,key=lambda j:(u[j],j))
    if arm=='random':return rng.choice(a)
    if arm=='algorithmic':return algo(s,u,left)
    netarm='neural_recovery' if arm=='hybrid' else arm
    q=row['policy'][netarm][u,left];j=max(a+[STOP],key=lambda j:(q[j],-j))
    # Imitation only learns source selection, not early abstention.
    if arm=='neural_imitation':j=max(a,key=lambda j:(q[j],-j))
    # Hybrid can override a useless or premature query with analytical gain.
    if arm=='hybrid' and (j==STOP or s['influence'][j]==0) and max(s['gains'][i] for i in a)>1e-10:j=algo(s,u,left)
    return j

def forced_action(row):
    s=row['states'][ZERO]
    if s['invariant']:return None
    a=[j for j in range(3) if s['influence'][j]==0]
    return min(a) if a else None

def trajectory(row,arm,budget,forced=False):
    rng=random.Random(row['id']+'|'+str(budget));u=ZERO;trace=[]
    if forced:
        j=forced_action(row)
        if j is None or not budget:raise ValueError('invalid forced query')
        u=advance(u,j)
    while True:
        s=row['states'][u];left=budget-sum(u);rec=dict(used=list(u),prediction=s['prediction'],confidence=s['confidence'],invariant=s['invariant']);trace.append(rec)
        if s['invariant'] or not left:break
        j=action(row,arm,u,left,rng);rec['action']=j
        if j==STOP:break
        u=advance(u,j)
    return trace

def select(trace,t):
    for rec in trace:
        if rec['prediction']!=ABSTAIN and (rec['invariant'] or rec['confidence']>=t):return rec['prediction'],sum(rec['used']),rec
    rec=trace[-1];return ABSTAIN,sum(rec['used']),rec

def paths(rows,forced=False):
    return [{a:{b:trajectory(row,a,b,forced) for b in BUDGETS if not forced or b>0} for a in ARMS} for row in rows]

def calibrate(rows,ps):
    thresholds={}
    for a in ARMS:
        thresholds[a]={}
        for b in BUDGETS:
            opts=[]
            for t in ((1.01,) if a=='invariant' else p.THRESHOLDS):
                ds=[select(x[a][b],t) for x in ps];wrong=sum(v!=ABSTAIN and v!=r['expected'] for r,(v,_,_) in zip(rows,ds))
                if wrong==0:opts.append((sum(v==r['expected'] for r,(v,_,_) in zip(rows,ds)),-sum(c for _,c,_ in ds),t))
            thresholds[a][str(b)]=max(opts)[2] if opts else 1.01
    return thresholds

def hindsight(row,threshold,budget):
    # Privileged diagnostic: best reachable correct confident conclusion, not a
    # competing deployable strategy and never used for selecting model/threshold.
    costs=[sum(u) for u,s in row['states'].items() if sum(u)<=budget and s['prediction']==row['expected'] and (s['invariant'] or s['confidence']>=threshold)]
    return min(costs) if costs else None

def evaluate(rows,ps,thresholds,forced=False):
    stats={a:{str(b):Counter({k:0 for k in ('total','correct','wrong','abstain','queries','budget_violations','wrong_to_right','right_to_wrong','false_invariant','revisions','irrelevant_queries','early_abstain')}) for b in BUDGETS if not forced or b>0} for a in ARMS};out=[]
    for row,pp in zip(rows,ps):
        rec=dict(id=row['id'],graph=row['graph'],evidence=row['evidence'],prefix_scores=row['scores'],world_predictions=row['preds'],world_gold=row['gold'],expected=row['expected'],forced_claim=forced_action(row) if forced else None,arms={});base=row['states'][ZERO]['prediction']
        for a in ARMS:
            rec['arms'][a]={}
            for b,trace in pp[a].items():
                v,c,last=select(trace,thresholds[a][str(b)]);s=stats[a][str(b)];s['total']+=1;s['correct']+=v==row['expected'];s['wrong']+=v not in (ABSTAIN,row['expected']);s['abstain']+=v==ABSTAIN;s['queries']+=c;s['budget_violations']+=c>b;s['wrong_to_right']+=base not in (ABSTAIN,row['expected']) and v==row['expected'];s['right_to_wrong']+=base==row['expected'] and v not in (ABSTAIN,row['expected']);s['false_invariant']+=last['invariant'] and v!=ABSTAIN and any(x!=v for x in row['gold']);s['revisions']+=sum(x['prediction']!=y['prediction'] for x,y in zip(trace,trace[1:]) if sum(y['used'])<=c);s['irrelevant_queries']+=sum(x['action']<3 and row['states'][tuple(x['used'])]['influence'][x['action']]==0 for x in trace if 'action' in x and sum(x['used'])<c);s['early_abstain']+=v==ABSTAIN and c<b
                rec['arms'][a][str(b)]=dict(prediction=v,queries=c,confidence=last['confidence'],trace=[x for x in trace if sum(x['used'])<=c])
        if not forced:rec['hindsight']={str(b):hindsight(row,thresholds[PRIMARY][str(b)],b) for b in BUDGETS}
        out.append(rec)
    for a in stats:
        for b,s in stats[a].items():s['risk']=s['wrong']/max(1,s['correct']+s['wrong']);s['coverage']=(s['correct']+s['wrong'])/max(1,s['total']);stats[a][b]=dict(s)
    return stats,out

def cases_for(seed,n,seen,families,stress):
    rng=random.Random(seed);out=[]
    for i in range(n):
        for _ in range(100):
            c=r.make_case(rng,families[i%len(families)],f'{seed}-{i}',stress);k=r.fingerprint(c)
            if k not in seen:seen.add(k);out.append(c);break
        else:raise RuntimeError('evidence split exhausted')
    rng.shuffle(out);return out

def graphs_for(cases,seed,ban,n,novel):
    rng=random.Random(seed);out=[]
    if not novel:
        out=r.graph_cases(cases,seed,ban,n)
        # Permute claim locations, and correspondingly remap all worlds and truth.
        for g in out:
            order=rng.sample(range(3),3); old=g['worlds'];g['worlds']=[old[sum(((mask>>j)&1)<<k for j,k in enumerate(order))] for mask in range(8)];g['cases']=[g['cases'][k] for k in order];g['disputed']=[g['disputed'][k] for k in order];g['truth_mask']=sum(((g['truth_mask']>>k)&1)<<j for j,k in enumerate(order))
        return out
    for i in range(n):
        cs=cases[3*i:3*i+3]
        for _ in range(1000):
            nodes=rng.sample(list(r.r7.SYMBOLS),rng.choice((8,12,16)));s,t=nodes[0],nodes[4];edges=set(zip(nodes[:5],nodes[1:5]));edges.update(zip(nodes[5:],nodes[6:]+nodes[5:6]));all_edges=[(a,b) for a in nodes for b in nodes if a!=b];edges.update(rng.sample(all_edges,len(nodes)//2));pool=[e for e in all_edges if e not in edges];disputed=rng.sample(pool,2)+[(s,t)];
            if len(set(disputed))<3:continue
            rng.shuffle(disputed);edges.difference_update(disputed);worlds=[tuple(sorted(edges|{e for j,e in enumerate(disputed) if mask>>j&1})) for mask in range(8)];keys={r.r9.r5.gh(w) for w in worlds}
            if len(keys)==8 and not keys&ban:ban.update(keys);break
        else:raise RuntimeError('novel graph split exhausted')
        out.append(dict(id=f'{seed}-novel-{i}',cases=[c.id for c in cs],edges=sorted(edges),disputed=disputed,worlds=worlds,start=s,goal=t,truth_mask=sum(c.truth<<j for j,c in enumerate(cs))))
    return out

def split(evidence,models,d,bs,seed,n,stress,novel,families,ban,seen,oracle):
    cases=cases_for(seed,3*n,seen,families,stress);sc=p.public_scores(evidence,cases,d);graphs=graphs_for(cases,seed+7,ban,n,novel);pred,gold=p.solve(models,graphs,d,bs,oracle);byid={c.id:(c,s) for c,s in zip(cases,sc)};out=[]
    for i,g in enumerate(graphs):
        pairs=[byid[x] for x in g['cases']];scores=[s for c,s in pairs];cards=[r.order_cards([x.card for x in c.reserve])[:3] for c,s in pairs];pp=pred[i*8:i*8+8];gg=gold[i*8:i*8+8];states={u:state_at(pp,scores,cards,u) for u in STATES}
        out.append(dict(id=g['id'],graph=g,evidence=[asdict(c) for c,s in pairs],scores=scores,preds=pp,gold=gg,expected=gg[g['truth_mask']],states=states))
    return out,dict(seed=seed,n=n,stress=stress,novel=novel,families=families,world_correct=sum(a==b for a,b in zip(pred,gold)),world_total=len(gold),digest=digest([asdict(c) for c in cases]))

def main(argv=None):
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--run',type=Path,default=Path('runs/NEXUS-012R5'));ap.add_argument('--checkpoints',type=Path,default=Path('runs'));ap.add_argument('--device',choices=('auto','cpu','cuda'),default='auto');ap.add_argument('--eval-batch',type=int,default=16);ap.add_argument('--steps',type=int,default=768);ap.add_argument('--small',action='store_true');ap.add_argument('--oracle-worlds',action='store_true');ap.add_argument('--audit-only',action='store_true');ap.add_argument('--pilot',action='store_true',help='CPU auxiliary evaluator and oracle worlds; diagnostic only');a=ap.parse_args(argv)
    if min(a.steps,a.eval_batch)<1:ap.error('invalid steps/batch')
    if a.pilot and not (a.small and a.oracle_worlds):ap.error('--pilot requires --small --oracle-worlds')
    d=device_for(a.device);setup(981351,d);ev=r.EvidenceNet().to(d);hashes={};ep=a.checkpoints/'NEXUS-012R3/candidate.pt'
    if a.audit_only:
        net=Investigator().to(d);print('AUDIT',sum(x.numel() for x in net.parameters()),net(torch.zeros(1,3,20,device=d),torch.zeros(1,10,device=d)).shape,flush=True);return
    if not a.small:
        h=file_hash(ep)
        if h!=REF['checkpoint_sha']:raise ValueError('R3 candidate hash mismatch')
        state=load(ep);ev.load_state_dict(state['model']);hashes['evidence']=h
    if a.pilot:
        pilot_seen=set();rr=r.dataset(991001,1024,pilot_seen);dd=r.dataset(991002,256,pilot_seen);r.train(ev,rr,dd,d,256,991001)
    ev.eval().requires_grad_(False);models=None
    if not a.oracle_worlds:models,hh,_=r.r9.load_models(a,d);hashes.update(hh)
    ban,seen,ha=(set(),set(),[]) if a.small else p.historical();ban.update(REF['graph_hashes']);seen.update(REF['evidence_fingerprints']);
    if not a.pilot:ban.update(REF['pilot_graph_hashes']);seen.update(REF['pilot_evidence_fingerprints'])
    offset=0 if a.pilot else 1000000;hc=len(ban);ec=len(seen);print('HISTORY',hc,ec,flush=True)
    root=a.run;root.mkdir(parents=True,exist_ok=False);start=time.perf_counter();r.prev.prev.base.reset_mem(d)
    train,ti=split(ev,models,d,a.eval_batch,981351+offset,384 if not a.small else 64 if a.pilot else 12,False,False,KNOWN,ban,seen,a.oracle_worlds);print('TRAIN DATA',ti,flush=True)
    dev,di=split(ev,models,d,a.eval_batch,981353+offset,128 if not a.small else 48 if a.pilot else 8,True,False,KNOWN,ban,seen,a.oracle_worlds);print('DEV DATA',di,flush=True)
    nets,logs,counts=fit(train,dev,d,a.steps,981351);save(root/'investigators.pt',dict(models={k:m.state_dict() for k,m in nets.items()},use_gain={k:m.use_gain for k,m in nets.items()},counts=counts));write_json(root/'training.json',dict(logs=logs,counts=counts,train=ti,dev=di));del train
    policy_table(dev,nets,d);dp=paths(dev);thresholds=calibrate(dev,dp);dm,dr=evaluate(dev,dp,thresholds);write_json(root/'calibration.json',dict(thresholds=thresholds,metrics=dm));r.r9.jsonl(root/'dev.jsonl',dr);print('DEV',dm[PRIMARY]['9'],flush=True)
    common={arm:dict(thresholds['algorithmic']) if arm!='invariant' else dict(thresholds['invariant']) for arm in ARMS};summary=dict(exams=[],common_gate_thresholds=common)
    for i in range(2):
        rows,info=split(ev,models,d,a.eval_batch,1081357+offset+100003*i,192 if not a.small else 64 if a.pilot else 8,bool(i),bool(i),HELD if i else KNOWN,ban,seen,a.oracle_worlds);policy_table(rows,nets,d);ps=paths(rows);stats,out=evaluate(rows,ps,thresholds);common_stats,common_out=evaluate(rows,ps,common);
        for x,y in zip(out,common_out):x['common_gate']={arm:{b:{k:v for k,v in dct.items() if k!='trace'} for b,dct in dd.items()} for arm,dd in y['arms'].items()}
        r.r9.jsonl(root/f'exam_{i+1}.jsonl',out)
        fr=[x for x in rows if forced_action(x) is not None];fs,fo=evaluate(fr,paths(fr,True),thresholds,True);r.r9.jsonl(root/f'forced_{i+1}.jsonl',fo)
        s=stats[PRIMARY]['9'];base=stats['algorithmic']['9'];inv=stats['invariant']['9'];checks=dict(world_accuracy=info['world_correct']>=.99*info['world_total'],zero_wrong=all(v['wrong']==0 for v in stats[PRIMARY].values()),forced_zero_wrong=all(v['wrong']==0 for v in fs[PRIMARY].values()),coverage=s['correct']>=.35*s['total'],gain_over_invariant=s['correct']-inv['correct']>=.05*s['total'],budget=all(v['budget_violations']==0 for st in (stats,fs) for arm in st.values() for v in arm.values()),no_false_invariant=all(v['false_invariant']==0 for v in stats[PRIMARY].values()))
        advantage=dict(correct_delta=s['correct']-base['correct'],wrong_delta=s['wrong']-base['wrong'],queries_delta=s['queries']-base['queries'],pareto=s['correct']>=base['correct'] and s['wrong']<=base['wrong'] and s['queries']<=base['queries'] and (s['correct']>base['correct'] or s['wrong']<base['wrong'] or s['queries']<base['queries']))
        cs=common_stats[PRIMARY]['9'];cb=common_stats['algorithmic']['9'];advantage['common_gate_pareto']=cs['correct']>=cb['correct'] and cs['wrong']<=cb['wrong'] and cs['queries']<=cb['queries'] and (cs['correct']>cb['correct'] or cs['wrong']<cb['wrong'] or cs['queries']<cb['queries']);normal={x['id']:x for x in out};paired={}
        for arm in ARMS:
            paired[arm]={}
            for b in (3,9):
                vs=[(normal[x['id']]['arms'][arm][str(b)]['prediction'],x['arms'][arm][str(b)]['prediction'],x['expected']) for x in fo]
                paired[arm][str(b)]=dict(retained=sum(v==w==g for v,w,g in vs),lost=sum(v==g and w!=g for v,w,g in vs),gained=sum(v!=g and w==g for v,w,g in vs))
        summary['exams'].append(dict(**info,metrics=stats,common_gate=common_stats,forced=fs,forced_n=len(fr),forced_paired=paired,checks=checks,advantage=advantage,hindsight={str(b):sum(x['hindsight'][str(b)] is not None for x in out) for b in BUDGETS},pass_all=all(checks.values())));print('EXAM',i+1,{k:v['9'] for k,v in stats.items()},checks,advantage,flush=True)
    for k,h in hashes.items():
        path=ep if k=='evidence' else a.checkpoints/r.r9.CHECKPOINTS[k]
        if file_hash(path)!=h:raise RuntimeError('checkpoint changed')
    sources={f.relative_to(ROOT).as_posix():file_hash(f) for f in itertools.chain(ROOT.glob('*.py'),ROOT.glob('*.json'),(ROOT/'nexus').rglob('*.py'),(ROOT/'tests').rglob('*.py')) if f.is_file()}
    manifest=dict(sources=sources,checkpoints=hashes,history_audit=ha,historical_graphs=hc,historical_evidence=ec,device=str(d),small=a.small,pilot=a.pilot,oracle_worlds=a.oracle_worlds,primary=PRIMARY,params=sum(x.numel() for x in nets[PRIMARY].parameters()),steps=a.steps,thresholds=thresholds,budgets=BUDGETS);write_json(root/'manifest.json',manifest)
    summary.update(pass_all=not a.small and not a.oracle_worlds and len(hashes)==5 and all(v['wrong']==0 for v in dm[PRIMARY].values()) and all(e['pass_all'] for e in summary['exams']),advantage_demonstrated=not a.small and not a.oracle_worlds and len(hashes)==5 and all(v['wrong']==0 for v in dm[PRIMARY].values()) and all(e['pass_all'] and e['advantage']['pareto'] and e['advantage']['common_gate_pareto'] for e in summary['exams']),seconds=time.perf_counter()-start,memory=r.prev.prev.base.mem(d),output_hashes={f.name:file_hash(f) for f in root.iterdir() if f.is_file()});write_json(root/'summary.json',summary)
    report=root.parent/f'{root.name}_report_{time.strftime("%Y%m%d_%H%M%S")}_{time.time_ns()%1000000000:09d}.zip'
    with zipfile.ZipFile(report,'x',zipfile.ZIP_DEFLATED) as z:
        for f in root.iterdir():
            if f.is_file():z.write(f,f.name)
        for k in sources:z.write(ROOT/k,'source/'+k)
    print('REPORT',report,'PASS',summary['pass_all'],'ADVANTAGE',summary['advantage_demonstrated'],flush=True)
if __name__=='__main__':main()
