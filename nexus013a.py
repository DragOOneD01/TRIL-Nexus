"""013A: bounded, task-driven acquisition of public structured web knowledge.
Two catalog entries, read-only HTTPS, no arbitrary browsing or model training.
Source agreement is evidence, NOT proof. Disagreements remain unknown.
Neural inference on lower/upper graphs; BFS and curated reference used only in evaluation.
"""
import argparse, csv, hashlib, http.client, io, ipaddress, itertools, json, random, re, socket, ssl, time, zipfile
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path
import nexus009 as r9
from nexus.checkpoint import file_hash, write_json
from nexus.learning import setup, device_for
from nexus003 import mem, reset_mem

ROOT=Path(__file__).resolve().parent
HOST='raw.githubusercontent.com'
CATALOG={
 'countries':('/mledoze/countries/master/countries.json','mledoze/countries','json'),
 'geoborders':('/geodatasource/country-borders/master/GEODATASOURCE-COUNTRY-BORDERS.CSV','GeoDataSource Country Borders','csv'),
}
LIMIT=4*1024*1024; ABSTAIN=r9.r006.ABSTAIN; UNREACH=r9.r7.UNREACH
SCOPES={
 'central_europe':('AT','CH','CZ','DE','HR','HU','IT','PL','RO','RS','SI','SK'),
 'south_america':('AR','BO','BR','CL','CO','EC','PE','PY','UY'),
 'mixed':('AT','CZ','DE','SK','AR','BR','PY','UY'),
}

def sha(data):return hashlib.sha256(data).hexdigest()
def now():return datetime.now(timezone.utc).isoformat()
def url(s):return 'https://'+HOST+CATALOG[s][0]

class PublicHTTPS(http.client.HTTPSConnection):
    def connect(self):
        deadline=time.monotonic()+self.timeout
        infos=socket.getaddrinfo(HOST,443,type=socket.SOCK_STREAM)
        if not infos or any(not ipaddress.ip_address(x[4][0]).is_global or ipaddress.ip_address(x[4][0]).is_multicast for x in infos):raise ValueError('nonpublic DNS address')
        error=None
        for family,typ,proto,_,addr in infos:
            sock=socket.socket(family,typ,proto)
            try:
                sock.settimeout(max(.1,deadline-time.monotonic()));sock.connect(addr)
                self.sock=self._context.wrap_socket(sock,server_hostname=HOST);return
            except OSError as e:error=e;sock.close()
            if time.monotonic()>=deadline:break
        raise OSError('public TLS connection failed') from error

def fetch(source):
    path,_,kind=CATALOG[source];start=time.monotonic();c=PublicHTTPS(HOST,443,timeout=10,context=ssl.create_default_context())
    try:
        c.request('GET',path,headers={'User-Agent':'TRIL-Nexus/0.13A read-only research','Accept':'application/json, text/csv, text/plain, application/octet-stream','Accept-Encoding':'identity','Connection':'close'})
        with c.getresponse() as r:
            if r.status!=200:raise ValueError(f'HTTP {r.status}; redirects not followed')
            if r.getheader('Content-Encoding','identity').lower()!='identity':raise ValueError('unexpected compression')
            ct=r.getheader('Content-Type','').split(';')[0].strip().lower()
            if ct not in ('application/json','text/csv','text/plain','application/octet-stream','text/comma-separated-values','application/csv'):raise ValueError('unexpected content type '+ct)
            length=r.getheader('Content-Length')
            if length is not None and not 0<=int(length)<=LIMIT:raise ValueError('body too large')
            chunks=[];size=0
            while True:
                if time.monotonic()-start>35:raise TimeoutError('download deadline')
                b=r.read1(65536)
                if not b:break
                size+=len(b)
                if size>LIMIT:raise ValueError('body too large')
                chunks.append(b)
            data=b''.join(chunks)
            if length is not None and len(data)!=int(length):raise ValueError('truncated body')
            return data,dict(source=source,url=url(source),mode='live_https',fetched_at=now(),sha256=sha(data),bytes=len(data),content_type=ct,etag=r.getheader('ETag'),last_modified=r.getheader('Last-Modified'),seconds=time.monotonic()-start)
    finally:c.close()

