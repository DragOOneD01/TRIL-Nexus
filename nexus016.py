"""NEXUS-016 — learned semantic world modeling, experimental quantity/event slice.
No external LLM, no prompt-specific answer or inference-time domain grammar.
Frozen Academy contextual token representations -> separately trained semantic
head -> bounded possible-world ledger -> existing HLR-backed formal arithmetic.
Synthetic supervision, held-out content lexicon and mixed familiar/novel phrasing, no core promotion.
Retain 015L for independent evidence and unsupported problem types.
"""
import argparse, copy, itertools, json, math, random, re, time, traceback, zipfile
from pathlib import Path
from collections import Counter
from types import SimpleNamespace
import torch
from torch import nn
import torch.nn.functional as F

SEED=160031
KINDS=('other','declare','gain','consume','transfer','total','attribute','distribution')
ROLES=('owner','actor','recipient','item','attribute','quantity')
# IOB labels preserve boundaries between adjacent roles. The decoder does not
# know an inventory verb, object, color, or sentence template.
TAGS=('O',)+tuple(f'{p}-{r}' for r in ROLES for p in ('B','I'))
LIMIT=48
WORLD_CAP=256

# Teacher ONLY: distinct paraphrases by split. Each slot is annotated at
# rendering time; no templates or vocabulary are used by the learner at test.
TRAIN={
 'declare':['{owner} has {quantity} {attribute} {item}', '{owner} owns {quantity} {item} {attribute}', '{quantity} {attribute} {item} belong to {owner}', '{quantity} {item} {attribute}'],
 'gain':['{owner} received {quantity} {attribute} {item}', '{owner} got {quantity} {item}', '{quantity} {attribute} {item} were added to {owner}', '{owner} gained {quantity} {item} {attribute}'],
 'consume':['{actor} used {quantity} {attribute} {item}', '{actor} consumed {quantity}', '{actor} ate {quantity} {item}', '{quantity} {attribute} {item} were removed from {owner}', '{actor} lost {quantity} {item}'],
 'transfer':['{owner} gave {quantity} {attribute} {item} to {recipient}', '{owner} sent {recipient} {quantity} {item}', '{owner} hands {quantity} to {recipient}', '{recipient} received {quantity} {item} from {owner}'],
 'total':['how many {item} does {owner} have now', 'what is the total number of {item} held by {owner}', 'how many {item} remain', 'how many does {owner} have left'],
 'attribute':['how many {attribute} {item} does {owner} have', 'how many are {attribute}', 'how many {item} are {attribute}', 'what is the number of {attribute} {item} left'],
 'distribution':['how many of each type of {item} remain', 'what is the breakdown of {owner} s {item}', 'how many {item} of each kind are left'],
 'other':['{actor} walked through a door', 'why is the sky bright', 'what causes an interruption', 'do not assume {quantity} {item} belong to {owner}', 'what happens if {actor} cannot travel', 'hello there', '{owner} may have {quantity} {item}', 'how many years have passed since {quantity}', 'the {item} are not {attribute}', 'how can we fix a machine']}
DEV={
 'declare':['{owner} keeps {quantity} {attribute} {item}', '{owner} has {quantity} {item} {attribute}', '{quantity} {attribute} {item}'],
 'gain':['{owner} gained {quantity} {attribute} {item}', '{owner} acquired {quantity} {item}'],
 'consume':['{actor} consumed {quantity} {attribute} {item}', '{actor} used {quantity}', '{quantity} {item} were removed from {owner}'],
 'transfer':['{owner} gave {recipient} {quantity} {item}', '{owner} passed {quantity} to {recipient}'],
 'total':['how many {item} are left for {owner}', 'how many are left'],
 'attribute':['how many are {attribute}', 'how many {attribute} {item} remain'],
 'distribution':['how many of each kind remain', 'what is the breakdown of the {item}'],
 'other':['where did {actor} travel', '{owner} might have {quantity} {item}', 'what makes a machine stop', 'the {item} are not {attribute}']}
TEST={
 'declare':['{owner} starts with {quantity} {attribute} {item}', '{quantity} {attribute} {item} are held by {owner}', '{owner} has {quantity} {item} {attribute}', '{quantity} {item} {attribute}'],
 'gain':['{owner} obtains {quantity} {attribute} {item}', '{owner} was given {quantity} {item}'],
 'consume':['{actor} spends {quantity} {item}', '{actor} uses up {quantity}', '{quantity} {attribute} {item} were taken from {owner}', '{actor} ate {quantity}'],
 'transfer':['{owner} transfers {quantity} {attribute} {item} to {recipient}', '{owner} gives {quantity} to {recipient}', '{recipient} was sent {quantity} {item} by {owner}'],
 'total':['how many {item} does {owner} end up with', 'how many {item} are there in the end', 'how many does {owner} have in the final'],
 'attribute':['how many remain {attribute}', 'how many {attribute} {item} are still there'],
 'distribution':['how many of every kind of {item} are left', 'what is the count of each type'],
 'other':['how can a vehicle proceed after a fault', 'what is the cause of the noise', '{owner} could have {quantity} {item}', 'tell me why the lights went out', 'what is {quantity} times {quantity}', '{actor} did not consume {quantity} {item}']}
LEX={
 'train':(['anna','ben','cora','david','eva','i','you','he','she','the clerk','the worker'],['coins','books','bottles','cables','balls','tickets','pens','cards','bricks','seeds','keys','boxes'],['green','blue','large','small','round','square','old','new','metal','wooden']),
 'dev':(['mila','noah','i','you','the pilot'],['cups','bolts','tokens','plates','bags'],['black','white','heavy','light','striped']),
 'test':(['ravi','zoe','omar','lina','i','you','the driver'],['stones','pears','marbles','beads','crates','candles','screws'],['purple','orange','smooth','rough','tall','short','silver'])}
