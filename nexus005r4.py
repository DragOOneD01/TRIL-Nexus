"""NEXUS-005R4: reversible factor deletion, inverse association transfer.
Independent Deletion Tuning-inspired fixed-budget STE masks, not dense-weight deletion.
"""
import argparse, json, math, random, time, zipfile
from dataclasses import asdict, dataclass
from pathlib import Path
from types import MethodType
import torch
from torch import nn
from torch.nn import functional as F
import nexus005r3 as r3
import nexus005r3v as v
import nexus005r2 as r2
from nexus.growth.model import GrowthConfig, product
from nexus.factorized.model import hard_sign
from nexus.data import TOK
from nexus.config import digest
from nexus.checkpoint import file_hash, load, save, write_json
from nexus.learning import setup, device_for
from nexus003 import cpu_state, mem, reset_mem, clean
ROOT=Path(__file__).resolve().parent
ARMS=('base','random','full','delete','full_replay','delete_replay')

def sources():
    return {**v.sources(), **{k:file_hash(ROOT/k) for k in ('nexus005r4.py','nexus005r4_reference.json')}}

def historical_ban():
    ref=json.loads((ROOT/'nexus005r4_reference.json').read_text())['manifest']
    if ref['sources']!=v.sources(): raise ValueError('R3-V source mismatch')
    old=v.historical_ban(); out=set(old)
    standard=r3.assessments(ref['stress_seed'],'exam',ref['exam_groups'],old)
    stress=v.stress_rows(ref['stress_seed'],ref['stress_groups'],ref['sizes'],old|frozenset(map(v.graph_hash,standard)))
    for key,rows in [('standard',standard),('stress',stress)]:
        if digest([asdict(q) for q in rows])!=ref['datasets'][key]: raise ValueError('historical dataset mismatch')
        out.update(map(v.graph_hash,rows))
    for seed in ref['seeds']:
        dev=r3.assessments(seed,'dev',ref['dev_groups'],old)
        if digest([asdict(q) for q in dev])!=ref['datasets']['dev'][str(seed)]: raise ValueError('historical dev mismatch')
        out.update(map(v.graph_hash,dev))
        for offset,n in [(0,ref['steps']),(1000000,ref['refine_steps'])]:
            for i in range(1,n+1): out.update(map(v.graph_hash,r3.train_rows(seed,offset+i,old)))
    return frozenset(out)

@dataclass(frozen=True)
class Task:
    group:str
    edges:tuple
    query:str
    answer:str
    direction:str
    order:str

def graph(rng,split,n,ban):
    for _ in range(10000):
        nodes=rng.sample(r2.SYMBOLS,2*n); edges=tuple(zip(nodes[::2],nodes[1::2]))
        if r2.graph_ok(edges,split,ban): return edges
    raise RuntimeError('graph exhaustion')

def tasks(edges,group):
    return [Task(group,es,a if direction=='forward' else b,b if direction=='forward' else a,direction,order)
            for a,b in edges for direction in ('forward','inverse') for order,es in [('base',edges),('reverse',tuple(reversed(edges)))]]

def dataset(seed,split,groups,sizes,ban):
    rng=random.Random(seed); seen=set(ban); rows=[]
    for n in sizes:
        for g in range(groups):
            es=graph(rng,split,n,seen); seen.add(digest(repr(r2.graph_key(es)))); rows.extend(tasks(es,f'{split}_{n}_{g}'))
    return rows

def training_rows(seed,step,ban,replay):
    rng=random.Random(seed+step*10000019); es=graph(rng,'train',rng.choice((2,3,4)),ban); allrows=tasks(es,f'train_{step}')
    inv=[q for q in allrows if q.direction=='inverse']; fwd=[q for q in allrows if q.direction=='forward']
    # Same six inverse examples for every trained arm; slots 7-8 differ with replay.
    a=rng.choices(inv,k=8); b=rng.choices(fwd,k=2)
    return a[:6]+b if replay else a

def pack(rows,d):
    x,mask=r3.pack_inputs(rows,'hierarchical',d)
    # Only the query-role token changes; no answer or matching slot is supplied.
    for i,q in enumerate(rows):
        if q.direction=='inverse': x[i,-1,1]=ord('I')
    return x,mask

