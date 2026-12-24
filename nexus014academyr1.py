"""Academy R1: structured evidence adapter for the existing Academy trainer.
Requires nexus014academy.py and its original dependencies. No new neural parameters.
Source-supported morphology/contrast induction is deterministic; HLR adjudicates
reachability of candidate-specific evidence. Not a general English parser.
"""
import collections as C
import difflib
import hashlib
import math
import random
import re
from pathlib import Path
import nexus014academy as base

# Small explicit linguistic representation vocabulary, not an answer dictionary.
PRONOUN={'i':'1sg','you':'2','he':'3sg','she':'3sg','it':'3sg','we':'1pl','they':'3pl'}
FUNCTION=set('a an the this that these those my your his her its our their is am are was were be been being have has had do does did can could will would shall should must may might not no to in on at for from with of by and or but if than as there here some any much many'.split())
VOWELS=set('aeiou')

def shape(w):
    if not w.isalpha():return 'other'
    if len(w)>1 and w.endswith('y') and w[-2] not in VOWELS:return 'consonant_y'
    if w.endswith('e'):return 'final_e'
    if w.endswith(('s','sh','ch','x','z','o')):return 'sibilant_or_o'
    if len(w)>=3 and w[-1] not in VOWELS|set('wxy') and w[-2] in VOWELS and w[-3] not in VOWELS:return 'cvc'
    return 'other'

def edit_signature(stem,form):
    if not stem.isalpha() or not form.isalpha():return None
    n=0
    for a,b in zip(stem,form):
        if a!=b:break
        n+=1
    drop=len(stem)-n; add=form[n:]
    # Only suffix operations; opaque irregular changes are not generalized.
    if n<2 or drop>1:return None
    if drop and stem[-1:] not in ('e','y'):return None
    if not drop and len(add)>4:return None
    if add in ('s','es','ed','d','ing','ies','ied') or (not drop and add==stem[-1:]+ 'ing') or (not drop and add==stem[-1:]+'ed'):
        if not drop and add in (stem[-1:]+'ing',stem[-1:]+'ed'):add='<last>'+add[1:]
        return drop,add
    return None

def apply_edit(w,edit):
    n,s=edit;return (w[:-n] if n else w)+s.replace('<last>',w[-1:])

def pos_tag(w,pos):
    if w in PRONOUN:return 'PRON:'+PRONOUN[w]
    if w in FUNCTION:return w
    if w.isdigit():return 'NUM'
    ps=pos.get(w,set())
    if len(ps)==1:return 'POS:'+next(iter(ps))
    return w

def expanded_tokens(text):
    # Preserve grammatical negation and pronoun agreement; ambiguous 's/'d
    # deliberately stay unresolved instead of assuming is/has or had/would.
    out=[]
    for w in base.words(text):
        es=base.audit.CONTRACTIONS.get(w)
        out.extend(es[0] if es and len(es)==1 else (w,))
    return tuple(out)

def contrast_patterns(good,bad,pos):
    """Induce local paired rewrite rules from a source contrast.
    The edited phrase stays literal; surrounding slots can generalize by POS.
    Return only contrasts with at least one contextual anchor on both sides
    collectively (a free-standing spelling change is not a grammar rule)."""
    a,b=expanded_tokens(good),expanded_tokens(bad)
    if a==b:return []
    dif=[x for x in difflib.SequenceMatcher(a=a,b=b,autojunk=False).get_opcodes() if x[0]!='equal']
    if len(dif)!=1:return []
    _,i,j,k,l=dif[0]
    if max(j-i,l-k)>3:return []
    left=a[:i];right=a[j:]; ans=[]
    for nl,nr in ((2,1),(1,2),(2,0),(1,1),(0,2),(1,0),(0,1)):
        if len(left)<nl or len(right)<nr or nl+nr==0:continue
        L=left[-nl:] if nl else ();R=right[:nr]
        # At least one function/pronoun anchor, or a lexical anchor with
        # a two-token context. Prevent ungrounded single generic POS rules.
        if not any(w in FUNCTION or w in PRONOUN for w in L+R) and nl+nr<2:continue
        for typed in (False,True):
            tag=lambda ws:tuple(pos_tag(w,pos) if typed else w for w in ws)
            # Keep edit literal; context is typed. Boundary-less insertion is
            # allowed only with both neighboring anchors.
            if (i==j or k==l) and not (nl and nr):continue
            p=(tag(L),a[i:j],tag(R),typed);n=(tag(L),b[k:l],tag(R),typed)
            ans.append((p,n))
    return ans

def pattern_matches(tokens,p,pos):
    L,mid,R,typed=p;n=len(L)+len(mid)+len(R)
    if n==0:return False
    tag=lambda ws:tuple(pos_tag(w,pos) if typed else w for w in ws)
    for i in range(len(tokens)-n+1):
        j=i+len(L);k=j+len(mid)
        if tag(tokens[i:j])==L and tokens[j:k]==mid and tag(tokens[k:k+len(R)])==R:return True
    return False