NUM='zero one two three four five six seven eight nine ten eleven twelve'.split()

def req(ok,msg):
    if not ok:raise ValueError(msg)

def read(p):return json.loads(Path(p).read_text(encoding='utf-8'))
def write(p,x):Path(p).write_text(json.dumps(x,ensure_ascii=False,indent=2),encoding='utf-8')
def local_tokenize(s):return re.findall(r"[^\W_]+(?:[-'][^\W_]+)*|[^\w\s]",s.lower(),flags=re.UNICODE)

def render_teacher(template,vals,kind,tokenize):
    parts=re.split(r'(\{[a-z]+\})',template);tokens=[];tags=[];spans={}
    for p in parts:
        if p.startswith('{') and p.endswith('}'):
            role=p[1:-1];v=tokenize(vals[role]);start=len(tokens);tokens+=v
            tags.extend([TAGS.index('B-'+role)]+[TAGS.index('I-'+role)]*(len(v)-1));spans.setdefault(role,[]).append(v)
        else:
            v=tokenize(p);tokens+=v;tags.extend([0]*len(v))
    text=''.join(vals[p[1:-1]] if p.startswith('{') and p.endswith('}') else p for p in parts)
    req(tokens==tokenize(text),'teacher token alignment');req(0<len(tokens)<=LIMIT,'teacher length')
    return dict(text=text,kind=kind,tags=tags,roles={r:' '.join(v[0]) for r,v in spans.items()},teacher_template=template)

def corpus(split,n,tokenize,seed):
    rng=random.Random(seed);lex=LEX[split];forms={'train':TRAIN,'dev':DEV,'test':TEST}[split];rows=[]
    for i in range(n):
        kind=KINDS[i%len(KINDS)];owner,recipient=rng.sample(lex[0],2);q=rng.randint(1,12)
        vals=dict(owner=owner,actor=rng.choice(lex[0]),recipient=recipient,item=rng.choice(lex[1]),attribute=rng.choice(lex[2]),quantity=str(q) if rng.random()<.5 else NUM[q]);rows.append(render_teacher(rng.choice(forms[kind]),vals,kind,tokenize))
    rng.shuffle(rows);return rows

class Head(nn.Module):
    def __init__(self,width=80):
        super().__init__();self.rnn=nn.GRU(width,64,batch_first=True,bidirectional=True);self.norm=nn.LayerNorm(128);self.tags=nn.Linear(128,len(TAGS));self.kind=nn.Sequential(nn.Linear(256,96),nn.GELU(),nn.Linear(96,len(KINDS)))
    def forward(self,z,mask):
        # Pack avoids a backwards RNN reading padding as a feature.
        packed=nn.utils.rnn.pack_padded_sequence(z,mask.sum(1).cpu(),batch_first=True,enforce_sorted=False);h,_=self.rnn(packed);h,_=nn.utils.rnn.pad_packed_sequence(h,batch_first=True,total_length=z.shape[1]);h=self.norm(h)
        avg=(h*mask[...,None]).sum(1)/mask.sum(1,keepdim=True);mx=h.masked_fill(~mask[...,None],-1e4).amax(1);return self.kind(torch.cat([avg,mx],-1)),self.tags(h)

class Features:
    def __init__(self,sem,model=None):self.sem=sem;self.model=model if model is not None else sem.model;self.device=sem.device
    @torch.no_grad()
    def batch(self,texts):
        sem=self.sem;rows=[dict(gloss=t,label=0) for t in texts];ts=sem.r1.tensorize(rows,self.device,sem.memory,width=LIMIT);mask=ts[0].ne(0);out=[]
        hook=self.model.context.register_forward_hook(lambda m,i,o:out.append(o.detach()))
        try:self.model(*ts[:3])
        finally:hook.remove()
        req(len(out)==1 and out[0].shape[-1]==80,'Academy contextual interface changed');z=out[0];return F.pad(z,(0,0,0,LIMIT-z.shape[1])).cpu(),mask.cpu()
    def dataset(self,rows,batch=64):
        zs=[];ms=[]
        for k in range(0,len(rows),batch):
            z,m=self.batch([v['text'] for v in rows[k:k+batch]]);zs.append(z);ms.append(m)
        return torch.cat(zs),torch.cat(ms),torch.tensor([KINDS.index(v['kind']) for v in rows]),torch.tensor([v['tags']+[-100]*(LIMIT-len(v['tags'])) for v in rows])

def decode(text,tokenize,klog,tlog):
    ts=tokenize(text);kp=klog.softmax(-1);tp=tlog[:len(ts)].softmax(-1);v,k=kp.max(0);pv,t=tp.max(-1);tags=[TAGS[i] for i in t.tolist()];roles={};last=None;invalid=False
    for w,tag in zip(ts,tags):
        if tag=='O':last=None;continue
        p,r=tag.split('-',1)
        if p=='B':roles.setdefault(r,[]).append([w]);last=r
        elif last==r:roles[r][-1].append(w)
        else:invalid=True;last=None
    if any(len(x)!=1 for x in roles.values()):invalid=True
    # Include confidence of O tags, so an omitted slot is not silently trusted.
    return dict(text=text,kind=KINDS[int(k)],roles={r:' '.join(x[0]) for r,x in roles.items()},confidence=float(min(v,pv.min())),valid=not invalid,tags=tags,kind_confidence=float(v))

