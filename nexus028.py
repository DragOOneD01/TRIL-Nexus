"""NEXUS-028: Native Neural Linguistic Interface.
Bidirectional small attention transducer, copy attention, autoregressive
decoding, frozen Academy and full post-math IR3. No external LLM.
"""
import argparse, copy, hashlib, json, os, random, re, time, traceback, zipfile
from pathlib import Path
from collections import defaultdict, Counter
import torch
from torch import nn
import torch.nn.functional as F
import nexus027 as b
import nexus015j as j
import nexus015jr2 as jr
ir=b.ir
ROOT=Path(__file__).resolve().parent
NAME='NEXUS-028-NATIVE-NEURAL-LINGUISTIC'
R3RUN=Path('runs/NEXUS-027R3-CONTEXTUAL-SEMANTIC/1797510036993933800')
R3ZIP=Path('runs/NEXUS-027R3-CONTEXTUAL-SEMANTIC_report_1797510036993933800.zip')
R3HASH='730628bd6d6ca707f883391d921b3c4ca6410dcf2ffe71da5d0326796338d071'
CURRICULUM=ROOT/'nexus028_nlsl_curriculum.json'
CURRHASH='9bef16ca3c9d76becda0ea8367987da6540ad6320bc59c56707532a38fe61c7e'
SEED=280028
LIMIT=128
SPECIAL=['<pad>','<bos>','<eos>','<unk>','@forward','@reverse','@math','@class','@road','@fact','@ask','@value','@missing','@pair','@result','@distance','@unknown','@reject','@research','@term','@end']
def tokens(s):return re.findall(r'@[A-Za-z0-9_:]+|[A-Za-z]+(?:[-\'][A-Za-z]+)*|[0-9]+|[^\w\s]',s)
def htok(s):return int.from_bytes(hashlib.blake2s(s.encode(),digest_size=4).digest(),'little')%2048+1
def cp(s):return {'copy':str(s)}
def literal(seq):return [z['copy'] if isinstance(z,dict) else z for z in seq]
def op_token(op):return '@op:'+op
def row(mode,source,target,group,meta=None):
    return dict(mode=mode,source=[mode]+(tokens(source) if isinstance(source,str) else list(source)),target=list(target),group=group,meta=meta or {})
def digest(raw):return hashlib.sha256(raw).hexdigest()

def preflight(a,r):
    missing=[];different=[];expected={}
    for path,sha in ((b.IR2/'summary.json','d23725f9d2156014c625039b632f7650dcd168df763566fd28ab5f8c978c9e6f'),
                     (b.IR3/'summary.json','093ab8ad77a7c5acb7169c4b1f4344fdf7699f22465c61c2407f9029b12d8fe6')):
        expected[str(path)]=sha
        if path.is_file() and b.sha(path)==sha:
            s=ir.c.read(path);expected.update(s['protected_after'])
    for path,sha in expected.items():
        p=Path(path)
        if not p.is_file():missing.append(path)
        elif b.sha(p)!=sha:different.append(path)
    r['dependency_preflight']=dict(missing=missing,different=different,checked=len(expected))
    if missing or different:
        for p in missing:print('MISSING:',p,flush=True)
        for p in different:print('MODIFIED:',p,flush=True)
        raise RuntimeError('Historical dependency preflight failed; no training was performed')
    b.require(b.sha(CURRICULUM)==CURRHASH,'NLSL curriculum identity mismatch')

def parent(a,r,x):
    src=a.parent
    def read(name):
        if src.is_dir():return (src/name).read_bytes()
        with zipfile.ZipFile(src) as z:return z.read(name)
    raw=read('summary.json');b.require(digest(raw)==R3HASH,'R3 report identity mismatch')
    prev=json.loads(raw);b.require(prev['status']=='PARTIAL_ASSIMILATION' and all(prev['gates'].values()) and prev['protected_unchanged'],'R3 not eligible')
    folder=a.run/'parent';folder.mkdir()
    for f,h in prev['journal_hashes'].items():
        data=read(f);b.require(digest(data)==h,'R3 journal changed '+f);(folder/f).write_bytes(data)
        if src.is_dir():r['protected_before'][str(src/f)]=h
    r['protected_before'][str(src/'summary.json' if src.is_dir() else src)]=R3HASH if src.is_dir() else b.sha(src)
    return b.Lexicon(x.mod,x.mod.Journal.restore(folder/'language_memory_final.jsonl')),jr.Dialogue(x.mod,folder/'dialogue.jsonl'),folder,prev

def lexical(lex,x):
    pairs=[]
    for rr in lex.j.active():
        if rr.typed[0][0]=='verified':
            phrase=rr.graph[0][1];op=rr.typed[0][1]
            if op in x.mem and len(x.mem[op]['params'])==1:pairs.append((phrase,op))
    return sorted(set(pairs))
def plan_math(ops,v):
    return ['@math',*(op_token(op) for op in ops),'@value',cp(v) if v is not None else '@missing','@end']
def class_plan(facts,queries):
    return ['@class',*(z for a,c in facts for z in ('@fact',cp(a),cp(c))),*(z for c in queries for z in ('@ask',cp(c))),'@end']
def road_plan(edges,pair):
    return ['@road',*(z for a,c in edges for z in ('@fact',cp(a),cp(c))),'@ask',cp(pair[0]),cp(pair[1]),'@end']

def result_tokens(result):
    if result['status']=='MISSING_VALUE':return ['@result','@math','@missing']
    if result['status']!='ANSWER':return ['@result','@unknown']
    if result['kind']=='math':return ['@result','@math','@value',str(result['answer'])]
    if result['kind']=='road':return ['@result','@road','@distance',str(result['answer'])]
    return ['@result','@class',*(z for a,c in result['answer'] for z in ('@pair',a,c))]
