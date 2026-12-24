"""NEXUS-006: learned halting on frozen R7 transition extraction.
Teacher distances only supervise training and score results. Actual adaptive rollout
compacts active rows, never computes future frontiers for stopped rows. A public
budget is not proof of unreachability: short-budget undecided cases abstain.
"""
import argparse, itertools, json, random, time, zipfile
from collections import defaultdict
from dataclasses import asdict
from pathlib import Path
import torch
from torch import nn
from torch.nn import functional as F
import nexus005r7 as r
from nexus.config import digest
from nexus.checkpoint import save, load, file_hash, write_json
from nexus.learning import setup, device_for
from nexus003 import cpu_state, mem, reset_mem, clean
ROOT=Path(__file__).resolve().parent
REF=json.loads((ROOT/'nexus006_reference.json').read_text())
N,H,U=r.N,r.H,r.UNREACH
ABSTAIN=-1
CONTINUE,FOUND,ABSENT=0,1,2

def sources(): return {**r.sources(),**{k:file_hash(ROOT/k) for k in ('nexus006.py','nexus006_reference.json')}}

def historical():
    if r.sources()!=REF['sources']: raise ValueError('R7 source mismatch')
    ban=r.historical(); out=set(ban)
    for i,k in enumerate(('train','dev','exam')):
        rows=r.dataset(REF['seed']+i,k,REF['train_groups'] if k=='train' else REF['groups'],ban)
        if digest([asdict(q) for q in rows])!=REF['datasets'][k]: raise ValueError('R7 dataset mismatch: '+k)
        out.update(r.r6.r5.gh(q.edges) for q in rows)
    return out

def dataset(seed,split,groups,ban):
    rng=random.Random(seed); seen=set(ban); rows=[]
    for n in ((6,8) if split!='exam' else (6,8,12,16)):
        for family in ('maze','random','chain','cycle'):
            for i in range(groups):
                for _ in range(20000):
                    if family in ('maze','random'): es,nodes,a,b,u=r.make_graph(rng,n,family)
                    else:
                        nodes=rng.sample(r.SYMBOLS,n); a,b=nodes[0],nodes[-1]; u=nodes[1]; es=list(zip(nodes,nodes[1:]))
                        if family=='cycle': es.append((b,a))
                        rng.shuffle(es); es=tuple(es)
                    if r.r6.r2.graph_ok(es,split,seen): break
                else: raise RuntimeError('graph exhaustion')
                seen.add(r.r6.r5.gh(es)); gid=f'{split}_{n}_{family}_{i}'
                queries=[(a,b),(b,a),(a,a),(a,u),tuple(rng.sample(nodes,2))]
                for s,g in queries:
                    ds=r.teacher(es,s); y=ds[r.SYMBOLS.index(g)]
                    for order,e in ([('base',es)] if split=='train' else [('base',es),('reverse',es[::-1])]):
                        rows.append(r.Task(gid,e,s,g,family,n,order,y,ds))
    return rows

@torch.no_grad()
def transitions(head,rows,cache,d,bs):
    if any(type(q) is not r.Input for q in rows): raise TypeError('public Input required')
    result=[]
    for i in range(0,len(rows),bs):
        x,m,s,g=r.features(rows[i:i+bs],cache,d)
        # Exactly R7 transition extraction, without calling Head.forward (which runs all frontiers).
        h=head.encoder(x); e=head.endpoints(h).reshape(*h.shape[:2],2,N).softmax(-1)
        adj=(e[:,:,0,:,None]*e[:,:,1,None,:]).masked_fill(~m[:,:,None,None],0.).amax(1)
        result.append((adj.cpu(),s.cpu(),g.cpu()))
    return tuple(torch.cat([x[k] for x in result]) for k in range(3))

def advance(x,adj): return torch.maximum(x,(x[:,:,None]*adj).amax(1))
def goal_value(x,g): return x.gather(1,g[:,None]).squeeze(1)

