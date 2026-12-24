"""NEXUS-027R2 -- Autonomous Epistemic Linguistic Acquisition.
Uses validated 027 journal and full post-math IR3. No new learned weights.
Separate discovery, source statements, native consequences, and certification.
"""
import argparse, gzip, html, io, json, os, re, ssl, time, traceback, zipfile
from pathlib import Path
from types import SimpleNamespace
from html.parser import HTMLParser
from urllib.parse import quote, urlencode
import nexus027 as b
import nexus015j as j
import nexus015i as formal
ir=b.ir
NAME='NEXUS-027R2-EPISTEMIC-LINGUISTIC'
ROOT=Path(__file__).resolve().parent
PARENT=Path('runs/NEXUS-027-COGNITIVE-TRANSLATOR/1797450315155314800')
HASHES={'summary.json':'ce81a32733a28bcef9fb0a4f1b34b76a32f5205052ce0628c8f2c5d32dde47e2',
'language_memory_final.jsonl':'bb53cc4e8d31f480e4c0157a265acc6b906c152a5095b9a35bfb35a8babb3a57'}
# Exam labels never enter learner.
EXAM=[('square','square'),('double','double'),('predecessor','pred'),('integer square root','sqrt'),('integer binary logarithm','log2'),('integer half','div2')]
PROVIDERS=('dictionary','datamuse','wiktionary','wikipedia','stackexchange')
HOSTS={'datamuse':'api.datamuse.com','dictionary':'api.dictionaryapi.dev','wiktionary':'en.wiktionary.org','wikipedia':'en.wikipedia.org','stackexchange':'api.stackexchange.com'}
# Dictionary API can reproduce Wiktionary material: never count them as independently authored.
FAMILIES={'datamuse':'aggregated-dictionary-origin-unverified','dictionary':'wiktionary-derived-or-unknown','wiktionary':'wiktionary-derived-or-unknown','wikipedia':'wikipedia','stackexchange':'stackexchange'}
class Plain(HTMLParser):
    def __init__(self):super().__init__(convert_charrefs=True);self.out=[]
    def handle_data(self,d):self.out.append(d)
    def handle_starttag(self,t,a):
        if t in ('p','li','br','div','h1','h2','h3','tr'):self.out.append('\n')
    def handle_endtag(self,t):
        if t in ('p','li','div','tr'):self.out.append('\n')
def plain(s):
    p=Plain();p.feed(s);return ''.join(p.out)

def compressed_json(acq,path):
    # StackExchange can send gzip regardless of requested encoding. Reuse 013A
    # public DNS/TLS transport; retain both wire and decoded hashes if compressed.
    conn=acq.PublicHTTPS(acq.HOST,443,timeout=10,context=ssl.create_default_context())
    start=time.monotonic()
    try:
        conn.request('GET',path,headers={'User-Agent':'TRIL-Nexus/027R2 public read-only research','Accept':'application/json','Accept-Encoding':'gzip, identity','Connection':'close'})
        with conn.getresponse() as r:
            if r.status!=200:raise RuntimeError('HTTP '+str(r.status)+'; redirects not followed')
            if 'application/json' not in r.getheader('Content-Type','').lower():raise RuntimeError('non-JSON API response')
            chunks=[];size=0
            while True:
                if time.monotonic()-start>35:raise TimeoutError('download deadline')
                part=r.read1(65536)
                if not part:break
                size+=len(part)
                if size>acq.LIMIT:raise RuntimeError('wire response exceeds limit')
                chunks.append(part)
            wire=b''.join(chunks);enc=r.getheader('Content-Encoding','identity').lower()
            if enc=='gzip':
                with gzip.GzipFile(fileobj=io.BytesIO(wire)) as gz:raw=gz.read(acq.LIMIT+1)
            elif enc=='identity':raw=wire
            else:raise RuntimeError('unsupported API compression')
            if len(raw)>acq.LIMIT:raise RuntimeError('decoded response exceeds limit')
            return raw,dict(url='https://'+acq.HOST+path,mode='013A_public_TLS_bounded_JSON',fetched_at=acq.now(),wire_sha256=j.sha_bytes(wire),sha256=j.sha_bytes(raw),encoding=enc)
    finally:conn.close()