class Masks(nn.Module):
    """Keep raw base tensors intact. Score top-k means deletion; 1=keep, 0=delete.
    Separate per-factor budgets avoid global sorting. STE derivative is -tanh'.
    """
    def __init__(self,m,fraction,seed):
        super().__init__(); self.scores=nn.ParameterDict(); self.fixed=None; self.enabled=True; self.fraction=fraction; self.counts={}
        gen=torch.Generator().manual_seed(seed)
        for i,b in enumerate(m.blocks):
            p=b.ff[0].plastic
            keys=[]
            for name in ('left','right'):
                x=getattr(p,name); k=f'b{i}_{name}'; keys.append(k)
                self.scores[k]=nn.Parameter(torch.rand(x.shape,generator=gen)*.002-.001)
                self.counts[k]=max(1,int(x.numel()*fraction))
            def forward(p,x,keys=tuple(keys),bank=self):
                a,b=hard_sign(p.left),hard_sign(p.right)
                if bank.enabled: a=a*bank.keep(keys[0]); b=b*bank.keep(keys[1])
                return product(x,a,b,p.row,p.col,p.latent*p.base_scale)*p.gate
            p.forward=MethodType(forward,p)
    def indices(self,k):
        return self.scores[k].detach().flatten().topk(self.counts[k],sorted=False).indices
    def sparse(self):
        return {k:self.indices(k).sort().values.cpu().to(torch.int32) for k in self.scores}
    def keep(self,k):
        s=self.scores[k]; idx=self.indices(k) if self.fixed is None else self.fixed[k].to(s.device,dtype=torch.long)
        hard=torch.ones_like(s).flatten().scatter_(0,idx,0).reshape_as(s)
        if self.fixed is None and torch.is_grad_enabled() and s.requires_grad:
            soft=-s.tanh(); return hard+(soft-soft.detach())
        return hard
    def set_sparse(self,state):
        if set(state)!=set(self.scores): raise ValueError('mask keys mismatch')
        for k,x in state.items():
            if x.dtype not in (torch.int32,torch.int64) or x.ndim!=1 or x.numel()!=self.counts[k] or x.unique().numel()!=x.numel() or int(x.min())<0 or int(x.max())>=self.scores[k].numel(): raise ValueError('bad mask')
        self.fixed=state
    def storage(self):
        return dict(mask_scores=sum(p.numel() for p in self.parameters()),deleted=sum(self.counts.values()),sparse_index_bytes=4*sum(self.counts.values()),per_tensor=self.counts)

def create(c,initial,arm,cfg,d):
    m=r3.HLR(c).to(d); m.load_state_dict(initial); bank=None
    if arm not in ('full','full_replay'): m.requires_grad_(False)
    if arm=='random' or arm.startswith('delete'):
        bank=Masks(m,cfg['fraction'],cfg['seed']+989).to(d)
        if arm=='random': bank.set_sparse(bank.sparse()); bank.requires_grad_(False)
    return m,bank

def logits(m,rows,d,wrong=False):
    perturb=None
    if wrong:
        # Label-derived wrong slot for stress intervention ONLY, never clean input.
        perturb=torch.tensor([next(i for i,(a,b) in enumerate(q.edges) if (a if q.direction=='forward' else b)!=q.query) for q in rows],device=d)
    return m.forward_task(pack(rows,d),'hierarchical',perturb)[0]

@torch.no_grad()
def assess(m,rows,d,bs,wrong=False):
    m.eval(); pred=[]
    for i in range(0,len(rows),bs):
        chunk=rows[i:i+bs]; l=logits(m,chunk,d,wrong)
        if not torch.isfinite(l).all(): raise FloatingPointError('nonfinite logits')
        for q,p in zip(chunk,l.argmax(-1).cpu().tolist()): pred.append({**asdict(q),'prediction':p,'correct':p==ord(q.answer)})
    summary={}
    for direction in ('forward','inverse'):
        sub=[p for p in pred if p['direction']==direction]
        summary[direction]={'correct':sum(p['correct'] for p in sub),'total':len(sub),'by_size':{str(n):{'correct':sum(p['correct'] for p in sub if len(p['edges'])==n),'total':sum(len(p['edges'])==n for p in sub)} for n in sorted({len(p['edges']) for p in sub})}}
    return {'metrics':summary,'predictions':pred}

