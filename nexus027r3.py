"""NEXUS-027R3: contextual semantic assimilation.
Extends exact R2 state, original Academy/HLR/Frontier/IR3/015E/010.
No weight updates, external LLM, operation-name dispatch, or target fact table.
"""
import argparse, copy, json, os, re, time, traceback, zipfile, hashlib
from pathlib import Path
from types import SimpleNamespace
import nexus027r2 as p
import nexus015jr2 as jr
b=p.b;ir=b.ir;j=p.j
NAME='NEXUS-027R3-CONTEXTUAL-SEMANTIC'
ROOT=Path(__file__).resolve().parent
R2RUN=Path('runs/NEXUS-027R2-EPISTEMIC-LINGUISTIC/1797452036358849300')
R2ZIP=Path('runs/NEXUS-027R2-EPISTEMIC-LINGUISTIC_report_1797452036358849300.zip')
R2SUMMARY='2266d4b17ab56d78e259bc7027f086367db3fe8b99389f18060fcb181919f5a5'
R2SCRIPT='d1e246fb6fad0548cd0c941291111f7ab8c24701d0766ae864068591b8ef2fbf'
NEGATIVE=re.compile(r"\b(?:not|never|unless|except|without|if|suppose|assume|might|would|could|incorrect|wrong)\b",re.I)
def norm(s):return b.normalize(s.strip(' .?!,;'))
def words(s):return re.findall(r"[a-z]+(?:-[a-z]+)?",s.casefold())
def terms(s):return {j.singular(w) for w in words(s) if w not in j.STOP and w not in ('another','one','other','also','especially','such','etc') and len(w)>1}
def definition_alternatives(text):
    """Emit independently stated infinitival clauses, preserving their source.
    Never extract across negation or hypothetical scope. No domain dictionary."""
    if NEGATIVE.search(text) or '?' in text:return []
    s=re.sub(r'^\s*(?:\([^()]{1,100}\)\s*)+','',text).strip()
    out=[]
    for part in re.split(r';',s):
        v=part.strip().rstrip('.')
        # An explicit infinitival gloss has an optional lexical scope prefix.
        m=re.fullmatch(r'(?i)to\s+(.{2,160})',v)
        if not m:m=re.fullmatch(r'(?i)of\s+[^;]{1,100},\s*to\s+(.{2,160})',v)
        if m and not NEGATIVE.search(m[1]):out.append('to '+m[1].strip())
    return list(dict.fromkeys(out))

def encyclopedia_glosses(term,d):
    # Extract explicit named definitions, with optional parenthetical/appositive
    # clauses. Source title must identify the requested concept (not arbitrary
    # substring in another page).
    if d['provider']!='wikipedia' or norm(d.get('title',''))!=norm(term):return []
    t=re.escape(term);out=[]
    for sentence in re.split(r'(?<=\.)\s+|\n+',d['text'])[:32]:
        if NEGATIVE.search(sentence) or '?' in sentence:continue
        m=re.match(r'(?i)^(?:an? |the )?'+t+r'(?:(?:\s*\([^)]{1,160}\))|(?:,\s*[^,]{1,160},))?\s+is\s+((?:an? |the ).{2,280})',sentence.strip())
        if m:out.append(dict(headword=term,pos='unspecified',text=m[1].rstrip('.'),span=sentence,kind='source_named_gloss'))
    return out

def enrich(term,docs):
    out=[]
    for raw in docs:
        d=copy.deepcopy(raw);defs=list(d.get('definitions',[]))+encyclopedia_glosses(term,d)
        for item in list(defs):
            if norm(item.get('headword',''))!=norm(term):continue
            for frag in definition_alternatives(item['text']):
                if norm(frag)!=norm(item['text']):
                    defs.append(dict(item,text=frag,span=item['text'],kind='source_infinitival_clause'))
        d['definitions']=defs;out.append(d)
    return out

def assess_math(x,a,lex,term,docs,prior=None):
    z=p.assess(x,a,lex,term,enrich(term,docs),prior)
    z['source_clause_anchors']=[v for v in z.get('anchors',[]) if v.get('span')]
    return z

