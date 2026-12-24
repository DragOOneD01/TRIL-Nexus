"""NEXUS-005R5: multi-trajectory inference; no label-guided sampling."""
import argparse, itertools, json, random, time, zipfile
from collections import Counter, defaultdict
from dataclasses import asdict, dataclass
from pathlib import Path
import torch
from torch import nn
from torch.nn import functional as F
import nexus005r4 as r4
import nexus005r3 as r3
import nexus005r2 as r2
from nexus.growth.model import GrowthConfig
from nexus.checkpoint import file_hash, load, save, write_json
from nexus.config import digest
from nexus.learning import setup, device_for
from nexus003 import mem, reset_mem, clean, cpu_state
ROOT=Path(__file__).resolve().parent
SYMBOLS=tuple(r2.SYMBOLS); IDS=tuple(map(ord,SYMBOLS))
REF=json.loads((ROOT/'nexus005r5_reference.json').read_text())
PATHS={'seed42':'NEXUS-005R3/refine_corrupt/selected.pt','seed7':'NEXUS-005R3-V/seed_7/refine_corrupt/selected.pt','seed2027':'NEXUS-005R3-V/seed_2027/refine_corrupt/selected.pt',**{k:f'NEXUS-005R4/{k}/selected.pt' for k in ('full_replay','delete','delete_replay')}}
KS=(1,2,4,8)
def sources(): return {**r4.sources(),**{k:file_hash(ROOT/k) for k in ('nexus005r5.py','nexus005r5_reference.json')}}
def gh(es): return digest(repr(r2.graph_key(es)))
def historical():
    m=REF['manifest']; old=r4.historical_ban(); assert m['sources']==r4.sources()
    dev=r4.dataset(m['seed']+1000,'dev',m['dev_groups'],[2,3,4],old)
    exam=r4.dataset(m['seed']+2000,'exam',m['exam_groups'],list(range(2,9)),old)
    assert m['dataset']==dict(dev=digest([asdict(q) for q in dev]),exam=digest([asdict(q) for q in exam]),historical=digest(sorted(old)))
    ban=set(old); ban.update(gh(q.edges) for q in dev+exam)
    for i in range(1,m['steps']+1): ban.update(gh(q.edges) for q in r4.training_rows(m['seed'],i,old,True))
    return ban
@dataclass(frozen=True)
class Input:
    group:str
    edges:tuple
    query:str
    direction:str
    order:str
    domain:str

def public(q): return Input(q.group,q.edges,q.query,q.direction,q.order,'overlap' if len(set(itertools.chain.from_iterable(q.edges)))<2*len(q.edges) else 'disjoint')
def graph(rng,split,n,domain,ban):
    for _ in range(20000):
        if domain=='disjoint':
            x=rng.sample(SYMBOLS,2*n); es=tuple(zip(x[::2],x[1::2]))
        else:
            a=rng.sample(SYMBOLS,n); b=rng.sample(SYMBOLS,n); es=tuple(zip(a,b))
            if set(a).isdisjoint(b) or any(x==y for x,y in es): continue
        if r2.graph_ok(es,split,ban): return es
    raise RuntimeError('graph exhaustion')
def dataset(seed,split,groups,ban,train=False):
    rng=random.Random(seed); seen=set(ban); rows=[]
    specs=[('disjoint',n) for n in ((2,3,4) if train else (2,4,8))]+[('overlap',n) for n in ((3,4,6) if train else (4,8,12,16))]
    for domain,n in specs:
        for g in range(groups):
            es=graph(rng,split,n,domain,seen); seen.add(gh(es)); ts=r4.tasks(es,f'{split}_{domain}_{n}_{g}')
            rows.extend([rng.choice([q for q in ts if q.direction==direction]) for direction in ('forward','inverse')] if train else ts)
    return rows

def trajectory_plan(rows,seed,k,d):
    # Random slot order, then fresh continuous mixtures when hard slots are exhausted.
    # Use only visible query/context, not group identifier, split, or expected label.
    first=[]; second=[]; alpha=[]
    for q in rows:
        rng=random.Random(int(digest([seed,q.edges,q.query,q.direction])[:16],16)); slots=list(range(len(q.edges))); rng.shuffle(slots)
        a=[-1]; b=[-1]; w=[1.]
        for i in range(k-1):
            if i<len(slots): u=v=slots[i]; t=1.
            else: u,v=rng.sample(slots,2); t=rng.uniform(.15,.85)
            a.append(u); b.append(v); w.append(t)
        first.append(a); second.append(b); alpha.append(w)
    return torch.tensor(first,device=d),torch.tensor(second,device=d),torch.tensor(alpha,device=d)

