"""NEXUS-026: native HRL language education, no external learned module."""
import argparse, json, random, time, zipfile
from pathlib import Path
import torch
from torch.nn import functional as F
import nexus005r6 as r6
import nexus007 as binding
import nexus023 as curriculum
from nexus.checkpoint import load, save, file_hash
from nexus003 import cpu_state
from nexus.learning import setup, device_for

NAME='NEXUS-026-NATIVE-LANGUAGE-EDUCATION'
ROOT=Path(__file__).resolve().parent

def encode(m,texts,d):
    # Native byte tokenizer and native blocks. No role extraction.
    seq=[r6.r3.TOK.prompt(t) for t in texts]; n=max(map(len,seq))
    if n>m.config.context: raise ValueError('context overflow')
    x=torch.tensor([s+[r6.r3.TOK.PAD]*(n-len(s)) for s in seq],device=d)
    z=m.run_blocks(m.embed(x),0,2)
    return z[torch.arange(len(seq),device=d),torch.tensor([len(s)-1 for s in seq],device=d)]

def query_embedding(m,text,feedback,d):
    seq=[r6.r3.TOK.prompt(t) for t in text]; n=max(map(len,seq))+1
    x=torch.tensor([s[:-1]+[r6.r3.TOK.PAD,r6.r3.TOK.SEP]+[r6.r3.TOK.PAD]*(n-len(s)-1) for s in seq],device=d)
    idx=torch.tensor([len(s)-1 for s in seq],device=d); z=m.embed(x)
    if feedback is not None:
        z=z.clone(); z[torch.arange(len(seq),device=d),idx]=feedback+m.position(idx)
    return m.run_blocks(z,0,2)[torch.arange(len(seq),device=d),idx+1]

def language(m,rows,d,corrupt=False):
    # Public input: sentence boundaries and hop count only. No native edges or roles.
    facts,questions,depth=zip(*rows); b=len(rows); slots=max(map(len,facts))
    flat=[t for fs in facts for t in list(fs)+[fs[0]]*(slots-len(fs))]
    e=encode(m,flat,d).reshape(b,slots,-1)
    mask=torch.tensor([[i<len(fs) for i in range(slots)] for fs in facts],device=d)
    feedback=None; out=[]
    for _ in range(max(depth)):
        q=query_embedding(m,questions,feedback,d); coarse,_=m.read(q,e,mask)
        if corrupt:
            sel=torch.tensor([random.randrange(len(fs)) for fs in facts],device=d); bad=torch.rand(b,device=d)<.25
            coarse=torch.where(bad[:,None],e[torch.arange(b,device=d),sel],coarse)
        refined=m.run_blocks(torch.stack((coarse,q),1),2,4)[:,-1]; fine,_=m.read(refined,e,mask)
        h=m.run_blocks(torch.stack((fine,refined),1),4,8)[:,-1]
        logits=F.linear(m.norm(h),m.token.weight); out.append(logits); feedback=logits.softmax(-1)@m.token.weight
    stack=torch.stack(out,1); return stack[torch.arange(b,device=d),torch.tensor(depth,device=d)-1],stack

def task(w): return r6.Task(w['id'],tuple(map(tuple,w['edges'])),w['start'],w['direction'],w['hops'],'base',tuple(w['trace']))
def public(w): return (tuple(w['facts']),w['question'],w['hops'])
def native(m,rows,d,stress=0.): return r6.rollout(m,[r6.public(task(w)) for w in rows],d,'soft_corrupt',42,stress)

@torch.no_grad()
def assess(m,rows,d,batch,mode):
    m.eval(); records=[]
    for i in range(0,len(rows),batch):
        rr=rows[i:i+batch]; _,z=language(m,[public(w) for w in rr],d) if mode=='language' else native(m,rr,d,1. if mode=='stress' else 0.)
        for w,p in zip(rr,z.argmax(-1).cpu().tolist()):
            gold=list(map(ord,w['trace'])); pred=p[:len(gold)]; records.append(dict(id=w['id'],gold=gold,pred=pred,correct=pred==gold))
    return dict(correct=sum(x['correct'] for x in records),total=len(records),pairs=sum(records[i]['correct'] and records[i+1]['correct'] for i in range(0,len(records),2)),records=records)