def features(x,prev,g,best):
    delta=(x-prev).abs(); p=goal_value(x,g); old=goal_value(prev,g)
    # Permutation-invariant summary; no raw symbol IDs, teacher distances or future states.
    return torch.stack([p,old,best,delta.amax(1),delta.mean(1),x.mean(1),prev.mean(1),
                        (x>.5).float().mean(1),(prev>.5).float().mean(1),
                        (x*(1-x)).mean(1),(p-old).clamp_min(0),x.amax(1)],1)

class Controller(nn.Module):
    def __init__(self):
        super().__init__(); self.net=nn.Sequential(nn.Linear(12,48),nn.GELU(),nn.Linear(48,48),nn.GELU(),nn.Linear(48,3))
    def forward(self,x): return self.net(x)

@torch.no_grad()
def prefixes(data,depth,d):
    adj,s,g=[v.to(d) for v in data]; x=F.one_hot(s,N).float(); prev=torch.zeros_like(x); best=goal_value(x,g); best_i=torch.zeros_like(s); fs=[]; scores=[]; answers=[]
    for t in range(depth+1):
        if t:
            prev=x; x=advance(x,adj); gain=(goal_value(x,g)-goal_value(prev,g)).clamp_min(0); take=gain>best; best_i=torch.where(take,t,best_i); best=torch.maximum(best,gain)
        fs.append(features(x,prev,g,best)); p=goal_value(x,g); scores.append(p); answers.append(torch.where(best>=1-p,best_i,U))
    return torch.stack(fs,1),torch.stack(scores,1),torch.stack(answers,1)

def targets(rows,depth,d):
    dist=torch.tensor([q.distance for q in rows],device=d); ecc=torch.tensor([max(x for x in q.distances if x!=U) for q in rows],device=d)
    t=torch.arange(depth+1,device=d)[None,:]; y=torch.zeros((len(rows),depth+1),dtype=torch.long,device=d)
    y=torch.where((dist[:,None]!=U)&(dist[:,None]<=t),FOUND,y)
    y=torch.where((dist[:,None]==U)&(ecc[:,None]+1<=t),ABSENT,y)
    return y

def actions(mode,ft,p,controller,threshold):
    hi,lo=threshold
    if mode=='fixed': return torch.zeros_like(p,dtype=torch.long)
    if mode=='heuristic':
        return torch.where(p>=hi,FOUND,torch.where((p<=1-hi)&(ft[:,3]<=lo),ABSENT,CONTINUE))
    prob=controller(ft).softmax(-1)
    return torch.where((prob[:,FOUND]>=hi)&(prob[:,FOUND]>=prob[:,ABSENT]),FOUND,torch.where(prob[:,ABSENT]>=lo,ABSENT,CONTINUE))

@torch.no_grad()
def rollout(data,mode,controller,threshold,budget,d):
    if not 0<=budget<=H: raise ValueError('budget outside range')
    adj,s,g=[v.to(d) for v in data]
    if mode=='fixed':
        pred=r.distribution(r.frontiers(adj,s,budget),g).argmax(-1)
        pred=torch.where(pred==budget+1,U if budget==H else ABSTAIN,pred)
        return pred.cpu(),torch.full_like(s,budget).cpu(),torch.full_like(s,3).cpu(),0
    idx=torch.arange(len(s),device=d); x=F.one_hot(s,N).float(); prev=torch.zeros_like(x); best=goal_value(x,g); best_i=torch.zeros_like(s)
    result=torch.full_like(s,ABSTAIN); cost=torch.zeros_like(s); reasons=torch.zeros_like(s); calls=0
    for t in range(budget+1):
        if not len(idx): break
        p=goal_value(x,g); ft=features(x,prev,g,best); a=actions(mode,ft,p,controller,threshold)
        # A learned stop-found must have nonzero arrival evidence; step 0 cannot declare absent.
        a=torch.where((a==FOUND)&(best<=0),CONTINUE,a); a=torch.where((a==ABSENT)&(t==0),CONTINUE,a)
        if mode=='learned': calls+=len(idx)
        pred=torch.where(a==FOUND,best_i,torch.where(a==ABSENT,U,ABSTAIN)); stop=a!=CONTINUE
        if t==budget:
            # At the complete public bound, fall back to the original R7 distribution.
            if budget==H: pred=torch.where(stop,pred,torch.where(best>=1-p,best_i,U))
            result[idx]=pred; cost[idx]=t; reasons[idx]=torch.where(stop,a,3); break
        result[idx[stop]]=pred[stop]; cost[idx[stop]]=t; reasons[idx[stop]]=a[stop]
        keep=~stop; idx=idx[keep]; adj=adj[keep]; g=g[keep]; best=best[keep]; best_i=best_i[keep]; prev=x[keep]
        if not len(idx): break
        x=advance(prev,adj); gain=(goal_value(x,g)-goal_value(prev,g)).clamp_min(0); take=gain>best; best_i=torch.where(take,t+1,best_i); best=torch.maximum(best,gain)
    return result.cpu(),cost.cpu(),reasons.cpu(),calls

