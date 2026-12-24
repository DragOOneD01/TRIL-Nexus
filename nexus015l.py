"""NEXUS-015L — bounded causal problem-solving bridge over JR2.
No external LLM, domain solution catalogue, training or checkpoint modification.
Structured action models: explicit preconditions/effects, unknown != false,
state graph checked by original HLR/Frontier. Free English: finite goal/obstruction
adapter, public source discovery via original Investigator, attributed candidate
options, no unsupported assertion of feasibility. All world facts are assumptions.
Run from TRIL-Nexus alongside existing nexus015jr2.py. --offline disables live web.
"""
import argparse, copy, json, re, time, traceback, zipfile
from collections import deque
from pathlib import Path
import nexus015jr2 as jr2
j=jr2.j; ir3=jr2.ir3; c=jr2.c; CHECK=c.require

# Generic action/state interface. No domain-specific action library.
MAX_STATES=14  # terminal node leaves one slot in original HLR graph
MAX_DEPTH=5

def literals(v):
    CHECK(isinstance(v,list) and len(v)<=24,'Expected a bounded list of state literals')
    CHECK(all(isinstance(x,str) and re.fullmatch(r'!?[a-zA-Z][a-zA-Z0-9_ -]{0,47}',x) for x in v),'Invalid state literal')
    s=frozenset(x.strip().lower() for x in v)
    CHECK(not any(neg(x) in s for x in s),'Contradictory literals')
    return s

def neg(v):return v[1:] if v.startswith('!') else '!'+v

def compile_model(p):
    CHECK(isinstance(p,dict),'Expected a causal model object')
    initial=literals(p.get('initial'));goal=literals(p.get('goal'));CHECK(goal,'Missing goal')
    aa=p.get('actions');CHECK(isinstance(aa,list) and len(aa)<=24,'Invalid action inventory')
    actions=[];names=set()
    for a in aa:
        CHECK(isinstance(a,dict),'Invalid action');name=a.get('name')
        CHECK(isinstance(name,str) and 0<len(name)<=100 and name not in names,'Invalid/duplicate action name');names.add(name)
        pre=literals(a.get('requires',[]));eff=literals(a.get('effects'));CHECK(eff,'Action missing effects')
        actions.append(dict(name=name,requires=pre,effects=eff))
    return initial,goal,actions

def advance(state,action):
    req=action['requires'];blocked=sorted(x for x in req if neg(x) in state);missing=sorted(req-state)
    if blocked:return None,blocked,[]
    if missing:return None,[],missing
    eff=action['effects'];return (state-{neg(x) for x in eff})|eff,[],[]

def explore(p,neural=None,cap=MAX_STATES,depth=MAX_DEPTH):
    """Finite host transition enumeration, not a learned causal dynamics model.
    Neural solver receives independent graph evidence, never the BFS answer.
    Missing preconditions are not assumed and do not produce certified edges.
    """
    initial,goal,aa=compile_model(p);states=[initial];ids={initial:0};paths={0:[]};q=deque([0]);edges=set();trans=[];unknown=[];blocked=[];truncated=False;terminal='goal';goals=[]
    while q:
        u=q.popleft();s=states[u]
        if goal<=s:goals.append(u);continue
        for a in aa:
            nxt,b,m=advance(s,a)
            if b or m:
                rec=dict(state=u,action=a['name'],conditions=b or m)
                (blocked if b else unknown).append(rec);continue
            if nxt==s:continue
            if nxt not in ids:
                if len(states)>=cap or len(paths[u])>=depth:truncated=True;continue
                ids[nxt]=len(states);states.append(nxt);paths[ids[nxt]]=paths[u]+[a['name']];q.append(ids[nxt])
            v=ids[nxt];edges.add((f's{u}',f's{v}'));trans.append(dict(start=u,end=v,action=a['name']))
    edges.update((f's{u}',terminal) for u in goals)
    # The original graph adapter rejects empty edge lists. An isolated edge is
    # independent synthetic plumbing, disconnected from start and goal.
    if not edges:edges.add(('isolated_a','isolated_b'))
    graph=dict(edges=[list(e) for e in sorted(edges)],start='s0',goal=terminal)
    best=min((len(paths[u])+1 for u in goals),default=16)
    # Retain different actions leading to the same state as different plans.
    # Bound path enumeration separately from state expansion; no cyclic plans.
    options=[];todo=deque([(0,[],frozenset({0}))]);expanded=0
    while todo and len(options)<24 and expanded<256:
        u,path,visited=todo.popleft();expanded+=1
        if u in goals:
            if path not in options:options.append(path)
            continue
        if len(path)>=depth:continue
        for tr in trans:
            if tr['start']==u and tr['end'] not in visited:todo.append((tr['end'],path+[tr['action']],visited|{tr['end']}))
    out=dict(initial=sorted(initial),goal=sorted(goal),states=[sorted(s) for s in states],transitions=trans,blocked=blocked,unknown_preconditions=unknown,search_truncated=truncated,alternative_enumeration_truncated=bool(todo),graph=graph,structural_distance=best,plans=options,neural=None)
    if neural is not None:
        try:out['neural']=neural(graph)
        except Exception as exc:out['neural']=dict(status='ERROR',reason=str(exc))
    nd=(out['neural'] or {}).get('distance');out['neural_agreement']=nd==best if nd is not None else None
    # No proof of impossibility from incomplete input or truncated search.
    out['status']='MODEL_PLAN' if goals else 'MODEL_UNRESOLVED'
    return out