class Network:
    """Original 013A transport, per-provider circuit breaker, bounded raw JSON.
    No browser scraping, redirects, downloaded execution, private endpoints or keys."""
    def __init__(self,root,limit,interval=2.0):
        self.root=root;root.mkdir(parents=True,exist_ok=True)
        self.limit=limit;self.interval=interval;self.calls=0;self.blocked={};self.last={};self.cache={};self.trace=[]
    def available(self,p):return p not in self.blocked and self.calls<self.limit
    def request(self,p,path):
        import nexus013a as acq
        key=(p,path)
        if key in self.cache:return self.cache[key]
        if not self.available(p):raise RuntimeError('PROVIDER_UNAVAILABLE:'+p)
        host=HOSTS[p];delay=self.interval-(time.monotonic()-self.last.get(p,-1e9))
        if delay>0:time.sleep(delay)
        self.last[p]=time.monotonic();self.calls+=1
        e=dict(provider=p,host=host,path=path,status='ERROR');self.trace.append(e)
        oldhost=acq.HOST;oldcat=acq.CATALOG.copy()
        try:
            acq.HOST=host;acq.CATALOG['027r2']=(path,host,'json')
            raw,meta=compressed_json(acq,path) if p=='stackexchange' else acq.fetch('027r2');digest=j.sha_bytes(raw);(self.root/(digest+'.json')).write_bytes(raw)
            data=json.loads(raw)
            if isinstance(data,dict) and (data.get('error') or data.get('error_id')):raise RuntimeError(str(data.get('error') or data.get('error_message')))
            if isinstance(data,dict) and data.get('backoff'):
                self.blocked[p]='PROVIDER_BACKOFF_REQUESTED'
            e.update(status='OK',raw_sha256=digest,meta=meta)
            self.cache[key]=(data,digest);return data,digest
        except Exception as exc:
            e['error']=str(exc)
            s=str(exc).lower()
            if any(w in s for w in ('429','rate limit','ratelimit','quota','backoff','403')):
                self.blocked[p]=str(exc)
            raise
        finally:acq.HOST=oldhost;acq.CATALOG.clear();acq.CATALOG.update(oldcat)
    def wiki(self,p,params):
        return self.request(p,'/w/api.php?'+urlencode(dict(params,format='json',formatversion=2)))
    def search(self,p,q,term):
        if p=='datamuse':return [dict(provider=p,id=term,title=term,snippet='',query=q)]
        if p=='dictionary':
            # Direct headword resource; indexed term, not inferred procedure.
            return [dict(provider=p,id=term,title=term,snippet='',query=q)]
        if p=='stackexchange':
            d,h=self.request(p,'/2.3/search/advanced?'+urlencode(dict(site='math',q=q,sort='relevance',pagesize=5,filter='withbody')))
            return [dict(provider=p,id=str(t['question_id']),title=html.unescape(t['title']),snippet=plain(t.get('body',''))[:300],query=q,search_sha256=h,question=t) for t in d.get('items',[]) if t.get('question_id')]
        d,h=self.wiki(p,dict(action='query',list='search',srsearch=q,srlimit=5,srnamespace=0))
        return [dict(provider=p,id=str(t['pageid']),title=t['title'],snippet=j.clean(t.get('snippet','')),query=q,search_sha256=h) for t in d.get('query',{}).get('search',[]) if t.get('pageid')]
    def fetch(self,e):
        p=e['provider'];ident=e['id']
        if p=='datamuse':
            path='/words?'+urlencode(dict(sp=ident,md='d',max=5))
            raw,h=self.request(p,path);definitions=[]
            for item in raw:
                if b.normalize(item.get('word',''))!=b.normalize(ident) or b.normalize(item.get('defHeadword',ident))!=b.normalize(ident):continue
                for d in item.get('defs',[]):
                    k,sep,text=d.partition('\t')
                    if sep and text:definitions.append(dict(headword=item['word'],pos=k,text=text))
            return dict(e,source_url='https://'+HOSTS[p]+path,raw_sha256=h,text='',definitions=definitions)
        if p=='dictionary':
            raw,h=self.request(p,'/api/v2/entries/en/'+quote(ident,safe=''))
            if not isinstance(raw,list):raise RuntimeError('no dictionary entry')
            definitions=[];texts=[];urls=[]
            for item in raw:
                if b.normalize(item.get('word',''))!=b.normalize(ident):continue
                urls.extend(u for u in item.get('sourceUrls',[]) if isinstance(u,str) and u.startswith('https://'))
                for sense in item.get('meanings',[]):
                    for z in sense.get('definitions',[]):
                        if isinstance(z.get('definition'),str):
                            definitions.append(dict(headword=item['word'],pos=sense.get('partOfSpeech'),text=z['definition']))
                        if isinstance(z.get('example'),str):texts.append(z['example'])
            return dict(e,source_url=urls[0] if urls else 'https://'+HOSTS[p]+'/api/v2/entries/en/'+quote(ident,safe=''),
                        source_urls=urls,raw_sha256=h,text='\n'.join(texts),definitions=definitions)
        if p=='stackexchange':
            q=e['question'];data,h=self.request(p,'/2.3/questions/'+ident+'/answers?'+urlencode(dict(site='math',sort='votes',order='desc',pagesize=3,filter='withbody')))
            # Question is hypothetical/unverified context. Only actual answers are
            # candidates, and their assertions remain explicitly attributed.
            return dict({k:v for k,v in e.items() if k!='question'},source_url=q.get('link','https://math.stackexchange.com/questions/'+ident),
                        raw_sha256=h,text='\n'.join(plain(a.get('body','')) for a in data.get('items',[])),definitions=[],
                        answer_ids=[a.get('answer_id') for a in data.get('items',[])])
        params=dict(action='query',pageids=ident,prop='revisions|info',rvprop='ids|content',rvslots='main',inprop='url')
        if p=='wikipedia':params.update(prop='revisions|info|extracts',explaintext=1,exlimit=1)
        d,h=self.wiki(p,params);page=d['query']['pages'][0];rev=page['revisions'][0];rawtext=rev['slots']['main']['content']
        definitions=[]
        if p=='wiktionary':
            # English section, verb/noun senses only, not examples, translations
            # or other languages. Retain the actual definition, not an operation.
            english=re.search(r'(?ms)^==English==\s*(.*?)(?=^==[^=\n]+==\s*$|\Z)',rawtext)
            pos=None
            for line in (english[1].splitlines() if english else []):
                hdr=re.fullmatch(r'={3,5}([^=]+)={3,5}',line.strip())
                if hdr:pos=hdr[1].strip().lower()
                if pos in ('noun','verb','adjective','adverb') and re.match(r'^#+\s',line):
                    s=re.sub(r'\{\{(?:lb|label|context)\|en\|[^{}]*\}\}', '', line.lstrip('# ')).strip()
                    s=re.sub(r'\[\[(?:[^]|]*\|)?([^]|]*)\]\]',r'\1',s).replace("'''",'').replace("''",'')
                    if s and '{{' not in s:definitions.append(dict(headword=page['title'],pos=pos,text=s))
        return dict(e,source_url='https://'+HOSTS[p]+'/w/index.php?oldid='+str(rev['revid']),
                    revision=rev['revid'],raw_sha256=h,text=(page.get('extract') or rawtext)[:180000],definitions=definitions)

