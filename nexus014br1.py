"""Academy: task-directed, allowlisted acquisition of a real English curriculum.
Acquisition and preparation only. No neural updates, no exam promotion.
"""
import argparse, csv, http.client, io, ipaddress, json, os, re, socket, ssl, time, unicodedata, zipfile
from collections import Counter, defaultdict
from pathlib import Path
from urllib.parse import urlsplit
import nexus013a as acquisition
from nexus.checkpoint import write_json, file_hash
ROOT=Path(__file__).resolve().parent
LEVELS=('A1','A2','B1','B2','C1','C2')
LIMIT=4*1024*1024
CSV_TYPES={'text/csv','text/plain','application/octet-stream','text/comma-separated-values','application/csv','application/vnd.ms-excel','application/download','application/force-download'}
CEFR_BASE='https://raw.githubusercontent.com/openlanguageprofiles/olp-en-cefrj/master/'
CEFR_PAGE='https://github.com/openlanguageprofiles/olp-en-cefrj'
CUE_BASE='https://englishcue.app/datasets/'
CEFR_TERMS='Research and commercial use with citation per Open Language Profiles repository; official CEFR-J site has additional commercial-use consultation language. Local research only pending clarification.'

def spec(url,page,columns,required,kind,minrows,credit,license):
    return dict(url=url,page=page,columns=columns.split('|'),required=required.split('|'),kind=kind,minrows=minrows,credit=credit,license=license)

def cue(slug,columns,required,kind,minrows):
    page=CUE_BASE+slug
    return spec(page+'.csv',page,columns,required,kind,minrows,'EnglishCue (2026), '+slug.replace('-',' ')+', '+page+', CC BY 4.0','CC BY 4.0 https://creativecommons.org/licenses/by/4.0/')

CATALOG={
 'cefr_vocabulary':spec(CEFR_BASE+'cefrj-vocabulary-profile-1.5.csv',CEFR_PAGE,'headword|pos|CEFR|CoreInventory 1|CoreInventory 2|Threshold','headword|pos|CEFR','vocabulary_profile',1000,'The CEFR-J Wordlist Version 1.5. Compiled by Yukio Tono, Tokyo University of Foreign Studies. '+CEFR_PAGE,CEFR_TERMS),
 'cefr_grammar':spec(CEFR_BASE+'cefrj-grammar-profile-20180315.csv',CEFR_PAGE,'ID|Shorthand Code|Grammatical Item|Sentence Type|CEFR-J Level|FREQ*DISP|Core Inventory|EGP|GSELO|Notes','ID|Grammatical Item','grammar_profile',100,'The CEFR-J Grammar Profile Version 20180315. '+CEFR_PAGE,CEFR_TERMS),
 'cue_vocabulary':cue('english-vocabulary-by-topic','topic|level|word|part_of_speech|meaning|example|url','topic|level|word|meaning|example','vocabulary',500),
 'cue_grammar':cue('english-grammar-mistakes-by-cefr-level','level|topic|lesson|wrong|right|why|error_type|url','level|topic|lesson|wrong|right|why','grammar',100),
 'cue_verbs':cue('english-verb-forms','verb|third_person|past_simple|past_participle|ing_form|irregular|level|meaning|url','verb|third_person|past_simple|past_participle|ing_form','verbs',200),
 'cue_collocations':cue('english-collocations','headword|kind|level|group|collocation|meaning|example|url','headword|collocation|meaning|example','collocations',50),
 'cue_idioms':cue('english-idioms','idiom|meaning|level|register|topic|example|similar|url','idiom|meaning|example','idioms',50),
 'cue_phrasal':cue('english-phrasal-verbs','phrasal_verb|level|type|meaning|synonyms|example|url','phrasal_verb|meaning|example','phrasal',50),
 'cue_confused':cue('commonly-confused-english-words','pair|level|word|part_of_speech|meaning|example|tip|url','pair|word|meaning|example','confused',30),
}
CORE=tuple(CATALOG)[:5]

def require(ok,msg):
    if not ok: raise ValueError(msg)