# Finite, domain-independent goal and event grammar; no action answers here.
GOAL_HEAD=re.compile(r'\b(?:what|which)\b[^.!?]{0,100}\b(?:options?|alternatives?|ways?|actions?|solutions?|steps?)\b|\bhow\s+(?:can|could|should|would|do|does)\b',re.I)
EVENT=re.compile(r'\b(?:fail(?:s|ed|ure)?|break(?:s|down)?|broke|broken|cut\s+off|shut\s+down|stop(?:s|ped)?|lost|loss|unavailable|blocked|outage|disrupted|interrupt(?:ed|ion)?|disconnect(?:ed)?|no\s+longer|cannot|can.t|unable|runs?\s+out|ran\s+out|not\s+working)\b',re.I)
GENERIC=set('option options alternative alternatives way ways action actions solution solutions step steps problem situation thing things happen happens happened please possible available get keep make use need have has could can should would now then still middle end start'.split())
# Local-only for named/private/personal requests. Public queries constructed from
# bounded lowercase noun/event terms, not the original prompt or dialogue history.
PRIVATE=set('i me my mine you your yours we our ours us he she his her they their them'.split())
SENSITIVE=set('password secret token credential credentials address phone email account personal private confidential medical diagnosis bank'.split())

def lex(s,sem):return {j.singular(w) for w in j.words(s,sem.tokenize) if w not in GENERIC and len(w)>1}

def subject_from(s,sem):
    # Prefer the initial explicit noun phrase (a/the ...). Verb grammar is narrow.
    t=list(sem.tokenize(s));skip={'a','an','the','this','that'};verbs={'is','are','was','were','has','have','had','runs','run','ran','uses','use','used','works','work','worked','needs','need','moves','move','fails','failed','stopped','stops','operates','operate','depends','must','can','will','should','gets','got','lost','went','became','becomes'}
    if not t:return []
    if t[0] in skip:t=t[1:]
    if not t or t[0] in PRIVATE or not t[0].isalpha():return []
    out=[]
    for w in t[:4]:
        if w in verbs or w in j.STOP or not w.isalpha():break
        out.append(w)
    return out[:2]  # bounded proposal, not certified coreference

def problem_frame(q,sem):
    text,parts=jr2.split_turn(q);speech=jr2.speech(text,sem);focus=j.focus(text)
    if speech['kind']!='QUESTION' or not GOAL_HEAD.search(focus):return None
    narration=[p for p in parts if not GOAL_HEAD.search(p) and '?' not in p]
    if not narration:return None
    events=[p for p in narration if EVENT.search(p)]
    if not events:return None
    actor=subject_from(narration[0],sem)
    if not actor:return None
    m=re.search(r'\bto\s+([^.!?]+)',focus,re.I)
    if m:goal=m.group(1).strip()
    else:
        direct=re.match(r'^\s*(?:what|which)\s+(?:options?|alternatives?|ways?|actions?|solutions?|steps?)\s+(?:can|could|should|would|will)\s+(.+)$',focus,re.I)
        goal=direct.group(1).strip() if direct else re.sub(r'^\s*how\s+(?:can|could|should|would|do|does)\s+','',focus,flags=re.I).strip()
    if not goal:return None
    # An unrecognized language or a personal context is never auto-published.
    ts=set(sem.tokenize(text));proper=re.findall(r'(?<![.!?]\s)(?<!^)\b[A-Z][a-z]{2,}\b',text)
    public=bool(re.match(r'^(?:a|an|the)\s+',narration[0],re.I)) and not bool(ts&(PRIVATE|SENSITIVE)) and not proper and '@' not in text and not re.search(r'\d{3,}',text)
    return dict(actor=actor,initial=narration[0],obstructions=events,goal=goal,question=focus,public=public,interpretation='FINITE_CAUSAL_FRAME_HYPOTHESIS')

def public_queries(f,sem):
    if not f['public']:return []
    actor=f['actor'];aset=set(actor);event=' '.join(f['obstructions']);initial=f['initial']
    def terms(t):return list(dict.fromkeys(w for w in j.words(t,sem.tokenize) if w not in GENERIC and w not in aset and w.isascii()))
    e=terms(event);m=terms(initial);g=terms(f['goal']);out=[]
    def add(words):
        text=' '.join(dict.fromkeys(words[:8]));
        if len(text.split())>=2 and len(text)<=100 and text not in out:out.append(text)
    # Generic disruption reformulation; no domain-specific solution names.
    em=EVENT.search(event);near=terms(event[max(0,em.start()-50):em.start()])[-2:] if em else []
    add(actor+near[-1:]+['failure']);add(actor+e[-4:]+['alternatives']);add(actor+m[-2:]+near+['failure']);add(actor+e[-3:]+['recovery']);add(actor+g[-3:]+['alternatives']);add(actor+m[-3:]+['backup'])
    return out[:6]