class StructuredEvidence:
    def __init__(self,train):
        self.legacy=ORIG_EVIDENCE(train);self.pos=C.defaultdict(set);self.rules=[];self.verb=C.defaultdict(list);self.slot=C.defaultdict(list);self.lex=C.defaultdict(list);self.df=C.Counter();self.n=0
        for q in train:
            base.require(q['split']=='train','nontraining evidence')
            o=q['options'][q['label']];skill=q['skill'];sid=q['source_id']
            if skill in ('definition','cloze'):
                for p in q.get('study_pos',[]):
                    if p in ('noun','verb','adjective','adverb','pronoun','preposition','conjunction','determiner'):self.pos[o].add(p)
                ts=self.concepts(q['query'])-self.concepts(o);self.lex[o].append((sid,q['query'],ts,skill));self.df.update(ts);self.n+=1
            elif skill=='verb_form':
                self.pos[q['group']].add('verb');self.pos[o].add('verb');ed=edit_signature(q['group'],o)
                self.verb[(q['role'],shape(q['group']))].append((sid,q['group'],o,ed))
        for q in train:
            o=q['options'][q['label']];skill=q['skill'];sid=q['source_id']
            if skill=='grammar':
                wrong=q['options'][1-q['label']]
                for pp,nn in contrast_patterns(o,wrong,self.pos):self.rules.append((sid,pp,nn))
            elif skill=='cloze':
                frame=self.frame(q['query']);ps=self.pos.get(o,set())
                if frame and len(ps)==1:self.slot[frame].append((sid,o,next(iter(ps))))
    @staticmethod
    def concepts(text):
        out=set()
        for w in base.content(text):
            if w in base.audit.IRREGULAR:w=base.audit.IRREGULAR[w]
            # Only conservative surface normalization; not a claim of sense identity.
            elif len(w)>4 and w.endswith('ies'):w=w[:-3]+'y'
            elif len(w)>3 and w.endswith('s') and not w.endswith(('ss','us','is')):w=w[:-1]
            out.add(w)
        return out
    def frame(self,text):
        if '[blank]' not in text:return None
        left,right=text.split('[blank]',1);l=expanded_tokens(left);r=expanded_tokens(right)
        if not l or not r:return None
        return (pos_tag(l[-1],self.pos),pos_tag(r[0],self.pos))
    def build(self,p):
        base.require('label' not in p and 'source_sentence' not in p,'private data in decision')
        opts=p['options'];sid=p['source_id'];skill=p['skill'];n=len(opts);facts=[[] for _ in opts];refs=opts[:]
        def add(i,sign,kind,ids,detail):
            ids=sorted(set(ids));base.require(bool(ids),'unsupported evidence');facts[i].append(dict(sign=sign,kind=kind,sources=ids,detail=detail))
        if skill=='verb_form':
            stem=p['group'];role=p['query'][len(stem):].strip().replace(' ','_');rows=[r for r in self.verb.get((role,shape(stem)),[]) if r[0]!=sid and r[1]!=stem]
            counts=C.defaultdict(set);ids=C.defaultdict(set)
            for source,w,o,ed in rows:
                if ed is not None:counts[ed].add(w);ids[ed].add(source)
            total=len({x[1] for x in rows});rank=sorted(counts,key=lambda e:(-len(counts[e]),str(e)))
            # Dominant rule must have distinct witnesses and explicit coverage;
            # irregular verbs and competing transformations remain uncertain.
            if rank and len(counts[rank[0]])>=2 and len(counts[rank[0]])/max(total,1)>=.75 and (len(rank)==1 or len(counts[rank[0]])>len(counts[rank[1]])):
                ed=rank[0];pred=apply_edit(stem,ed)
                for i,o in enumerate(opts):
                    if o==pred:add(i,'support','induced_inflection_rule',ids[ed],dict(role=role,shape=shape(stem),edit=list(ed),witnesses=len(counts[ed]),population=total))
                # No negative assertion about irregular forms from a regular rule.
        elif skill.startswith('grammar'):
            toks=[expanded_tokens(o) for o in opts];refs=self.legacy.build(p)['refs']
            matched=[[] for _ in opts]
            for source,yes,no in self.rules:
                if source==sid:continue
                pp=[pattern_matches(t,yes,self.pos) for t in toks];nn=[pattern_matches(t,no,self.pos) for t in toks]
                # A contrast must separate candidates in this very question.
                if not any(a and not b for a,b in zip(pp,nn)) or not any(b and not a for a,b in zip(pp,nn)):continue
                for i,(a,b) in enumerate(zip(pp,nn)):
                    if a!=b:matched[i].append((source,'support' if a else 'contradict',yes,no))
            for i,rr in enumerate(matched):
                for sign in ('support','contradict'):
                    rr2=[x for x in rr if x[1]==sign]
                    if rr2:
                        # strongest local context first; retain competing polarity
                        rr2.sort(key=lambda x:(-(len(x[2][0])+len(x[2][2])),x[0]))
                        add(i,sign,'induced_grammar_contrast',[x[0] for x in rr2],dict(positive=rr2[0][2],negative=rr2[0][3]))
        elif skill in ('cloze','definition'):
            ctx=self.concepts(p['query']);frame=self.frame(p['query']);strength=[];entries=[]
            for i,o in enumerate(opts):
                rr=[r for r in self.lex.get(o,[]) if base.norm(r[1])!=base.norm(p['query']) and (r[0]!=sid or (skill=='cloze' and r[3]=='definition'))]
                def weight(r):return sum(math.log((self.n+1)/(self.df[t]+1)) for t in ctx&r[2])
                rr.sort(key=lambda r:(-weight(r),r[0]));entries.append(rr);refs[i]=rr[0][1] if rr else o
                strength.append(weight(rr[0]) if rr else 0.)
            for i,rr in enumerate(entries):
                if rr and len(ctx&rr[0][2])>=2 and strength[i]>0:
                    add(i,'support','source_concept_overlap',[rr[0][0]],sorted(ctx&rr[0][2]))
            if frame:
                witnesses=[x for x in self.slot.get(frame,[]) if x[0]!=sid]
                roles=C.defaultdict(set)
                for source,w,tag in witnesses:roles[tag].add(w)
                if len(roles)==1 and len(next(iter(roles.values())))>=2:
                    tag=next(iter(roles));ids=[x[0] for x in witnesses]
                    for i,o in enumerate(opts):
                        ps=self.pos.get(o,set())
                        if ps=={tag}:add(i,'support','induced_slot_role',ids,dict(frame=frame,role=tag))
                        # Different known role is a diagnostic only, never a hard
                        # contradiction: multiple senses/POS may be unlisted.
        # Keep candidate-specific polarity nodes: never merge two words' rules.
        # Candidate -> witnessed relation -> support/contradiction. HLR performs
        # actual reachability; deterministic compiler supplies the factual links.
        syms=list('ABCDEFGHIJKLMNOP');random.Random(base.SEED+base.key(p['id'])).shuffle(syms)
        candidates=syms[:n];root,pos,neg=syms[n:n+3];spare=iter(syms[n+3:]);edges={(root,x) for x in [*candidates,pos,neg]};meaning={**dict(zip(candidates,opts)),root:'candidate_set',pos:'support',neg:'contradiction'};provenance=set();features=[]
        for i,rr in enumerate(facts):
            for sign,goal in [('support',pos),('contradict',neg)]:
                ff=[f for f in rr if f['sign']==sign]
                if not ff:continue
                node=next(spare,None)
                if node is None:raise ValueError('relation graph capacity exceeded')
                edges.update(((candidates[i],node),(node,goal)));meaning[node]=ff;features.append(node);provenance.update(x for f in ff for x in f['sources'])
        g=dict(edges=tuple(sorted(edges)),candidates=candidates,goals=[pos,neg],features=features,meaning=meaning) if features else None
        return dict(refs=refs,graph=g,provenance=sorted(provenance))

