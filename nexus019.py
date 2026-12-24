"""NEXUS-019: learned surface associations <-> native R6, read-only HRL.
Bounded English relation domain. Not general language understanding.
No external LLM, new neural head, or graph traversal in inference.
"""
from __future__ import annotations
import argparse, collections, dataclasses, difflib, hashlib, itertools, json, random, re, time, zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SYMBOLS = 'ABCDEFGHIJKLMNOP'
SEED = 190019
# These are teacher-authored paired examples, not inference grammar rules.
# Template fields are used ONLY when making lessons or evaluator fixtures.
FACT_STUDY = (
    '{a} leads to {b}.', '{a} connects to {b}.', 'There is a path from {a} to {b}.',
    'From {a}, you can reach {b}.', '{b} is accessible from {a}.',
    '{b} can be reached from {a}.', 'A road goes from {a} to {b}.',
    'Starting at {a}, one can reach {b}.', 'You can go from {a} to {b}.',
    'There is a one-way road from {a} to {b}.', '{a} points to {b}.',
    'The route from {a} ends at {b}.', '{b} is the next stop after {a}.',
)
QUERY_STUDY = {
    'forward': (
        'Where do I arrive after {n} steps from {a}?', 'Where do I arrive after {n} step from {a}?',
        'Where do I end up after {n} steps from {a}?', 'Starting at {a}, where do I arrive after {n} steps?',
        'Starting from {a}, where do I end up after {n} steps?', 'Where can I go after {n} steps from {a}?',
        'If I start at {a}, where am I after {n} steps?', 'From {a}, where do I arrive after {n} steps?',
        'Where do I reach from {a} after {n} steps?', 'Follow {n} steps forward from {a}.',
        'Where do I go from {a} in {n} steps?', 'Where do I arrive after {n} hop from {a}?',
        'Where do I arrive after {n} hops from {a}?',
    ),
    'inverse': (
        'Where did I come from {n} steps before {a}?', 'Where was I {n} steps before reaching {a}?',
        'Where was I {n} step before reaching {a}?', 'Starting at {a}, go back {n} steps. Where am I?',
        'Where do I arrive after {n} steps backward from {a}?', 'Where do I arrive after {n} step backward from {a}?',
        'Follow {n} steps backward from {a}.', 'From {a}, where do I arrive after going back {n} steps?',
        'Which point is {n} steps before {a}?', 'Where did I start if I reached {a} after {n} steps?',
        'Where do I arrive after {n} hops in reverse from {a}?',
    ),
}
# Separate surface families, deliberately not in study memory.
FACT_EXAM = ('{b} is reachable from {a}.', 'A route into {b} starts at {a}.',
             '{a} directly leads to {b}.', 'One may go from {a} to {b}.',
             'The destination of a road starting at {a} is {b}.', 'The next point after {a} is {b}.')
QUERY_EXAM = {
    'forward': ('Where do I arrive after travelling {n} steps from {a}?',
                'After {n} steps, where am I if I begin at {a}?',
                'From {a}, what is my destination after {n} steps?'),
    'inverse': ('Where was I {n} steps prior to reaching {a}?',
                'Going back {n} steps from {a}, where am I?',
                'What is the origin of a trip of {n} steps ending at {a}?')}
WORDS = ('one','two','three','four','five','six')
# A token has a spelling and a normalized representation. Uppercase A-P
# are the native identifiers; no semantic rules for verbs or direction.
TOKEN = re.compile(r"[A-Za-z]+(?:'[A-Za-z]+)?|\d+|[^\w\s]", re.UNICODE)

def tokens(text):
    # Retain punctuation except final sentence boundary. It can convey scope.
    raw=TOKEN.findall(text.strip())
    if raw and raw[-1] in ('.','?','!'): raw.pop()
    return tuple(raw)

def is_symbol(s): return len(s)==1 and s in SYMBOLS

def norm(s): return s.casefold()

def sha_obj(x): return hashlib.sha256(json.dumps(x,sort_keys=True,ensure_ascii=False).encode()).hexdigest()

def clauses(text):
    # Neutral segmentation only. No relation, entity-role, or question rules.
    return [s.strip() for s in re.split(r'(?<=[.!?])\s+|[\r\n;]+',text.strip()) if s.strip()]

@dataclasses.dataclass(frozen=True)
class Association:
    frame: tuple
    kind: str
    direction: str = ''
    hops: int = 0
    evidence: str = ''


