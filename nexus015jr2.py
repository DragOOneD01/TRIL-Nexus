"""NEXUS-015JR2–JR5: Integrated Cognitive Communication, experimental adapter.
Reuses JR1, A1, HLR/Frontier, 010, IR3, 012R5/R6, and 013A. No new model.
English speech-act/relationship/quantity grammar is deliberately limited;
source-derived conversions are conditional, not semantic entailment certificates.
No external LLM, target question, conversion factor, or source answer is embedded.
Run from the existing TRIL-Nexus checkout. --offline disables every web request.
"""
import argparse, copy, itertools, json, re, time, traceback, zipfile
from fractions import Fraction
from pathlib import Path
from types import SimpleNamespace
import nexus015jr1 as jr
j=jr.j; ir3=jr.ir3; c=jr.c; CHECK=jr.CHECK

SELF='@system'; HUMAN='@speaker'
REL_VERBS={'created':'created','built':'created','developed':'developed','designed':'designed','trained':'trained','helped':'helped','owns':'owns','likes':'likes','knows':'knows'}
BARE_VERBS={'create':'created','build':'created','develop':'developed','design':'designed','train':'trained','help':'helped','own':'owns','like':'likes','know':'knows'}
QUESTION_HEAD={'who','what','when','where','why','how','which','whose','is','are','am','does','do','did','can','could','would','should','will','has','have','may'}
# A small routing guard, not a language classifier. Unknown speech acts remain local.
FOREIGN_CUES={'cine','sunt','esti','ești','numesti','numești','întrebarea','raspuns','răspuns','spune','cati','câți','cum','deci','acum','aceasta','această','îmi','ți','te','tine','impreuna','împreună','daca','dacă'}
PERSONAL={'i','me','my','mine','you','your','yours','we','us','our','ours','he','she','his','her','they','their'}

def normalize(t):return ' '.join(t.strip().split())
def clean_entity(t):return normalize(t.strip(' \t.,!?;:\"'))
def node(t):
    v=clean_entity(t).casefold()
    if v in {'i','me','myself','the speaker','the user','the interlocutor'}:return HUMAN
    if v in {'you','yourself','tril-nexus','tril','the system','the assistant'}:return SELF
    return v

def split_turn(text):
    # Preserve the question, even when preceded by assertions or a copied UI prefix.
    text=re.sub(r'^\s*You\s*:\s*','',text,flags=re.I).strip()
    chunks=[s.strip() for s in re.split(r'(?<=[.!?;])\s+|\n+',text) if s.strip()]
    return text,chunks

def speech(text,sem):
    q,parts=split_turn(text);t=list(sem.tokenize(q));hits=set(t)&FOREIGN_CUES
    if len(hits)>=2:return dict(kind='LANGUAGE_UNSUPPORTED',text=q,foreign_cues=sorted(hits),parts=parts)
    interrogative=[p for p in parts if '?' in p or (p.split() and p.split()[0].casefold().strip(',') in QUESTION_HEAD)]
    if interrogative:return dict(kind='QUESTION',text=q,parts=parts,questions=interrogative)
    if re.match(r'^(?:actually|correction|i meant|no[,!])\b',q,re.I):return dict(kind='CORRECTION',text=q,parts=parts)
    if re.fullmatch(r'(?:hi|hello|hey|good (?:morning|evening)|thanks|thank you|ok|okay)[!. ]*',q,re.I):return dict(kind='SOCIAL',text=q,parts=parts)
    return dict(kind='STATEMENT_OR_UNKNOWN',text=q,parts=parts)

class Dialogue:
    """Use original 010 exact-key journal; store attributed claims, not verified truth.
    A separate local namespace; no prior epistemic or model artifact is modified.
    """
    def __init__(self,mod,restore=None):
        self.mod=mod;self.j=mod.Journal.restore(restore) if restore else mod.Journal()
    def get(self,key):
        rid=c.digest(['dialogue-v1',key]); k=ir3.bipolar(rid);rows=self.j.active()
        r=self.mod.Index(rows).exact_get(k) if len(rows)>=2 else next((r for r in rows if r.key==k),None)
        if r is None:return None
        CHECK(r.id==rid and r.graph==(('key',key),),'dialogue key collision');return json.loads(r.typed[0][1])
    def put(self,key,value):
        rid=c.digest(['dialogue-v1',key]);old=self.j.latest.get(rid)
        self.j.append(self.mod.Record(rid,1 if old is None else old.revision+1,ir3.bipolar(rid),(('json',json.dumps(value,ensure_ascii=False,sort_keys=True)),),(('key',key),)))
    def keys(self,prefix):return sorted(r.graph[0][1] for r in self.j.active() if r.graph[0][1].startswith(prefix))
    def facts(self):return [self.get(k) for k in self.keys('claim/')]
    def add(self,s,p,o,turn,span,correction=False,positive=True):
        s=node(s);o=node(o) if p not in ('name','description') else clean_entity(o)
        if not s or not o or s==o or len(s)>100 or len(o)>100:return
        # All claims retain attribution. A correction updates the single-valued
        # slot by explicitly retracting the old claim, never silently deleting it.
        if correction:
            for k in self.keys('claim/'):
                old=self.get(k)
                if old['subject']==s and old['predicate']==p and old['active'] and ((p=='name' and old['object']!=o) or (old['object']==o and old.get('positive',True)!=positive)):
                    old.update(active=False,retracted_turn=turn);self.put(k,old)
        key='claim/'+c.digest([s,p,o,positive]);old=self.get(key)
        if old and old['active']:return
        self.put(key,dict(subject=s,predicate=p,object=o,turn=turn,span=span,provenance='interlocutor_assertion',positive=positive,active=True))
    def save(self,path):
        tmp=path.with_suffix(path.suffix+'.tmp');self.j.save(tmp);tmp.replace(path)

