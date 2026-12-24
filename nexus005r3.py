"""NEXUS-005R3: matched single-byte binding, segmented latent hierarchy.
No solver or answer-derived features in forward. Restricted task, not a language model benchmark.
"""
import argparse, json, math, random, time, zipfile
from dataclasses import asdict
from pathlib import Path
import torch
from torch.nn import functional as F
from nexus.growth.model import GrowthConfig, GrowthNexus
from nexus.data import TOK
from nexus.config import digest
from nexus.checkpoint import save, load, write_json, file_hash
from nexus.learning import setup, device_for
from nexus003 import mem, reset_mem, clean, cpu_state
import nexus005r2 as r2
ROOT=Path(__file__).resolve().parent
ARMS=('raw_tagged','raw_simple','raw_query_first','segmented','hierarchical')
STRUCTURED=('segmented','hierarchical')

def sources():
    return {**r2.sources(), **{n:file_hash(ROOT/n) for n in ('nexus005r3.py','nexus005r3_previous_graphs.json')}}

def banned(): return frozenset(json.loads((ROOT/'nexus005r3_previous_graphs.json').read_text())['hashes'])

def prompt(q,arm):
    body=' '.join(a+'>'+b for a,b in q.edges)
    if arm=='raw_tagged': return q.prompt
    if arm=='raw_simple': return body+' | '+q.query+':'
    if arm=='raw_query_first': return q.query+' | '+body+':'
    raise ValueError(arm)

def pack_inputs(rows,arm,d):
    # Structured arms receive relation boundaries and query role, NOT target index.
    if arm not in STRUCTURED:
        seq=[TOK.prompt(prompt(q,arm)) for q in rows]; n=max(map(len,seq))
        x=torch.tensor([s+[TOK.PAD]*(n-len(s)) for s in seq],device=d)
        return x,torch.tensor([len(s)-1 for s in seq],device=d)
    slots=max(len(q.edges) for q in rows)
    seq=[]; masks=[]
    for q in rows:
        es=[TOK.prompt('R:'+a+'>'+b) for a,b in q.edges]
        # Equal fixed length. Query is encoded with a different role marker.
        qs=TOK.prompt('Q:'+q.query); qs=qs[:-1]+[ord(' '),ord(' '),TOK.SEP]
        assert len(qs)==len(es[0])==7
        seq.append(es+[es[0]]*(slots-len(es))+[qs]); masks.append([True]*len(es)+[False]*(slots-len(es)))
    return torch.tensor(seq,device=d),torch.tensor(masks,device=d,dtype=torch.bool)

