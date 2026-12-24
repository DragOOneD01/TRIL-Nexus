"""NEXUS-011: controlled English semantic interface, not unrestricted NLP.
Sentence boundaries and a local entity roster are supplied. Learned clause
classification binds ordered mentions to roles; explicit compiler builds the
existing public cognitive input. No teacher graph is passed to the parser.
"""
import argparse, json, random, re, time, zipfile
from collections import defaultdict, Counter
from dataclasses import dataclass, asdict
from pathlib import Path
import torch
from torch import nn
import torch.nn.functional as F
import nexus010 as r10
from nexus.config import digest
from nexus.checkpoint import file_hash, write_json, save, load
from nexus.learning import setup, device_for
from nexus003 import mem, reset_mem
r9=r10.r9; ROOT=Path(__file__).resolve().parent
REF=json.loads((ROOT/'nexus011_reference.json').read_text())
SYMBOLS=r9.SYMBOLS
LABELS=('reject','R12','R21','S12','S21','G12','G21','start','goal','Rf','Ri','Sf','Si')
# The same lexical inventory occurs across splits. Hold out entire constructions
# and combinations, not just independently shuffled examples. 'novel' syntax
# is intentionally harder than the compositional combination split.
PRED={'R':('supervises','supervised','supervision'), 'S':('supplies','supplied','supply'), 'G':('connects','connected','road')}
FACT=(
 ('{a} {v} {b}.',12),
 ('{a} is {p} by {b}.',21),
 ('the {n} link goes from {a} to {b}.',12),
 ('the {n} link goes to {a} from {b}.',21),
 ('from {a} to {b} there is a {n} link.',12),
 ('to {a} from {b} there is a {n} link.',21),
 ('there is a {n} link from {a} to {b}.',12),
 ('there is a {n} link to {a} from {b}.',21),
 ('{a} is the source and {b} the target of the {n} link.',12),
 ('{a} is the target and {b} the source of the {n} link.',21),
 ('the {n} link from {a} ends at {b}.',12),
 ('the {n} link to {a} begins at {b}.',21),
 ('from {a} the {n} link goes to {b}.',12),
 ('to {a} the {n} link goes from {b}.',21),
)
# Train on 0..5 across predicates and one additional pair per predicate.
# Dev and exam use separate held-out combinations; unseen syntax 12/13 is diagnostic.
# Keep both orientations in every training construction to avoid label leakage.
QSTART=('start with {a}.','begin at {a}.','use {a} as the start.','the start is {a}.')
QGOAL=('finish at {a}.','find the distance to {a}.','use {a} as the goal.','the goal is {a}.')
OP=( 'follow the {n} link {d}.','trace the {n} link {d}.','move {d} along the {n} link.', 'along the {n} link move {d}.','go {d} along the {n} link.')
NEG=('it is not true that {a} {v} {b}.','{a} is not {p} by {b}.','there is no {n} link from {a} to {b}.','the {n} link does not go from {a} to {b}.','from {a} to {b} the {n} link does not go.')
# Roster is an explicit entity linker, not a learned NER system. Generated names
# are disjoint between splits; each name is unique in its document.
def roster(rng,split):
    prefixes={'train':'ta','dev':'ve','exam':'lo','stress':'su','pilot':'pi'}
    return tuple(prefixes[split]+''.join(rng.choices('bcdfghjklmnpqrstvwxyz',k=5))+'a' for _ in SYMBOLS)
def names(rng,split):
    while True:
        x=roster(rng,split)
        if len(set(x))==len(x):return x

def fact_ids(rel,split,regime):
    if regime=='novel':return (12,13)
    if regime=='seen':return (0,1,2,3,4,5)
    # Latin square: each predicate sees a different construction pair in
    # train, development and examination. All words occur in training.
    offset={'train':0,'dev':1,'exam':2,'stress':2,'pilot':1}[split]
    k=(('R','S','G').index(rel)+offset)%3
    return (6+2*k,7+2*k)

def fact_text(rel,a,b,rng,split,regime):
    v,p,n=PRED[rel];tid=rng.choice(fact_ids(rel,split,regime));t,order=FACT[tid]
    if order==21:a,b=b,a
    return t.format(a=a,b=b,v=v,p=p,n=n),rel+str(order),tid