# Generic lexical action cues. Only source-derived passages enter the option list.
ACTION=re.compile(r'\b(?:can|could|may|might|must|should)\s+(?:be\s+)?[a-z]+|\b(?:is|are|was|were)\s+(?:used|designed|able|required|needed)\s+to\b|\b(?:allows?|enables?|permits?|provides?|requires?|alternatives?|backup|replacement|rescue|recovery)\b',re.I)
CONDITION=re.compile(r'\b(?:if|unless|provided that|only when|requires?|depending on|subject to|in case of|when)\b',re.I)
NEGATIVE=re.compile(r'\b(?:cannot|can not|could not|may not|must not|never|not allowed|unable to|prohibited)\b',re.I)

def options_from(doc,f,sem):
    actor={j.singular(w) for w in f['actor']};ob=lex(' '.join(f['obstructions'])+' '+f['initial'],sem)-actor;goal=lex(f['goal'],sem)-actor
    rows=[];titlewords=lex(doc['title'],sem)
    for p in j.passages(doc['text'],sem,limit=96,cap=900):
        if p.lstrip().startswith(('|','{{','[[','}}','==')) or len(p)<24 or not ACTION.search(p):continue
        ws=lex(p,sem);actorhit=actor&ws;context=actor&titlewords;eventhit=ob&ws;goalhit=goal&ws
        if not (actorhit or context) or not (eventhit or goalhit or (actorhit and CONDITION.search(p))):continue
        # No positive option from locally negative evidence. Preserve restrictions
        # separately and never turn a source modal into a guaranteed capability.
        kind='RESTRICTION_CANDIDATE' if NEGATIVE.search(p) else 'OPTION_CANDIDATE'
        rows.append(dict(text=p,kind=kind,actor_bound=bool(actorhit),title_context=bool(context),obstruction_terms=sorted(eventhit),goal_terms=sorted(goalhit),condition_present=bool(CONDITION.search(p)),source_url=doc['source_url'],raw_sha256=doc['raw_sha256'],title=doc['title'],verification='UNVERIFIED_APPLICABILITY'))
    if not rows:return []
    ranks=dict(sem.rank(' '.join(f['actor'])+' '+f['goal'],[r['text'] for r in rows[:80]]));rows=rows[:80]
    for k,row in enumerate(rows):row['semantic_score']=ranks.get(k)
    return sorted(rows,key=lambda r:(r['actor_bound'],bool(r['goal_terms']),len(r['obstruction_terms']),r['semantic_score'] if r['semantic_score'] is not None else -2),reverse=True)[:6]

def acquire(f,sem,net,policy,mem,a,turn):
    info=dict(searches=[],documents=[],observations=[],policy=[],options=[],restrictions=[],errors=[]);candidates={};attempted=set();seen_text=set();qcount=0;dcount=0
    queries=public_queries(f,sem);scope='015l:'+c.digest([f['actor'],f['goal'],f['obstructions'],turn]);actor=set(j.singular(w) for w in f['actor']);ob=lex(' '.join(f['obstructions'])+' '+f['initial'],sem)-actor
    for n,query in enumerate(queries):
        if qcount>=a.query_limit or dcount>=a.doc_limit or not net.available:break
        host=j.HOSTS[n%len(j.HOSTS)];qcount+=1;event=dict(host=host,query=query);info['searches'].append(event);print('  [search]',host,query,flush=True)
        try:
            for e in net.search(host,query):candidates.setdefault(e['host']+':'+str(e['pageid']),e)
        except Exception as exc:event['error']=str(exc);continue
        keys=[k for k in candidates if k not in attempted]
        if not keys:continue
        texts=[candidates[k]['title']+' '+candidates[k]['snippet'] for k in keys];ranks=dict(sem.rank(query,texts))
        # Ground the candidates before semantic ranking; no fabricated trust.
        order=sorted(range(len(keys)),key=lambda i:(bool(actor&lex(texts[i],sem)),len(ob&lex(texts[i],sem)),ranks.get(i) if ranks.get(i) is not None else -2),reverse=True)
        keys=[keys[i] for i in order if actor&lex(texts[i],sem)][:12]
        if not keys:continue
        def fetch(k):
            nonlocal dcount
            attempted.add(k)
            if dcount>=a.doc_limit or not net.available:return None,'NETWORK_UNAVAILABLE'
            dcount+=1;print('  [read]',candidates[k]['title'],flush=True)
            try:
                doc=net.fetch(candidates[k]);rows=options_from(doc,f,sem)
                info['documents'].append({**{k:v for k,v in doc.items() if k!='text'},'extracted':rows})
                fresh=[]
                for r in rows:
                    key=r['text'].casefold()
                    if key in seen_text:continue
                    seen_text.add(key);fresh.append(r);info['options' if r['kind']=='OPTION_CANDIDATE' else 'restrictions'].append(r)
                # This observation concerns existence of a new textual candidate,
                # NOT the actual truth or feasibility of its action.
                value=2 if any(r['kind']=='OPTION_CANDIDATE' for r in fresh) else None
                status='NEW_TEXTUAL_OPTION_WITNESS' if value==2 else 'UNKNOWN_NO_NEW_PARSED_OPTION'
                info['observations'].append(dict(source=k,value=value,status=status));return value,status
            except Exception as exc:info['errors'].append(dict(source=k,error=str(exc)));return None,'ACQUISITION_FAILED'
        # The same original Investigator/Verifier chooses the next document.
        # Scope per acquisition round avoids treating an earlier existential
        # witness as proof of all alternatives, while the journal is retained.
        try:info['policy'].append(policy(keys,scope+':'+str(n),mem,fetch,min(2,a.doc_limit-dcount)))
        except Exception as exc:info['errors'].append(dict(stage='investigator',error=str(exc)))
        if len(info['options'])>=3 and len({r['source_url'] for r in info['options']})>=2:break
    info.update(query_count=qcount,document_count=dcount,network_blocked=net.blocked);return info