def code(x,n):return isinstance(x,str) and re.fullmatch('[A-Z]{'+str(n)+'}',x) is not None

def unique_object(items):
    d={}
    for k,v in items:
        if k in d:raise ValueError('duplicate JSON key')
        d[k]=v
    return d

def parse(source,data,fixture=False):
    """Returns directed claims plus coverage. Bad rows never become negative facts."""
    if not 0<len(data)<=LIMIT:raise ValueError('invalid body size')
    text=data.decode('utf-8-sig');covered=set();edges=set();bad=set();loc={};anomalies=[]
    if source=='countries':
        rows=json.loads(text,object_pairs_hook=unique_object)
        if not isinstance(rows,list) or len(rows)>500:raise ValueError('invalid country list')
        by3={};by2={}
        for i,row in enumerate(rows):
            if not isinstance(row,dict):raise ValueError('invalid country object')
            a,b=row.get('cca2'),row.get('cca3')
            if not code(a,2) or not code(b,3):raise ValueError('invalid ISO codes')
            if a in by2 or b in by3:raise ValueError('duplicate ISO identity')
            by2[a]=(i,row);by3[b]=a
        for a,(i,row) in by2.items():
            ns=row.get('borders');loc[a]=f'/{i}/borders'
            if not isinstance(ns,list) or any(not code(b,3) or b not in by3 or by3[b]==a for b in ns) or len(set(ns))!=len(ns):
                bad.add(a);anomalies.append(dict(country=a,reason='invalid or unresolved border list'));continue
            covered.add(a);edges.update((a,by3[b]) for b in ns)
    elif source=='geoborders':
        reader=csv.DictReader(io.StringIO(text),strict=True)
        if reader.fieldnames!=['country_code','country_name','country_border_code','country_border_name']:raise ValueError('unexpected CSV schema')
        for i,row in enumerate(reader,2):
            if i>10000:raise ValueError('too many CSV rows')
            if None in row or any(v is None for v in row.values()):raise ValueError('malformed CSV row')
            a,b=row['country_code'].strip(),row['country_border_code'].strip()
            if not code(a,2):raise ValueError('invalid country code')
            loc.setdefault(a,[]).append(i);covered.add(a)
            if not b: # no neighbor listed; do not treat as proof of absence
                bad.add(a);continue
            if not code(b,2) or a==b:bad.add(a);anomalies.append(dict(country=a,reason='invalid neighbor',row=i));continue
            edges.add((a,b))
    else:raise ValueError('source not allowed')
    covered-=bad
    if not fixture and (len(covered)<150 or len(edges)<300):raise ValueError('dataset incomplete')
    return dict(covered=sorted(covered),edges=sorted(edges),locations=loc,anomalies=anomalies,quarantined=sorted(bad))

def claim(parsed,a,b):
    """True/false only when both endpoint rows exist and are reciprocal."""
    if a not in parsed['covered'] or b not in parsed['covered']:return None
    x=(a,b) in parsed['_edges'];y=(b,a) in parsed['_edges']
    return x if x==y else None

def with_index(parsed):return dict(parsed,_edges=set(map(tuple,parsed['edges'])))

def reconcile(scope,known):
    """Two distinct catalog publishers must concur. Unknown != absent."""
    ledger=[]
    for a,b in itertools.combinations(scope,2):
        cs={s:claim(p,a,b) for s,p in known.items()}
        v=list(cs.values());state='unknown'
        if len(v)==len(CATALOG) and all(x is True for x in v):state='present'
        if len(v)==len(CATALOG) and all(x is False for x in v):state='absent'
        ledger.append(dict(a=a,b=b,claims=cs,state=state,conflict=True in v and False in v))
    return ledger

