"""NEXUS-015J: first-contact bridge with bounded autonomous document acquisition.
No external language model, no exam-specific facts, no weight updates.
Exploratory English problem interpretation: source discovery, evidence-derived
quantitative hypotheses and bounded composition with learned formal procedures.
A semantic score is not a verified interpretation. All inferred plans remain conditional.
Free text retrieval and procedural hypotheses are exploratory: no general semantic entailment or NL-to-plan compiler.
Run from the existing TRIL-Nexus checkout. Public search sends derived words (not the full prompt).
"""
import argparse, hashlib, html, itertools, json, math, re, time, traceback, zipfile
from fractions import Fraction
from collections import Counter
from pathlib import Path
from urllib.parse import urlencode, quote
import nexus015ir3 as ir3
c=ir3.c
CHECK=c.require
HOSTS=('en.wikipedia.org','en.wikisource.org')
# General retrieval stop words, not intent rules or answer templates.
STOP=set('a an the i me my mine you your yours he she it we they him her them our their is am are was were be been being have has had do does did can could would should will shall may might must what which who whom whose where when why how much many in on at for of to from by with and or but as than then now this that these those there here between both about into if not no so up down again'.split())

def sha_bytes(b):return hashlib.sha256(b).hexdigest()
def words(text,tokenize):return [w for w in tokenize(text) if w.isalpha() and w not in STOP and len(w)>1]
def proposals(text,tokenize):
    ws=words(text,tokenize);u=list(dict.fromkeys(ws));out=[]
    def add(a):
        s=' '.join(dict.fromkeys(a))
        if s and s not in out:out.append(s)
    add(u[-5:]);add(u[:5]);add(u)
    for n in (3,2):
        for j in range(len(u)-n,-1,-1):add(u[j:j+n])
    return [s[:180].strip() for s in out if len(s)<=180][:40]

def clean(s):return ' '.join(html.unescape(re.sub(r'<[^>]*>',' ',str(s))).split())
def snippets(text,tokenize,limit=96):
    # Sentence/length boundaries only; no extraction of asserted relations.
    text=clean(text);parts=re.split(r'(?<=[.!?])\s+|\n+',text);out=[]
    for part in parts:
        w=part.split();buf=[]
        for t in w:
            if len(tokenize(' '.join(buf+[t])))>limit:
                if buf:out.append(' '.join(buf));buf=[]
            if len(tokenize(t))<=limit:buf.append(t)
        if buf:out.append(' '.join(buf))
        if len(out)>=48:break
    return out[:48]

class Semantic:
    def __init__(self,a,x,r):
        import torch,nexus014a as academy,nexus014br3 as br3
        from nexus.checkpoint import load
        self.torch=torch;self.r1=academy.r1;self.br3=br3;self.device=x.device
        cp=a.checkpoints/'NEXUS-014-ACADEMY-A1'/'selected_available_a1.pt';s=c.read(cp.parent/'summary.json')
        CHECK(s['status']=='AVAILABLE_CURRICULUM_PASS' and s['protected_unchanged'] and c.sha(cp)==s['selected_sha256'],'A1 checkpoint integrity')
        state=load(cp);self.model=self.r1.ConceptEncoder(True).to(x.device);self.model.load_state_dict(state['model'],strict=True);self.model.eval().requires_grad_(False)
        self.memory={};self.memory_status='unavailable';ar=None
        try:
            ar=academy.Archive(a.checkpoints,'NEXUS-013DAR2',a.r2_report);self.memory=ar.obj('anchor_labels.json')['words'];self.memory_status='loaded'
        except Exception as exc:r['lexical_memory_error']=str(exc)
        r['protected_before'].update({str(cp):c.sha(cp),str(cp.parent/'summary.json'):c.sha(cp.parent/'summary.json')})
        if ar:r['protected_before'].update(ar.inputs)
        r['semantic_model']=dict(checkpoint=str(cp),lexical_memory=self.memory_status,full_a1=s.get('full_a1'),legacy_exam=s.get('legacy_exam',{}).get('after'))
    def tokenize(self,t):return self.r1.tokenize(t)
    def rank(self,q,items):
        if not items:return []
        if not 0<len(self.tokenize(q))<=self.r1.TOKENS:return [(j,None) for j in range(len(items))]
        ok=[j for j,t in enumerate(items) if 0<len(self.tokenize(t))<=self.r1.TOKENS];scores={}
        with self.torch.inference_mode():
            _,v=self.br3.vectors(self.model,self.br3.pack(self.r1,[q],self.device,self.memory));v=self.torch.nn.functional.normalize(v,dim=-1)
            for k in range(0,len(ok),16):
                idx=ok[k:k+16];_,w=self.br3.vectors(self.model,self.br3.pack(self.r1,[items[j] for j in idx],self.device,self.memory));w=self.torch.nn.functional.normalize(w,dim=-1);scores.update((j,float(score) if math.isfinite(score) else None) for j,score in zip(idx,(w@v.T).flatten().cpu().tolist()))
        return sorted(((j,scores.get(j)) for j in range(len(items))),key=lambda p:(p[1] is None,-(p[1] or 0),p[0]))