def query_text(role,a,rng,regime):
    if role in ('start','goal'):
        bank=QSTART if role=='start' else QGOAL
        ids=(0,1) if regime=='seen' else (2,3) if regime=='combo' else (3,)
        return bank[rng.choice(ids)].format(a=a),role
    rel=role[0];direction='forward' if role[1]=='f' else 'backward';n=PRED[rel][2]
    ids=(0,1,2) if regime=='seen' else (3,) if regime=='combo' else (4,)
    return OP[rng.choice(ids)].format(n=n,d=direction),role

# Query syntax combo is taught in train; only fact combinations are held out.
# Novel operation syntax is never trained.
def tokens(text,roster):
    if len(set(roster))!=len(SYMBOLS) or len(roster)!=len(SYMBOLS):raise ValueError('bad roster')
    table={n.lower():s for n,s in zip(roster,SYMBOLS)}; words=re.findall(r"[a-z]+|[^\w\s]",text.lower())
    # Reject characters not accounted for by restricted ASCII tokenizer.
    if ''.join(words)!=re.sub(r'\s+','',text.lower()):return (),()
    out=[];mentions=[]
    for w in words:
        if w in table:out.append('@');mentions.append(table[w])
        else:out.append(w)
    return tuple(out),tuple(mentions)

# Fixed vocabulary derived from teaching grammar only, excluding test texts.
def vocabulary():
    strings=[]
    for v,p,n in PRED.values():
        strings.extend(t.format(a='@',b='@',v=v,p=p,n=n) for t,_ in FACT[:12]);strings.extend(t.format(a='@',b='@',v=v,p=p,n=n) for t in NEG)
        strings.extend(t.format(n=n,d=d) for t in OP[:4] for d in ('forward','backward'))
    strings.extend(t.format(a='@') for t in QSTART+QGOAL)
    # All word types are covered by the teaching grammar.
    return {w:i+2 for i,w in enumerate(sorted(set(re.findall(r'[a-z]+|[^\w\s]',' '.join(strings)))))}
VOC=vocabulary(); MAXLEN=24
@dataclass(frozen=True)
class Utterance:
    text:str
    roster:tuple

@dataclass(frozen=True)
class Clause(Utterance):
    label:str
    regime:str