def bounds(ledger,mapping):
    lo=set();hi=set()
    for row in ledger:
        a,b=mapping[row['a']],mapping[row['b']];pair={(a,b),(b,a)}
        if row['state']=='present':lo|=pair
        if row['state']!='absent':hi|=pair
    return tuple(sorted(lo)),tuple(sorted(hi))

class Store:
    """Run-local persistent evidence; every snapshot content-addressed and revalidated."""
    def __init__(self,root,mode,replay=None):self.root=root;self.mode=mode;self.replay=replay;self.data={};self.events=[];self.attempted=set()
    def acquire(self,source,reason):
        if source not in CATALOG:raise ValueError('source not authorized')
        if source in self.attempted:return
        self.attempted.add(source);event=dict(source=source,reason=reason,url=url(source),status='failed')
        try:
            if self.mode=='live':data,prov=fetch(source)
            elif self.mode=='replay':
                old=self.replay;meta=json.loads((old/f'{source}.provenance.json').read_text(encoding='utf-8'))
                with (old/f'{source}.snapshot').open('rb') as f:data=f.read(LIMIT+1)
                if meta['source']!=source or meta['url']!=url(source) or meta['sha256']!=sha(data) or meta['bytes']!=len(data):raise ValueError('snapshot provenance mismatch')
                prov=dict(meta,mode='replay_unverified_origin',replayed_at=now())
            else:data,prov=fixture_source(source)
            if len(data)>LIMIT:raise ValueError('snapshot too large')
            (self.root/f'{source}.snapshot').write_bytes(data);write_json(self.root/f'{source}.provenance.json',prov)
            p=parse(source,data,self.mode=='fixture');write_json(self.root/f'{source}.facts.json',p);self.data[source]=with_index(p);event.update(status='ok',sha256=sha(data),covered=len(p['covered']),edges=len(p['edges']),quarantined=len(p['quarantined']))
        except (OSError,ValueError,TypeError,KeyError,csv.Error,http.client.HTTPException,UnicodeError,RecursionError) as e:event['error']=str(e)
        self.events.append(event);write_json(self.root/'acquisition.json',self.events)
    def ensure(self,scope,budget):
        # Task-driven: acquire only while unresolved scope claims remain. Cache across tasks.
        for source in CATALOG:
            if len(self.attempted)>=budget:break
            l=reconcile(scope,self.data)
            if not any(x['state']=='unknown' for x in l):break
            if source not in self.attempted:self.acquire(source,{'scope':list(scope),'unresolved_pairs':sum(x['state']=='unknown' for x in l)})
        return reconcile(scope,self.data)

def fixture_source(source):
    # Synthetic fixture, deliberately distinct from reference geography. Used only in technical mode.
    nodes=sorted(set(itertools.chain.from_iterable(SCOPES.values())));es=set()
    for scope in list(SCOPES.values())[:2]:
        for a,b in zip(scope,scope[1:]):es.update(((a,b),(b,a)))
    by3={a:'Z'+a for a in nodes}
    if source=='countries':data=json.dumps([dict(cca2=a,cca3=by3[a],borders=[by3[b] for x,b in sorted(es) if x==a]) for a in nodes]).encode()
    else:
        s=io.StringIO();w=csv.writer(s);w.writerow(['country_code','country_name','country_border_code','country_border_name'])
        for a,b in sorted(es):w.writerow([a,a,b,b])
        data=s.getvalue().encode()
    return data,dict(source=source,url=url(source),mode='synthetic_fixture',sha256=sha(data),bytes=len(data))

def solve(models,graphs,d,bs,oracle=False):
    # Empty graph has a deterministic structural result; all nonempty graphs use frozen neural models.
    out=[None]*len(graphs);jobs=[];ids=[]
    for i,q in enumerate(graphs):
        if not q.edges:out[i]=0 if q.start==q.goal else UNREACH
        else:jobs.append(q);ids.append(i)
    if jobs:
        if oracle:preds=[r9.r7.teacher(q.edges,q.start)[r9.IDX[q.goal]] for q in jobs]
        else:
            preds=[];cache=r9.r7.encode(models['core'],jobs,d,8)
            # Bound feature tensors by batch size instead of materializing all contexts on GPU.
            for i in range(0,len(jobs),bs):
                t=r9.r006.transitions(models['head'],jobs[i:i+bs],cache,d,bs)
                p,_,_,_=r9.r006.rollout(t,'learned',models['controller'],r9.REF['thresholds']['learned'],15,d);preds+=p.tolist()
        for i,v in zip(ids,preds):out[i]=v
    return out

