"""NEXUS-005R6: supervised compositional HLR with shared weights and soft token feedback.
No symbolic traversal or target labels in inference. The requested hop count is public.
"""
import argparse, itertools, json, random, time, zipfile
from collections import defaultdict
from dataclasses import asdict, dataclass
from pathlib import Path
import torch
from torch.nn import functional as F
import nexus005r5 as r5
import nexus005r4 as r4
import nexus005r3 as r3
import nexus005r2 as r2
from nexus.growth.model import GrowthConfig
from nexus.checkpoint import file_hash, load, save, write_json
from nexus.config import digest
from nexus.learning import setup, device_for
from nexus003 import mem, reset_mem, clean, cpu_state
ROOT=Path(__file__).resolve().parent
REF=json.loads((ROOT/'nexus005r6_reference.json').read_text())
ARMS=('frozen_hard','frozen_soft','direct','hard_deep','soft_final','soft_deep','soft_corrupt')
STATIC=set(ARMS[:2])

def sources(): return {**r5.sources(),**{k:file_hash(ROOT/k) for k in ('nexus005r6.py','nexus005r6_reference.json')}}

def historical():
    if REF['sources']!=r5.sources(): raise ValueError('R5 source mismatch')
    old=r5.historical(); out=set(old)
    for key,offset,groups in [('train',0,REF['train_groups']),('dev',1,REF['groups']),('exam',2,REF['groups'])]:
        rows=r5.dataset(REF['seed']+offset,key,groups,old,key=='train')
        if digest([asdict(q) for q in rows])!=REF['datasets'][key]: raise ValueError('R5 dataset mismatch: '+key)
        out.update(r5.gh(q.edges) for q in rows)
    return out

@dataclass(frozen=True)
class Input:
    group:str
    edges:tuple
    query:str
    direction:str
    hops:int
    order:str
@dataclass(frozen=True)
class Task(Input):
    trace:tuple

def public(q): return Input(q.group,q.edges,q.query,q.direction,q.hops,q.order)

def graph(rng,split,hops,n,ban):
    # A primary path plus a separate distractor path (or disjoint edges for replay).
    # Extra continuation on the primary path makes the requested depth meaningful.
    for _ in range(20000):
        nodes=rng.sample(r5.SYMBOLS,len(r5.SYMBOLS)); extra=rng.randrange(min(2,n-hops)+1); l=hops+extra
        if hops==1 and n<=8 and rng.random()<.5:
            es=list(zip(nodes[:2*n:2],nodes[1:2*n:2])); path=nodes[:2]
        else:
            path=nodes[:l+1]; es=list(zip(path,path[1:])); rem=nodes[l+1:]; k=n-l
            if k: es.extend(zip(rem[:k],rem[1:k+1]))
        rng.shuffle(es); es=tuple(es)
        if len(es)!=n or not r2.graph_ok(es,split,ban): continue
        return es,tuple(path[:hops+1])
    raise RuntimeError('graph exhaustion')

def dataset(seed,split,groups,ban,train=False):
    rng=random.Random(seed); seen=set(ban); rows=[]
    specs=[(1,2),(1,4),(2,4),(2,6),(3,5),(3,8)] if split!='exam' else [(1,2),(1,4),(1,8),(2,4),(2,6),(3,5),(3,8),(4,8),(5,10),(6,12),(2,12),(3,12)]
    for hops,n in specs:
        for g in range(groups):
            es,path=graph(rng,split,hops,n,seen); seen.add(r5.gh(es)); gid=f'{split}_{hops}_{n}_{g}'
            for direction,p in [('forward',path),('inverse',path[::-1])]:
                orders=[('base',es)] if train else [('base',es),('reverse',es[::-1])]
                for order,e in orders: rows.append(Task(gid,e,p[0],direction,hops,order,p[1:]))
    return rows

def config(small): return GrowthConfig(width=64 if small else 1024,heads=4 if small else 16,layers=8,context=128 if small else 1024,ff_mult=2 if small else 4,rank=8 if small else 128)

def targets(rows,d):
    return torch.tensor([[ord(x) for x in q.trace]+[-100]*(max(r.hops for r in rows)-q.hops) for q in rows],device=d)