def reverse_target(result):
    # Curriculum teacher / grader only. Not used to realize live answers.
    if result['status']=='MISSING_VALUE':return tokens('I need the value to calculate the result.')
    if result['status']!='ANSWER':return tokens('I do not have a supported answer.')
    if result['kind']=='math':return [*tokens('The result is'),cp(result['answer']),'.']
    if result['kind']=='road':return [*tokens('The distance is'),cp(result['answer']),'.']
    return [z for a,c in result['answer'] for z in (cp(a),'is',cp(c),'.')]

def make_curriculum(x,a,pairs,split):
    """Reuse actual 027 journal, archived 017R1 train/dev/exam split and
    controlled role-binding educational material. No semantic rule at runtime."""
    rng=random.Random(SEED+{'train':1,'dev':2,'exam':3}[split]);out=[]
    native=json.loads(CURRICULUM.read_text(encoding='utf-8-sig'))[split]
    # NLSL's failed weights are not loaded. Its source-authored text/graph pairs
    # are reused as curriculum, with independent split retained.
    for q in native:
        for text,edges in ((q['text'],q['edges']),(q['corrected_text'],q['correction'])):
            s=' '.join(text['sentences']+[text['question']])
            out.append(row('@forward',s,road_plan(edges,q['pair']),'nlsl_road',dict(edges=edges,pair=q['pair'])))
    # Wording pairs in the persistent journal; training and exam phrase-composition
    # inventories separated by deterministic hash, not numeric outputs.
    by=defaultdict(list)
    for phrase,op in pairs:by[op].append(phrase)
    keys=sorted(by);b.require(len(keys)>=2,'insufficient lexical memory')
    counts={'train':360,'dev':72,'exam':96}
    # Single phrases recur with disjoint operands; ordered phrase pairs are
    # partitioned by a stable hash; three-operation sequences are out-of-depth.
    combos=[(p,q) for p in pairs for q in pairs]
    partition=lambda q:int(hashlib.sha256(repr(q).encode()).hexdigest()[:8],16)%10
    allowed=[c for c in combos if (partition(c)<7 if split=='train' else partition(c)==7 if split=='dev' else partition(c)>=8)]
    b.require(bool(allowed),'empty composition split')
    bounds={'train':(1,16),'dev':(17,21),'exam':(22,27)}
    lo,hi=bounds[split]
    for k in range(counts[split]):
        pp=[rng.choice(pairs)] if k%4==0 else list(rng.choice(allowed))
        if split=='exam' and k%5==0:pp.append(rng.choice(pairs))
        phrases=[z[0] for z in pp];ops=[z[1] for z in pp]
        v=None if k%11==0 else rng.randint(lo,hi)
        if v is not None:
            # Teacher-side bounded test material, no derived result is supplied
            # to the forward model. Avoid runaway nested arithmetic under VM budget.
            probe=v
            for op in ops:
                probe=b.teacher(op,probe)
                if probe>4000:break
            if probe>4000:continue
        s=' '.join(phrases)
        if v is not None:
            s=(f'{s} for {v}',f'please {s} for {v}',f'for {v}, {s}')[k%3]
        elif k%2:s='please '+s
        out.append(row('@forward',s,plan_math(ops,v),'math',dict(ops=ops,value=v)))
    # Controlled general role-binding corpus; novel entity/category strings are
    # deliberately out of vocabulary in dev/exam, and reversed premises alter
    # answers. No human/robot answer or word-to-role rule in inference.
    n={'train':240,'dev':48,'exam':72}[split]
    labels=['person','machine','worker','artist','animal','vehicle','object','tool','plant','bird','pilot','device']
    names=list('ABCDEFGHIJKLMNOP')
    for k in range(n):
        size=2 if k%4 else 3
        ns=rng.sample(names,size) if split=='train' and k%2 else [f'{rng.choice("BCDFGHJKLMNPQRSTVWXYZ")}{rng.choice("aeiou")}{rng.choice("lmnrst")}{rng.choice("aeiou")}{rng.choice("bcdfghjklmnprstvwz")}' for _ in range(size)]
        if len(set(ns))!=size:continue
        cats=rng.sample(labels,size) if split=='train' else [f'{rng.choice("bcdfghjklmnprstvwz")}{rng.choice("aeiou")}{rng.choice("bcdfghjklmnprstvwz")}{rng.choice("aeiou")}{rng.choice("bcdfghjklmnprstvwz")}' for _ in range(size)]
        if len(set(cats))!=size:continue
        if split=='exam' and k==0:ns=['A','B'];cats=['human','robot'];size=2
        facts=list(zip(ns,cats));qs=rng.sample(cats,size if k%2 else 1)
        if split=='exam' and k==0:qs=list(cats)
        elif k%7==0 and split!='train':qs.append('unlisted')
        # Broad surface variants confined to curriculum. Pair-swapped
        # counterfactual has identical query and token multiset.
        for flip in range(2 if k%3==0 else 1):
            ff=facts if flip==0 else list(zip(ns,cats[1:]+cats[:1]))
            if k%3==0:s=', '.join(f'{u} is {v}' for u,v in ff)+'. '
            elif k%3==1:s='. '.join(f'{u} is a {v}' for u,v in ff)+'. '
            else:s='. '.join(f'{u} belongs to {v}' for u,v in ff)+'. '
            s+=' and '.join('who is '+c for c in qs)+'?'
            out.append(row('@forward',s,class_plan(ff,qs),'class',dict(facts=ff,queries=qs,pair_id=str(k),flip=flip)))
    # Source acquisition contract. Only query terms are emitted (copy),
    # never definitions or factual answers. Unknown terms do not require a
    # vocabulary entry. These are authored curriculum variants, not parser rules.
    for k in range({'train':90,'dev':20,'exam':30}[split]):
        term=(rng.choice(labels) if split=='train' and k%3==0 else ''.join(rng.choice('bcdfghjklmnprstvwz' if z%2==0 else 'aeiou') for z in range(5)))
        if k%4==0:term+=' '+rng.choice(['device','mechanism','object','system'])
        q=(f'what is a {term}?',f'what is {term}?',f'what are {term}?',f'define {term}',f'I saw a {term}. What is a {term}?')[k%5]
        out.append(row('@forward',q,['@research','@term',*(cp(t) for t in term.split()),'@end'],'research',dict(term=term)))
    # Response curriculum from native record shape, not original human prompt.
    # Actual native outputs are used at exam/runtime. Numeric surface examples
    # simply teach linguistic realization/copying, not arithmetic facts.
    for k in range({'train':160,'dev':24,'exam':32}[split]):
        value=rng.randint(0,500) if split=='train' else rng.randint(501,5000)
        rr=dict(status='ANSWER',kind='math' if k%2 else 'road',answer=value)
        out.append(row('@reverse',result_tokens(rr),reverse_target(rr),'reverse_numeric',rr))
        ns=rng.sample(names,2) if split=='train' else [''.join(rng.choice('bcdfghjklmnprstvwz' if z%2==0 else 'aeiou') for z in range(5)).capitalize() for _ in range(2)]
        cs=rng.sample(labels,2) if split=='train' else [''.join(rng.choice('bcdfghjklmnprstvwz' if z%2==0 else 'aeiou') for z in range(5)) for _ in range(2)]
        rr=dict(status='ANSWER',kind='class',answer=list(zip(ns,cs)))
        if k%3:rr['answer']=rr['answer'][:1]
        out.append(row('@reverse',result_tokens(rr),reverse_target(rr),'reverse_class',rr))
    for status in ('UNKNOWN','MISSING_VALUE'):
        rr=dict(status=status,kind='math');out.append(row('@reverse',result_tokens(rr),reverse_target(rr),'reverse_status',rr))
    # Deduplicate exact sequence examples. Different source strings with same
    # plan are legitimate linguistic variants; no exam is used in training.
    uniq={}
    for rr in out:
        if len(rr['source'])<=LIMIT and len(rr['target'])+1<=LIMIT:
            key=json.dumps([rr['source'],rr['target']],sort_keys=True)
            uniq.setdefault(key,rr)
    return list(uniq.values())

