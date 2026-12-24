"""NEXUS-005R7: learned transition extraction and recurrent parallel frontier reasoning.
Fixed max-product recurrence is an algorithmic inductive bias, not learned BFS control.
Reference BFS is used only for labels and scoring. No graph lookup in model forward.
"""
import argparse, itertools, json, random, time, zipfile
from collections import defaultdict, deque
from dataclasses import dataclass, asdict
from pathlib import Path
import torch
from torch import nn
from torch.nn import functional as F
import nexus005r6 as r6
from nexus.config import digest
from nexus.checkpoint import save, load, file_hash, write_json
from nexus.learning import setup, device_for
from nexus003 import cpu_state, mem, reset_mem, clean
ROOT=Path(__file__).resolve().parent
REF=json.loads((ROOT/'nexus005r7_reference.json').read_text())
SYMBOLS=tuple('ABCDEFGHIJKLMNOP'); N=len(SYMBOLS); H=N-1; UNREACH=H+1
ARMS=('direct','frontier_final','frontier_deep')

def sources(): return {**r6.sources(),**{k:file_hash(ROOT/k) for k in ('nexus005r7.py','nexus005r7_reference.json')}}

def historical():
    if r6.sources()!=REF['sources']: raise ValueError('R6 source mismatch')
    ban=r6.historical(); out=set(ban)
    for key,offset,groups in [('train',0,REF['train_groups']),('dev',1,REF['groups']),('exam',2,REF['groups'])]:
        rows=r6.dataset(REF['seed']+offset,key,groups,ban,key=='train')
        if digest([asdict(q) for q in rows])!=REF['datasets'][key]: raise ValueError('R6 dataset mismatch: '+key)
        out.update(r6.r5.gh(q.edges) for q in rows)
    return out

@dataclass(frozen=True)
class Input:
    group:str
    edges:tuple
    start:str
    goal:str
    family:str
    size:int
    order:str
@dataclass(frozen=True)
class Task(Input):
    distance:int
    distances:tuple

def public(q): return Input(q.group,q.edges,q.start,q.goal,q.family,q.size,q.order)

def teacher(edges,start):
    """Dataset/evaluation ONLY; not called by neural inference."""
    adj=defaultdict(list)
    for a,b in edges: adj[a].append(b)
    dist={start:0}; queue=deque([start])
    while queue:
        a=queue.popleft()
        for b in adj[a]:
            if b not in dist: dist[b]=dist[a]+1; queue.append(b)
    return tuple(dist.get(x,UNREACH) for x in SYMBOLS)