def answer_bounds(lo,hi):
    return lo if lo==hi and lo!=ABSTAIN else ABSTAIN

def run_queries(models,known,d,bs,oracle=False,scenario='normal',question=None):
    rows=[];jobs=[];rng=random.Random(137013)
    for name,scope in SCOPES.items():
        mapping=dict(zip(scope,rng.sample(list(r9.SYMBOLS),len(scope))))
        if question and name!=question[0]:continue
        ledger=reconcile(scope,known);lo,hi=bounds(ledger,mapping)
        # Very incomplete data gives a wide interval; skip expensive dense graph encoding.
        # Scope is fixed, never silently changed to hide a contradiction.
        skip=not any(x['state']!='unknown' for x in ledger)
        pairs=[tuple(question[1:])] if question else itertools.combinations(scope,2)
        for a,b in pairs:
            row=dict(scenario=scenario,scope=name,start=a,goal=b,mapping=mapping,lower=lo,upper=hi,unknown=sum(x['state']=='unknown' for x in ledger),conflicts=sum(x['conflict'] for x in ledger),skip=skip)
            if not skip:
                row['offset']=len(jobs)
                for e in (lo,hi):jobs.append(r9.r7.Input(name,e,mapping[a],mapping[b],'live_country_border_scope',len(scope),'base'))
            rows.append(row)
    pred=solve(models,jobs,d,bs,oracle)
    for row in rows:
        if row['skip']:row.update(lower_prediction=ABSTAIN,upper_prediction=ABSTAIN,prediction=ABSTAIN)
        else:
            i=row.pop('offset');l,h=pred[i:i+2];row.update(lower_prediction=l,upper_prediction=h,prediction=answer_bounds(l,h))
    return rows

def perturb(known,kind):
    # Offline robustness test: one publisher is perturbed, other raw snapshot unchanged.
    result={s:dict(p,_edges=set(p['_edges']),covered=list(p['covered'])) for s,p in known.items()}
    if len(result)!=2:return result
    src=result['countries'];a,b='AT','DE'
    if kind=='flip':
        for e in ((a,b),(b,a)):
            if e in src['_edges']:src['_edges'].remove(e)
            else:src['_edges'].add(e)
    elif kind=='missing':src['covered']=[x for x in src['covered'] if x!='AT']
    else:raise ValueError('unknown perturbation')
    return result

def evaluate(rows,reference):
    """Independent curated scope labels opened only after all predictions are saved."""
    stats=defaultdict(Counter)
    for row in rows:
        mapping=row['mapping'];a,b=mapping[row['start']],mapping[row['goal']];es=tuple((mapping[x],mapping[y]) for x,y in reference[row['scope']]);expected=r9.r7.teacher(es,a)[r9.IDX[b]];p=row['prediction']
        st=stats[row['scenario']];st['total']+=1;st['correct']+=p==expected;st['abstain']+=p==ABSTAIN;st['wrong']+=p not in (ABSTAIN,expected);st['reachable']+=expected!=UNREACH;st['unreachable']+=expected==UNREACH
        row['expected']=expected
        for k in ('lower','upper'):
            if not row['skip']:
                g=r9.r7.teacher(tuple(map(tuple,row[k])),a)[r9.IDX[b]];st['world_total']+=1;st['world_correct']+=row[k+'_prediction']==g
    return dict(stats)