def transitions(a,b):
    out={}
    for x,y in zip(a['predictions'],b['predictions'],strict=True):
        assert all(x[k]==y[k] for k in ('group','edges','query','direction','order'))
        k=x['direction']; tab=out.setdefault(k,dict(wrong_to_right=0,right_to_wrong=0,right_to_right=0,wrong_to_wrong=0)); tab[('right' if x['correct'] else 'wrong')+'_to_'+('right' if y['correct'] else 'wrong')]+=1
    return out

def selection_key(metrics,base):
    inv=metrics['inverse']; fwd=metrics['forward']; eligible=fwd['correct']>=base['forward']['correct']-math.floor(.02*fwd['total'])
    return (int(eligible),inv['correct'],fwd['correct'])

def same_base(m,initial):
    return all(torch.equal(x.detach().cpu(),initial[k]) for k,x in m.state_dict().items())

@torch.no_grad()
def parity(m,bank,initial,rows,d):
    if not same_base(m,initial): raise AssertionError('frozen base changed')
    ref=r3.HLR(m.config).to(d); ref.load_state_dict(initial); ref.eval(); m.eval()
    bank.enabled=False
    try: a=logits(ref,rows,d); b=logits(m,rows,d)
    finally: bank.enabled=True
    if not torch.equal(a,b): raise AssertionError('disabled-mask logits differ')
    return float((a-b).abs().max())

def phase(root,arm,c,initial,cfg,d,dev,ban,base_dev,stop):
    folder=root/arm; folder.mkdir(exist_ok=True); final=folder/'selected.pt'; done=folder/'outcome.json'; resume=folder/'resume.pt'
    if done.exists():
        out=json.loads(done.read_text()); assert file_hash(final)==out['sha256']; return out
    setup(cfg['seed'],d,cfg['threads']); m,bank=create(c,initial,arm,cfg,d)
    initial_mask=bank.sparse() if bank is not None else None
    static=arm in ('base','random'); params=list(bank.parameters()) if bank is not None else list(m.parameters()); opt=None if static else torch.optim.AdamW(params,lr=cfg['mask_lr'] if bank else cfg['lr'],weight_decay=0. if bank else .01,foreach=False,fused=False)
    step=0; best=None; best_key=(-1,-1,-1); best_step=0; hist=[]; stream='0'*64; shared='0'*64; elapsed=0.; peak={}
    def snapshot(): return {'mask':bank.sparse()} if bank is not None else ({'model':cpu_state(m)} if arm!='base' else {})
    if resume.exists():
        cp=load(resume); assert cp['run_hash']==cfg['run_hash'] and cp['arm']==arm
        if bank is not None: bank.load_state_dict(cp['active'])
        else: m.load_state_dict(cp['active'])
        opt.load_state_dict(cp['optimizer']); step,best,best_key,best_step,hist,stream,shared,elapsed,peak=(cp[k] for k in ('step','best','best_key','best_step','hist','stream','shared','elapsed','peak')); del cp
    reset_mem(d); start=time.perf_counter(); losses=[]
    if step==0:
        a=assess(m,dev,d,cfg['eval_batch']); best=snapshot(); best_key=selection_key(a['metrics'],base_dev); hist.append({'step':0,'dev':a['metrics']})
    while not static and step<cfg['steps']:
        step+=1; rows=training_rows(cfg['seed'],step,ban,arm.endswith('replay')); stream=digest([stream,[asdict(q) for q in rows]]); shared=digest([shared,[asdict(q) for q in rows[:6]]])
        m.train(); opt.zero_grad(set_to_none=True); l=logits(m,rows,d); y=torch.tensor([ord(q.answer) for q in rows],device=d); loss=F.cross_entropy(l,y)
        if not torch.isfinite(loss): raise FloatingPointError('nonfinite loss')
        loss.backward(); torch.nn.utils.clip_grad_norm_(params,1.,error_if_nonfinite=True); opt.step(); losses.append(float(loss.detach()))
        if step%cfg['eval_every'] and step<cfg['steps']: continue
        opt.zero_grad(set_to_none=True); a=assess(m,dev,d,cfg['eval_batch']); key=selection_key(a['metrics'],base_dev)
        if key>best_key: best=snapshot(); best_key=key; best_step=step
        hist.append({'step':step,'loss':sum(losses)/len(losses),'dev':a['metrics']}); losses=[]
        for k,value in (mem(d) or {}).items():
            if k.startswith('peak'): peak[k]=max(peak.get(k,0),value)
        print(arm,step,a['metrics'],flush=True)
        save(resume,dict(run_hash=cfg['run_hash'],arm=arm,active=cpu_state(bank if bank is not None else m),optimizer=opt.state_dict(),step=step,best=best,best_key=best_key,best_step=best_step,hist=hist,stream=stream,shared=shared,elapsed=elapsed+time.perf_counter()-start,peak=peak))
        if stop is not None and step>=stop and step<cfg['steps']: return None
    if bank is not None:
        bank.set_sparse(best['mask']); difference=parity(m,bank,initial,dev[:8],d)
    else: difference=None
    overlap=None
    if bank is not None:
        overlap=sum(len(set(initial_mask[k].tolist()) & set(best['mask'][k].tolist())) for k in initial_mask)
    save(final,{**best,'base_sha256':cfg['base_sha256'],'config':asdict(c),'arm':arm})
    out=dict(sha256=file_hash(final),steps=step,selected_step=best_step,selected_key=best_key,history=hist,stream_hash=stream,shared_hash=shared,peak=peak,elapsed_seconds=elapsed+time.perf_counter()-start,mask=bank.storage() if bank else None,disabled_parity_max_abs=difference,base_unchanged=same_base(m,initial) if bank or arm=='base' else None,checkpoint_bytes=final.stat().st_size,initial_mask_overlap=overlap,retention_eligible=bool(best_key[0]),mask_changed_indices=None if overlap is None else sum(bank.counts.values())-overlap)
    write_json(done,out); return out