class HLR(GrowthNexus):
    def embed(self,x): return self.token(x)+self.position(torch.arange(x.shape[-1],device=x.device))
    def run_blocks(self,x,lo,hi):
        for b in self.blocks[lo:hi]: x=b(x)
        return x
    def read(self,q,z,mask,uniform=False):
        scores=(F.normalize(q,dim=-1)[:,None,:]*F.normalize(z,dim=-1)).sum(-1)*math.sqrt(self.config.width)
        if uniform: scores=torch.zeros_like(scores)
        w=scores.masked_fill(~mask,float('-inf')).softmax(-1)
        return (w[:,:,None]*z).sum(1),w
    def forward_task(self,inputs,arm,corrupt=None,uniform=False):
        x,idx=inputs
        if arm not in STRUCTURED:
            h=self.hidden(x)[torch.arange(x.shape[0],device=x.device),idx]
            return F.linear(h,self.token.weight),None
        b,s,t=x.shape
        z=self.run_blocks(self.embed(x.reshape(b*s,t)),0,2)[:,-1].reshape(b,s,-1)
        edges,q=z[:,:-1],z[:,-1]
        # Mask padded slots. Use causal global blocks: padding keys excluded.
        if arm=='segmented':
            h=torch.cat((edges,q[:,None]),1)
            valid=torch.cat((idx,torch.ones((b,1),device=x.device,dtype=torch.bool)),1)
            for block in self.blocks[2:]:
                u=block.norm1(h); a=block.attn; B,T,D=u.shape
                Q,K,V=a.qkv(u).reshape(B,T,3,a.heads,a.dim).permute(2,0,3,1,4).unbind(0)
                invalid=torch.ones(T,T,device=x.device,dtype=torch.bool).triu(1)[None,None] | ~valid[:,None,None,:]
                w=((Q@K.transpose(-2,-1))*a.dim**-.5).masked_fill(invalid,float('-inf')).softmax(-1)
                h=h+a.out((w@V).transpose(1,2).contiguous().reshape(B,T,D)); h=h+block.ff(block.norm2(h))
            return F.linear(self.norm(h[:,-1]),self.token.weight),None
        # First read: soft learned similarity between distinct role encodings.
        coarse,w1=self.read(q,edges,idx,uniform)
        if corrupt is not None:
            # Replace coarse read on chosen rows, without using labels. Original slots remain accessible.
            sel=corrupt.clamp_min(0); repl=edges[torch.arange(b,device=x.device),sel]
            coarse=torch.where((corrupt>=0)[:,None],repl,coarse)
        refined=self.run_blocks(torch.stack((coarse,q),1),2,4)[:,-1]
        fine,w2=self.read(refined,edges,idx,uniform)
        h=self.run_blocks(torch.stack((fine,refined),1),4,8)[:,-1]
        return F.linear(self.norm(h),self.token.weight),(w1,w2)

def corrupt_indices(rows,seed,step,p,d):
    rng=random.Random(seed+144179+step*1009)
    return torch.tensor([rng.randrange(len(q.edges)) if rng.random()<p else -1 for q in rows],device=d)

def train_rows(seed,step,ban):
    rng=random.Random(seed+801391+10000019*step)
    return r2.make_group(rng,'train',f'train_{step:06d}',ban)

def assessments(seed,split,n,ban): return r2.assessment(seed+17731,split,n,ban)[0]

@torch.no_grad()
def assess(m,rows,arm,d,bs,mode='clean',seed=42):
    m.eval(); preds=[]; align=[0,0]; selected=0
    for i in range(0,len(rows),bs):
        chunk=rows[i:i+bs]; perturb=corrupt_indices(chunk,seed,i,1.,d) if mode=='corrupt' else None
        logits,w=m.forward_task(pack_inputs(chunk,arm,d),arm,perturb,mode=='uniform')
        if not torch.isfinite(logits).all(): raise FloatingPointError('nonfinite logits')
        out=logits.argmax(-1).cpu().tolist(); ws=[a.cpu().tolist() for a in w] if w is not None else None
        for j,(q,k) in enumerate(zip(chunk,out)):
            text=chr(k) if k<256 else ''; valid=text in r2.SYMBOLS and len(text)==1
            p={**asdict(q),'expected':q.answer,'token_id':k,'text':text,'final':text if valid else None,'valid':valid,'correct':valid and text==q.answer,'evidence_correct':None,'joint_correct':None,'existing_destination':text in [b for a,b in q.edges]}
            if ws is not None:
                weights=[a[j][:len(q.edges)] for a in ws]; target=next(k for k,(a,b) in enumerate(q.edges) if a==q.query)
                for level,v in enumerate(weights): align[level]+=int(max(range(len(v)),key=v.__getitem__)==target)
                selected+=1; p['attention']=weights
                if perturb is not None: p['injected_slot']=int(perturb[j]); p['injected_matches_target']=int(perturb[j])==target
            preds.append(p)
    result=r2.summarize(preds)
    if selected:
        result['selection_alignment']={'coarse':align[0],'fine':align[1],'total':selected}
        transitions={'wrong_to_right':0,'right_to_wrong':0,'right_to_right':0,'wrong_to_wrong':0}
        for p in preds:
            target=next(k for k,(a,b) in enumerate(p['edges']) if a==p['query'])
            hit=[max(range(len(v)),key=v.__getitem__)==target for v in p['attention']]
            transitions[('right' if hit[0] else 'wrong')+'_to_'+('right' if hit[1] else 'wrong')]+=1
        result['selection_transitions']=transitions
        if mode=='corrupt':
            wrong=[p for p in preds if not p['injected_matches_target']]
            result['wrong_injection']={'correct':sum(p['correct'] for p in wrong),'total':len(wrong)}
    return result