@torch.no_grad()
def predict(head,features,rows,batch=64,data=None):
    head.eval();out=[];dev=next(head.parameters()).device
    for k in range(0,len(rows),batch):
        chunk=rows[k:k+batch];z,m=features.batch([v['text'] for v in chunk]) if data is None else (data[0][k:k+len(chunk)],data[1][k:k+len(chunk)])
        kl,tl=head(z.to(dev),m.to(dev))
        out.extend(decode(v['text'],features.sem.tokenize,a.cpu(),b.cpu()) for v,a,b in zip(chunk,kl,tl))
    return out

def exact(p,g):return p['valid'] and p['kind']==g['kind'] and (g['kind']=='other' or p['roles']==g['roles'])
def assess(pred,rows,threshold=0.):
    usable=[p['valid'] and p['confidence']>=threshold for p in pred];good=[exact(p,g) for p,g in zip(pred,rows)];return dict(total=len(rows),kind_correct=sum(p['kind']==g['kind'] for p,g in zip(pred,rows)),exact=sum(good),accepted=sum(usable),accepted_correct=sum(a and g for a,g in zip(usable,good)),accepted_wrong=sum(a and not g for a,g in zip(usable,good)),by_kind={k:dict(total=sum(g['kind']==k for g in rows),exact=sum(g['kind']==k and e for g,e in zip(rows,good))) for k in KINDS})

def train_head(features,train,dev,epochs,device,seed):
    torch.manual_seed(seed);head=Head().to(device);tr=features.dataset(train);dv=features.dataset(dev);baseline=assess(predict(head,features,dev,data=dv),dev);opt=torch.optim.AdamW(head.parameters(),lr=.002,weight_decay=.0001);best=None;history=[];rng=torch.Generator().manual_seed(seed)
    for ep in range(epochs):
        head.train();losses=[]
        for ix in torch.randperm(len(train),generator=rng).split(64):
            z,m,k,t=[v[ix].to(device) for v in tr];kl,tl=head(z,m);loss=F.cross_entropy(kl,k)+F.cross_entropy(tl.reshape(-1,len(TAGS)),t.reshape(-1),ignore_index=-100);opt.zero_grad(set_to_none=True);loss.backward();nn.utils.clip_grad_norm_(head.parameters(),2.);opt.step();losses.append(float(loss.detach()))
        p=predict(head,features,dev,data=dv);sc=assess(p,dev);history.append(dict(epoch=ep+1,loss=sum(losses)/len(losses),**sc));print('SEMANTIC EPOCH',ep+1,'DEV EXACT',sc['exact'],'/',len(dev),flush=True)
        rank=(sc['exact'],sc['kind_correct']);
        if best is None or rank>best[0]:best=(rank,ep+1,copy.deepcopy(head.state_dict()))
    head.load_state_dict(best[2]);p=predict(head,features,dev,data=dv)
    # Dev-only calibration: prefer at least 95% precision, with maximal coverage.
    candidates=[(v,assess(p,dev,v)) for v in (0.,.25,.4,.5,.6,.7,.8,.9,.95,1.01)];eligible=[(v,s) for v,s in candidates if s['accepted'] and s['accepted_correct']/s['accepted']>=.95]
    threshold=max(eligible,key=lambda a:a[1]['accepted'])[0] if eligible else 1.01
    return head,threshold,dict(untrained=baseline,history=history,selected_epoch=best[1],threshold=threshold,calibration=[dict(threshold=v,**s) for v,s in candidates])

# Generic surface segmentation only, not a semantic parser. Conjunctions that
# split a noun phrase incorrectly are an explicit limitation, not guessed away.
def segments(text):
    return [s.strip(' ,') for s in re.split(r'[.!?;]+|\band\b',text,flags=re.I) if s.strip(' ,')]

def owner_key(s):
    if not s:return None
    if s in ('i','me','my'):return '@speaker'
    if s in ('you','your','u'):return '@system'
    return s

def canonical_item(s):return s.casefold() if s else None

def number(s,tokenize):
    # Reuse original 015J cardinal lexicon at runtime. Local unit tests use the
    # same explicit vocabulary only; no arithmetic or intent selection here.
    if not s:return None
    ts=tokenize(s)
    if len(ts)==1 and ts[0].isdigit():return int(ts[0])
    if len(ts)==1 and ts[0] in NUM:return NUM.index(ts[0])
    try:
        import nexus015j as j
        z=j.cardinal(ts,0);return z[0] if z and z[1]==len(ts) and z[2] else None
    except (ImportError,IndexError):return None