class Vocab:
    def __init__(self,rows,ops):
        extra=set(op_token(o) for o in ops)
        for r in rows:
            extra.update(s.casefold() for s in r['source'])
            extra.update(z.casefold() for z in r['target'] if isinstance(z,str))
        self.itos=SPECIAL+sorted(extra-set(SPECIAL));self.stoi={s:i for i,s in enumerate(self.itos)}
        self.n=len(self.itos)
    def sid(self,s):return self.stoi.get(s.casefold(),3)
    def target(self,r):
        ids=[]
        for z in r['target']:
            if isinstance(z,dict):
                val=z['copy'];ids.append(self.n+r['source'].index(val))
            else:ids.append(self.sid(z))
        return ids+[2]
    def output(self,ids,source):
        out=[]
        for i in ids:
            if i==2:break
            if i>=self.n:
                k=i-self.n
                if k>=len(source):raise ValueError('invalid copy pointer')
                out.append(cp(source[k]))
            else:out.append(self.itos[i])
        return out

class Transducer(nn.Module):
    """Small shared attention encoder and causal autoregressive decoder.
    Pointer logits address input tokens; unknown entities are not vocabulary
    classes. Academy summary is injected as frozen contextual side information."""
    def __init__(self,v,dim=96,academy_dim=96):
        super().__init__();self.v=v;self.dim=dim
        self.word=nn.Embedding(v,dim,padding_idx=0);self.hash=nn.Embedding(2049,dim,padding_idx=0)
        self.pos=nn.Embedding(LIMIT+1,dim);self.ac=nn.Linear(academy_dim,dim,bias=False)
        self.encoder=nn.TransformerEncoder(nn.TransformerEncoderLayer(dim,4,dim*2,0.05,batch_first=True,norm_first=True),2,enable_nested_tensor=False)
        self.decoder=nn.TransformerDecoder(nn.TransformerDecoderLayer(dim,4,dim*2,0.05,batch_first=True,norm_first=True),2)
        self.out=nn.Linear(dim,v);self.ptrq=nn.Linear(dim,dim,bias=False);self.ptrk=nn.Linear(dim,dim,bias=False)
    def encode(self,s,h,ac):
        pad=s.eq(0);pos=self.pos(torch.arange(s.shape[1],device=s.device))[None]
        raw=self.word(s)+self.hash(h)+pos
        return self.encoder(raw+self.ac(ac)[:,None],src_key_padding_mask=pad),pad
    def decode(self,mem,pad,y):
        pos=self.pos(torch.arange(y.shape[1],device=y.device))[None]
        base=self.word(y.clamp(max=self.v-1))
        idx=(y-self.v).clamp(0,mem.shape[1]-1)
        copyvec=mem.gather(1,idx[:,:,None].expand(-1,-1,self.dim))
        inp=torch.where(y[:,:,None]>=self.v,copyvec,base)+pos
        mask=torch.triu(torch.ones(y.shape[1],y.shape[1],device=y.device,dtype=torch.bool),1)
        d=self.decoder(inp,mem,tgt_mask=mask,tgt_key_padding_mask=y.eq(0),memory_key_padding_mask=pad)
        ptr=(self.ptrq(d)@self.ptrk(mem).transpose(1,2))/(self.dim**.5)
        ptr=ptr.masked_fill(pad[:,None],-1e4)
        return torch.cat((self.out(d),ptr),-1)
    def forward(self,s,h,ac,y):
        m,p=self.encode(s,h,ac);return self.decode(m,p,y)