ORIG_EVIDENCE=base.Evidence
ORIG_NEURAL=base.neural_evidence
ORIG_SCORE=base.score
ORIG_CURRICULUM=base.curriculum
ORIG_MAIN=base.main

def curriculum(records,valid,protected=()):
    data,skip,inv=ORIG_CURRICULUM(records,valid,protected)
    # POS metadata is exposed only for study questions, never from exam labels.
    pos={r['id']:base.audit.pos_family(r['data'].get('part_of_speech','')) for rr in records.values() for r in rr if r['kind'] in ('vocabulary','confused','collocations','phrasal','idioms')}
    for l in base.LESSONS:
        for q in data[l]['train']:
            if q['source_id'] in pos:q['study_pos']=[pos[q['source_id']]]
    return data,skip,inv

def decision(pairs):
    # Never substitute symbolic distance for an unknown neural prediction.
    if not pairs or any(a not in (2,16) or b not in (2,16) for a,b in pairs):return None,[],'HLR_UNCERTAIN'
    possible=[i for i,(a,b) in enumerate(pairs) if b==16];supported=[i for i in possible if pairs[i][0]==2]
    if len(supported)==1:return supported[0],possible,'HLR_VERIFIED'
    if len(possible)==1 and len(pairs)>1:return possible[0],possible,'HLR_ELIMINATION'
    if not possible:return None,[],'HLR_CONFLICT'
    return None,possible,'HLR_NON_UNIQUE'

def neural_evidence(m,models,rows,evidence,d,bs,solve=None):
    out,n=ORIG_NEURAL(m,models,rows,evidence,d,bs,solve=solve)
    for q in rows:
        e=out[q['id']];pairs=e.get('neural_distances',[]);winner,allowed,state=decision(pairs)
        if not e['graph']:state='NO_STRUCTURED_EVIDENCE'
        e.update(winner=winner,allowed=allowed,decision_state=state,bias=[0.]*len(q['options']))
        if winner is not None:e['route']='HLR+Frontier+Controller+semantic'
        elif state=='HLR_NON_UNIQUE' and len(allowed)<len(q['options']):e['route']='HLR+Frontier+Controller+semantic'
        else:e['route']='semantic_'+state.lower()
    return out,n

def score(model,r1,rows,ev,d,torch,memory):
    # Preserve original semantic scorer as trainable subsystem. For cloze use
    # candidate-completed context versus independent study glosses as an extra
    # contextual signal; no hidden source sentence enters scoring.
    sem,_=ORIG_SCORE(model,r1,rows,ev,d,torch,memory)
    if rows[0]['skill']=='cloze':
        texts=[];n=len(rows[0]['options'])
        for q in rows:
            opts=q['options'];refs=ev[q['id']]['refs'];texts += [q['query'].replace('[blank]',o) for o in opts]+(refs if len(refs)==n else opts)
        _,v=base.br3.vectors(model,base.br3.pack(r1,texts,d,memory));v=torch.nn.functional.normalize(v,dim=-1).reshape(len(rows),2*n,-1)
        sem=.5*sem+5*(v[:,:n]*v[:,n:]).sum(-1)
    # Continuous training score remains semantic; discrete HLR selection is
    # handled in evaluate. Verified answers are not claimed to be gradients.
    return sem,sem