def rollout(m,rows,d,arm,seed=0,prob=0.):
    # Only public inputs accepted. No lookup of matching edge or target symbol.
    if any(type(q) is not Input for q in rows): raise TypeError('inference requires public Input')
    x,mask=r4.pack(rows,d); b,s,t=x.shape; depth=torch.tensor([q.hops for q in rows],device=d)
    e=m.run_blocks(m.embed(x[:,:-1].reshape(b*(s-1),t)),0,2)[:,-1].reshape(b,s-1,-1)
    template=x[:,-1].clone(); direct=arm=='direct'; hard=arm in ('frozen_hard','hard_deep')
    if direct: template[:,4]=torch.where(depth>1,depth+ord('0'),template[:,4])
    query_emb=m.embed(template); z=query_emb; results=[]; selections=[]
    # Seeds depend on public input only. Same choices for all arms, independent of labels.
    rngs=[random.Random(int(digest([seed,q.edges,q.query,q.direction,q.hops])[:16],16)) for q in rows]
    for hop in range(1 if direct else max(q.hops for q in rows)):
        q=m.run_blocks(z,0,2)[:,-1]; coarse,w=m.read(q,e,mask)
        if prob:
            idx=torch.tensor([rng.randrange(len(r.edges)) if rng.random()<prob else -1 for rng,r in zip(rngs,rows)],device=d)
            coarse=torch.where((idx>=0)[:,None],e[torch.arange(b,device=d),idx.clamp_min(0)],coarse)
        refined=m.run_blocks(torch.stack((coarse,q),1),2,4)[:,-1]; fine,_=m.read(refined,e,mask)
        h=m.run_blocks(torch.stack((fine,refined),1),4,8)[:,-1]; logits=F.linear(m.norm(h),m.token.weight); results.append(logits)
        if not direct:
            # Continuous expected embedding; no teacher forcing or argmax in soft arms.
            next_emb=m.token(logits.argmax(-1)) if hard else logits.softmax(-1)@m.token.weight
            z=torch.cat((query_emb[:,:3],(next_emb+m.position.weight[3])[:,None],query_emb[:,4:]),1)
    stack=torch.stack(results,1); final=stack[:,0] if direct else stack[torch.arange(b,device=d),depth-1]
    return final,stack

def loss_for(final,stack,rows,d,arm):
    y=torch.tensor([ord(q.trace[-1]) for q in rows],device=d); loss=F.cross_entropy(final,y)
    if arm in ('hard_deep','soft_deep','soft_corrupt'):
        yy=targets(rows,d); active=yy.ne(-100); final_mask=torch.arange(yy.shape[1],device=d)[None,:]==torch.tensor([q.hops-1 for q in rows],device=d)[:,None]; active=active&~final_mask
        if active.any(): loss=loss+.5*F.cross_entropy(stack[active],yy[active])
    return loss

@torch.no_grad()
def assess(m,rows,d,arm,bs,prob=0.,seed=0):
    m.eval(); data=[]; start=time.perf_counter(); reset_mem(d)
    for i in range(0,len(rows),bs):
        chunk=rows[i:i+bs]; final,stack=rollout(m,list(map(public,chunk)),d,arm,seed,prob)
        if not torch.isfinite(final).all(): raise FloatingPointError('nonfinite logits')
        for q,p,trace in zip(chunk,final.argmax(-1).cpu().tolist(),stack.argmax(-1).cpu().tolist()):
            expected=list(map(ord,q.trace)); trace=trace[:q.hops] if arm!='direct' else None
            data.append({**asdict(q),'prediction':p,'correct':p==expected[-1],'predicted_trace':trace,'path_correct':None if trace is None else trace==expected})
    stats=defaultdict(lambda:dict(total=0,correct=0,paths=0,path_total=0))
    for q in data:
        for key in ('all',str(q['hops']),q['direction'],f"{q['hops']}/{len(q['edges'])}"):
            z=stats[key]; z['total']+=1; z['correct']+=q['correct']; z['path_total']+=q['path_correct'] is not None; z['paths']+=q['path_correct'] is True
    return {'metrics':dict(stats),'predictions':data,'seconds':time.perf_counter()-start,'memory':mem(d)}

def select(res):
    s=res['metrics']; acc=lambda k:s[k]['correct']/s[k]['total']; return (int(acc('1')>=.95),min(acc('2'),acc('3')),acc('1'),acc('all'))