def load_parent(a,r):
    """Read actual R2 report (or its original run directory), verify identities.
    Copy only journal bytes into new run, never alter R2 artifacts."""
    src=a.r2_parent
    if src.is_dir():
        def read(name):return (src/name).read_bytes()
    else:
        def read(name):
            with zipfile.ZipFile(src) as z:return z.read(name)
    summary=read('summary.json');b.require(hashlib.sha256(summary).hexdigest()==R2SUMMARY,'R2 summary identity mismatch')
    prev=json.loads(summary)
    b.require(prev['stage']==p.NAME and prev['status']=='PARTIAL_LIVE' and all(prev['gates'].values()) and prev['protected_unchanged'],'R2 parent integrity')
    origin=a.run/'parent';origin.mkdir()
    for f,h in prev['journal_hashes'].items():
        raw=read(f);b.require(hashlib.sha256(raw).hexdigest()==h,'R2 journal mismatch: '+f)
        (origin/f).write_bytes(raw)
    # Verify fetched document identities against actual saved API bytes.
    checked=set()
    for lesson in prev['lessons']:
        for doc in lesson.get('documents',[]):
            digest=doc['raw_sha256']
            if digest not in checked:
                raw=read('raw/'+digest+'.json')
                b.require(hashlib.sha256(raw).hexdigest()==digest,'R2 source hash mismatch');checked.add(digest)
    if src.is_file():r['protected_before'][str(src)]=b.sha(src)
    else:
        for f in ('summary.json',*prev['journal_hashes']):r['protected_before'][str(src/f)]=b.sha(src/f)
    r['parent_r2']=dict(stage=prev['stage'],status=prev['status'],counts=prev['counts'],source_payloads_verified=len(checked),summary_sha256=R2SUMMARY)
    return prev,origin

def source_defs(term,docs):
    out=[]
    for d in enrich(term,docs):
        for v in [*d.get('definitions',[]),*p.linked_definitions(term,d)]:
            if norm(v['headword'])==norm(term):
                out.append(dict(v,provider=d['provider'],source_url=d['source_url'],raw_sha256=d['raw_sha256']))
    return out

def taxonomy(d):
    """Narrow extraction of explicit nominal definitions. A definition is a
    sense-attributed source statement, not a proof of global truth.
    A compound class may imply its grammatical head, only as a hypothesis."""
    s=re.sub(r'^\s*(?:\([^()]{1,100}\)\s*)+','',d['text']).strip()
    if NEGATIVE.search(s) or '?' in s:return None
    if d.get('pos','').lower() not in ('noun','n','unspecified'):return None
    s=re.sub(r'(?i)^(?:an? |the )(?:type|kind|sort|form|class) of (?:an? |the )?', 'a ',s)
    m=re.match(r'(?i)^(?:an? |the )([a-z][a-z -]{1,100}?)(?=\s+(?:that|which|who|where|whose|used|designed|powered|having|consisting|capable|such|of|for|with|in|to)\b|[.;,:]|$)',s)
    if not m:return None
    phrase=norm(m[1]);t=words(phrase)
    if not 1<=len(t)<=7:return None
    head=j.singular(t[-1])
    if head in j.STOP or head in ('one','part','kind','type','sort','form','group','class','member'):return None
    return dict(parent=phrase,head=head,source=d['source_url'],raw_sha256=d['raw_sha256'],span=d['text'],kind='source_nominal_definition')

def related_defs(term,docs):
    out=[]
    for d in docs:
        title=norm(d.get('title',''))
        if d['provider']=='wikipedia' and title!=norm(term) and title.endswith(' '+norm(term)) and len(title.split())<=6:
            for v in encyclopedia_glosses(title,d)+p.linked_definitions(title,d):
                out.append(dict(v,provider=d['provider'],source_url=d['source_url'],raw_sha256=d['raw_sha256'],related_title=title))
    return out

def dedupe(defs):
    # Same correlated definition from multiple providers is one sense candidate.
    grouped={}
    for d in defs:
        k=' '.join(words(re.sub(r'^\s*\([^)]*\)\s*','',d['text'])))
        if not k:continue
        if k not in grouped:grouped[k]=dict(d,provenance=[])
        prov=dict(provider=d['provider'],url=d['source_url'],sha256=d['raw_sha256'])
        if prov not in grouped[k]['provenance']:grouped[k]['provenance'].append(prov)
    return list(grouped.values())

def context_clues(text,term):
    focus=j.focus(text)
    prefix=text[:text.lower().rfind(focus.lower())] if focus and focus.lower() in text.lower() else ''
    # Explicit contextual complements; do not make world assertions from them.
    clues=[]
    for z in re.finditer(r'\b(?:on|with|by|from|using)\s+([a-z][a-z-]{1,30})\b',prefix,re.I):
        w=z[1].lower()
        if w not in j.STOP and w not in terms(term) and w not in clues:clues.append(w)
    return dict(prefix=prefix.strip(),clues=clues[:2],tokens=sorted(terms(prefix)-terms(term)))