# Finite local claim grammar. It supplies explicit independent graph evidence;
# failures are not grounds to veto HLR or other independent evidence.
def claims(text,dialog,turn,correction=False):
    out=[]
    def emit(s,p,o,span,positive=True):
        if not (clean_entity(s) and clean_entity(o)):return
        dialog.add(s,p,o,turn,span,correction,positive);out.append((node(s),p,node(o) if p not in ('name','description') else clean_entity(o),positive))
    # Do not extract assertions from hypothetical/negated or interrogative clauses.
    _,parts=split_turn(text)
    clauses=[]
    for part in parts:
        sub=re.split(r',(?=\s*(?:who|what|how|where|why|which)\b)',part,flags=re.I)
        # A declarative-looking question is not a trusted assertion.
        if part.rstrip().endswith('?'):sub=sub[:-1]
        clauses.extend(sub)
    for raw in clauses:
        s=normalize(re.sub(r'^(?:actually|correction|no)[:, ]+','',raw.strip(' .!?;'),flags=re.I))
        if not s or re.search(r'\b(?:if|suppose|imagine|might|maybe|would|could)\b',s,re.I) or s.split()[0].casefold() in QUESTION_HEAD:continue
        neg=re.fullmatch(r'(.+?)\s+(?:did not|does not|do not|didn.t|doesn.t|don.t)\s+('+'|'.join(BARE_VERBS)+r')\s+(.+)',s,re.I)
        if neg:
            emit(neg[1],BARE_VERBS[neg[2].lower()],neg[3],s,False);continue
        if re.search(r'\b(?:not|never)\b',s,re.I):continue
        # Aliases can appear inside a declarative clause.
        m=re.search(r'([A-Za-z][A-Za-z0-9_-]*(?:\s+[A-Z][A-Za-z0-9_-]*){0,2})\s+(?:aka|a\.k\.a\.|also known as)\s+([A-Za-z][A-Za-z0-9_-]*(?:\s+[A-Z][A-Za-z0-9_-]*){0,2})\s*$',s,re.I)
        # Avoid greedily capturing a whole clause: alias tokens adjacent to marker.
        m=re.search(r'\b([\w-]+)\s+(?:aka|also known as)\s+([\w-]+)\s*$',s,re.I) or m
        if m:emit(m[1],'alias',m[2],s);s=s[:m.start()]+m[1]
        m=re.fullmatch(r'(my|your) name is\s+([\w-]+(?:\s+[\w-]+){0,3})',s,re.I)
        if m:emit('I' if m[1].lower()=='my' else 'you','name',m[2],s);continue
        m=re.fullmatch(r'(.+?)\s+is\s+(?:also known as|called|named)\s+(.+)',s,re.I)
        if m:emit(m[1],'alias',m[2],s);continue
        m=re.fullmatch(r'(.+?)\s+('+'|'.join(REL_VERBS)+r')\s+(.+)',s,re.I)
        if m:
            subj,verb,obj=m.groups();p=REL_VERBS[verb.lower()]
            # Coordination of explicitly named actors/participants.
            companion=re.fullmatch(r'(.+?)\s+(?:together with|along with|with the help of)\s+(.+)',obj,re.I)
            if companion:obj=companion[1]
            for actor in re.split(r'\s+and\s+',subj,flags=re.I):emit(actor,p,obj,s)
            if companion:
                emit(companion[2],'helped',subj,s)
                if 'with the help of' not in companion[0].lower():emit(companion[2],p,obj,s)
            continue
        m=re.fullmatch(r'(.+?)\s+(?:am|is|are)\s+(?:a|an|the)\s+([A-Za-z][A-Za-z -]{0,80})',s,re.I)
        if m:emit(m[1],'description',m[2],s)
    return out

def identity_request(text):
    # Generic identity/role relation queries; not a response to a specific test.
    out=[]
    for m in re.finditer(r'\bwho\s+(am|are|is)\s+([^?,;.!]+?)(?=\s+(?:and|or)\s+who\b|\s+if\b|[?,;.!]|$)',text,re.I):out.append(('identity',node(m[2])))
    for m in re.finditer(r'\bwho\s+('+'|'.join(REL_VERBS)+r')\s+([^?,;.!]+)',text,re.I):out.append((REL_VERBS[m[1].lower()],node(m[2])))
    return list(dict.fromkeys(out))

def identity(text,dialog,x,a):
    requests=identity_request(text)
    if not requests:return None
    facts=[f for f in dialog.facts() if f['active']];result=[];hlr=[]
    def aliases(n):
        # Exact alias closure over attributed claims; no fuzzy authority.
        group={n}
        for _ in range(len(facts)+1):
            old=set(group)
            for f in facts:
                if f['predicate']=='alias' and f.get('positive',True) and ({f['subject'],f['object']}&group):group.update((f['subject'],f['object']))
            if old==group:break
        return group
    for p,n in requests:
        group=aliases(n);rows=[f for f in facts if (p=='identity' and (f['subject'] in group or (f['predicate'] not in ('name','description') and f['object'] in group))) or (p!='identity' and f['predicate']==p and f['object'] in group)]
        # HLR independently evaluates typed-relation graph witnesses. A direct
        # explicit assertion remains available if graph inference abstains/raises.
        for f in rows[:8]:
            if f['predicate'] in ('name','description','alias') or not f.get('positive',True):continue
            edges=[[e['subject'],e['object']] for e in facts if e['predicate']==f['predicate'] and e['subject']!=e['object'] and e.get('positive',True)]
            if 2<=len({v for e in edges for v in e})<=16:
                try:hlr.append(dict(fact=f,output=ir3.graph_command(json.dumps(dict(edges=edges,start=f['subject'],goal=f['object'])),x,a)))
                except Exception as exc:hlr.append(dict(fact=f,error=str(exc)))
        result.append(dict(query=p,entity=n,claims=rows,aliases=sorted(group)))
    return dict(status='ATTRIBUTED_CONTEXT',identity=result,hlr=hlr,answer=None)

class GuardedNetwork:
    """Original 013A provider via 015J. Session budget, dedupe, cooldown, stop on 429.
    No retries around the original transport; cache is session-local.
    """
    def __init__(self,backend,limit,interval=1.5):self.backend=backend;self.limit=limit;self.interval=interval;self.last=None;self.blocked=None;self.cache={};self.events=[];self.calls=0
    def _call(self,kind,key,fn):
        cachekey=(kind,*key)
        if cachekey in self.cache:
            self.events.append(dict(kind=kind,key=list(key),status='CACHE_HIT'));return copy.deepcopy(self.cache[cachekey])
        if self.blocked:raise RuntimeError(self.blocked)
        if self.calls>=self.limit:raise RuntimeError('SESSION_NETWORK_BUDGET_EXHAUSTED')
        if self.last is not None:
            wait=self.interval-(time.monotonic()-self.last)
            if wait>0:time.sleep(wait)
        self.calls+=1;self.last=time.monotonic()
        try:
            val=fn();self.cache[cachekey]=copy.deepcopy(val);self.events.append(dict(kind=kind,key=list(key),status='OK'));return val
        except Exception as exc:
            e=str(exc)
            if '429' in e or 'ratelimit' in e.casefold() or 'rate limit' in e.casefold():self.blocked='PROVIDER_RATE_LIMITED_SESSION_STOP'
            self.events.append(dict(kind=kind,key=list(key),status='ERROR',error=e));raise
    def search(self,host,q):return self._call('search',(host,q),lambda:self.backend.search(host,q))
    def fetch(self,e):return self._call('fetch',(e['host'],e['pageid']),lambda:self.backend.fetch(e))
    @property
    def available(self):return self.blocked is None and self.calls<self.limit