@torch.no_grad()
def trajectory_logits(m,rows,d,seed,k=8,parallel=1):
    x,idx=r4.pack(rows,d); b,s,t=x.shape
    z=m.run_blocks(m.embed(x.reshape(b*s,t)),0,2)[:,-1].reshape(b,s,-1)
    edges,q=z[:,:-1],z[:,-1]; coarse,_=m.read(q,edges,idx)
    slots,other,mix=trajectory_plan(rows,seed,k,d); out=[]
    for start in range(0,k,parallel):
        sl=slots[:,start:start+parallel]; p=sl.shape[1]
        e=edges[:,None].expand(-1,p,-1,-1).reshape(b*p,s-1,-1); qq=q[:,None].expand(-1,p,-1).reshape(b*p,-1)
        mask=idx[:,None].expand(-1,p,-1).reshape(b*p,s-1)
        row=torch.arange(b,device=d)[:,None]; w=mix[:,start:start+p,None].to(edges.dtype)
        repl=edges[row,sl.clamp_min(0)]*w+edges[row,other[:,start:start+p].clamp_min(0)]*(1-w)
        cc=torch.where((sl>=0)[:,:,None],repl,coarse[:,None]).reshape(b*p,-1)
        refined=m.run_blocks(torch.stack((cc,qq),1),2,4)[:,-1]
        fine,_=m.read(refined,e,mask); h=m.run_blocks(torch.stack((fine,refined),1),4,8)[:,-1]
        out.append(F.linear(m.norm(h),m.token.weight).reshape(b,p,-1))
    logits=torch.cat(out,1)
    if not torch.isfinite(logits).all(): raise FloatingPointError('nonfinite logits')
    return logits

class Verifier(nn.Module):
    """Independent learned candidate scorer; no symbolic matching."""
    def __init__(self):
        super().__init__(); self.emb=nn.Embedding(260,32); self.role=nn.Embedding(2,8)
        self.net=nn.Sequential(nn.Linear(136,96),nn.GELU(),nn.Linear(96,64),nn.GELU(),nn.Linear(64,1))
    def forward(self,es,mask,q,role,candidates):
        b,n,_=es.shape; k=candidates.shape[1]
        e=self.emb(es).reshape(b,1,n,64).expand(-1,k,-1,-1)
        qq=self.emb(q)[:,None,None].expand(-1,k,n,-1); rr=self.role(role)[:,None,None].expand(-1,k,n,-1)
        cc=self.emb(candidates)[:,:,None].expand(-1,-1,n,-1)
        return self.net(torch.cat((e,qq,cc,rr),-1)).squeeze(-1).masked_fill(~mask[:,None],-1e9).amax(-1)
def verifier_inputs(rows,d):
    n=max(len(q.edges) for q in rows); es=[]; mask=[]
    for q in rows:
        es.append([[ord(a),ord(b)] for a,b in q.edges]+[[0,0]]*(n-len(q.edges))); mask.append([True]*len(q.edges)+[False]*(n-len(q.edges)))
    return (torch.tensor(es,device=d),torch.tensor(mask,device=d),torch.tensor([ord(q.query) for q in rows],device=d),torch.tensor([q.direction=='inverse' for q in rows],device=d,dtype=torch.long))
def fit_verifier(train,d,seed,steps):
    setup(seed,d); m=Verifier().to(d); opt=torch.optim.AdamW(m.parameters(),lr=.002); rng=random.Random(seed+1); history=[]
    for i in range(steps):
        rows=rng.choices(train,k=64); inp=verifier_inputs(list(map(public,rows)),d); cand=[]; targets=[]
        for q in rows:
            # Include hard negatives from all other graph nodes as well as random symbols.
            y=ord(q.answer); hard=list(dict.fromkeys(ord(x) for e in q.edges for x in e if ord(x)!=y)); neg=rng.sample(hard,min(2,len(hard))); neg+=rng.sample([x for x in range(260) if x!=y and x not in neg],3-len(neg)); cs=[y]+neg; rng.shuffle(cs); cand.append(cs); targets.append(cs.index(y))
        scores=m(*inp,torch.tensor(cand,device=d)); loss=F.cross_entropy(scores,torch.tensor(targets,device=d)); opt.zero_grad(set_to_none=True); loss.backward(); opt.step()
        if (i+1)%64==0 or i+1==steps: history.append({'step':i+1,'loss':float(loss.detach())}); print('VERIFIER',history[-1],flush=True)
    return m.eval(),history