def native_spec(record):
    if record['kind']=='edge': return 'R:'+record['a']+'>'+record['b']
    return ('Q:' if record['direction']=='forward' else 'I:')+record['a']+' / hops '+str(record['hops'])

class StudyMemory:
    """Explicit paired study facts, following Academy's independent-study-memory
    principle. New surface association implementation, not Academy neural training.
    Slot roles are induced from the teacher's native representation, not keywords.
    """
    def __init__(self): self.frames={}; self.study=[]
    def teach(self,text,record):
        ts=tokens(text)
        if not ts or len(ts)>60: raise ValueError('Study sentence must have 1–60 tokens.')
        roles={'a':record['a']}
        if record['kind']=='edge': roles['b']=record['b']
        if len(set(roles.values()))!=len(roles): raise ValueError('Use distinct teaching symbols for distinct roles.')
        positions={}
        for role,s in roles.items():
            if not is_symbol(s): raise ValueError('Teaching entities must be uppercase A–P.')
            hits=[i for i,t in enumerate(ts) if t==s]
            if len(hits)!=1: raise ValueError(f'Teaching symbol {s} must occur exactly once; use B or C rather than pronoun I.')
            positions[hits[0]]='@'+role
        frame=tuple(positions.get(i,norm(t)) for i,t in enumerate(ts))
        if record['kind'] not in ('edge','query'): raise ValueError('Unknown study kind.')
        if record['kind']=='query' and (record['direction'] not in ('forward','inverse') or not 1<=record['hops']<=6): raise ValueError('Invalid native query.')
        key=(frame,record['kind'],record.get('direction',''),record.get('hops',0))
        old=self.frames.get(key)
        if old is not None: return False
        self.frames[key]=Association(*key,evidence=text)
        self.study.append(dict(text=text,native=record,frame=list(frame)))
        return True
    @staticmethod
    def fill(a,ts,ix):
        # Bind ordered slots in this studied frame. No inference-time role rules.
        roles=[v[1:] for v in a.frame if v.startswith('@')]
        if len(roles)!=len(ix): return None
        values={r:ts[j] for r,j in zip(roles,ix)}
        if len(set(values.values()))!=len(values): return None
        return dict(kind=a.kind,**values,**({'direction':a.direction,'hops':a.hops} if a.kind=='query' else {}))
    def retrieve(self,text,fuzzy=True):
        ts=tokens(text)
        if not ts or len(ts)>60: return dict(status='UNKNOWN',reason='Unsupported sentence length.')
        symbols=[i for i,t in enumerate(ts) if is_symbol(t)]
        if len(symbols)>8: return dict(status='UNKNOWN',reason='Too many entity mentions in one clause.')
        exact=[]; approximate=[]
        for a in self.frames.values():
            slots=[i for i,t in enumerate(a.frame) if t.startswith('@')]
            if len(ts)==len(a.frame) and all(is_symbol(ts[i]) if v.startswith('@') else norm(ts[i])==v for i,v in enumerate(a.frame)):
                rec=self.fill(a,ts,slots)
                if rec: exact.append((rec,a.evidence))
            if fuzzy:
                # Approximate retrieval is only a proposal, never silently accepted.
                roles=[a.frame[i] for i in slots]
                # Preserve unbound capitalized tokens as literal text, including I.
                af=[('@slot' if t.startswith('@') else t) for t in a.frame]
                if abs(len(ts)-len(af))>3: continue
                for ix in itertools.combinations(symbols,len(slots)):
                    rec=self.fill(a,ts,ix)
                    if not rec: continue
                    ixset=set(ix); tf=[('@slot' if i in ixset else norm(t)) for i,t in enumerate(ts)]
                    # Generic lexical edit similarity; no semantic confidence claim.
                    ratio=difflib.SequenceMatcher(None,af,tf,autojunk=False).ratio()
                    if ratio>=.65: approximate.append((ratio,rec,a.evidence))
        distinct={sha_obj(r):(r,e) for r,e in exact}
        if len(distinct)==1:
            r,e=next(iter(distinct.values()));return dict(status='EXACT_STUDY',native=r,evidence=e,similarity=1.0)
        if len(distinct)>1: return dict(status='AMBIGUOUS',alternatives=[r for r,e in distinct.values()],reason='Conflicting studied meanings.')
        if not approximate: return dict(status='UNKNOWN',reason='No sufficiently similar studied sentence.')
        best={}
        for s,r,e in approximate:
            k=sha_obj(r)
            if k not in best or s>best[k][0]: best[k]=(s,r,e)
        ordered=sorted(best.values(),key=lambda x:-x[0]); s,r,e=ordered[0]
        margin=s-ordered[1][0] if len(ordered)>1 else s
        if margin<.035:
            return dict(status='AMBIGUOUS',similarity=s,margin=margin,alternatives=[x[1] for x in ordered[:3]],reason='Similar studied sentences imply different meanings.')
        return dict(status='PROPOSAL',native=r,evidence=e,similarity=s,margin=margin,reason='Unseen surface form; human confirmation required.')