def audit(c,d,seed,threads):
    setup(seed,d,threads); initial=cpu_state(r3.HLR(c)); cfg={'seed':seed,'fraction':.005}; m,bank=create(c,initial,'delete',cfg,d); rows=training_rows(seed,1,frozenset(),True)
    l=logits(m,rows,d); F.cross_entropy(l,torch.tensor([ord(q.answer) for q in rows],device=d)).backward()
    assert all(p.grad is None for p in m.parameters()); assert all(p.grad is not None and torch.isfinite(p.grad).all() and p.grad.abs().sum()>0 for p in bank.parameters())
    assert parity(m,bank,initial,rows,d)==0; print('AUDIT PASS',m.parameter_count(),bank.storage(),flush=True)

def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__); p.add_argument('--run',type=Path,default=Path('runs/NEXUS-005R4')); p.add_argument('--reference',type=Path,default=Path('runs/NEXUS-005R3/refine_corrupt/selected.pt')); p.add_argument('--device',choices=('auto','cpu','cuda'),default='auto'); p.add_argument('--small',action='store_true'); p.add_argument('--audit-only',action='store_true'); p.add_argument('--resume',action='store_true'); p.add_argument('--seed',type=int,default=42); p.add_argument('--steps',type=int,default=1024); p.add_argument('--eval-every',type=int,default=128); p.add_argument('--eval-batch',type=int,default=16); p.add_argument('--dev-groups',type=int,default=12); p.add_argument('--exam-groups',type=int,default=24); p.add_argument('--threads',type=int,default=4); p.add_argument('--fraction',type=float,default=.005); p.add_argument('--lr',type=float,default=3e-4); p.add_argument('--mask-lr',type=float,default=.005); p.add_argument('--stop-after',type=int); a=p.parse_args(argv); root=a.run
    if a.resume:
        cfg=json.loads((root/'manifest.json').read_text()); d=device_for(cfg['device']); c=GrowthConfig(**cfg['model'])
        if cfg['sources']!=sources() or cfg['torch']!=str(torch.__version__) or cfg['gpu']!=(torch.cuda.get_device_name(d) if d.type=='cuda' else None) or digest({k:v for k,v in cfg.items() if k!='run_hash'})!=cfg['run_hash']: raise ValueError('resume mismatch')
    else:
        if min(a.steps,a.eval_every,a.eval_batch,a.dev_groups,a.exam_groups,a.threads)<1 or not 0<a.fraction<1 or not all(math.isfinite(x) and x>0 for x in (a.lr,a.mask_lr)): p.error('invalid settings')
        d=device_for(a.device); c=GrowthConfig(width=64 if a.small else 1024,heads=4 if a.small else 16,layers=8,context=128 if a.small else 1024,ff_mult=2 if a.small else 4,rank=8 if a.small else 128)
        if a.audit_only: audit(c,d,a.seed,a.threads); return
        cfg={k:getattr(a,k) for k in ('seed','steps','eval_every','eval_batch','dev_groups','exam_groups','threads','fraction','lr','mask_lr','small')}; cfg.update(model=asdict(c),device=str(d),torch=str(torch.__version__),gpu=torch.cuda.get_device_name(d) if d.type=='cuda' else None,sources=sources(),reference=None if a.small else str(a.reference.resolve()))
    setup(cfg['seed'],d,cfg['threads'])
    if cfg['small']:
        initial=cpu_state(r3.HLR(c)); sha='random-small-smoke-only'
    else:
        ref=json.loads((ROOT/'nexus005r4_reference.json').read_text()); sha=file_hash(cfg['reference']); cp=load(cfg['reference'])
        if sha!=ref['checkpoint_sha256'] or cp['config']!=asdict(c) or cp['arm']!='hierarchical': raise ValueError('reference mismatch: use original R3 refine_corrupt/selected.pt')
        initial=cp['model']; del cp
    ban=historical_ban(); dev=dataset(cfg['seed']+1000,'dev',cfg['dev_groups'],[2,3,4],ban); exam=dataset(cfg['seed']+2000,'exam',cfg['exam_groups'],[2,3,4,5,6,7,8],ban); hashes=dict(dev=digest([asdict(q) for q in dev]),exam=digest([asdict(q) for q in exam]),historical=digest(sorted(ban)))
    if a.resume:
        if cfg['base_sha256']!=sha or cfg['dataset']!=hashes: raise ValueError('base/dataset mismatch')
    else:
        cfg.update(base_sha256=sha,dataset=hashes,historical_graphs_excluded=len(ban)); cfg['run_hash']=digest(cfg); root.mkdir(parents=True,exist_ok=False); write_json(root/'manifest.json',cfg)
    m,_=create(c,initial,'base',cfg,d); base_dev=assess(m,dev,d,cfg['eval_batch'])['metrics']; del m; clean(d)
    outcomes={}
    for arm in ARMS:
        out=phase(root,arm,c,initial,cfg,d,dev,ban,base_dev,a.stop_after); clean(d)
        if out is None: print('PAUSED',flush=True); return
        outcomes[arm]=out
    # Exam only after selections lock. All arms evaluated with same rows/intervention.
    results={}; baseline={}
    for arm in ARMS:
        m,bank=create(c,initial,arm,cfg,d); cp=load(root/arm/'selected.pt')
        if bank is not None: bank.set_sparse(cp['mask'])
        elif arm!='base': m.load_state_dict(cp['model'])
        reset_mem(d); r={mode:assess(m,exam,d,cfg['eval_batch'],mode=='wrong') for mode in ('clean','wrong')}; write_json(root/arm/'exam.json',r)
        if arm=='base': baseline=r
        results[arm]={mode:{'metrics':x['metrics'],'vs_base':transitions(baseline[mode],x)} for mode,x in r.items()}; results[arm]['eval_peak']=mem(d); print('EXAM',arm,results[arm]['clean']['metrics'],flush=True); del m,bank; clean(d)
    write_json(root/'summary.json',dict(outcomes=outcomes,exams=results,baseline_dev=base_dev,matched_shared_stream=len({outcomes[x]['shared_hash'] for x in ARMS[2:]})==1,matched_no_replay=outcomes['full']['stream_hash']==outcomes['delete']['stream_hash'],matched_replay=outcomes['full_replay']['stream_hash']==outcomes['delete_replay']['stream_hash'],note='Single-seed pilot, inverse association with explicit role marker and segmented inputs; factor deletion not dense-weight deletion; no autonomous error detection. Small is untrained smoke only.'))
    report=root.parent/f'{root.name}_report_{time.strftime("%Y%m%d_%H%M%S")}_{time.time_ns()%1000000000:09d}.zip'
    with zipfile.ZipFile(report,'x',zipfile.ZIP_DEFLATED) as z:
        for f in sorted(root.rglob('*.json')): z.write(f,f.relative_to(root))
        for k in sources(): z.write(ROOT/k,'source/'+k)
    print('REPORT',report,flush=True)

if __name__=='__main__': main()