def evaluate(model,r1,rows,ev,d,torch,memory):
    model.eval();details=[]
    with torch.no_grad():
        for chunk in base.batches(rows,16):
            a,_=score(model,r1,chunk,ev,d,torch,memory)
            for q,sv in zip(chunk,a.cpu().tolist()):
                e=ev[q['id']];order=sorted(range(len(sv)),key=lambda i:-sv[i]);x=order[0];pred=x
                if abs(sv[order[0]]-sv[order[1]])<1e-7:pred=None
                if e['winner'] is not None:pred=e['winner']
                elif e['decision_state']=='HLR_CONFLICT':pred=None
                elif e['decision_state']=='HLR_NON_UNIQUE' and e['allowed']:
                    oo=[i for i in order if i in e['allowed']];pred=oo[0] if len(oo)==1 or abs(sv[oo[0]]-sv[oo[1]])>=1e-7 else None
                details.append(dict(id=q['id'],skill=q['skill'],expected=q['label'],semantic=x,predicted=pred,correct=pred==q['label'],route=e['route'],hlr_changed=pred is not None and x!=pred,decision_state=e['decision_state']))
    return dict(total=len(details),correct=sum(x['correct'] for x in details),semantic_correct=sum(x['semantic']==x['expected'] for x in details),hlr_active=sum(x['route']=='HLR+Frontier+Controller+semantic' for x in details),hlr_changed=sum(x['hlr_changed'] for x in details),hlr_gained=sum(x['hlr_changed'] and x['correct'] for x in details),hlr_lost=sum(x['hlr_changed'] and x['semantic']==x['expected'] and not x['correct'] for x in details),abstentions=sum(x['predicted'] is None for x in details),decision_states=dict(C.Counter(x['decision_state'] for x in details)),details=details)

def self_test():
    from types import SimpleNamespace
    def q(id,skill,query,opts,label,group='word',role=None,split='train',pos=()):
        return dict(id=id,source_id=id,lesson='grammar' if skill=='grammar' else 'vocabulary',skill=skill,query=query,options=opts,label=label,group=group,role=role,split=split,study_pos=list(pos))
    def fakeinput(id,edges,start,goal,family,size,order):return SimpleNamespace(edges=edges,start=start,goal=goal)
    m=SimpleNamespace(r=SimpleNamespace(r7=SimpleNamespace(Input=fakeinput)))
    def fake(m,models,jobs,d,bs):return [base.dr.cr1.distance(j.edges,j.start,j.goal) for j in jobs]
    train=[q('a','verb_form','walk third person',['walk','walks'],1,'walk','third_person'),q('b','verb_form','talk third person',['talk','talks'],1,'talk','third_person'),q('c','verb_form','help third person',['help','helps'],1,'help','third_person'),q('g','grammar','choose',['she is happy','she are happy'],0),q('h','definition','a small domestic animal',['cat','car'],0,pos=['noun']),q('i','definition','a vehicle with wheels',['cat','car'],1,pos=['noun'])]
    e=StructuredEvidence(train);checks={}
    def ck(name,ok):checks[name]=bool(ok);base.require(ok,name)
    v=q('v','verb_form','jump third person',['jump','jumps'],1,'jump','third_person',split='exam')
    g=q('z','grammar','choose',['he are tired','he is tired'],1,split='exam')
    l=q('l','cloze','a small domestic animal',['car','cat'],1,split='exam')
    # Definition identical to query is intentionally excluded; use new context.
    l['query']='a small domestic animal lives here'
    out,n=neural_evidence(m,{},[v,g,l],e,'cpu',8,solve=fake)
    ck('verb_rule_transfer',out['v']['winner']==1);ck('grammar_person_transfer',out['z']['winner']==1);ck('lexical_evidence',out['l']['winner']==1)
    alt=dict(v,label=0);o,_=neural_evidence(m,{},[alt],e,'cpu',8,solve=fake);ck('key_independence',o['v']==out['v'])
    z=dict(v,options=v['options'][::-1],label=0);o,_=neural_evidence(m,{},[z],e,'cpu',8,solve=fake);ck('order_invariance',o['v']['winner']==0)
    o,_=neural_evidence(m,{},[v],e,'cpu',8,solve=lambda *a:[-1]*len(a[2]));ck('neural_ablation',o['v']['winner'] is None)
    def invert(m,models,jobs,d,bs):return [16 if x==2 else 2 if x==16 else x for x in fake(m,models,jobs,d,bs)]
    o,_=neural_evidence(m,{},[v],e,'cpu',8,solve=invert);ck('neural_counterfactual',o['v']['winner']!=out['v']['winner'])
    ck('irregular_no_suffix_rule',edit_signature('go','went') is None)
    ck('y_rule',apply_edit('study',edit_signature('study','studies'))=='studies')
    ck('doubling_rule',apply_edit('stop',edit_signature('stop','stopping'))=='stopping')
    ck('contradiction_abstains',decision([(2,2),(2,2)])[2]=='HLR_CONFLICT')
    ck('nonunique_no_override',decision([(2,16),(2,16)])[0] is None)
    ck('unknown_not_negative',decision([(2,16),(-1,16)])[0] is None)
    try:e.build(v);raise AssertionError('private accepted')
    except ValueError:ck('private_rejected',True)
    try:StructuredEvidence([v]);raise AssertionError('eval accepted')
    except ValueError:ck('heldout_rejected',True)
    return dict(passed=sum(checks.values()),total=len(checks),checks=checks,HLR_fixture='simulated distance only; real checkpoints required')


