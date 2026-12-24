"""NEXUS-020: learned role grounding into native R6 compositional memory.
Restricted relational language, not general NLP. No template matching at inference.
Original Academy/R6 weights and files are read-only; experimental encoder copy only.
"""
from __future__ import annotations
import argparse, copy, hashlib, json, random, re, time, traceback, zipfile
from pathlib import Path
import torch
from torch.nn import functional as F
import nexus005r6 as r6
import nexus019r1 as cart
import nexus013dar1 as lang
import nexus014br3 as academy
from nexus.checkpoint import load, file_hash
ROOT=Path(__file__).resolve().parent
NAME='NEXUS-020-COMPOSITIONAL-SEMANTIC'
SYMS=cart.SYMS
SEED=200020
# Teacher-authored training/evaluation materials only; never accessed by infer().
FACT={
 'train': ('{a} leads to {b}.','From {a}, one can reach {b}.','{b} is reached from {a}.','A link runs from {a} to {b}.','{b} receives a connection from {a}.','{a} connects to {b}.','The destination is {b} when leaving {a}.','Leaving {a} takes you to {b}.'),
 'dev': ('A connection goes from {a} to {b}.','{b} is accessible by leaving {a}.','You can reach {b} from {a}.'),
 'exam': ('{b} can be accessed by departing {a}.','Travel out of {a} ends at {b}.','To get to {b}, depart from {a}.','The link entering {b} originates at {a}.','On leaving {a}, you arrive at {b}.','{b} lies at the end of the connection leaving {a}.')}
Q={
 'train': {'forward':('Where do I arrive after {n} steps from {a}?','Starting at {a}, follow {n} forward links. Where do I end up?','What is the destination {n} moves ahead of {a}?','Go forward {n} steps starting at {a}. Where do you finish?'), 'inverse':('Where do I arrive after {n} backward steps from {a}?','Starting at {a}, follow {n} links in reverse. Where do I end up?','What is the origin {n} moves behind {a}?','Go backward {n} steps starting at {a}. Where do you finish?')},
 'dev': {'forward':('Which node is {n} links ahead of {a}?','Begin at {a} and advance {n} steps. What is the endpoint?'), 'inverse':('Which node is {n} links behind {a}?','Begin at {a} and reverse {n} steps. What is the endpoint?')},
 'exam': {'forward':('After advancing {n} connections out of {a}, what node is reached?','Which endpoint is reached by moving onward {n} times from {a}?','From {a}, traverse {n} successive outgoing connections. What is the result?'), 'inverse':('After retracing {n} connections into {a}, what node is reached?','Which endpoint is reached by moving in reverse {n} times from {a}?','From {a}, traverse {n} successive incoming connections. What is the result?')}}
# Avoid semantic ambiguity for R6: fact sentences then a final question; supplied
# boundaries are a protocol, not an extracted semantic graph. Multi-sentence
# instructional questions above are normalized to one question for study/eval.
Q={s:{d:tuple(t.replace('. Where',', and where').replace('. What',', and what') for t in ts) for d,ts in v.items()} for s,v in Q.items()}
NUM=('one','two','three')
ROLE=('source','destination','start','direction','depth')
SIZES=(16,16,16,2,3)
PROMPT=('Source entity: ','Destination entity: ','Starting entity: ','Travel direction: ','Number of steps: ')

def dump(p,x):p.write_text(json.dumps(x,indent=2,ensure_ascii=False,allow_nan=False),encoding='utf-8')
def require(c,msg):
    if not c:raise RuntimeError(msg)
def statehash(m):
    h=hashlib.sha256()
    for k,v in m.state_dict().items():h.update(k.encode());h.update(v.detach().cpu().contiguous().numpy().tobytes())
    return h.hexdigest()