def academy_features(sem,rows,device):
    out=torch.zeros(len(rows),96,dtype=torch.float32)
    if sem is None:return out,0
    ix=[];text=[]
    for i,r in enumerate(rows):
        if r['mode']!='@forward':continue
        s=' '.join(r['source'][1:])
        if 0<len(sem.tokenize(s))<=sem.r1.TOKENS:ix.append(i);text.append(s)
    with torch.inference_mode():
        for k in range(0,len(ix),32):
            _,v=sem.br3.vectors(sem.model,sem.br3.pack(sem.r1,text[k:k+32],device,sem.memory))
            out[ix[k:k+32]]=F.normalize(v.float(),dim=-1).cpu()
    return out,len(ix)

def batch(v,rows,ac,device):
    ss=[r['source'] for r in rows];targets=[v.target(r) for r in rows]
    L=max(map(len,ss));T=max(map(len,targets))
    s=torch.zeros(len(rows),L,dtype=torch.long);h=s.clone()
    y=torch.zeros(len(rows),T,dtype=torch.long);gold=y.clone()
    for i,(src,t) in enumerate(zip(ss,targets)):
        s[i,:len(src)]=torch.tensor([v.sid(k) for k in src]);h[i,:len(src)]=torch.tensor([htok(k) for k in src])
        y[i,:len(t)]=torch.tensor([1]+t[:-1]);gold[i,:len(t)]=torch.tensor(t)
    return s.to(device),h.to(device),ac.to(device),y.to(device),gold.to(device)

@torch.no_grad()
def generate(model,v,rows,ac,device,maxlen=80):
    model.eval();out=[]
    # Batch decoder retains distinct source lengths and valid pointer mask.
    for i in range(0,len(rows),16):
        rr=rows[i:i+16];s,h,aa,_,_=batch(v,[dict(r,target=[]) for r in rr],ac[i:i+16],device)
        m,pad=model.encode(s,h,aa);y=torch.ones(len(rr),1,dtype=torch.long,device=device);finished=[False]*len(rr);scores=[[] for _ in rr]
        for k in range(maxlen):
            p=F.log_softmax(model.decode(m,pad,y)[:,-1],dim=-1);ids=p.argmax(-1)
            for sidx,n in enumerate(ids.tolist()):
                if not finished[sidx]:scores[sidx].append(float(p[sidx,n].exp()))
                if n==2:finished[sidx]=True
            y=torch.cat((y,ids[:,None]),1)
            if all(finished):break
        for n,r in enumerate(rr):
            ids=y[n,1:].tolist()
            try:out.append(dict(tokens=v.output(ids,r['source']),terminated=2 in ids,confidence=min(scores[n],default=0.0)))
            except (IndexError,ValueError):out.append(dict(tokens=[],terminated=False,confidence=0.0))
    return out

def parse_plan(z,x):
    if not z['terminated']:raise ValueError('unterminated neural sequence')
    a=z['tokens'];i=0
    def take():
        nonlocal i
        if i>=len(a):raise ValueError('truncated plan')
        v=a[i];i+=1;return v
    def marker(s):
        if take()!=s:raise ValueError('expected '+s)
    def val():
        v=take()
        if not isinstance(v,dict) or not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9-]{0,30}',v.get('copy','')):raise ValueError('unbound copied argument')
        return v['copy']
    kind=take()
    if kind=='@math':
        ops=[]
        while i<len(a) and isinstance(a[i],str) and a[i].startswith('@op:'):
            op=take()[4:]
            if op not in x.mem or len(x.mem[op]['params'])!=1:raise ValueError('unavailable unary procedure')
            ops.append(op)
        if not 1<=len(ops)<=8:raise ValueError('bad procedure sequence')
        marker('@value')
        if i<len(a) and a[i]=='@missing':take();v=None
        else:
            t=val()
            if not t.isascii() or not t.isdigit() or len(t)>5:raise ValueError('unsupported natural-number operand')
            v=int(t)
        plan=dict(kind='math',ops=ops,value=v)
    elif kind=='@research':
        marker('@term');pieces=[]
        while i<len(a) and isinstance(a[i],dict):pieces.append(val())
        if not 1<=len(pieces)<=4:raise ValueError('bad research term')
        plan=dict(kind='research',term=' '.join(pieces).casefold())
    elif kind in ('@class','@road'):
        facts=[];queries=[]
        while i<len(a) and a[i]=='@fact':
            take();facts.append([val(),val()])
        while i<len(a) and a[i]=='@ask':
            take();queries.append([val(),val()] if kind=='@road' else val())
        if not 1<=len(facts)<=12 or not queries or (kind=='@road' and len(queries)!=1) or len(queries)>6:raise ValueError('bad graph size')
        plan=dict(kind=kind[1:],facts=facts,queries=queries)
    else:raise ValueError('unsupported protocol kind')
    marker('@end')
    if i!=len(a):raise ValueError('trailing tokens')
    return plan