def relation_query(text,last):
    s=norm(text)
    # Restricted modal/categorical question grammar. Only typographical variants
    # of modal function words are corrected; no content-word or entity rewrite.
    def modal_fix(m):
        word=m[0]
        if word in ('can','cannot','could','may'):return word
        options=[]
        for target in ('cannot','could','may','can'):
            if abs(len(word)-len(target))>1:continue
            if len(word)==len(target):
                distance=sum(a!=b for a,b in zip(word,target))
            else:
                long,short=(word,target) if len(word)>len(target) else (target,word)
                distance=1 if any(long[:i]+long[i+1:]==short for i in range(len(long))) else 2
            if distance==1:options.append(target)
        return options[0] if len(options)==1 else word
    s=re.sub(r'\b[a-z]{2,8}\b(?=\s+be\b)',modal_fix,s)
    m=re.fullmatch(r'(?:can|could|may)\s+(.+?)\s+be\s+(.+)',s)
    if not m:m=re.fullmatch(r'(.+?)\s+(?:can|cannot|can not|could|could not|may|may not)\s+be\s+(.+)',s)
    mode='possible_overlap'
    if not m:
        m=re.fullmatch(r'is\s+(.+?)\s+(?:an?|the)\s+(.+)',s);mode='categorical'
    if not m or '?' not in text:return None
    def clean(z):
        z=re.sub(r'^(?:an?|the)\s+','',z.strip())
        return last if z in ('it','that','this','one') and last else z
    a,bb=clean(m[1]),clean(m[2])
    if not a or not bb or a==bb or max(len(a.split()),len(bb.split()))>6:return None
    return dict(subject=a,category=bb,mode=mode,negative=bool(re.search(r'\b(?:cannot|can not|could not|may not)\b',s)),text=text)

def graph_evidence(x,a,definition,target,graph_runner=None):
    """HLR on typed, attributed taxonomy edges. No edge fabricated for a
    missing relation. Path existence is conditional on the extracted premise.
    Incomplete graph absence is NOT universal negation."""
    rel=taxonomy(definition)
    if not rel:return dict(status='UNKNOWN',reason='NO_EXPLICIT_NOMINAL_PREMISE')
    parent=rel['parent'];head=rel['head'];goal=norm(target)
    # Only use a compound's grammatical head for a scoped hypothesis.
    nodes=['sense',parent]
    edges=[['sense',parent]]
    if head!=parent:edges.append([parent,head])
    if goal not in {parent,head}:return dict(status='UNKNOWN',premise=rel,reason='TARGET_NOT_SUPPORTED_BY_EXTRACTED_PREMISE')
    if goal=='sense' or len(goal)>32 or len(parent)>32:return dict(status='UNKNOWN',premise=rel,reason='GRAPH_BOUND')
    q=dict(edges=edges,start='sense',goal=goal)
    try:out=(graph_runner or (lambda q:ir.graph_command(json.dumps(q),x,a)))(q)
    except Exception as exc:return dict(status='UNKNOWN',premise=rel,reason=str(exc),graph=q)
    dist=out.get('distance');expected=1 if goal==parent else 2
    return dict(status='SUPPORTED_PATH' if out.get('status')=='ANSWER' and type(dist) is int and dist==expected else 'UNKNOWN',
        premise=rel,graph=q,hlr=out,conditional=True)

def rank_senses(x,a,sem,term,defs,ctx,bridges,graph_runner=None):
    candidates=dedupe(defs)
    candidates=[d for d in candidates if d.get('pos','').lower() in ('noun','n','unspecified','adjective','adj')] or candidates
    if not candidates:return dict(status='NO_SOURCE_DEFINITIONS',candidates=[])
    query=(ctx['prefix']+' '+term).strip()
    try:
        # Academy scores are genuinely derived from checkpoint; no confidence
        # threshold is treated as entailment. Rank long glosses in snippets.
        scores=dict(sem.rank(query,[d['text'] for d in candidates]))
    except Exception:scores={}
    global_paths=[]
    for bb in bridges:
        for d in bb.get('definitions',[])[:60]:
            path=graph_evidence(x,a,d,term,graph_runner)
            if path['status']=='SUPPORTED_PATH':
                global_paths.append(dict(term=bb['term'],definition=d,path=path))
                break
    rows=[]
    for i,d in enumerate(candidates):
        direct=terms(d['text'])&set(ctx['tokens'])
        links=[]
        for z in global_paths:
            rel=z['path']['premise'];specific=terms(rel['parent'])-terms(term)
            # Only actual shared words in an explicit subtype premise and
            # definition can support a contextual hypothesis.
            common=specific&terms(d['text'])
            if common:links.append(dict(term=z['term'],shared=sorted(common),evidence=z))
        rows.append(dict(definition=d,academy_score=scores.get(i),direct_context_terms=sorted(direct),source_bridges=links,
            rank_key=[len(links),len(direct),scores.get(i) if scores.get(i) is not None else -2]))
    rows.sort(key=lambda z:z['rank_key'],reverse=True)
    top=rows[0];equal=[z for z in rows if z['rank_key'][:2]==top['rank_key'][:2]]
    # Even a unique overlap does not certify factual classification; explicitly
    # separate ranked hypothesis from supported subtype path.
    status='CONTEXT_SUPPORTED_HYPOTHESIS' if top['source_bridges'] else 'CONTEXT_HYPOTHESES' if ctx['prefix'] else 'SOURCED_SENSES'
    return dict(status=status,term=term,context=ctx,recommended=top['definition'],candidates=rows[:8],
                subtype_paths=global_paths,ambiguity=len(equal)>1,certainty='Conditional source-based sense ranking; not universal truth.')

