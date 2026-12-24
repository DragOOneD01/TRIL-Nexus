"""NEXUS-023: native cognitive-consequence grounding. Controlled relational language.
No role classifiers, prototype selection, template matching, or changes to HRL.
Only the existing Academy encoder copy is plastic. Native R6 remains the executor.
"""
from __future__ import annotations
import argparse, copy, hashlib, json, random, re, time, traceback, zipfile
from pathlib import Path
import torch
from torch.nn import functional as F
import nexus005r6 as r6
import nexus019r1 as cart
import nexus020 as old
import nexus013dar1 as lang
import nexus014br3 as academy
from nexus.checkpoint import load, file_hash
ROOT=Path(__file__).resolve().parent
NAME='NEXUS-023-COGNITIVE-GROUNDING'
SEED=230023
SYMS=cart.SYMS
# Only educational material, never consulted by the runtime.
FACT={
 'train': ('{a} leads to {b}.','{b} is reached from {a}.','From {a}, travel to {b}.','The link from {a} goes to {b}.','{b} is the destination of the link from {a}.','Starting at {a}, reach {b}.'),
 'dev': ('Travel from {a} to reach {b}.','The link to {b} starts at {a}.'),
 'exam': ('The destination from {a} is {b}.','Reach {b} by starting at {a}.','The link leading to {b} starts from {a}.')}
QUERY={
 'train': {'forward':('Where do I go forward from {a}?','Starting at {a}, follow the links forward.','Which destination is reached from {a}?'), 'inverse':('Where do I go backward from {a}?','Starting at {a}, follow the links in reverse.','Which origin leads to {a}?')},
 'dev': {'forward':('Follow outgoing links starting at {a}.',), 'inverse':('Follow incoming links starting at {a}.',)},
 'exam': {'forward':('From {a}, where do the links lead forward?','Follow the links from {a} to the destination.'), 'inverse':('From {a}, where do the links lead backward?','Follow the links in reverse from {a} to the origin.')}}

def req(ok,msg):
    if not ok: raise RuntimeError(msg)

def dump(p,obj): old.dump(p,obj)