# Interpret quantitative relations as candidates only. Preserve qualifiers and
# exact text; never treat an analogy as a physical or theological conversion.
def typed_quantities(text,sem):
    ts=list(sem.tokenize(text));out=[]
    for k in range(len(ts)):
        got=j.cardinal(ts,k)
        if got is None or any(z['start']<=k<z['end'] for z in out):continue
        n,end,explicit=got
        for offset in range(3):
            v=end+offset
            if v>=len(ts):break
            u=jr.unit(ts[v])
            if u in jr.DIMENSIONS:
                qualifiers=ts[end:v]
                if all(t.isalpha() and t not in j.STOP|j.RELATORS|jr.NEGATION and t not in j.ONES|j.TENS|j.SCALES for t in qualifiers):
                    out.append(dict(value=n,unit=u,qualifier=' '.join(qualifiers),start=k,end=v+1,explicit=explicit));break
            if not ts[v].isalpha() or ts[v] in j.STOP|j.RELATORS:break
    return out

def comparisons(text,sem,dimension):
    ts=list(sem.tokenize(text));qs=typed_quantities(text,sem);out=[]
    for a,b in zip(qs,qs[1:]):
        if not (a['value']>0 and b['value']>0 and (a['explicit'] or b['explicit'])):continue
        if jr.DIMENSIONS[a['unit']]!=dimension or jr.DIMENSIONS[b['unit']]!=dimension:continue
        gap=ts[a['end']:b['start']]
        if not (0<len(gap)<=18 and set(gap)&j.RELATORS):continue
        if set(gap)&(jr.NEGATION|{'.','!','?',';',':'}):continue
        if set(ts[max(0,a['start']-4):a['start']])&jr.NEGATION:continue
        if a['unit']==b['unit'] and a['qualifier']==b['qualifier'] and a['value']==b['value']:continue
        out.append(dict(left=a,right=b,connector=' '.join(gap),text=text,verification='STRUCTURAL_COMPARISON_ONLY'))
    return out

def public_queries(f,sem,bridge=None):
    """Construct only goal-schema terms, not personal narrative or names.
    Frame modifiers must be lowercase in the original question clause.
    No document title is ever fed into a query.
    """
    dims=f.get('dimensions',[]);units=f.get('units',[]);qual=[q for q in f.get('qualifiers',[]) if q.isalpha() and q not in PERSONAL and re.search(r'\b'+re.escape(q)+r'\b',f['text'])]
    if not dims or len(dims)!=1:return []
    if bridge:
        s,t=bridge
        if s not in jr.DIMENSIONS or t not in jr.DIMENSIONS or jr.DIMENSIONS[s]!=jr.DIMENSIONS[t]:return []
        return [f'{s} {t} conversion',f'number of {s}s in a {t}']
    candidates=[]
    if len(qual)>=2:
        candidates+=[' '.join([*qual,*dims]),' '.join([qual[-1],*dims,*units]),' '.join([*qual,*units]),' '.join([qual[-1],*dims,'comparison'])]
    elif len(units)>1:candidates+=[' '.join([*units,'conversion']),' '.join([*units,*dims])]
    return list(dict.fromkeys(s for s in candidates if 2<=len(s.split())<=6))

def compose(base,rels,target,execute,nt,bridge_rels=(),budget=12,frames=()):
    """Reuse acquired multiplication; Fraction only encodes reduced rational.
    No known factors supplied. Keep all competing frame assignments conditional.
    """
    source=base['unit'];number=base['value'];plans=[];seen=set();products={}
    def edges(rs):
        for r in rs:
            for a,b in ((r['left'],r['right']),(r['right'],r['left'])):
                yield dict(src=a['unit'],dst=b['unit'],a=a['value'],b=b['value'],src_frame=a['qualifier'],dst_frame=b['qualifier'],evidence=r)
    first=[e for e in edges(rels) if e['src']==source]
    if len(frames)==2:
        # Explicit frame qualifiers constrain direction; unbound analogies stay conditional.
        first=[e for e in first if (not e['src_frame'] or e['src_frame']==frames[0]) and (not e['dst_frame'] or e['dst_frame']==frames[1])]
    second=list(edges(bridge_rels))
    def mult(a,b):
        if max(a,b)>1000000:raise ValueError('bounded integer operands exceeded')
        key=tuple(sorted((a,b)))
        if key not in products:
            # Existing learned multiplication, never Python multiplication for the result.
            z=execute(nt['*'],list(key));CHECK(type(z.get('answer')) is int,'learned product unresolved');products[key]=z['answer']
        return products[key]
    for e in first[:8]:
        paths=[[e]]
        if e['dst']!=target:
            paths=[[e,v] for v in second if v['src']==e['dst'] and v['dst']==target and not (v['src_frame'] or v['dst_frame']) and v['evidence']['raw_sha256']!=e['evidence']['raw_sha256']][:4]+paths
        for path in paths:
            key=tuple((v['src'],v['dst'],v['a'],v['b'],v['src_frame'],v['dst_frame']) for v in path)
            if key in seen:continue
            seen.add(key)
            if len(plans)>=budget:return plans
            try:
                n,d=number,1
                for v in path:
                    n,d=mult(n,v['b']),mult(d,v['a']);z=Fraction(n,d);n,d=z.numerator,z.denominator
                plans.append(dict(status='CONDITIONAL_ONLY',numerator=n,denominator=d,value=str(z),decimal=float(z),unit=path[-1]['dst'],target_unit=target,complete=path[-1]['dst']==target,path=path,assumptions=['The source comparison applies proportionally to the requested frames.','The source and target frame assignment is not semantically certified; the order of requested frame modifiers is used as a proposal.']+(['The intermediate unit has the same meaning in the two sources.'] if len(path)>1 else [])))
            except Exception as exc:plans.append(dict(status='UNRESOLVED_COMPUTATION',path=path,error=str(exc)))
    return plans