def canon(s):
    # Lexical normalization only: articles, punctuation and infinitive marker.
    # Preserve negation, qualifiers, numbers/quantifiers, all relational words.
    s=s.lower().strip()
    if re.search(r'\b(?:not|never|unless|except|without|if|may|might|could|would)\b',s):return None
    s=re.sub(r'^to\s+','',s);s=re.sub(r'[()\[\].,]',' ',s)
    tokens=[w for w in s.split() if w not in ('a','an','the')]
    # Bare scalar role in position immediately after a verb can be implicit in
    # a dictionary gloss. Keep every other word, including 'itself'/'by'.
    if len(tokens)>2 and tokens[1] in ('number','value'):tokens.pop(1)
    return tuple(str(j.ONES[w]) if w in j.ONES else w for w in tokens)
def inflected_base(word):
    # General English orthographic alternatives; never maps a word to an op.
    forms={word}
    if word.endswith('ing') and len(word)>4:
        root=word[:-3];forms.update((root,root+'e'))
        if root[-1:]==root[-2:-1]:forms.add(root[:-1])
    if word.endswith('s') and len(word)>3:forms.add(word[:-1])
    return forms

def native_anchor(lex,definition):
    needle=canon(definition)
    if not needle:return []
    # Exact canonical identity with existing acquired linguistic memory, never
    # a fabricated dictionary of operation verbs. A source alias is conditional.
    forms={(w,)+needle[1:] for w in inflected_base(needle[0])}
    return sorted({row.typed[0][1] for row in lex.j.active() if row.typed[0][0]=='verified' and canon(row.graph[0][1]) in forms})

def numeric(t):
    ts=t.lower().replace('-',' ').split()
    if not ts:return None
    if len(ts)==2 and not (ts[0] in j.TENS and j.ONES.get(ts[1],0) in range(1,10)):return None
    v=j.cardinal(ts,0)
    return v[0] if v and v[1]==len(ts) and v[2] else None
def example_evidence(term,doc):
    """Generic term-bound equations and examples, across clauses not arbitrary
    regex substring claims. Explicit scope; no operation-specific grammar."""
    termpat=r'\s+'.join(re.escape(w) for w in term.split())
    word=r'(?:'+'|'.join(sorted(j.ONES.keys()|j.TENS.keys(),key=len,reverse=True))+r')'
    number=r'(?:[0-9]{1,6}|'+word+r'(?:[- ]'+word+r')?)'
    pat=re.compile(r'(?:(?:the\s+)?'+termpat+r'(?:\s*\(\s*(?P<p>'+number+r')\s*\)|(?:\s+of)?\s+(?P<n>'+number+r'))\s*(?:=|is|equals)\s*(?P<y>'+number+r'))',re.I)
    out=[]
    # Only declarative complete clauses; an embedded decimal never forms one.
    for m in re.finditer(r'[^\n!?;]+(?:[!?;]|$|(?=\n))',doc['text']):
        if m.group().rstrip().endswith(('?','!')):continue
        for c in re.finditer(r'(?:^|(?<=\.\s)|(?<=;\s)|(?<=:\s))[^;]+?(?=\.\s|$)',m.group()):
            raw=c.group().strip().rstrip(';')
            if re.search(r'\b(?:not|never|if|suppose|assume|might|would|could|unless|incorrect|wrong)\b',raw,re.I):continue
            for part in re.split(r',\s+and\s+|,\s+for example[:,]?\s+',raw,flags=re.I):
                t=re.sub(r'^(?:for example|for instance)[:,]?\s+','',part,flags=re.I).strip().rstrip('.')
                k=pat.fullmatch(t)
                if not k:continue
                v=numeric(k['p'] or k['n']);y=numeric(k['y'])
                if v is not None and y is not None and 0<=v<=64 and y<1000000:
                    out.append(dict(input=v,output=y,span=part,source_url=doc['source_url'],raw_sha256=doc['raw_sha256'],provider=doc['provider'],kind='explicit_example'))
    return out