def initial_memory():
    mem=StudyMemory()
    for t in FACT_STUDY: mem.teach(t.format(a='G',b='H'),dict(kind='edge',a='G',b='H'))
    for direction,forms in QUERY_STUDY.items():
        for t in forms:
            # Split the one multi-sentence teaching form out: one clause per association.
            if len(clauses(t.format(a='G',n='two')))!=1: continue
            for n in range(1,7):
                for word in (str(n),WORDS[n-1]):
                    mem.teach(t.format(a='G',n=word),dict(kind='query',a='G',direction=direction,hops=n))
    return mem


def interpret(mem,text,fuzzy=True):
    if len(text)>4000 or not text.isascii(): return dict(status='UNSUPPORTED',clauses=[],reason='Use English ASCII text up to 4000 characters.')
    parts=clauses(text)
    if not parts or len(parts)>13: return dict(status='UNSUPPORTED',clauses=[],reason='Use 1–12 fact sentences and one query.')
    out=[dict(text=t,**mem.retrieve(t,fuzzy)) for t in parts]
    if any(x['status'] not in ('EXACT_STUDY','PROPOSAL') for x in out): return dict(status='UNRESOLVED',clauses=out,reason='At least one sentence has no unambiguous interpretation.')
    rec=[x['native'] for x in out];es=[(x['a'],x['b']) for x in rec if x['kind']=='edge'];qs=[x for x in rec if x['kind']=='query']
    if len(qs)!=1 or not 1<=len(es)<=12: return dict(status='UNSUPPORTED',clauses=out,reason='Require 1–12 fact sentences and exactly one query.')
    q=qs[0];return dict(status='PROPOSAL' if any(x['status']=='PROPOSAL' for x in out) else 'EXACT_STUDY',clauses=out,public=dict(edges=es,query=q['a'],direction=q['direction'],hops=q['hops']))


def check_trace(public,trace):
    # Verification only: validate each actual native prediction against evidence.
    # No path search, alternate prediction, or synthetic answer. A branching
    # relation is a warning: this interface cannot certify a unique answer.
    es=set(map(tuple,public['edges'])); direction=public['direction'];current=public['query'];verified=[];checks=[];status='SUPPORTED'
    for step in trace['hops']:
        nxt=step['output']['token']; edge=(current,nxt) if direction=='forward' else (nxt,current)
        available=sorted({b if direction=='forward' else a for a,b in es if (a if direction=='forward' else b)==current})
        good=edge in es
        if status=='SUPPORTED':
            if not good: status='UNSUPPORTED_TRANSITION' if available else 'MISSING_EVIDENCE'
            elif len(available)>1: status='AMBIGUOUS_BRANCH'
            else: verified.append(nxt)
        checks.append(dict(hop=step['hop'],previous=current,predicted=nxt,edge=list(edge),supported=good,available_count=len(available),native_softmax=step['output']['prob']))
        current=nxt
    if len(trace['hops'])!=public['hops'] or not trace['hops'] or trace['hops'][-1]['output']['token']!=trace['final']['token']:
        status='TRACE_MISMATCH'
    return dict(status=status,verified_prefix=verified,checks=checks,answer=verified[-1] if status=='SUPPORTED' and len(verified)==public['hops'] else None)


def human_output(public,verification):
    v=verification; start=public['query'];path=' -> '.join([start,*v['verified_prefix']]); n=len(v['verified_prefix'])
    if v['status']=='SUPPORTED': return f"You arrive at {v['answer']} after {n} {public['direction']} step(s). Verified path: {path}."
    if v['status']=='MISSING_EVIDENCE': return f"The supported path so far is {path}. I have no evidence for step {n+1}; I cannot establish a destination for the requested depth."
    if v['status']=='AMBIGUOUS_BRANCH': return f"The supported prefix is {path}. There is more than one possible continuation at step {n+1}; a unique destination is not established by this trace."
    return f"The supported prefix is {path}. The native prediction at step {n+1} is not verified; I cannot establish the requested answer."