def execute_plan(x,a,plan,graph_runner=None):
    """Native operations only. No answer lookup, no symbolic graph fallback.
    Class facts are conditional interlocutor evidence in typed disjoint namespaces."""
    graph_runner=graph_runner or (lambda q:ir.graph_command(json.dumps(q),x,a))
    kind=plan['kind']
    if kind=='math':
        if plan['value'] is None:return dict(status='MISSING_VALUE',kind=kind,answer=None,plan=plan)
        v=b.execute(x,tuple(plan['ops']),plan['value'],a)
        return dict(status='ANSWER' if v is not None else 'UNKNOWN',kind=kind,answer=v,plan=plan)
    if kind=='road':
        u,v=plan['queries'][0];edges=plan['facts']
        if u==v:return dict(status='UNKNOWN',kind=kind,answer=None,reason='same-node graph outside native protocol')
        if len(set(map(tuple,edges)))!=len(edges):edges=[list(q) for q in sorted(set(map(tuple,edges)))]
        try:z=graph_runner(dict(edges=edges,start=u,goal=v))
        except Exception as exc:return dict(status='UNKNOWN',kind=kind,answer=None,reason=str(exc),plan=plan)
        return dict(status='ANSWER' if z['status']=='ANSWER' else 'UNKNOWN',kind=kind,answer=z.get('distance'),native=z,plan=plan)
    # A heterogeneous binding graph; entities and class labels never collapse
    # because of a text collision. HLR is asked for each candidate binding.
    ents=list(dict.fromkeys(u for u,c in plan['facts']));cats=list(dict.fromkeys([c for u,c in plan['facts']]+plan['queries']))
    if len(ents)+len(cats)>16:return dict(status='UNKNOWN',kind=kind,answer=None,reason='native graph limit',plan=plan)
    em={v:'E'+str(k) for k,v in enumerate(ents)};cm={v:'C'+str(k) for k,v in enumerate(cats)}
    edges=[list(q) for q in sorted({(em[u],cm[c]) for u,c in plan['facts']})]
    answer=[];trace=[];missing=[]
    for c in plan['queries']:
        hits=[]
        for u in ents:
            try:res=graph_runner(dict(edges=edges,start=em[u],goal=cm[c]))
            except Exception as exc:res=dict(status='UNKNOWN',reason=str(exc))
            trace.append(dict(entity=u,category=c,native=res))
            if res.get('status')=='ANSWER' and res.get('distance')==1:hits.append(u)
        if not hits:missing.append(c)
        answer.extend([u,c] for u in hits)
    return dict(status='ANSWER' if answer and not missing else 'PARTIAL' if answer else 'UNKNOWN',kind=kind,answer=answer,unresolved_queries=missing,
       native_calls=trace,plan=plan,scope='Conditional on interlocutor-provided facts; no world-fact promotion.')

def reference(r):
    # Independent grade ONLY. No target labels or expected answers consumed by
    # the runtime. Archived road distances recomputed in grader, never runtime.
    m=r['meta'];k=r['group']
    if k=='research':return dict(kind='research',term=m['term'])
    if k=='math':
        v=m['value'];return dict(kind='math',status='MISSING_VALUE' if v is None else 'ANSWER',answer=None if v is None else b.grade(m['ops'],v))
    if k=='class':
        answer=[[u,c] for q in m['queries'] for u,c in m['facts'] if c==q]
        missing=[q for q in m['queries'] if not any(c==q for u,c in m['facts'])]
        return dict(kind='class',status='ANSWER' if answer and not missing else 'PARTIAL' if answer else 'UNKNOWN',answer=answer)
    if k=='nlsl_road':
        frontier=[m['pair'][0]];seen=set()
        for dist in range(16):
            if m['pair'][1] in frontier:return dict(kind='road',status='ANSWER',answer=dist)
            seen.update(frontier);frontier=list({v for u,v in m['edges'] if u in frontier}-seen)
        return dict(kind='road',status='ANSWER',answer=16)
    return m

def sample_balanced(rows,n):
    groups=defaultdict(list)
    for r in rows:groups[r['group']].append(r)
    return [r for k in sorted(groups) for r in groups[k][:n]]

def seq_correct(p,r):
    return p['terminated'] and literal(p['tokens'])==literal(r['target']) and all(not isinstance(t,dict) or isinstance(y,dict) for t,y in zip(r['target'],p['tokens']))