def investigate(f,base,sem,net,policy,mem,a,turn):
    """Two bounded acquisition phases; only a structural witness is certified.
    Original Investigator/PremiseVerifier choose documents in each inventory.
    A failed parse is UNKNOWN, not a negative credibility observation.
    """
    info=dict(searches=[],documents=[],observations=[],errors=[],stages=[],comparison_hypotheses=[],bridge_hypotheses=[])
    target=f['units'][-1];dimension=f['dimensions'][0];source=base['unit'];seen=set();qual=set(f.get('qualifiers',[]));qcount=0;dcount=0
    def stage(bridge=None):
        nonlocal qcount,dcount
        here=[];candidates={};attempted=set();queries=public_queries(f,sem,bridge)
        # Reserve part of the total turn budget for a potential bridge unit.
        cap=a.query_limit if bridge else max(2,a.query_limit//2)
        dcap=a.doc_limit if bridge else max(1,a.doc_limit-2)
        scope=c.digest(['dialogue-witness-v1',turn,f['text'],bridge,source,target])
        for query in queries:
            for host in j.HOSTS:
                if qcount>=cap or dcount>=dcap or not net.available or here:break
                qcount+=1;ev=dict(host=host,query=query,stage='unit_bridge' if bridge else 'requested_relation');info['searches'].append(ev)
                print('  [search]',host,query,flush=True)
                try:
                    for e in net.search(host,query):
                        k=e['host']+':'+str(e['pageid']);candidates.setdefault(k,e)
                except Exception as exc:ev['error']=str(exc)
                if not net.available:break
                keys=[k for k in candidates if k not in attempted and (k not in seen or bridge)]
                if not keys:continue
                texts=[candidates[k]['title']+' '+candidates[k]['snippet'] for k in keys];ranks=dict(sem.rank(query,texts))
                def rel_score(s):
                    words=j.lexical(s,sem);units={u for u in words if jr.DIMENSIONS.get(u)==dimension}
                    if bridge:return (int(set(bridge)<=units),len(set(bridge)&units),len(comparisons(s,sem,dimension)))
                    return (int(bool(qual&words)),len(qual&words),len(comparisons(s,sem,dimension)),len(units))
                ks=sorted(range(len(keys)),key=lambda k:(rel_score(texts[k]),ranks.get(k) if ranks.get(k) is not None else -2),reverse=True)
                keys=[keys[k] for k in ks[:24]]
                def fetch(k):
                    nonlocal dcount
                    attempted.add(k);seen.add(k)
                    if dcount>=dcap or not net.available:return None,'NETWORK_UNAVAILABLE'
                    dcount+=1;print('  [read]',candidates[k]['title'],flush=True)
                    try:
                        d=net.fetch(candidates[k]);text=d.pop('text');ps=[p for p in j.passages(text,sem) if not p.lstrip().startswith(('|','{{','[[Category:','}}'))];local=[];unbound=[]
                        docwords=j.lexical(d['title']+' '+d.get('snippet',''),sem)
                        for p in ps:
                            for z in comparisons(p,sem,dimension):
                                units={z['left']['unit'],z['right']['unit']};pw=j.lexical(p,sem);z.update(source_url=d['source_url'],raw_sha256=d['raw_sha256'],title=d['title'])
                                if bridge:
                                    if units!=set(bridge) or z['left']['qualifier'] or z['right']['qualifier']:continue
                                else:
                                    if source not in units:continue
                                    if qual and not qual&(pw|docwords):unbound.append(z);continue
                                    if len(qual)>=2 and units=={source} and z['left']['qualifier']==z['right']['qualifier']:continue
                                local.append(z)
                        # Candidate existence only. Not a statement about factual
                        # truth, applicability, full document coverage or source trust.
                        local=sorted(local,key=lambda z:rel_score(z['text']),reverse=True)[:12]
                        here.extend(local);d['comparisons']=local;d['unbound_comparisons']=unbound[:8];d['passages_scanned']=len(ps);info['documents'].append(d)
                        value=2 if local else None;status='STRUCTURAL_GOAL_WITNESS' if local else 'NO_CERTIFIED_WITNESS_IN_SUPPORTED_PARSE'
                        info['observations'].append(dict(source=k,value=value,status=status));return value,status
                    except Exception as exc:
                        info['errors'].append(dict(source=k,error=str(exc)));return None,'ACQUISITION_FAILED'
                # Non-exhaustive IR3: stopping is based on the narrow witness
                # predicate. Do not equate this with semantic truth or certainty.
                try:trace=policy(keys,scope,mem,fetch,min(1,dcap-dcount));info['stages'].append(dict(scope=scope,bridge=bridge,trace=trace))
                except Exception as exc:info['errors'].append(dict(stage='investigator',error=str(exc)))
            if here or qcount>=cap or dcount>=dcap or not net.available:break
        return here
    first=stage();info['comparison_hypotheses']=first
    # Discover an intermediate unit from the material itself. No fixed scale
    # factors or target-specific prerequisite supplied to the investigator.
    missing=sorted({b['unit'] for r in first for a,b in ((r['left'],r['right']),(r['right'],r['left'])) if a['unit']==source and b['unit']!=target})
    # If multiple units appear, keep the first bounded, auditable branch.
    if missing and qcount<a.query_limit and dcount<a.doc_limit and net.available:
        info['bridge_hypotheses']=stage((missing[0],target))
    info['query_count']=qcount;info['document_count']=dcount;info['unsearched_bridge_units']=missing[1:];info['network_blocked']=net.blocked
    return info


def goal_key(f,base):
    return c.digest(['measurement-relation-v1',base['unit'],f.get('units',[]),f.get('dimensions',[]),f.get('qualifiers',[])])

def cached_evidence(dialog,net,a,f,base):
    """Prior conditional text candidates, never a cached certified answer.
    Reuse only the same typed relation scope and verified raw provider bytes.
    """
    roots=[]
    if hasattr(net.backend,'root'):roots.append(Path(net.backend.root))
    if getattr(a,'dialog_memory',None):roots.append(a.dialog_memory.parent/'documents')
    key=goal_key(f,base)
    def intact(rel):
        digest=rel.get('raw_sha256','')
        if not re.fullmatch(r'[0-9a-f]{64}',digest):return False
        return any((root/(digest+'.json')).is_file() and c.sha(root/(digest+'.json'))==digest for root in roots)
    for k in reversed(dialog.keys('turn/')):
        row=dialog.get(k);out=row['output'];inv=out.get('investigation',{})
        if out.get('goal_key')!=key:continue
        primary=[r for r in inv.get('comparison_hypotheses',[]) if intact(r)]
        bridge=[r for r in inv.get('bridge_hypotheses',[]) if intact(r)]
        if primary:
            return dict(comparison_hypotheses=primary,bridge_hypotheses=bridge,reused_turn=row['turn'],searches=[],documents=[],network_blocked=net.blocked)
    return None


def display_node(n,facts=()):
    if n==SELF:return 'I (TRIL-Nexus)'
    if n==HUMAN:return 'you'
    for f in facts:
        if f['subject']==n and f['predicate']=='name':return f['object']
    return n.title()

def realize(out):
    """English realization of structured results, no new inferred facts."""
    status=out['status']
    if status=='LANGUAGE_UNSUPPORTED':return 'I am currently limited to supported English constructions. Could you restate that in English? I have not searched the web.'
    if status=='SOCIAL':return 'Hello. I am ready to work with you.' if out.get('greeting') else 'Thank you. I am ready for your next message.'
    if status=='OBSERVATION':
        if out.get('claims_added'):return 'I recorded your statement in our conversation memory as information provided by you, not as an independently verified fact.'
        return 'I received your statement. I will keep it as conversation context. No external information was requested.'
    if status=='ATTRIBUTED_CONTEXT':
        lines=[];allfacts=[f for r in out['identity'] for f in r['claims']]
        for r in out['identity']:
            name=display_node(r['entity'],allfacts);fs=r['claims'];q=r['query']
            if r['entity']==SELF and q=='identity':lines.append('My configured name is TRIL-Nexus. I am the system you are speaking with.')
            if r['entity']==HUMAN and q=='identity':lines.append('You are my current interlocutor.')
            names={f['object'] for f in fs if f['predicate']=='name' and f['subject'] in r['aliases'] and f.get('positive',True)}
            conflicted={(f['subject'],f['predicate'],f['object']) for f in fs if any(z['subject']==f['subject'] and z['predicate']==f['predicate'] and z['object']==f['object'] and z.get('positive',True)!=f.get('positive',True) for z in fs)}
            if conflicted:lines.append('I have contradictory claims about '+name+' and cannot treat those relationships as established.')
            if len(names)>1:lines.append('I have conflicting name claims for '+name+'; please clarify.')
            for f in fs:
                if f['predicate']=='name' and len(names)>1 or (f['subject'],f['predicate'],f['object']) in conflicted:continue
                s=display_node(f['subject'],allfacts);o=display_node(f['object'],allfacts) if f['predicate'] not in ('name','description') else f['object']
                # Keep speaker pronouns grammatical in direct address.
                if s.startswith('I ('):s='I'
                if o.startswith('I ('):o='me'
                p=f['predicate']
                if p in ('name','alias','description'):
                    verb='am' if s=='I' else 'are' if s=='you' else 'is';tail={'name':'named ','alias':'also known as ','description':''}[p]
                    if p=='description':tail='an ' if o[:1].lower() in 'aeiou' else 'a '
                    lines.append(s+' '+verb+' '+tail+o+'.')
                else:
                    if not f.get('positive',True):
                        p='did not '+next((k for k,v in BARE_VERBS.items() if v==p),p)
                    elif p in ('owns','likes','knows') and s in ('I','you'):p=p[:-1]
                    lines.append(s+' '+p+' '+o+'.')
            if not fs and r['entity'] not in (SELF,HUMAN):lines.append('I do not yet have a local identity or relationship claim for '+name+'.')
        return ' '.join(line[:1].upper()+line[1:] for line in dict.fromkeys(lines))+(' These relationship claims are based on what you told me, not independent verification.' if allfacts else ' I will not search the web for private conversation identities.')
    if status=='ANSWER' and 'distance' in out:
        if out.get('distance')==16:return 'Under the supplied graph evidence, the target is unreachable.'
        return 'Under the supplied graph evidence, the directed distance is '+str(out.get('distance'))+' edge(s).'
    if status in ('CONDITIONAL_ANSWER','PARTIAL_CONDITIONAL'):
        base=out['partial_answer'];p=out['grounding']['calculations'][0];u=base['unit'];v=base['value'];a,b=p['arguments']
        lines=[f'If the two measurements describe the same property of the same subject, the difference is {v} {u if v==1 else u+"s"} ({a} minus {b}).']
        if p['past']['bare']:lines.append('I inferred the unit from the question; the property was not explicitly stated.')
        if out.get('used_context'):lines.append('I used the measurements from your preceding message.')
        if status=='PARTIAL_CONDITIONAL':
            qs=out['grounding']['frame']['qualifiers'];lines.append('The remaining question needs a relation between '+(' and '.join(qs)+' measurement frames' if qs else 'the requested units')+'.')
            if out.get('investigation',{}).get('reused_turn') is not None:lines.append('I reused a previously retrieved source snapshot with verified byte integrity; its interpretation remains conditional.')
            plans=[z for z in out.get('composed_hypotheses',[]) if z['status']=='CONDITIONAL_ONLY'];full=[z for z in plans if z['complete']]
            # Never choose arbitrarily among conflicting numerical results.
            groups={}
            for z in full or plans:groups.setdefault((z['value'],z['unit']),z)
            if groups:
                lines.append('I found the following conditional calculation'+('s' if len(groups)>1 else '')+':')
                for z in list(groups.values())[:3]:
                    first=z['path'][0]['evidence'];lines.append(f'If the comparison in {first["title"]} applies to the intended frames, the result would be {z["value"]} {z["unit"]}(s) (about {z["decimal"]:.8g}). Source: {first["source_url"]}.')
                    if len(z['path'])>1:
                        second=z['path'][1]['evidence'];lines.append('The intermediate conversion is from '+second['source_url']+'.')
                if len(groups)>1:lines.append('These alternatives are not interchangeable; I cannot determine which is intended.')
                if not full:lines.append('The requested output unit is still unresolved.')
                lines.append('The source comparison and its frame assignment remain unverified; this is not a literal measurement of time or another physical quantity.')
            elif out.get('offline'):lines.append('Online investigation is disabled.')
            elif out.get('investigation',{}).get('network_blocked'):lines.append('The provider limited requests, so I stopped all further network access for this session.')
            else:lines.append('I did not find a usable comparison within my acquisition budget.')
        lines.append('This is a conditional interpretation, not a certified general-language answer.')
        return ' '.join(lines)
    if status=='CLARIFY_LOCAL':return 'I could not ground the requested relation in my current language capabilities. '+out.get('reason','Please clarify what information you want me to determine.')+' I have not sent your conversation to a public search provider.'
    if status=='ABSTAIN':return 'I could not complete the calculation or investigation. '+str(out.get('reason','The required evidence is unresolved.'))
    return jr.realize(out)

class Session:
    def __init__(self,x,sem,net,policy,mem,dialog,a):self.x=x;self.sem=sem;self.net=net;self.policy=policy;self.mem=mem;self.dialog=dialog;self.a=a
    def execute(self,name,args):return ir3.i.call(name,args,self.x.mem,self.x.select,self.a.steps,self.a.seconds_per_item)
    def respond(self,raw,turn):
        x,sem,a=self.x,self.sem,self.a;q,sent=split_turn(raw)
        # Independent graph input bypasses language routing, even on parser failure.
        if q.startswith('graph '):return ir3.graph_command(q[6:],x,a)
        if q.startswith('english '):return ir3.english_command(q[8:],x,a)
        s=speech(q,sem);kind=s['kind'];added=[]
        if kind!='LANGUAGE_UNSUPPORTED':added=claims(q,self.dialog,turn,kind=='CORRECTION')
        if kind=='LANGUAGE_UNSUPPORTED':return dict(status=kind,speech=s)
        direct=ir3.command(q,x.mem,x.nt,x.select,a.steps,a.seconds_per_item)
        if direct['status'] in ('ANSWER','OK','ABSTAIN') or ('procedure' in direct and direct['status'] in ('CLARIFY','UNKNOWN')) or (direct['status']=='CLARIFY' and direct.get('reason')!='Use a mathematical expression, a known function, skills, or graph JSON. Free conversation is not supported.'):return direct
        if kind=='SOCIAL':return dict(status=kind,greeting=q.lower().strip('!. ') in ('hello','hi','hey','good morning','good evening'),speech=s)
        if kind!='QUESTION':return dict(status='OBSERVATION',speech=s,claims_added=added)
        # A question about local identities or relations uses local memory only.
        out=identity(q,self.dialog,x,a)
        if out is not None:out.update(speech=s,claims_added=added);return out
        # Querying capability inventory is metadata, not a claim of consciousness.
        if re.fullmatch(r'(?:what (?:can|do) you (?:do|know)|what (?:are|is) your (?:skills|capabilities))\s*\??',q,re.I):return ir3.command('skills',x.mem,x.nt,x.select,a.steps,a.seconds_per_item)
        context=q;used=False
        f=jr.frame(q,sem)
        if f['interval_candidate'] and not any(z['explicit'] for z in j.quantities(q,sem,False)):
            prev=self.dialog.get('last_turn')
            if prev and jr.measurements(prev['input'],sem):
                # Only use the immediate previous turn; restrict to an interval
                # follow-up without named competing measurements or pronouns.
                focus=set(sem.tokenize(f['text']))
                if not focus&{'he','she','they','his','her','their','your','you','we','our'}:
                    context=prev['input'].rstrip(' .?!')+'. '+q;used=True
        try:b=jr.grounded_calculations(context,sem,x.mem,x.nt,self.execute)
        except Exception as exc:b=dict(frame=f,calculations=[],unique=False,error=str(exc))
        out=dict(status='CLARIFY_LOCAL',speech=s,grounding=b,used_context=used,claims_added=added,answer=None,offline=a.offline)
        ready=[p for p in b['calculations'] if type(p.get('answer')) is int]
        if not b['unique'] or len(ready)!=1:
            # Independent hypothesis generation is still reached on parser failure.
            # This route never certifies the highest semantic score as intent.
            if len([v for v in j.quantities(context,sem,False) if v['explicit']])>=2:
                try:out['independent_hypotheses']=j.candidate_calculations(context,sem,x.mem,x.nt,self.execute,limit=8)
                except Exception as exc:out['independent_hypotheses']=dict(error=str(exc))
            out['reason']='Please specify which quantities, subject, or relation I should use.';return out
        p=ready[0];base=dict(value=p['answer'],unit=p['unit'],assumptions=p['assumptions']);out['partial_answer']=base;f=b['frame']
        external=len(f['qualifiers'])>=2 or len(f['units'])>1
        out['status']='PARTIAL_CONDITIONAL' if external else 'CONDITIONAL_ANSWER'
        if external:
            out['goal_key']=goal_key(f,base)
            try:
                inv=cached_evidence(self.dialog,self.net,a,f,base)
                if inv:
                    out['investigation']=inv
                    out['composed_hypotheses']=compose(base,inv['comparison_hypotheses'],f['units'][-1],self.execute,x.nt,inv['bridge_hypotheses'],frames=f['qualifiers'])
                if not a.offline and public_queries(f,sem) and not any(z.get('complete') for z in out.get('composed_hypotheses',[])):
                    fresh=investigate(f,base,sem,self.net,self.policy,self.mem,a,turn)
                    if inv:
                        fresh['comparison_hypotheses']=inv['comparison_hypotheses']+fresh['comparison_hypotheses'];fresh['bridge_hypotheses']=inv['bridge_hypotheses']+fresh['bridge_hypotheses'];fresh['reused_turn']=inv['reused_turn']
                    out['investigation']=fresh
                    out['composed_hypotheses']=compose(base,fresh['comparison_hypotheses'],f['units'][-1],self.execute,x.nt,fresh['bridge_hypotheses'],frames=f['qualifiers'])
            except Exception as exc:out['investigation_error']=str(exc)
        return out
    def turn(self,raw,index):
        q,_=split_turn(raw);before=self.net.calls
        try:out=self.respond(raw,index)
        except Exception as exc:out=dict(status='ABSTAIN',reason=str(exc),traceback=traceback.format_exc())
        out['network_calls']=self.net.calls-before;spoken=realize(out);row=dict(input=q,output=out,english_realization=spoken,turn=index)
        self.dialog.put('turn/'+str(index).zfill(8),row);self.dialog.put('last_turn',row)
        return row


def self_test(mod):
    class Sem:
        memory={}
        def tokenize(self,t):return re.findall(r"[^\W_]+(?:[-'][^\W_]+)*|[^\w\s]",t.lower())
        def rank(self,q,items):return [(k,0.0) for k in range(len(items))]
    sem=Sem();results=[]
    def ck(name,v):results.append((name,bool(v)))
    # Fixtures unrelated to the user's evaluation question.
    d=Dialogue(mod);ck('statement_not_question',speech('I did not know that.',sem)['kind']=='STATEMENT_OR_UNKNOWN');ck('foreign_guard',speech('Cine sunt eu acum?',sem)['kind']=='LANGUAGE_UNSUPPORTED');ck('English_language_word',speech('I know the Romanian language.',sem)['kind']=='STATEMENT_OR_UNKNOWN');ck('greeting',speech('Hello!',sem)['kind']=='SOCIAL');ck('question',speech('Who made this?',sem)['kind']=='QUESTION')
    claims('My name is Avery. Morgan and I built you. Morgan is a scientist.',d,0);facts=d.facts();ck('actor_binding',any(f['subject']==HUMAN and f['predicate']=='created' and f['object']==SELF for f in facts));ck('co_actor',any(f['subject']=='morgan' and f['predicate']=='created' for f in facts));ck('name',any(f['subject']==HUMAN and f['object']=='Avery' for f in facts));claims('Actually, my name is Casey.',d,1,True);ck('correction',[(f['object'],f['active']) for f in d.facts() if f['predicate']=='name' and f['active']]==[('Casey',True)]);ck('alias',len(claims('Orion aka Beacon.',d,2))==1);ck('no_hypothesis_record',not claims('If Dana built you.',d,3));ck('negative_claim_attributed',claims('Dana did not create you.',d,4)[0][-1] is False);ck('question_not_fact',not claims('Dana created you?',d,5));claims('Actually, Morgan did not create you.',d,6,True);ck('relationship_correction',not any(f['subject']=='morgan' and f['predicate']=='created' and f['active'] and f.get('positive',True) for f in d.facts()));ck('multiple_identity',len(identity_request('Who am I, who is Morgan, and who are you?'))==3)
    # Real 010 journal round-trip, not a replacement memory implementation.
    import tempfile
    with tempfile.TemporaryDirectory() as td:
        path=Path(td)/'dialog.jsonl';d.save(path);restored=Dialogue(mod,path);ck('memory_roundtrip',restored.facts()==d.facts())
    class Backend:
        def __init__(self):self.calls=0
        def search(self,host,q):self.calls+=1;return [{'host':host,'pageid':1,'title':'fixture','snippet':''}]
        def fetch(self,e):self.calls+=1;raise RuntimeError('HTTP 429; redirects not followed')
    back=Backend();net=GuardedNetwork(back,10,0);e=net.search(j.HOSTS[0],'test')[0];net.search(j.HOSTS[0],'test');ck('cache',back.calls==1)
    try:net.fetch(e)
    except RuntimeError:pass
    ck('rate_limit_stop',not net.available)
    try:net.search(j.HOSTS[1],'another')
    except RuntimeError:pass
    ck('no_retry_after_429',back.calls==2)
    net=GuardedNetwork(Backend(),1,0);net.search(j.HOSTS[0],'one')
    try:net.search(j.HOSTS[1],'two')
    except RuntimeError:pass
    ck('session_budget',net.calls==1)
    f=dict(text='How many indoor and outdoor hours?',qualifiers=['indoor','outdoor'],units=['hour'],dimensions=['time']);queries=public_queries(f,sem);ck('goal_queries',bool(queries) and all('indoor' in q or 'outdoor' in q for q in queries));ck('no_private_modifier',not public_queries(dict(f,text='How many Avery and Morgan hours?',qualifiers=['avery','morgan']),sem));ck('bridge_derived',public_queries(f,sem,('minute','hour'))[0]=='minute hour conversion')
    def rel(text,sha):
        z=comparisons(text,sem,'time');return [dict(r,raw_sha256=sha,source_url='fixture:'+sha,title=sha) for r in z]
    r=rel('One indoor hour equals two outdoor minutes.', 'a');ck('qualified_ratio',len(r)==1 and r[0]['left']['qualifier']=='indoor' and r[0]['right']['qualifier']=='outdoor');ck('negative_ratio',not rel('One hour is not equal to five minutes.','n'));ck('unit_filter',not rel('One meter equals two grams.','n'));ck('different_frame_same_unit',len(rel('One indoor hour equals two outdoor hours.','a'))==1)
    # Independent reference arithmetic ONLY in test fixtures, not runtime.
    def product(name,args):return {'answer':args[0]*args[1]}
    bridge=rel('One hour equals sixty minutes.','b');plans=compose(dict(value=3,unit='hour'),r,'hour',product,{'*':'mul'},bridge);ck('composition',any(z.get('complete') and z.get('value')=='1/10' for z in plans));ck('source_provenance',all(z.get('status')!='CONDITIONAL_ONLY' or z['path'][0]['evidence']['raw_sha256']=='a' for z in plans));ck('no_oracle_without_evidence',not compose(dict(value=3,unit='hour'),[],'hour',product,{'*':'mul'}))
    # Integration fixtures with the real historical memory loaded in main or
    # a caller. Here isolate routing: no actual external request.
    ck('unknown_not_search',not public_queries(dict(text='Who am I?',qualifiers=[],units=[],dimensions=[]),sem));ck('faithful_observation','No external' in realize(dict(status='OBSERVATION')))
    failures=[k for k,v in results if not v];CHECK(not failures,'JR2 self-tests failed: '+str(failures));print('JR2 SELF-TEST',len(results),'PASS',flush=True);return results


def dialogue_smoke(x,sem,policy,a):
    """Integrated development fixtures. Actual HLR and original neural policy
    on the user's machine; provider is a sealed synthetic snapshot fixture.
    No user exam text, ages, reference, or expected answer is used in runtime.
    """
    class FixtureProvider:
        def __init__(self):self.searches=[];self.fetches=[]
        def search(self,host,q):
            self.searches.append(q)
            if 'conversion' in q or 'number of' in q:return [dict(host=host,pageid=3,title='Hour conversion',snippet='One hour equals sixty minutes.')]
            return [dict(host=host,pageid=1,title='Indoor outdoor devices',snippet='Indoor devices and outdoor devices.'),dict(host=host,pageid=2,title='Indoor outdoor time comparison',snippet='One indoor hour equals two outdoor minutes.')]
        def fetch(self,e):
            self.fetches.append(e['pageid']);text={1:'A description of devices.',2:'One indoor hour equals two outdoor minutes.',3:'One hour equals sixty minutes.'}[e['pageid']]
            return dict(e,text=text,raw_sha256=str(e['pageid'])*64,source_url='fixture:'+str(e['pageid']))
    fixtures=FixtureProvider();network=GuardedNetwork(fixtures,20,0);d=Dialogue(x.mod);cfg=copy.copy(a);cfg.offline=True
    s=Session(x,sem,network,policy,ir3.EvidenceMemory(x.mod),d,cfg);rows=[]
    def test(name,q,expect):
        row=s.turn(q,len(rows));out=row['output'];rows.append(dict(name=name,row=row,pass_=bool(expect(out))))
    test('interval','I was 7. I am 19 now. How many years elapsed?',lambda o:o.get('partial_answer',{}).get('value')==12 and o['network_calls']==0)
    test('statement','The tank held 11 liters. The tank holds 29 liters now.',lambda o:o['status']=='OBSERVATION' and o['network_calls']==0)
    test('context','How many liters more?',lambda o:o.get('partial_answer',{}).get('value')==18 and o.get('used_context') and o['network_calls']==0)
    test('identity_claim','My name is Taylor. Jordan and I built you.',lambda o:o['status']=='OBSERVATION' and o['network_calls']==0)
    test('identity_recall','Who am I, and who created you?',lambda o:o['status']=='ATTRIBUTED_CONTEXT' and any(f['subject']==HUMAN and f['predicate']=='created' for r in o['identity'] for f in r['claims']) and o['network_calls']==0)
    test('correction','Actually, Jordan did not create you.',lambda o:o['status']=='OBSERVATION' and o['network_calls']==0)
    test('corrected_recall','Who created you?',lambda o:o['status']=='ATTRIBUTED_CONTEXT' and not any(f['subject']=='jordan' and f.get('positive',True) for r in o['identity'] for f in r['claims']) and o['network_calls']==0)
    test('observation','I forgot that you do not know that language.',lambda o:o['status']=='OBSERVATION' and o['network_calls']==0)
    test('unsupported_language','Cine sunt eu acum?',lambda o:o['status']=='LANGUAGE_UNSUPPORTED' and o['network_calls']==0)
    test('invalid_division','9/0',lambda o:o['status']=='CLARIFY' and o['network_calls']==0)
    cfg.offline=False
    test('discovered_bridge','I was 3. I am 6 now. How many indoor and outdoor hours have passed?',lambda o:o.get('partial_answer',{}).get('value')==3 and any(z.get('complete') and z.get('value')=='1/10' for z in o.get('composed_hypotheses',[])) and o['network_calls']<=6)
    return dict(total=len(rows),passed=sum(r['pass_'] for r in rows),details=rows,fixture_network_calls=network.calls,fixture_searches=fixtures.searches,fixture_fetches=fixtures.fetches,note='Controlled development fixtures, not a held-out natural language benchmark or live internet test.')


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--run',type=Path,default=Path('runs/NEXUS-015JR2-INTEGRATED-COMMUNICATION'));p.add_argument('--previous',type=Path,default=Path('runs/NEXUS-015IR2-PERSISTENT-INVESTIGATION'));p.add_argument('--global-run',type=Path,default=Path('runs/NEXUS-015IR3-GLOBAL-INVESTIGATION'));p.add_argument('--checkpoints',type=Path,default=Path('runs'));p.add_argument('--r2-report',type=Path);p.add_argument('--dialog-memory',type=Path);p.add_argument('--device',choices=('cpu','cuda','auto'),default='cpu');p.add_argument('--threads',type=int,default=4);p.add_argument('--eval-batch',type=int,default=12);p.add_argument('--history-cases',type=int,default=8);p.add_argument('--steps',type=int,default=4000000);p.add_argument('--seconds-per-item',type=float,default=15);p.add_argument('--query-limit',type=int,default=8);p.add_argument('--doc-limit',type=int,default=6);p.add_argument('--session-limit',type=int,default=32);p.add_argument('--request-interval',type=float,default=2.0);p.add_argument('--offline',action='store_true');p.add_argument('--self-test',action='store_true');p.add_argument('--skip-retention',action='store_true');a=p.parse_args()
    import nexus010 as memory
    tests=self_test(memory)
    if a.self_test:return
    CHECK(1<=a.history_cases<=64,'invalid history-cases budget');CHECK(2<=a.query_limit<=16 and 3<=a.doc_limit<=12 and 1<=a.session_limit<=100 and a.request_interval>=1,'invalid web limits');a.run.mkdir(parents=True,exist_ok=False)
    r=dict(stage='NEXUS-015JR2-JR5',status='ERROR',self_tests=tests,weight_updates=0,new_parameters=0,turns=[]);net=GuardedNetwork(j.Network(a.run/'documents',a.session_limit),a.session_limit,a.request_interval);t=time.monotonic()
    try:
        x=ir3.ready(a,r);sr=c.read(a.global_run/'summary.json');CHECK(sr['status']=='SYSTEM_GLOBAL_INVESTIGATION_PASS' and sr['protected_unchanged'] and all(sr['gates'].values()),'IR3 not validated');journal=a.global_run/'epistemic_memory.jsonl';CHECK(journal.is_file() and c.sha(journal)==sr['snapshot_reuse']['journal_sha256'],'global journal changed');r['protected_before'].update({str(q):c.sha(q) for q in (journal,a.global_run/'summary.json',Path(j.__file__),Path(jr.__file__),Path(ir3.__file__))});mem=ir3.EvidenceMemory.restore(x.mod,journal);sem=j.Semantic(a,x,r);pubs,choose,post=ir3.policies(a,x)
        def policy(keys,scope,mem,fetch,budget):return ir3.adaptive(keys,scope,mem,pubs,choose,post,fetch,budget,exhaustive=False)
        d=Dialogue(x.mod,a.dialog_memory)
        if a.dialog_memory:r['protected_before'][str(a.dialog_memory)]=c.sha(a.dialog_memory)
        session=Session(x,sem,net,policy,mem,d,a)
        r['grounding_smoke']=jr.integrated_smoke(x,sem,a);print('GROUNDING SMOKE',r['grounding_smoke']['grounded_correct'],'/',r['grounding_smoke']['cases'],flush=True)
        r['dialogue_smoke']=dialogue_smoke(x,sem,policy,a);print('DIALOGUE SMOKE',r['dialogue_smoke']['passed'],'/',r['dialogue_smoke']['total'],flush=True)
        if not a.skip_retention:
            retention={};r['retention_pass']=ir3.retention(a,x,retention);r['retention']=retention;print('RETENTION', 'PASS' if r['retention_pass'] else 'FAIL',flush=True)
        else:r['retention_pass']=None
        print('TRIL / English. Local conversation memory; bounded public measurement-relation searches only. Conditional results are not certified. quit to exit.',flush=True)
        start=max([int(k.split('/')[-1]) for k in d.keys('turn/')]+[-1])+1
        for index in range(start,start+100):
            try:q=input('You > ').strip()
            except (EOFError,KeyboardInterrupt):break
            if q.lower() in ('quit','exit'):break
            if not q:continue
            if len(q)>2000:print('TRIL > Please use a shorter message (maximum 2000 characters).',flush=True);continue
            row=session.turn(q,index);r['turns'].append(row);print('TRIL > '+row['english_realization'],flush=True);c.write(a.run/'human_session.json',r['turns']);d.save(a.run/'dialogue_memory.jsonl');mem.save(a.run/'epistemic_memory.jsonl')
        r['status']='HUMAN_SESSION_COMPLETE' if r['retention_pass'] is not False else 'RETENTION_REGRESSION'
        r['hlr_branch_selector']=dict(calls=x.select.calls,distinct=len(x.select.cache),trace=x.select.trace)
        d.save(a.run/'dialogue_memory.jsonl');mem.save(a.run/'epistemic_memory.jsonl')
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
            for path in (Path(__file__),Path(j.__file__),Path(jr.__file__)):z.write(path,'source/'+path.name)
        print(r['status'],'REPORT',out,flush=True)
    if r['status']!='HUMAN_SESSION_COMPLETE':raise SystemExit(1)
if __name__=='__main__':main()