def snapshot(m):return {k:v.detach().cpu().clone() for k,v in m.state_dict().items()}
def frow(t,p):return [(t,0,SYMS.index(p[0])),(t,1,SYMS.index(p[1]))]
def qrow(t,a,d,n):return [(t,2,SYMS.index(a)),(t,3,('forward','inverse').index(d)),(t,4,n-1)]
def question(t,a,n,i):return t.format(a=a,n=NUM[n-1] if i%2 else str(n))

def make_data(seed):
    study,hold,_,_=cart.manifest(cart.SEED);rng=random.Random(seed)
    # The 48 excluded relations are exactly those of 019R1. Dev relation pairs
    # are a disjoint subset of the 192 known to cartography, not used in language study.
    pool=list(study);rng.shuffle(pool);devpairs=pool[:32];trainpairs=pool[32:]
    require(not set(trainpairs)&set(hold) and not set(devpairs)&set(hold),'pair leakage')
    rows={s:[] for s in ('train','dev','exam')}
    for s,pp in [('train',trainpairs),('dev',devpairs),('exam',hold)]:
        for p in pp:
            for t in FACT[s]:rows[s]+=frow(t.format(a=p[0],b=p[1]),p)
        for a in SYMS:
            for d,ts in Q[s].items():
                for n in range(1,4):
                    for i,t in enumerate(ts):rows[s]+=qrow(question(t,a,n,i),a,d,n)
    for v in rows.values():rng.shuffle(v)
    sets={s:{(t,k) for t,k,y in v} for s,v in rows.items()}
    require(all(not sets[s]&sets[u] for s,u in [('train','dev'),('train','exam'),('dev','exam')]),'text leakage')
    # Separate form-transfer and recombination conditions. Valid native paths only.
    worlds=[]
    for i,(a,b) in enumerate(hold):
        n=1+i%3;path=[a,b]
        while len(path)<n+1:
            choices=[y for x,y in hold if x==path[-1] and y not in path]
            if not choices:choices=[y for y in SYMS if y not in path and (path[-1],y) in study]
            path.append(rng.choice(choices))
        edges=list(zip(path,path[1:]));other=[x for x in SYMS if x not in path];u,v=rng.sample(other,2);edges.append((u,v));rng.shuffle(edges)
        for d in ('forward','inverse'):
            pp=path if d=='forward' else path[::-1]
            for family in ('train','exam'):
                ft=FACT[family];qt=Q[family][d];facts=[rng.choice(ft).format(a=x,b=y) for x,y in edges];text=question(rng.choice(qt),pp[0],n,i)
                worlds.append(dict(id=f'{i}:{d}:{family}',family='seen_form_new_pair' if family=='train' else 'unseen_form_new_pair',facts=facts,question=text,edges=edges,start=pp[0],direction=d,hops=n,trace=pp[1:]))
    return study,hold,trainpairs,devpairs,rows,worlds

class Factors:
    def __init__(self,m,study,device,batch):
        self.bank=cart.encode(m,study,device,batch)['last']
        x=torch.tensor([cart.features(p) for p in study],dtype=torch.float64)
        y=torch.stack([self.bank[p] for p in study]).double()
        b=(torch.linalg.pinv(x)@y).float();self.mu=b[0];self.src=b[1:17];self.dst=b[17:33]
        # A fixed low-rank map of the real native role factors into the existing
        # 96-dimensional Academy representation. No trainable adapter or head.
        # Center each field so label-independent offset cannot dominate similarity.
        with torch.no_grad():
            qs=[]
            for di in ('forward','inverse'):
                r=[cart.native([('A','B')],a,di,1) for a in SYMS]
                inp,_=r6.r4.pack(r,device);qs.append(m.run_blocks(m.embed(inp[:,-1]),0,2)[:,-1].cpu().mean(0))
            ds=torch.stack(qs); hs=m.token.weight.detach().cpu()[[ord('1'),ord('2'),ord('3')]]
        raw=[self.src,self.dst,self.src,ds,hs]
        raw=[F.normalize(z-z.mean(0),dim=-1) for z in raw];joined=torch.cat(raw)
        _,sv,vh=torch.linalg.svd(joined,full_matrices=False);rank=min(96,int((sv>1e-5).sum()));require(rank>0,'empty map')
        basis=vh[:rank].T
        self.protos=[F.normalize(F.pad(z@basis,(0,96-rank)),dim=-1).to(device) for z in raw]
        self.rank=rank
    def compose(self,edges):return torch.stack([self.mu+self.src[SYMS.index(a)]+self.dst[SYMS.index(b)] for a,b in edges])

