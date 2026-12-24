"""NEXUS-005R3-V: independent seeds, graph-size generalization and causal read ablations.
Uses the unmodified R3 training loop. No target features in clean inference.
Wrong-slot intervention uses the target ONLY to choose a deliberately wrong slot.
"""
import argparse
from dataclasses import asdict
import json
from pathlib import Path
import random
import time
import zipfile

import torch
from torch.nn import functional as F

import nexus005r3 as r3
import nexus005r2 as r2
from nexus.growth.model import GrowthConfig
from nexus.config import digest
from nexus.checkpoint import file_hash, load, write_json
from nexus.learning import setup, device_for
from nexus003 import cpu_state, clean, mem, reset_mem

ROOT=Path(__file__).resolve().parent
REFERENCE=ROOT/'nexus005r3v_reference.json'
MODES=('clean','wrong','coarse_zero','fine_uniform','uniform_both')


def sources():
    return {**r3.sources(), **{k:file_hash(ROOT/k) for k in ('nexus005r3v.py','nexus005r3v_reference.json')}}


def graph_hash(q):
    return digest(repr(r2.graph_key(q.edges)))


def historical_ban():
    """Reconstruct all original R3 train/dev/exam and verify the source and dataset.
    Also exclude earlier recorded R2/R3 graph hashes (not every historical train graph).
    """
    ref=json.loads(REFERENCE.read_text())['manifest']; seed=ref['seed']; old=r3.banned()
    if ref['sources']!=r3.sources(): raise ValueError('Original R3 sources differ from report')
    result=set(old)
    for split,key in [('dev','dev_groups'),('exam','exam_groups')]:
        rows=r3.assessments(seed,split,ref[key],old)
        if digest([asdict(q) for q in rows])!=ref['dataset'][split]: raise ValueError('Original dataset mismatch')
        result.update(map(graph_hash,rows))
    for offset,count in [(0,ref['steps']),(1000000,ref['refine_steps'])]:
        for step in range(1,count+1):
            result.update(map(graph_hash,r3.train_rows(seed,offset+step,old)))
    return frozenset(result)


def stress_rows(seed,groups,sizes,ban):
    """Disjoint directed pairs. Every source queried in both orders. No learning here.
    Sizes 5–8 are larger than the maximum four slots seen in R3 training.
    """
    rng=random.Random(seed); seen=set(ban); rows=[]
    for n in sizes:
        for g in range(groups):
            for _ in range(10000):
                ns=rng.sample(r2.SYMBOLS,2*n)
                es=tuple(zip(ns[::2],ns[1::2])); key=digest(repr(r2.graph_key(es)))
                if key not in seen and r2.graph_ok(es,'exam',ban): break
            else: raise RuntimeError('stress graph exhaustion')
            seen.add(key)
            group=f'size{n}_{g:04d}'; perm=tuple(reversed(es))
            for a,b in es:
                for name,edges in [('base',es),('reverse',perm)]:
                    body=' '.join(x+'>'+y for x,y in edges)
                    rows.append(r2.Query(group,name,a,edges,body+' | '+a+':',b))
    return rows


def wrong_slots(rows,seed,device):
    rng=random.Random(seed)
    return torch.tensor([rng.choice([i for i,(a,_) in enumerate(q.edges) if a!=q.query]) for q in rows],device=device)


def forward(m,inputs,mode,inject=None):
    # Clean matches R3 verbatim; custom interventions only alter the indicated read.
    if mode=='clean': return m.forward_task(inputs,'hierarchical')
    if mode=='wrong': return m.forward_task(inputs,'hierarchical',inject)
    if mode=='uniform_both': return m.forward_task(inputs,'hierarchical',uniform=True)
    x,mask=inputs; b,s,t=x.shape
    z=m.run_blocks(m.embed(x.reshape(b*s,t)),0,2)[:,-1].reshape(b,s,-1)
    edges,q=z[:,:-1],z[:,-1]
    coarse,w1=m.read(q,edges,mask)
    if mode=='coarse_zero': coarse=torch.zeros_like(coarse)
    elif mode!='fine_uniform': raise ValueError(mode)
    refined=m.run_blocks(torch.stack((coarse,q),1),2,4)[:,-1]
    fine,w2=m.read(refined,edges,mask,uniform=mode=='fine_uniform')
    h=m.run_blocks(torch.stack((fine,refined),1),4,8)[:,-1]
    return F.linear(m.norm(h),m.token.weight),(w1,w2)