def build(seed):
    study,hold,_,_=cart.manifest(cart.SEED);rng=random.Random(seed)
    # The four crossed edges are all in the split's native relation pool.
    # Entire paired worlds use identical bag of words, differing only in binding.
    # Train/validation relation targets: study only. Exam changed edges: hold only.
    # Subsequent edges may use study for exam, never hold for training.
    used=set(); data={}
    for split,pool,count in [('train',study,256),('dev',study,32),('exam',hold,64)]:
        allowed=set(pool); rest=set(study) if split!='exam' else set(study)|set(hold)
        rectangles=[(a,b,c,d) for a,b in pool for c,d in pool if len({a,b,c,d})==4 and (a,d) in allowed and (c,b) in allowed]
        req(bool(rectangles),'no rectangles')
        pairs=[];attempts=0
        while len(pairs)<count:
            attempts+=1;req(attempts<50000,'paired world generator exhausted')
            a,b,c,d=rng.choice(rectangles);h=1+len(pairs)%3;di=('forward','inverse')[(len(pairs)//3)%2]
            # In inverse mode create the paths in traversal direction then reverse all edges.
            # Rectangle must also be in pool after reversal: instead choose query at b,
            # and attach tails to a/c in the reverse traversal direction.
            if di=='forward': p=[a,b];q=[c,d]
            else:p=[b,a];q=[d,c]
            def edge(x,y):return (x,y) if di=='forward' else (y,x)
            unavailable=set(p+q)
            for k in range(h-1):
                choices=[x for x in SYMS if x not in unavailable and edge(p[-1],x) in rest]
                if not choices:break
                x=rng.choice(choices);p.append(x);unavailable.add(x)
                choices=[x for x in SYMS if x not in unavailable and edge(q[-1],x) in rest]
                if not choices:break
                x=rng.choice(choices);q.append(x);unavailable.add(x)
            if len(p)!=h+1 or len(q)!=h+1:continue
            tails=[edge(x,y) for path in (p,q) for x,y in zip(path[1:],path[2:])]
            e0=[edge(p[0],p[1]),edge(q[0],q[1])]+tails
            e1=[edge(p[0],q[1]),edge(q[0],p[1])]+tails
            req(set(e0[:2]+e1[:2])<=allowed,'split leak')
            keys=[(tuple(sorted(es)),p[0],di,h) for es in (e0,e1)]
            if any(k in used for k in keys):continue
            used.update(keys);order=list(range(len(e0)));rng.shuffle(order)
            # Same format in each of two worlds; same template at changed slots
            # guarantees exactly identical token multiset after swapping roles.
            fmt=rng.choice(FACT[split]);question=rng.choice(QUERY[split][di]).format(a=p[0])
            def world(es,target,variant):
                es=[es[i] for i in order];return dict(id=f'{split}:{len(pairs)}:{variant}',facts=[fmt.format(a=x,b=y) for x,y in es],question=question,edges=es,start=p[0],direction=di,hops=h,trace=target)
            w0=world(e0,p[1:],0);w1=world(e1,q[1:],1)
            req(sorted(lang.tokenize(' '.join(w0['facts'])))==sorted(lang.tokenize(' '.join(w1['facts']))),'bag control failed')
            pairs.append([w0,w1])
        data[split]=pairs
    return study,hold,data

class Subspace:
    """Fixed linear chart from actual native activations, not a trainable adapter."""
    def __init__(self,values,d,maxrank):
        v=values.detach().float().cpu();self.shape=v.shape[1:];v=v.flatten(1);mu=v.mean(0);c=v-mu
        _,s,vh=torch.linalg.svd(c.double(),full_matrices=False)
        rank=min(maxrank,int((s>s[0]*1e-5).sum()));req(rank>0,'empty chart')
        basis=vh[:rank].float().T;coords=c@basis;scale=coords.square().mean(0).sqrt().clamp_min(coords.square().mean(0).sqrt().max()*.04)
        self.mu=mu.to(d);self.basis=basis.to(d);self.scale=scale.to(d);self.rank=rank
    def code(self,x):return ((x.flatten(1)-self.mu)@self.basis)/self.scale
    def decode(self,c):return (self.mu+(c*self.scale)@self.basis.T).reshape(len(c),*self.shape)
    def state(self):return dict(mu=self.mu.cpu(),basis=self.basis.cpu(),scale=self.scale.cpu(),shape=self.shape)

class Grounding:
    def __init__(self,m,arm,study,device):
        self.m=m;self.arm=arm;self.d=device
        bank=cart.encode(m,study,device,8)['last'];x=torch.tensor([cart.features(p) for p in study],dtype=torch.float64);y=torch.stack([bank[p] for p in study]).double()
        beta=(torch.linalg.pinv(x)@y).float();self.beta=beta.to(device)
        # Fit only the reconstructed vectors of the cartography study pairs.
        self.rel=Subspace((x@beta.double()).float(),device,32)
        qkeys=[(a,di) for a in SYMS for di in ('forward','inverse')]
        with torch.no_grad():
            qs=[cart.native([('A','P')],a,di,1) for a,di in qkeys];inp,_=r6.r4.pack(qs,device);qv=m.embed(inp[:,-1]).cpu()
        self.query=Subspace(qv,device,32);self.qbank=dict(zip(qkeys,qv.to(device)))
        req(self.rel.rank+self.query.rank<=96,'native charts exceed Academy code')
    def native_memory(self,edges):return torch.tensor([cart.features(tuple(p)) for p in edges],device=self.d)@self.beta
    def targets(self,worlds):
        e=self.native_memory([p for w in worlds for p in w['edges']]);q=torch.stack([self.qbank[w['start'],w['direction']] for w in worlds]);return self.rel.code(e),self.query.code(q)
    def encode(self,model,worlds,blank=False,query_blank=False):
        # The input is ONLY raw text and public fact/question segmentation.
        # No field prompts, labels, nearest prototype, entity/role extraction.
        texts=[('?' if blank else t) for w in worlds for t in w['facts']]+[('?' if query_blank else w['question']) for w in worlds]
        _,z=academy.vectors(model,academy.pack(lang,texts,self.d));n=sum(len(w['facts']) for w in worlds);return z[:n,:self.rel.rank],z[n:,self.rel.rank:self.rel.rank+self.query.rank]
    def rollout(self,worlds,rel,q):
        # Only count of slots and hop budget enter the native public Input.
        # Relation and query placeholders are constant and BOTH replaced.
        n=len(worlds[0]['facts']);h=worlds[0]['hops'];req(all(len(w['facts'])==n and w['hops']==h for w in worlds),'mixed batch')
        rows=[cart.native([('A','P')]*n,'A','forward',h) for w in worlds]
        m=self.m;orig_block=m.run_blocks;orig_embed=m.embed;bc=ec=0
        def embed(x):
            nonlocal ec
            ec+=1
            if ec==2:
                req(x.shape[:2]==q.shape[:2],'query hook mismatch');return q
            return orig_embed(x)
        def blocks(x,lo,hi):
            nonlocal bc
            bc+=1
            if bc==1:
                req((lo,hi)==(0,2) and x.shape[0]==len(rel),'memory hook mismatch')
                # No use of placeholder activation. Only shape of native memory output matters.
                z=orig_block(x,lo,hi);return torch.cat((z[:,:-1],rel[:,None,:]),1)
            return orig_block(x,lo,hi)
        req('embed' not in m.__dict__ and 'run_blocks' not in m.__dict__,'nested hook')
        m.embed=embed;m.run_blocks=blocks
        try:out=r6.rollout(m,rows,self.d,self.arm)[1]
        finally:del m.embed;del m.run_blocks
        req(ec==2 and bc==1+3*h,'R6 invocation changed');return out
    def infer(self,model,worlds,blank=False,query_blank=False):
        a,b=self.encode(model,worlds,blank,query_blank);return self.rollout(worlds,self.rel.decode(a),self.query.decode(b)),a,b


def groups(pairs,batch_pairs):
    buckets={}
    for p in pairs:buckets.setdefault(p[0]['hops'],[]).append(p)
    for rr in buckets.values():
        for i in range(0,len(rr),batch_pairs):yield [w for p in rr[i:i+batch_pairs] for w in p]

def truth(worlds,d):return torch.tensor([[ord(x) for x in w['trace']] for w in worlds],device=d)

def trace(z):return [[cart.token(t) for t in row] for row in z.argmax(-1).cpu().tolist()]

@torch.no_grad()
def assess(g,model,pairs,batch_pairs,controls=False):
    model.eval();out=[]
    for ws in groups(pairs,batch_pairs):
        log,a,b=g.infer(model,ws);tr=trace(log);t=truth(ws,g.d);probs=log.softmax(-1);goldp=probs.gather(-1,t[...,None]).squeeze(-1)
        ra,qb=g.targets(ws);re=(a-ra).square().mean(-1).reshape(len(ws),-1).mean(-1);qe=(b-qb).square().mean(-1)
        if controls:
            native=trace(r6.rollout(g.m,[cart.native(w['edges'],w['start'],w['direction'],w['hops']) for w in ws],g.d,g.arm)[1]);oracle=trace(g.rollout(ws,g.rel.decode(ra),g.query.decode(qb)));blank=trace(g.infer(model,ws,blank=True)[0]);qblank=trace(g.infer(model,ws,query_blank=True)[0])
            # Swapping the entire raw fact list between matched worlds, preserving question.
            swapped=[dict(w,facts=ws[i^1]['facts']) for i,w in enumerate(ws)];sw=trace(g.infer(model,swapped)[0])
            flipped=[]
            for w in ws:
                di='inverse' if w['direction']=='forward' else 'forward';a0=w['trace'][-1];expected=([w['start']]+w['trace'][:-1])[::-1]
                flipped.append(dict(w,question=QUERY['exam'][di][0].format(a=a0),start=a0,direction=di,trace=expected))
            qflip=trace(g.infer(model,flipped)[0])
        for i,w in enumerate(ws):
            rec=dict(id=w['id'],trace=tr[i],expected=w['trace'],correct=tr[i]==w['trace'],final_correct=tr[i][-1]==w['trace'][-1],mean_gold_probability=float(goldp[i].mean()),relation_error=float(re[i]),query_error=float(qe[i]))
            if controls:rec.update(native=native[i],gold_composed=oracle[i],blank=blank[i],query_blank=qblank[i],swapped=sw[i],swapped_expected=ws[i^1]['trace'],query_flip=qflip[i],query_flip_expected=flipped[i]['trace'])
            out.append(rec)
    by={r['id']:r for r in out};paired=[(by[p[0]['id']],by[p[1]['id']]) for p in pairs]
    s=dict(total=len(out),correct=sum(r['correct'] for r in out),final_correct=sum(r['final_correct'] for r in out),pairs=len(paired),both_correct=sum(a['correct'] and b['correct'] for a,b in paired),changed=sum(a['trace']!=b['trace'] for a,b in paired),relation_error=sum(r['relation_error'] for r in out)/len(out),query_error=sum(r['query_error'] for r in out)/len(out))
    if controls:s.update(native=sum(r['native']==r['expected'] for r in out),gold_composed=sum(r['gold_composed']==r['expected'] for r in out),blank_correct=sum(r['blank']==r['expected'] for r in out),query_blank_correct=sum(r['query_blank']==r['expected'] for r in out),swap_correct=sum(r['swapped']==r['swapped_expected'] for r in out),blank_both_correct=sum(a['blank']==a['expected'] and b['blank']==b['expected'] for a,b in paired),query_flip_correct=sum(r['query_flip']==r['query_flip_expected'] for r in out),query_pair_correct=sum(r['correct'] and r['query_flip']==r['query_flip_expected'] for r in out))
    return s,out


def train(g,model,teacher,data,hist,args,steps,objective,offset):
    rng=random.Random(args.seed+offset);params=[p for n,p in model.named_parameters() if not n.startswith('head.3.')];model.requires_grad_(True);model.head[3].requires_grad_(False);opt=torch.optim.AdamW(params,lr=args.lr,weight_decay=.001,foreach=False);curves=[];best=None;state=None
    by={h:[p for p in data['train'] if p[0]['hops']==h] for h in (1,2,3)}
    base=academy.history_eval(teacher,lang,hist['dev'],g.d) if hist else None
    def assess_step(step):
        nonlocal best,state
        val,_=assess(g,model,data['dev'],args.batch_pairs);ret=academy.history_compare(hist['dev'],base,academy.history_eval(model,lang,hist['dev'],g.d)) if hist else {};safe=academy.safe_history(ret) if hist else True
        val.update(step=step,retention_pass=safe);curves.append(val);key=(int(safe),val['both_correct'],val['correct'],-val['relation_error']-val['query_error'])
        if best is None or key>best:best=key;state=old.snapshot(model);selected=step;assess_step.selected=selected
        print(objective,'step',step,'dev',val['correct'],'/',val['total'],'paired',val['both_correct'],'/',val['pairs'],'retention',safe,flush=True)
    assess_step(0)
    for step in range(1,steps+1):
        # Same paired worlds, same random stream for matched objective arms.
        h=1+(step-1)%3;ws=[w for p in rng.choices(by[h],k=args.batch_pairs) for w in p];model.train();opt.zero_grad(set_to_none=True);a,b=g.encode(model,ws);ta,tb=g.targets(ws);loss=F.mse_loss(a,ta)+F.mse_loss(b,tb)
        if objective=='consequence':
            logits=g.rollout(ws,g.rel.decode(a),g.query.decode(b));y=truth(ws,g.d);c=F.cross_entropy(logits.flatten(0,1),y.flatten());loss=loss+args.consequence_weight*c
        if hist:
            key=list(hist['train'])[step%len(hist['train'])];hh,mm=hist['train'][key];rt=lang.tensorize(rng.sample(hh,min(len(hh),16)),g.d,mm)
            with torch.no_grad():tl,tv=academy.vectors(teacher,rt)
            ml,mv=academy.vectors(model,rt);loss=loss+F.cross_entropy(ml,rt[-1])+8*F.kl_div(F.log_softmax(ml/2,dim=-1),F.softmax(tl/2,dim=-1),reduction='batchmean')+.5*(1-F.cosine_similarity(mv,tv,dim=-1).mean())
        req(bool(torch.isfinite(loss)),'nonfinite loss');loss.backward();torch.nn.utils.clip_grad_norm_(params,1.,error_if_nonfinite=True);opt.step()
        if step%args.every==0 or step==steps:assess_step(step);curves[-1]['loss']=float(loss.detach())
    model.load_state_dict(state);model.eval();return curves,assess_step.selected


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--device',choices=('auto','cpu','cuda'),default='cuda');p.add_argument('--warmup',type=int,default=300);p.add_argument('--steps',type=int,default=300);p.add_argument('--every',type=int,default=100);p.add_argument('--batch-pairs',type=int,default=2);p.add_argument('--lr',type=float,default=.0005);p.add_argument('--consequence-weight',type=float,default=.25);p.add_argument('--seed',type=int,default=SEED);p.add_argument('--checkpoint',type=Path,default=ROOT/'runs/NEXUS-005R6/soft_corrupt/selected.pt');p.add_argument('--academy',type=Path,default=ROOT/'runs/NEXUS-014-ACADEMY-LEARN/selected_structured.pt');p.add_argument('--reports',type=Path,default=ROOT/'runs');p.add_argument('--smoke',action='store_true');a=p.parse_args()
    req(a.warmup>0 and a.steps>0 and a.every>0 and 1<=a.batch_pairs<=4 and a.consequence_weight>0,'invalid budget');d=r6.device_for(a.device);r6.setup(a.seed,d,threads=2)
    if a.smoke:a.warmup=a.steps=3;a.every=3;a.batch_pairs=1
    tag=time.time_ns();root=a.reports/f'{NAME}-{tag}';root.mkdir(parents=True,exist_ok=False);protected={str(Path(mod.__file__).resolve()):file_hash(Path(mod.__file__)) for mod in (r6,cart,old,lang,academy)};summary=dict(status='ERROR',smoke=a.smoke,new_trainable_parameters=0,automatic_promotion=False);start=time.monotonic()
    try:
        study,hold,data=build(a.seed)
        if a.smoke:data={k:v[:6] for k,v in data.items()}
        dump(root/'manifest.json',dict(seed=a.seed,study=study,hold=hold,worlds=data))
        if a.smoke:m=r6.r3.HLR(r6.config(True)).to(d);arm='soft_corrupt';teacher=lang.ConceptEncoder(True).to(d);hist=None
        else:
            protected[str(a.checkpoint)]=file_hash(a.checkpoint);import nexus005r7 as r7
            if a.checkpoint.resolve()==(ROOT/'runs/NEXUS-005R6/soft_corrupt/selected.pt').resolve():req(protected[str(a.checkpoint)]==r7.REF['checkpoint_sha256'],'R6 hash mismatch')
            cp=load(a.checkpoint);arm=cp['arm'];req(arm in ('soft_corrupt','soft_deep','soft_final'),'not soft R6 checkpoint');m=r6.r3.HLR(r6.GrowthConfig(**cp['config'])).to(d);m.load_state_dict(cp['model'],strict=True);del cp
            protected[str(a.academy)]=file_hash(a.academy);ss=json.loads((a.academy.parent/'summary.json').read_text(encoding='utf-8-sig'));req(protected[str(a.academy)]==ss['selected_sha256'],'Academy hash mismatch');cp=load(a.academy);teacher=lang.ConceptEncoder(True).to(d);teacher.load_state_dict(cp['model'],strict=True);del cp
            hist,hashes=old.history(a.reports,d);protected.update(hashes)
        m.eval().requires_grad_(False);teacher.eval().requires_grad_(False);mh=old.statehash(m);th=old.statehash(teacher);g=Grounding(m,arm,study,d);summary.update(relation_rank=g.rel.rank,query_rank=g.query.rank)
        # Check that native oracle and reconstructed coordinates are distinguishable from constant placeholders.
        # Gradient check on a real R6 call, BEFORE any training.
        ws=data['train'][0];ta,tb=g.targets(ws);aa=(ta*.5).requires_grad_();bb=(tb*.5).requires_grad_();log=g.rollout(ws,g.rel.decode(aa),g.query.decode(bb));gr=torch.autograd.grad(F.cross_entropy(log.flatten(0,1),truth(ws,d).flatten()),(aa,bb));summary['native_gradient_norms']=[float(x.norm()) for x in gr];req(all(torch.isfinite(x).all() and x.norm()>0 for x in gr),'no gradient from native consequence');del log,gr,aa,bb
        warm=copy.deepcopy(teacher);warm.requires_grad_(True);warm.eval();gl,_,_=g.infer(warm,ws);grad=torch.autograd.grad(F.cross_entropy(gl.flatten(0,1),truth(ws,d).flatten()),warm.head[0].weight)[0];summary['consequence_to_encoder_gradient_norm']=float(grad.norm());req(bool(torch.isfinite(grad).all()) and grad.norm()>0,'no gradient to Academy encoder');del gl,grad
        curves,selected=train(g,warm,teacher,data,hist,a,a.warmup,'warmup',0);dump(root/'warmup_curves.json',curves);summary['warmup_selected']=selected
        # No independent exam results are observed until BOTH candidates have been selected.
        models={};selections={}
        for name,obj in [('alignment','alignment'),('consequence','consequence')]:
            candidate=copy.deepcopy(warm);c,s=train(g,candidate,teacher,data,hist,a,a.steps,obj,10000);dump(root/f'{name}_curves.json',c);models[name]=candidate;selections[name]=s
        summary['selected_steps']=selections;summary['exam']={};summary['retention']={}
        for name,model in [('baseline',teacher),('warmup',warm),*models.items()]:
            print('INDEPENDENT EXAM',name,flush=True);s,rr=assess(g,model,data['exam'],a.batch_pairs,True);summary['exam'][name]=s;dump(root/f'{name}_exam.json',rr);print(s,flush=True)
            if hist:summary['retention'][name]=academy.history_compare(hist['exam'],academy.history_eval(teacher,lang,hist['exam'],d),academy.history_eval(model,lang,hist['exam'],d))
            if name in models and not a.smoke:torch.save(dict(model=old.snapshot(model),rel=g.rel.state(),query=g.query.state(),source=protected[str(a.academy)],experimental=True),root/f'{name}_candidate.pt')
        base=summary['exam']['baseline'];al=summary['exam']['alignment'];co=summary['exam']['consequence'];n=co['total'];k=co['pairs'];safe=academy.safe_history(summary['retention']['consequence']) if hist else True
        controls=co['native']>=.9*n and co['gold_composed']>=.85*n and co['blank_both_correct']==0
        grounded=co['both_correct']>=.7*k and co['correct']>=.8*n and co['swap_correct']>=.8*n and co['correct']-base['correct']>=.2*n and co['query_flip_correct']>=.7*n and co['query_pair_correct']>=.6*n
        gain=co['both_correct']>al['both_correct'] and co['correct']>al['correct']
        summary.update(status='SMOKE_ONLY' if a.smoke else 'CONTROL_FAILURE' if not controls else 'RETENTION_FAILURE' if not safe else 'CONSEQUENCE_TRANSFER_PASS' if grounded and gain else 'GROUNDED_NO_CONSEQUENCE_ADVANTAGE' if grounded else 'PARTIAL_OR_NO_TRANSFER',control_gate=controls,grounding_gate=grounded,consequence_advantage=gain,retention_gate=safe,hrl_hash_before=mh,hrl_hash_after=old.statehash(m),academy_hash_before=th,academy_hash_after=old.statehash(teacher))
        if mh!=summary['hrl_hash_after'] or th!=summary['academy_hash_after']:summary['status']='INTEGRITY_FAILURE'
        for w in data['exam'][:3]:
            for item in w:
                z=next(r for r in json.loads((root/'consequence_exam.json').read_text()) if r['id']==item['id']);print('TEXT:', ' '.join(item['facts']), item['question'],'[budget',item['hops'],']','\n R6:',z['trace'],'expected:',z['expected'],flush=True)
    except BaseException as e:summary.update(status='ERROR',error=f'{type(e).__name__}: {e}',traceback=traceback.format_exc());print(summary['traceback'],flush=True)
    finally:
        summary['protected_before']=protected;summary['protected_after']={p:file_hash(Path(p)) if Path(p).exists() else None for p in protected};summary['protected_unchanged']=summary['protected_before']==summary['protected_after'];summary['seconds']=time.monotonic()-start
        if not summary['protected_unchanged']:summary['status']='INTEGRITY_FAILURE'
        summary['limitations']=['Controlled A-P relational domain, sentence boundaries and numeric hop budget provided; not general natural-language understanding or output generation.','Fixed native linear charts derived from 019R1 additive factors and native query embeddings; separate coordinate slices of existing 96D Academy encoder; no new trainable module, no categorical selection.','Educational targets and native trajectories used only during training and evaluation. Exam changed relations excluded from cartography study and education, not necessarily historical HRL training.','Paired counterfactuals have identical fact token multisets. A reversed query on the same facts also tests direction and start jointly. Question blank and fact blank are diagnostics, not calibrated abstention.','Historical lexical replay/retention, not comprehensive Academy or all cognitive skills. R6 is frozen and native rollout called with both memory and query embeddings replaced.','Loss uses supervised cognitive consequences, not reinforcement learning; no new external technology. No claim of autonomous recovery or human language generation.','Selection uses validation; no automatic checkpoint promotion.']
        dump(root/'summary.json',summary);out=root.parent/f'{NAME}_report_{tag}.zip'
        with zipfile.ZipFile(out,'w',zipfile.ZIP_DEFLATED) as z:
            for f in sorted(root.glob('*.json')):z.write(f,f.name)
            z.write(Path(__file__),'source/nexus023.py')
        print('SUMMARY',summary['status'],'REPORT',out,flush=True)
    if summary['status'] in ('ERROR','INTEGRITY_FAILURE'):raise SystemExit(1)
if __name__=='__main__':main()
