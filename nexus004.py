"""NEXUS-004: shared-weight recurrent latent processing, independent from growth."""
import argparse, gc, json, os, random, time, zipfile
from dataclasses import asdict
from pathlib import Path
import torch
from torch import nn
from torch.nn import functional as F
from torch.utils.checkpoint import checkpoint
from nexus.growth.model import GrowthConfig, GrowthNexus
from nexus.curriculum import build, Example, SYMBOLS
from nexus.config import digest
from nexus.data import batch, TOK
from nexus.learning import setup, device_for
from nexus.inference import evaluate
from nexus.checkpoint import save, load, write_json, file_hash, capture_rng, restore_rng
from nexus003 import mem, reset_mem, clean

ROOT=Path(__file__).resolve().parent
DEPTHS=(1,2,4,8)

class RecurrentNexus(GrowthNexus):
    """One stack; recurrent state is continuous, no tokens or gold fed back."""
    def stack(self,h):
        for block in self.blocks:
            h=block(h)
        return h
    def passes(self,ids,depth,reset=False,activation_checkpoint=False):
        if depth not in DEPTHS: raise ValueError('unsupported depth')
        if ids.ndim!=2 or not 1<=ids.shape[1]<=self.config.context: raise ValueError('context')
        initial=self.token(ids)+self.position(torch.arange(ids.shape[1],device=ids.device))
        h=initial
        for i in range(1,depth+1):
            if i>1:
                h=initial if reset else .75*h+.25*initial
            h=checkpoint(self.stack,h,use_reentrant=False) if activation_checkpoint and torch.is_grad_enabled() else self.stack(h)
            if i in DEPTHS:
                yield i,F.linear(self.norm(h),self.token.weight)
    def forward(self,ids,depth=1,reset=False):
        return list(self.passes(ids,depth,reset))[-1][1]

class AtDepth(nn.Module):
    def __init__(self,m,depth,reset=False):
        super().__init__(); self.model=m; self.config=m.config; self.depth=depth; self.reset=reset
    def forward(self,x): return self.model(x,self.depth,self.reset)

def school(seed):
    sets=build(seed)
    result={'train':sets['train'][:],'dev':sets['dev_pairs']+sets['dev_form'], 'exam':sets['exam_pairs']+sets['exam_form']+sets['exam_both']}
    rng=random.Random(seed+404); seen=set()
    templates=('Links {edges}. Start {start}; follow {n} links:', 'Map [{edges}]. From {start}, move {n} times:', 'Edges: {edges}; walk {n} steps from {start}:', 'Starting at {start}, take {n} hops in {edges}. Result:', 'Trace {n} links from {start} using {edges}. End:')
    # Unique underlying graph (not merely unique prompt). Every graph has a chain
    # of 8 directed edges and a disconnected 2-edge chain; edge order shuffled.
    for split,count in [('train',300),('dev',24),('exam',36)]:
        for _ in range(count):
            while True:
                nodes=rng.sample(list(SYMBOLS),12)
                edges=list(zip(nodes[:8],nodes[1:9]))+list(zip(nodes[9:11],nodes[10:12]))
                sig=tuple(sorted(edges))
                if sig not in seen: seen.add(sig); break
            rng.shuffle(edges); es=' '.join(a+'>'+b for a,b in edges)
            for n in DEPTHS:
                t=rng.choice(templates[:3]) if split=='train' else templates[3 if split=='dev' else 4]
                result[split].append(Example(t.format(edges=es,start=nodes[0],n=n),nodes[n],f'chain_{n}',str(sig)))
    prompts=[r.prompt for rows in result.values() for r in rows]
    if len(prompts)!=len(set(prompts)): raise RuntimeError('prompt leakage')
    return result

def sample_rows(sets,rng,n):
    groups={k:[] for k in ('copy','position',*(f'chain_{d}' for d in DEPTHS))}
    # caller precomputes this table in run; kept standalone for tests
    for r in sets['train']: groups[r.family].append(r)
    return draw(groups,rng,n)

def draw(groups,rng,n):
    return [rng.choice(groups[rng.choice(('copy','position')) if i%2==0 else f'chain_{rng.choice(DEPTHS)}']) for i in range(n)]