class Network:
    """Provider adapter for original 013A transport; restores module globals.
    Single-threaded, fixed public hosts, GET only, TLS/public DNS/no redirects/size limits inherited.
    """
    def __init__(self,root,budget):self.root=root;self.budget=budget;self.calls=0;self.trace=[];root.mkdir(parents=True,exist_ok=True)
    def api(self,host,params):
        import nexus013a as acq
        CHECK(host in HOSTS and params.get('action')=='query','unauthorized request')
        CHECK(self.calls<self.budget,'network budget exhausted');self.calls+=1
        path='/w/api.php?'+urlencode(dict(params,format='json',formatversion=2));key='015j-public';oldhost=acq.HOST;oldcat=acq.CATALOG.copy();event=dict(host=host,path=path,status='ERROR');self.trace.append(event)
        try:
            acq.HOST=host;acq.CATALOG[key]=(path,host,'json');raw,meta=acq.fetch(key);data=json.loads(raw);CHECK(isinstance(data,dict) and 'error' not in data,'provider API error');digest=sha_bytes(raw);(self.root/(digest+'.json')).write_bytes(raw);event.update(status='OK',sha256=digest,meta=meta);return data,digest
        except Exception as exc:event['error']=str(exc);raise
        finally:acq.HOST=oldhost;acq.CATALOG.clear();acq.CATALOG.update(oldcat)
    def search(self,host,q):
        d,digest=self.api(host,dict(action='query',list='search',srsearch=q,srlimit=5,srnamespace=0));out=[]
        for v in d.get('query',{}).get('search',[]):
            if type(v.get('pageid')) is int and v['pageid']>0 and isinstance(v.get('title'),str):out.append(dict(host=host,pageid=v['pageid'],title=v['title'],snippet=clean(v.get('snippet','')),search_sha256=digest,query=q))
        return out
    def fetch(self,e):
        params=dict(action='query',pageids=e['pageid'],prop='revisions|info',rvprop='ids|content',rvslots='main',inprop='url')
        if e['host']=='en.wikipedia.org':params.update(prop='revisions|info|extracts',explaintext=1,exlimit=1)
        d,digest=self.api(e['host'],params)
        p=d['query']['pages'][0];CHECK(p.get('pageid')==e['pageid'] and p.get('revisions'),'page missing or changed');v=p['revisions'][0];t=v['slots']['main']['content'];CHECK(isinstance(t,str) and type(v['revid']) is int,'unsupported page content');t=p.get('extract') or t;CHECK(isinstance(t,str),'invalid extract');return dict(e,revision=v['revid'],source_url='https://'+e['host']+'/w/index.php?oldid='+str(v['revid']),raw_sha256=digest,text=t[:180000],truncated=len(t)>180000,text_format='provider_plain_extract' if p.get('extract') else 'revision_wikitext')

# Generic English cardinal decoding for evidence spans; not a world-knowledge table.
# No target unit, conversion factor, source title or test question is supplied.
ONES={w:j for j,w in enumerate('zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen'.split())}
TENS={w:j*10 for j,w in enumerate('twenty thirty forty fifty sixty seventy eighty ninety'.split(),2)}
SCALES={'hundred':100,'thousand':1000,'million':1000000,'billion':1000000000}
RELATORS={'as','like','equals','equal','equivalent','per','corresponds','represents','means','contains','comprises','consists','makes','is','are','=',':'}
# Labels describe the already acquired arithmetic notation, not rules for user intent.
OPLABEL={'+':'addition sum total','-':'subtraction difference elapsed interval','*':'multiplication product times','/':'division quotient ratio','^':'exponent power','mod':'remainder modulo'}

def singular(w):
    w=w.lower()
    return w[:-3]+'y' if len(w)>4 and w.endswith('ies') else w[:-1] if len(w)>3 and w.endswith('s') and not w.endswith('ss') else w

def lexical(text,sem):return {singular(w) for w in words(text,sem.tokenize)}