def main():
    p=argparse.ArgumentParser();p.add_argument('--device',default='cuda');p.add_argument('--steps',type=int,default=768);p.add_argument('--batch',type=int,default=2);p.add_argument('--eval-every',type=int,default=128);p.add_argument('--lr',type=float,default=0.0001);p.add_argument('--seed',type=int,default=230023);p.add_argument('--smoke',action='store_true');a=p.parse_args(); assert min(a.steps,a.batch,a.eval_every)>0
    d=device_for(a.device);setup(a.seed,d);random.seed(a.seed)
    cp=ROOT/'runs/NEXUS-005R6/soft_corrupt/selected.pt'; sha=None if a.smoke else file_hash(cp)
    if a.smoke: m=r6.r3.HLR(r6.config(True)).to(d)
    else:
        st=load(cp);assert st['arm']=='soft_corrupt';m=r6.r3.HLR(r6.GrowthConfig(**st['config'])).to(d);m.load_state_dict(st['model'],strict=True);del st
    # Original core only. Plastic factors and early embeddings/blocks learn; downstream frozen.
    m.requires_grad_(False)
    for mod in (m.token,m.position,m.blocks[0],m.blocks[1]): mod.requires_grad_(True)
    # Tied output embedding stays fixed to protect the native alphabet.
    m.token.requires_grad_(False);m.position.requires_grad_(False)
    opt=torch.optim.AdamW([p for p in m.parameters() if p.requires_grad],lr=a.lr,foreach=False,fused=False)
    _,_,data=curriculum.build(a.seed); sets={k:[w for pair in v for w in pair] for k,v in data.items()}
    if a.smoke: sets={k:v[:4] for k,v in sets.items()};a.steps=1;a.eval_every=1
    # Reuse actual typed binding curriculum and original typed inference/loss as replay.
    typed=binding.typed_dataset(a.seed+99,'train',2,set()); typed_dev=binding.typed_dataset(a.seed+100,'dev',1,{binding.gh(q) for q in typed})
    @torch.no_grad()
    def typed_eval():
        m.eval();out=[]
        for i in range(0,len(typed_dev),a.batch):
            rr=typed_dev[i:i+a.batch];z=binding.typed_logits(m,list(map(binding.public,rr)),d).argmax(-1).cpu().tolist();out.extend(p==ord(q.answer) for p,q in zip(z,rr))
        return out
    root=ROOT/'runs'/NAME/str(time.time_ns());root.mkdir(parents=True)
    def evaluate(split):
        return {k:assess(m,sets[split],d,a.batch,k) for k in ('language','native','stress')}
    baseline=evaluate('dev');typed_base=typed_eval();history=[];best=cpu_state(m);best_key=(1,baseline['language']['correct']);best_step=0
    def lost(old,new): return sum(x['correct'] and not y['correct'] for x,y in zip(old['records'],new['records']))
    for step in range(1,a.steps+1):
        m.train();rr=random.choices(sets['train'],k=a.batch);opt.zero_grad(set_to_none=True)
        f,z=language(m,[public(w) for w in rr],d,True);loss=r6.loss_for(f,z,list(map(task,rr)),d,'soft_corrupt');loss.backward()
        f,z=native(m,rr,d,.25);(.5*r6.loss_for(f,z,list(map(task,rr)),d,'soft_corrupt')).backward()
        tr=random.choices(typed,k=a.batch);z=binding.typed_logits(m,list(map(binding.public,tr)),d);(.5*F.cross_entropy(z,torch.tensor([ord(q.answer) for q in tr],device=d))).backward()
        torch.nn.utils.clip_grad_norm_(m.parameters(),1.,error_if_nonfinite=True);opt.step()
        if step%a.eval_every==0 or step==a.steps:
            ev=evaluate('dev');te=typed_eval();ret=sum(lost(baseline[k],ev[k]) for k in ('native','stress'))+sum(x and not y for x,y in zip(typed_base,te));key=(int(ret==0),ev['language']['correct']);history.append(dict(step=step,loss=float(loss.detach()),retention_lost=ret,metrics={k:v['correct'] for k,v in ev.items()}));print(history[-1],flush=True)
            if key>best_key: best_key=key;best_step=step;best=cpu_state(m)
    m.load_state_dict(best); selected=evaluate('exam'); selected_typed=typed_eval();save(root/'selected.pt',dict(model=best,config=vars(m.config),arm='soft_corrupt',step=best_step,base_sha256=sha))
    if not a.smoke:
        st=load(cp);m.load_state_dict(st['model']);del st
    base_exam=evaluate('exam') if not a.smoke else None
    retention=None if a.smoke else {k:lost(base_exam[k],selected[k]) for k in ('native','stress')}
    integrity=a.smoke or file_hash(cp)==sha;assert integrity
    passed=not a.smoke and best_step>0 and selected['language']['correct']>=.9*selected['language']['total'] and selected['language']['pairs']>=.9*(selected['language']['total']//2) and not any(retention.values()) and not any(x and not y for x,y in zip(typed_base,selected_typed))
    report=dict(status='SMOKE_ONLY' if a.smoke else 'BOUNDED_PASS' if passed else 'FAIL_OR_PARTIAL',best_step=best_step,baseline_dev=baseline,history=history,baseline_exam=base_exam,exam=selected,retention=retention,typed_dev_before=sum(typed_base),typed_dev_after=sum(selected_typed),typed_dev_total=len(typed_base),original_unchanged=integrity,limitations=['sentence boundaries and hop count supplied','controlled English only','typed replay from R6 baseline, not NEXUS-007 selected checkpoint','Frontier and other downstream competencies not evaluated','exam previously used in 023, not independent historical holdout'])
    (root/'summary.json').write_text(json.dumps(report,indent=2)); archive=root.parent.parent/(NAME+'_report_'+root.name+'.zip')
    with zipfile.ZipFile(archive,'w',zipfile.ZIP_DEFLATED) as z:z.write(root/'summary.json','summary.json');z.write(__file__,'source/nexus026.py')
    print(report['status'],archive,flush=True)
if __name__=='__main__':main()