def norm(s):return ' '.join(unicodedata.normalize('NFKC',s).casefold().split())
def tokens(s):return set(re.findall(r"[a-z]+(?:'[a-z]+)?",norm(s).replace('’',"'")))
def level_of(s):
    # No guessing of levels, ranges or Japanese notes. Keep original label in records.
    v=s.strip().upper();m=re.fullmatch(r'(A1|A2|B1|B2|C1|C2)(?:\.[123])?',v)
    return m.group(1) if m else 'UNASSIGNED'

def digest(data):return acquisition.sha(data)

def atomic_bytes(path,data):
    path.parent.mkdir(parents=True,exist_ok=True);p=path.with_suffix(path.suffix+'.tmp')
    with p.open('wb') as f:f.write(data);f.flush();os.fsync(f.fileno())
    os.replace(p,path)

class EnglishCueHTTPS(acquisition.PublicHTTPS):
    """Same public-address, pinned-address TLS guard as 013A, for the second host.
    The original class pins its global HOST; do not mutate that legacy catalog.
    """
    def connect(self):
        require(self.host=='englishcue.app' and self.port==443,'host not authorized')
        deadline=time.monotonic()+self.timeout
        infos=socket.getaddrinfo(self.host,443,type=socket.SOCK_STREAM)
        require(infos and all(ipaddress.ip_address(x[4][0]).is_global and not ipaddress.ip_address(x[4][0]).is_multicast for x in infos),'nonpublic DNS address')
        last=None
        for family,typ,proto,_,addr in infos:
            sock=socket.socket(family,typ,proto)
            try:
                sock.settimeout(max(.1,deadline-time.monotonic()));sock.connect(addr)
                self.sock=self._context.wrap_socket(sock,server_hostname=self.host);return
            except OSError as e:last=e;sock.close()
            if time.monotonic()>=deadline:break
        raise OSError('public TLS connection failed') from last

def fetch(source):
    s=CATALOG[source];u=urlsplit(s['url']);require(u.scheme=='https' and u.hostname in ('raw.githubusercontent.com','englishcue.app') and not u.query and not u.fragment and u.port is None and not u.username,'source URL not authorized')
    cls=acquisition.PublicHTTPS if u.hostname==acquisition.HOST else EnglishCueHTTPS
    c=cls(u.hostname,443,timeout=10,context=ssl.create_default_context());start=time.monotonic()
    try:
        c.request('GET',u.path,headers={'User-Agent':'TRIL-Nexus/0.14.2 curriculum acquisition','Accept':'text/csv, text/plain, application/octet-stream','Accept-Encoding':'identity','Connection':'close'})
        with c.getresponse() as r:
            require(r.status==200,f'HTTP {r.status}; redirects not followed')
            require(r.getheader('Content-Encoding','identity').lower()=='identity','unexpected compression')
            ct=r.getheader('Content-Type','').split(';')[0].strip().lower();require(ct in CSV_TYPES,'unexpected content type '+ct)
            length=r.getheader('Content-Length');require(length is None or 0<int(length)<=LIMIT,'body too large or empty')
            data=bytearray()
            while True:
                require(time.monotonic()-start<45,'download deadline')
                b=r.read1(65536)
                if not b:break
                data.extend(b);require(len(data)<=LIMIT,'body too large')
            require(length is None or len(data)==int(length),'truncated body')
            return bytes(data),dict(content_type=ct,etag=r.getheader('ETag'),last_modified=r.getheader('Last-Modified'),fetched_at=acquisition.now(),seconds=time.monotonic()-start)
    finally:c.close()

def parse(source,data,fixture=False):
    s=CATALOG[source];require(0<len(data)<=LIMIT,'invalid body size')
    text=data.decode('utf-8-sig');require('\x00' not in text,'NUL in source')
    r=csv.DictReader(io.StringIO(text,newline=''),strict=True);fields=r.fieldnames or []
    require(len(fields)==len(set(fields)) and set(s['columns'])==set(fields),'unexpected CSV schema: '+str(fields))
    result=[];seen=set();dupes=0
    for n,row in enumerate(r,2):
        require(n<=50002,'row limit');require(None not in row and all(isinstance(v,str) and len(v)<=12000 for v in row.values()),'malformed row '+str(n))
        row={k:v.strip() for k,v in row.items()};require(all(row[k] for k in s['required']),'empty required field at row '+str(n))
        key=json.dumps(row,sort_keys=True,ensure_ascii=False);h=digest(key.encode())
        if h in seen:dupes+=1;continue
        seen.add(h)
        rawlevel=row.get('CEFR',row.get('CEFR-J Level',row.get('level','')))
        result.append(dict(id=source+':'+h,source=source,row=n,level=level_of(rawlevel),level_original=rawlevel,kind=s['kind'],data=row))
    require(len(result)>=(1 if fixture else s['minrows']),'incomplete dataset')
    if source=='cefr_vocabulary' and not fixture:require(all(sum(r['level']==l for r in result)>=100 for l in LEVELS[:4]),'incomplete CEFR-J levels')
    if source in ('cue_vocabulary','cue_grammar') and not fixture:require(sum(r['level']=='A1' for r in result)>=20,'A1 missing')
    return result,dupes