def compact(r): return {k:v for k,v in r.items() if k!='predictions'}
def gate(r): return all(r2.meets(v,.9) for v in r['by_category'].values()) and r2.meets(r['paired']['all_six_correct'],.9)
def rank(r): return (r['paired']['all_six_correct']['correct'],r['correct'])

def phase(root,name,arm,c,d,cfg,initial,dev,ban,steps,stop_after,corrupt_p=0.):
    folder=root/name; folder.mkdir(exist_ok=True); done=folder/'outcome.json'; final=folder/'selected.pt'; resume=folder/'resume.pt'
    if done.exists():
        out=json.loads(done.read_text()); assert file_hash(final)==out['sha256']; return out
    setup(cfg['seed'],d,cfg['threads']); m=HLR(c).to(d); m.load_state_dict(initial); opt=torch.optim.AdamW(m.parameters(),lr=cfg['lr'],foreach=False,fused=False)
    step=streak=0; hist=[]; best=None; best_rank=(-1,-1,-1); best_step=0; first_mastery=None; stream='0'*64; elapsed=0.; peak={}
    if resume.exists():
        cp=load(resume)
        if cp['run_hash']!=cfg['run_hash'] or cp['name']!=name: raise ValueError('resume mismatch')
        m.load_state_dict(cp['model']); opt.load_state_dict(cp['optimizer']); step,streak,hist,best,best_rank,best_step,first_mastery,stream,elapsed,peak=(cp[k] for k in ('step','streak','hist','best','best_rank','best_step','first_mastery','stream','elapsed','peak')); del cp
    reset_mem(d); start=time.perf_counter(); losses=[]
    offset=1000000 if name.startswith('refine_') else 0
    while step<steps:
        step+=1; rows=train_rows(cfg['seed'],offset+step,ban); stream=digest([stream,[asdict(q) for q in rows]])
        m.train(); opt.zero_grad(set_to_none=True); corruption=corrupt_indices(rows,cfg['seed'],offset+step,corrupt_p,d) if corrupt_p else None
        logits,_=m.forward_task(pack_inputs(rows,arm,d),arm,corruption)
        y=torch.tensor([ord(q.answer) for q in rows],device=d); loss=F.cross_entropy(logits,y)
        if not torch.isfinite(loss): raise FloatingPointError('nonfinite loss')
        loss.backward(); torch.nn.utils.clip_grad_norm_(m.parameters(),1.,error_if_nonfinite=True); opt.step(); losses.append(float(loss.detach()))
        if step%cfg['eval_every'] and step<steps: continue
        opt.zero_grad(set_to_none=True); r=assess(m,dev,arm,d,cfg['eval_batch']); streak=streak+1 if gate(r) else 0
        if streak>=2 and first_mastery is None: first_mastery=step
        # Prefer eligible snapshots; otherwise best group score. Strictly Dev-only.
        key=(int(gate(r)),*rank(r)); best_key=best_rank
        if best is None or key>best_key: best=cpu_state(m); best_rank=key; best_step=step
        for k,v in (mem(d) or {}).items():
            if k.startswith('peak'): peak[k]=max(peak.get(k,0),v)
        hist.append({'step':step,'loss':sum(losses)/len(losses),'streak':streak,'dev':compact(r)}); losses=[]
        write_json(folder/f'dev_{step:06d}.json',r)
        print(name,step,r['correct'],r['total'],'all six',r['paired']['all_six_correct'],'streak',streak,flush=True)
        state=dict(run_hash=cfg['run_hash'],name=name,model=cpu_state(m),optimizer=opt.state_dict(),step=step,streak=streak,hist=hist,best=best,best_rank=best_rank,best_step=best_step,first_mastery=first_mastery,stream=stream,elapsed=elapsed+time.perf_counter()-start,peak=peak)
        save(resume,state); del state
        if stop_after is not None and step>=stop_after: return None
    save(final,{'model':best,'config':asdict(c),'arm':arm}); out=dict(sha256=file_hash(final),steps=steps,examples=steps*6,selected_step=best_step,mastery_at=first_mastery,selected_gate=bool(best_rank[0]),stream_hash=stream,history=hist,peak=peak,elapsed_seconds=elapsed+time.perf_counter()-start,parameters=m.parameter_count(),corruption_probability=corrupt_p)
    write_json(done,out); resume.unlink(); return out