class Runtime:
    def __init__(self,x,a,sem,lex,concepts,mem,dialogue,prev,report):
        self.x=x;self.a=a;self.sem=sem;self.lex=lex;self.concepts=concepts;self.mem=mem;self.dialogue=dialogue
        self.report=report;self.policy=ir.policies(a,x);self.fd=p.FormalDiscovery(a);self.net=p.Network(a.run/'raw',a.network_budget)
        self.docs={l['term']:l.get('documents',[]) for l in prev['lessons'] if l.get('term') and l.get('documents')}
        self.serial=0
    def fetch(self,term,math_scope=False,refresh=False,allow_online=True):
        if not refresh and term in self.docs:
            defs=source_defs(term,self.docs[term])
            if defs or math_scope:return dict(term=term,documents=self.docs[term],definitions=defs,origin='R2_OR_SESSION_EVIDENCE')
        cached=p.concept_lookup(self.concepts,term)
        if cached and not refresh and not math_scope:
            return dict(term=term,documents=[],definitions=cached['definitions'],origin='PERSISTED_ATTRIBUTED_CONCEPT')
        if not allow_online or self.a.offline:
            return dict(term=term,documents=self.docs.get(term,[]),definitions=source_defs(term,self.docs.get(term,[])),origin='OFFLINE_NO_NEW_EVIDENCE')
        # R2 discovery performs actual acquisition and Investigator/R6 selection.
        # It may stage an alias in its temporary lexicon; R3 is the only writer
        # of the live language journal, after R3 assessment of all evidence.
        staged=b.Lexicon(self.x.mod,copy.deepcopy(self.lex.j))
        self.serial+=1
        z=p.discover(self.x,self.a,staged,self.sem,self.net,self.policy,self.mem,self.fd,term,math_scope=math_scope,serial=self.a.run.name+':'+str(self.serial))
        self.report['acquisition'].append(z)
        ds=z.get('documents',[])
        if ds:self.docs.setdefault(term,[]).extend(ds)
        docs=self.docs.get(term,[])
        defs=source_defs(term,docs)
        if defs:p.concept_record(self.x.mod,self.concepts,dict(term=term,definitions=defs))
        return dict(term=term,documents=docs,definitions=defs,origin='R2_DISCOVERY')
    def math(self,term,allow_online=True,refresh=False):
        known=self.lex.forward_text(term)
        if known is not None:return dict(term=term,status='KNOWN_R2_OR_R3',program=known[0] if len(known)==1 else known,origin='JOURNAL')
        got=self.fetch(term,True,refresh,allow_online)
        if not got['documents']:return dict(term=term,status='UNRESOLVED',program=None,reason='NO_DOCUMENT_EVIDENCE')
        prior=b.semantic_proposal(self.sem,self.lex,term)
        z=assess_math(self.x,self.a,self.lex,term,got['documents'],prior)
        z['origin']=got['origin']
        if z['program'] and z['status'].startswith('ACQUIRED_'):
            digest=ir.c.digest([term,z['anchors'],z['observations'],z['study']])
            self.lex.record(term,z['program'],digest);z['evidence_id']=digest
        return z
    def definition(self,text,term,allow_online=True):
        got=self.fetch(term,False,allow_online=allow_online)
        ctx=context_clues(text,term)
        # Reuse preceding local context on a bare follow-up definition request.
        old=self.dialogue.get('context/latest')
        if not ctx['prefix'] and old and old.get('term')==term:
            ctx=old['context']
        bridges=[]
        for clue in ctx['clues']:
            # Hypothesis derived compositionally from contextual complement and
            # target; not a hardcoded subtype or fact.
            compound=clue+' '+term
            z=self.fetch(compound,False,allow_online=allow_online)
            if z['definitions']:bridges.append(z)
        result=rank_senses(self.x,self.a,self.sem,term,got['definitions'],ctx,bridges)
        result['origin']=got['origin'];result['bridge_queries']=[w+' '+term for w in ctx['clues']]
        self.dialogue.put('context/latest',dict(term=term,context=ctx,last_status=result['status']))
        return result
    def relation(self,q,allow_online=True):
        # Possibility of overlap can be supported by either subtype direction;
        # categorical queries only test subject -> category.
        pairs=[(q['subject'],q['category'])]
        if q['mode']=='possible_overlap':pairs.append((q['category'],q['subject']))
        trials=[];supported=[];related=[]
        for sub,base in pairs:
            got=self.fetch(sub,False,allow_online=allow_online)
            for d in dedupe(got['definitions'])[:100]:
                z=graph_evidence(self.x,self.a,d,base)
                if z['status']=='SUPPORTED_PATH':
                    supported.append(dict(subtype=sub,category=base,definition=d,path=z))
                    break
            for d in related_defs(sub,got.get('documents',[])):
                z=graph_evidence(self.x,self.a,d,base)
                if z['status']=='SUPPORTED_PATH':related.append(dict(requested=sub,related_title=d['related_title'],category=base,definition=d,path=z))
            trials.append(dict(subject=sub,category=base,definitions=len(got['definitions']),origin=got['origin']))
        # A question with surface negation does not establish a negative fact.
        # No path is unknown, not "impossible". Source is only a sense premise.
        return dict(status='SOURCE_SUPPORTED_POSSIBILITY' if supported and q['mode']=='possible_overlap' else 'SOURCE_SUPPORTED_SENSE_CLASSIFICATION' if supported else 'RELATED_SOURCE_HYPOTHESIS' if related else 'UNRESOLVED_RELATION',
            query=q,source_paths=supported,related_hypotheses=related,trials=trials,
            answer=('The cited definition supports this possibility; it does not imply that every instance belongs to this subtype.' if supported and q['mode']=='possible_overlap' else
                    'The cited sense supports the requested classification.' if supported else
                    'A related source concept has an attributed class relationship, but the requested wording is not yet resolved.' if related else
                    'I do not have sufficient evidence to establish or reject this relationship.'),
            certainty='Conditional on the attributed source statements and extracted class relation.')
    def turn(self,text,allow_online=True,ask=None):
        # Direct native paths always bypass linguistic parsing.
        if text.startswith('graph '):return ir.graph_command(text[6:],self.x,self.a)
        if text.startswith('english '):return ir.english_command(text[8:],self.x,self.a)
        native=ir.command(text,self.x.mem,self.x.nt,self.x.select,self.a.steps,self.a.seconds_per_item)
        if native['status'] in ('ANSWER','OK','ABSTAIN'):return native
        last=self.dialogue.get('context/latest')
        rel=relation_query(text,last.get('term') if last else None)
        if rel:return self.relation(rel,allow_online)
        term=p.target(text,self.sem)
        query=j.focus(text)
        if term and re.match(r'(?i)^(?:what|which)\s+(?:is|are)\b',query):
            # Preserve interlocutor graph observations and raw context before
            # hypothesis selection. They are attributed, not world truth.
            jr.claims(text,self.dialogue,self.serial)
            return self.definition(text,term,allow_online)
        known=self.lex.forward_text(text)
        if known or (term and '?' not in text):
            z=dict(status='KNOWN',program=known) if known else self.math(term,allow_online)
            if z.get('program') and ask is not None:
                v=ask('Value (blank if unknown) > ').strip()
                if not v or (v.isascii() and v.isdigit() and len(v)<=6):
                    return b.interact(self.x,self.lex,text if known else term,int(v) if v else None,self.a)
            return z
        return dict(status='CLARIFY_QUERY',reason='No supported contextual question or independent formal request; please clarify.')