def counts(v): return {'correct':sum(bool(x) for x in v),'total':len(v)}


def summarize(pred):
    by={}; grouped={}; paired={}
    for p in pred:
        by.setdefault(str(len(p['edges'])),[]).append(p)
        grouped.setdefault(p['group'],[]).append(p)
        paired.setdefault((p['group'],p['query']),[]).append(p)
    out=counts([p['correct'] for p in pred]); out['by_size']={}
    for n,ps in by.items():
        gs=[g for g in grouped.values() if len(g[0]['edges'])==int(n)]
        pairs=[g for g in paired.values() if len(g[0]['edges'])==int(n)]
        assert all(len(g)==2 for g in pairs)
        out['by_size'][n]={**counts([p['correct'] for p in ps]),'all_queries_both_orders':counts([all(p['correct'] for p in g) for g in gs]),'permutation_pair_correct':counts([all(p['correct'] for p in g) for g in pairs]),'random_expected_correct':sum(1/len(p['edges']) for p in ps)}
        if 'fine_correct' in ps[0]: out['by_size'][n]['fine_alignment']=counts([p['fine_correct'] for p in ps])
    return out


@torch.no_grad()
def stress_eval(m,rows,arm,mode,d,bs,seed):
    m.eval(); out=[]
    # Select injection on the entire immutable test list, independent of eval batching.
    inject=wrong_slots(rows,seed,d) if mode=='wrong' else None
    for i in range(0,len(rows),bs):
        chunk=rows[i:i+bs]; inputs=r3.pack_inputs(chunk,arm,d)
        slots=inject[i:i+bs] if inject is not None else None
        if arm=='hierarchical': logits,w=forward(m,inputs,mode,slots)
        else:
            if mode!='clean': raise ValueError('non-HLR intervention')
            logits,w=m.forward_task(inputs,arm)
        if not torch.isfinite(logits).all(): raise FloatingPointError('Nonfinite logits')
        ids=logits.argmax(-1).cpu().tolist(); ws=[a.cpu().tolist() for a in w] if w is not None else None
        for j,(q,k) in enumerate(zip(chunk,ids)):
            p={**asdict(q),'token_id':k,'prediction':chr(k) if k<256 else None,'correct':k==ord(q.answer)}
            if ws is not None:
                weights=[a[j][:len(q.edges)] for a in ws]; p['attention']=weights
                target=next(t for t,(a,b) in enumerate(q.edges) if a==q.query)
                p['coarse_correct']=max(range(len(q.edges)),key=weights[0].__getitem__)==target
                p['fine_correct']=max(range(len(q.edges)),key=weights[1].__getitem__)==target
                if slots is not None: p['injected_slot']=int(slots[j]); assert p['injected_slot']!=target
            out.append(p)
    return {**summarize(out),'predictions':out}


def transitions(clean_rows,changed_rows):
    assert len(clean_rows)==len(changed_rows)
    out={}
    for a,b in zip(clean_rows,changed_rows):
        assert (a['group'],a['category'],a['query'],a['edges'])==(b['group'],b['category'],b['query'],b['edges'])
        n=str(len(a['edges'])); v=out.setdefault(n,dict(wrong_to_right=0,right_to_wrong=0,right_to_right=0,wrong_to_wrong=0))
        v[('right' if a['correct'] else 'wrong')+'_to_'+('right' if b['correct'] else 'wrong')]+=1
    return out


def evaluate_model(cp,folder,arm,c,d,cfg,standard,stress):
    folder.mkdir(parents=True,exist_ok=True); path=folder/'evaluation.json'; sha=file_hash(cp)
    if path.exists():
        old=json.loads(path.read_text()); assert old['checkpoint_sha256']==sha and old['run_hash']==cfg['run_hash']; return old
    data=load(cp); assert data['config']==asdict(c) and data['arm']==arm
    m=r3.HLR(c).to(d); m.load_state_dict(data['model']); del data
    reset_mem(d); start=time.perf_counter()
    try:
        st=r3.assess(m,standard,arm,d,cfg['eval_batch']); write_json(folder/'standard.json',st)
        modes=MODES if arm=='hierarchical' else ('clean',); results={}; clean_rows=None
        for mode in modes:
            s=stress_eval(m,stress,arm,mode,d,cfg['eval_batch'],cfg['stress_seed']+17)
            if mode=='clean': clean_rows=s['predictions']
            else: s['vs_clean_by_size']=transitions(clean_rows,s['predictions'])
            write_json(folder/f'stress_{mode}.json',s); results[mode]=r3.compact(s)
            print(folder,mode,s['correct'],s['total'],flush=True)
        out=dict(checkpoint_sha256=sha,run_hash=cfg['run_hash'],standard=r3.compact(st),stress=results,elapsed_seconds=time.perf_counter()-start,peak=mem(d))
        write_json(path,out); return out
    finally: del m; clean(d)