def compare(a,b):
    aa=a['predictions']; bb=b['predictions']
    if [p['prompt'] for p in aa]!=[p['prompt'] for p in bb]: raise ValueError('unaligned cases')
    groups={'all':{'wrong_to_right':0,'right_to_wrong':0,'wrong_initial':0,'right_initial':0,'both_right':0,'both_wrong':0}}
    for x,y in zip(aa,bb):
        v='both_right' if x['correct'] and y['correct'] else 'right_to_wrong' if x['correct'] else 'wrong_to_right' if y['correct'] else 'both_wrong'
        for key in ('all',x['family']):
            g=groups.setdefault(key,{k:0 for k in groups['all']}); g[v]+=1; g['right_initial' if x['correct'] else 'wrong_initial']+=1
    return groups

def sources():
    paths=[ROOT/'nexus004.py',*sorted((ROOT/'nexus').rglob('*.py'))]
    paths += [p for p in (ROOT/'nexus003.py',ROOT/'nexus002.py',ROOT/'train.py',ROOT/'evaluate.py') if p.exists()]
    return {p.relative_to(ROOT).as_posix():file_hash(p) for p in paths}

def cpu_state(m): return {k:v.detach().cpu().clone() for k,v in m.state_dict().items()}

def sync(d):
    if d.type=='cuda': torch.cuda.synchronize(d)

def evaluate_depth(m,rows,d,bs,depth,reset=False):
    reset_mem(d); sync(d); start=time.perf_counter()
    r=evaluate(AtDepth(m,depth,reset),rows,d,batch_size=bs); sync(d)
    r['elapsed_seconds']=time.perf_counter()-start; r['memory']=mem(d); return r

def compact(r): return {k:v for k,v in r.items() if k!='predictions'}

def train_arm(root,arm,c,sets,cfg,d,initial,stop_after):
    folder=root/arm; folder.mkdir(exist_ok=True); final=folder/'selected.pt'; resume=folder/'resume.pt'; done=folder/'outcome.json'
    if done.exists():
        out=json.loads(done.read_text()); assert file_hash(final)==out['sha256']; return out
    setup(cfg['seed'],d,cfg['threads']); m=RecurrentNexus(c).to(d); m.load_state_dict(initial,strict=True)
    opt=torch.optim.AdamW(m.parameters(),lr=cfg['lr'],foreach=False,fused=False)
    rng=random.Random(cfg['seed']+707); step=0; history=[]; sweeps=0; examples=0; elapsed=0.; peak={}; losses=[]; targets=0
    groups={k:[r for r in sets['train'] if r.family==k] for k in ('copy','position',*(f'chain_{i}' for i in DEPTHS))}
    if resume.exists():
        cp=load(resume)
        if cp['run_hash']!=cfg['run_hash'] or cp['arm']!=arm: raise ValueError('wrong resume')
        m.load_state_dict(cp['model']); opt.load_state_dict(cp['optimizer']); restore_rng(cp['rng'],rng,d)
        step=cp['step']; history=cp['history']; sweeps=cp['sweeps']; examples=cp['examples']; elapsed=cp['elapsed']; peak=cp['peak']; targets=cp['targets']; del cp
    budget=cfg['steps'] if arm!='control_compute' else sum(DEPTHS[i%4] for i in range(cfg['steps']))
    start=time.perf_counter(); reset_mem(d)
    def gate(s):
        nonlocal losses
        mm=mem(d)
        if mm:
            for k,v in mm.items():
                if k.startswith('peak'): peak[k]=max(peak.get(k,0),v)
        # Dev only. Fixed final checkpoint, no best-of-depth selection.
        dev={str(k):evaluate_depth(m,sets['dev'],d,cfg['eval_batch'],k) for k in ((1,2,4,8) if arm=='recurrent' else (1,))}
        write_json(folder/f'dev_{s:06d}.json',dev)
        history.append({'step':s,'mean_loss':sum(losses)/len(losses) if losses else None,'dev':{k:compact(v) for k,v in dev.items()},'training_peak':dict(peak),'sweeps':sweeps})
        losses=[]; reset_mem(d)
        save(resume,{'run_hash':cfg['run_hash'],'arm':arm,'step':s,'model':cpu_state(m),'optimizer':opt.state_dict(),'rng':capture_rng(rng,d),'history':history,'sweeps':sweeps,'examples':examples,'targets':targets,'elapsed':elapsed+time.perf_counter()-start,'peak':peak})
        print(arm,s,'/',budget,{k:f"{v['correct']}/{v['total']}" for k,v in dev.items()},flush=True)
    if not resume.exists(): gate(0)
    for s in range(step+1,budget+1):
        depth=DEPTHS[(s-1)%4] if arm=='recurrent' else 1
        rows=draw(groups,rng,cfg['batch']); x,y=batch(rows,c.context,d)
        m.train(); opt.zero_grad(set_to_none=True)
        ls=[F.cross_entropy(logit.reshape(-1,c.vocab_size),y.reshape(-1),ignore_index=-100) for _,logit in m.passes(x,depth,activation_checkpoint=cfg['checkpoint'])]
        loss=torch.stack(ls).mean()
        if not torch.isfinite(loss): raise FloatingPointError('nonfinite loss')
        loss.backward(); torch.nn.utils.clip_grad_norm_(m.parameters(),1.,error_if_nonfinite=True); opt.step()
        losses.append(float(loss.detach())); sweeps+=depth; examples+=len(rows); targets+=int((y!=-100).sum())
        del ls,loss,x,y
        if s%cfg['eval_every']==0 or s==budget:
            gate(s)
            if stop_after is not None and s>=stop_after and s<budget: return None
    save(final,{'config':asdict(c),'model':cpu_state(m),'run_hash':cfg['run_hash'],'arm':arm})
    out={'sha256':file_hash(final),'updates':budget,'examples':examples,'target_tokens':targets,'stack_sweeps_training':sweeps,'elapsed_seconds_including_dev':elapsed+time.perf_counter()-start,'train_peak':peak,'storage':m.storage(),'history':history}
    write_json(done,out); resume.unlink(); return out