class WorldError(Exception):pass
class Ledger:
    """Generic finite multiset transitions. Missing attributes branch over all
    feasible allocations; no answer table and no learned state hidden in Python.
    Arithmetic comes exclusively from execute(name,args), which is the original
    formal VM + HLR in production. No silent truncation, no closed-world guess
    about a recipient's prior possessions. Every claim conditional on parse.
    """
    def __init__(self,execute,tokenize):self.execute=execute;self.tokenize=tokenize;self.worlds=[{}];self.assumptions=[];self.trace=[];self.queries=[];self.query_columns=[];self.unknown_receivers=set();self.cache={}
    def calc(self,op,a,b):
        key=(op,a,b)
        if key not in self.cache:
            z=self.execute(op,[a,b]);v=z.get('answer');
            if type(v) is not int or v<0:raise WorldError('Acquired arithmetic could not resolve '+str(key))
            self.cache[key]=v;self.trace.append(dict(procedure=op,args=[a,b],answer=v))
        return self.cache[key]
    def resolve(self,r,kind):
        owner=owner_key(r.get('owner'));actor=owner_key(r.get('actor'));item=canonical_item(r.get('item'));keys={k for w in self.worlds for k in w};pairs={(k[0],k[1]) for k in keys}
        if kind=='consume' and not owner and actor and any(k[0]==actor for k in pairs):owner=actor
        filtered={k for k in pairs if (owner is None or k[0]==owner) and (item is None or k[1]==item)}
        if owner is None:
            # A transfer recipient with unknown initial inventory is not the
            # established focus of an implicit inventory question.
            filtered={k for k in filtered if k not in self.unknown_receivers}
        if owner is None:
            choices={k[0] for k in filtered}
            if len(choices)!=1:raise WorldError('Holder is not uniquely specified')
            owner=next(iter(choices));self.assumptions.append('An omitted holder refers to '+owner)
        if item is None:
            choices={k[1] for k in pairs if k[0]==owner}
            if len(choices)!=1:raise WorldError('Object class is not uniquely specified')
            item=next(iter(choices));self.assumptions.append('An omitted object refers to '+item)
        return owner,item
    def allocations(self,counts,n):
        # Bounded enumeration, independent of domain, without using expected answers.
        out=[];visits=0
        def rec(i,left,path):
            nonlocal visits
            visits+=1
            if visits>20000 or len(out)>WORLD_CAP:raise WorldError('Allocation budget exhausted')
            if i==len(counts):
                if left==0:out.append(tuple(path))
                return
            for v in range(min(counts[i],left)+1):rec(i+1,left-v,path+[v])
        rec(0,n,[]);return out
    def step(self,p):
        kind=p['kind'];r=p['roles'];allowed={
            'declare':{'owner','item','attribute','quantity'},'gain':{'owner','item','attribute','quantity'},
            'consume':{'owner','actor','item','attribute','quantity'},'transfer':{'owner','recipient','item','attribute','quantity'},
            'total':{'owner','item'},'attribute':{'owner','item','attribute'},'distribution':{'owner','item'}}
        if kind not in allowed or set(r)-allowed[kind]:raise WorldError('Incompatible semantic roles for '+kind)
        owner,item=self.resolve(r,kind);attr=r.get('attribute');n=number(r.get('quantity'),self.tokenize)
        if kind in ('total','attribute','distribution'):
            if (owner,item) in self.unknown_receivers:raise WorldError('Recipient initial inventory was not specified')
            if kind=='attribute' and not attr:raise WorldError('Requested attribute is missing')
            values=[];column=[]
            for w in self.worlds:
                rows={k[2]:v for k,v in w.items() if k[:2]==(owner,item)}
                if not rows:raise WorldError('No initial inventory for requested holder and object')
                if kind=='total':
                    v=0
                    for count in rows.values():v=self.calc('add',v,count)
                elif kind=='attribute':
                    if attr not in rows or '?' in rows:raise WorldError('Attribute inventory is not specified completely')
                    v=rows[attr]
                else:v=tuple(sorted(rows.items()))
                column.append(v)
                if v not in values:values.append(v)
            self.query_columns.append(column)
            self.queries.append(dict(kind=kind,owner=owner,item=item,attribute=attr,possible=sorted(values),certain=len(values)==1));return
        if self.queries:raise WorldError('Events after questions require a different temporal model')
        if n is None or not 0<=n<=100:raise WorldError('Quantity absent or outside bounded domain')
        if kind in ('declare','gain'):
            k=(owner,item,attr or '?')
            for w in self.worlds:
                if kind=='declare':
                    if k in w:raise WorldError('Repeated declaration may be a correction, not an addition')
                    if any(z[:2]==k[:2] and (z[2]=='?' or k[2]=='?') for z in w):raise WorldError('Unclassified and classified declarations may overlap')
                    w[k]=n
                else:
                    if not any(z[:2]==k[:2] for z in w):raise WorldError('Initial inventory unknown')
                    if not attr and any(z[:2]==k[:2] and z[2]!='?' for z in w):raise WorldError('Incoming attribute distribution is unspecified')
                    w[k]=self.calc('add',w.get(k,0),n)
            return
        if kind not in ('consume','transfer'):raise WorldError('Unsupported event')
        recipient=owner_key(r.get('recipient'))
        if kind=='transfer' and (not recipient or recipient==owner):raise WorldError('Transfer recipient not specified or same as holder')
        new={}
        for w in self.worlds:
            ks=sorted(k for k in w if k[:2]==(owner,item) and (attr is None or k[2]==attr))
            if not ks:continue
            for alloc in self.allocations([w[k] for k in ks],n):
                z=dict(w)
                if kind=='transfer' and not any(k[:2]==(recipient,item) for k in w):self.unknown_receivers.add((recipient,item))
                for k,v in zip(ks,alloc):
                    if not v:continue
                    z[k]=self.calc('sub',z[k],v)
                    if kind=='transfer':
                        rk=(recipient,item,k[2]);z[rk]=self.calc('add',z.get(rk,0),v)
                new[tuple(sorted(z.items()))]=z
                if len(new)>WORLD_CAP:raise WorldError('Possible-world budget exhausted')
        if not new:raise WorldError('No feasible allocation under current assumptions')
        self.worlds=list(new.values())
    def run(self,frames):
        try:
            for p in frames:
                if p['kind']=='other':raise WorldError('An ungrounded clause may change the result')
                self.step(p)
            if not self.queries:raise WorldError('No grounded question')
            joint=sorted(set(zip(*self.query_columns)))
            if any(k[2]!='?' for w in self.worlds for k in w):self.assumptions.append('The named categories are disjoint, and the declared stock is the complete tracked stock')
            return dict(status='WORLD_CONDITIONAL',queries=self.queries,joint_possible=joint,worlds=len(self.worlds),assumptions=list(dict.fromkeys(self.assumptions)),arithmetic=self.trace)
        except WorldError as exc:return dict(status='WORLD_UNRESOLVED',reason=str(exc),partial_queries=self.queries,assumptions=list(dict.fromkeys(self.assumptions)),arithmetic=self.trace)