class Library:
    def __init__(self,cache,run,offline=False,refresh=False,fixture=False,fetcher=fetch):
        self.cache=Path(cache);self.run=Path(run);self.offline=offline;self.refresh=refresh;self.fixture=fixture;self.fetcher=fetcher
        self.events=[];self.records={};self.prov={};self.cache.mkdir(parents=True,exist_ok=True)
    def acquire(self,source,reason):
        require(source in CATALOG,'source not allowed');s=CATALOG[source];event=dict(source=source,url=s['url'],reason=reason,status='failed')
        try:
            pointer=self.cache/(source+'.json');data=None;meta=None;mode=None
            if not self.refresh and pointer.exists():
                meta=json.loads(pointer.read_text(encoding='utf-8'));h=meta['sha256'];require(re.fullmatch('[a-f0-9]{64}',h) is not None,'bad snapshot hash')
                require(meta['source']==source and meta['url']==s['url'] and meta['fixture']==self.fixture,'snapshot provenance mismatch')
                with (self.cache/(h+'.csv')).open('rb') as f:data=f.read(LIMIT+1)
                require(digest(data)==h and len(data)==meta['bytes'],'snapshot hash mismatch');mode='cached'
            if data is None:
                require(not self.offline,'no validated cache available')
                data,meta0=(fixture_data(source),{'fetched_at':acquisition.now()}) if self.fixture else self.fetcher(source)
                h=digest(data);meta=dict(meta0,source=source,url=s['url'],sha256=h,bytes=len(data),fixture=self.fixture,license=s['license'],credit=s['credit'],page=s['page']);mode='synthetic_fixture' if self.fixture else 'live_https'
            rows,dupes=parse(source,data,self.fixture)
            if mode!='cached':
                atomic_bytes(self.cache/(h+'.csv'),data);write_json(pointer,meta)
            # Keep raw source in local cache; report only manifests/counts and normalized programme.
            self.records[source]=rows;self.prov[source]=dict(meta,access_mode=mode,records=len(rows),duplicate_rows=dupes)
            event.update(status='ok',mode=mode,records=len(rows),sha256=h)
        except (OSError,ValueError,TypeError,KeyError,csv.Error,http.client.HTTPException,UnicodeError,RecursionError) as e:
            event['error']=str(e)
        self.events.append(event);write_json(self.run/'acquisition.json',self.events)
        print(source,event['status'],event.get('records',event.get('error')),flush=True)
        return event['status']=='ok'

# Authored synthetic rows are only transport/schema test fixtures, never source content.
def fixture_data(source):
    s=CATALOG[source];r={k:'fixture' for k in s['columns']}
    for k in ('level','CEFR','CEFR-J Level'):
        if k in r:r[k]='A1'
    for k in ('headword','word','verb'): 
        if k in r:r[k]='apple' if source!='cue_verbs' else 'walk'
    if 'pos' in r:r['pos']='noun'
    if 'part_of_speech' in r:r['part_of_speech']='noun'
    if 'meaning' in r:r['meaning']='a fruit'
    if 'example' in r:r['example']='I eat an apple.'
    if source=='cue_verbs':r.update(third_person='walks',past_simple='walked',past_participle='walked',ing_form='walking',irregular='no')
    if 'url' in r:r['url']='https://example.invalid/synthetic'
    f=io.StringIO(newline='');w=csv.DictWriter(f,fieldnames=s['columns']);w.writeheader();w.writerow(r);return f.getvalue().encode()