def cardinal(tokens,start):
    """Returns a lexical quantity, not a learned proposition."""
    t=tokens[start];j=start
    if t.isdigit():
        if len(t)>7:return None
        return int(t),j+1,True
    if t in ('a','an') and (j+1>=len(tokens) or tokens[j+1] not in SCALES):return 1,j+1,False
    current=total=0;seen=False
    while j<len(tokens):
        parts=tokens[j].split('-')
        if all(w in ONES or w in TENS for w in parts):
            current+=sum(ONES[w] if w in ONES else TENS[w] for w in parts);seen=True
        elif len(parts)==1 and parts[0] in SCALES:
            scale=SCALES[parts[0]]
            if scale==100:current=max(1,current)*scale
            else:total+=max(1,current)*scale;current=0
            seen=True
        elif j==start and tokens[j] in ('a','an') and j+1<len(tokens) and tokens[j+1] in SCALES:current=1
        elif tokens[j]=='and' and seen and (total or current>=100) and j+1<len(tokens) and (tokens[j+1] in ONES or tokens[j+1] in TENS):pass
        else:break
        j+=1
    return (total+current,j,True) if seen and total+current<=1000000000 else None

def quantities(text,sem,articles=True):
    ts=sem.tokenize(text);out=[];j=0
    while j<len(ts):
        got=cardinal(ts,j)
        if got is None:j+=1;continue
        n,k,explicit=got;unit=ts[k] if k<len(ts) and ts[k].isalpha() and ts[k] not in STOP and ts[k] not in RELATORS and ts[k] not in ONES and ts[k] not in TENS and ts[k] not in SCALES else None
        if explicit or (articles and unit):out.append(dict(value=n,unit=singular(unit) if unit else None,span=' '.join(ts[j:k+(1 if unit else 0)]),start=j,end=k+(1 if unit else 0),explicit=explicit))
        j=max(j+1,k)
    return out

def ratios(text,sem):
    """Candidate dimensional comparisons, never certified facts or entailments.
    Pairs must occur within one bounded passage and have a relation-like connector.
    Metaphors, negations, and non-equivalences can still match: retain raw context.
    """
    ts=sem.tokenize(text);qs=quantities(text,sem);out=[]
    for a,b in itertools.combinations(qs,2):
        gap=ts[a['end']:b['start']]
        if not (a['unit'] and b['unit'] and a['unit']!=b['unit'] and a['value']>0 and b['value']>0 and (a['explicit'] or b['explicit']) and len(gap)<=18 and set(gap)&RELATORS):continue
        # An obvious local negation is not used as a positive candidate.
        if set(gap)&{'not','never','no','neither','cannot','.','!','?',';'}:continue
        out.append(dict(left=a,right=b,connector=' '.join(gap),text=text,verification='TEXT_COMPARISON_HYPOTHESIS'))
    return out

def passages(text,sem,limit=96,cap=1200):
    # Retain exact snippets of retrieved text (after display whitespace cleanup).
    # Split long paragraphs; bounded coverage over the whole retrieved snapshot.
    parts=re.split(r'(?<=[.!?;])\s+|\n+',text);out=[]
    for part in parts:
        part=clean(part)
        if not part:continue
        out.extend(snippets(part,sem.tokenize,limit))
        if len(out)>=cap:break
    return out[:cap]

def focus(q):
    parts=[x.strip() for x in re.split(r'[.!?;]+',q) if x.strip()]
    last=parts[-1] if parts else q
    # Prefer the last interrogative clause, but keep the complete input in the trace.
    hits=list(re.finditer(r'\b(?:how|what|which|when|where|why|who)\b',last,re.I))
    return last[hits[-1].start():] if hits else last

def query_candidates(q,sem):
    # Use the final interrogative clause, full text, and word subsets, without
    # a dictionary of specific domains. The encoder ranks proposals, not truth.
    f=focus(q);u=list(dict.fromkeys(words(f,sem.tokenize)));out=[]
    def add(s):
        s=' '.join(dict.fromkeys(s.split())).strip()
        if 0<len(s)<=180 and s not in out:out.append(s)
    add(' '.join(u));add(' '.join(u[-3:]));add(' '.join(u[:3]));
    for n in (2,3):
        for comb in itertools.combinations(u[:9],n):add(' '.join(comb))
    for p in proposals(q,sem.tokenize):add(p)
    return out[:96]