def formulas(term,doc,x,a):
    """Source-bound symbolic RHS evaluated by original parser and native VM.
    Source must explicitly name the function and one variable. No semantic
    rule for a named operation or hardcoded arithmetic implementations."""
    t=r'\s+'.join(re.escape(w) for w in term.split())
    allowed=''.join(re.escape(s) for s in x.nt if len(s)==1)
    # Strictly bounded grammar of source equations; no downloading/executing code.
    p=re.compile(r'(?i)^(?:the\s+)?'+t+r'\s*(?:\(\s*([a-z])\s*\)|\s+of\s+([a-z]))\s*(?:=|is)\s*([a-z0-9\s()'+allowed+r']{1,60})$')
    findings=[]
    for line in re.split(r'\n|(?<=\.)\s+',doc['text']):
        raw=line.strip().rstrip('.')
        normalized=raw.replace('×','*').replace('·','*').replace('−','-').replace('²','^2').replace('³','^3')
        m=p.fullmatch(normalized)
        if not m:continue
        var=(m[1] or m[2]).lower();rhs=m[3].lower()
        # Variables other than input or constants cannot be silently bound.
        if set(re.findall(r'[a-z]+',rhs))-{var,'mod'}:continue
        if not re.search(r'\b'+re.escape(var)+r'\b',rhs):continue
        if any(len(z)>2 for z in re.findall(r'\d+',rhs)):continue
        # Avoid costly source-supplied expression trees in bounded native VM.
        if len(re.findall(r'[+*^/\-]',rhs))>3:continue
        if '^' in rhs and not re.fullmatch(r'[a-z]\s*\^\s*[0-4]',rhs):continue
        try:
            ast=ir.g.Parser(rhs,{},x.nt).parse()
            if not ast:continue
        except ir.g.Blocked:continue
        # Source formula supplies a representation, VM produces observations on
        # independently selected public input values. This is one source, not
        # multiple independent attestations.
        rows=[]
        for v in (2,3,5,7,9):
            try:
                concrete=re.sub(r'\b'+re.escape(var)+r'\b',str(v),rhs)
                q=ir.g.Parser(concrete,{},x.nt).parse()
                y,_=ir.g.VM(x.mem,x.select,a.steps,a.seconds_per_item).run(q)
                if type(y) is int and 0<=y<1000000:rows.append(dict(input=v,output=y,span=raw,source_url=doc['source_url'],raw_sha256=doc['raw_sha256'],provider=doc['provider'],kind='source_formula'))
            except ir.g.Blocked:pass
        findings.extend(rows)
    return findings

def linked_definitions(term,doc):
    if doc['provider'] not in ('wikipedia','stackexchange'):return []
    out=[];t=re.escape(term)
    for raw in re.split(r'(?<=\.)\s+|\n+',doc['text'])[:2500]:
        if re.search(r'\b(?:not|never|unless|except|if|suppose|might|would|could)\b',raw,re.I) or raw.rstrip().endswith('?'):continue
        sentence=raw.strip().rstrip('.')
        # General encyclopedic definitions: return attributed text; not a new
        # operation unless it coincides with validated language memory.
        m=re.fullmatch(r'(?i)(?:an? |the )?'+t+r'(?:\s*\([^)]{1,160}\))?\s+(?:is|are|means)\s+(.{2,300})',sentence)
        if m:out.append(dict(headword=term,pos='unspecified',text=m[1],span=raw))
        # Named operation in declarative prose, e.g. "doing X is called Y".
        for fragment in sentence.split(','):
            m=re.fullmatch(r'(?i)\s*([a-z0-9 ()-]{2,100})\s+is called\s+([a-z -]{2,60})',fragment)
            if m and term in inflected_base(b.normalize(m[2])):
                out.append(dict(headword=term,pos='unspecified',text=m[1].strip(),span=raw))
    return out[:32]

def assess(x,a,lex,term,docs,prior=None):
    """Distinguish source attestations from counterfactual predictions.
    015E selects informative observations; all known observations must agree.
    Alias transfer is bounded by direct identity with a 027 learned wording."""
    obs=[];defs=[];anchors=[]
    for d in docs:
        obs.extend(example_evidence(term,d));obs.extend(formulas(term,d,x,a))
        for item in [*d.get('definitions',[]),*linked_definitions(term,d)]:
            if b.normalize(item['headword'])!=b.normalize(term):continue
            val=dict(item,provider=d['provider'],source_url=d['source_url'],raw_sha256=d['raw_sha256'])
            defs.append(val)
            for op in native_anchor(lex,item['text']):
                anchors.append(dict(val,program=op,kind='exact_027_definition'))
    # Deduplicate evidence, NOT count copied observations as independent sources.
    obs=list({ir.c.digest(z):z for z in obs}.values())
    names=sorted(k for k,v in x.mem.items() if len(v['params'])==1)
    pairs={}
    for z in obs:pairs.setdefault(z['input'],set()).add(z['output'])
    r=dict(term=term,prior=prior,definitions=defs,anchors=anchors,observations=obs,
           program=None,status='UNRESOLVED',counterfactuals=[],study=None)
    if any(len(v)>1 for v in pairs.values()):
        return dict(r,reason='CONTRADICTORY_OBSERVATIONS')
    anchor_ops={z['program'] for z in anchors}
    if len(anchor_ops)>1:return dict(r,reason='AMBIGUOUS_SOURCE_DEFINITIONS')
    actual={v:next(iter(y)) for v,y in pairs.items()}
    ps=[];tabs=[]
    for v in sorted(actual)[:64]:
        ps.append(SimpleNamespace(id='source-'+str(v),query=v,nodes=range(1000000)))
        tab={(n,v):b.execute(x,(n,),v,a) for n in names};tabs.append(tab)
        r['counterfactuals'].append(dict(input=v,observed=actual[v],predictions={n:tab[n,v] for n in names},
            consistent=[n for n in names if tab[n,v]==actual[v]],contradicted=[n for n in names if tab[n,v] is not None and tab[n,v]!=actual[v]]))
    candidate=None
    if len(ps)>=2:
        entry,trace=b.school.study({(n,):() for n in names},ps,tabs,lambda k:actual[ps[k].query],min(a.study_budget,len(ps)))
        r['study']=trace
        candidate=entry.get('program') if entry['status']=='VERIFIED' else None
        if candidate and any(t[candidate,p.query]!=actual[p.query] for p,t in zip(ps,tabs)):candidate=None
    if candidate and anchor_ops and candidate not in anchor_ops:return dict(r,reason='DEFINITION_EXAMPLE_CONTRADICTION')
    if candidate:
        r.update(program=candidate,status='ACQUIRED_CONSEQUENCES',reason='UNIQUE_NATIVE_PROGRAM_CONSISTENT_WITH_SOURCE',evidence_families=sorted({FAMILIES[z['provider']] for z in obs}))
    elif len(anchor_ops)==1:
        candidate=next(iter(anchor_ops))
        if any(t[candidate,p.query]!=actual[p.query] for p,t in zip(ps,tabs)):return dict(r,reason='DEFINITION_EXAMPLE_CONTRADICTION')
        # A dictionary naming an already verified meaning is evidence of lexical
        # equivalence; NOT an independent test of native mathematical concepts.
        r.update(program=candidate,status='ACQUIRED_ATTESTED_ALIAS',reason='SOURCE_HEADWORD_DEFINITION_MATCHES_VERIFIED_027_WORDING',
            evidence_families=sorted({FAMILIES[z['provider']] for z in anchors}))
    elif defs:r.update(status='SOURCED_DEFINITIONS',reason='NO_NATIVE_GROUNDING_YET')
    else:r['reason']='NO_SUFFICIENT_BOUND_EVIDENCE'
    if r['program'] and prior and prior.get('procedure')!=r['program']:
        r['prior_changed']=True
        r['prior_contradicted_by_observations']=any(prior.get('procedure') in z['contradicted'] for z in r['counterfactuals'])
    return r