def main(argv=None):
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--run',type=Path,default=Path('runs/NEXUS-013A'));ap.add_argument('--checkpoints',type=Path,default=Path('runs'));ap.add_argument('--device',choices=('auto','cpu','cuda'),default='auto');ap.add_argument('--eval-batch',type=int,default=8);ap.add_argument('--budget',type=int,choices=(0,1,2),default=2);ap.add_argument('--small',action='store_true');ap.add_argument('--oracle-worlds',action='store_true');ap.add_argument('--audit-only',action='store_true');ap.add_argument('--ask',nargs=3,metavar=('SCOPE','START','GOAL'));g=ap.add_mutually_exclusive_group();g.add_argument('--live',action='store_true');g.add_argument('--replay-from',type=Path);g.add_argument('--fixture',action='store_true');a=ap.parse_args(argv)
    if a.eval_batch<1 or (not a.audit_only and not(a.live or a.replay_from or a.fixture)):ap.error('choose --live, --replay-from or --fixture')
    if a.audit_only and (a.live or a.replay_from or a.fixture):ap.error('audit is offline')
    if (a.small or a.oracle_worlds) and not(a.fixture or a.audit_only):ap.error('diagnostics only offline')
    if a.oracle_worlds and not a.fixture:ap.error('oracle only fixture')
    if a.ask:
        name,start_code,goal_code=a.ask
        if a.audit_only or name not in SCOPES or start_code not in SCOPES[name] or goal_code not in SCOPES[name] or start_code==goal_code:ap.error('invalid --ask scope or endpoints')
    d=device_for(a.device);setup(137013,d);models=None;hashes={}
    if not a.oracle_worlds:models,hashes,c=r9.load_models(a,d)
    if a.audit_only:
        p={s:with_index(parse(s,fixture_source(s)[0],True)) for s in CATALOG};assert all(x['state']!='unknown' for x in reconcile(SCOPES['central_europe'],p));print('AUDIT PASS',c);return
    root=a.run;root.mkdir(parents=True,exist_ok=False);start=time.perf_counter();reset_mem(d)
    mode='live' if a.live else 'replay' if a.replay_from else 'fixture';store=Store(root,mode,a.replay_from)
    for scope in ([SCOPES[a.ask[0]]] if a.ask else SCOPES.values()):store.ensure(scope,a.budget)
    write_json(root/'acquisition.json',store.events)
    known=store.data;ledger={name:reconcile(scope,known) for name,scope in SCOPES.items()};write_json(root/'memory.json',dict(schema=1,sources={s:dict(url=url(s),snapshot_sha256=file_hash(root/f'{s}.snapshot'),facts_sha256=file_hash(root/f'{s}.facts.json')) for s in known},scopes=ledger));
    # Reload from persistent facts and verify against raw snapshots, then infer from restored memory.
    m=json.loads((root/'memory.json').read_text(encoding='utf-8'));restored={}
    for s,meta in m['sources'].items():
        data=(root/f'{s}.snapshot').read_bytes();f=root/f'{s}.facts.json'
        if sha(data)!=meta['snapshot_sha256'] or file_hash(f)!=meta['facts_sha256']:raise ValueError('memory integrity error')
        p=parse(s,data,mode=='fixture');disk=json.loads(f.read_text(encoding='utf-8'))
        if json.loads(json.dumps(p))!=disk:raise ValueError('memory contents mismatch')
        restored[s]=with_index(p)
    if {n:reconcile(s,restored) for n,s in SCOPES.items()}!=m['scopes']:raise ValueError('memory ledger mismatch')
    if a.ask:
        row=run_queries(models,restored,d,a.eval_batch,a.oracle_worlds,'question',a.ask)[0]
        for k,h in hashes.items():
            if file_hash(a.checkpoints/r9.CHECKPOINTS[k])!=h:raise RuntimeError('checkpoint changed '+k)
        result=dict(question=a.ask,mode=mode,diagnostic=a.small or a.oracle_worlds or mode=='fixture',answer_status='abstain' if row['prediction']==ABSTAIN else 'unreachable_in_scope' if row['prediction']==UNREACH else 'distance_in_scope',prediction=row['prediction'],detail=row,sources=store.events,checkpoints=hashes,seconds=time.perf_counter()-start,note='Conditional on two dataset publishers agreeing; not verified world truth. No training or ground-truth evaluation in question mode.')
        write_json(root/'answer.json',result);print('ANSWER',json.dumps(result,ensure_ascii=False),flush=True);return
    rows=run_queries(models,restored,d,a.eval_batch,a.oracle_worlds,'normal')
    for k in ('flip','missing'):rows+=run_queries(models,perturb(restored,k),d,a.eval_batch,a.oracle_worlds,k)
    rows+=run_queries(models,{},d,a.eval_batch,a.oracle_worlds,'no_evidence')
    rows+=run_queries(models,{s:p for s,p in list(restored.items())[:1]},d,a.eval_batch,a.oracle_worlds,'single_source')
    r9.jsonl(root/'predictions_unscored.jsonl',rows)
    if mode=='fixture':
        # Fixture labels describe synthetic graph; no real geography claim.
        p=with_index(parse('countries',fixture_source('countries')[0],True));ref={n:[(x,y) for x,y in p['_edges'] if x in s and y in s] for n,s in SCOPES.items()}
    else:ref=json.loads((ROOT/'nexus013a_reference.json').read_text(encoding='utf-8'))['directed_edges']
    stats=evaluate(rows,ref);r9.jsonl(root/'predictions.jsonl',rows)
    for k,h in hashes.items():
        if file_hash(a.checkpoints/r9.CHECKPOINTS[k])!=h:raise RuntimeError('checkpoint changed '+k)
    normal=stats['normal'];checks=dict(two_sources=len(restored)==2,normal_coverage=normal['correct']>=.95*normal['total'],zero_wrong=all(s['wrong']==0 for s in stats.values()),world_accuracy=all(s['world_total']==0 or s['world_correct']>=.99*s['world_total'] for s in stats.values()),no_evidence_abstains=all(stats[k]['abstain']==stats[k]['total'] for k in ('no_evidence','single_source')),recovery_coverage=all(stats[k]['correct']>=.5*stats[k]['total'] for k in ('flip','missing')),reachable_and_unreachable=normal['reachable']>0 and normal['unreachable']>0,budget=len(store.attempted)<=a.budget,memory_roundtrip=True,checkpoints_unchanged=True)
    sources={f.relative_to(ROOT).as_posix():file_hash(f) for f in itertools.chain(ROOT.glob('*.py'),ROOT.glob('*.json'),(ROOT/'nexus').rglob('*.py'),(ROOT/'tests').rglob('*.py')) if f.is_file()}
    write_json(root/'manifest.json',dict(mode=mode,device=str(d),budget=a.budget,checkpoints=hashes,source_hashes=sources,scopes=SCOPES,small=a.small,oracle_worlds=a.oracle_worlds,network_attempts=len(store.attempted) if mode=='live' else 0))
    summary=dict(mode=mode,pass_all=mode=='live' and len(hashes)==4 and all(checks.values()),replay_pass=mode=='replay' and len(hashes)==4 and all(checks.values()),technical_pass=all(v for k,v in checks.items() if k not in ('normal_coverage','zero_wrong','world_accuracy','recovery_coverage','reachable_and_unreachable')),checks=checks,stats=stats,acquisition=store.events,seconds=time.perf_counter()-start,memory=mem(d),output_hashes={f.name:file_hash(f) for f in root.iterdir() if f.is_file()});write_json(root/'summary.json',summary)
    report=root.parent/f'{root.name}_report_{time.strftime("%Y%m%d_%H%M%S")}_{time.time_ns()%1000000000:09d}.zip'
    with zipfile.ZipFile(report,'x',zipfile.ZIP_DEFLATED) as z:
        for f in sorted(root.iterdir()):
            if f.is_file():z.write(f,f.name)
        for k in sources:z.write(ROOT/k,'source/'+k)
    print('STATS',stats,'CHECKS',checks,'REPORT',report,'PASS',summary['pass_all'],flush=True)
if __name__=='__main__':main()