def choose_queries(q,sem,limit,extra=()):
    props=list(dict.fromkeys([*extra,*query_candidates(q,sem)]));ranks=sem.rank(focus(q),props);score=dict(ranks)
    if not props:return []
    chosen=[];seen=set();f=lexical(focus(q),sem)
    # Diversify query sizes and lexical coverage to avoid querying the same terms
    # repeatedly. No fabricated reliability is given to the neural investigator.
    for j in range(min(limit,len(props))):
        def utility(k):
            ws=lexical(props[k],sem);sim=score.get(k);sim=sim if sim is not None else -1.
            return (sim + .25*len((ws&f)-seen)/max(1,len(f)) + (.13 if 2<=len(ws)<=3 else 0),-k)
        options=[k for k in range(len(props)) if k not in chosen]
        k=max(options,key=utility);chosen.append(k);seen.update(lexical(props[k],sem))
    return [(props[k],score.get(k)) for k in chosen]

def investigate(q,sem,net,policy,mem,query_limit=10,doc_limit=8):
    ts=sem.tokenize(q);sources={};searches=[];docs=[];errors=[];relations=[];attempted=set();searched=set();proposals_log=[]
    scope=c.digest(['015j-unverified-document-retrieval',q]);f=focus(q);qwords=lexical(q,sem)
    def search_round(queries,host_offset=0):
        for j,(query,sc) in enumerate(queries):
            if len(searches)>=query_limit:break
            # Rotate providers and retain source provenance. Every query is
            # selected from text or from a discovered comparison, never a URL answer key.
            host=HOSTS[(len(searches)+host_offset)%len(HOSTS)]
            if (host,query) in searched:continue
            searched.add((host,query));event=dict(host=host,query=query,semantic_score=sc);searches.append(event)
            print('  [search]',host,query,flush=True)
            try:
                for e in net.search(host,query):sources.setdefault(e['host']+':'+str(e['pageid']),e)
            except Exception as exc:event['error']=str(exc)
    def get_round(budget):
        keys=[k for k in sources if k not in attempted];ranking=sem.rank(f,[sources[k]['title']+' '+sources[k]['snippet'] for k in keys]);keys=[keys[j] for j,_ in ranking][:48]
        def fetch(key):
            attempted.add(key);print('  [read]',sources[key]['title'],flush=True)
            try:
                d=net.fetch(sources[key]);ps=passages(d.pop('text'),sem);d['passages_scanned']=len(ps)
                # Retrieve relevant passages with lexical prefilter then native
                # semantic ranking. Scan ALL bounded passages for numeric evidence.
                rr=sorted(range(len(ps)),key=lambda j:(-len(lexical(ps[j],sem)&qwords),j))[:96]
                ranked=sem.rank(f,[ps[j] for j in rr]);d['passages']=[dict(text=ps[rr[j]],semantic_score=sc) for j,sc in ranked[:5]]
                local=[]
                for passage in ps:
                    for rel in ratios(passage,sem):
                        rel.update(source_url=d['source_url'],raw_sha256=d['raw_sha256'],title=d['title']);local.append(rel)
                # Rank all bounded evidence candidates, retain even unknown-unit
                # relations for a subsequent compositional search.
                local=sorted(local,key=lambda z:(-len(lexical(z['text'],sem)&qwords),z['text']))[:128]
                rr=sem.rank(f,[z['text'] for z in local]);chosen=[]
                for j,sc in rr[:24]:
                    rel=local[j];rel['semantic_score']=sc;chosen.append(rel);relations.append(rel)
                d['comparison_hypotheses']=chosen;docs.append(d)
                return None,'UNVERIFIED_TEXT'
            except Exception as exc:errors.append(dict(source=key,error=str(exc)));return None,'ACQUISITION_FAILED'
        return policy(keys,scope,mem,fetch,budget) if keys and budget else None
    # Reserve search and acquisition capacity for prerequisites exposed by the
    # first sources. No grading or expected answer is visible here.
    first=max(1,(query_limit+1)//2);initial=choose_queries(q,sem,first);proposals_log.extend(initial);search_round(initial);traces=[get_round(max(1,(doc_limit+1)//2))]
    # Derive a second round from actually observed quantities, plus titles of
    # acquired pages, then re-rank. Candidate comparisons remain uncertified.
    extras=[]
    for rel in relations:
        for u,v in [(rel['left']['unit'],rel['right']['unit']),(rel['right']['unit'],rel['left']['unit'])]:
            if u in qwords and v not in qwords:extras.append(u+' '+v)
    for d in docs:
        extras.extend(' '.join(words(d['title'],sem.tokenize)[:4])+' '+w for w in sorted(qwords)[:3])
    extras=[z.strip() for z in dict.fromkeys(extras) if z.strip()]
    second=[(z,s) for z,s in choose_queries(q,sem,query_limit*2,extras) if z not in {x[0] for x in initial}]
    # At least one discovered prerequisite query if there is one, with relevance
    # still determined by the native encoder; then other proposals fill budget.
    exr=sem.rank(f,extras);forced=[(extras[j],sc) for j,sc in exr[:max(1,query_limit//3)]]
    merged=list(dict.fromkeys([*forced,*second]));proposals_log.extend(merged);search_round(merged);traces.append(get_round(max(0,doc_limit-len(attempted))))
    # Deduplicate identical comparison statements, keeping alternative provenance.
    uniq={}
    for rel in relations:
        key=(rel['text'],rel['left']['span'],rel['right']['span'],rel['raw_sha256']);uniq.setdefault(key,rel)
    return dict(status='ABSTAIN',reason='No certified natural-language interpretation; retrieved texts are candidate evidence.',tokens=ts,lexical_anchor_absent=sorted(set(words(q,sem.tokenize))-set(sem.memory)),search_proposals=[dict(text=z,semantic_score=s) for z,s in proposals_log],searches=searches,candidates=list(sources.values()),documents=docs,comparison_hypotheses=list(uniq.values()),errors=errors,investigation=traces)

def candidate_calculations(q,sem,mem,nt,execute,limit=12):
    """Generate and rank alternative learned-procedure bindings. No hidden oracle."""
    literals=list(dict.fromkeys(v['value'] for v in quantities(q,sem,False) if v['explicit'] and v['value']<=1000000))[:5]
    if not literals:return dict(literals=[],candidates=[],status='NO_EXPLICIT_INTEGER_LITERALS')
    names=sorted({*nt.values(),*mem.keys()} & set(mem));jobs=[];labels=[]
    for name in names:
        arity=len(mem[name]['params'])
        if arity not in (1,2):continue
        symbols=sorted(k for k,v in nt.items() if v==name);desc=' '.join(OPLABEL.get(k,k) for k in symbols)
        bindings=itertools.permutations(literals,2) if arity==2 and len(literals)>1 else itertools.product(literals,repeat=arity)
        for args in bindings:
            if arity==2 and args[1]==0 and name in (nt.get('/'),nt.get('mod')):continue
            if name==nt.get('^') and args[1]>12:continue
            jobs.append((name,args));labels.append(name.replace('_',' ')+' '+desc+' '+ ' '.join(map(str,args))+' '+ ' '.join(symbols))
    ranks=sem.rank(q,labels);out=[];seen=set();order=[]
    # One best binding per arithmetic operation, then ranked remaining bindings.
    # Ensure operand-order ambiguity for subtraction is observable, not hidden.
    for j,sc in ranks:
        if jobs[j][0] not in seen:seen.add(jobs[j][0]);order.append((j,sc))
    order=sorted(order,key=lambda p:(jobs[p[0]][0] not in set(nt.values()),p[1] is None,-(p[1] or 0)))
    # Retain both orientations for binary learned operations on user quantities.
    chosen=order[:limit];chosen_ids={j for j,_ in chosen}
    for j,sc in list(chosen):
        name,args=jobs[j]
        if name==nt.get('-') and len(args)==2:
            for k,job in enumerate(jobs):
                if job==(name,args[::-1]) and k not in chosen_ids:chosen.append((k,dict(ranks).get(k)));chosen_ids.add(k)
    for j,score in chosen:
        name,args=jobs[j];event=dict(procedure=name,arguments=list(args),label=labels[j],semantic_score=score,source_sha256=mem[name].get('source_sha256'),status='UNVERIFIED_INTENT')
        try:event.update(execute(name,list(args)))
        except Exception as exc:event.update(answer=None,error=str(exc))
        out.append(event)
    return dict(literals=literals,considered=len(jobs),candidates=out,status='HYPOTHESES_ONLY',note='Execution verifies a calculation, not its relevance to the question.')

def compose_hypotheses(q,sem,calcs,relations,nt,execute,budget=24):
    """Generic 1- or 2-edge ratio composition over extracted quantities.
    Source assertions and context transfer are explicitly conditional. All
    products are evaluated through acquired integer procedures; Fraction only
    normalizes the rational representation (not a hidden answer oracle).
    """
    f=focus(q);qwords=lexical(q,sem);edges=[];seen=set()
    for rel in relations:
        for a,b in [(rel['left'],rel['right']),(rel['right'],rel['left'])]:
            k=(a['unit'],a['value'],b['unit'],b['value'],rel['raw_sha256'],rel['text'])
            if k in seen:continue
            seen.add(k);edges.append(dict(src=a['unit'],dst=b['unit'],a=a['value'],b=b['value'],evidence=rel))
    paths=[]
    for e in edges:
        if e['src'] not in qwords:continue
        paths.append([e])
        for v in edges:
            if e['dst']==v['src'] and e['evidence']['raw_sha256']!=v['evidence']['raw_sha256'] and v['dst'] in qwords:paths.append([e,v])
    # Rank by the original semantic encoder over evidence and generic operation
    # descriptions. Preserve path alternatives instead of treating rank as proof.
    paths=sorted(paths,key=lambda p:(-sum(len(lexical(e['evidence']['text'],sem)&qwords) for e in p),len(p)))[:128]
    labels=[' '.join(e['evidence']['text'][:250] for e in p) for p in paths];ranked=sem.rank(f,labels)
    ranked=sorted(ranked,key=lambda z:(z[1] is None,-(z[1] or 0),len(paths[z[0]])))
    useful=[a for a in calcs.get('candidates',[]) if type(a.get('answer')) is int and a['answer']>0 and a['procedure'] in set(nt.values())]
    # Diversity across learned arithmetic primitives. No test-specific formula.
    useful.sort(key=lambda a:(a['semantic_score'] is None,-(a['semantic_score'] or 0)))
    # Ensure candidate differences are explored as one of the arithmetic alternatives.
    # This is generic composition, not a decision that any question asks for a difference.
    plans=[];firsts=[j for j,_ in ranked if len(paths[j])==1][:5];seconds=[j for j,_ in ranked if len(paths[j])==2][:4]
    ordered=list(dict.fromkeys([*firsts,*seconds,*[j for j,_ in ranked]]));scores=dict(ranked)
    jobs=[]
    for j in ordered[:9]:
        for a in useful[:8]:jobs.append((j,a))
    # Rank candidate programs with the same encoder; reserve a slot for each
    # distinct path and each operation before optional alternatives.
    job_labels=[a['label']+' '+labels[j] for j,a in jobs];jr=sem.rank(f,job_labels);js=dict(jr)
    keep=[];seenp=set();seeno=set()
    for k,_ in jr:
        j,a=jobs[k]
        if j not in seenp or a['procedure'] not in seeno:keep.append(k);seenp.add(j);seeno.add(a['procedure'])
    keep=list(dict.fromkeys([*keep,*[k for k,_ in jr]]))[:budget]
    products={}
    def mult(a,b):
        if max(a,b)>1000000:raise ValueError('bounded integer operands exceeded')
        key=tuple(sorted((a,b)))
        if key not in products:
            name=nt.get('*');CHECK(name,'multiplication not in learned notation');products[key]=execute(name,list(key))
        v=products[key]['answer'];CHECK(type(v) is int,'learned product unresolved');return v
    for k in keep:
        j,a=jobs[k];path=paths[j];p=dict(status='CONDITIONAL_ONLY',base=a,source_comparisons=path,semantic_score=js.get(k),assumptions=['The chosen arithmetic operation expresses the question intent.','The quoted quantities are a proportional comparison, rather than a literal claim about the world.','The initial number is expressed in the first source unit.'])
        if len(path)>1:p['assumptions'].append('The intermediate unit has the same meaning in both independently acquired texts; contextual frames have not been verified.')
        try:
            n,d=a['answer'],1
            for e in path:
                n=mult(n,e['b']);d=mult(d,e['a']);z=Fraction(n,d);n,d=z.numerator,z.denominator
            p.update(numerator=n,denominator=d,unit=path[-1]['dst'],value=str(Fraction(n,d)),decimal=n/d)
        except Exception as exc:p.update(status='UNRESOLVED_COMPUTATION',error=str(exc))
        plans.append(p)
    plans.sort(key=lambda p:(p['status']!='CONDITIONAL_ONLY',p['semantic_score'] is None,-(p['semantic_score'] or 0)))
    return dict(status='CONDITIONAL_HYPOTHESES' if plans else 'NO_COMPOSITION_FOUND',paths_considered=len(paths),plans_considered=len(jobs),candidates=plans,learned_products=[dict(arguments=list(k),result=v) for k,v in products.items()],note='No neural semantic verifier has certified the analogy or the intended unit frame.')

def test():
    class S:
        memory={}
        def tokenize(self,t):return re.findall(r"[^\W_]+(?:[-'][^\W_]+)*|[^\w\s]",t.lower())
        def rank(self,q,t):return [(j,0.) for j in range(len(t))]
    class N:
        def search(self,h,q):return [dict(host=h,pageid=7,title='Example',snippet='Unverified.',query=q,search_sha256='fixture')]
        def fetch(self,e):return dict(e,revision=1,source_url='fixture:'+e['host'],raw_sha256=e['host'],text='Three crates equal twelve bottles. A bottle contains two cups.')
    s=S();n=N();observed=[]
    def p(keys,scope,mem,fetch,budget):
        for k in keys[:budget]:observed.append(fetch(k))
        return {'fixture':True}
    q='Compare 8 and 2 crates.';r=investigate(q,s,n,p,None,6,4)
    checks=[bool(r['searches']),all(x['query'] for x in r['searches']),len(r['documents'])==2,all(v[0] is None for v in observed),r['status']=='ABSTAIN',not proposals('123 456 ?',s.tokenize),all(len(s.tokenize(x))<=5 for x in snippets(' '.join(['word']*25),s.tokenize,5)),set(x['host'] for x in r['searches'])==set(HOSTS),len(r['comparison_hypotheses'])>=2]
    fake={'sub':{'params':['x','y'],'source_sha256':'fixture'},'mul':{'params':['x','y'],'source_sha256':'fixture'}};calls=[];nt={'-':'sub','*':'mul'}
    def execute(name,args):calls.append((name,args));return {'answer':max(0,args[0]-args[1]) if name=='sub' else args[0]*args[1]}
    math_result=candidate_calculations(q,s,fake,nt,execute,5)
    checks.extend([math_result['considered']==4,len(calls)>=3,all(set(args)<={2,8} for _,args in calls),all(v['status']=='UNVERIFIED_INTENT' for v in math_result['candidates']),candidate_calculations('A quiet forest.',s,fake,nt,execute)['candidates']==[]])
    checks.extend([cardinal(['a','thousand'],0)==(1000,2,True),cardinal(['twenty-one'],0)==(21,1,True),not ratios('Three crates are not twelve bottles.',s),len(ratios('Three crates equal twelve bottles.',s))==1,not ratios('One crate fell. Twelve bottles broke.',s)])
    # Separate unrelated conversion fixture: no exam content in tests.
    cp=compose_hypotheses(q,s,math_result,r['comparison_hypotheses'],nt,execute,24)
    checks.extend([bool(cp['candidates']),any(x.get('unit')=='bottle' and x.get('value')=='24' for x in cp['candidates']),all(x['status'] in ('CONDITIONAL_ONLY','UNRESOLVED_COMPUTATION') for x in cp['candidates']),all(x.get('source_comparisons') for x in cp['candidates']),len(r['searches'])<=6,len(r['documents'])<=4])
    CHECK(all(checks),'fixture self-test failed '+str([j+1 for j,v in enumerate(checks) if not v]));print('SELF-TEST',len(checks),'PASS');return len(checks)

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--run',type=Path,default=Path('runs/NEXUS-015J-FIRST-CONTACT'));p.add_argument('--previous',type=Path,default=Path('runs/NEXUS-015IR2-PERSISTENT-INVESTIGATION'));p.add_argument('--global-run',type=Path,default=Path('runs/NEXUS-015IR3-GLOBAL-INVESTIGATION'));p.add_argument('--checkpoints',type=Path,default=Path('runs'));p.add_argument('--r2-report',type=Path);p.add_argument('--device',choices=('cpu','cuda','auto'),default='cpu');p.add_argument('--threads',type=int,default=4);p.add_argument('--eval-batch',type=int,default=12);p.add_argument('--steps',type=int,default=4000000);p.add_argument('--seconds-per-item',type=float,default=15);p.add_argument('--query-limit',type=int,default=12);p.add_argument('--doc-limit',type=int,default=8);p.add_argument('--self-test',action='store_true');a=p.parse_args();n=test()
    if a.self_test:return
    CHECK(2<=a.query_limit<=16 and 2<=a.doc_limit<=12,'invalid web budget');a.run.mkdir(parents=True,exist_ok=False);r=dict(stage='NEXUS-015J',status='ERROR',self_tests=n,weight_updates=0,new_parameters=0,turns=[]);net=Network(a.run/'documents',a.query_limit+a.doc_limit);t=time.monotonic()
    try:
        x=ir3.ready(a,r);sr=c.read(a.global_run/'summary.json');CHECK(sr['status']=='SYSTEM_GLOBAL_INVESTIGATION_PASS' and sr['protected_unchanged'] and all(sr['gates'].values()),'IR3 not validated');journal=a.global_run/'epistemic_memory.jsonl';CHECK(journal.is_file() and c.sha(journal)==sr['snapshot_reuse']['journal_sha256'],'missing or changed global journal');r['protected_before'].update({str(journal):c.sha(journal),str(a.global_run/'summary.json'):c.sha(a.global_run/'summary.json')});mem=ir3.EvidenceMemory.restore(x.mod,journal);sem=Semantic(a,x,r);pubs,choose,post=ir3.policies(a,x)
        def policy(keys,scope,mem,fetch,budget):return ir3.adaptive(keys,scope,mem,pubs,choose,post,fetch,budget,exhaustive=True)
        print('TRIL first contact / English. Free text triggers public document search; derived words sent to Wikimedia. Conditional hypotheses are not verified answers. quit to exit.',flush=True)
        for turn in range(100):
            try:q=input('You > ').strip()
            except (EOFError,KeyboardInterrupt):break
            if q.lower() in ('quit','exit'):break
            if not q:continue
            try:
                CHECK(len(q)<=2000,'input too long');net.budget=net.calls+a.query_limit+a.doc_limit
                if q.startswith('graph '):out=ir3.graph_command(q[6:],x,a)
                elif q.startswith('english '):out=ir3.english_command(q[8:],x,a)
                else:
                    out=ir3.command(q,x.mem,x.nt,x.select,a.steps,a.seconds_per_item)
                    if out['status'] in ('CLARIFY','UNKNOWN'):
                        prior=out;out=investigate(q,sem,net,policy,mem,a.query_limit,a.doc_limit);out['initial_interface_result']=prior
                        execute=lambda name,args:ir3.i.call(name,args,x.mem,x.select,min(a.steps,1000000),min(a.seconds_per_item,4))
                        out['calculation_hypotheses']=candidate_calculations(q,sem,x.mem,x.nt,execute)
                        out['composed_hypotheses']=compose_hypotheses(q,sem,out['calculation_hypotheses'],out['comparison_hypotheses'],x.nt,execute)
                        out['answer']=None # no semantic entailment certificate available
                        successful=[p for p in out['composed_hypotheses']['candidates'] if p['status']=='CONDITIONAL_ONLY']
                        if successful:
                            out['status']='CONDITIONAL_ANSWER_CANDIDATES';out['reason']='Retrieved comparisons and learned arithmetic yield conditional results. Their applicability to the original question is unverified.'
                        elif out['documents'] or out['calculation_hypotheses']['candidates']:out['status']='HYPOTHESES'
            except Exception as exc:out=dict(status='ABSTAIN',reason=str(exc),traceback=traceback.format_exc())
            r['turns'].append(dict(input=q,output=out));display=out
            if 'calculation_hypotheses' in out:
                display=dict(status=out['status'],reason=out['reason'],answer=out['answer'],searches=out['searches'],sources=[dict(title=d['title'],url=d['source_url'],passages=d['passages'][:1]) for d in out['documents']],calculation_hypotheses=out['calculation_hypotheses']['candidates'],composed_hypotheses=[dict(value=p.get('value'),unit=p.get('unit'),status=p['status'],base=p['base']['label'],evidence=[dict(text=e['evidence']['text'],source=e['evidence']['source_url']) for e in p['source_comparisons']],semantic_score=p.get('semantic_score')) for p in out['composed_hypotheses']['candidates'][:8]],full_trace='human_session.json')
            print('TRIL > '+json.dumps(display,ensure_ascii=False),flush=True);c.write(a.run/'human_session.json',r['turns']);mem.save(a.run/'epistemic_memory.jsonl')
        r['status']='HUMAN_SESSION_COMPLETE'
    except Exception as exc:r.update(error=str(exc),traceback=traceback.format_exc());print(r['traceback'],flush=True)
    finally:
        r['network']=net.trace;r['seconds']=time.monotonic()-t
        if 'protected_before' in r:
            r['protected_after']={q:c.sha(q) if Path(q).is_file() else None for q in r['protected_before']};r['protected_unchanged']=r['protected_after']==r['protected_before'];
            if not r['protected_unchanged']:r['status']='INTEGRITY_FAILURE'
        c.write(a.run/'summary.json',r);out=a.run.parent/(a.run.name+'_report_'+str(time.time_ns())+'.zip')
        with zipfile.ZipFile(out,'x',zipfile.ZIP_DEFLATED) as z:
            for path in a.run.rglob('*'):
                if path.is_file():z.write(path,path.relative_to(a.run))
            z.write(Path(__file__),'source/'+Path(__file__).name)
        print(r['status'],'REPORT',out,flush=True)
    if r['status']!='HUMAN_SESSION_COMPLETE':raise SystemExit(1)
if __name__=='__main__':main()