def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__); p.add_argument('--run',type=Path,default=Path('runs/NEXUS-005R3')); p.add_argument('--device',choices=('auto','cuda','cpu'),default='auto'); p.add_argument('--small',action='store_true'); p.add_argument('--audit-only',action='store_true'); p.add_argument('--resume',action='store_true'); p.add_argument('--steps',type=int,default=1024); p.add_argument('--refine-steps',type=int,default=256); p.add_argument('--eval-every',type=int,default=128); p.add_argument('--eval-batch',type=int,default=16); p.add_argument('--dev-groups',type=int,default=32); p.add_argument('--exam-groups',type=int,default=64); p.add_argument('--seed',type=int,default=42); p.add_argument('--threads',type=int,default=4); p.add_argument('--lr',type=float,default=3e-4); p.add_argument('--stop-after',type=int); a=p.parse_args(argv); root=a.run; ban=banned()
    if a.resume:
        cfg=json.loads((root/'manifest.json').read_text()); d=device_for(cfg['device']); c=GrowthConfig(**cfg['model'])
        if cfg['sources']!=sources() or cfg['torch']!=str(torch.__version__) or cfg['gpu']!=(torch.cuda.get_device_name(d) if d.type=='cuda' else None) or digest({k:v for k,v in cfg.items() if k!='run_hash'})!=cfg['run_hash']: raise ValueError('resume mismatch')
    else:
        if min(a.steps,a.eval_every,a.eval_batch,a.dev_groups,a.exam_groups,a.threads)<1 or a.refine_steps<0 or not math.isfinite(a.lr) or a.lr<=0: p.error('invalid budget')
        d=device_for(a.device); c=GrowthConfig(width=64 if a.small else 1024,heads=4 if a.small else 16,layers=8,context=128 if a.small else 1024,ff_mult=2 if a.small else 4,rank=8 if a.small else 128)
        if a.audit_only: audit(c,d,a.seed,a.threads); return
        cfg={k:getattr(a,k) for k in ('seed','threads','lr','steps','refine_steps','eval_every','eval_batch','dev_groups','exam_groups')}; cfg.update(model=asdict(c),device=str(d),torch=str(torch.__version__),gpu=torch.cuda.get_device_name(d) if d.type=='cuda' else None,cuda_version=torch.version.cuda,sources=sources())
    dev=assessments(cfg['seed'],'dev',cfg['dev_groups'],ban); exam=assessments(cfg['seed'],'exam',cfg['exam_groups'],ban); hashes={k:digest([asdict(q) for q in v]) for k,v in [('dev',dev),('exam',exam)]}
    if a.resume:
        if cfg['dataset']!=hashes: raise ValueError('dataset mismatch')
    else:
        cfg['dataset']=hashes; cfg['run_hash']=digest(cfg); root.mkdir(parents=True,exist_ok=False); write_json(root/'manifest.json',cfg)
    setup(cfg['seed'],d,cfg['threads']); initial=cpu_state(HLR(c)); outcomes={}; errors={}; results={}
    for arm in ARMS:
        try: out=phase(root,arm,arm,c,d,cfg,initial,dev,ban,cfg['steps'],a.stop_after)
        except torch.cuda.OutOfMemoryError as e: errors[arm]=str(e); out=False
        clean(d)
        if out is None: print('PAUSED'); return
        if out: outcomes[arm]=out
    del initial
    h=outcomes.get('hierarchical',{})
    if h.get('mastery_at') is not None and h.get('selected_gate') and cfg['refine_steps']:
        initial=load(root/'hierarchical'/'selected.pt')['model']
        for name,prob in [('refine_clean',0.),('refine_corrupt',.25)]:
            try: out=phase(root,name,'hierarchical',c,d,cfg,initial,dev,ban,cfg['refine_steps'],a.stop_after,prob)
            except torch.cuda.OutOfMemoryError as e: errors[name]=str(e); out=False
            clean(d)
            if out is None: print('PAUSED'); return
            if out: outcomes[name]=out
        del initial
    # No examination until all model selections are locked.
    for name in outcomes:
        arm='hierarchical' if name.startswith('refine_') else name; m=HLR(c).to(d); m.load_state_dict(load(root/name/'selected.pt')['model']); modes=['clean']+(['uniform'] if arm=='hierarchical' else [])+(['corrupt'] if arm=='hierarchical' and h.get('mastery_at') is not None and h.get('selected_gate') else [])
        try:
            r={mode:assess(m,exam,arm,d,cfg['eval_batch'],mode,cfg['seed']) for mode in modes}
            if 'corrupt' in r:
                for mode in ('uniform','corrupt'):
                    pairs=list(zip(r['clean']['predictions'],r[mode]['predictions']))
                    r[mode]['vs_clean']={k:sum((bool(a['correct']),bool(b['correct']))==v for a,b in pairs) for k,v in {'wrong_to_right':(False,True),'right_to_wrong':(True,False),'right_to_right':(True,True),'wrong_to_wrong':(False,False)}.items()}
            write_json(root/name/'exam.json',r); results[name]={k:compact(v) for k,v in r.items()}
        except torch.cuda.OutOfMemoryError as e: errors[name+'_exam']=str(e)
        finally: del m; clean(d)
    write_json(root/'summary.json',dict(outcomes=outcomes,exams=results,errors=errors,matched_core_stream=len([a for a in ARMS if a in outcomes])==len(ARMS) and len({outcomes[a]['stream_hash'] for a in ARMS})==1,refinement_triggered=h.get('mastery_at') is not None and bool(h.get('selected_gate')) and bool(cfg['refine_steps']),note='Single full-vocabulary symbol classification; no EOS, no L0-L2 retention claim. Segmentation given by task generator; no autonomous parsing claim. Corruption random, not guaranteed incorrect.'))
    report=root.parent/f'{root.name}_report_{time.strftime("%Y%m%d_%H%M%S")}_{time.time_ns()%1000000000:09d}.zip'
    with zipfile.ZipFile(report,'x',zipfile.ZIP_DEFLATED) as z:
        for f in sorted(root.rglob('*.json')): z.write(f,f.relative_to(root))
        for k in sources(): z.write(ROOT/k,'source/'+k)
    print('REPORT',report,flush=True)

def audit(c,d,seed,threads):
    setup(seed,d,threads); m=HLR(c).to(d); rows=train_rows(seed,1,banned()); initial=cpu_state(m)
    for arm in ARMS:
        m.load_state_dict(initial); m.zero_grad(); logits,w=m.forward_task(pack_inputs(rows,arm,d),arm); loss=F.cross_entropy(logits,torch.tensor([ord(q.answer) for q in rows],device=d)); loss.backward()
        assert all(p.grad is not None and torch.isfinite(p.grad).all() for p in m.parameters()); print(arm,'AUDIT',float(loss.detach()),m.parameter_count(),flush=True)
if __name__=='__main__': main()