# Source-to-action bridge. Only an explicit purpose clause supplies an effect.
# Unknown preconditions and actor/effect ambiguity never silently become true.
PURPOSE=re.compile(r"\b(can|could|may|might)\s+(.{2,130}?)\s+(?:in order to|to)\s+([^.;!?]{2,100})[.;!?]?$",re.I)
IF_HEAD=re.compile(r"^\s*if\s+([^,]{2,120}),\s*(.+)$",re.I)

def phrase(t,sem):
    return ' '.join(j.singular(w) for w in sem.tokenize(t) if w.isalpha() and w not in {'a','an','the','to','it','its'})

def source_action_models(frame,options,sem,neural):
    """Map explicit purpose claims into a hypothetical action graph.
    No general natural-language entailment: exact goal binding, attributed
    preconditions. Each graph tests an IF model, not actual world feasibility.
    We do not splice different documents into an unsupported chain.
    """
    out=[];goal=phrase(frame['goal'],sem);actor=phrase(' '.join(frame['actor']),sem)
    if not goal or not actor:return out
    for row in options[:12]:
        text=row['text'].strip();m=IF_HEAD.match(text);condition=m.group(1).strip() if m else None;clause=m.group(2) if m else text
        hit=PURPOSE.search(clause)
        if not hit or not row['actor_bound'] or NEGATIVE.search(text):continue
        # Only exact source subject and purpose match are allowed. A statement
        # about a different entity or an approximate goal remains a quotation.
        if phrase(clause[:hit.start()],sem)!=actor or phrase(hit.group(3),sem)!=goal:continue
        action=hit.group(2).strip();condition_bound=bool(condition and any(phrase(e,sem)==phrase(condition,sem) for e in frame['obstructions']))
        # Hypothetical available capability is explicit, never asserted as true.
        requires=['capability'];initial=['capability']
        if condition:requires.append('source condition');initial.append('source condition')
        model=dict(initial=initial,goal=['objective'],actions=[dict(name=action,requires=requires,effects=['objective'])]);z=explore(model,neural)
        out.append(dict(action=action,effect=hit.group(3),condition=condition,condition_stated_by_user=condition_bound,assumptions=['The described capability is available in this instance']+([condition] if condition and not condition_bound else []),source_url=row['source_url'],raw_sha256=row['raw_sha256'],text=text,hypothetical_graph=z,verification='CONDITIONAL_TEXT_MODEL_ONLY'))
    return out