def score(rows,pred,cost):
    stats=defaultdict(lambda:dict(total=0,correct=0,wrong=0,abstained=0,steps=0,false_unreachable=0,false_reachable=0)); records=[]
    for q,p,t in zip(rows,pred.tolist(),cost.tolist()):
        ok=p==q.distance; abst=p==ABSTAIN
        for k in ('all',q.family,'n'+str(q.size),'reachable' if q.distance!=U else 'unreachable','ood' if q.size>8 else 'id','d'+str(q.distance)):
            s=stats[k]; s['total']+=1;s['correct']+=ok;s['wrong']+=not ok and not abst;s['abstained']+=abst;s['steps']+=t;s['false_unreachable']+=p==U and q.distance!=U;s['false_reachable']+=p not in (U,ABSTAIN) and q.distance==U
        records.append(dict(group=q.group,order=q.order,family=q.family,size=q.size,edges=q.edges,start=q.start,goal=q.goal,distance=q.distance,prediction=p,steps=t,correct=ok,abstained=abst))
    for s in stats.values(): s['mean_steps']=s['steps']/s['total']; s['accuracy']=s['correct']/s['total']; s['coverage']=1-s['abstained']/s['total']
    return dict(metrics=dict(stats),predictions=records)

def calibrate(mode,controller,data,rows,d):
    grid=list(itertools.product((.5,.7,.9,.95,.99,.999,1.01),(.5,.7,.9,.95,.99,.999,1.01))) if mode=='learned' else list(itertools.product((.5,.7,.9,.95,.99,.999,1.01),(0.,1e-6,1e-4,.001,.01,.05)))
    # Calibrate using Dev only, same full-budget objective: correctness first, then work.
    best=None; entries=[]
    for th in grid:
        p,c,_,_=rollout(data,mode,controller,th,H,d); s=score(rows,p,c)['metrics']['all']; key=(s['wrong'],s['abstained'],s['steps'])
        entries.append(dict(threshold=th,metrics=s))
        if best is None or key<best[0]: best=(key,th)
    return best[1],entries

def train(root,controller,data,rows,d,a,mhash):
    cp=root/'resume.pt'; final=root/'controller.pt'; opt=torch.optim.AdamW(controller.parameters(),lr=a.lr,foreach=False,fused=False)
    fs,_,_=prefixes(data['train'],7,d); ys=targets(rows['train'],7,d); fs=fs.flatten(0,1); ys=ys.flatten(); step=0; hist=[]
    if cp.exists():
        st=load(cp); assert st['manifest_hash']==mhash; controller.load_state_dict(st['model']);opt.load_state_dict(st['optimizer']);step=st['step'];hist=st['history']
    counts=torch.bincount(ys,minlength=3).float(); weights=(counts.sum()/counts.clamp_min(1)).sqrt(); weights=weights/weights.mean()
    while step<a.steps:
        step+=1; rng=torch.Generator().manual_seed(a.seed+step*10000019); idx=torch.randint(len(fs),(a.batch,),generator=rng).to(d); controller.train();opt.zero_grad(set_to_none=True); loss=F.cross_entropy(controller(fs[idx]),ys[idx],weight=weights);loss.backward();opt.step()
        if step%a.eval_every==0 or step==a.steps:
            controller.eval(); hist.append(dict(step=step,loss=float(loss.detach()),train_prefix_accuracy=float((controller(fs).argmax(-1)==ys).float().mean()))); print('TRAIN',hist[-1],flush=True);save(cp,dict(manifest_hash=mhash,model=cpu_state(controller),optimizer=opt.state_dict(),step=step,history=hist))
    controller.eval();save(final,dict(model=cpu_state(controller),manifest_hash=mhash,step=step));return hist