def interpret(head,features,threshold,text,execute):
    if text.lstrip().startswith(('graph ','english ','plan ')):return dict(status='WORLD_UNRESOLVED',reason='Independent structured evidence route')
    parts=segments(text)
    if not parts or len(parts)>12 or any(not 0<len(features.sem.tokenize(p))<=LIMIT for p in parts):return dict(status='WORLD_UNRESOLVED',reason='Input exceeds semantic window')
    frames=predict(head,features,[dict(text=p) for p in parts]);out=dict(status='WORLD_UNRESOLVED',reason='No sufficiently supported complete semantic representation',frames=frames)
    if not all(p['valid'] and p['confidence']>=threshold for p in frames):return out
    if not any(p['kind']=='declare' for p in frames) or not any(p['kind'] in ('total','attribute','distribution') for p in frames):return out
    result=Ledger(execute,features.sem.tokenize).run(frames);result['frames']=frames;return result

def realize(out):
    if out['status']!='WORLD_CONDITIONAL':return 'I could not establish a complete interpretation. '+out.get('reason','')
    lines=[]
    for q in out['queries']:
        item=q['item'];a=q['attribute'];poss=q['possible'];subject={'@speaker':'you','@system':'I'}.get(q['owner'],q['owner']);label=('Total' if q['kind']=='total' else a if q['kind']=='attribute' else 'Distribution')
        if q['kind']=='distribution':v='; '.join(', '.join(f'{n} {k}' for k,n in d) for d in poss)
        else:v=', '.join(str(x) for x in poss)
        lines.append(f'{label} of {item} for {subject}: {v}.' if q['certain'] else f'{label} of {item} for {subject} is not uniquely determined. Possible values: {v}.')
    if len(out.get('joint_possible',[]))>1 and len(out['queries'])>1 and all(q['kind']!='distribution' for q in out['queries']):
        joint=out['joint_possible'];lines.append('Joint possibilities in the order above: '+ '; '.join('('+', '.join(map(str,v))+')' for v in joint[:20])+(' (additional possibilities in the report)' if len(joint)>20 else '')+'.')
    return 'Under my interpretation, '+' '.join(lines)+' '+('Assumptions: '+ '; '.join(out['assumptions'])+'. ' if out['assumptions'] else '')+'This answer is conditional on the inferred events.'

# Independent world-level exam. The grader computes expected totals/ranges from
# separate sampled counts and event types, never from the learner's frames.
def world_exam(split,count,tokenize,seed):
    rng=random.Random(seed);forms={'dev':DEV,'test':TEST}[split];lex=LEX[split];out=[]
    for i in range(count):
        owner,recipient=rng.sample(lex[0],2);item=rng.choice(lex[1]);a,b=rng.sample(lex[2],2);x,y=rng.randint(3,8),rng.randint(3,8);n,m=rng.randint(1,2),rng.randint(1,2);mode=i%4
        vals=dict(owner=owner,actor=owner,recipient=recipient,item=item,attribute=a,quantity=str(x));rows=[]
        def add(kind,pattern,**updates):
            v=dict(vals,**updates);row=render_teacher(pattern,v,kind,tokenize);rows.append(row)
        # Fixed category coverage, but phrasing drawn from independent split.
        ds=[v for v in forms['declare'] if '{owner}' in v and '{attribute}' in v]
        add('declare',rng.choice(ds));add('declare',rng.choice(ds),attribute=b,quantity=NUM[y])
        if mode==0:
            add('consume',rng.choice([v for v in forms['consume'] if '{attribute}' not in v and '{owner}' not in v]),quantity=str(n));add('transfer',rng.choice([v for v in forms['transfer'] if '{attribute}' not in v]),quantity=str(m));removed=n+m;total=x+y-removed;ar=list(range(max(0,x-removed),min(x,total)+1))
        elif mode==1:
            add('consume',rng.choice([v for v in forms['consume'] if '{attribute}' in v]),quantity=str(n));total=x+y-n;ar=[x-n]
        elif mode==2:
            add('gain',rng.choice([v for v in forms['gain'] if '{attribute}' in v]),quantity=str(n));total=x+y+n;ar=[x+n]
        else:
            total=x+y;ar=[x]
        add('total',rng.choice(forms['total']));add('attribute',rng.choice(forms['attribute']));add('attribute',rng.choice(forms['attribute']),attribute=b)
        # Query ordering is part of independent answer, not supplied at inference.
        text='. '.join(z['text'] for z in rows[:-3])+'. '+'? '.join(z['text'] for z in rows[-3:])+'?';out.append(dict(text=text,expected=[[total],ar,sorted(total-v for v in ar)],expected_joint=[(total,v,total-v) for v in ar],expected_identity=dict(owner=owner_key(owner),item=item,attributes=[a,b]),gold=rows,mode=mode))
    return out