def fit(model,v,train,dev,ta,da,a,device):
    opt=torch.optim.AdamW(model.parameters(),lr=a.lr)
    rng=random.Random(SEED+11);groups=defaultdict(list)
    for i,r in enumerate(train):groups[r['group']].append(i)
    eval_ids=[]
    for r in sample_balanced(dev,5):eval_ids.append(dev.index(r))
    eval_rows=[dev[i] for i in eval_ids];eval_ac=da[eval_ids]
    best=None;best_score=(-1,-1.);trace=[];stale=0
    for step in range(1,a.updates+1):
        model.train();indices=[]
        for kk in range(a.batch):
            g=sorted(groups)[(step*a.batch+kk)%len(groups)];pool=groups[g]
            # Start with shorter examples; introduce all sequences by step 1/3.
            if step<a.updates//3:
                threshold=16+int(70*step/max(1,a.updates//3))
                short=[i for i in pool if len(train[i]['source'])<=threshold]
                if short:pool=short
            indices.append(rng.choice(pool))
        rr=[train[i] for i in indices]
        s,h,ac,y,t=batch(v,rr,ta[indices],device);logits=model(s,h,ac,y)
        loss=F.cross_entropy(logits.reshape(-1,logits.shape[-1]),t.reshape(-1),ignore_index=0)
        opt.zero_grad(set_to_none=True);loss.backward();nn.utils.clip_grad_norm_(model.parameters(),1.0);opt.step()
        if step==1 or step%a.eval_every==0 or step==a.updates:
            predicted=generate(model,v,eval_rows,eval_ac,device,maxlen=64)
            score=sum(seq_correct(z,r) for z,r in zip(predicted,eval_rows))
            # Dev-only autoregressive score; loss tie-breaker, no exam selection.
            k=(score,-float(loss.detach())); trace.append(dict(step=step,loss=float(loss.detach()),dev_exact=score,total=len(eval_rows)))
            print('EDUCATION',step,'loss',round(float(loss.detach()),4),'dev',score,'/',len(eval_rows),flush=True)
            if k>best_score:best_score=k;best={k:v.detach().cpu().clone() for k,v in model.state_dict().items()};stale=0
            else:stale+=1
            if stale>=4 and step>=a.eval_every*4:break
    b.require(best is not None,'no interface candidate')
    model.load_state_dict(best);model.eval()
    return trace

def neural(model,v,sem,source,mode,device):
    rows=[row(mode,source,[],'interactive')]
    if len(rows[0]['source'])>LIMIT:return dict(tokens=[],terminated=False,confidence=0,reason='sequence exceeds bound')
    features,_=academy_features(sem,rows,device)
    return generate(model,v,rows,features,device)[0]

def realize(model,v,sem,result,device):
    src=result_tokens(result);z=neural(model,v,sem,src,'@reverse',device)
    # Native result is authoritative. The generated realization may only
    # repeat dynamic payloads from the actual result, in their native order.
    expected=[s for s in src if not s.startswith('@')]
    emitted=[t['copy'] for t in z['tokens'] if isinstance(t,dict)]
    safe=z['terminated'] and emitted==expected and all(isinstance(t,dict) or (not t.startswith('@') and t not in ('<unk>','<bos>','<pad>')) for t in z['tokens'])
    z['copy_conserved']=safe;z['text']=' '.join(literal(z['tokens'])) if safe else None
    return z

def evaluate(model,v,sem,x,a,rows,ac,device):
    pp=generate(model,v,rows,ac,device);ablated=generate(model,v,rows,torch.zeros_like(ac),device)
    details=[];reverse_rows=[];reverse_indices=[]
    for rr,z,ab in zip(rows,pp,ablated):
        d=dict(group=rr['group'],meta=rr['meta'],source=rr['source'],proposal=z,interface_exact=seq_correct(z,rr),academy_zero_exact=seq_correct(ab,rr),gold_plan=rr['target'])
        if rr['mode']=='@forward':
            gold=reference(rr);d['expected']=gold
            try:
                plan=parse_plan(z,x)
                if rr['group']=='research':
                    d['native_contract']=plan;d['contract_only']=plan==gold
                    details.append(d);continue
                if plan['kind']=='research':raise ValueError('wrong contract for native task')
                res=execute_plan(x,a,plan);d['native']=res
                d['end_to_end']=all(res.get(k)==gold.get(k) for k in ('kind','status','answer'))
                # Neural response is conditioned solely on the actual native
                # result, never the source prompt or grader target.
                rz=row('@reverse',result_tokens(res),reverse_target(res),'realization')
                reverse_indices.append(len(details));reverse_rows.append(rz)
            except Exception as exc:d.update(end_to_end=False,error=str(exc))
        details.append(d)
    if reverse_rows:
        rp=generate(model,v,reverse_rows,torch.zeros(len(reverse_rows),96),device)
        for i,rr,z in zip(reverse_indices,reverse_rows,rp):
            expected=[w for w in rr['source'][1:] if not w.startswith('@')]
            copied=[t['copy'] for t in z['tokens'] if isinstance(t,dict)]
            details[i]['realization']=z
            details[i]['realization_exact']=seq_correct(z,rr)
            details[i]['realization_copy_conserved']=z['terminated'] and copied==expected
    summary={}
    for group in sorted({z['group'] for z in details}):
        rows=[z for z in details if z['group']==group]
        summary[group]=dict(total=len(rows),interface_exact=sum(z['interface_exact'] for z in rows),
           academy_zero_exact=sum(z['academy_zero_exact'] for z in rows),end_to_end=sum(z.get('end_to_end',False) for z in rows),
           realization_exact=sum(z.get('realization_exact',False) for z in rows),bidirectional_correct=sum(z.get('end_to_end',False) and z.get('realization_exact',False) for z in rows),contract_only=sum(z.get('contract_only',False) for z in rows))
    pairs=defaultdict(list)
    for z in details:
        if z['group']=='class':pairs[z['meta']['pair_id']].append(z)
    paired=[r for r in pairs.values() if len(r)==2]
    summary['counterfactual']=dict(total=len(paired),both_correct=sum(all(z.get('end_to_end',False) for z in r) for r in paired))
    return summary,details

def console(model,v,sem,x,a,dialogue,research=None):
    history=[]
    print('TRIL neural interface. Unknown grammar is an unverified hypothesis. native: <formal expression> | graph <JSON> | quit',flush=True)
    while True:
        try:text=input('You > ').strip()
        except (EOFError,KeyboardInterrupt):break
        if text.lower()=='quit':break
        if not text:continue
        try:
            if text.startswith('graph '):res=ir.graph_command(text[6:],x,a);out=dict(independent_native=res)
            elif text.startswith('native:'):out=dict(independent_native=ir.command(text[7:],x.mem,x.nt,x.select,a.steps,a.seconds_per_item))
            elif text.startswith('english '):out=dict(independent_native=ir.english_command(text[8:],x,a))
            elif text.startswith('research:') and research is not None:
                term=text[9:].strip()
                if not re.fullmatch(r'[A-Za-z]+(?:[ -][A-Za-z]+){0,5}',term):raise ValueError('provide public concept term')
                out=dict(independent_acquisition=research.definition('what is '+term+'?',term.casefold(),allow_online=not a.offline))
            else:
                native=ir.command(text,x.mem,x.nt,x.select,a.steps,a.seconds_per_item)
                if native['status'] in ('ANSWER','OK','ABSTAIN'):
                    out=dict(independent_native=native);print('TRIL > '+json.dumps(out,ensure_ascii=False),flush=True);history.append(dict(text=text,output=out));continue
                z=neural(model,v,sem,text,'@forward',x.device)
                plan=parse_plan(z,x)
                if plan['kind']=='research':
                    if research is None:raise ValueError('source acquisition unavailable')
                    # Neural hypothesis routes the existing R3 acquisition and
                    # contextual assimilation. Source result is attributed, not
                    # generated by the response decoder.
                    import nexus027r3 as r3
                    res=research.definition(text,plan['term'],allow_online=not a.offline)
                    out=dict(proposal=plan,source_result=r3.concise(res),interpretation='Unverified query proposal; existing attributed source assessment')
                    dialogue.put('028/proposal/'+str(len(history)),dict(text=text,plan=plan,source_result=res))
                    print('TRIL > '+json.dumps(out,ensure_ascii=False),flush=True);history.append(dict(text=text,output=out));continue
                res=execute_plan(x,a,plan)
                # Store exactly attributed proposal/result, never confirmed facts.
                dialogue.put('028/proposal/'+str(len(history)),dict(text=text,plan=plan,native=res))
                render=realize(model,v,sem,res,x.device)
                out=dict(proposal=plan,native_status=res['status'],native_answer=res.get('answer'),response_candidate=render['text'] if res['status'] in ('ANSWER','MISSING_VALUE') else None,interpretation='Unverified linguistic proposal; result conditional on this interpretation',copy_conserved=render['copy_conserved'],confidence=z['confidence'])
            print('TRIL > '+json.dumps(out,ensure_ascii=False),flush=True);history.append(dict(text=text,output=out))
        except Exception as exc:
            out=dict(status='UNRESOLVED_LANGUAGE',reason=str(exc),native_access='Independent native: or graph JSON remains available')
            print('TRIL > '+json.dumps(out),flush=True);history.append(dict(text=text,output=out))
    return history

def main():
    os.chdir(ROOT);p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--device',choices=('cuda','cpu','auto'),default='cuda')
    p.add_argument('--parent',type=Path,default=None)
    p.add_argument('--updates',type=int,default=800);p.add_argument('--batch',type=int,default=16)
    p.add_argument('--eval-every',type=int,default=100);p.add_argument('--lr',type=float,default=.0006)
    p.add_argument('--exam-per-group',type=int,default=24);p.add_argument('--interactive',action='store_true')
    p.add_argument('--offline',action='store_true');p.add_argument('--network-budget',type=int,default=30)
    p.add_argument('--load-interface',type=Path,help='Exact previous 028 selected_interface.pt with sibling summary.json')
    p.add_argument('--chat-only',action='store_true',help='Skip exam only when loading prior interface')

    a=p.parse_args();
    if a.chat_only:b.require(a.load_interface is not None,'--chat-only requires prior interface');a.interactive=True
    a.parent=a.parent or (R3RUN if R3RUN.is_dir() else R3ZIP)
    b.require(1<=a.updates<=2500 and 2<=a.batch<=32 and 1<=a.eval_every<=500 and 4<=a.exam_per_group<=256,'invalid budget')
    a.previous=b.IR2;a.checkpoints=Path('runs');a.threads=4;a.eval_batch=12;a.history_cases=8
    a.steps=4000000;a.seconds_per_item=15.;a.r2_report=None;a.term_budget=9;a.docs_per_provider=1;a.study_budget=16;a.no_formal=False
    a.run=Path('runs')/NAME/str(time.time_ns());a.run.mkdir(parents=True)
    report=dict(stage=NAME,status='ERROR',core_weight_updates=0,new_parameters=0,configuration={k:str(v) if isinstance(v,Path) else v for k,v in vars(a).items()},parent_r3_sha256=R3HASH,nlsl='017R1 curriculum only; failed weights explicitly excluded')
    try:
        preflight(a,report)
        x,h=b.restore(a,report);lex,dialogue,folder,pr=parent(a,report,x)
        # Reuse R3 actual global evidence memory, not merely original IR3.
        mem=ir.EvidenceMemory.restore(x.mod,folder/'epistemic_memory.jsonl');x.evidence=mem
        concepts=x.mod.Journal.restore(folder/'attributed_concepts.jsonl')
        sem=j.Semantic(a,x,report)
        models={**x.models,'investigator':x.inv,'premise':x.ver,'evidence':x.ev,'academy':sem.model}
        before={k:b.tensor_hash(v) for k,v in models.items()}
        report['retention_before']=b.native_baseline(x,a,h)
        torch.manual_seed(SEED);random.seed(SEED)
        pairs=lexical(lex,x);ops=sorted({op for _,op in pairs})
        report['verified_lexical_inventory']=pairs
        train=make_curriculum(x,a,pairs,'train');dev=make_curriculum(x,a,pairs,'dev')
        # Remove exact train/dev text+target collisions except explicitly
        # shared response-unknown surface (not claimed held out).
        seen={tuple(r['source']) for r in train}
        dev=[r for r in dev if tuple(r['source']) not in seen]
        v=Vocab(train,ops);model=Transducer(v.n).to(x.device)
        report['new_parameters']=sum(x.numel() for x in model.parameters())
        ta,n1=academy_features(sem,train,x.device);da,n2=academy_features(sem,dev,x.device)
        report['training']=dict(train=len(train),dev=len(dev),academy_train=n1,academy_dev=n2,groups=dict(Counter(r['group'] for r in train)),vocab=v.n)
        b.write(a.run/'curriculum_train.json',train);b.write(a.run/'curriculum_dev.json',dev)
        if a.load_interface:
            old=ir.c.read(a.load_interface.parent/'summary.json')
            b.require(old['stage']==NAME and old['parent_r3_sha256']==R3HASH and old['protected_unchanged'] and old['gates']['native_retention'] and old['gates']['original_weights_unchanged'] and old['gates']['interface_frozen'],'unvalidated interface lineage')
            b.require(b.sha(a.load_interface)==old['interface_sha256'],'interface checkpoint changed')
            state=torch.load(a.load_interface,map_location=x.device,weights_only=True)
            b.require(state['vocab']==v.itos and state['parent']==R3HASH,'interface vocabulary/parent mismatch')
            model.load_state_dict(state['state'],strict=True);report['learning']=[];report['interface_updates']=0;report['loaded_interface']=str(a.load_interface)
            report['protected_before'][str(a.load_interface)]=old['interface_sha256']
        else:
            report['learning']=fit(model,v,train,dev,ta,da,a,x.device);report['interface_updates']=report['learning'][-1]['step']
        # Freeze the selected decoder before creating held-out exam.
        model.eval().requires_grad_(False)
        torch.save(dict(state=model.state_dict(),vocab=v.itos,dim=model.dim,parent=R3HASH),'%s'% (a.run/'selected_interface.pt'))
        checkpoint=a.run/'selected_interface.pt';report['interface_sha256']=b.sha(checkpoint)
        exam=make_curriculum(x,a,pairs,'exam')
        seen|={tuple(r['source']) for r in dev}
        exam=[r for r in exam if tuple(r['source']) not in seen]
        exam=sample_balanced(exam,a.exam_per_group);ea,n3=academy_features(sem,exam,x.device)
        report['academy_exam_count']=n3
        report['metrics'],details=({},[]) if a.chat_only else evaluate(model,v,sem,x,a,exam,ea,x.device)
        b.write(a.run/'exam.json',details);print('EXAM',report['metrics'],flush=True)
        if a.interactive:
            import nexus027r3 as r3
            source_report=dict(acquisition=[])
            research=r3.Runtime(x,a,sem,lex,concepts,mem,dialogue,dict(lessons=pr.get('acquisition',[])),source_report)
            report['session']=console(model,v,sem,x,a,dialogue,research)
            report['source_acquisition']=source_report['acquisition'];report['network']=dict(calls=research.net.calls,blocked=research.net.blocked,trace=research.net.trace)
        lex.j.save(a.run/'language_memory_final.jsonl');concepts.save(a.run/'attributed_concepts.jsonl');mem.save(a.run/'epistemic_memory.jsonl')
        dialogue.save(a.run/'dialogue.jsonl')
        report['retention_after']=b.native_baseline(x,a,h)
        report['gates']=dict(native_retention=report['retention_before']==report['retention_after'],
          original_weights_unchanged=before=={k:b.tensor_hash(v) for k,v in models.items()},
          interface_frozen=b.sha(checkpoint)==report['interface_sha256'],
          forward_mastery=all(z['end_to_end']>=.9*z['total'] for k,z in report['metrics'].items() if k in ('math','class','nlsl_road')),
          reverse_mastery=all(z['interface_exact']>=.9*z['total'] for k,z in report['metrics'].items() if k.startswith('reverse_')),
          bidirectional_mastery=all(z['bidirectional_correct']>=.9*z['total'] for k,z in report['metrics'].items() if k in ('math','class','nlsl_road')),
          counterfactual_mastery=bool(report['metrics'].get('counterfactual',{}).get('total')) and report['metrics']['counterfactual']['both_correct']>=.9*report['metrics']['counterfactual']['total'],
          research_proposal_mastery=bool(report['metrics'].get('research',{}).get('total')) and report['metrics']['research']['contract_only']>=.9*report['metrics']['research']['total'])
        if a.chat_only:
            for k in ('forward_mastery','reverse_mastery','bidirectional_mastery','counterfactual_mastery','research_proposal_mastery'):report['gates'][k]=None
        report['status']='INTERFACE_SESSION' if a.chat_only and all(v for v in report['gates'].values() if v is not None) else 'BOUNDED_INTERFACE_PASS' if all(report['gates'].values()) else 'PARTIAL_OR_FAIL'
    except Exception as exc:report.update(error=str(exc),traceback=traceback.format_exc());print(report['traceback'],flush=True)
    finally:
        report['protected_unchanged']=all(Path(p).is_file() and b.sha(p)==d for p,d in report.get('protected_before',{}).items()) if report.get('protected_before') else None
        if report['protected_unchanged'] is False:report['status']='INTEGRITY_FAILURE'
        b.write(a.run/'summary.json',report)
        out=a.run.parent.parent/(NAME+'_report_'+a.run.name+'.zip')
        with zipfile.ZipFile(out,'x',zipfile.ZIP_DEFLATED) as z:
            for f in a.run.rglob('*'):
                if f.is_file() and f.name!='selected_interface.pt':z.write(f,str(f.relative_to(a.run)))
            z.write(__file__,'source/nexus028.py');z.write(CURRICULUM,'source/nexus028_nlsl_curriculum.json')
        print(report['status'],out,flush=True)
    return int(report['status'] in ('ERROR','INTEGRITY_FAILURE'))
if __name__=='__main__':raise SystemExit(main())