def programme(records,target):
    """Preserve source senses, original levels and row references. No CEFR certification.
    Only acquisition/teaching pool; never creates a supposedly independent exam.
    """
    allrows=[r for s in CATALOG for r in records.get(s,[])];idx=defaultdict(list);wordlevels=defaultdict(set)
    for r in allrows:
        d=r['data'];k=r['kind']
        if k not in ('vocabulary_profile','vocabulary','confused','verbs'):continue
        word=norm(d.get('headword',d.get('word',d.get('verb',''))));pos=norm(d.get('pos',d.get('part_of_speech','verb' if k=='verbs' else '')))
        if not word:continue
        idx[(word,pos)].append(r)
        if r['level'] in LEVELS:
            for w in re.split(r'/',word):
                if len(tokens(w))==1 and re.fullmatch(r"[a-z]+(?:'[a-z]+)?",w.strip()):wordlevels[w.strip()].add(r['level'])
    # Inflections are explicit source claims, not generated synonyms or inferred senses.
    forms=defaultdict(set)
    for r in records.get('cue_verbs',[]):
        d=r['data'];base=norm(d['verb'])
        for k in ('third_person','past_simple','past_participle','ing_form'):
            for w in d[k].split('/'):
                if re.fullmatch(r"[a-z]+(?:'[a-z]+)?",norm(w)):forms[norm(w)].add(base)
    for w,bases in forms.items():
        for b in bases:wordlevels[w].update(wordlevels.get(b,set()))
    lev={w:min(v,key=LEVELS.index) for w,v in wordlevels.items() if v};allowed=set(LEVELS[:LEVELS.index(target)+1]);known_listed={w for w,l in lev.items() if l in allowed}
    lexical=[];conflicts=[]
    for (w,pos),rs in sorted(idx.items()):
        ls=sorted({r['level'] for r in rs if r['level'] in LEVELS},key=LEVELS.index)
        e=dict(word=w,pos=pos,source_levels=ls,sources=[r['id'] for r in rs],definitions=[dict(text=r['data']['meaning'],example=r['data'].get('example',''),source_id=r['id']) for r in rs if r['data'].get('meaning')],mastery='unassessed')
        if len(ls)>1:conflicts.append(dict(word=w,pos=pos,levels=ls,sources=e['sources']))
        lexical.append(e)
    units=defaultdict(list);unlisted=Counter();above=Counter();a1_ready=0;deps=[]
    for r in allrows:
        d=r['data'];level=r['level'];kind=r['kind'];units[(level,kind)].append(r['id'])
        if level not in allowed or kind not in ('vocabulary','grammar','verbs','collocations','idioms','phrasal','confused'):continue
        ts=tokens(' '.join(d.get(k,'') for k in ('meaning','example','right','why')))
        missing=sorted(ts-set(lev));higher=sorted(ts-known_listed-set(missing));unlisted.update(missing);above.update(higher)
        if not missing and not higher:a1_ready+=1
        deps.append(dict(id=r['id'],level=level,required_tokens=sorted(ts),unlisted_tokens=missing,above_target_tokens=higher,lexically_covered=not missing and not higher,mastery_verified=False))
    order={k:i for i,k in enumerate(('vocabulary_profile','vocabulary','verbs','grammar_profile','grammar','confused','collocations','phrasal','idioms'))}
    lessons=[dict(level=l,kind=k,records=v) for (l,k),v in sorted(units.items(),key=lambda x:((LEVELS+('UNASSIGNED',)).index(x[0][0]),order[x[0][1]]))]
    return dict(target_level=target,lexicon=lexical,level_conflicts=conflicts,units=lessons,dependency_audit=deps,unlisted_token_counts=dict(unlisted.most_common()),above_target_token_counts=dict(above.most_common()),listed_tokens_at_target=len(known_listed),covered_examples=a1_ready,target_examples=len(deps),teaching_pool_only=True,exam_created=False,mastery_inferred=False)