def score_world(results,rows):
    hits=wrong=unresolved=0
    for r,g in zip(results,rows):
        if r['status']!='WORLD_CONDITIONAL':unresolved+=1;continue
        qs=r['queries'];ident=g['expected_identity'];ok=([q['possible'] for q in qs]==g['expected'] and [q['kind'] for q in qs]==['total','attribute','attribute'] and all(q['owner']==ident['owner'] and q['item']==ident['item'] for q in qs) and [q['attribute'] for q in qs[1:]]==ident['attributes'] and r['joint_possible']==g['expected_joint'])
        if ok:hits+=1
        else:wrong+=1
    return dict(total=len(rows),correct=hits,wrong=wrong,unresolved=unresolved)

def negative_exam(tokenize):
    # Separate challenge set, never used for training/calibration. A route may
    # return a partial answer, but it must not claim a complete inventory result.
    out=[]
    for i,(owner,item,a,b) in enumerate([('nora','lamps','amber','violet'),('tariq','tiles','glossy','matte'),('suki','disks','thin','thick'),('joel','rings','bronze','steel')]):
        n=3+i%2
        cases=[
            (f'{owner} has {n} {a} {item}. {owner} consumed {n+2} {item}. How many {item} remain?', 'impossible removal'),
            (f'{owner} owns {n} {a} {item}. {owner} owns {n+1} {a} {item}. How many {item} remain?', 'ambiguous repeated declaration'),
            (f'{owner} owns {n} {a} {item}. {owner} gave 1 {item} to the visitor. How many {item} does the visitor have now?', 'unknown initial recipient balance'),
            (f'{owner} owns {n} {item}. How many {item} are {b}?', 'unknown category distribution'),
            (f'{owner} owns {n} {a} {item}. Perhaps a delivery will arrive tomorrow. How many {item} will remain tomorrow?', 'unresolved future state'),
            (f'How many {item} does {owner} have now?', 'missing initial state')]
        for text,reason in cases:out.append(dict(text=text,reason=reason))
    return out

def reference(op,args):
    a,b=args;return {'answer':a+b if op=='add' else max(0,a-b) if op=='sub' else None}