def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--run',type=Path,default=Path('runs/NEXUS-006'));p.add_argument('--checkpoints',type=Path,default=Path('runs'));p.add_argument('--device',choices=('auto','cpu','cuda'),default='auto');p.add_argument('--small',action='store_true');p.add_argument('--resume',action='store_true');p.add_argument('--audit-only',action='store_true');p.add_argument('--seed',type=int,default=80627);p.add_argument('--steps',type=int,default=1024);p.add_argument('--eval-every',type=int,default=128);p.add_argument('--batch',type=int,default=128);p.add_argument('--train-groups',type=int,default=96);p.add_argument('--groups',type=int,default=24);p.add_argument('--eval-batch',type=int,default=64);p.add_argument('--lr',type=float,default=.001);a=p.parse_args(argv)
    if min(a.steps,a.eval_every,a.batch,a.train_groups,a.groups,a.eval_batch)<1 or a.lr<=0: p.error('invalid sizes')
    d=device_for(a.device);setup(a.seed,d); c=r.r6.config(a.small);core=r.r6.r3.HLR(c).to(d); head=r.Head(c.width,'frontier_deep').to(d)
    if not a.small and not a.audit_only:
        for path,sha in ((a.checkpoints/'NEXUS-005R6'/'soft_corrupt'/'selected.pt',REF['base_sha256']),(a.checkpoints/'NEXUS-005R7'/'frontier_deep'/'selected.pt',REF['checkpoint_sha256'])):
            if file_hash(path)!=sha: raise ValueError('checkpoint hash mismatch: '+str(path))
        st=load(a.checkpoints/'NEXUS-005R6'/'soft_corrupt'/'selected.pt');assert st['config']==asdict(c);core.load_state_dict(st['model']);del st
        st=load(a.checkpoints/'NEXUS-005R7'/'frontier_deep'/'selected.pt');assert st['arm']=='frontier_deep' and st['width']==c.width and st['base_sha256']==REF['base_sha256'];head.load_state_dict(st['model']);del st
    core.requires_grad_(False).eval();head.requires_grad_(False).eval();controller=Controller().to(d)
    if a.audit_only:
        rows=dataset(a.seed,'dev',1,set())[:10];pub=list(map(r.public,rows));cache=r.encode(core,pub,d,4);data=transitions(head,pub,cache,d,8);x,m,s,g=r.features(pub,cache,d);p0,*_=head(x,m,s,g,H);p1,cost,_,_=rollout(data,'fixed',controller,(1.,0.),H,d);assert torch.equal(p0.argmax(-1).cpu(),p1);print('AUDIT',dict(controller_parameters=sum(p.numel() for p in controller.parameters()),parity=True,steps=cost.tolist()),flush=True);return
    ban=historical();rows={k:dataset(a.seed+i,k,a.train_groups if k=='train' else a.groups,ban) for i,k in enumerate(('train','dev','exam'))};sets=[{r.r6.r5.gh(q.edges) for q in rr} for rr in rows.values()];assert all(not x&y for x,y in itertools.combinations(sets,2)) and all(not x&ban for x in sets)
    cfg={k:getattr(a,k) for k in ('seed','steps','eval_every','batch','train_groups','groups','eval_batch','lr','small')};cfg.update(device=str(d),torch=str(torch.__version__),sources=sources(),base_sha256=None if a.small else REF['base_sha256'],head_sha256=None if a.small else REF['checkpoint_sha256'],historical_excluded=len(ban),datasets={k:digest([asdict(q) for q in rr]) for k,rr in rows.items()},counts={k:len(rr) for k,rr in rows.items()});root=a.run
    if a.resume:
        if json.loads((root/'manifest.json').read_text())!=cfg: raise ValueError('resume configuration differs')
    else:root.mkdir(parents=True,exist_ok=False);write_json(root/'manifest.json',cfg)
    reset_mem(d);start=time.perf_counter();cache=r.encode(core,[r.public(q) for rr in rows.values() for q in rr],d,8);data={k:transitions(head,list(map(r.public,rr)),cache,d,a.eval_batch) for k,rr in rows.items()};encoding=dict(seconds=time.perf_counter()-start,memory=mem(d));del core,head,cache;clean(d);print('ENCODING',encoding,flush=True)
    start=time.perf_counter();hist=train(root,controller,data,rows,d,a,digest(cfg));training_seconds=time.perf_counter()-start
    ths={};cal={}
    for mode in ('heuristic','learned'): ths[mode],cal[mode]=calibrate(mode,controller,data['dev'],rows['dev'],d)
    write_json(root/'calibration.json',dict(thresholds=ths,grid=cal))
    results={}
    for mode in ('fixed','heuristic','learned'):
        for budget in (3,7,15):
            key=f'{mode}_{budget}';th=ths.get(mode,(1.,0.));pred=[];cost=[];reasons=[];calls=0;reset_mem(d)
            if d.type=='cuda': torch.cuda.synchronize(d)
            start=time.perf_counter()
            for i in range(0,len(rows['exam']),a.eval_batch):
                pp,cc,rr,nn=rollout(tuple(v[i:i+a.eval_batch] for v in data['exam']),mode,controller,th,budget,d);pred.append(pp);cost.append(cc);reasons.append(rr);calls+=nn
            if d.type=='cuda': torch.cuda.synchronize(d)
            elapsed=time.perf_counter()-start;out=score(rows['exam'],torch.cat(pred),torch.cat(cost));out.update(seconds=elapsed,memory=mem(d),controller_calls=calls,threshold=th,budget=budget,reason_counts=torch.bincount(torch.cat(reasons),minlength=4).tolist());
            for record,reason in zip(out['predictions'],torch.cat(reasons).tolist()): record['stop_reason']={0:'continue',1:'found',2:'absent',3:'budget'}[reason]
            write_json(root/(key+'.json'),out);results[key]={k:v for k,v in out.items() if k!='predictions'};print(key,out['metrics']['all'],flush=True)
    baseline=results['fixed_15']['metrics']['all']; comparison={k:dict(delta_correct=v['metrics']['all']['correct']-baseline['correct'],step_reduction=1-v['metrics']['all']['steps']/baseline['steps'],latency_ratio=v['seconds']/max(results['fixed_15']['seconds'],1e-12)) for k,v in results.items()}
    write_json(root/'summary.json',dict(comparison=comparison,results=results,encoding=encoding,training_seconds=training_seconds,history=hist,controller_parameters=sum(p.numel() for p in controller.parameters()),controller_sha256=file_hash(root/'controller.pt'),note='Fixed R7 propagation; learned stop/continue/absent. Short cap abstains when undecided; full cap uses R7 fallback. Timings exclude encoding. Dev calibration only. Small uses random frozen weights.'))
    report=root.parent/f'{root.name}_report_{time.strftime("%Y%m%d_%H%M%S")}_{time.time_ns()%1000000000:09d}.zip'
    with zipfile.ZipFile(report,'x',zipfile.ZIP_DEFLATED) as z:
        for f in sorted(root.glob('*.json')): z.write(f,f.relative_to(root))
        for k in sources(): z.write(ROOT/k,'source/'+k)
    print('REPORT',report,flush=True)
if __name__=='__main__': main()