class Acquisition:
    def __init__(self,teacher,model,factors,device):self.teacher=teacher;self.model=model;self.factors=factors;self.d=device
    def pack(self,rows):
        return academy.pack(lang,[PROMPT[k]+t for t,k,*_ in rows],self.d)
    def scores(self,model,rows):
        _,v=academy.vectors(model,self.pack(rows));v=F.normalize(v,dim=-1)
        return [14*(v[i]@self.factors.protos[k].T) for i,(_,k,*_) in enumerate(rows)]
    def loss(self,rows):
        s=self.scores(self.model,rows)
        return torch.stack([F.cross_entropy(z[None],torch.tensor([r[2]],device=self.d)) for z,r in zip(s,rows)]).mean()
    @torch.no_grad()
    def predict(self,rows,model=None,batch=64,distributions=False):
        m=self.model if model is None else model;m.eval();out=[]
        for i in range(0,len(rows),batch):
            for z in self.scores(m,rows[i:i+batch]):
                p=z.softmax(-1);top=p.topk(2);out.append((int(top.indices[0]),float(top.values[0]),float(top.values[0]-top.values[1]),p.cpu().tolist()) if distributions else (int(top.indices[0]),float(top.values[0]),float(top.values[0]-top.values[1])))
        return out
    def metric(self,rows,model=None):
        preds=self.predict(rows,model);out={}
        for k in range(5):
            ix=[i for i,r in enumerate(rows) if r[1]==k];out[ROLE[k]]=dict(total=len(ix),correct=sum(preds[i][0]==rows[i][2] for i in ix))
        return out
    def interpret(self,facts,question,model=None):
        # Only raw strings and public field requests enter the learned encoder.
        # No known entity extraction, string matching, template search or gold roles.
        fields=[(t,k) for t in facts for k in (0,1)]+[(question,k) for k in (2,3,4)]
        if not facts or len(facts)>12 or any(not 0<len(lang.tokenize(PROMPT[k]+t))<=lang.TOKENS for t,k in fields):raise ValueError('unsupported input length or relation count')
        p=self.predict(fields,model,distributions=True);edges=[(SYMS[p[i][0]],SYMS[p[i+1][0]]) for i in range(0,2*len(facts),2)]
        return dict(edges=edges,start=SYMS[p[-3][0]],direction=('forward','inverse')[p[-2][0]],hops=p[-1][0]+1,fields=[dict(text=t,role=ROLE[k],label=x,prob=pr,margin=ma,distribution=dist) for (t,k),(x,pr,ma,dist) in zip(fields,p)])

@torch.no_grad()
def native_run(m,arm,edges,start,di,hops,device,factors=None,soft=None):
    if factors is None:
        row=cart.native(edges,start,di,hops);return r6.rollout(m,[row],device,arm)[1][0].cpu()
    # Placeholder relations are unrelated to the prediction. Entire memory bank
    # is overwritten by composed latent factors, not by native encoding of labels.
    dummy=[('A','P')]*len(edges);row=cart.native(dummy,start,di,hops);patch=(factors.compose(edges) if soft is None else soft).to(device);orig=m.run_blocks;calls=0
    def hook(x,lo,hi):
        nonlocal calls
        z=orig(x,lo,hi)
        if calls==0:
            require((lo,hi)==(0,2) and z.shape[0]==len(edges),'memory hook mismatch');z=z.clone();z[:,-1]=patch.to(z.dtype)
        calls+=1;return z
    require('run_blocks' not in m.__dict__,'nested hook');m.run_blocks=hook
    try:out=r6.rollout(m,[row],device,arm)[1][0].cpu()
    finally:del m.run_blocks
    require(calls==1+3*hops,'rollout hook count');return out