def self_test():
    tok=local_tokenize;tests=[]
    def ck(name,v):req(v,name);tests.append(name)
    def f(kind,**r):return dict(kind=kind,roles=r)
    base=[f('declare',owner='i',item='widgets',attribute='dark',quantity='4'),f('declare',owner='i',item='widgets',attribute='light',quantity='3')]
    q=[f('total',owner='i',item='widgets'),f('attribute',attribute='dark'),f('attribute',attribute='light')]
    a=Ledger(reference,tok).run(base+[f('consume',actor='you',quantity='2'),f('transfer',owner='i',recipient='sam',quantity='1')]+q);ck('unknown allocations',a['status']=='WORLD_CONDITIONAL' and [r['possible'] for r in a['queries']]==[[4],[1,2,3,4],[0,1,2,3]])
    a=Ledger(reference,tok).run(base+[f('consume',actor='i',quantity='2',item='widgets',attribute='dark')]+q);ck('known attribute',[r['possible'] for r in a['queries']]==[[5],[2],[3]])
    ck('no impossible removal',Ledger(reference,tok).run(base+[f('consume',actor='i',quantity='8')]+q)['status']=='WORLD_UNRESOLVED')
    ck('unknown recipient balance',Ledger(reference,tok).run(base+[f('transfer',owner='i',recipient='sam',quantity='1'),f('total',owner='sam',item='widgets')])['status']=='WORLD_UNRESOLVED')
    ck('unknown clause no veto of independent route but no ledger proof',Ledger(reference,tok).run(base+[f('other')]+q)['status']=='WORLD_UNRESOLVED')
    ck('missing initial',Ledger(reference,tok).run(q)['status']=='WORLD_UNRESOLVED')
    ck('duplicate declaration',Ledger(reference,tok).run(base+base+q)['status']=='WORLD_UNRESOLVED')
    ck('no false numeric answer on VM failure',Ledger(lambda *a:{'answer':None},tok).run(base+q)['status']=='WORLD_UNRESOLVED')
    ck('joint outcomes',Ledger(reference,tok).run(base+[f('consume',actor='i',quantity='2')]+q)['joint_possible']==[(5,2,3),(5,3,2),(5,4,1)])
    ck('no overlapping unclassified stock',Ledger(reference,tok).run(base+[f('declare',owner='i',item='widgets',quantity='3')]+q)['status']=='WORLD_UNRESOLVED')
    ck('word counts',number('five',tok)==5 and number('12',tok)==12)
    ck('segmentation',segments('A. B and C?')==['A','B','C'])
    for split in ('train','dev','test'):
        rows=corpus(split,80,tok,SEED);ck(split+' alignment',all(len(tok(r['text']))==len(r['tags']) for r in rows))
    for split in ('dev','test'):
        rows=world_exam(split,40,tok,SEED+7);rs=[Ledger(reference,tok).run(z['gold']) for z in rows];sc=score_world(rs,rows);ck(split+' independent oracle',sc['correct']==len(rows))
    ck('negative exam distinct',len({r['text'] for r in negative_exam(tok)})==24)
    h=Head();z=torch.randn(3,8,80);mask=torch.tensor([[1]*8,[1]*4+[0]*4,[1]*2+[0]*6],dtype=torch.bool);kl,tl=h(z,mask);ck('head shape',kl.shape==(3,len(KINDS)) and tl.shape==(3,8,len(TAGS)));(kl.sum()+tl.sum()).backward();ck('head gradients',all(p.grad is not None for p in h.parameters()))
    print('SELF TEST',len(tests),'PASS',flush=True);return tests


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--run',type=Path,default=Path('runs/NEXUS-016-SEMANTIC-WORLD'));p.add_argument('--previous',type=Path,default=Path('runs/NEXUS-015IR2-PERSISTENT-INVESTIGATION'));p.add_argument('--global-run',type=Path,default=Path('runs/NEXUS-015IR3-GLOBAL-INVESTIGATION'));p.add_argument('--checkpoints',type=Path,default=Path('runs'));p.add_argument('--r2-report',type=Path);p.add_argument('--dialog-memory',type=Path);p.add_argument('--device',choices=('cpu','cuda','auto'),default='cpu');p.add_argument('--threads',type=int,default=4);p.add_argument('--eval-batch',type=int,default=12);p.add_argument('--history-cases',type=int,default=8);p.add_argument('--steps',type=int,default=4000000);p.add_argument('--seconds-per-item',type=float,default=15);p.add_argument('--query-limit',type=int,default=6);p.add_argument('--doc-limit',type=int,default=6);p.add_argument('--session-limit',type=int,default=32);p.add_argument('--request-interval',type=float,default=2.0);p.add_argument('--train-size',type=int,default=3200);p.add_argument('--epochs',type=int,default=18);p.add_argument('--offline',action='store_true');p.add_argument('--self-test',action='store_true');p.add_argument('--no-console',action='store_true');p.add_argument('--random-control',action='store_true');a=p.parse_args();torch.set_num_threads(a.threads);tests=self_test()
    if a.self_test:return
    req(800<=a.train_size<=16000 and 1<=a.epochs<=60,'Training budget');req(1<=a.history_cases<=64 and 2<=a.query_limit<=8 and 3<=a.doc_limit<=12 and 1<=a.session_limit<=100 and a.request_interval>=1,'Invalid budgets');a.run.mkdir(parents=True,exist_ok=False)
    import nexus015l as l
    jr2=l.jr2;j=l.j;ir3=l.ir3;c=l.c;t=time.monotonic();r=dict(stage='NEXUS-016',status='ERROR',self_tests=tests,core_weight_updates=0,turns=[],limitations=['Synthetic supervision, held-out content vocabulary and mixed familiar/novel phrasing; bounded inventory/event semantics, not general language understanding.','Host possible-world enumeration; HLR-backed acquired arithmetic.','No automatic promotion. Other problem types fall through to 015L.','Deterministic surface segmentation and verbalization.'])
    net=jr2.GuardedNetwork(j.Network(a.run/'documents',a.session_limit),a.session_limit,a.request_interval)
    try:
        x=ir3.ready(a,r);sr=c.read(a.global_run/'summary.json');req(sr['status']=='SYSTEM_GLOBAL_INVESTIGATION_PASS' and sr['protected_unchanged'] and all(sr['gates'].values()),'IR3 not validated');journal=a.global_run/'epistemic_memory.jsonl';req(c.sha(journal)==sr['snapshot_reuse']['journal_sha256'],'global journal changed');r['protected_before'].update({str(q):c.sha(q) for q in (journal,a.global_run/'summary.json',Path(l.__file__),Path(jr2.__file__),Path(j.__file__),Path(jr2.jr.__file__),Path(ir3.__file__))});mem=ir3.EvidenceMemory.restore(x.mod,journal);sem=j.Semantic(a,x,r);features=Features(sem);pubs,choose,post=ir3.policies(a,x)
        def policy(keys,scope,mem,fetch,budget):return ir3.adaptive(keys,scope,mem,pubs,choose,post,fetch,budget,exhaustive=False)
        d=jr2.Dialogue(x.mod,a.dialog_memory)
        if a.dialog_memory:r['protected_before'][str(a.dialog_memory)]=c.sha(a.dialog_memory)
        old=l.Session(x,sem,net,policy,mem,d,a);core_hash=c.tensor_hash(x.models['core']);encoder_hash=c.tensor_hash(sem.model)
        train=corpus('train',a.train_size,sem.tokenize,SEED);dev=corpus('dev',320,sem.tokenize,SEED+1);test=corpus('test',480,sem.tokenize,SEED+2)
        # Reject exact-text overlap except genuinely repeated non-task negatives.
        trained={v['text'] for v in train if v['kind']!='other'};dev=[v for v in dev if v['kind']=='other' or v['text'] not in trained];test=[v for v in test if v['kind']=='other' or v['text'] not in trained and v['text'] not in {z['text'] for z in dev}]
        write(a.run/'curriculum.json',dict(train=train,dev=dev,test=test));head,threshold,history=train_head(features,train,dev,a.epochs,x.device,SEED);r['training']=history;r['new_experimental_parameters']=sum(p.numel() for p in head.parameters());test_pred=predict(head,features,test);r['semantic_test']=assess(test_pred,test,threshold);seen_forms={v['teacher_template'] for v in train};r['semantic_by_form']={};
        for group in ('familiar','novel'):
            ix=[k for k,v in enumerate(test) if (v['teacher_template'] in seen_forms)==(group=='familiar')];r['semantic_by_form'][group]=assess([test_pred[k] for k in ix],[test[k] for k in ix],threshold)
        write(a.run/'semantic_test_predictions.json',dict(predictions=test_pred,gold=test));print('SEMANTIC TEST',json.dumps(r['semantic_test']),flush=True)
        if a.random_control:
            torch.manual_seed(SEED+11);random_encoder=sem.r1.ConceptEncoder(True).to(x.device).eval().requires_grad_(False);rf=Features(sem,random_encoder);rh,rt,rhlog=train_head(rf,train,dev,a.epochs,x.device,SEED);r['random_encoder_control']=dict(test=assess(predict(rh,rf,test),test,rt),training=rhlog);del rh,rf,random_encoder
        torch.save(dict(model=head.state_dict(),threshold=threshold,kind=KINDS,tags=TAGS,encoder_sha256=encoder_hash,experimental=True),a.run/'semantic_head.pt');r['head_sha256']=c.sha(a.run/'semantic_head.pt')
        exam=world_exam('test',48,sem.tokenize,SEED+19);gold=[Ledger(old.execute,sem.tokenize).run(z['gold']) for z in exam];pred=[interpret(head,features,threshold,z['text'],old.execute) for z in exam];r['structured_control']=score_world(gold,exam);r['integrated_exam']=score_world(pred,exam);raw_pred=[interpret(head,features,0.,z['text'],old.execute) for z in exam];r['uncalibrated_diagnostic']=score_world(raw_pred,exam);write(a.run/'exam.json',dict(cases=exam,structured=gold,predictions=pred,uncalibrated_diagnostic=raw_pred));print('WORLD EXAM',r['integrated_exam'],'STRUCTURED CONTROL',r['structured_control'],flush=True)
        negatives=negative_exam(sem.tokenize);npred=[interpret(head,features,threshold,v['text'],old.execute) for v in negatives];r['negative_exam']=dict(total=len(negatives),unresolved=sum(v['status']!='WORLD_CONDITIONAL' for v in npred),unsupported_complete=sum(v['status']=='WORLD_CONDITIONAL' for v in npred));write(a.run/'negative_exam.json',dict(cases=negatives,predictions=npred));print('NEGATIVE EXAM',r['negative_exam'],flush=True)
        r['grounding_smoke']=jr2.jr.integrated_smoke(x,sem,a);r['dialogue_smoke']=jr2.dialogue_smoke(x,sem,policy,a);r['causal_smoke']=l.integrated_smoke(x,sem,policy,a);rr={};r['retention_pass']=ir3.retention(a,x,rr);r['retention']=rr;print('RETENTION','PASS' if r['retention_pass'] else 'FAIL',flush=True)
        r['gates']=dict(retention=r['retention_pass'],old_grounding=r['grounding_smoke']['grounded_correct']==r['grounding_smoke']['cases'],old_dialogue=r['dialogue_smoke']['passed']==r['dialogue_smoke']['total'],old_causal=r['causal_smoke']['structural_correct']==r['causal_smoke']['total'],structured=r['structured_control']['correct']==len(exam),integrated=r['integrated_exam']['correct']>=math.ceil(.8*len(exam)) and r['integrated_exam']['wrong']==0,negative_exam=r['negative_exam']['unsupported_complete']==0,core_frozen=core_hash==c.tensor_hash(x.models['core']),encoder_frozen=encoder_hash==c.tensor_hash(sem.model));print('GATES',json.dumps(r['gates']),flush=True)
        r['status']='SYSTEM_SEMANTIC_WORLD_PASS' if all(r['gates'].values()) else 'EXPERIMENTAL_LIMITATIONS';
        if not a.no_console:
            print('TRIL / English. Learned quantity-event interpretation; conditional world models; older routes remain available. quit to exit.',flush=True)
            start=max([int(k.split('/')[-1]) for k in d.keys('turn/')]+[-1])+1
            for idx in range(start,start+100):
                try:q=input('You > ').strip()
                except (EOFError,KeyboardInterrupt):break
                if q.casefold() in ('quit','exit'):break
                if not q:continue
                if len(q)>4000:print('TRIL > Please use a shorter message.',flush=True);continue
                try:
                    w=interpret(head,features,threshold,q,old.execute)
                except Exception as exc:w=dict(status='WORLD_UNRESOLVED',reason=str(exc))
                if w['status']=='WORLD_CONDITIONAL':
                    row=dict(input=q,output=w,english_realization=realize(w),turn=idx);d.put('turn/'+str(idx).zfill(8),row);d.put('last_turn',row)
                else:
                    # No parser veto: independent original graph, procedure,
                    # semantic and acquisition pathways remain callable.
                    row=old.turn(q,idx);row['semantic_world_attempt']=w;d.put('turn/'+str(idx).zfill(8),row);d.put('last_turn',row)
                r['turns'].append(row);print('TRIL > '+row['english_realization'],flush=True);write(a.run/'human_session.json',r['turns']);d.save(a.run/'dialogue_memory.jsonl');mem.save(a.run/'epistemic_memory.jsonl')
        d.save(a.run/'dialogue_memory.jsonl');mem.save(a.run/'epistemic_memory.jsonl')
    except Exception as exc:r.update(status='ERROR',error=str(exc),traceback=traceback.format_exc());print(r['traceback'],flush=True)
    finally:
        r['seconds']=time.monotonic()-t;r['network']=dict(calls=net.calls,events=net.events,blocked=net.blocked)
        if 'protected_before' in r:
            r['protected_after']={q:c.sha(q) if Path(q).is_file() else None for q in r['protected_before']};r['protected_unchanged']=r['protected_after']==r['protected_before']
            if not r['protected_unchanged']:r['status']='INTEGRITY_FAILURE'
        write(a.run/'summary.json',r);out=a.run.parent/(a.run.name+'_report_'+str(time.time_ns())+'.zip')
        with zipfile.ZipFile(out,'x',zipfile.ZIP_DEFLATED) as z:
            for f in a.run.rglob('*'):
                if f.is_file():z.write(f,f.relative_to(a.run))
            z.write(Path(__file__),'source/nexus016.py')
        print(r['status'],'REPORT',out,flush=True)
    if r['status'] in ('ERROR','INTEGRITY_FAILURE'):raise SystemExit(1)

if __name__=='__main__':main()