def concise(z):
    if 'candidates' in z:
        best=z.get('recommended')
        return dict(status=z['status'],term=z.get('term'),hypothesis=best.get('text') if best else None,source=best.get('source_url') if best else None,
            alternatives=[dict(text=v['definition']['text'],source=v['definition']['source_url']) for v in z['candidates'][1:3]],
            contextual_subtypes=[dict(term=w['term'],class_=w['path']['premise']['parent'],source=w['definition']['source_url']) for w in z.get('subtype_paths',[])],
            ambiguity=z.get('ambiguity'),certainty=z.get('certainty'))
    if 'source_paths' in z:
        return dict(status=z['status'],answer=z['answer'],evidence=[dict(subtype=w['subtype'],category=w['category'],definition=w['definition']['text'],source=w['definition']['source_url']) for w in z['source_paths']],related=[dict(term=w['related_title'],definition=w['definition']['text'],source=w['definition']['source_url']) for w in z.get('related_hypotheses',[])],certainty=z['certainty'])
    if 'anchors' in z:
        return dict(status=z['status'],term=z['term'],program=z['program'],reason=z['reason'])
    return z

def controls(x,a,lex,sem,graph_runner=None):
    """Separate artificial fixtures, no data inserted in live memory."""
    def doc(term,definition):
        return dict(provider='dictionary',source_url='synthetic-control',raw_sha256='fixture',text='',definitions=[dict(headword=term,pos='verb',text=definition)])
    # Novel label and clause context; expected mapping only in grader.
    z=assess_math(x,a,lex,'flarn',[doc('flarn','Of a quantity, term or expression, to multiply by itself; to raise to the second power.')])
    other=assess_math(x,a,lex,'flarn',[doc('flarn','If it were possible, to multiply by itself.')])
    conflict=assess_math(x,a,lex,'flarn',[doc('flarn','To multiply by itself; to multiply by two.')])
    fixture=dict(headword='nivar',pos='noun',text='A copper instrument that measures vibration.',provider='dictionary',source_url='synthetic-control',raw_sha256='fixture')
    g=graph_evidence(x,a,fixture,'instrument',graph_runner)
    ng=graph_evidence(x,a,fixture,'animal',graph_runner)
    rel=relation_query('Can it be an instrument?','nivar')
    typo=relation_query('a nivar canot be an instrument?','nivar')
    # Held-out contextual ambiguity: rank with distinct explicit source class
    # bridge, negative graph test, and no global affirmation from missing edges.
    sense1=dict(fixture,headword='instrument',text='A copper device for measuring vibration.')
    sense2=dict(fixture,headword='instrument',text='A document granting authority.')
    bridge=dict(term='copper instrument',definitions=[dict(fixture,headword='copper instrument',text='A copper instrument used in testing.')])
    q=rank_senses(x,a,sem,'instrument',[sense2,sense1],dict(prefix='A unit with copper',clues=['copper'],tokens=['copper']),[bridge],graph_runner)
    out=dict(clause_assimilation=z.get('program')=='square',hypothetical_rejected=other.get('program') is None,
       contradictory_alias_rejected=conflict.get('program') is None,source_graph=g,missing_graph=ng,
       graph_supported=g['status']=='SUPPORTED_PATH',missing_unknown=ng['status']=='UNKNOWN',
       contextual_bridge=q.get('status')=='CONTEXT_SUPPORTED_HYPOTHESIS' and q.get('recommended',{}).get('text')==sense1['text'],
       followup=rel is not None and rel['subject']=='nivar' and rel['category']=='instrument',typo=typo is not None and typo['negative'],
       native_independent=b.interact(x,lex,'uninterpretable input',7,a,native=['square'])['answer']==49)
    out['pass']=all(out[k] for k in ('clause_assimilation','hypothetical_rejected','contradictory_alias_rejected','graph_supported','missing_unknown','contextual_bridge','followup','typo','native_independent'))
    return out