def model_for(name,c,initial,d,paths,small):
    if small:
        setup(42 if name not in ('seed7','seed2027') else int(name[4:]),d); init=cpu_state(r3.HLR(c)); cp=None
    else: cp=load(paths[name]); init=initial if name.startswith('delete') else cp['model']
    arm=name if name.startswith('delete') else 'base'; m,bank=r4.create(c,init,arm,{'fraction':REF['manifest']['fraction'],'seed':42},d)
    if bank:
        bank.set_sparse(bank.sparse() if small else cp['mask']); bank.requires_grad_(False)
    return m.eval(),bank
@torch.no_grad()
def predict(m,rows,d,bs,seed,k,parallel):
    out=[]; reset_mem(d); start=time.perf_counter()
    for i in range(0,len(rows),bs):
        chunk=rows[i:i+bs]; logits=trajectory_logits(m,chunk,d,seed,k,parallel); probs=logits.softmax(-1); val,idx=probs.max(-1); top=probs[:,0].topk(8,dim=-1).indices
        for a,b,c in zip(idx.cpu().tolist(),val.cpu().tolist(),top.cpu().tolist()): out.append({'ids':a,'confidence':b,'top8':c})
    stats=mem(d); return out,{'seconds':time.perf_counter()-start,'memory':stats,'rows':len(rows),'trajectories':k,'parallel':parallel}
@torch.no_grad()
def verify_subset(m,rows,candidates,d,bs):
    out=[]; reset_mem(d); start=time.perf_counter()
    for i in range(0,len(rows),bs):
        chunk=rows[i:i+bs]; cs=candidates[i:i+bs]; n=max(map(len,cs)); padded=[x+[x[0]]*(n-len(x)) for x in cs]
        scores=m(*verifier_inputs(chunk,d),torch.tensor(padded,device=d)).cpu().tolist()
        for x,y in zip(cs,scores):
            row=[None]*260
            for a,b in zip(x,y): row[a]=b
            out.append(row)
    return out,{'seconds':time.perf_counter()-start,'memory':mem(d),'candidates':sum(map(len,candidates))}

def choose(ids,conf,scores,method):
    if method=='first': return ids[0]
    if method=='verify': return max(dict.fromkeys(ids),key=lambda x:scores[x])
    if method=='confidence': return ids[max(range(len(ids)),key=lambda i:conf[i])]
    votes=defaultdict(float)
    for x,p in zip(ids,conf): votes[x]+=1 if method=='majority' else p
    return max(votes,key=votes.get)
def pools(pred,i):
    p=pred['full_replay'][i]; yield 'full_single_top8',p['top8'],[0.]*8
    yield 'full_trajectories',p['ids'],p['confidence']
    for name,keys in [('seed_ensemble',('seed42','seed7','seed2027')),('mask_ensemble',('delete','delete_replay'))]:
        yield name,[pred[x][i]['ids'][0] for x in keys],[pred[x][i]['confidence'][0] for x in keys]
def summarize(rows,pred,vs,dev_best=None,exhaustive=None):
    cells=defaultdict(lambda:defaultdict(int)); individual=defaultdict(lambda:defaultdict(int)); detail=[]
    def subsets(q): return ('all',q.direction,q.domain,q.domain+'/'+q.direction,q.domain+'/'+str(len(q.edges))+'/'+q.direction)
    for i,q in enumerate(rows):
        y=ord(q.answer); scores=vs[i]; rec={'task':asdict(q),'pools':{},'single':{},'verifier_all':max(IDS,key=lambda x:(exhaustive if exhaustive is not None else vs)[i][x])}
        subs=subsets(public(q))
        for name,p in pred.items(): rec['single'][name]=p[i]['ids'][0]
        for sub in subs:
            for name,p in rec['single'].items(): individual[sub][name]+=int(p==y)
            individual[sub]['verifier_all']+=int(rec['verifier_all']==y); individual[sub]['total']+=1
        for name,ids,conf in pools(pred,i):
            if name=='seed_ensemble' and q.direction!='forward': continue
            for k in sorted(set([x for x in KS if x<=len(ids)]+[len(ids)])):
                a,b=ids[:k],conf[:k]; key=f'{name}@{k}'; methods=('first','verify') if name=='full_single_top8' else ('first','majority','weighted','confidence','verify')
                choices={m:choose(a,b,scores,m) for m in methods}; rec['pools'][key]={'candidates':a,'selected':choices}
                for sub in subs:
                    tab=cells[sub+'|'+key]; tab['total']+=1; tab['oracle']+=int(y in a); tab['distinct_sum']+=len(set(a)); tab['disagreement']+=int(len(set(a))>1)
                    for m,x in choices.items():
                        tab[m]+=int(x==y); tab[m+'_repair']+=int(a[0]!=y and x==y); tab[m+'_damage']+=int(a[0]==y and x!=y)
                    if dev_best is not None:
                        best=dev_best.get(q.direction+'|'+key)
                        if best is not None: tab['dev_best_single']+=int(a[best]==y)
        detail.append(rec)
    return {'metrics':dict(cells),'individual':dict(individual),'predictions':detail}