def render(out):
    if out['status'] in ('MODEL_PLAN','MODEL_UNRESOLVED'):
        if out['plans']:
            p=out['plans'][0];s='Under your supplied action model, a candidate plan is: '+(' -> '.join(p) if p else 'the goal is already satisfied')+'.'
        else:s='I did not find an applicable plan in the supplied action model. This does not prove that no solution exists.'
        if out['unknown_preconditions']:s+=' Some actions require facts that have not been established: '+', '.join(sorted({v for r in out['unknown_preconditions'] for v in r['conditions']})[:8])+'.'
        if out['neural_agreement'] is True:s+=' The original neural reachability solver agrees with the structural graph.'
        elif out['neural_agreement'] is False:s+=' The neural and structural results disagree; I cannot certify the graph inference.'
        else:s+=' Neural reachability is unresolved.'
        if len(out['plans'])>1:s+=' Other candidate plans: '+'; '.join(' -> '.join(p) for p in out['plans'][1:5])+'.'
        return s+' Real-world feasibility still depends on the assumptions you supplied.'
    if out['status']=='CAUSAL_HYPOTHESES':
        f=out['frame'];inv=out['investigation'];s='I interpret the objective as '+f['goal']+'. The reported obstacle is: '+' '.join(f['obstructions'])+' '
        if inv.get('options'):
            s+='I found these source-derived possibilities, but their applicability has not been verified:'
            for i,o in enumerate(inv['options'][:5],1):s+='\n'+str(i)+'. '+o['text']+' ['+o['source_url']+']'
            if inv.get('restrictions'):s+='\nPossible restriction: '+inv['restrictions'][0]['text']+' ['+inv['restrictions'][0]['source_url']+']'
            for h in out.get('source_action_models',[])[:3]:
                s+='\nAssuming '+(' and '.join(h['assumptions']))+', the source describes the action '+h['action']+' for the stated objective.'
                if h['hypothetical_graph']['neural_agreement'] is True:s+=' Neural reachability agrees with this hypothetical action graph.'
                elif h['hypothetical_graph']['neural_agreement'] is False:s+=' Neural reachability disagrees with the graph; this is unresolved.'
            s+='\nI would need to establish the required conditions and whether each option achieves the stated objective.'
        else:s+='I have not established an applicable alternative from the available evidence.'
        if 'reused_turn' in inv:s+=' I reused intact source snapshots from an earlier turn.'
        if out.get('offline'):s+=' Online acquisition is disabled.'
        elif not f['public']:s+=' I kept the conversation local because public query safety could not be established.'
        elif inv.get('network_blocked'):s+=' The provider stopped further requests.'
        return s
    return jr2.realize(out)

def causal_key(f):return c.digest(['015l-v1',f['actor'],f['initial'].casefold(),[v.casefold() for v in f['obstructions']],f['goal'].casefold()])

def cached_causal(dialog,net,a,f):
    """Reuse exact problem scope and only content-addressed, intact snapshots.
    Stored passages stay hypotheses. Changed conditions never reuse this result.
    """
    roots=[]
    if hasattr(net.backend,'root'):roots.append(Path(net.backend.root))
    if getattr(a,'dialog_memory',None):roots.append(a.dialog_memory.parent/'documents')
    def intact(row):
        digest=row.get('raw_sha256','')
        return bool(re.fullmatch(r'[0-9a-f]{64}',digest) and any((root/(digest+'.json')).is_file() and c.sha(root/(digest+'.json'))==digest for root in roots))
    for key in reversed(dialog.keys('turn/')):
        row=dialog.get(key);out=row['output']
        if out.get('causal_key')!=causal_key(f):continue
        inv=out.get('investigation',{});options=[r for r in inv.get('options',[]) if intact(r)];restrictions=[r for r in inv.get('restrictions',[]) if intact(r)]
        if options:return dict(options=options,restrictions=restrictions,searches=[],documents=[],errors=[],network_blocked=net.blocked,reused_turn=row['turn'],query_count=0,document_count=0)
    return None

class Session(jr2.Session):
    def respond(self,raw,turn):
        q,_=jr2.split_turn(raw)
        # Direct structured action model is independent evidence, bypasses parser.
        if q.startswith('plan '):
            return explore(json.loads(q[5:]),lambda graph:ir3.graph_command(json.dumps(graph),self.x,self.a))
        try:frame=problem_frame(q,self.sem)
        except Exception:frame=None
        # Never route a causal question around an independently supported JR2
        # result. For a recognized causal goal, don't let parser rejection veto
        # the independent acquisition path.
        try:base=super().respond(raw,turn)
        except Exception as exc:
            if frame is None:raise
            base=dict(status='CLARIFY_LOCAL',parser_error=str(exc))
        if base['status']!='CLARIFY_LOCAL' or frame is None:return base
        inv=cached_causal(self.dialog,self.net,self.a,frame)
        if inv is None:inv=dict(searches=[],documents=[],options=[],restrictions=[],errors=[],network_blocked=self.net.blocked)
        if not inv['options'] and not self.a.offline and frame['public'] and self.net.available:
            inv=acquire(frame,self.sem,self.net,self.policy,self.mem,self.a,turn)
        models=source_action_models(frame,inv['options'],self.sem,lambda graph:ir3.graph_command(json.dumps(graph),self.x,self.a))
        return dict(status='CAUSAL_HYPOTHESES',frame=frame,causal_key=causal_key(frame),investigation=inv,source_action_models=models,offline=self.a.offline,answer=None,previous_route=base)
    def turn(self,raw,index):
        q,_=jr2.split_turn(raw);before=self.net.calls
        try:out=self.respond(raw,index)
        except Exception as exc:out=dict(status='ABSTAIN',reason=str(exc),traceback=traceback.format_exc())
        out['network_calls']=self.net.calls-before;row=dict(input=q,output=out,english_realization=render(out),turn=index)
        self.dialog.put('turn/'+str(index).zfill(8),row);self.dialog.put('last_turn',row);return row