# Original Academy utilities and exact checkpoint interfaces.
import copy, json, time, zipfile
from types import SimpleNamespace
audit=base.audit;br3=base.br3;dr=base.dr
require=base.require;read=base.read;write=base.write;norm=base.norm
SEED=base.SEED;LESSONS=base.LESSONS;SPLITS=base.SPLITS
batches=base.batches;accuracy=base.accuracy;compact=base.compact;checkpoint=base.checkpoint
Evidence=StructuredEvidence

import argparse, traceback

def run_r1(a,report):
    report['adapter']='NEXUS-014-ACADEMY-R1';report['adapter_sha256']=hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
    report['limitations']=[x for x in report['limitations'] if not x.startswith('HLR adapter checks actual reachability')]
    report['limitations'].append('Structured rule induction from study-only paradigms and contrast pairs is deterministic. HLR evaluates candidate-specific support/contradiction reachability and controls selection where decisive. Unsupported and ambiguous English remains semantic fallback or abstention. No general-language parser.')
    import torch
    import nexus014a as academy
    import nexus011 as lang
    import nexus012r6 as m
    from nexus.learning import setup,device_for
    from nexus.checkpoint import load
    F=torch.nn.functional;d=device_for(a.device);setup(SEED,d,threads=2);r1=academy.r1
    hashes={str(a.baseline/n):audit.digest(a.baseline/n) for n in audit.EXPECTED};require(all(hashes[str(a.baseline/n)]==h for n,h in audit.EXPECTED.items()),'BR1 snapshot mismatch')
    prev=read(a.previous/'summary.json');require(prev['stage']=='NEXUS-014DR1' and prev['protected_unchanged'] and prev['core_updates']==0,'DR1 provenance mismatch')
    require(prev['gates']['system_exam'] and prev['gates']['document_exam'],'DR1 integrated baseline not validated')
    protected={**prev['protected_after'],**hashes};require(all(Path(p).is_file() and audit.digest(Path(p))==h for p,h in protected.items()),'protected 011/012/BR1 file changed')
    report['dr1_parent_status']=prev['status'];report['protected_before']=protected
    models,_,_=m.r.r9.load_models(SimpleNamespace(small=False,audit_only=False,checkpoints=a.checkpoints),d)
    for v in models.values():v.eval().requires_grad_(False)
    # Restore exactly the parser configuration returned by DR1 rollback.
    cp=a.checkpoints/'NEXUS-011/factorized/selected.pt';st=load(cp);require(st['vocab']==lang.VOC and tuple(st['labels'])==lang.LABELS,'011 parser schema')
    parser0=lang.make_parser('factorized').to(d);parser0.load_state_dict(st['model']);parser0.eval().requires_grad_(False)
    old_train,old_dev,old_exam=dr.c.old_rows(lang)
    if prev['status']=='PASS':
        parser=dr.load_candidate(a.previous/'selected.pt',d)
    else:parser,_,_=dr.expand(lang,parser0,d)
    parser.eval().requires_grad_(False)
    parser_digest=dr.c.snapshot(parser)
    # Load original validated semantic teacher and replay curricula.
    r1src=academy.Archive(a.reports,'NEXUS-013DAR1',a.r1_report);r2src=academy.Archive(a.reports,'NEXUS-013DAR2',a.r2_report)
    f=r1src.obj('curriculum.json');natural=r2src.obj('curriculum.json');mem=r2src.obj('anchor_labels.json')['words']
    teacher=academy.cart.encode_model(r2src.checkpoint('direct_candidate.pt')['state'],d);teacher.eval().requires_grad_(False);model=copy.deepcopy(teacher)
    parent=hashlib.sha256(b''.join(t.detach().cpu().contiguous().numpy().tobytes() for t in teacher.state_dict().values())).hexdigest()
    history={sp:{l:(f[l][sp],{}) for l in r1.LEVELS[:3]}|{'r2_wordnet_memory':(natural[sp],mem),'r2_wordnet_no_memory':(natural[sp],{})} for sp in ('train','dev','exam')}
    history['exam']['r1_wordnet_no_memory']=(f['wordnet']['exam'],{})
    hist_protected={norm(r['gloss']) for sp in ('dev','exam') for rows,_ in history[sp].values() for r in rows}
    data,skips,inventory=curriculum(read(a.baseline/'teaching_records.json'),lambda t:0<len(r1.tokenize(t))<=r1.TOKENS,hist_protected)
    report['inventory_A1']=inventory;report['exclusions']=skips;report['curriculum']={l:{s:len(q) for s,q in ss.items()} for l,ss in data.items()}
    print('SOURCE CURRICULUM',report['curriculum'],flush=True)
    write(a.run/'curriculum_local.json',data)
    held={norm(t) for l in LESSONS for sp in SPLITS[1:] for q in data[l][sp] for t in ([q['query'],q['source_sentence']] if q['skill']=='cloze' else q['options'] if q['skill'].startswith('grammar') else [])}
    blocked=hist_protected|held;replay={k:([r for r in rows if norm(r['gloss']) not in blocked],mm) for k,(rows,mm) in history['train'].items()};require(all(rr for rr,_ in replay.values()),'history replay empty')
    devbase=br3.history_eval(teacher,r1,history['dev'],d);exbase=br3.history_eval(teacher,r1,history['exam'],d)
    # Current study memory is frozen per lesson, contains no validation/exam rows.
    # Previously introduced independent material remains available thereafter.
    study=[];completed=[];attempted=[];updates=0;report['lessons']=[];report['hlr_calls']=C.Counter();rng=random.Random(SEED);state_path=None;best_prior={}
    # Full existing encoder is trainable; no extra parameters. Historical
    # classification and distillation limit catastrophic forgetting.
    for p in model.parameters():p.requires_grad_(True)
    params=list(model.parameters());report['trainable_parameters']=sum(p.numel() for p in params);report['new_parameters']=0
    for lesson in LESSONS:
        ss=data[lesson];rec=dict(lesson=lesson,status='NOT_ASSESSED',rounds=[]);report['lessons'].append(rec)
        if not all(ss[s] for s in ('train','dev','exam')):rec['reason']='insufficient independent source questions';continue
        study+=ss['train'];memory=Evidence(study);active=[*attempted,lesson];attempted.append(lesson)
        all_dev=[q for l in active for q in data[l]['dev']];ev,n=neural_evidence(m,models,ss['train']+all_dev,memory,d,a.eval_batch);report['hlr_calls']['study_and_dev']+=n
        start=br3.snapshot(model);current_lr=a.lr;opt=torch.optim.AdamW(params,lr=current_lr,weight_decay=.001,foreach=False);exposure=C.Counter()
        initial={l:evaluate(model,r1,data[l]['dev'],ev,d,torch,mem) for l in active};rec['initial']={l:compact(x) for l,x in initial.items()}
        # Keep previous lesson competence; current source evidence may change
        # as new lessons enter the memory, hence validate all seen lessons.
        floors={l:max(best_prior.get(l,0.)-.01,a.mastery if l in completed else 0.) for l in active if l!=lesson}
        best=start;best_acc=accuracy(initial[lesson]);selected_round=0;streak=0;last=0;mastered=False;best_safe=False
        for epoch in range(a.rounds+1):
            vals={l:evaluate(model,r1,data[l]['dev'],ev,d,torch,mem) for l in active}
            ret=br3.history_compare(history['dev'],devbase,br3.history_eval(model,r1,history['dev'],d));safe=br3.safe_history(ret) and all(accuracy(vals[l])+1e-9>=floor for l,floor in floors.items())
            acc=accuracy(vals[lesson]);qualified=safe and acc>=a.mastery;streak=streak+1 if qualified else 0
            if safe and (not best_safe or acc>best_acc+1e-9):best=br3.snapshot(model);best_acc=acc;selected_round=epoch;last=epoch;best_safe=True
            rec['rounds'].append(dict(round=epoch,updates=updates,learning_rate=current_lr,system={l:compact(x) for l,x in vals.items()},retention=ret,safe=safe,mastery_streak=streak));print('ACADEMY',lesson,'ROUND',epoch,'SYSTEM',vals[lesson]['correct'],'/',vals[lesson]['total'],'HLR ACTIVE',vals[lesson]['hlr_active'],'RETENTION',safe,'STREAK',streak,flush=True)
            if streak>=2 or (epoch==0 and qualified):
                best=br3.snapshot(model);selected_round=epoch;best_acc=acc;mastered=True;rec['mastery_basis']='preexisting_validation_mastery' if epoch==0 else 'two_consecutive_validation_rounds';break
            if epoch==a.rounds or (epoch>=a.patience and epoch-last>=a.patience):break
            if not safe:
                model.load_state_dict(best if best_safe else start);current_lr=max(current_lr*.5,a.lr/32);opt=torch.optim.AdamW(params,lr=current_lr,weight_decay=.001,foreach=False)
            train_eval=evaluate(model,r1,ss['train'],ev,d,torch,mem)
            wrong={x['id'] for x in train_eval['details'] if not x['correct']}
            recovered={x['id'] for x in train_eval['details'] if x['correct'] and x['semantic']!=x['expected'] and ev[x['id']]['winner']==x['expected']}
            # Select distinct unresolved examples first, then HLR-corrected
            # examples as teaching targets for the semantic subsystem. Never
            # treat an incorrect HLR decision as a teacher label.
            focus=[q for q in ss['train'] if q['id'] in wrong|recovered]
            rng.shuffle(focus);focus.sort(key=lambda q:(q['id'] not in wrong,exposure[q['id']]))
            # Bounded batches followed by real validation, not full-dataset
            # brute force. Rotate low-exposure examples across rounds.
            focus=focus[:a.batch*12]
            rec['rounds'][-1].update(system_errors=len(wrong),hlr_verified_teaching_targets=len(recovered),selected_teaching_examples=len(focus))
            groups=batches(focus,a.batch,rng)
            if not groups:
                rec['rounds'][-1]['stop_reason']='no unresolved or HLR-recovered study examples';break
            for chunk in groups:
                model.train();opt.zero_grad(set_to_none=True);sem,integrated=score(model,r1,chunk,ev,d,torch,mem);y=torch.tensor([q['label'] for q in chunk],device=d)
                # Source labels are allowed ONLY for study. HLR-verified
                # recoveries guide which semantic associations to consolidate;
                # no gradient is fabricated through the frozen HLR solver.
                per=F.cross_entropy(sem,y,reduction='none')
                weights=torch.tensor([1.5 if q['id'] in recovered else 1. for q in chunk],device=d,dtype=per.dtype)
                loss=(per*weights).sum()/weights.sum()
                exposure.update(q['id'] for q in chunk)
                k=list(replay)[updates%len(replay)];rr,mm=replay[k];rt=r1.tensorize(rng.sample(rr,min(2*len(chunk),len(rr))),d,mm)
                with torch.no_grad():tl,tv=br3.vectors(teacher,rt)
                ml,mv=br3.vectors(model,rt);loss=loss+F.cross_entropy(ml,rt[-1])+2*F.kl_div(F.log_softmax(ml/2,dim=-1),F.softmax(tl/2,dim=-1),reduction='batchmean')*4+.5*(1-F.cosine_similarity(mv,tv,dim=-1).mean())
                # Replay earlier Academy skills, not their evaluation labels.
                prior=[q for l in active[:-1] for q in data[l]['train']]
                if prior:
                    sample=rng.sample(prior,min(len(chunk)//2,len(prior)));missing=[q for q in sample if q['id'] not in ev]
                    if missing:
                        e2,n=neural_evidence(m,models,missing,memory,d,a.eval_batch);ev.update(e2);report['hlr_calls']['replay']+=n
                    for sub in batches(sample,a.batch):
                        _,z=score(model,r1,sub,ev,d,torch,mem);loss=loss+.25*len(sub)/len(sample)*F.cross_entropy(z,torch.tensor([q['label'] for q in sub],device=d))
                require(bool(torch.isfinite(loss)),'nonfinite training loss');loss.backward();torch.nn.utils.clip_grad_norm_(params,1.,error_if_nonfinite=True);opt.step();updates+=1
        rec['study_examples']=len(ss['train']);rec['distinct_exposures']=len(exposure);rec['total_exposures']=sum(exposure.values());model.load_state_dict(best if best_safe else start);rec['selected_round']=selected_round;rec['selected_accuracy']=best_acc;rec['status']='MASTERED' if mastered else 'SAFE_PROGRESS_BELOW_MASTERY' if selected_round else 'NOT_MASTERED_NO_SAFE_GAIN'
        if mastered:completed.append(lesson)
        # Always save independently selected safe progress; failure in another
        # lesson never deletes previous checkpoint. No final global rollback.
        if best_safe:
            state_path=a.run/(lesson+'_selected.pt');rec['checkpoint_sha256']=checkpoint(state_path,model,lesson,mastered,parent,updates);best_prior.update({l:accuracy(evaluate(model,r1,data[l]['dev'],ev,d,torch,mem)) for l in active})
        write(a.run/'progress.json',report['lessons']);print('LESSON END',lesson,rec['status'],flush=True)
    # Independent exam: run after all selection. Fresh HLR inference, no
    # report reuse, evidence still contains only study material.
    evidence=Evidence(study);exam_rows=[q for l in LESSONS for sp in ('exam','transfer') for q in data[l][sp]];ev,n=neural_evidence(m,models,exam_rows,evidence,d,a.eval_batch);report['hlr_calls']['exam']=n
    report['exam']={l:{sp:dict(initial=evaluate(teacher,r1,data[l][sp],ev,d,torch,mem),final=evaluate(model,r1,data[l][sp],ev,d,torch,mem)) for sp in ('exam','transfer') if data[l][sp]} for l in LESSONS}
    # Exam audit contains real predictions and graph provenance, no full source corpus.
    report['exam_evidence']={qid:{k:v for k,v in e.items() if k!='refs'} for qid,e in ev.items() if e['graph'] is not None}
    ret=br3.history_compare(history['exam'],exbase,br3.history_eval(model,r1,history['exam'],d));report['historical_retention']=ret
    # Live controlled system regression with the exact DR1 restored parser.
    control,_=dr.rows_for(lang,old_train+old_dev+old_exam);controlled={}
    for li,(l,ss) in enumerate(control.items()):
        s,_,_=dr.evaluate_system(lang,m,models,parser,ss['exam'],d,a.eval_batch,90000+li*10000);controlled[l]=compact(s)
    doc=dr.document_exam(lang,m,models,parser,control,d,a.eval_batch,24);report['controlled_regression']=dict(lessons=controlled,documents={k:v for k,v in doc.items() if k!='records'})
    report['controlled_reference_reproduced']=all(controlled[l]['correct']==prev['system_exam'][l]['correct'] for l in controlled) and doc['hybrid_exact']==prev['document_exam']['hybrid_exact']
    report['parser_unchanged']=all(torch.equal(t,parser.state_dict()[k].cpu()) for k,t in parser_digest.items())
    protected.update(r1src.inputs);protected.update(r2src.inputs);report['protected_before']=protected
    require(all(audit.digest(Path(p))==h for p,h in protected.items()),'protected state modified')
    require(report['parser_unchanged'],'parser changed');report['protected_unchanged']=True
    report['updates']=updates;report['completed']=completed;report['latest_safe_validation_checkpoint']=str(state_path) if state_path else None
    report['study_memory']={'records':len(study),'source_ids':sorted({q['source_id'] for q in study}),'source':'BR1 training split; curriculum_local.json reconstructs memory'}
    eligible=[l for l in LESSONS if data[l]['train'] and data[l]['dev'] and data[l]['exam']]
    exam_pass=all(accuracy(report['exam'][l]['exam']['final'])>=a.mastery for l in eligible)
    transfer_pass=all(accuracy(res['transfer']['final'])>=a.mastery for res in report['exam'].values() if 'transfer' in res)
    retention_ok=br3.safe_history(ret);gates=dict(all_eligible_lessons_mastered=set(eligible)==set(completed),all_four_assessed=len(eligible)==4,exam_mastery=exam_pass,transfer_mastery=transfer_pass,retention=retention_ok,controlled_regression=report['controlled_reference_reproduced'],hlr_exam_executed=n>0,hlr_discriminating_evidence=any(e['route']=='HLR+Frontier+Controller+semantic' for e in ev.values()))
    report['gates']=gates;report['status']='INTERNAL_WRITTEN_EXAM_PASS' if all(gates.values()) else 'EXAM_EXECUTED_PARTIAL'
    # Held-out exam never changes checkpoint selection. Unsafe candidates are
    # not promoted; per-lesson validation checkpoints are retained for audit.
    report['promoted']=all(gates.values());
    if report['promoted']:report['selected_sha256']=checkpoint(a.run/'selected.pt',model,'A1_internal_written',True,parent,updates)
    for l,v in report['exam'].items():
        for sp,res in v.items():print('EXAM',l,sp,'SYSTEM',res['final']['correct'],'/',res['final']['total'],'SEMANTIC',res['final']['semantic_correct'],'HLR CHANGED',res['final']['hlr_changed'],flush=True)
    print('GATES',gates,flush=True)

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--self-test',action='store_true');p.add_argument('--baseline',type=Path,default=Path('runs/NEXUS-014BR1'));p.add_argument('--previous',type=Path,default=Path('runs/NEXUS-014DR1'));p.add_argument('--checkpoints',type=Path,default=Path('runs'));p.add_argument('--reports',type=Path,default=Path('runs'));p.add_argument('--r1-report',type=Path);p.add_argument('--r2-report',type=Path);p.add_argument('--run',type=Path,default=Path('runs/NEXUS-014-ACADEMY-R1'));p.add_argument('--device',choices=('cpu','cuda','auto'),default='cpu');p.add_argument('--rounds',type=int,default=8);p.add_argument('--patience',type=int,default=3);p.add_argument('--batch',type=int,default=16);p.add_argument('--eval-batch',type=int,default=16);p.add_argument('--lr',type=float,default=.00005);p.add_argument('--mastery',type=float,default=.9);a=p.parse_args()
    tests=self_test();print('SELF TEST',tests,flush=True)
    if a.self_test:return
    require(2<=a.rounds<=24 and 2<=a.patience<=a.rounds and 4<=a.batch<=32 and 1<=a.eval_batch<=64 and 0<a.lr<=.002 and .8<=a.mastery<=1,'invalid budget')
    a.run.mkdir(parents=True,exist_ok=False);t=time.perf_counter();report=dict(stage='NEXUS-014-ACADEMY-R1',status='BLOCKED',self_tests=tests,core_updates=0,limitations=['Internal source-alignment written A1 exam, not CEFR certification. No listening, speaking, free writing or comprehensive reading.','HLR adapter checks actual reachability over deterministic lexical overlaps and grammar contrast patterns derived from study data. Not general syntactic parsing; coverage and decision changes are reported. Missing evidence is not a negative fact.','Semantic encoder and existing associative anchor memory remain active. 011 parser is frozen and evaluated on its supported relational domain; not forced onto unsupported natural English.','Source-key cloze distractors may admit multiple plausible answers; exact matched forms only. Studied definitions can precede held-out usage; transfer means not deliberately studied in this run.','Full profiles remain inventory, not fabricated lessons. A failed lesson does not erase prior independently selected validation checkpoints. Validation checkpoint is not exam-certified.','The DR1 controlled regression uses its original simulated witnesses; A1 evidence is independent training material, not simulated gold worlds.'])
    try:run_r1(a,report)
    except Exception as e:report.update(error=str(e),traceback=traceback.format_exc());print(report['traceback'],flush=True)
    finally:
        report['seconds']=time.perf_counter()-t;write(a.run/'summary.json',report);archive=a.run.parent/f'NEXUS-014-ACADEMY-R1_report_{time.time_ns()}.zip'
        with zipfile.ZipFile(archive,'x',zipfile.ZIP_DEFLATED) as z:
            z.write(a.run/'summary.json','summary.json');z.write(Path(__file__),'source/nexus014academyr1.py');z.write(Path(base.__file__),'source/nexus014academy.py')
            if (a.run/'progress.json').exists():z.write(a.run/'progress.json','progress.json')
            for name in ('provenance.json','attribution.json','source_catalog.json'):
                if (a.baseline/name).is_file():z.write(a.baseline/name,'source_manifests/'+name)
        print(report['status'],'REPORT',archive,flush=True)
if __name__=='__main__':main()