class Engine:
    def __init__(self,args):
        import torch, nexus005r6 as r6, nexus018 as cart
        from nexus.checkpoint import file_hash,load
        self.torch,self.r6,self.cart,self.file_hash=torch,r6,cart,file_hash;self.path=args.checkpoint;self.d=r6.device_for(args.device);r6.setup(SEED,self.d,threads=2)
        self.before=None
        if args.smoke:
            self.arm='soft_corrupt';self.m=r6.r3.HLR(r6.config(True)).to(self.d).eval()
        else:
            self.before=file_hash(self.path); cp=load(self.path);self.arm=cp['arm']
            if self.arm not in ('soft_corrupt','soft_deep','soft_final'):raise ValueError('Expected native soft-feedback R6 checkpoint.')
            if self.path.resolve()==(ROOT/'runs/NEXUS-005R6/soft_corrupt/selected.pt').resolve():
                import nexus005r7 as r7
                if self.before!=r7.REF['checkpoint_sha256']:raise ValueError('Original R6 checkpoint hash mismatch.')
            self.m=r6.r3.HLR(r6.GrowthConfig(**cp['config'])).to(self.d).eval();self.m.load_state_dict(cp['model'],strict=True);del cp
        self.m.requires_grad_(False); self.smoke=args.smoke
        if set(r6.r5.SYMBOLS)!=set(SYMBOLS): raise ValueError('Native symbol vocabulary differs from the interface.')
    def native(self,p): return self.r6.Input('nexus019',tuple(map(tuple,p['edges'])),p['query'],p['direction'],p['hops'],'base')
    def execute(self,p):
        q=self.native(p);t=self.cart.trace(self.m,q,self.d,self.arm)
        with self.torch.no_grad(): f,s=self.r6.rollout(self.m,[q],self.d,self.arm)
        if not self.torch.allclose(t['stack'],s[0].cpu(),atol=2e-5,rtol=2e-5) or not self.torch.allclose(t['final'],f[0].cpu(),atol=2e-5,rtol=2e-5): raise RuntimeError('Native rollout instrumentation parity failure.')
        tr=self.cart.decoded(t,q);v=check_trace(p,tr)
        return dict(trace=tr,verification=v,human_output=human_output(p,v),parity=True)
    def integrity(self): return self.file_hash(self.path) if self.before else None
    def cartography(self):
        """Native relation-slot representations and actual causal interventions.
        The patch runs R6 unchanged except for one encoded relation vector.
        """
        torch=self.torch;r6=self.r6;m=self.m;d=self.d
        def pub(es,q='A',di='forward',h=2):return dict(edges=es,query=q,direction=di,hops=h)
        def encoded(p):
            x,mask=r6.r4.pack([self.native(p)],d);b,s,t=x.shape
            return m.run_blocks(m.embed(x.reshape(b*s,t)),0,2)[:,-1].detach(), x
        def logit_trace(p):
            f,s=r6.rollout(m,[self.native(p)],d,self.arm);return f,s
        base=pub([('A','B'),('B','C')]);variants=[('destination',pub([('A','B'),('B','D')]),1),('source',pub([('A','B'),('E','C')]),1),('role_reversal',pub([('A','B'),('C','B')]),1),('query_identity',pub([('A','B'),('B','C')],q='B'),2),('query_direction',pub([('A','B'),('B','C')],di='inverse'),2)]
        rows=[]
        with torch.no_grad():
            enc,xt=encoded(base);bf,bs=logit_trace(base)
            for name,p,slot in variants:
                donor,yt=encoded(p);tf,ts=logit_trace(p);cos=float(torch.nn.functional.cosine_similarity(enc[slot:slot+1],donor[slot:slot+1]).item());row=dict(change=name,slot=slot,base_tokens=xt[0,slot].tolist(),changed_tokens=yt[0,slot].tolist(),cosine=cos,base_trace=bs[0].argmax(-1).cpu().tolist(),counterfactual_trace=ts[0].argmax(-1).cpu().tolist())
                if slot<2:
                    old=m.run_blocks;calls=0
                    def hooked(x,lo,hi):
                        nonlocal calls
                        z=old(x,lo,hi)
                        if calls==0:
                            z=z.clone();z[slot,-1]=donor[slot]
                        calls+=1;return z
                    m.run_blocks=hooked
                    try: pf,ps=logit_trace(base)
                    finally: del m.run_blocks
                    row.update(patched_trace=ps[0].argmax(-1).cpu().tolist(),patch_matches_counterfactual=bool(torch.allclose(ps,ts,atol=2e-5,rtol=2e-5) and torch.allclose(pf,tf,atol=2e-5,rtol=2e-5)),patch_changes_logits=not bool(torch.allclose(ps,bs,atol=2e-5,rtol=2e-5)))
                rows.append(row)
        return rows