def main():
    os.chdir(ROOT);ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--device',default='cuda',choices=('cuda','cpu','auto'))
    ap.add_argument('--parent',type=Path,default=p.PARENT)
    ap.add_argument('--r2-parent',type=Path,default=None,help='Exact R2 run directory or report zip')
    ap.add_argument('--interactive',action='store_true');ap.add_argument('--offline',action='store_true')
    ap.add_argument('--refresh-unresolved',action='store_true',help='Use R2 online acquisition for unresolved replay math terms')
    ap.add_argument('--network-budget',type=int,default=42);ap.add_argument('--term-budget',type=int,default=9)
    ap.add_argument('--docs-per-provider',type=int,default=1);ap.add_argument('--study-budget',type=int,default=16)
    ap.add_argument('--no-formal',action='store_true')
    ap.add_argument('--resume',type=Path,help='Resume an eligible R3 run directory; preserve dialogue and journals')
    a=ap.parse_args();
    if a.resume:a.interactive=True
    a.r2_parent=a.r2_parent or (R2RUN if R2RUN.is_dir() else R2ZIP)
    b.require(1<=a.network_budget<=100 and 4<=a.term_budget<=16 and 1<=a.docs_per_provider<=3 and 2<=a.study_budget<=64,'invalid budgets')
    a.previous=b.IR2;a.checkpoints=Path('runs');a.threads=4;a.eval_batch=12;a.history_cases=8
    a.steps=4000000;a.seconds_per_item=15.;a.r2_report=None
    a.run=Path('runs')/NAME/str(time.time_ns());a.run.mkdir(parents=True)
    r=dict(stage=NAME,status='ERROR',weight_updates=0,new_parameters=0,mode='OFFLINE' if a.offline else 'REPLAY_PLUS_OPTIONAL_LIVE',assimilation=[],exam=[],acquisition=[],session=[])
    try:
        b.require(b.sha(Path(p.__file__))==R2SCRIPT,'R2 script identity mismatch')
        b.require(b.sha(Path(b.__file__))=='cb0d05a192590c6f3de39130c3a58aa258713ec7088b50c82e344d016f1874c5','027 script mismatch')
        for f,d in p.HASHES.items():b.require(b.sha(a.parent/f)==d,'027 artifact mismatch: '+f)
        x,h=b.restore(a,r);r['protected_before'].update({str(a.parent/f):d for f,d in p.HASHES.items()})
        prev,origin=load_parent(a,r)
        lex=b.Lexicon(x.mod,x.mod.Journal.restore(origin/'language_memory_final.jsonl'))
        old={v.graph[0][1]:lex.lookup(v.graph[0][1]) for v in lex.j.active()}
        concepts=x.mod.Journal.restore(origin/'attributed_concepts.jsonl')
        mem=ir.EvidenceMemory.restore(x.mod,origin/'epistemic_memory.jsonl')
        dlg=jr.Dialogue(x.mod)
        if a.resume:
            previous=ir.c.read(a.resume/'summary.json')
            b.require(previous['stage']==NAME and previous['parent_r2']['summary_sha256']==R2SUMMARY and previous['status'] in ('PARTIAL_ASSIMILATION','BOUNDED_ASSIMILATION_PASS','NO_ASSIMILATION_GAIN') and previous['protected_unchanged'] and all(previous['gates'].values()),'R3 resume not eligible')
            for f in ('language_memory_final.jsonl','attributed_concepts.jsonl','epistemic_memory.jsonl','dialogue.jsonl'):
                digest=previous['journal_hashes'][f];b.require(b.sha(a.resume/f)==digest,'R3 resume journal hash mismatch: '+f)
                r['protected_before'][str(a.resume/f)]=digest
            r['protected_before'][str(a.resume/'summary.json')]=b.sha(a.resume/'summary.json')
            lex=b.Lexicon(x.mod,x.mod.Journal.restore(a.resume/'language_memory_final.jsonl'))
            b.require(all(lex.lookup(k)==v for k,v in old.items()),'R3 resume lost R2 lexical memory')
            old.update({v.graph[0][1]:lex.lookup(v.graph[0][1]) for v in lex.j.active()})
            concepts=x.mod.Journal.restore(a.resume/'attributed_concepts.jsonl')
            mem=ir.EvidenceMemory.restore(x.mod,a.resume/'epistemic_memory.jsonl')
            dlg=jr.Dialogue(x.mod,a.resume/'dialogue.jsonl')
        sem=j.Semantic(a,x,r);models={**x.models,'investigator':x.inv,'premise':x.ver,'evidence':x.ev,'academy':sem.model}
        before={k:b.tensor_hash(v) for k,v in models.items()}
        r['retention_before']=b.native_baseline(x,a,h)
        r['controls']=controls(x,a,lex,sem);print('CONTROL',r['controls']['pass'],flush=True)
        rt=Runtime(x,a,sem,lex,concepts,mem,dlg,prev,r)
        # Reanalyze captured material; no exam expected labels in the acquisition.
        for term in [z[0] for z in p.EXAM]:
            z=rt.math(term,allow_online=False)
            if not z.get('program') and a.refresh_unresolved and not a.offline:
                z=rt.math(term,allow_online=True,refresh=True)
            r['assimilation'].append(z);print(term,z['status'],z.get('program'),flush=True)
        journal=a.run/'language_memory_final.jsonl';lex.j.save(journal)
        lex=b.Lexicon(x.mod,x.mod.Journal.restore(journal));rt.lex=lex
        for term,op in p.EXAM:
            ans=b.interact(x,lex,term,19,a);combo=b.interact(x,lex,term+' double the value',7,a)
            rev=lex.reverse((op,'double'));rtp=lex.forward_text(' '.join(rev)) if rev else None
            independent=b.interact(x,lex,'uninterpretable input',19,a,native=[op])
            r['exam'].append(dict(term=term,expected=op,actual=ans,combo=combo,correct=ans['program']==(op,) and ans['answer']==b.teacher(op,19),
              composed=combo['program']==(op,'double') and combo['answer']==b.grade((op,'double'),7),reverse=rtp==(op,'double'),independent=independent['answer']==b.teacher(op,19)))
        # Development replay only, no live acquisition or memory promotion from
        # prior dialogue. Keep it separate from the actual new interactive test.
        dev=Runtime(x,a,sem,lex,copy.deepcopy(concepts),mem,jr.Dialogue(x.mod),prev,dict(acquisition=[]))
        r['dialogue_replay']=[]
        for z in prev.get('session',[]):
            out=dev.turn(z['input'],allow_online=False)
            r['dialogue_replay'].append(dict(input=z['input'],output=out))
        if a.interactive:
            print('TRIL: definition questions, modal follow-ups, mathematical phrases, direct native/graph; quit exits.',flush=True)
            while True:
                try:text=input('You > ').strip()
                except (EOFError,KeyboardInterrupt):break
                if text.casefold()=='quit':break
                if not text:continue
                try:
                    out=rt.turn(text,allow_online=not a.offline,ask=input)
                    print('TRIL > '+json.dumps(concise(out),ensure_ascii=False),flush=True)
                    r['session'].append(dict(input=text,output=out))
                    lex.j.save(journal);rt.concepts.save(a.run/'attributed_concepts.jsonl');rt.mem.save(a.run/'epistemic_memory.jsonl');rt.dialogue.save(a.run/'dialogue.jsonl')
                except (EOFError,KeyboardInterrupt):break
                except Exception as exc:print('TRIL > UNRESOLVED:',str(exc),flush=True);r['session'].append(dict(input=text,error=str(exc)))
        lex.j.save(journal);concepts.save(a.run/'attributed_concepts.jsonl');mem.save(a.run/'epistemic_memory.jsonl');dlg.save(a.run/'dialogue.jsonl')
        r['journal_hashes']={f:b.sha(a.run/f) for f in ('language_memory_final.jsonl','attributed_concepts.jsonl','epistemic_memory.jsonl','dialogue.jsonl')}
        r['network']=dict(calls=rt.net.calls,blocked=rt.net.blocked,trace=rt.net.trace,formal=rt.fd.info)
        r['retention_after']=b.native_baseline(x,a,h)
        r['gates']=dict(controls=r['controls']['pass'],prior_language_unchanged=all(lex.lookup(k)==v for k,v in old.items()),
              native_retention=r['retention_before']==r['retention_after'],weights_unchanged=before=={k:b.tensor_hash(v) for k,v in models.items()},
              independent_native=all(z['independent'] for z in r['exam']))
        n=len(r['exam']);correct=sum(z['correct'] and z['composed'] and z['reverse'] for z in r['exam'])
        new=sum(z['status'].startswith('ACQUIRED_') for z in r['assimilation'])
        accepted=sum(bool(z.get('program')) for z in r['assimilation'])
        r['counts']=dict(correct_end_to_end=correct,total=n,new_assimilation=new,accepted=accepted,baseline_r2=prev['counts']['correct_end_to_end'],network_calls=rt.net.calls)
        safe=all(r['gates'].values()) and correct==accepted
        r['status']='FAIL' if not safe else 'BOUNDED_ASSIMILATION_PASS' if correct==n else 'PARTIAL_ASSIMILATION' if correct>prev['counts']['correct_end_to_end'] else 'NO_ASSIMILATION_GAIN'
    except Exception as exc:r.update(error=str(exc),traceback=traceback.format_exc());print(r['traceback'],flush=True)
    finally:
        r['protected_unchanged']=all(Path(p).is_file() and b.sha(p)==d for p,d in r.get('protected_before',{}).items()) if r.get('protected_before') else None
        if r['protected_unchanged'] is False:r['status']='INTEGRITY_FAILURE'
        b.write(a.run/'summary.json',r)
        out=a.run.parent.parent/(NAME+'_report_'+a.run.name+'.zip')
        with zipfile.ZipFile(out,'x',zipfile.ZIP_DEFLATED) as z:
            for f in a.run.rglob('*'):
                if f.is_file():z.write(f,str(f.relative_to(a.run)))
            z.write(__file__,'source/nexus027r3.py')
        print(r['status'],r.get('counts'),out,flush=True)
    return int(r['status'] in ('ERROR','INTEGRITY_FAILURE','FAIL'))
if __name__=='__main__':raise SystemExit(main())