class FormalDiscovery:
    """Actual 015I autonomous formal catalogue, discovery once; formal identifiers
    are hypotheses, never automatically equivalent to natural-language terms."""
    def __init__(self,a):
        self.a=a;self.attempted=False;self.docs=[];self.info={}
    def discover(self):
        if self.attempted:return
        self.attempted=True
        if self.a.no_formal:self.info={'status':'DISABLED'};return
        root=self.a.run/'formal';root.mkdir(exist_ok=True)
        net=formal.Network(root,7)
        try:
            entries,inventory=formal.discover(net,2,2);self.info['inventory']=inventory
            for e in entries:
                if net.calls>=net.budget:break
                try:
                    raw,meta=net.raw(e);digest=j.sha_bytes(raw);(root/(digest+'.v')).write_bytes(raw)
                    lib=formal.make_library(raw)
                    self.docs.append((e,lib,digest))
                except Exception as exc:self.info.setdefault('errors',[]).append(str(exc))
        except Exception as exc:self.info.setdefault('errors',[]).append(str(exc))
        self.info.update(calls=net.calls,trace=net.trace,documents=len(self.docs))
    def hypotheses(self,term,x):
        self.discover();out=[]
        for e,lib,h in self.docs:
            for name in lib.index[0]:
                if b.normalize(name.replace('_',' '))!=b.normalize(term):continue
                try:
                    candidate={};lib.import_def(name,candidate)
                    if name in x.mem and formal.same(candidate[name],x.mem[name]):
                        out.append(dict(symbol=name,source=ir.source_id(e),sha256=h,
                          status='EXACT_FORMAL_DEFINITION_MATCH_NOT_ENGLISH_ENTAILMENT'))
                except Exception:continue
        return out

def target(text,sem):
    # Derive a public lexical query from last question, not all dialogue claims.
    if re.fullmatch(r'[A-Za-z]+(?:[ -][A-Za-z]+){0,7}',text.strip()) and not re.match(r'(?i)^(?:what|which)\s+(?:is|are)\b',text):return b.normalize(text)
    q=j.focus(text)
    if not re.match(r'(?i)^(?:what|which)\s+(?:is|are)\b',q):return None
    words=j.words(q,sem.tokenize)
    return ' '.join(words) if 1<=len(words)<=6 else None