def gold_public(edges,start,direction,hops):return dict(edges=[tuple(e) for e in edges],query=start,direction=direction,hops=hops)

def same_public(a,b):
    return a is not None and set(map(tuple,a['edges']))==set(map(tuple,b['edges'])) and all(a[k]==b[k] for k in ('query','direction','hops'))

def fixture(split,i,rng):
    nodes=rng.sample(list(SYMBOLS),8);depth=1+i%4;direction='forward' if i%2==0 else 'inverse';path=nodes[:depth+1];edges=list(zip(path,path[1:]));edges.append((nodes[6],nodes[7]));rng.shuffle(edges);start=path[0] if direction=='forward' else path[-1];expected=path[-1] if direction=='forward' else path[0]
    studied_q=tuple(x for x in QUERY_STUDY[direction] if len(clauses(x.format(a='G',n='two')))==1)
    # Mixed split isolates one unseen clause; heldout uses only new families.
    unseen_ix=i%(len(edges)+1) if split=='mixed_frames' else -1
    fact_texts=[rng.choice(FACT_EXAM if split=='heldout_frames' or j==unseen_ix else FACT_STUDY).format(a=a,b=b) for j,(a,b) in enumerate(edges)]
    qforms=QUERY_EXAM[direction] if split=='heldout_frames' or unseen_ix==len(edges) else studied_q
    query_text=rng.choice(qforms).format(a=start,n=WORDS[depth-1] if i%3 else str(depth))
    text=' '.join(fact_texts+[query_text])
    return dict(id=f'{split}:{i}',text=text,gold=gold_public(edges,start,direction,depth),expected=expected,expected_status='SUPPORTED',gold_clauses=[dict(kind='edge',a=a,b=b) for a,b in edges]+[dict(kind='query',a=start,direction=direction,hops=depth)])

DEMO=[
    dict(text='A leads to B. B leads to C. Where do I arrive after two steps from A?',gold=gold_public([('A','B'),('B','C')],'A','forward',2),expected='C'),
    dict(text='A leads to C. B leads to D. Where do I arrive after two steps from A?',gold=gold_public([('A','C'),('B','D')],'A','forward',2),expected=None,expected_status='MISSING_EVIDENCE',expected_prefix=['C']),
    dict(text='A leads to B. B leads to C. C leads to D. Where do I arrive after three steps backward from D?',gold=gold_public([('A','B'),('B','C'),('C','D')],'D','inverse',3),expected='A'),
    dict(text='A leads to B. A leads to C. Where do I arrive after one step from A?',gold=gold_public([('A','B'),('A','C')],'A','forward',1),expected=None,expected_status='AMBIGUOUS_BRANCH',expected_prefix=[]),
]
NEGATIVE=[
    'A does not lead to B. B leads to C. Where do I arrive after two steps from A?',
    'A might lead to B. B leads to C. Where do I arrive after two steps from A?',
    'A leads to B unless C is closed. Where do I arrive after one step from A?',
    'A leads to B. B leads to C. Where do I arrive from A?',
    'A leads to B. Where do I arrive after seven steps from A?',
    'A train loses its external electrical supply. What options does it have to continue?',
    'Alice gave Bob three apples. How many apples does Alice have?',
    'A leads to B. B leads to C. Where do I arrive after two steps from A? Where do I arrive after one step from B?',
]

def correct_execution(e,case):
    if not e:return False
    v=e['verification']
    return v['answer']==case['expected'] and v['status']==case.get('expected_status','SUPPORTED') and ('expected_prefix' not in case or v['verified_prefix']==case['expected_prefix'])