def trace_of(z):return [cart.token(x) for x in z.argmax(-1).tolist()]
def verify(edges,start,di,trace):
    # Deterministic diagnostic, not native PremiseVerifier. Never generates a
    # replacement answer. Checks support only relative to the learned interpretation.
    allowed=set(map(tuple,edges));prev=start
    for i,nxt in enumerate(trace):
        pair=(prev,nxt) if di=='forward' else (nxt,prev)
        if pair not in allowed:return i
        prev=nxt
    return len(trace)

@torch.no_grad()
def batch_native(m,arm,jobs,device,batch=8):
    # job = (edges,start,direction,hops, optional replacement memory tensor)
    groups={};out=[None]*len(jobs)
    for i,(edges,start,di,hops,patch) in enumerate(jobs):groups.setdefault((len(edges),hops,patch is not None),[]).append(i)
    for (n,hops,patched),ix in groups.items():
        for off in range(0,len(ix),batch):
            ids=ix[off:off+batch];js=[jobs[i] for i in ids]
            rows=[cart.native([('A','P')]*n if patched else e,q,di,h) for e,q,di,h,_ in js]
            if patched:
                values=torch.stack([j[4] for j in js]).reshape(len(js)*n,-1).to(device);orig=m.run_blocks;calls=0
                def hook(x,lo,hi):
                    nonlocal calls
                    z=orig(x,lo,hi)
                    if calls==0:
                        require((lo,hi)==(0,2) and z.shape[0]==len(js)*n,'batch memory hook mismatch');z=z.clone();z[:,-1]=values.to(z.dtype)
                    calls+=1;return z
                require('run_blocks' not in m.__dict__,'nested hook');m.run_blocks=hook
                try:z=r6.rollout(m,rows,device,arm)[1].cpu()
                finally:del m.run_blocks
                require(calls==1+3*hops,'batch rollout hook count')
            else:z=r6.rollout(m,rows,device,arm)[1].cpu()
            for i,v in zip(ids,z):out[i]=trace_of(v)
    return out

def soft_compose(factors,p):
    fields=p['fields'];return torch.stack([factors.mu+torch.tensor(fields[i]['distribution'])@factors.src+torch.tensor(fields[i+1]['distribution'])@factors.dst for i in range(0,2*len(p['edges']),2)])

def evaluate(m,arm,acq,worlds,dev,model=None,controls=None,batch=8):
    rr=[];ps=[]
    for w in worlds:
        # Only the two public text fields are given to the interpreter.
        ps.append(acq.interpret(w['facts'],w['question'],model))
    hard=[(p['edges'],p['start'],p['direction'],p['hops'],acq.factors.compose(p['edges'])) for p in ps]
    soft=[(p['edges'],p['start'],p['direction'],p['hops'],soft_compose(acq.factors,p)) for p in ps]
    print('Running native R6 hard and continuous composition',flush=True)
    ht=batch_native(m,arm,hard,dev,batch);st=batch_native(m,arm,soft,dev,batch)
    if controls is None:
        native=[(w['edges'],w['start'],w['direction'],w['hops'],None) for w in worlds]
        goldcomp=[(*j[:4],acq.factors.compose(j[0])) for j in native]
        controls=(batch_native(m,arm,native,dev,batch),batch_native(m,arm,goldcomp,dev,batch))
    for i,(w,p,tr,softtr,oracle,composed) in enumerate(zip(worlds,ps,ht,st,*controls)):
        gold=list(w['trace']);binding=p['edges']==w['edges'] and (p['start'],p['direction'],p['hops'])==(w['start'],w['direction'],w['hops'])
        sup=verify(p['edges'],p['start'],p['direction'],tr)
        rr.append(dict(id=w['id'],family=w['family'],facts=w['facts'],question=w['question'],gold=w,interpretation=p,trace=tr,soft_trace=softtr,soft_correct=softtr==gold,oracle=oracle,gold_composed=composed,interpretation_exact=binding,correct=tr==gold,grounded=binding and tr==gold,supported_steps=sup,fully_supported=sup==len(tr)))
    return rr,controls