def sample(train,seed,step,batch):
    rng=random.Random(seed+step*10000019); groups={n:[q for q in train if q.hops==n] for n in (1,2,3)}
    # Identical batches across trained arms; at least one one-hop replay row.
    n=max(1,batch//4); return rng.choices(groups[1],k=n)+[rng.choice(groups[2+(j%2)]) for j in range(batch-n)]

def phase(root,arm,c,initial,d,a,train,dev,exam,manifest_hash):
    folder=root/arm; folder.mkdir(exist_ok=True); done=folder/'outcome.json'; final=folder/'selected.pt'; cp=folder/'resume.pt'
    if done.exists():
        out=json.loads(done.read_text()); assert file_hash(final)==out['sha256']; return out
    setup(a.seed,d); m=r3.HLR(c).to(d); m.load_state_dict(initial); static=arm in STATIC; opt=None if static else torch.optim.AdamW(m.parameters(),lr=a.lr,foreach=False,fused=False)
    step=0; best=None; best_key=None; best_step=0; history=[]; elapsed=0.; peak={}; stream='0'*64
    if cp.exists():
        state=load(cp); assert state['manifest_hash']==manifest_hash and state['arm']==arm
        m.load_state_dict(state['model']); opt.load_state_dict(state['optimizer']); step,best,best_key,best_step,history,elapsed,stream,peak=(state[k] for k in ('step','best','best_key','best_step','history','elapsed','stream','peak')); del state
    def evaluate():
        nonlocal best,best_key,best_step
        result=assess(m,dev,d,arm,a.eval_batch); key=select(result); history.append({'step':step,'metrics':result['metrics'],'selection_key':key})
        if best_key is None or tuple(key)>tuple(best_key): best=cpu_state(m); best_key=key; best_step=step
        print(arm,step,{k:(v['correct'],v['total']) for k,v in result['metrics'].items() if k in ('1','2','3')},flush=True)
    if step==0: evaluate()
    reset_mem(d)
    while not static and step<a.steps:
        start=time.perf_counter(); step+=1; m.train(); rows=sample(train,a.seed,step,a.batch); stream=digest([stream,[asdict(q) for q in rows]])
        opt.zero_grad(set_to_none=True); final_logits,stack=rollout(m,list(map(public,rows)),d,arm,a.seed+step,.25 if arm=='soft_corrupt' else 0.); loss=loss_for(final_logits,stack,rows,d,arm)
        if not torch.isfinite(loss): raise FloatingPointError('nonfinite loss')
        loss.backward(); torch.nn.utils.clip_grad_norm_(m.parameters(),1.,error_if_nonfinite=True); opt.step()
        if d.type=='cuda': torch.cuda.synchronize(d)
        elapsed+=time.perf_counter()-start
        if step%a.eval_every==0 or step==a.steps:
            for k,v in (mem(d) or {}).items(): peak[k]=max(peak.get(k,0),v)
            evaluate(); save(cp,dict(manifest_hash=manifest_hash,arm=arm,model=cpu_state(m),optimizer=opt.state_dict(),step=step,best=best,best_key=best_key,best_step=best_step,history=history,elapsed=elapsed,stream=stream,peak=peak)); reset_mem(d)
    m.load_state_dict(best); save(final,{'model':best,'config':asdict(c),'arm':arm,'step':best_step,'base_sha256':None if a.small else REF['checkpoints']['full_replay']})
    out=dict(arm=arm,sha256=file_hash(final),best_step=best_step,history=history,training_seconds=elapsed,training_memory=peak,stream=stream,parameters=sum(p.numel() for p in m.parameters()))
    for name,rows,prob in [('dev',dev,0.),('exam',exam,0.),('stress',exam,1.)]:
        result=assess(m,rows,d,arm,a.eval_batch,prob,a.seed+739); write_json(folder/(name+'.json'),result); out[name]={k:v for k,v in result.items() if k!='predictions'}
    normal=json.loads((folder/'exam.json').read_text())['predictions']; stress=json.loads((folder/'stress.json').read_text())['predictions']; out['stress_transitions']={f'{a}_to_{b}':sum(x['correct']==a and y['correct']==b for x,y in zip(normal,stress)) for a in (True,False) for b in (True,False)}
    write_json(done,out); del m,opt,best; clean(d); return out

def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__); p.add_argument('--run',type=Path,default=Path('runs/NEXUS-005R6')); p.add_argument('--checkpoints',type=Path,default=Path('runs')); p.add_argument('--device',choices=('auto','cpu','cuda'),default='auto'); p.add_argument('--small',action='store_true'); p.add_argument('--resume',action='store_true'); p.add_argument('--seed',type=int,default=62117); p.add_argument('--steps',type=int,default=1024); p.add_argument('--eval-every',type=int,default=128); p.add_argument('--batch',type=int,default=6); p.add_argument('--eval-batch',type=int,default=8); p.add_argument('--train-groups',type=int,default=512); p.add_argument('--groups',type=int,default=16); p.add_argument('--lr',type=float,default=.0003); p.add_argument('--audit-only',action='store_true'); a=p.parse_args(argv)
    if min(a.steps,a.eval_every,a.batch,a.eval_batch,a.train_groups,a.groups)<1 or a.batch<3 or a.lr<=0: p.error('invalid sizes')
    d=device_for(a.device); setup(a.seed,d); c=config(a.small)
    if a.audit_only:
        m=r3.HLR(c).to(d).eval(); rows=dataset(a.seed,'dev',1,set())[:4]; pub=list(map(public,rows)); l=r4.logits(m,pub,d); z,_=rollout(m,pub,d,'frozen_soft'); print('AUDIT',{'parameters':sum(p.numel() for p in m.parameters()),'one_hop_max_abs':float((l-z).detach().abs().max()),'argmax_equal':bool(torch.equal(l.argmax(-1),z.argmax(-1)))},flush=True); assert torch.allclose(l,z,atol=2e-5,rtol=2e-5); return
    if a.small: initial=cpu_state(r3.HLR(c))
    else:
        path=a.checkpoints/r5.PATHS['full_replay']; assert file_hash(path)==REF['checkpoints']['full_replay'],'checkpoint mismatch'; state=load(path); assert state['config']==asdict(c); initial=state['model']; del state
    ban=historical(); train=dataset(a.seed,'train',a.train_groups,ban,True); dev=dataset(a.seed+1,'dev',a.groups,ban); exam=dataset(a.seed+2,'exam',a.groups,ban)
    sets=[{r5.gh(q.edges) for q in rows} for rows in (train,dev,exam)]; assert all(not x&y for x,y in itertools.combinations(sets,2)) and all(not x&ban for x in sets)
    cfg={k:getattr(a,k) for k in ('seed','steps','eval_every','batch','eval_batch','train_groups','groups','lr','small')}; cfg.update(device=str(d),torch=str(torch.__version__),model=asdict(c),sources=sources(),base_sha256=None if a.small else REF['checkpoints']['full_replay'],historical_excluded=len(ban),datasets={k:digest([asdict(q) for q in rows]) for k,rows in [('train',train),('dev',dev),('exam',exam)]},counts={k:len(rows) for k,rows in [('train',train),('dev',dev),('exam',exam)]})
    root=a.run
    if a.resume:
        if json.loads((root/'manifest.json').read_text())!=cfg: raise ValueError('resume configuration differs')
    else: root.mkdir(parents=True,exist_ok=False); write_json(root/'manifest.json',cfg)
    results={arm:phase(root,arm,c,initial,d,a,train,dev,exam,digest(cfg)) for arm in ARMS}
    write_json(root/'summary.json',{'arms':results,'note':'Known hop count; soft token bottleneck, not unrestricted hidden-state reasoning. Stress replaces coarse read randomly per hop, not the intermediate answer. No autonomous recovery or inference-time symbolic traversal. Small is random smoke.'})
    report=root.parent/f'{root.name}_report_{time.strftime("%Y%m%d_%H%M%S")}_{time.time_ns()%1000000000:09d}.zip'
    with zipfile.ZipFile(report,'x',zipfile.ZIP_DEFLATED) as z:
        for f in sorted(root.rglob('*.json')): z.write(f,f.relative_to(root))
        for k in sources(): z.write(ROOT/k,'source/'+k)
    print('REPORT',report,flush=True)
if __name__=='__main__': main()