class TestSemantic:
    def tokenize(self,t):return re.findall(r"[a-z]+|\d+|[^\w\s]",t.lower())
    def rank(self,q,items):return [(i,len(set(self.tokenize(q))&set(self.tokenize(t)))/max(1,len(set(self.tokenize(t))))) for i,t in enumerate(items)]

def fixtures():
    # Explicit action models are independent structured evidence, not a
    # repository of real-world answers. No exam/domain-specific plan included.
    return [dict(initial=['!ready','material'],goal=['done'],actions=[dict(name='prepare',requires=['material'],effects=['ready']),dict(name='finish',requires=['ready'],effects=['done'])]),dict(initial=['!available'],goal=['done'],actions=[dict(name='use',requires=['available'],effects=['done'])]),dict(initial=['start'],goal=['done'],actions=[dict(name='apply',requires=['unknown'],effects=['done'])]),dict(initial=['start'],goal=['done'],actions=[dict(name='first',requires=['start'],effects=['done']),dict(name='second',requires=['start'],effects=['done'])]),dict(initial=['done'],goal=['done'],actions=[]),dict(initial=['start'],goal=['done'],actions=[dict(name='cycle',requires=['start'],effects=['start'])])]

def self_test():
    tests={};sem=TestSemantic()
    def ck(k,v):tests[k]=bool(v);CHECK(v,'Self test: '+k)
    p=fixtures();z=[explore(x) for x in p];ck('compose_two_actions',z[0]['plans']==[['prepare','finish']]);ck('explicit_false_blocks',not z[1]['plans'] and z[1]['blocked']);ck('unknown_not_false',not z[2]['plans'] and z[2]['unknown_preconditions'] and not z[2]['blocked']);ck('multiple_alternatives',len(z[3]['plans'])==2);ck('goal_already_met',z[4]['plans']==[[]]);ck('cycle_bounded',not z[5]['plans'] and len(z[5]['states'])==1)
    ck('truncation_not_impossibility',explore(p[0],cap=1)['search_truncated']);ck('neural_error_no_fake_agreement',explore(p[0],lambda g:dict(status='ABSTAIN',distance=None))['neural_agreement'] is None);ck('neural_disagreement',explore(p[0],lambda g:dict(distance=16))['neural_agreement'] is False)
    try:compile_model(dict(initial=['x','!x'],goal=['y'],actions=[]));bad=False
    except RuntimeError:bad=True
    ck('contradiction_rejected',bad)
    q='A pump runs on water. The inlet is blocked. What options can restore the flow?';f=problem_frame(q,sem);ck('frame',f and f['actor']==['pump'] and f['public'] and f['goal']=='restore the flow');ck('public_query',bool(public_queries(f,sem)));ck('statement_not_query',problem_frame('A pump runs on water. The inlet is blocked.',sem) is None);ck('no_event_no_investigation',problem_frame('A pump runs on water. What options are possible?',sem) is None)
    q='A printer works on paper. The paper ran out. What options can it use to resume printing?';ck('other_domain',problem_frame(q,sem)['actor']==['printer']);private=problem_frame('A pump runs on water. My inlet is blocked. What options can restore the flow?',sem);ck('private_block',private and not public_queries(private,sem))
    doc=dict(title='Pump operation',text='If the pump inlet is blocked, the pump can be cleaned before restarting. The pump must not operate when the inlet is blocked. A television actor can sing.',source_url='fixture:pump',raw_sha256='a'*64)
    opt=options_from(doc,f,sem);ck('source_option',any(x['kind']=='OPTION_CANDIDATE' for x in opt));ck('restriction_not_option',any(x['kind']=='RESTRICTION_CANDIDATE' for x in opt));ck('irrelevant_rejected',all('television' not in x['text'] for x in opt));ck('provenance',all(x['raw_sha256']=='a'*64 for x in opt));ck('empty_source_no_answer',not options_from(dict(doc,text='Unrelated weather information.'),f,sem));ck('human_render', 'candidate plan' in render(z[0]));purpose=dict(doc,text='If the inlet is blocked, the pump can be cleaned to restore the flow.');ff=dict(f,goal='restore the flow');rows=options_from(purpose,ff,sem);hyp=source_action_models(ff,rows,sem,lambda g:dict(distance=2));ck('source_to_hypothetical_graph',len(hyp)==1 and hyp[0]['hypothetical_graph']['neural_agreement']);ck('unknown_capability_preserved',bool(hyp[0]['assumptions']));
    # Recovery under a changed observation: old route becomes infeasible,
    # another applicable action remains. No training or invented facts.
    p0=dict(initial=['primary','reserve'],goal=['done'],actions=[dict(name='primary route',requires=['primary'],effects=['done']),dict(name='reserve route',requires=['reserve'],effects=['done'])]);p1=dict(p0,initial=['!primary','reserve']);ck('replan_after_disruption',explore(p0)['plans'][0]==['primary route'] and explore(p1)['plans']==[['reserve route']]);ck('no_unbound_goal_graph',not source_action_models(dict(ff,goal='move the container'),rows,sem,None));ck('changed_goal_scope',causal_key(f)!=causal_key(dict(f,goal='move the container')));ck('changed_obstacle_scope',causal_key(f)!=causal_key(dict(f,obstructions=['An outlet is blocked.'])));print('015L SELF-TEST',sum(tests.values()),'/',len(tests),flush=True);return tests