def summarize(rr):
    return {k:dict(total=len(v),**{f:sum(r[f] for r in v) for f in ('interpretation_exact','correct','grounded','soft_correct','fully_supported')},native_correct=sum(r['oracle']==r['gold']['trace'] for r in v),gold_composed_correct=sum(r['gold_composed']==r['gold']['trace'] for r in v)) for k,v in [('all',rr),*((k,[r for r in rr if r['family']==k]) for k in sorted({r['family'] for r in rr}))]}

def history(root,device):
    import nexus014a as a
    ar1=a.Archive(root,'NEXUS-013DAR1');ar2=a.Archive(root,'NEXUS-013DAR2')
    old=ar1.obj('curriculum.json');natural=ar2.obj('curriculum.json');mem=ar2.obj('anchor_labels.json')['words']
    sets={s:{l:(old[l][s],{}) for l in lang.LEVELS[:3]}|{'wordnet':(natural[s],mem),'wordnet_no_memory':(natural[s],{})} for s in ('train','dev','exam')}
    return sets,{**ar1.inputs,**ar2.inputs}

def train(acq,rows,hist,a):
    model=acq.model;teacher=acq.teacher;d=acq.d;rng=random.Random(a.seed);curves=[]
    # Existing Academy contrastive representation and replay policy. Freeze the final
    # lexical classification layer. Permit existing lexical embeddings in this isolated clone for A-P
    # grounding, which is not guaranteed by the historical semantic curriculum.
    for n,p in model.named_parameters():p.requires_grad_(not n.startswith('head.3.'))
    params=[p for p in model.parameters() if p.requires_grad];opt=torch.optim.AdamW(params,lr=a.lr,weight_decay=.001,foreach=False)
    base=academy.history_eval(teacher,lang,hist['dev'],d) if hist else None
    def assess(step):
        dev=acq.metric(rows['dev']);accuracy=sum(v['correct'] for v in dev.values())/sum(v['total'] for v in dev.values())
        ret=academy.history_compare(hist['dev'],base,academy.history_eval(model,lang,hist['dev'],d)) if hist else {};safe=academy.safe_history(ret) if hist else True
        rec=dict(step=step,dev=dev,accuracy=accuracy,retention=ret,retention_pass=safe);curves.append(rec);print('ACADEMY',step,'dev',round(accuracy,4),'retention',safe,flush=True);return (accuracy,safe)
    best=assess(0);state=snapshot(model);best_step=0
    # Cumulative curriculum: roles first; query acquisition adds role replay.
    rel=[r for r in rows['train'] if r[1]<2];qry=[r for r in rows['train'] if r[1]>=2]
    for step in range(1,a.steps+1):
        model.train();opt.zero_grad(set_to_none=True)
        if step<=a.steps//3:chunk=rng.choices(rel,k=a.batch)
        else:chunk=rng.choices(rel,k=a.batch//2)+rng.choices(qry,k=a.batch-a.batch//2);rng.shuffle(chunk)
        loss=acq.loss(chunk)
        if hist:
            key=list(hist['train'])[step%len(hist['train'])];hh,mm=hist['train'][key];rt=lang.tensorize(rng.sample(hh,min(len(hh),a.batch)),d,mm)
            with torch.no_grad():tl,tv=academy.vectors(teacher,rt)
            ml,mv=academy.vectors(model,rt)
            loss=loss+F.cross_entropy(ml,rt[-1])+8*F.kl_div(F.log_softmax(ml/2,dim=-1),F.softmax(tl/2,dim=-1),reduction='batchmean')+.5*(1-F.cosine_similarity(mv,tv,dim=-1).mean())
        require(bool(torch.isfinite(loss)),'nonfinite loss');loss.backward();torch.nn.utils.clip_grad_norm_(params,1.,error_if_nonfinite=True);opt.step()
        if step%a.every==0 or step==a.steps:
            score=assess(step);curves[-1]['loss']=float(loss.detach())
            if score>best:best=score;state=snapshot(model);best_step=step
    model.load_state_dict(state);model.eval();return curves,best_step,sum(p.numel() for p in params)

def console(m,arm,acq,d):
    rows=[];print('Controlled English only: facts followed by a final question. Not a general chatbot. Type quit.',flush=True)
    while True:
        try:txt=input('TRIL input> ').strip()
        except (EOFError,KeyboardInterrupt):break
        if txt.lower() in ('quit','exit'):break
        if not txt:continue
        try:
            # Neutral punctuation segmentation; no lexical semantics.
            parts=[s.strip() for s in re.split(r'(?<=[.!?])\s+',txt) if s.strip()];require(len(parts)>=2,'provide at least one fact and a final question')
            p=acq.interpret(parts[:-1],parts[-1]);tr=trace_of(native_run(m,arm,p['edges'],p['start'],p['direction'],p['hops'],d,acq.factors));n=verify(p['edges'],p['start'],p['direction'],tr)
            rec=dict(text=txt,interpretation=p,native_trace=tr,supported_steps=n);rows.append(rec)
            print('Learned interpretation (not verified against input):',p['edges'],p['start'],p['direction'],p['hops'],flush=True)
            print('Field confidence (uncalibrated):',[(v['role'],round(v['prob'],3)) for v in p['fields']],flush=True)
            for i,x in enumerate(tr):print('R6 cycle',i+1,x,'supported by interpretation' if i<n else 'UNSUPPORTED',flush=True)
            print('Conditional on that interpretation:',('arrive at '+tr[-1]) if n==len(tr) else 'insufficient support for complete trajectory',flush=True)
        except Exception as e:print('UNRESOLVED:',str(e),flush=True);rows.append(dict(text=txt,error=str(e)))
    return rows

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--device',choices=('auto','cpu','cuda'),default='cuda');p.add_argument('--steps',type=int,default=800);p.add_argument('--every',type=int,default=100);p.add_argument('--batch',type=int,default=32);p.add_argument('--lr',type=float,default=.0005);p.add_argument('--seed',type=int,default=SEED);p.add_argument('--checkpoint',type=Path,default=ROOT/'runs/NEXUS-005R6/soft_corrupt/selected.pt');p.add_argument('--academy',type=Path,default=ROOT/'runs/NEXUS-014-ACADEMY-A1/selected_available_a1.pt');p.add_argument('--reports',type=Path,default=ROOT/'runs');p.add_argument('--console',action='store_true');p.add_argument('--smoke',action='store_true');a=p.parse_args()
    require(a.steps>0 and a.every>0 and 4<=a.batch<=64 and 0<a.lr<=.002,'invalid budget');d=r6.device_for(a.device);r6.setup(a.seed,d,threads=2)
    if a.smoke:a.steps=min(a.steps,3);a.every=1;a.batch=4
    tag=time.time_ns();root=ROOT/'runs'/f'{NAME}-{tag}';root.mkdir(parents=True,exist_ok=False)
    protected={str(Path(mod.__file__).resolve()):file_hash(Path(mod.__file__)) for mod in (r6,cart,lang,academy)};summary=dict(status='ERROR',smoke=a.smoke,new_architectural_parameters=0,automatic_promotion=False);start=time.monotonic()
    try:
        study,hold,trainpairs,devpairs,rows,worlds=make_data(a.seed)
        if a.smoke:rows={k:[r for role in range(5) for r in [x for x in v if x[1]==role][:8]] for k,v in rows.items()};worlds=worlds[:4]
        dump(root/'manifest.json',dict(seed=a.seed,cartography_study=study,cartography_holdout=hold,language_train_pairs=trainpairs,language_dev_pairs=devpairs,rows=rows,worlds=worlds))
        if a.smoke:m=r6.r3.HLR(r6.config(True)).to(d);arm='soft_corrupt';teacher=lang.ConceptEncoder(True).to(d);hist=None
        else:
            protected[str(a.checkpoint)]=file_hash(a.checkpoint);import nexus005r7 as r7
            if a.checkpoint.resolve()==(ROOT/'runs/NEXUS-005R6/soft_corrupt/selected.pt').resolve():require(protected[str(a.checkpoint)]==r7.REF['checkpoint_sha256'],'R6 hash mismatch')
            cp=load(a.checkpoint);arm=cp['arm'];require(arm in ('soft_corrupt','soft_deep','soft_final'),'not soft R6 checkpoint');m=r6.r3.HLR(r6.GrowthConfig(**cp['config'])).to(d);m.load_state_dict(cp['model'],strict=True);del cp
            protected[str(a.academy)]=file_hash(a.academy);ss=json.loads((a.academy.parent/'summary.json').read_text(encoding='utf-8-sig'));require(protected[str(a.academy)]==ss['selected_sha256'],'Academy hash mismatch');cp=load(a.academy);teacher=lang.ConceptEncoder(True).to(d);teacher.load_state_dict(cp['model'],strict=True);del cp
            hist,hashes=history(a.reports,d);protected.update(hashes)
        m.eval().requires_grad_(False);teacher.eval().requires_grad_(False);model=copy.deepcopy(teacher);mh=statehash(m);th=statehash(teacher)
        factors=Factors(m,study,d,min(a.batch,8));acq=Acquisition(teacher,model,factors,d);print('Native factors',factors.rank,'dimensions; R6 frozen; device',d,flush=True)
        summary['baseline_roles']=acq.metric(rows['exam'],teacher)
        curves,best,plastic=train(acq,rows,hist,a);dump(root/'learning_curves.json',curves);summary['selected_step']=best;summary['experimental_plastic_parameters']=plastic
        summary['exam_roles']=acq.metric(rows['exam']);summary['retention']=academy.history_compare(hist['exam'],academy.history_eval(teacher,lang,hist['exam'],d),academy.history_eval(model,lang,hist['exam'],d)) if hist else {}
        print('BASELINE NATIVE END TO END',flush=True);base,controls=evaluate(m,arm,acq,worlds,d,teacher,batch=min(a.batch,8));dump(root/'baseline_worlds.json',base)
        print('LEARNED NATIVE END TO END',flush=True);exam,_=evaluate(m,arm,acq,worlds,d,controls=controls,batch=min(a.batch,8));dump(root/'exam_worlds.json',exam)
        summary['baseline']=summarize(base);summary['exam']=summarize(exam);print('BASELINE',summary['baseline'],flush=True);print('EXAM',summary['exam'],flush=True)
        # Matched reversal probe on every held-out ordered relation. The reverse
        # pair itself may have been in study; the exam phrasing was not.
        cf=[]
        for a0,b0 in hold:
            t=FACT['exam'][0];cf.extend(frow(t.format(a=a0,b=b0),(a0,b0))+frow(t.format(a=b0,b=a0),(b0,a0)))
        pp=acq.predict(cf);cc=[]
        for i in range(0,len(cf),4):
            cc.append(dict(text=cf[i][0],reversed_text=cf[i+2][0],pred=[p[0] for p in pp[i:i+4]],expected=[r[2] for r in cf[i:i+4]],correct=all(p[0]==r[2] for p,r in zip(pp[i:i+4],cf[i:i+4]))))
        dump(root/'role_reversal.json',cc);summary['role_reversal']={'correct':sum(r['correct'] for r in cc),'total':len(cc)}
        for r in [x for x in exam if x['family']=='unseen_form_new_pair'][:4]:
            print('EXAMPLE', ' '.join(r['facts']),r['question'],flush=True)
            print('  interpreted',r['interpretation']['edges'],r['interpretation']['start'],r['interpretation']['direction'],r['interpretation']['hops'],'R6',r['trace'],'expected',r['gold']['trace'],flush=True)
        e=summary['exam']['unseen_form_new_pair'];b=summary['baseline']['unseen_form_new_pair'];n=e['total'];safe=academy.safe_history(summary['retention']) if hist else True
        controls=e['native_correct']>=.9*n and e['gold_composed_correct']>=.85*n
        gate=controls and e['grounded']>=.8*n and e['grounded']-b['grounded']>=.2*n and safe and best>0
        summary.update(status='SMOKE_ONLY' if a.smoke else 'CONTROL_FAILURE' if not controls else 'RETENTION_FAILURE' if not safe else 'BOUNDED_SEMANTIC_TRANSFER' if gate else 'NO_GATE_PASS',gate=gate and not a.smoke,control_gate=controls,retention_gate=safe,hrl_hash_before=mh,hrl_hash_after=statehash(m),teacher_hash_before=th,teacher_hash_after=statehash(teacher),native_factor_rank=factors.rank)
        if mh!=summary['hrl_hash_after'] or th!=summary['teacher_hash_after']:summary['status']='INTEGRITY_FAILURE'
        # Separate candidate, never write original. Saved outside report zip.
        if not a.smoke:torch.save(dict(model=snapshot(model),prototypes=[v.cpu() for v in factors.protos],mu=factors.mu,src=factors.src,dst=factors.dst,summary_status=summary['status'],parent=protected[str(a.academy)]),root/'experimental_encoder.pt')
        dump(root/'summary.json',summary)
        if a.console:dump(root/'interactive.json',console(m,arm,acq,d))
    except BaseException as e:
        summary.update(status='ERROR',error=f'{type(e).__name__}: {e}',traceback=traceback.format_exc());print(summary['traceback'],flush=True)
    finally:
        summary['protected_before']=protected;summary['protected_after']={p:file_hash(Path(p)) if Path(p).exists() else None for p in protected};summary['protected_unchanged']=summary['protected_before']==summary['protected_after'];summary['seconds']=time.monotonic()-start
        if not summary['protected_unchanged']:summary['status']='INTEGRITY_FAILURE'
        summary['limitations']=['Bounded A-P directed relations, 1-3 hops; public fact/question segmentation and role prompts.','Fixed role-specific cosine prototype selection is learned classification, not general semantic comprehension. No templates, keyword rules or entity extraction at inference.','Native factors fitted from 019R1 study only; teacher-authored synthetic sentence families.','Academy clone uses existing ConceptEncoder and native 96D head; new loss on fixed native factor prototypes; original Academy and HRL untouched.','Historical lexical replay/retention only, not full Academy integrated curriculum or all historical competencies. Candidate chosen by validation accuracy, retention reported separately; no original checkpoint promotion.','Direction and start decoded by learned encoder; R6 query encoded via native protocol. Relation memory composed directly. Continuous arm mixes native role factors using learned distributions; query remains discrete.','Deterministic support diagnostic relative to interpreted graph, not PremiseVerifier integration or autonomous recovery.','Confidence uncalibrated; console is controlled domain only; arbitrary text can be misinterpreted.','No automatic promotion.']
        dump(root/'summary.json',summary);out=root.parent/f'{NAME}_report_{tag}.zip'
        with zipfile.ZipFile(out,'w',zipfile.ZIP_DEFLATED) as z:
            for f in sorted(root.glob('*.json')):z.write(f,f.name)
            z.write(Path(__file__),'source/nexus020.py')
        print('SUMMARY',summary['status'],'REPORT',out,flush=True)
    if summary['status'] in ('ERROR','INTEGRITY_FAILURE'):raise SystemExit(1)
if __name__=='__main__':main()