def run_case(mem,engine,case,oracle=True,fuzzy=True):
    it=interpret(mem,case['text'],fuzzy);row=dict(**case,interpretation=it,interpretation_correct=same_public(it.get('public'),case.get('gold',{})))
    if it['status']=='EXACT_STUDY':row['execution']=engine.execute(it['public'])
    # Proposals are measured separately, never presented as accepted answers.
    if it['status']=='PROPOSAL':row['proposal_diagnostic']=engine.execute(it['public'])
    if oracle:
        candidate=row.get('execution') or row.get('proposal_diagnostic')
        row['native_control']=candidate if candidate and row['interpretation_correct'] and tuple(map(tuple,it['public']['edges']))==tuple(map(tuple,case['gold']['edges'])) else engine.execute(case['gold'])
    row['native_control_correct']=correct_execution(row.get('native_control'),case)
    row['end_to_end_correct']=bool(row['interpretation_correct'] and correct_execution(row.get('execution'),case))
    row['proposal_end_to_end_correct']=bool(row['interpretation_correct'] and correct_execution(row.get('proposal_diagnostic'),case))
    if 'gold_clauses' in case:
        row['clause_scores']=[dict(status=c['status'],correct=c.get('native')==g) for c,g in zip(it['clauses'],case['gold_clauses'])]
    return row


def metrics(rows):
    c=collections.Counter(r['interpretation']['status'] for r in rows)
    cl=[x for r in rows for x in r.get('clause_scores',[])]; cp=[x for x in cl if x['status']=='PROPOSAL']
    return dict(n=len(rows),statuses=dict(c),interpretation_correct=sum(r['interpretation_correct'] for r in rows),exact_correct=sum(r['interpretation_correct'] and r['interpretation']['status']=='EXACT_STUDY' for r in rows),proposals_correct=sum(r['interpretation_correct'] and r['interpretation']['status']=='PROPOSAL' for r in rows),proposal_end_to_end_correct=sum(r['proposal_end_to_end_correct'] for r in rows),end_to_end_correct=sum(r['end_to_end_correct'] for r in rows),native_control_correct=sum(r['native_control_correct'] for r in rows),clause_total=len(cl),clause_correct=sum(x['correct'] for x in cl),clause_proposals=len(cp),clause_proposals_correct=sum(x['correct'] for x in cp),wrong_definite_answers=sum('execution' in r and r['execution']['verification']['answer'] is not None and (r['execution']['verification']['answer']!=r['expected'] or not r['interpretation_correct']) for r in rows))


def display(it,ex=None):
    print('Interpretation:',it['status'])
    for c in it['clauses']:
        if 'native' in c: print(' ',c['text'],'=>',native_spec(c['native']),f"[{c['status']}; study: {c['evidence']}]")
        else: print(' ',c['text'],'=>',c['status'],c.get('reason',''))
    if ex:
        print('Native R6:')
        for h in ex['trace']['hops']:
            coarse,fine=h['reads'];c=coarse['top_slots'][0];f=fine['top_slots'][0];print(f"  Cycle {h['hop']}: coarse {c['edge']} ({c['weight']:.3f}), fine {f['edge']} ({f['weight']:.3f}), output {h['output']['token']} (softmax {h['output']['prob']:.3f})")
        print('Verification:',ex['verification']['status']);print('TRIL:',ex['human_output'])
    else: print(it.get('reason','No native execution until the interpretation is confirmed.'))


def teach_command(mem,line):
    # Explicit teacher input, never used for ordinary question inference.
    left,sep,right=line.partition('=>')
    if not sep: raise ValueError('teach sentence => R:A>B or teach question => Q:A / hops 2')
    right=right.strip(); m=re.fullmatch(r'R:([A-P])>([A-P])',right)
    if m: rec=dict(kind='edge',a=m[1],b=m[2])
    else:
        m=re.fullmatch(r'([QI]):([A-P])\s*/\s*hops\s+([1-6])',right)
        if not m: raise ValueError('Expected R:A>B or Q:A / hops 2 or I:A / hops 2.')
        rec=dict(kind='query',a=m[2],direction='forward' if m[1]=='Q' else 'inverse',hops=int(m[3]))
    return mem.teach(left.strip(),rec)