def examples(seed,split,n):
    rng=random.Random(seed);out=[]
    for i in range(n):
        ns=names(rng,split);a,b=rng.sample(ns,2);role=LABELS[i%len(LABELS)];regime=('seen','combo')[i//len(LABELS)%2]
        if role=='reject':
            v,p,k=PRED[rng.choice(tuple(PRED))];ids=(0,1,2,3) if split=='train' else (0,1,2,4);text=NEG[rng.choice(ids)].format(a=a,b=b,v=v,p=p,n=k)
        elif role[0] in PRED and role[1:] in ('12','21'):
            rel=role[0];v,p,k=PRED[rel];choices=[j for j in fact_ids(rel,split,regime) if str(FACT[j][1])==role[1:]];tid=rng.choice(choices);text=FACT[tid][0].format(a=a,b=b,v=v,p=p,n=k)
        else:text,_=query_text(role,a,rng,regime)
        out.append(Clause(text,ns,role,regime))
    rng.shuffle(out);return out

def encode(text,roster):
    ts,ms=tokens(text,roster)
    if '@' in text or not ts or len(ts)>MAXLEN or any(t not in VOC for t in ts):return None,ms
    return [VOC[t] for t in ts]+[0]*(MAXLEN-len(ts)),ms

class Parser(nn.Module):
    def __init__(self,ordered=True,width=64):
        super().__init__();self.ordered=ordered;self.embed=nn.Embedding(len(VOC)+2,width,padding_idx=0)
        if ordered:
            self.pos=nn.Parameter(torch.randn(MAXLEN,width)*.02);self.net=nn.TransformerEncoder(nn.TransformerEncoderLayer(width,4,width*2,dropout=0,batch_first=True,norm_first=True),2,enable_nested_tensor=False)
        else:self.net=nn.Sequential(nn.Linear(width,width),nn.GELU(),nn.Linear(width,width))
        self.out=nn.Sequential(nn.LayerNorm(width),nn.Linear(width,len(LABELS)))
    def forward(self,x):
        mask=x==0;h=self.embed(x)
        if self.ordered:h=self.net(h+self.pos,src_key_padding_mask=mask)
        else:h=self.net(h)
        return self.out((h*~mask.unsqueeze(-1)).sum(1)/(~mask).sum(1,keepdim=True).clamp_min(1))

FRAMES=('reject','fact','start','goal','op')
ORDERS=('none','12','21','f','i')
RELS=('R','S','G')
def factors(label):
    if label in ('reject','start','goal'):return FRAMES.index(label),0,-1
    if label[1:] in ('12','21'):return 1,ORDERS.index(label[1:]),RELS.index(label[0])
    return 4,ORDERS.index(label[1:]),RELS.index(label[0])

class FactorizedParser(nn.Module):
    """Learn predicate identity, frame and role order separately. Explicit
    predicate POS lexicon selects lexical tokens and neutralizes their identity
    in syntax; the relation type itself is predicted by a neural head."""
    def __init__(self,width=64):
        super().__init__();v=len(VOC)+2
        self.lex=nn.Embedding(v,width,padding_idx=0)
        self.rel=nn.Sequential(nn.Linear(width,width),nn.GELU(),nn.LayerNorm(width),nn.Linear(width,len(RELS)))
        mapping=torch.arange(v);predicate=torch.zeros(v,dtype=torch.bool)
        for words in PRED.values():
            for i,w in enumerate(words):mapping[VOC[w]]=v+i;predicate[VOC[w]]=True
        self.register_buffer('syntax_map',mapping);self.register_buffer('predicate',predicate)
        self.syn=nn.Embedding(v+3,width,padding_idx=0);self.pos=nn.Parameter(torch.randn(MAXLEN,width)*.02)
        self.net=nn.TransformerEncoder(nn.TransformerEncoderLayer(width,4,width*2,dropout=0,batch_first=True,norm_first=True),2,enable_nested_tensor=False)
        self.frame=nn.Sequential(nn.LayerNorm(width),nn.Linear(width,len(FRAMES)))
        self.order=nn.Sequential(nn.LayerNorm(width),nn.Linear(width,len(ORDERS)))
        self.register_buffer('frame_ids',torch.tensor([factors(l)[0] for l in LABELS]));self.register_buffer('order_ids',torch.tensor([factors(l)[1] for l in LABELS]));self.register_buffer('rel_ids',torch.tensor([factors(l)[2] for l in LABELS]))
    def heads(self,x):
        mask=x==0;keep=~mask.unsqueeze(-1);den=keep.sum(1).clamp_min(1);pm=self.predicate[x].unsqueeze(-1)
        r=self.rel((self.lex(x)*pm).sum(1)/pm.sum(1).clamp_min(1))
        h=self.net(self.syn(self.syntax_map[x])+self.pos,src_key_padding_mask=mask);h=(h*keep).sum(1)/den
        return self.frame(h),self.order(h),r
    def forward(self,x):
        f,o,r=self.heads(x);return f[:,self.frame_ids]+o[:,self.order_ids]+r.log_softmax(-1)[:,self.rel_ids.clamp_min(0)]*(self.rel_ids>=0)
    def loss(self,x,y):
        f,o,r=self.heads(x);ids=self.rel_ids[y];valid=ids>=0
        return F.cross_entropy(f,self.frame_ids[y])+F.cross_entropy(o,self.order_ids[y])+(F.cross_entropy(r[valid],ids[valid]) if valid.any() else r.sum()*0)

def make_parser(name):
    return FactorizedParser() if name=='factorized' else Parser(name=='ordered')

def tensorize(rows,d):
    good=[(i,encode(q.text,q.roster)[0]) for i,q in enumerate(rows)];good=[(i,x) for i,x in good if x is not None]
    return [i for i,x in good],torch.tensor([x for i,x in good],dtype=torch.long,device=d).reshape(-1,MAXLEN)

@torch.no_grad()
def predict(model,rows,d,threshold=0.,batch=256):
    rows=[Utterance(q.text,q.roster) for q in rows];model.eval();inds,x=tensorize(rows,d);out=[('reject',0.) for _ in rows]
    for off in range(0,len(inds),batch):
        probs=model(x[off:off+batch]).softmax(-1)
        if not torch.isfinite(probs).all():raise FloatingPointError('nonfinite semantic scores')
        scores,idx=probs.max(-1)
        for i,k,s in zip(inds[off:off+batch],idx.tolist(),scores.tolist()):
            role=LABELS[k];_,ms=tokens(rows[i].text,rows[i].roster)
            count=2 if role[1:] in ('12','21') else 1 if role in ('start','goal') else 0
            if s<threshold or (role!='reject' and (len(ms)!=count or (count==2 and ms[0]==ms[1]))):role='reject'
            out[i]=(role,s)
    return out

def score(rows,pred):
    s=defaultdict(Counter)
    for q,(label,confidence) in zip(rows,pred):
        for k in ('all',q.regime,q.label):
            z=s[k];z['total']+=1;z['correct']+=label==q.label;z['reject']+=label=='reject';z['wrong_accept']+=label!='reject' and label!=q.label;z['false_accept_unknown']+=q.label=='reject' and label!='reject'
    return {k:dict(v) for k,v in s.items()}

def train(name,trainrows,dev,d,steps,seed):
    torch.manual_seed(seed);model=make_parser(name).to(d);opt=torch.optim.AdamW(model.parameters(),lr=.002,weight_decay=.01);rng=random.Random(seed)
    ii,x=tensorize(trainrows,d);assert len(ii)==len(trainrows);y=torch.tensor([LABELS.index(q.label) for q in trainrows],device=d);best=None;best_score=(-1,-1);log=[];t=time.perf_counter()
    for step in range(1,steps+1):
        model.train();inds=rng.choices(range(len(trainrows)),k=64);loss=model.loss(x[inds],y[inds]) if name=='factorized' else F.cross_entropy(model(x[inds]),y[inds]);opt.zero_grad(set_to_none=True);loss.backward();nn.utils.clip_grad_norm_(model.parameters(),1.,error_if_nonfinite=True);opt.step()
        if step%128==0 or step==steps:
            s=score(dev,predict(model,dev,d,.8));rank=(s['all']['correct'],-s['all']['wrong_accept']);log.append(dict(step=step,loss=float(loss.detach()),dev=s));print('TRAIN',name,step,rank,flush=True)
            if rank>best_score:best_score=rank;best={k:v.detach().cpu().clone() for k,v in model.state_dict().items()}
    model.load_state_dict(best);model.eval();r9.sync(d);return model,log,time.perf_counter()-t

@dataclass(frozen=True)
class Document:
    id:str
    roster:tuple
    sentences:tuple

# No gold role/graph in document. Labels produced separately for audit only.
def render(q,seed,regime,split='exam'):
    rng=random.Random(seed);ns=names(rng,split);nm=dict(zip(SYMBOLS,ns));sent=[];gold=[]
    for rel,a,b in q.typed:
        t,l,_=fact_text(rel,nm[a],nm[b],rng,split,regime);sent.append(t);gold.append(l)
    for a,b in q.graph:
        t,l,_=fact_text('G',nm[a],nm[b],rng,split,regime);sent.append(t);gold.append(l)
    t,l=query_text('start',nm[q.start],rng,regime);sent.append(t);gold.append(l)
    for rel,direction in q.operations:
        t,l=query_text(rel+('f' if direction=='forward' else 'i'),None,rng,regime);sent.append(t);gold.append(l)
    t,l=query_text('goal',nm[q.goal],rng,regime);sent.append(t);gold.append(l)
    return Document(q.group,ns,tuple(sent)),tuple(gold)

def compile_doc(doc,labels):
    if len(labels)!=len(doc.sentences):raise ValueError('clause length')
    typed=[];graph=[];ops=[];start=[];goal=[]
    for text,label in zip(doc.sentences,labels):
        _,ms=tokens(text,doc.roster)
        if label=='reject' or label not in LABELS:return None
        if label[1:] in ('12','21'):
            if len(ms)!=2 or ms[0]==ms[1]:return None
            a,b=ms if label[1:]=='12' else ms[::-1]
            if label[0]=='G':graph.append((a,b))
            else:typed.append((label[0],a,b))
        elif label in ('start','goal'):
            if len(ms)!=1:return None
            (start if label=='start' else goal).append(ms[0])
        else:
            if ms:return None
            ops.append((label[0],'forward' if label[1]=='f' else 'inverse'))
    if len(start)!=1 or len(goal)!=1 or not 1<=len(ops)<=15 or not typed or not graph:return None
    if len(set(typed))!=len(typed) or len(set(graph))!=len(graph):return None
    # Explicit task-domain structural checks, no teacher comparisons.
    for rel in ('R','S'):
        e=[(a,b) for t,a,b in typed if t==rel]
        if not e or len({a for a,b in e})!=len(e) or len({b for a,b in e})!=len(e):return None
    return r9.Input(doc.id,tuple(typed),tuple(graph),start[0],tuple(ops),goal[0],'language',len(SYMBOLS),'text')

def same_input(a,b):
    return a is not None and (a.typed,a.graph,a.start,a.operations,a.goal)==(b.typed,b.graph,b.start,b.operations,b.goal)

def parse_docs(model,docs,d,threshold):
    flat=[Utterance(s,doc.roster) for doc in docs for s in doc.sentences];pred=predict(model,flat,d,threshold);out=[];off=0
    for doc in docs:
        p=pred[off:off+len(doc.sentences)];off+=len(p);out.append((compile_doc(doc,[x[0] for x in p]),p))
    return out

def execute(models,pubs,seed,mode,d,bs):
    if not pubs:return []
    # Store only compiled contexts; retrieve using exact synthetic episode keys.
    # No semantic key inference or teacher payload. Separate query fields retained.
    j=r10.Journal();kf=r10.KeyFactory(seed);keys=[]
    for i,p in enumerate(pubs):
        key=kf.key();keys.append(key);j.append(r10.Record(str(i),1,key,p.typed,p.graph))
    if len(pubs)>=2:
        idx=r10.Index(j.active());records=[idx.exact_get(k) for k in keys]
    else:records=j.active() # singleton journal, exact ID
    pubs=[r9.Input(p.group,r.typed,r.graph,p.start,p.operations,p.goal,p.family,p.size,p.order) for p,r in zip(pubs,records)]
    tr,inj=r9.initial(models['core'],pubs,mode,seed,d,bs);rr=r9.repair(models['core'],models['verifier'],pubs,tr,'top4',15,r9.REF['verifier_threshold'],d,bs)
    pred,steps,reasons,calls=r9.route(models['core'],models['head'],models['controller'],pubs,rr,'learned',15,r9.REF['thresholds']['learned'],d,bs)
    return [dict(initial_trace=t,injected=i,trace=r['trace'],prediction=p,graph_steps=g,repair_steps=r['repair_steps']) for t,i,r,p,g in zip(tr,inj,rr,pred,steps)]

def pipeline(models,parsers,rows,seed,d,bs):
    output=[];summary={}
    for regime in ('seen','combo','novel'):
        rendered=[render(q,seed+i,regime) for i,q in enumerate(rows)];docs=[doc for doc,_ in rendered]
        parsed={name:parse_docs(m,docs,d,.8) for name,m in parsers.items()};parsed['oracle']=[(r9.public(q),[]) for q in rows]
        for name,results in parsed.items():
            for mode in ('clean','single'):
                r9.sync(d);reset_mem(d);t=time.perf_counter();active=[i for i,(p,_) in enumerate(results) if p is not None];runs=dict(zip(active,execute(models,[results[i][0] for i in active],seed,mode,d,bs)));stats=Counter(total=len(rows))
                for i,(q,docgold,(p,labels)) in enumerate(zip(rows,rendered,results)):
                    doc,gold=docgold;valid=same_input(p,q);r=runs.get(i);abstain=r is None or r['prediction']==r9.r006.ABSTAIN;path_ok=r is not None and r['trace']==[r9.IDX[s] for s in q.expected_trace];joint=valid and path_ok and r['prediction']==q.distance
                    x=dict(regime=regime,policy=name,mode=mode,document=asdict(doc),gold_roles=gold,labels=labels,parse_exact=valid,parse_accepted=p is not None,compiled=asdict(p) if p is not None else None,expected_trace=q.expected_trace,expected_distance=q.distance,joint_correct=joint,abstained=abstain,wrong=not joint and not abstain,run=r)
                    output.append(x);stats['parse_exact']+=valid;stats['parse_accepted']+=p is not None;stats['joint_correct']+=joint;stats['abstained']+=abstain;stats['wrong']+=x['wrong'];stats['wrong_parse_accepted']+=p is not None and not valid
                r9.sync(d);key=regime+'/'+name+'/'+mode;summary[key]=dict(stats,seconds=time.perf_counter()-t,memory=mem(d));print('PIPE',key,stats,flush=True)
    return summary,output

def unsupported_probes(seed):
    rng=random.Random(seed);rows=[]
    for i in range(128):
        ns=names(rng,'stress');a,b=rng.sample(ns,2);v,p,n=PRED[rng.choice(tuple(PRED))]
        if i%4==0:text=f'{a} visits {b}.'
        elif i%4==1:text=f'{a} {v} outsider.'
        elif i%4==2:text=f'{a} {v} {a}.'
        else:text=f'from {a} to {b} the {n} link does not go.'
        rows.append(Clause(text,ns,'reject','unsupported'))
    return rows

def normalized_patterns(rows):
    return len({tokens(q.text,q.roster)[0] for q in rows})

def history():
    m=REF['manifest']
    if m['sources']!=r10.sources() or m['checkpoints']!=r9.REF['checkpoints'] or not all(v['pass_all'] for v in REF['verdicts']):raise ValueError('010 reference mismatch')
    used=r10.history()
    for i in range(m['replicas']):
        rows,used=r9.mixed_dataset(m['seed']+i*1000003,m['groups'],used)
        if digest([asdict(q) for q in rows])!=m['datasets'][i]:raise ValueError('010 dataset mismatch')
    return used

def sources():return {**r10.sources(),**{k:file_hash(ROOT/k) for k in ('nexus011.py','nexus011_reference.json')}}

def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--run',type=Path,default=Path('runs/NEXUS-011'));p.add_argument('--checkpoints',type=Path,default=Path('runs'));p.add_argument('--device',choices=('auto','cpu','cuda'),default='auto');p.add_argument('--small',action='store_true');p.add_argument('--audit-only',action='store_true');p.add_argument('--resume',action='store_true');p.add_argument('--seed',type=int,default=141301);p.add_argument('--steps',type=int,default=1024);p.add_argument('--groups',type=int,default=4);p.add_argument('--eval-batch',type=int,default=16);a=p.parse_args(argv)
    if min(a.steps,a.groups,a.eval_batch)<1:p.error('invalid sizes')
    d=device_for(a.device);setup(a.seed,d);models,hashes,c=r9.load_models(a,d)
    if a.audit_only:
        rows,_=r9.mixed_dataset(a.seed,1,set());doc,gold=render(rows[0],a.seed,'seen');assert same_input(compile_doc(doc,gold),rows[0]);m=Parser().to(d);assert len(parse_docs(m,[doc],d,0))==1;print('AUDIT PASS',asdict(c),sum(p.numel() for p in m.parameters()),flush=True);return
    ban=history();used=set(ban);exams=[]
    for i in range(2):rows,used=r9.mixed_dataset(a.seed+1000+i*1000003,a.groups,used);exams.append(rows)
    trainrows=examples(a.seed+1,'train',8192);dev=examples(a.seed+2,'dev',1040);examclauses=[examples(a.seed+3+i*1000003,'exam',2080)+unsupported_probes(a.seed+9000+i*1000003) for i in range(2)]
    root=a.run;cfg=dict(seed=a.seed,steps=a.steps,groups=a.groups,eval_batch=a.eval_batch,small=a.small,device=str(d),torch=str(torch.__version__),model=asdict(c),checkpoints=hashes,sources=sources(),historical_excluded=len(ban),datasets=[digest([asdict(q) for q in x]) for x in [trainrows,dev,*examclauses,*exams]],threshold=.8,primary='factorized',pilot_seed=141201,normalized_patterns=[normalized_patterns(x) for x in [trainrows,dev,*examclauses]]);cfg=json.loads(json.dumps(cfg))
    if a.resume:
        if json.loads((root/'manifest.json').read_text())!=cfg:raise ValueError('resume configuration differs')
    else:root.mkdir(parents=True,exist_ok=False);write_json(root/'manifest.json',cfg)
    parsers={};training={}
    for name in ('bag','ordered','factorized'):
        folder=root/name;folder.mkdir(exist_ok=True);cp=folder/'selected.pt';sp=folder/'training.json'
        if cp.exists() and sp.exists():
            s=json.loads(sp.read_text())
            if s['sha256']!=file_hash(cp):raise ValueError('parser checkpoint hash mismatch')
            model=make_parser(name).to(d);model.load_state_dict(load(cp)['model']);model.eval()
        else:
            model,log,secs=train(name,trainrows,dev,d,a.steps,a.seed);save(cp,dict(model=model.state_dict(),vocab=VOC,labels=LABELS,architecture=name));s=dict(log=log,seconds=secs,sha256=file_hash(cp),parameters=sum(p.numel() for p in model.parameters()),dev=score(dev,predict(model,dev,d,.8)));write_json(sp,s)
        parsers[name]=model;training[name]=s
    summaries=[]
    for i,rows in enumerate(exams):
        folder=root/f'exam_{i}';folder.mkdir(exist_ok=True);sp=folder/'summary.json';dp=folder/'predictions.jsonl';cl=folder/'clauses.jsonl'
        if all(x.exists() for x in (sp,dp,cl)):
            s=json.loads(sp.read_text())
            if s['prediction_hash']!=file_hash(dp) or s['clauses_hash']!=file_hash(cl):raise ValueError('exam hash mismatch')
            summaries.append(s);continue
        clause_records=[];clause_scores={}
        for name,m in parsers.items():
            rr=examclauses[i];pr=predict(m,rr,d,.8);clause_scores[name]=score(rr,pr);clause_records.extend(dict(policy=name,**asdict(q),prediction=p,confidence=c) for q,(p,c) in zip(rr,pr))
        r9.jsonl(cl,clause_records);pipe,records=pipeline(models,parsers,rows,a.seed+i*1000003,d,a.eval_batch);r9.jsonl(dp,records)
        # Predeclared gates on factorized parser; diagnostic novel syntax and controls excluded.
        z=clause_scores['factorized'];checks=dict(clause_accuracy_98=z['all']['correct']>=.98*z['all']['total'],unknown_false_accept_zero=z['reject']['false_accept_unknown']==0)
        for regime in ('seen','combo'):
            for mode in ('clean','single'):
                k=regime+'/'+mode;v=pipe[regime+'/factorized/'+mode];o=pipe[regime+'/oracle/'+mode];checks['oracle_95_'+k]=o['joint_correct']>=.95*o['total'];checks['joint_90_'+k]=v['joint_correct']>=.90*v['total'];checks['no_wrong_'+k]=v['wrong']==0
        s=dict(clauses=clause_scores,pipeline=pipe,checks=checks,pass_all=all(checks.values()),prediction_hash=file_hash(dp),clauses_hash=file_hash(cl),predictions=len(records),clause_predictions=len(clause_records));write_json(sp,s);summaries.append(s)
    for k,sha in hashes.items():
        if file_hash(a.checkpoints/r9.CHECKPOINTS[k])!=sha:raise RuntimeError('core checkpoint changed '+k)
    write_json(root/'summary.json',dict(training=training,exams=summaries,pass_all=all(x['pass_all'] for x in summaries),note='Controlled English clause parsing; factorized kind/order with explicit predicate POS lexicon; explicit roster and segmentation; grammar-generated train/dev/exam; unseen predicate-construction pairs, not general NLP. Novel syntax diagnostic includes OOV rejection. Frozen core. Small uses random core. No exam-based selection.'))
    report=root.parent/f'{root.name}_report_{time.strftime("%Y%m%d_%H%M%S")}_{time.time_ns()%1000000000:09d}.zip'
    with zipfile.ZipFile(report,'x',zipfile.ZIP_DEFLATED) as z:
        for f in sorted(root.rglob('*.json*')):z.write(f,f.relative_to(root))
        for k in sources():z.write(ROOT/k,'source/'+k)
    print('REPORT',report,flush=True)
if __name__=='__main__':main()