def make_graph(rng,n,family):
    nodes=rng.sample(SYMBOLS,n); spine=nodes[:-3]; dead,u,v=nodes[-3:]
    # Main spine, dead-end branch, backward edges (cycles), separate component.
    edges=set(zip(spine,spine[1:])); edges.update(((spine[0],dead),(u,v),(v,u)))
    for i in range(1,len(spine)):
        if rng.random()<.65: edges.add((spine[i],spine[i-1]))
    if family=='random':
        # Shortcuts and competing paths within a component, still unreachable across components.
        options=[(a,b) for a in spine+[dead] for b in spine+[dead] if a!=b and (a,b) not in edges]
        edges.update(rng.sample(options,min(len(options),n//2)))
    es=sorted(edges); rng.shuffle(es)
    return tuple(es),nodes,spine[0],spine[-1],u

def dataset(seed,split,groups,ban):
    rng=random.Random(seed); seen=set(ban); rows=[]
    for n in ((6,8) if split!='exam' else (6,8,12,16)):
        for family in ('maze','random'):
            for g in range(groups):
                for _ in range(20000):
                    es,nodes,start,goal,unreach=make_graph(rng,n,family)
                    if r6.r2.graph_ok(es,split,seen): break
                else: raise RuntimeError('graph exhaustion')
                seen.add(r6.r5.gh(es)); gid=f'{split}_{n}_{family}_{g}'
                # Forced long/short reachable, disconnected, reversed and random queries.
                queries=[(start,goal),(start,unreach),(goal,start),tuple(rng.sample(nodes,2))]
                for a,b in queries:
                    ds=teacher(es,a); y=ds[SYMBOLS.index(b)]
                    for order,e in ([('base',es)] if split=='train' else [('base',es),('reverse',es[::-1])]):
                        rows.append(Task(gid,e,a,b,family,n,order,y,ds))
    return rows

@torch.no_grad()
def encode(core,rows,d,bs):
    """Cache frozen R6 relation representations by presented graph; labels not accepted."""
    if any(type(q) is not Input for q in rows): raise TypeError('public Input required')
    keys=list(dict.fromkeys(q.edges for q in rows)); cache={}; core.eval()
    for i in range(0,len(keys),bs):
        chunk=keys[i:i+bs]; flat=[r6.r3.TOK.prompt('R:'+a+'>'+b) for es in chunk for a,b in es]
        x=torch.tensor(flat,device=d); z=core.run_blocks(core.embed(x),0,2)[:,-1].detach().cpu(); pos=0
        for es in chunk:
            cache[es]=z[pos:pos+len(es)].clone(); pos+=len(es)
    return cache

def features(rows,cache,d):
    if any(type(q) is not Input for q in rows): raise TypeError('public Input required')
    slots=max(len(q.edges) for q in rows); width=next(iter(cache.values())).shape[-1]
    x=torch.zeros(len(rows),slots,width); mask=torch.zeros(len(rows),slots,dtype=torch.bool)
    for i,q in enumerate(rows): x[i,:len(q.edges)]=cache[q.edges]; mask[i,:len(q.edges)]=True
    return x.to(d),mask.to(d),torch.tensor([SYMBOLS.index(q.start) for q in rows],device=d),torch.tensor([SYMBOLS.index(q.goal) for q in rows],device=d)

class Head(nn.Module):
    def __init__(self,width,arm):
        super().__init__(); self.arm=arm
        self.encoder=nn.Sequential(nn.LayerNorm(width),nn.Linear(width,128),nn.GELU(),nn.Linear(128,128),nn.GELU())
        self.endpoints=nn.Linear(128,2*N)
        # Direct baseline gets same relation embeddings and query, no recurrence.
        self.query=nn.Linear(2*N,128); self.direct=nn.Sequential(nn.Linear(256,128),nn.GELU(),nn.Linear(128,H+2))
    def forward(self,x,mask,start,goal,depth):
        h=self.encoder(x); e=self.endpoints(h).reshape(*h.shape[:2],2,N)
        if self.arm=='direct':
            q=self.query(torch.cat((F.one_hot(start,N),F.one_hot(goal,N)),dim=-1).to(x.dtype)); w=(h*q[:,None]).sum(-1)/128**.5; w=w.masked_fill(~mask,-torch.inf).softmax(-1)
            logits=self.direct(torch.cat(((h*w[:,:,None]).sum(1),q),dim=-1)); return logits.softmax(-1),None,e,None
        p=e.softmax(-1); adj=(p[:,:,0,:,None]*p[:,:,1,None,:]).masked_fill(~mask[:,:,None,None],0.).amax(1)
        reach=frontiers(adj,start,depth); dist=distribution(reach,goal)
        return dist,reach,e,adj

def frontiers(adj,start,depth):
    # All node trajectories simultaneously; learned transition scores, fixed max-product + retention.
    x=F.one_hot(start,N).to(adj.dtype); states=[x]
    for _ in range(depth):
        x=torch.maximum(x,(x[:,:,None]*adj).amax(1)); states.append(x)
    return torch.stack(states,1)

def distribution(reach,goal):
    p=reach.gather(2,goal[:,None,None].expand(-1,reach.shape[1],1)).squeeze(-1)
    # First-arrival mass; final class denotes unreachable within the given public budget.
    return torch.cat((p[:,:1],(p[:,1:]-p[:,:-1]).clamp_min(0),1-p[:,-1:]),1)

def greedy(adj,start,goal,depth):
    # Matched single-path comparator: no visited-set/branch backtracking. Stop on no confident edge.
    cur=start.clone(); alive=torch.ones_like(cur,dtype=torch.bool); ans=torch.full_like(cur,UNREACH); ans=torch.where(cur==goal,0,ans)
    for step in range(1,depth+1):
        score,idx=adj[torch.arange(len(cur),device=cur.device),cur].max(-1); alive=alive&(score>=.5); cur=idx
        ans=torch.where(alive&(cur==goal)&(ans==UNREACH),step,ans)
    return ans

def loss_for(model,rows,cache,d,depth):
    x,mask,s,g=features(list(map(public,rows)),cache,d); p,reach,e,_=model(x,mask,s,g,depth)
    y=torch.tensor([q.distance for q in rows],device=d); y=torch.where(y>depth,p.shape[1]-1,y) if reach is not None else y
    loss=-p.gather(1,y[:,None]).clamp_min(1e-8).log().mean()
    if model.arm=='frontier_deep':
        ds=torch.tensor([q.distances for q in rows],device=d); target=(ds[:,None,:]<=torch.arange(depth+1,device=d)[None,:,None]).float()
        loss=loss+F.binary_cross_entropy(reach.clamp(1e-6,1-1e-6),target)
        # Endpoint labels are used only during education, to identify transitions from latent slots.
        labels=torch.tensor([[ [SYMBOLS.index(a),SYMBOLS.index(b)] for a,b in q.edges]+[[-100,-100]]*(x.shape[1]-len(q.edges)) for q in rows],device=d)
        loss=loss+F.cross_entropy(e.reshape(-1,N),labels.reshape(-1),ignore_index=-100)
    return loss

@torch.no_grad()
def assess(model,rows,cache,d,bs):
    model.eval(); reset_mem(d); start=time.perf_counter(); preds=[]; endpoints_correct=0; endpoints_total=0; stats=defaultdict(lambda:dict(total=0,distance=0,reachable=0,greedy=0,greedy_total=0))
    for i in range(0,len(rows),bs):
        chunk=rows[i:i+bs]; x,mask,s,g=features(list(map(public,chunk)),cache,d); p,reach,e,adj=model(x,mask,s,g,H)
        if not torch.isfinite(p).all(): raise FloatingPointError('nonfinite scores')
        if adj is not None:
            ep=e.argmax(-1).cpu().tolist()
            for row,guesses in zip(chunk,ep):
                endpoints_correct+=sum(int(pair==[SYMBOLS.index(a),SYMBOLS.index(b)]) for pair,(a,b) in zip(guesses,row.edges)); endpoints_total+=len(row.edges)
        y=p.argmax(-1).cpu().tolist(); gy=greedy(adj,s,g,H).cpu().tolist() if adj is not None else [None]*len(chunk)
        for q,a,b in zip(chunk,y,gy):
            ok=a==q.distance; reachable=(a==UNREACH)==(q.distance==UNREACH)
            preds.append({**asdict(q),'prediction':a,'correct':ok,'reachable_correct':reachable,'greedy_prediction':b})
            for key in ('all',q.family,f'n{q.size}',f'd{q.distance}', 'unreachable' if q.distance==UNREACH else 'reachable', 'ood_size' if q.size>8 else 'id_size'):
                z=stats[key]; z['total']+=1; z['distance']+=ok; z['reachable']+=reachable; z['greedy_total']+=b is not None; z['greedy']+=b==q.distance
    return dict(metrics=dict(stats),endpoint_pairs=dict(correct=endpoints_correct,total=endpoints_total),predictions=preds,seconds=time.perf_counter()-start,memory=mem(d))

def selection(res):
    s=res['metrics']; acc=lambda k:s[k]['distance']/s[k]['total']; return (min(acc('reachable'),acc('unreachable')),acc('all'))

def phase(root,arm,width,initial,rows,cache,d,a,mhash):
    folder=root/arm; folder.mkdir(exist_ok=True); final=folder/'selected.pt'; cp=folder/'resume.pt'; done=folder/'outcome.json'
    if done.exists():
        out=json.loads(done.read_text()); assert file_hash(final)==out['sha256']; return out
    model=Head(width,arm).to(d); model.load_state_dict(initial); opt=torch.optim.AdamW(model.parameters(),lr=a.lr,foreach=False,fused=False)
    step=0; best=None; best_key=None; best_step=0; history=[]; elapsed=0.; stream='0'*64; peak={}
    if cp.exists():
        st=load(cp); assert st['manifest_hash']==mhash and st['arm']==arm; model.load_state_dict(st['model']); opt.load_state_dict(st['optimizer']); step,best,best_key,best_step,history,elapsed,stream,peak=(st[k] for k in ('step','best','best_key','best_step','history','elapsed','stream','peak'))
    def evaluate():
        nonlocal best,best_key,best_step
        result=assess(model,rows['dev'],cache,d,a.eval_batch); key=selection(result); history.append(dict(step=step,metrics=result['metrics'],selection_key=key))
        if best_key is None or tuple(key)>tuple(best_key): best=cpu_state(model); best_key=key; best_step=step
        print(arm,step,result['metrics']['all'],flush=True)
    if not history: evaluate()
    train=rows['train']; pool=[[q for q in train if q.distance!=UNREACH],[q for q in train if q.distance==UNREACH]]
    while step<a.steps:
        start=time.perf_counter(); step+=1; model.train(); rng=random.Random(a.seed+step*10000019); batch=[rng.choice(pool[i%2]) for i in range(a.batch)]; stream=digest([stream,[asdict(q) for q in batch]])
        reset_mem(d); opt.zero_grad(set_to_none=True); loss=loss_for(model,batch,cache,d,7); loss.backward(); torch.nn.utils.clip_grad_norm_(model.parameters(),1.,error_if_nonfinite=True); opt.step()
        if d.type=='cuda': torch.cuda.synchronize(d)
        elapsed+=time.perf_counter()-start
        for k,v in (mem(d) or {}).items(): peak[k]=max(peak.get(k,0),v)
        if step%a.eval_every==0 or step==a.steps:
            evaluate(); save(cp,dict(manifest_hash=mhash,arm=arm,model=cpu_state(model),optimizer=opt.state_dict(),step=step,best=best,best_key=best_key,best_step=best_step,history=history,elapsed=elapsed,stream=stream,peak=peak))
    model.load_state_dict(best); save(final,dict(model=best,arm=arm,width=width,step=best_step,base_sha256=None if a.small else REF['checkpoint_sha256']))
    out=dict(arm=arm,sha256=file_hash(final),best_step=best_step,history=history,stream=stream,training_seconds=elapsed,training_memory=peak,parameters=sum(p.numel() for p in model.parameters()),active_parameters=sum(p.numel() for name,p in model.named_parameters() if (not name.startswith('endpoints.') if arm=='direct' else not name.startswith(('direct.','query.')))))
    for key in ('dev','exam'):
        result=assess(model,rows[key],cache,d,a.eval_batch); write_json(folder/(key+'.json'),result); out[key]={k:v for k,v in result.items() if k!='predictions'}
    write_json(done,out); del model,opt; clean(d); return out

def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__); p.add_argument('--run',type=Path,default=Path('runs/NEXUS-005R7')); p.add_argument('--checkpoints',type=Path,default=Path('runs')); p.add_argument('--device',choices=('auto','cpu','cuda'),default='auto'); p.add_argument('--small',action='store_true'); p.add_argument('--resume',action='store_true'); p.add_argument('--audit-only',action='store_true'); p.add_argument('--seed',type=int,default=73127); p.add_argument('--steps',type=int,default=1024); p.add_argument('--eval-every',type=int,default=128); p.add_argument('--batch',type=int,default=16); p.add_argument('--eval-batch',type=int,default=32); p.add_argument('--train-groups',type=int,default=256); p.add_argument('--groups',type=int,default=24); p.add_argument('--lr',type=float,default=.001); a=p.parse_args(argv)
    if min(a.steps,a.eval_every,a.batch,a.eval_batch,a.train_groups,a.groups)<1 or a.batch<2 or a.lr<=0: p.error('invalid sizes')
    d=device_for(a.device); setup(a.seed,d); c=r6.config(a.small); core=r6.r3.HLR(c).to(d)
    if not a.small and not a.audit_only:
        path=a.checkpoints/'NEXUS-005R6'/'soft_corrupt'/'selected.pt'
        if file_hash(path)!=REF['checkpoint_sha256']: raise ValueError('R6 checkpoint hash mismatch')
        st=load(path); assert st['config']==asdict(c); core.load_state_dict(st['model']); del st
    core.requires_grad_(False).eval(); setup(a.seed+1,d); initial=cpu_state(Head(c.width,'direct'))
    if a.audit_only:
        rows=dataset(a.seed,'dev',1,set())[:8]; pub=list(map(public,rows)); cache=encode(core,pub,d,4); x,m,s,g=features(pub,cache,d); head=Head(c.width,'frontier_deep').to(d); pr,reach,_,_=head(x,m,s,g,H); assert torch.allclose(pr.sum(1),torch.ones(len(rows),device=d),atol=1e-5); print('AUDIT',{'core_parameters':sum(p.numel() for p in core.parameters()),'head_parameters':sum(p.numel() for p in head.parameters()),'finite':bool(torch.isfinite(pr).all()),'distribution_sum':pr.sum(1).tolist()},flush=True); return
    ban=historical(); rows={k:dataset(a.seed+i,k,a.train_groups if k=='train' else a.groups,ban) for i,k in enumerate(('train','dev','exam'))}
    sets=[{r6.r5.gh(q.edges) for q in rr} for rr in rows.values()]; assert all(not x&y for x,y in itertools.combinations(sets,2)) and all(not x&ban for x in sets)
    cfg={k:getattr(a,k) for k in ('seed','steps','eval_every','batch','eval_batch','train_groups','groups','lr','small')}; cfg.update(device=str(d),torch=str(torch.__version__),model=asdict(c),sources=sources(),base_sha256=None if a.small else REF['checkpoint_sha256'],historical_excluded=len(ban),datasets={k:digest([asdict(q) for q in rr]) for k,rr in rows.items()},counts={k:len(rr) for k,rr in rows.items()})
    root=a.run
    if a.resume:
        if json.loads((root/'manifest.json').read_text())!=cfg: raise ValueError('resume configuration differs')
    else: root.mkdir(parents=True,exist_ok=False); write_json(root/'manifest.json',cfg)
    start=time.perf_counter(); reset_mem(d); cache=encode(core,[public(q) for rr in rows.values() for q in rr],d,8); encoding=dict(seconds=time.perf_counter()-start,memory=mem(d),graphs_presentations=len(cache),cpu_bytes=sum(x.numel()*x.element_size() for x in cache.values())); del core; clean(d); print('ENCODING',encoding,flush=True)
    results={arm:phase(root,arm,c.width,initial,rows,cache,d,a,digest(cfg)) for arm in ARMS}
    write_json(root/'summary.json',dict(arms=results,encoding=encoding,note='Fixed max-product recurrence with learned edge extraction; no teacher in inference. Public maximum 15 steps at eval, 7 at training. No learned halting, explicit path reconstruction or autonomous recovery. Greedy is a matched inference ablation. Small random smoke.'))
    report=root.parent/f'{root.name}_report_{time.strftime("%Y%m%d_%H%M%S")}_{time.time_ns()%1000000000:09d}.zip'
    with zipfile.ZipFile(report,'x',zipfile.ZIP_DEFLATED) as z:
        for f in sorted(root.rglob('*.json')): z.write(f,f.relative_to(root))
        for k in sources(): z.write(ROOT/k,'source/'+k)
    print('REPORT',report,flush=True)
if __name__=='__main__': main()