def graph_bootstrap(predictions,seed,replicates=2000):
    # Graph-level paired resampling: two orders and many queries per graph are correlated.
    groups=defaultdict(list)
    for row in predictions:
        q=row['task']
        if '_overlap_' not in q['group']: continue
        y=ord(q['answer']); p=row['pools']; a=p['full_trajectories@8']['selected']['verify']
        b=p['full_trajectories@1']['selected']['first']; c=p['full_single_top8@8']['selected']['verify']
        groups[q['group']].append((int(a==y)-int(b==y),int(a==y)-int(c==y)))
    blocks=[(sum(a for a,b in v),sum(b for a,b in v),len(v)) for v in groups.values()]; rng=random.Random(seed)
    if not blocks: return {}
    distributions=[[],[]]
    for _ in range(replicates):
        sampled=rng.choices(blocks,k=len(blocks)); total=sum(x[2] for x in sampled)
        for i in range(2): distributions[i].append(sum(x[i] for x in sampled)/total)
    return {name:{'delta':sum(x[i] for x in blocks)/sum(x[2] for x in blocks),'ci95':[sorted(distributions[i])[int(.025*replicates)],sorted(distributions[i])[int(.975*replicates)]],'graphs':len(blocks)} for i,name in enumerate(('vs_single','vs_single_top8'))}

def best_on_dev(dev):
    counts=defaultdict(Counter)
    for row in dev['predictions']:
        q=row['task']; y=ord(q['answer'])
        for key,p in row['pools'].items():
            for i,x in enumerate(p['candidates']): counts[q['direction']+'|'+key][i]+=int(x==y)
    return {k:max(v,key=v.get) for k,v in counts.items()}