def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--run',type=Path,default=Path('runs/NEXUS-014BR1'));p.add_argument('--cache',type=Path,default=Path('runs/academy_library'));p.add_argument('--level',choices=LEVELS,default='A1');p.add_argument('--offline',action='store_true');p.add_argument('--refresh',action='store_true');p.add_argument('--core-only',action='store_true');p.add_argument('--audit-only',action='store_true');a=p.parse_args(argv);require(not(a.offline and a.refresh),'offline and refresh are incompatible')
    if a.audit_only:
        import tempfile
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);run=root/'run';run.mkdir();lib=Library(root/'cache',run,fixture=True)
            require(all(lib.acquire(s,'audit') for s in CATALOG),'fixture acquisition failed');q=programme(lib.records,'A1');require(q['target_examples']>0 and not q['exam_created'],'bad programme');replay=Library(root/'cache',run,offline=True,fixture=True);require(all(replay.acquire(s,'audit replay') for s in CATALOG) and replay.records==lib.records,'cache replay mismatch');print('AUDIT PASS (synthetic only)')
        return
    start=time.monotonic();a.run.mkdir(parents=True,exist_ok=False);lib=Library(a.cache,a.run,a.offline,a.refresh)
    wanted=CORE if a.core_only else tuple(CATALOG)
    for source in wanted:lib.acquire(source,{'goal':'Academy English curriculum','target_level':a.level,'kind':CATALOG[source]['kind']})
    q=programme(lib.records,a.level);ok=all(s in lib.records for s in wanted);core_ok=all(s in lib.records for s in CORE)
    write_json(a.run/'provenance.json',lib.prov);write_json(a.run/'source_catalog.json',CATALOG);write_json(a.run/'curriculum.json',q)
    # Preserve exact normalized teaching records locally. No remote data is executed.
    write_json(a.run/'teaching_records.json',lib.records)
    write_json(a.run/'attribution.json',{s:{'credit':CATALOG[s]['credit'],'license':CATALOG[s]['license'],'accessed':v.get('fetched_at'),'sha256':v['sha256'],'changes':'CSV parsed, normalized and grouped; source wording retained in teaching records'} for s,v in lib.prov.items()})
    summary=dict(stage='NEXUS-014BR1',acquisition_pass=ok,core_ready=core_ok,full_catalog_ready=all(s in lib.records for s in CATALOG),requested=list(wanted),failed=[s for s in wanted if s not in lib.records],rows_by_source={s:len(r) for s,r in lib.records.items()},levels=dict(Counter(r['level'] for rows in lib.records.values() for r in rows)),unique_lexeme_pos=len(q['lexicon']),level_conflicts=len(q['level_conflicts']),target_level=a.level,listed_tokens_at_target=q['listed_tokens_at_target'],covered_examples=q['covered_examples'],target_examples=q['target_examples'],unlisted_tokens=len(q['unlisted_token_counts']),above_target_tokens=len(q['above_target_token_counts']),training_performed=False,promotion_authorized=False,exam_created=False,seconds=time.monotonic()-start)
    summary['units']=[dict(level=u['level'],kind=u['kind'],records=len(u['records'])) for u in q['units']]
    summary['most_frequent_unlisted_tokens']=list(q['unlisted_token_counts'].items())[:30]
    summary['most_frequent_above_target_tokens']=list(q['above_target_token_counts'].items())[:30]
    summary['output_hashes']={x.name:file_hash(x) for x in sorted(a.run.glob('*.json')) if x.name not in ('curriculum.json','teaching_records.json')}
    summary['local_material_hashes']={n:file_hash(a.run/n) for n in ('curriculum.json','teaching_records.json')}
    summary['source_hashes']={n:file_hash(ROOT/n) for n in ('nexus014br1.py','nexus013a.py')};write_json(a.run/'summary.json',summary)
    # Data stays in local library. Report for sharing contains counts/provenance only.
    report=a.run.parent/(a.run.name+'_report_'+str(time.time_ns())+'.zip')
    with zipfile.ZipFile(report,'x',zipfile.ZIP_DEFLATED) as z:
        for n in ('summary.json','acquisition.json','provenance.json','source_catalog.json','attribution.json'):z.write(a.run/n,n)
        for n in ('nexus014br1.py','nexus013a.py'):z.write(ROOT/n,'source/'+n)
    print(json.dumps(summary,ensure_ascii=False,indent=2));print('REPORT',report.resolve());print('LOCAL CURRICULUM', (a.run/'curriculum.json').resolve());return 0 if ok else 2

if __name__=='__main__':raise SystemExit(main())