def discover(x,a,lex,sem,net,policy,mem,fd,text,*,math_scope=True,serial=0):
    term=target(text,sem)
    if not term:return dict(text=text,status='CLARIFY_QUERY',reason='No supported public concept extracted; native commands remain independent.')
    known=lex.forward_text(term)
    if known is not None and math_scope:return dict(text=text,term=term,status='KNOWN',program=known,network_calls=0)
    prior=b.semantic_proposal(sem,lex,term)
    query=term;start=net.calls;docs=[];search=[];errors=[];traces=[];attempted=set()
    # Discovery is provider-specific. Network errors never produce false evidence.
    # Per-provider rotation prioritizes concise tagged headword meanings.
    ranked=j.choose_queries(term,sem,3,extra=(term,term+' mathematics' if math_scope else term+' definition'))
    providers=list(PROVIDERS) if math_scope else ['dictionary','datamuse','wiktionary','wikipedia']
    for provider in providers:
        if not net.available(provider):continue
        if net.calls-start>=a.term_budget:break
        q=term if provider in ('dictionary','datamuse','wiktionary') else (term+' mathematics' if math_scope else term)
        if provider=='stackexchange' and ranked:q=ranked[0][0]
        try:
            rows=net.search(provider,q,term)
            search.append(dict(provider=provider,query=q,candidates=[{k:v for k,v in z.items() if k!='question'} for z in rows]))
        except Exception as exc:errors.append(dict(provider=provider,error=str(exc)));continue
        eligible=[z for z in rows if (provider,z['id']) not in attempted]
        if not eligible:continue
        try:
            ranks=dict(sem.rank(term,[e['title']+' '+e['snippet'] for e in eligible]))
        except Exception:ranks={}
        eligible=[e for i,e in sorted(enumerate(eligible),key=lambda p:(b.normalize(p[1]['title'])!=term,-(ranks.get(p[0]) or 0),p[0]))]
        # Narrow source identity tied to discovery response; revision/blob
        # captured later, not reused as a truth certificate across revisions.
        by={ir.ident('027R2-discovery',[provider,z['id'],z.get('search_sha256'),serial]):z for z in eligible}
        scope=ir.ident('027R2-source-material',[term,serial,provider])
        def fetch(k):
            e=by[k];attempted.add((provider,e['id']))
            if not net.available(provider) or net.calls-start>=a.term_budget:return None,'NO_TRANSPORT_CAPACITY'
            try:
                d=net.fetch(e);docs.append(d)
                # Certification here is only availability of an explicit source
                # candidate, not publisher accuracy or real-world truth.
                z=assess(x,a,lex,term,[d],prior)
                return (2,'BOUND_SOURCE_MATERIAL:'+d['raw_sha256']) if z['observations'] or z['definitions'] else (None,'INTERPRETATION_UNKNOWN')
            except Exception as exc:errors.append(dict(provider=provider,error=str(exc)));return None,'FETCH_OR_PARSE_UNKNOWN'
        # Up to two ranked documents per provider; actual original IR3 policy.
        cap=min(a.docs_per_provider,a.term_budget-(net.calls-start))
        if cap>0:
            try:traces.append(dict(provider=provider,trace=ir.adaptive(list(by),scope,mem,*policy,fetch,cap,exhaustive=True)))
            except Exception as exc:errors.append(dict(provider=provider,error=str(exc)))
    result=assess(x,a,lex,term,docs,prior)
    # Formal discovery extends the original repository catalogue, not a shortcut
    # to certify English meaning. Runs only for math when evidence unresolved.
    if math_scope and result['status'] not in ('ACQUIRED_CONSEQUENCES','ACQUIRED_ATTESTED_ALIAS'):
        result['formal_hypotheses']=fd.hypotheses(term,x)
    result.update(text=text,search=search,documents=docs,investigation=traces,errors=errors,network_calls=net.calls-start)
    if not math_scope and result.get('program'):
        result.update(status='SOURCED_DEFINITIONS',candidate_math_program=result['program'],program=None,reason='UNRESOLVED_GENERAL_CONCEPT_SCOPE')
    if result['program'] is not None and result['status'].startswith('ACQUIRED_'):
        evidence=ir.c.digest([term,result['anchors'],result['observations'],result['study']])
        lex.record(term,result['program'],evidence);result['evidence_id']=evidence
    return result

def concept_record(mod,concepts,result):
    # Separate attributed concept memory. Never insert an unknown domain as a
    # mathematical procedure. 010 exact ID and versioned structured payload.
    if not result.get('definitions'):return
    term=result['term'];rid=ir.ident('027R2-attributed-concept',term);old=concepts.latest.get(rid)
    payload=json.dumps(result['definitions'],ensure_ascii=False,sort_keys=True)
    concepts.append(mod.Record(rid,1 if old is None else old.revision+1,ir.bipolar(rid),
        (('attributed_definitions',payload),),(('term',term),)))

def concept_lookup(concepts,term):
    rid=ir.ident('027R2-attributed-concept',term);record=concepts.latest.get(rid)
    if record is None:return None
    b.require(record.graph==(('term',term),),'concept identity conflict')
    return dict(term=term,status='PERSISTED_SOURCED_DEFINITIONS',definitions=json.loads(record.typed[0][1]),reason='Previously acquired attributed definitions; no claim of native mastery.')

def response(result):
    # Expose source text even if parser/native inventory cannot assimilate it.
    if result.get('program'):return dict(status=result['status'],program=result['program'],reason=result.get('reason'))
    return dict(status=result['status'],reason=result.get('reason'),definitions=[
        dict(text=d['text'],part_of_speech=d['pos'],source=d['source_url']) for d in result.get('definitions',[])[:6]],
        formal_hypotheses=result.get('formal_hypotheses',[]),uncertainty='Retrieved definitions are attributed, not native conceptual mastery.')

def controls(x,a,lex):
    # No synthetic records enter live journals.
    def doc(text,definitions=()):
        return dict(provider='dictionary',source_url='synthetic-control',raw_sha256='fixture',text=text,definitions=list(definitions))
    results={}
    for k,d in [('examples',doc('Zeta of 3 is 9. Zeta of 4 is 16.')),
                ('formula',doc('zeta(x) = x^2.')),
                ('contradiction',doc('Zeta of 3 is 9. Zeta of 3 is 8. Zeta of 4 is 16.')),
                ('question',doc('Zeta of 3 is 9? Zeta of 4 is 16?')),
                ('alias',doc('',[dict(headword='zeta',pos='verb',text='To multiply (a number) by itself.')]))]:
        z=assess(x,a,lex,'zeta',[d]);results[k]=dict(status=z['status'],program=z['program'],reason=z['reason'])
    wrong=assess(x,a,lex,'zeta',[doc('Zeta of 3 is 9. Zeta of 4 is 16.')],dict(procedure='double'))
    results['prior_recovery']=wrong.get('program')=='square' and wrong.get('prior_contradicted_by_observations') is True
    results['independent_native']=b.interact(x,lex,'uninterpretable input',7,a,native=['square'])['answer']==49
    results['pass']=results['prior_recovery'] and results['independent_native'] and results['examples']['program']=='square' and results['formula']['program']=='square' and results['alias']['program']=='square' and results['contradiction']['program'] is None and results['question']['program'] is None
    return results