def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--run',type=Path,default=Path('runs/NEXUS-005R3-V')); p.add_argument('--device',choices=('auto','cuda','cpu'),default='auto'); p.add_argument('--small',action='store_true'); p.add_argument('--resume',action='store_true'); p.add_argument('--audit-only',action='store_true'); p.add_argument('--reference-run',type=Path,default=Path('runs/NEXUS-005R3')); p.add_argument('--no-reference',action='store_true'); p.add_argument('--reference-only',action='store_true'); p.add_argument('--hlr-only',action='store_true'); p.add_argument('--seeds',type=int,nargs='+',default=[7,2027]); p.add_argument('--steps',type=int,default=1024); p.add_argument('--refine-steps',type=int,default=256); p.add_argument('--eval-every',type=int,default=128); p.add_argument('--eval-batch',type=int,default=16); p.add_argument('--dev-groups',type=int,default=32); p.add_argument('--exam-groups',type=int,default=64); p.add_argument('--stress-groups',type=int,default=12); p.add_argument('--stress-seed',type=int,default=502713); p.add_argument('--sizes',nargs='+',type=int,default=list(range(2,9))); p.add_argument('--threads',type=int,default=4); p.add_argument('--lr',type=float,default=3e-4); p.add_argument('--stop-after',type=int)
    a=p.parse_args(argv); root=a.run; ban=historical_ban(); ref=json.loads(REFERENCE.read_text()); manifest=root/'manifest.json'
    if a.resume:
        cfg=json.loads(manifest.read_text()); d=device_for(cfg['device']); c=GrowthConfig(**cfg['model'])
        if cfg['sources']!=sources() or cfg['torch']!=str(torch.__version__) or cfg['gpu']!=(torch.cuda.get_device_name(d) if d.type=='cuda' else None) or digest({k:v for k,v in cfg.items() if k!='run_hash'})!=cfg['run_hash']: raise ValueError('Resume mismatch')
    else:
        if min(a.steps,a.eval_every,a.eval_batch,a.dev_groups,a.exam_groups,a.stress_groups,a.threads)<1 or a.refine_steps<0 or a.lr<=0 or len(set(a.seeds))!=len(a.seeds) or 42 in a.seeds or any(n<2 or n>8 for n in a.sizes) or len(set(a.sizes))!=len(a.sizes): p.error('invalid configuration')
        if a.reference_only and (a.no_reference or a.small): p.error('reference-only needs the original full-size checkpoints')
        d=device_for(a.device); c=GrowthConfig(width=64 if a.small else 1024,heads=4 if a.small else 16,layers=8,context=128 if a.small else 1024,ff_mult=2 if a.small else 4,rank=8 if a.small else 128)
        if a.audit_only:
            setup(7,d,a.threads); model=r3.HLR(c).to(d); rows=stress_rows(a.stress_seed,1,[2,8],ban); rows=rows[:4]+rows[-4:]
            for mode in MODES: print(mode,stress_eval(model,rows,'hierarchical',mode,d,4,7)['total'])
            print('AUDIT PASS',model.parameter_count(),'historical excluded',len(ban)); return
        cfg={k:getattr(a,k) for k in ('seeds','steps','refine_steps','eval_every','eval_batch','dev_groups','exam_groups','stress_groups','stress_seed','sizes','threads','lr','hlr_only','reference_only')}
        cfg.update(model=asdict(c),device=str(d),torch=str(torch.__version__),gpu=torch.cuda.get_device_name(d) if d.type=='cuda' else None,sources=sources(),reference_run=None if a.no_reference or a.small else str(a.reference_run.resolve()))
    # Check reference provenance before training. Never write into the original run.
    refs={}
    if cfg['reference_run']:
        for name,sha in ref['checkpoints'].items():
            cp=Path(cfg['reference_run'])/name/'selected.pt'
            if not cp.is_file() or file_hash(cp)!=sha: raise ValueError(f'Original checkpoint missing or hash mismatch: {cp}; use --no-reference for new seeds only')
            refs[name]=cp
    standard=r3.assessments(cfg['stress_seed'],'exam',cfg['exam_groups'],ban)
    stress=stress_rows(cfg['stress_seed'],cfg['stress_groups'],cfg['sizes'],ban|frozenset(map(graph_hash,standard)))
    datasets={'historical_ban':digest(sorted(ban)),'standard':digest([asdict(q) for q in standard]),'stress':digest([asdict(q) for q in stress])}
    devs={str(seed):r3.assessments(seed,'dev',cfg['dev_groups'],ban) for seed in cfg['seeds']}
    datasets['dev']={s:digest([asdict(q) for q in v]) for s,v in devs.items()}
    if a.resume:
        if cfg['datasets']!=datasets: raise ValueError('Dataset mismatch')
    else:
        cfg['datasets']=datasets; cfg['run_hash']=digest(cfg); root.mkdir(parents=True,exist_ok=False); write_json(manifest,cfg)
    setup(7,d,cfg['threads']); outcomes={}; models={}
    for name,cp in refs.items(): models['reference_'+name]=(cp,'hierarchical')
    if not cfg['reference_only']:
        for seed in cfg['seeds']:
            folder=root/f'seed_{seed}'; folder.mkdir(exist_ok=True); sc={**cfg,'seed':seed}; sc['run_hash']=digest([cfg['run_hash'],seed]); dev=devs[str(seed)]
            setup(seed,d,cfg['threads']); initial=cpu_state(r3.HLR(c)); os={}; outcomes[str(seed)]=os
            for arm in (('hierarchical',) if cfg['hlr_only'] else ('segmented','hierarchical')):
                try: o=r3.phase(folder,arm,arm,c,d,sc,initial,dev,ban,cfg['steps'],a.stop_after)
                finally: clean(d)
                if o is None: print('PAUSED'); return
                os[arm]=o; models[f'seed_{seed}_{arm}']=(folder/arm/'selected.pt',arm)
            del initial
            h=os['hierarchical']
            if h['mastery_at'] is not None and h['selected_gate'] and cfg['refine_steps']:
                initial=load(folder/'hierarchical'/'selected.pt')['model']
                for name,prob in [('refine_clean',0.),('refine_corrupt',.25)]:
                    try: o=r3.phase(folder,name,'hierarchical',c,d,sc,initial,dev,ban,cfg['refine_steps'],a.stop_after,prob)
                    finally: clean(d)
                    if o is None: print('PAUSED'); return
                    os[name]=o; models[f'seed_{seed}_{name}']=(folder/name/'selected.pt','hierarchical')
                del initial
    # All training selections locked before any new examination.
    results={name:evaluate_model(cp,root/'evaluation'/name,arm,c,d,cfg,standard,stress) for name,(cp,arm) in models.items()}
    verdict={}
    for seed,os in outcomes.items():
        h=os['hierarchical']; e=results[f'seed_{seed}_hierarchical']['standard']
        verdict[seed]=dict(mastery=h['mastery_at'] is not None and h['selected_gate'],fresh_standard=r3.gate(e),matched_control_stream=None if cfg['hlr_only'] else h['stream_hash']==os['segmented']['stream_hash'])
    write_json(root/'summary.json',dict(outcomes=outcomes,evaluations=results,replication=verdict,note='Fresh graphs in the same A–P vocabulary. Sizes 5–8 are slot-count OOD, not multihop. Wrong injection is an externally induced error, not evidence of autonomous error detection. Coarse-zero is an ablation, not a trained single-read control.'))
    report=root.parent/f'{root.name}_report_{time.strftime("%Y%m%d_%H%M%S")}_{time.time_ns()%1000000000:09d}.zip'
    with zipfile.ZipFile(report,'x',zipfile.ZIP_DEFLATED) as z:
        for f in sorted(root.rglob('*.json')): z.write(f,f.relative_to(root))
        for k in sources(): z.write(ROOT/k,'source/'+k)
    print('REPORT',report,flush=True)

if __name__=='__main__': main()