def integrated_smoke(x,sem,policy,a):
    rows=[]
    ps=fixtures();base=dict(initial=['primary','reserve'],goal=['done'],actions=[dict(name='primary route',requires=['primary'],effects=['done']),dict(name='reserve route',requires=['reserve'],effects=['done'])]);ps.extend([base,dict(base,initial=['!primary','reserve'])])
    for p in ps:
        out=explore(p,lambda graph:ir3.graph_command(json.dumps(graph),x,a));rows.append(out)
    # Controlled provider only. Tests the actual Investigator and 010 journal,
    # not a live web claim. Unknown and irrelevant material cannot certify facts.
    class Provider:
        def search(self,host,q):return [dict(host=host,pageid=1,title='Pump overview',snippet='Pump inlet blocked'),dict(host=host,pageid=2,title='Pump maintenance',snippet='Pump inlet blocked cleaning')]
        def fetch(self,e):return dict(e,text='The pump is a device.' if e['pageid']==1 else 'If the inlet is blocked, the pump can be cleaned to restore the flow.',source_url='fixture:'+str(e['pageid']),raw_sha256=str(e['pageid'])*64)
    q='A pump runs on water. The inlet is blocked. What options can restore the flow?';net=jr2.GuardedNetwork(Provider(),16,0);cfg=copy.copy(a);cfg.offline=False
    sess=Session(x,sem,net,policy,ir3.EvidenceMemory(x.mod),jr2.Dialogue(x.mod),cfg);turn=sess.turn(q,0);out=turn['output'];info=out.get('investigation',dict(options=[],error=out.get('reason')));models=out.get('source_action_models',[])
    return dict(source_action_models=models,structured=rows,structural_correct=sum(r['structural_distance']==e for r,e in zip(rows,[3,16,16,2,1,16,2,2])),neural_matches=sum(r['neural_agreement'] is True for r in rows),total=len(rows),controlled_turn=turn,controlled_acquisition=info,controlled_source_witness=bool(info['options']),recovery_plan=rows[-1]['plans'],note='Controlled development fixtures. No claim of natural-language causal entailment.')

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--run',type=Path,default=Path('runs/NEXUS-015L-CAUSAL-REASONING'));p.add_argument('--previous',type=Path,default=Path('runs/NEXUS-015IR2-PERSISTENT-INVESTIGATION'));p.add_argument('--global-run',type=Path,default=Path('runs/NEXUS-015IR3-GLOBAL-INVESTIGATION'));p.add_argument('--checkpoints',type=Path,default=Path('runs'));p.add_argument('--r2-report',type=Path);p.add_argument('--dialog-memory',type=Path);p.add_argument('--device',choices=('cpu','cuda','auto'),default='cpu');p.add_argument('--threads',type=int,default=4);p.add_argument('--eval-batch',type=int,default=12);p.add_argument('--history-cases',type=int,default=8);p.add_argument('--steps',type=int,default=4000000);p.add_argument('--seconds-per-item',type=float,default=15);p.add_argument('--query-limit',type=int,default=6);p.add_argument('--doc-limit',type=int,default=6);p.add_argument('--session-limit',type=int,default=32);p.add_argument('--request-interval',type=float,default=2.0);p.add_argument('--offline',action='store_true');p.add_argument('--self-test',action='store_true');p.add_argument('--skip-retention',action='store_true');a=p.parse_args()
    tests=self_test()
    if a.self_test:return
    CHECK(1<=a.history_cases<=64 and 2<=a.query_limit<=8 and 3<=a.doc_limit<=12 and 1<=a.session_limit<=100 and a.request_interval>=1,'Invalid budgets');a.run.mkdir(parents=True,exist_ok=False)
    r=dict(stage='NEXUS-015L',status='ERROR',self_tests=tests,weight_updates=0,new_parameters=0,turns=[]);net=jr2.GuardedNetwork(j.Network(a.run/'documents',a.session_limit),a.session_limit,a.request_interval);t=time.monotonic()
    try:
        x=ir3.ready(a,r);sr=c.read(a.global_run/'summary.json');CHECK(sr['status']=='SYSTEM_GLOBAL_INVESTIGATION_PASS' and sr['protected_unchanged'] and all(sr['gates'].values()),'IR3 not validated');journal=a.global_run/'epistemic_memory.jsonl';CHECK(journal.is_file() and c.sha(journal)==sr['snapshot_reuse']['journal_sha256'],'global journal changed');r['protected_before'].update({str(q):c.sha(q) for q in (journal,a.global_run/'summary.json',Path(jr2.__file__),Path(j.__file__),Path(jr2.jr.__file__),Path(ir3.__file__))});mem=ir3.EvidenceMemory.restore(x.mod,journal);sem=j.Semantic(a,x,r);pubs,choose,post=ir3.policies(a,x)
        def policy(keys,scope,mem,fetch,budget):return ir3.adaptive(keys,scope,mem,pubs,choose,post,fetch,budget,exhaustive=False)
        d=jr2.Dialogue(x.mod,a.dialog_memory)
        if a.dialog_memory:r['protected_before'][str(a.dialog_memory)]=c.sha(a.dialog_memory)
        session=Session(x,sem,net,policy,mem,d,a)
        r['grounding_smoke']=jr2.jr.integrated_smoke(x,sem,a);print('GROUNDING SMOKE',r['grounding_smoke']['grounded_correct'],'/',r['grounding_smoke']['cases'],flush=True)
        r['dialogue_smoke']=jr2.dialogue_smoke(x,sem,policy,a);print('DIALOGUE SMOKE',r['dialogue_smoke']['passed'],'/',r['dialogue_smoke']['total'],flush=True)
        r['causal_smoke']=integrated_smoke(x,sem,policy,a);ss=r['causal_smoke'];print('CAUSAL SMOKE structural',ss['structural_correct'],'/',ss['total'],'neural agreement',ss['neural_matches'],'/',ss['total'],'source witness',ss['controlled_source_witness'],flush=True)
        if not a.skip_retention:
            rr={};r['retention_pass']=ir3.retention(a,x,rr);r['retention']=rr;print('RETENTION','PASS' if r['retention_pass'] else 'FAIL',flush=True)
        else:r['retention_pass']=None
        r['integration_checks']=dict(grounding=r['grounding_smoke']['grounded_correct']==r['grounding_smoke']['cases'],dialogue=r['dialogue_smoke']['passed']==r['dialogue_smoke']['total'],structured_causal=ss['structural_correct']==ss['total'],controlled_online_route=ss['controlled_source_witness'] and bool(ss['source_action_models']),recovery=ss['recovery_plan']==[['reserve route']],retention=r['retention_pass']);print('INTEGRATION CHECKS',json.dumps(r['integration_checks']),flush=True)
        print('TRIL / English. Experimental causal hypotheses, local dialogue memory, bounded public search. plan {JSON} for explicit action models; quit to exit.',flush=True)
        start=max([int(k.split('/')[-1]) for k in d.keys('turn/')]+[-1])+1
        for index in range(start,start+100):
            try:q=input('You > ').strip()
            except (EOFError,KeyboardInterrupt):break
            if q.lower() in ('quit','exit'):break
            if not q:continue
            if len(q)>4000:print('TRIL > Please use a shorter message (maximum 4000 characters).',flush=True);continue
            row=session.turn(q,index);r['turns'].append(row);print('TRIL > '+row['english_realization'],flush=True);c.write(a.run/'human_session.json',r['turns']);d.save(a.run/'dialogue_memory.jsonl');mem.save(a.run/'epistemic_memory.jsonl')
        r['status']='HUMAN_SESSION_COMPLETE' if r['retention_pass'] is not False else 'RETENTION_REGRESSION';r['hlr_branch_selector']=dict(calls=x.select.calls,distinct=len(x.select.cache),trace=x.select.trace);d.save(a.run/'dialogue_memory.jsonl');mem.save(a.run/'epistemic_memory.jsonl')
    except Exception as exc:r.update(error=str(exc),traceback=traceback.format_exc());print(r['traceback'],flush=True)
    finally:
        r['network']=dict(calls=net.calls,limit=net.limit,blocked=net.blocked,events=net.events,provider_trace=net.backend.trace);r['seconds']=time.monotonic()-t
        if 'protected_before' in r:
            r['protected_after']={q:c.sha(q) if Path(q).is_file() else None for q in r['protected_before']};r['protected_unchanged']=r['protected_after']==r['protected_before']
            if not r['protected_unchanged']:r['status']='INTEGRITY_FAILURE'
        c.write(a.run/'summary.json',r);out=a.run.parent/(a.run.name+'_report_'+str(time.time_ns())+'.zip')
        with zipfile.ZipFile(out,'x',zipfile.ZIP_DEFLATED) as z:
            for path in a.run.rglob('*'):
                if path.is_file():z.write(path,path.relative_to(a.run))
            for path in (Path(__file__),Path(jr2.__file__),Path(j.__file__),Path(jr2.jr.__file__)):z.write(path,'source/'+path.name)
        print(r['status'],'REPORT',out,flush=True)
    if r['status']!='HUMAN_SESSION_COMPLETE':raise SystemExit(1)
if __name__=='__main__':main()