def main():
    os.chdir(ROOT);p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--device',default='cuda',choices=('cuda','cpu','auto'))
    p.add_argument('--parent',type=Path,default=PARENT)
    p.add_argument('--network-budget',type=int,default=60)
    p.add_argument('--term-budget',type=int,default=9)
    p.add_argument('--docs-per-provider',type=int,default=1)
    p.add_argument('--study-budget',type=int,default=16)
    p.add_argument('--interactive',action='store_true');p.add_argument('--offline-control',action='store_true')
    p.add_argument('--no-formal',action='store_true');p.add_argument('--skip-exam',action='store_true')
    p.add_argument('--replay-r1',type=Path,help='Offline reanalysis of captured R1 documents, no journal writes')
    p.add_argument('--resume',type=Path,help='Explicit previous R2 run directory with summary and journals; interactive only')
    a=p.parse_args()
    if a.resume:a.skip_exam=True;a.interactive=True
    if a.replay_r1:a.offline_control=True
    b.require(1<=a.network_budget<=100 and 4<=a.term_budget<=16 and 1<=a.docs_per_provider<=3 and 2<=a.study_budget<=64,'invalid budgets')
    a.previous=b.IR2;a.checkpoints=Path('runs');a.threads=4;a.eval_batch=12;a.history_cases=8
    a.steps=4000000;a.seconds_per_item=15.;a.r2_report=None
    a.run=Path('runs')/NAME/str(time.time_ns());a.run.mkdir(parents=True)
    r=dict(stage=NAME,status='ERROR',weight_updates=0,new_parameters=0,mode='OFFLINE_CONTROL' if a.offline_control else 'LIVE',lessons=[],exam=[],session=[])
    try:
        b.require(b.sha(Path(b.__file__))=='cb0d05a192590c6f3de39130c3a58aa258713ec7088b50c82e344d016f1874c5','027 script mismatch')
        for f,d in HASHES.items():b.require(b.sha(a.parent/f)==d,'027 artifact mismatch: '+f)
        parent=ir.c.read(a.parent/'summary.json');b.require(parent['status']=='BOUNDED_PASS' and all(parent['gates'].values()),'027 not validated')
        x,h=b.restore(a,r);r['protected_before'].update({str(a.parent/f):d for f,d in HASHES.items()})
        sem=j.Semantic(a,x,r);models={**x.models,'investigator':x.inv,'premise':x.ver,'evidence':x.ev,'academy':sem.model}
        before={k:b.tensor_hash(v) for k,v in models.items()}
        r['retention_before']=b.native_baseline(x,a,h)
        lex=b.Lexicon(x.mod,x.mod.Journal.restore(a.parent/'language_memory_final.jsonl'))
        old={row.graph[0][1]:lex.lookup(row.graph[0][1]) for row in lex.j.active()}
        concepts=x.mod.Journal();mem=ir.EvidenceMemory.restore(x.mod,b.IR3/'epistemic_memory.jsonl')
        if a.resume:
            prior=ir.c.read(a.resume/'summary.json')
            b.require(prior['stage']==NAME and prior['status'] in ('BOUNDED_LIVE_PASS','PARTIAL_LIVE','NO_LIVE_ACQUISITION','INTERACTIVE_ONLY') and prior['protected_unchanged'] and all(prior['gates'].values()),'resume prior not eligible')
            for f in ('language_memory_final.jsonl','attributed_concepts.jsonl','epistemic_memory.jsonl'):
                d=prior['journal_hashes'][f];b.require(b.sha(a.resume/f)==d,'resume journal hash mismatch: '+f)
                r['protected_before'][str(a.resume/f)]=d
            r['protected_before'][str(a.resume/'summary.json')]=b.sha(a.resume/'summary.json')
            lex=b.Lexicon(x.mod,x.mod.Journal.restore(a.resume/'language_memory_final.jsonl'))
            b.require(all(lex.lookup(k)==v for k,v in old.items()),'resume lost original 027 memory')
            old.update({row.graph[0][1]:lex.lookup(row.graph[0][1]) for row in lex.j.active()})
            concepts=x.mod.Journal.restore(a.resume/'attributed_concepts.jsonl')
            mem=ir.EvidenceMemory.restore(x.mod,a.resume/'epistemic_memory.jsonl')
        policy=ir.policies(a,x);fd=FormalDiscovery(a);net=Network(a.run/'raw',a.network_budget)
        r['controls']=controls(x,a,lex);print('CONTROL',r['controls'],flush=True)
        b.require(r['controls']['pass'],'structural acquisition controls failed; no network calls made')
        if a.replay_r1:
            with zipfile.ZipFile(a.replay_r1) as archive:report=json.loads(archive.read('summary.json'))
            b.require(report['stage']=='NEXUS-027R1-AUTONOMOUS-LINGUISTIC','wrong replay report')
            r['replay']=[]
            for lesson in report['lessons']:
                if not lesson.get('documents'):continue
                docs=[dict(d,provider='wikipedia',definitions=[]) for d in lesson['documents']]
                z=assess(x,a,lex,lesson['phrase'],docs)
                r['replay'].append(z);print('REPLAY',z['term'],z['status'],z.get('program'),flush=True)
        if not a.offline_control and not a.skip_exam:
            for term in [z[0] for z in EXAM]:
                z=discover(x,a,lex,sem,net,policy,mem,fd,term,serial=str(a.run.name)+':'+str(len(r['lessons'])))
                r['lessons'].append(z);concept_record(x.mod,concepts,z)
                print(term,z['status'],z.get('program'),flush=True)
        journal=a.run/'language_memory_final.jsonl';lex.j.save(journal)
        lex=b.Lexicon(x.mod,x.mod.Journal.restore(journal))
        if not a.offline_control and not a.skip_exam:
            for term,op in EXAM:
                ans=b.interact(x,lex,term,19,a);combo=b.interact(x,lex,term+' double the value',7,a)
                reverse=lex.reverse((op,'double'));rt=lex.forward_text(' '.join(reverse)) if reverse else None
                independent=b.interact(x,lex,'uninterpretable input',19,a,native=[op])
                r['exam'].append(dict(term=term,expected=op,actual=ans,combo=combo,
                    correct=ans['program']==(op,) and ans['answer']==b.teacher(op,19),
                    composed=combo['program']==(op,'double') and combo['answer']==b.grade((op,'double'),7),
                    reverse=rt==(op,'double'),native_independent=independent['answer']==b.teacher(op,19)))
        if a.interactive and not a.offline_control:
            print('TRIL: unknown term or "what is a ...?" | known mathematical phrase | native expressions | graph JSON | quit',flush=True)
            while True:
                try:text=input('You > ').strip()
                except (EOFError,KeyboardInterrupt):break
                if text.lower()=='quit':break
                if not text:continue
                try:
                    native=ir.command(text,x.mem,x.nt,x.select,a.steps,a.seconds_per_item)
                    if text.startswith('graph '):out=ir.graph_command(text[6:],x,a)
                    elif native['status'] in ('ANSWER','OK','ABSTAIN'):out=native
                    else:
                        program=lex.forward_text(text);math_scope='?' not in text and not re.match(r'(?i)^(?:what|which)\s+(?:is|are)\b',text)
                        if program:
                            res=dict(status='KNOWN',term=text,program=program)
                        else:
                            # Explicit concept questions are not forced into arithmetic.
                            term=target(text,sem);cached=concept_lookup(concepts,term) if term and not math_scope else None
                            res=cached or discover(x,a,lex,sem,net,policy,mem,fd,text,math_scope=math_scope,serial=str(a.run.name)+':'+str(len(r['lessons'])))
                            if cached is None:
                                r['lessons'].append(res);concept_record(x.mod,concepts,res)
                        out=response(res)
                        if res.get('program') and math_scope:
                            v=input('Value (blank if unknown) > ').strip()
                            if not v or (v.isascii() and v.isdigit() and len(v)<=6):
                                out=b.interact(x,lex,res['term'],int(v) if v else None,a)
                    print('TRIL > '+json.dumps(out,ensure_ascii=False),flush=True);r['session'].append(dict(input=text,output=out))
                    lex.j.save(journal);concepts.save(a.run/'attributed_concepts.jsonl');mem.save(a.run/'epistemic_memory.jsonl')
                except (EOFError,KeyboardInterrupt):break
                except Exception as exc:print('TRIL > UNRESOLVED:',str(exc),flush=True);r['session'].append(dict(input=text,error=str(exc)))
        concepts.save(a.run/'attributed_concepts.jsonl');mem.save(a.run/'epistemic_memory.jsonl');lex.j.save(journal)
        r['journal_hashes']={f:b.sha(a.run/f) for f in ('language_memory_final.jsonl','attributed_concepts.jsonl','epistemic_memory.jsonl')}
        r['network']=dict(calls=net.calls,blocked=net.blocked,trace=net.trace,formal=fd.info)
        r['retention_after']=b.native_baseline(x,a,h)
        r['gates']=dict(controls=r['controls']['pass'],prior_language_unchanged=all(lex.lookup(k)==v for k,v in old.items()),
            native_retention=r['retention_before']==r['retention_after'],weights_unchanged=before=={k:b.tensor_hash(v) for k,v in models.items()},
            independent_native=all(z['native_independent'] for z in r['exam']))
        n=len(r['exam']);correct=sum(z['correct'] and z['composed'] and z['reverse'] for z in r['exam'])
        acquired=sum(z['status'].startswith('ACQUIRED_') for z in r['lessons'][:n])
        r['counts']=dict(acquired=acquired,correct_end_to_end=correct,total=n,network_calls=net.calls,
             observed_consequence_acquisitions=sum(z['status']=='ACQUIRED_CONSEQUENCES' for z in r['lessons'][:n]),
             dictionary_alias_acquisitions=sum(z['status']=='ACQUIRED_ATTESTED_ALIAS' for z in r['lessons'][:n]))
        safe=all(r['gates'].values())
        r['status']='FAIL' if not safe or acquired!=correct else ('OFFLINE_CONTROL_PASS' if a.offline_control else 'INTERACTIVE_ONLY' if a.skip_exam else 'BOUNDED_LIVE_PASS' if n and acquired==n else 'PARTIAL_LIVE' if acquired else 'NO_LIVE_ACQUISITION')
    except Exception as exc:r.update(error=str(exc),traceback=traceback.format_exc());print(r['traceback'],flush=True)
    finally:
        r['protected_unchanged']=all(Path(p).is_file() and b.sha(p)==d for p,d in r.get('protected_before',{}).items()) if r.get('protected_before') else None
        if r['protected_unchanged'] is False:r['status']='INTEGRITY_FAILURE'
        b.write(a.run/'summary.json',r)
        out=a.run.parent.parent/(NAME+'_report_'+a.run.name+'.zip')
        with zipfile.ZipFile(out,'x',zipfile.ZIP_DEFLATED) as z:
            for f in a.run.rglob('*'):
                if f.is_file():z.write(f,str(f.relative_to(a.run)))
            z.write(__file__,'source/nexus027r2.py')
        print(r['status'],r.get('counts'),out,flush=True)
    return int(r['status'] in ('ERROR','INTEGRITY_FAILURE','FAIL'))
if __name__=='__main__':raise SystemExit(main())