def audit(c,d,seed,threads):
    setup(seed,d,threads); m=RecurrentNexus(c).to(d); x=torch.randint(0,260,(1,12),device=d); x2=x.clone(); x2[:,8:]=(x2[:,8:]+1)%260
    base=GrowthNexus(c).to(d); base.load_state_dict(m.state_dict()); m.eval(); base.eval()
    with torch.no_grad():
        assert torch.equal(m(x,1),base(x)); assert torch.equal(m(x,1),m(x,8,True))
        assert torch.allclose(m(x,8)[:,:8],m(x2,8)[:,:8],atol=1e-5,rtol=1e-5)
        assert not torch.equal(m(x,1),m(x,8))
    del base; m.train(); before=m.parameter_count(); loss=m(x,8).square().mean(); loss.backward(); assert all(p.grad is not None and torch.isfinite(p.grad).all() for p in m.parameters()); assert before==m.parameter_count()
    print('AUDIT PASS',m.storage(),mem(d),flush=True)

def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__); p.add_argument('--run',type=Path,default=Path('runs/NEXUS-004')); p.add_argument('--device',choices=('auto','cuda','cpu'),default='auto'); p.add_argument('--small',action='store_true'); p.add_argument('--audit-only',action='store_true'); p.add_argument('--resume',action='store_true'); p.add_argument('--steps',type=int,default=1024); p.add_argument('--eval-every',type=int,default=256); p.add_argument('--batch',type=int,default=4); p.add_argument('--eval-batch',type=int,default=8); p.add_argument('--seed',type=int,default=42); p.add_argument('--threads',type=int,default=4); p.add_argument('--lr',type=float,default=3e-4); p.add_argument('--compute-control',action='store_true'); p.add_argument('--no-checkpoint',action='store_true'); p.add_argument('--stop-after',type=int)
    a=p.parse_args(argv); root=a.run
    if a.resume:
        cfg=json.loads((root/'manifest.json').read_text()); d=device_for(cfg['device']); c=GrowthConfig(**cfg['model']); sets=school(cfg['seed'])
        if cfg['sources']!=sources() or cfg['dataset']!=digest({k:[asdict(r) for r in v] for k,v in sets.items()}) or cfg['torch']!=str(torch.__version__) or cfg['gpu']!=(torch.cuda.get_device_name(d) if d.type=='cuda' else None): raise ValueError('resume source/data/environment mismatch')
    else:
        if min(a.steps,a.eval_every,a.batch,a.eval_batch,a.threads)<1 or a.lr<=0: p.error('invalid budget')
        d=device_for(a.device); c=GrowthConfig(width=64 if a.small else 1024,heads=4 if a.small else 16,layers=2 if a.small else 8,context=128 if a.small else 1024,ff_mult=2 if a.small else 4,rank=8 if a.small else 128)
        if a.audit_only: audit(c,d,a.seed,a.threads); return
        sets=school(a.seed); cfg={'schema':1,'model':asdict(c),'device':str(d),'torch':str(torch.__version__),'gpu':torch.cuda.get_device_name(d) if d.type=='cuda' else None,'seed':a.seed,'threads':a.threads,'lr':a.lr,'steps':a.steps,'eval_every':a.eval_every,'batch':a.batch,'eval_batch':a.eval_batch,'checkpoint':not a.no_checkpoint,'compute_control':a.compute_control,'sources':sources(),'dataset':digest({k:[asdict(r) for r in v] for k,v in sets.items()}),'counts':{k:len(v) for k,v in sets.items()}}
        cfg['run_hash']=digest(cfg); root.mkdir(parents=True,exist_ok=False); write_json(root/'manifest.json',cfg)
    setup(cfg['seed'],d,cfg['threads']); initial=cpu_state(RecurrentNexus(c)); arms=['control','recurrent']+(['control_compute'] if cfg['compute_control'] else [])
    outcomes={}; errors={}
    for arm in arms:
        try: out=train_arm(root,arm,c,sets,cfg,d,initial,a.stop_after)
        except torch.cuda.OutOfMemoryError as e:
            errors[arm]=str(e); write_json(root/'oom.json',errors); out=False
        clean(d)
        if out is None: print('PAUSED',flush=True); return
        if out is not False: outcomes[arm]=out
    # All arm selections locked before any exam; failed arms not compared as matched.
    exams={}; comparisons={}
    for arm,out in outcomes.items():
        try:
            m=RecurrentNexus(c).to(d); m.load_state_dict(load(root/arm/'selected.pt')['model']); m.eval()
            depth_results={str(k):evaluate_depth(m,sets['exam'],d,cfg['eval_batch'],k) for k in DEPTHS}
            if arm=='recurrent': depth_results['reset8']=evaluate_depth(m,sets['exam'],d,cfg['eval_batch'],8,True)
            write_json(root/arm/'exam.json',depth_results); exams[arm]={k:compact(v) for k,v in depth_results.items()}
            comparisons[arm]={f'1_to_{k}':compare(depth_results['1'],v) for k,v in depth_results.items() if k!='1'}
            for previous,current in ((2,4),(4,8)):
                comparisons[arm][f'{previous}_to_{current}']=compare(depth_results[str(previous)],depth_results[str(current)])
            del m
        except torch.cuda.OutOfMemoryError as e: errors[arm+'_exam']=str(e)
        clean(d)
    if 'control' in exams and 'recurrent' in exams:
        a0=json.loads((root/'control/exam.json').read_text()); b0=json.loads((root/'recurrent/exam.json').read_text()); comparisons['control_to_recurrent']={k:compare(a0['1'],v) for k,v in b0.items() if k!='reset8'}
    write_json(root/'summary.json',{'outcomes':outcomes,'exams':exams,'paired':comparisons,'errors':errors,'matched_updates_and_examples':all(k in outcomes for k in ('control','recurrent'))})
    report=root.parent/f'{root.name}_report_{time.strftime("%Y%m%d_%H%M%S")}_{time.time_ns()%1000000000:09d}.zip'
    with zipfile.ZipFile(report,'x',zipfile.ZIP_DEFLATED) as z:
        for f in sorted(root.rglob('*.json')): z.write(f,f.relative_to(root))
        for k in sources(): z.write(ROOT/k,'source/'+k)
    print('REPORT',report,flush=True)

if __name__=='__main__': main()