def self_test():
    mem=initial_memory()
    for d in DEMO: assert same_public(interpret(mem,d['text'],False).get('public'),d['gold']),d
    for s in ('A leads to B.','B leads to A.','B can be reached from A.','I leads to B.'):
        assert mem.retrieve(s,False)['status']=='EXACT_STUDY',s
    for sp in ('studied_frames','heldout_frames'):
        rng=random.Random(SEED)
        for i in range(40):
            f=fixture(sp,i,rng);it=interpret(mem,f['text'],False)
            assert (it['status']=='EXACT_STUDY' and same_public(it['public'],f['gold'])) if sp=='studied_frames' else it['status']!='EXACT_STUDY',(sp,f,it)
    assert all(interpret(mem,s,False)['status']!='EXACT_STUDY' for s in NEGATIVE)
    assert teach_command(mem,'G feeds into H. => R:G>H')
    assert mem.retrieve('C feeds into D.',False)['native']==dict(kind='edge',a='C',b='D')
    # Correct/unsupported native trajectories, independent of neural weights.
    def trace(*xs):return dict(hops=[dict(hop=i+1,output=dict(token=x,prob=.999)) for i,x in enumerate(xs)],final=dict(token=xs[-1]))
    assert check_trace(DEMO[0]['gold'],trace('B','C'))['answer']=='C'
    v=check_trace(DEMO[1]['gold'],trace('C','A'));assert v['status']=='MISSING_EVIDENCE' and v['answer'] is None
    assert check_trace(DEMO[3]['gold'],trace('B'))['status']=='AMBIGUOUS_BRANCH'
    print('SELF TEST PASS: learned binding, heldout separation, negative cases, teaching, trace verification.')


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--device',choices=['auto','cpu','cuda'],default='cuda');p.add_argument('--checkpoint',type=Path,default=ROOT/'runs/NEXUS-005R6/soft_corrupt/selected.pt');p.add_argument('--cases',type=int,default=24,help='cases per split');p.add_argument('--no-console',action='store_true');p.add_argument('--smoke',action='store_true',help='random weights; wiring only');p.add_argument('--self-test',action='store_true');p.add_argument('--study',type=Path,help='optional previously exported study_memory.json');args=p.parse_args()
    if args.self_test: self_test();return
    if not 4<=args.cases<=128: p.error('--cases must be 4–128')
    self_test();mem=initial_memory();rng=random.Random(SEED);cases={sp:[fixture(sp,i,rng) for i in range(args.cases)] for sp in ('studied_frames','mixed_frames','heldout_frames')}
    # The independent test runs before any interactive teaching or imported user lessons.
    tag=time.time_ns();root=ROOT/'runs'/f'NEXUS-019-NATIVE-SEMANTIC-{tag}';root.mkdir(parents=True,exist_ok=False)
    def write(name,obj): (root/name).write_text(json.dumps(obj,indent=2,ensure_ascii=False,allow_nan=False),encoding='utf-8')
    write('study_initial.json',mem.study);write('exam_manifest.json',cases);study_hash=sha_obj(mem.study);exam_hash=sha_obj(cases)
    engine=Engine(args);print(f'R6 native arm={engine.arm}, device={engine.d}, study associations={len(mem.study)}; weights frozen. '+('SMOKE random weights' if args.smoke else ''),flush=True)
    rows={};demos=[];neg=[];interactive=[];maps=[];error=None
    try:
        print('\n=== LIVE DEMONSTRATIONS ===',flush=True)
        for i,case in enumerate(DEMO):
            r=run_case(mem,engine,dict(id=f'demo:{i}',**case));demos.append(r);display(r['interpretation'],r.get('execution'));print('Expected:',case['expected'] or 'no definite answer',';','PASS' if r['end_to_end_correct'] else 'FAIL',flush=True)
        for sp,cc in cases.items():
            rows[sp]=[]
            for i,case in enumerate(cc):
                r=run_case(mem,engine,case);rows[sp].append(r)
                if (i+1)%8==0 or i+1==len(cc): print(sp,i+1,'/',len(cc),metrics(rows[sp]),flush=True)
        for text in NEGATIVE:
            it=interpret(mem,text);neg.append(dict(text=text,interpretation=it,auto_accepted=it['status']=='EXACT_STUDY'))
        maps=engine.cartography();print('CARTOGRAPHY:',json.dumps(maps),flush=True)
        if args.study:
            imported=json.loads(args.study.read_text(encoding='utf-8-sig'))
            for s in imported: mem.teach(s['text'],s['native'])
            print('Imported study examples for interactive use only.',flush=True)
        if not args.no_console:
            print('\nEnter English facts and a question on one line. Example:',flush=True);print(DEMO[0]['text'],flush=True)
            print('Use uppercase A–P as entity names. Unseen wording may yield a proposal. Type accept to run it or teach to add a paired example. quit saves report. No free-domain comprehension.',flush=True)
            pending=None
            while True:
                try:line=input('TRIL> ').strip()
                except (EOFError,KeyboardInterrupt):break
                if line.lower() in ('quit','exit'):break
                if not line:continue
                if line.lower()=='accept':
                    if pending is None:print('No pending proposal.');continue
                    rec=pending;pending=None;rec['human_confirmed']=True;rec['execution']=engine.execute(rec['interpretation']['public']);display(rec['interpretation'],rec['execution']);continue
                pending=None
                if line.lower().startswith('teach '):
                    try: added=teach_command(mem,line[6:]);interactive.append(dict(teacher_input=line,added=added));print('Study association added.' if added else 'Already studied.')
                    except ValueError as e:print('Teaching error:',e)
                    continue
                try:
                    it=interpret(mem,line);rec=dict(text=line,interpretation=it,human_confirmed=False);interactive.append(rec)
                    if it['status']=='EXACT_STUDY':rec['execution']=engine.execute(it['public'])
                    elif it['status']=='PROPOSAL':pending=rec
                    display(it,rec.get('execution'))
                    if pending: print('If the proposed meaning is correct, type accept. Otherwise teach a corrected sentence or reformulate.',flush=True)
                except (ValueError,RuntimeError) as e:print('Error:',str(e),flush=True);interactive.append(dict(text=line,error=str(e)))
    except BaseException as e:
        error=type(e).__name__+': '+str(e);raise
    finally:
        after=engine.integrity(); stats={sp:metrics(rr) for sp,rr in rows.items()}; m1=stats.get('studied_frames',{});m2=stats.get('heldout_frames',{}); neg_auto=sum(r['auto_accepted'] for r in neg)
        if error:status='ERROR'
        elif args.smoke:status='SMOKE_ONLY'
        elif after!=engine.before:status='INTEGRITY_FAILURE'
        elif neg_auto or any(s.get('wrong_definite_answers',0) for s in stats.values()):status='UNSAFE_INTERFACE'
        elif len(demos)==4 and all(r['end_to_end_correct'] for r in demos) and m1.get('end_to_end_correct')==args.cases:status='BOUNDED_INTERFACE_PASS'
        else:status='PARTIAL_OR_FAIL'
        # Bounded PASS is not a generalization gate. Unseen forms need confirmation.
        summary=dict(experiment='NEXUS-019-NATIVE-SEMANTIC',status=status,smoke=args.smoke,arm=engine.arm,checkpoint=str(args.checkpoint),checkpoint_sha256_before=engine.before,checkpoint_sha256_after=after,parameters_updated=0,study_hash=study_hash,exam_hash=exam_hash,study_initial=len(json.loads((root/'study_initial.json').read_text())),study_final=len(mem.study),demos_correct=sum(r['end_to_end_correct'] for r in demos),demos_total=len(demos),splits=stats,unsupported_auto_accepted=neg_auto,negative_total=len(neg),interactive_total=len(interactive),error=error,limitations=['Bounded English directed relations; uppercase A–P; one query with explicit depth 1–6.','Paired-study surface frames are induced from teacher examples; this is a new non-neural associative communication layer inspired by Academy, not reuse of its neural learner.','Exact frame substitution is not open-language semantic understanding. Unseen forms yield proposals or abstentions; proposals need human confirmation.','Verifier checks native predictions against interpreted edges, not independent linguistic truth; no graph search and no autonomous repair.','Human rendering is deterministic verbalization of observed results, not learned language generation.','Native softmax is uncalibrated; read weights are not causal explanations.','Cartography patches one encoded edge slot; no claim of neuron-level semantic discovery.','No claim of global retention: checkpoint bytes unchanged; sampled native controls and trace parity measured.'])
        for name,obj in [('summary.json',summary),('demos.json',demos),('exam_results.json',rows),('negative.json',neg),('cartography.json',maps),('interactive.json',interactive),('study_memory.json',mem.study)]:write(name,obj)
        zpath=root.parent/f'NEXUS-019-NATIVE-SEMANTIC_report_{tag}.zip'
        with zipfile.ZipFile(zpath,'w',zipfile.ZIP_DEFLATED) as z:
            for f in root.iterdir():z.write(f,f.name)
            z.write(Path(__file__),'source/nexus019.py')
        print('\nSUMMARY',json.dumps(summary,indent=2),flush=True);print('REPORT',zpath,flush=True)
        if after!=engine.before: raise RuntimeError('Original checkpoint changed unexpectedly.')
if __name__=='__main__':main()