def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__); p.add_argument('--run',type=Path,default=Path('runs/NEXUS-005R5')); p.add_argument('--checkpoints',type=Path,default=Path('runs')); p.add_argument('--device',choices=('auto','cuda','cpu'),default='auto'); p.add_argument('--small',action='store_true'); p.add_argument('--resume',action='store_true'); p.add_argument('--seed',type=int,default=80147); p.add_argument('--groups',type=int,default=10); p.add_argument('--train-groups',type=int,default=400); p.add_argument('--verifier-steps',type=int,default=768); p.add_argument('--batch',type=int,default=8); p.add_argument('--parallel',type=int,choices=(1,2,4,8),default=2); a=p.parse_args(argv); root=a.run; d=device_for(a.device); setup(a.seed,d)
    if min(a.groups,a.train_groups,a.verifier_steps,a.batch)<1: p.error('positive sizes required')
    c=GrowthConfig(width=64 if a.small else 1024,heads=4 if a.small else 16,layers=8,context=128 if a.small else 1024,ff_mult=2 if a.small else 4,rank=8 if a.small else 128)
    paths={k:a.checkpoints/v for k,v in PATHS.items()}; initial=None
    if not a.small:
        for k,path in paths.items():
            if not path.is_file() or file_hash(path)!=REF['checkpoints'][k]: raise ValueError(f'Checkpoint missing or SHA256 mismatch: {path}')
            cp=load(path)
            if cp['config']!=asdict(c): raise ValueError(f'Config mismatch: {path}')
            if k.startswith('delete') and cp['base_sha256']!=REF['checkpoints']['seed42']: raise ValueError('mask base mismatch')
            if k=='seed42': initial=cp['model']
            del cp
    ban=historical(); train=dataset(a.seed,'train',a.train_groups,ban,True); dev=dataset(a.seed+1,'dev',a.groups,ban); exam=dataset(a.seed+2,'exam',a.groups,ban)
    sets=[{gh(q.edges) for q in rows} for rows in (train,dev,exam)]; assert all(not x&y for x,y in itertools.combinations(sets,2)) and all(not x&ban for x in sets)
    cfg={k:getattr(a,k) for k in ('seed','groups','train_groups','verifier_steps','batch','parallel','small')}; cfg.update(device=str(d),torch=str(torch.__version__),gpu=torch.cuda.get_device_name(d) if d.type=='cuda' else None,model=asdict(c),sources=sources(),checkpoints=None if a.small else REF['checkpoints'],datasets={k:digest([asdict(q) for q in rows]) for k,rows in [('train',train),('dev',dev),('exam',exam)]},historical_excluded=len(ban))
    if a.resume:
        if json.loads((root/'manifest.json').read_text())!=cfg: raise ValueError('resume configuration differs; repeat original flags')
    else: root.mkdir(parents=True,exist_ok=False); write_json(root/'manifest.json',cfg)
    vp=root/'verifier.pt'
    if vp.exists(): ver=Verifier().to(d); cp=load(vp); ver.load_state_dict(cp['model']); history=cp['history']; ver.eval()
    else:
        ver,history=fit_verifier(train,d,a.seed,a.verifier_steps); save(vp,{'model':cpu_state(ver),'history':history})
    pub={k:list(map(public,rows)) for k,rows in [('dev',dev),('exam',exam)]}; stages={}; timings={}
    for name in PATHS:
        cache=root/(name+'.json')
        if cache.exists(): obj=json.loads(cache.read_text())
        else:
            m,bank=model_for(name,c,initial,d,paths,a.small); obj={'pred':{},'timing':{}}
            for split,rows in pub.items():
                clean(d); obj['pred'][split],obj['timing'][split]=predict(m,rows,d,a.batch,a.seed,8 if name=='full_replay' else 1,a.parallel if name=='full_replay' else 1)
            if name=='full_replay':
                sample=random.Random(a.seed+99).sample(pub['exam'],min(128,len(exam))); baseline=r4.logits(m,sample[:a.batch],d); same=trajectory_logits(m,sample[:a.batch],d,a.seed,1,1)[:,0]
                obj['parity']={'clean_max_abs':float((baseline-same).abs().max()),'clean_argmax_equal':bool(torch.equal(baseline.argmax(-1),same.argmax(-1)))}
                bench={}; serial=None
                for parallel in (1,2,4,8):
                    clean(d); trajectory_logits(m,sample[:a.batch],d,a.seed,8,parallel); pred,stats=predict(m,sample,d,a.batch,a.seed,8,parallel); bench[str(parallel)]=stats
                    if serial is None: serial=pred
                    else: stats['same_argmax_count']=sum(x==y for p1,p2 in zip(serial,pred) for x,y in zip(p1['ids'],p2['ids'])); stats['total_argmax']=len(sample)*8
                clean(d); _,bench['single']=predict(m,sample,d,a.batch,a.seed,1,1)
                obj['parallel_benchmark']=bench
            del m,bank; clean(d); write_json(cache,obj)
        stages[name]=obj['pred']; timings[name]=obj['timing']; print('CANDIDATES',name,flush=True)
    results={}; best=None; verifier_timing={}
    for split,rows in [('dev',dev),('exam',exam)]:
        pred={k:v[split] for k,v in stages.items()}
        candidates=[list(dict.fromkeys(x for _,ids,_ in pools(pred,i) for x in ids)) for i in range(len(rows))]
        vs,vt=verify_subset(ver,pub[split],candidates,d,a.batch)
        # Exhaustive independent verifier control over the known 16-symbol vocabulary.
        exhaustive,et=verify_subset(ver,pub[split],[list(IDS)]*len(rows),d,a.batch)
        verifier_timing[split]={'candidate_union':vt,'verifier_all_16':et}
        out=summarize(rows,pred,vs,best,exhaustive); write_json(root/(split+'.json'),out)
        if split=='dev': best=best_on_dev(out)
        results[split]={k:v for k,v in out.items() if k!='predictions'}
    summary={'results':results,'primary_overlap_bootstrap':graph_bootstrap(out['predictions'],a.seed),'dev_best_index':best,'timings':timings,'verifier_timing':verifier_timing,'verifier_parameters':sum(p.numel() for p in ver.parameters()),'verifier_history':history,'full_replay_diagnostics':{k:v for k,v in json.loads((root/'full_replay.json').read_text()).items() if k not in ('pred','timing')},'note':'Oracle is diagnostic only. Seed ensemble forward only. Coarse alternatives are correlated, not independent; top8 control costs one forward. Verifier-all can solve independently. Overlap is distribution shift, not multihop. Small is random smoke.'}; write_json(root/'summary.json',summary)
    report=root.parent/f'{root.name}_report_{time.strftime("%Y%m%d_%H%M%S")}_{time.time_ns()%1000000000:09d}.zip'
    with zipfile.ZipFile(report,'x',zipfile.ZIP_DEFLATED) as z:
        for f in sorted(root.glob('*.json')): z.write(f,f.name)
        for k in sources(): z.write(ROOT/k,'source/'+k)
    print('REPORT',report,flush=True)

if __name__=='__main__': main()
