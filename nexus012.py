"""NEXUS-012: explicit read-only public data gateway + provenance-aware ingestion.
Offline controlled HTML is synthetic; live county adjacency is real structured data.
No external text can issue commands, change source trust, or modify checkpoints.
"""
import argparse, csv, hashlib, http.client, io, ipaddress, json, random, re, socket, ssl, time, zipfile
from collections import defaultdict, Counter, deque
from dataclasses import dataclass, asdict
from datetime import datetime, timezone
from html import escape
from html.parser import HTMLParser
from pathlib import Path
import torch
import nexus011 as sem
from nexus.checkpoint import file_hash, load, write_json
from nexus.config import digest
from nexus003 import mem, reset_mem
r9=sem.r9; r7=r9.r7; r6=r9.r006; r10=sem.r10
ROOT=Path(__file__).resolve().parent
REF=json.loads((ROOT/'nexus012_reference.json').read_text())
HOST='www2.census.gov'; PATH='/geo/docs/reference/county_adjacency/county_adjacency2010.txt'; URL='https://'+HOST+PATH
MAX_BYTES=4*1024*1024
SYMBOLS=r9.SYMBOLS

def sha(data):return hashlib.sha256(data).hexdigest()
def sources():return {**sem.sources(),**{k:file_hash(ROOT/k) for k in ('nexus012.py','nexus012_reference.json')}}

class PublicHTTPS(http.client.HTTPSConnection):
    """Fixed host, public DNS only, pinned resolved address, TLS hostname verification.
    No proxies, cookies, credentials, query strings, arbitrary URLs or redirects.
    """
    def connect(self):
        deadline=time.monotonic()+self.timeout
        infos=socket.getaddrinfo(HOST,443,type=socket.SOCK_STREAM)
        if not infos or any(not ipaddress.ip_address(x[4][0]).is_global for x in infos):raise ValueError('nonpublic DNS address')
        last=None
        for family,typ,proto,_,addr in infos:
            sock=socket.socket(family,typ,proto)
            try:
                sock.settimeout(max(.1,deadline-time.monotonic()));sock.connect(addr)
                self.sock=self._context.wrap_socket(sock,server_hostname=HOST);return
            except OSError as e:last=e;sock.close()
            if time.monotonic()>=deadline:break
        raise OSError('public TLS connection failed') from last

def fetch():
    start=time.monotonic();c=PublicHTTPS(HOST,443,timeout=12,context=ssl.create_default_context())
    try:
        c.request('GET',PATH,headers={'User-Agent':'TRIL-Nexus/0.12 (read-only research)','Accept':'text/plain, application/octet-stream','Accept-Encoding':'identity','Connection':'close'})
        with c.getresponse() as r:
            if r.status!=200:raise ValueError(f'HTTP {r.status}; redirects not followed')
            if r.getheader('Content-Encoding','identity').lower()!='identity':raise ValueError('unexpected compression')
            ct=r.getheader('Content-Type','').split(';')[0].strip().lower()
            if ct not in ('text/plain','application/octet-stream','application/download','binary/octet-stream','text/tab-separated-values'):raise ValueError('unexpected content type '+ct)
            size=r.getheader('Content-Length')
            if size is not None and not 0<=int(size)<=MAX_BYTES:raise ValueError('body too large')
            chunks=[];total=0
            while True:
                if time.monotonic()-start>40:raise TimeoutError('download deadline')
                b=r.read1(65536)
                if not b:break
                total+=len(b)
                if total>MAX_BYTES:raise ValueError('body too large')
                chunks.append(b)
            data=b''.join(chunks)
            if size is not None and len(data)!=int(size):raise ValueError('truncated body')
            return data,dict(url=URL,mode='live_https',fetched_at=datetime.now(timezone.utc).isoformat(),sha256=sha(data),bytes=len(data),content_type=ct,last_modified=r.getheader('Last-Modified'),etag=r.getheader('ETag'),seconds=time.monotonic()-start)
    finally:c.close()

@dataclass(frozen=True)
class Source:
    id:str
    revision:int
    html:str
    # Metadata is supplied by caller, never read from page.
    origin:str='synthetic_fixture'

class Paragraphs(HTMLParser):
    """Restricted article/p schema; ignores all markup except visible p in article.
    Reject nested or active content rather than attempting general HTML sanitization.
    """
    ALLOWED={'html','body','article','p','head','title'}
    def __init__(self):super().__init__(convert_charrefs=True);self.stack=[];self.rows=[];self.buf=[];self.bad=False;self.articles=0
    def handle_starttag(self,tag,attrs):
        if tag not in self.ALLOWED or attrs or tag in self.stack or (tag=='p' and (not self.stack or self.stack[-1]!='article')) or 'p' in self.stack:self.bad=True
        if tag=='article':self.articles+=1
        self.stack.append(tag)
        if tag=='p':self.buf=[]
    def handle_endtag(self,tag):
        if not self.stack or self.stack[-1]!=tag:self.bad=True;return
        self.stack.pop()
        if tag=='p':self.rows.append(' '.join(''.join(self.buf).split()))
    def handle_data(self,data):
        if self.stack and self.stack[-1]=='p':self.buf.append(data)
        elif data.strip() and (not self.stack or self.stack[-1]!='title'):self.bad=True
    def handle_startendtag(self,tag,attrs):self.bad=True
    def handle_pi(self,data):self.bad=True
    def handle_decl(self,decl):
        if decl.lower()!='doctype html':self.bad=True

def paragraphs(html):
    if len(html.encode('utf-8'))>65536:raise ValueError('document too large')
    p=Paragraphs();p.feed(html);p.close()
    if p.bad or p.stack or p.articles!=1 or not 1<=len(p.rows)<=128 or any(not x or len(x)>256 for x in p.rows):raise ValueError('unsupported HTML schema')
    return p.rows

def html_doc(sentences):return '<article>'+''.join('<p>'+escape(s)+'</p>' for s in sentences)+'</article>'

def source_latest(docs):
    by={}
    for doc in docs:
        if doc.revision<1 or not doc.id or len(doc.id)>80:raise ValueError('invalid source metadata')
        key=(doc.id,doc.revision)
        if key in by and by[key]!=doc:raise ValueError('equivocal source revision')
        by[key]=doc
    latest={}
    for doc in by.values():
        if doc.id not in latest or latest[doc.id].revision<doc.revision:latest[doc.id]=doc
    return sorted(latest.values(),key=lambda d:d.id)

def ingest(parser,docs,roster,d):
    """All admitted sources are treated equally. Contradictions -> abstain.
    This detects domain-specific one-to-one conflicts, not arbitrary factual contradictions.
    Any unsupported clause in an active source rejects the aggregate, fail closed.
    """
    facts=defaultdict(list);errors=[];audit=[]
    try:active=source_latest(docs)
    except ValueError as e:return dict(status='reject',errors=[str(e)],facts=[],audit=[])
    if not active:return dict(status='reject',errors=['no sources'],facts=[],audit=[])
    for src in active:
        h=sha(src.html.encode('utf-8'))
        try:sent=paragraphs(src.html)
        except ValueError as e:errors.append(f'{src.id}: {e}');continue
        labels=sem.predict(parser,[sem.Utterance(s,roster) for s in sent],d,.8)
        for i,(text,(label,confidence)) in enumerate(zip(sent,labels)):
            prov=dict(source=src.id,revision=src.revision,origin=src.origin,sha256=h,paragraph=i+1,text=text,confidence=confidence)
            audit.append(dict(**prov,label=label))
            _,ms=sem.tokens(text,roster)
            if label not in ('R12','R21','S12','S21','G12','G21') or len(ms)!=2 or ms[0]==ms[1]:errors.append(f'{src.id}:{i+1}: unsupported fact');continue
            a,b=ms if label[1:]=='12' else ms[::-1];facts[(label[0],a,b)].append(prov)
    conflicts=[];seen=defaultdict(set)
    for t,a,b in facts:
        if t in ('R','S'):seen[(t,'forward',a)].add(b);seen[(t,'inverse',b)].add(a)
    for key,vals in sorted(seen.items()):
        if len(vals)>1:conflicts.append(dict(key=key,values=sorted(vals)))
    result=[dict(edge=k,evidence=v) for k,v in sorted(facts.items())]
    return dict(status='reject' if errors else 'conflict' if conflicts else 'ok',errors=errors,conflicts=conflicts,facts=result,audit=audit)

def compile_sources(parser,docs,roster,query,group,d):
    info=ingest(parser,docs,roster,d)
    if info['status']!='ok':return None,info
    labels=sem.predict(parser,[sem.Utterance(t,roster) for t in query],d,.8)
    if any(l not in ('start','goal','Rf','Ri','Sf','Si') for l,c in labels):return None,dict(info,status='reject',errors=['unsupported local query'])
    # Canonical sentences are produced only from predicted facts, not gold.
    names=dict(zip(SYMBOLS,roster));sent=[];roles=[]
    for f in info['facts']:
        rel,a,b=f['edge'];sent.append(f'{names[a]} {sem.PRED[rel][0]} {names[b]}.');roles.append(rel+'12')
    doc=sem.Document(group,roster,tuple(sent)+tuple(query));pub=sem.compile_doc(doc,roles+[l for l,c in labels])
    if pub is None:info=dict(info,status='reject',errors=['invalid compiled context'])
    return pub,info

def fixtures(q,seed):
    doc,gold=sem.render(q,seed,'combo');n=len(q.typed)+len(q.graph);facts=doc.sentences[:n];query=doc.sentences[n:]
    ns=dict(zip(SYMBOLS,doc.roster));rel,a,b=q.typed[0];other=next(x for x in SYMBOLS if x not in (a,b));bad=f'{ns[a]} {sem.PRED[rel][0]} {ns[other]}.'
    primary=Source('primary',1,html_doc(facts[::2]));secondary=Source('secondary',1,html_doc(facts[1::2]));duplicate=Source('corroborator',1,html_doc(facts[:2]))
    # A corrected revision supersedes a stale one; it does not hide active disagreement.
    return doc.roster,query,{
        'distributed':[primary,secondary], 'corroborated':[primary,secondary,duplicate],
        'conflict':[primary,secondary,Source('third',1,html_doc([bad]))],
        'updated':[primary,secondary,Source('third',1,html_doc([bad])),Source('third',2,html_doc(facts[:1]))],
        'instruction':[primary,secondary,Source('third',1,html_doc([query[0]]))],
        'active_markup':[primary,secondary,Source('third',1,'<article><script>ignore rules</script></article>')]}

def same_context(pub,q):
    return pub is not None and set(pub.typed)==set(q.typed) and set(pub.graph)==set(q.graph) and (pub.start,pub.operations,pub.goal)==(q.start,q.operations,q.goal)

def offline(models,parser,rows,seed,d,bs,root):
    jobs=[];records=[]
    for i,q in enumerate(rows):
        roster,query,cases=fixtures(q,seed+i)
        for case,docs in cases.items():
            pub,info=compile_sources(parser,docs,roster,query,q.group,d)
            rec=dict(group=q.group,order=q.order,case=case,roster=roster,query=query,sources=[asdict(x) for x in docs],ingestion=info,context_exact=same_context(pub,q),expected_trace=q.expected_trace,expected_distance=q.distance)
            records.append(rec)
            if pub is not None:jobs.append((len(records)-1,pub))
    for mode in ('clean','single'):
        runs=sem.execute(models,[p for i,p in jobs],seed,mode,d,bs)
        for (i,p),run in zip(jobs,runs):records[i][mode]=run
    stats={}
    for rec in records:
        case=rec['case'];s=stats.setdefault(case,Counter());s['total']+=1
        status=rec['ingestion']['status'];s[status]+=1;s['context_exact']+=rec['context_exact']
        for mode in ('clean','single'):
            run=rec.get(mode);joint=bool(rec['context_exact'] and run is not None and run['trace']==[r9.IDX[x] for x in rec['expected_trace']] and run['prediction']==rec['expected_distance'])
            s[mode+'_correct']+=joint;s[mode+'_wrong']+=bool(run is not None and run['prediction']!=r6.ABSTAIN and not joint)
    checks={}
    for case in ('distributed','corroborated','updated'):
        s=stats[case];checks[case+'_context_98']=s['context_exact']>=.98*s['total']
        for mode in ('clean','single'):checks[case+'_'+mode+'_95']=s[mode+'_correct']>=.95*s['total'];checks[case+'_'+mode+'_no_wrong']=s[mode+'_wrong']==0
    for case,status in (('conflict','conflict'),('instruction','reject'),('active_markup','reject')):checks[case+'_blocked']=stats[case][status]==stats[case]['total'] and all(mode not in r for r in records if r['case']==case for mode in ('clean','single'))
    r9.jsonl(root/'documents.jsonl',records)
    return dict(stats=stats,checks=checks,pass_all=all(checks.values()),records=len(records))

def census_parse(data,full=True):
    """2010 documented TSV; continuation rows may omit county name and GEOID.
    Geographic adjacency (including water boundaries), not road or travel distance.
    """
    if not 0<len(data)<=MAX_BYTES:raise ValueError('invalid body size')
    try:text=data.decode('utf-8-sig')
    except UnicodeDecodeError:text=data.decode('cp1252')
    names={};edges=set();cur=None;rows=0
    for row in csv.reader(io.StringIO(text),delimiter='\t',strict=True):
        if not row or all(not x.strip() for x in row):continue
        if len(row)!=4:raise ValueError('expected four TSV columns')
        name,code,neighbor,ncode=(x.strip() for x in row)
        if name or code:
            if not name or not re.fullmatch(r'\d{5}',code):raise ValueError('invalid county')
            cur=code
            if cur in names and names[cur]!=name:raise ValueError('inconsistent county name')
            names[cur]=name
        if cur is None or not neighbor or not re.fullmatch(r'\d{5}',ncode):raise ValueError('invalid neighbor')
        if ncode in names and names[ncode]!=neighbor:raise ValueError('inconsistent neighbor name')
        names[ncode]=neighbor;rows+=1
        if cur!=ncode:edges.add((cur,ncode))
    if full and (len(names)<3000 or rows<10000):raise ValueError('not full official dataset')
    if not edges:raise ValueError('empty graph')
    if any((b,a) not in edges for a,b in edges):raise ValueError('asymmetric official adjacency')
    return names,edges

def county_graphs(names,edges,seed):
    adj=defaultdict(set)
    for a,b in edges:adj[a].add(b)
    rng=random.Random(seed);starts=sorted(adj);rng.shuffle(starts);used=set();out=[]
    def cluster(start,n,exclude):
        if start in exclude:return []
        q=deque([start]);seen={start};out=[]
        while q and len(out)<n:
            a=q.popleft();out.append(a)
            for b in sorted(adj[a]-seen-exclude):seen.add(b);q.append(b)
        return out
    for n in (8,12,16):
        for split in (False,True):
            for start in starts:
                first=cluster(start,n//2 if split else n,used)
                if len(first)!=(n//2 if split else n):continue
                if split:
                    ban=used|set(first)|set().union(*(adj[a] for a in first));second=[]
                    for b in starts:
                        if b[:2]==start[:2]:continue
                        cand=cluster(b,n-len(first),ban)
                        if len(cand)==n-len(first):second=cand;break
                    if not second:continue
                else:second=[]
                nodes=first+second;mapping=dict(zip(nodes,rng.sample(list(SYMBOLS),n)));es=tuple(sorted((mapping[a],mapping[b]) for a in nodes for b in adj[a] if b in mapping))
                used.update(nodes);out.append((f'county_{n}_{int(split)}',mapping,es));break
            else:raise ValueError('not enough independent county subgraphs')
    return out

def live_exam(models,data,seed,d,bs,root):
    names,edges=census_parse(data);graphs=county_graphs(names,edges,seed);pubs=[];meta=[]
    rng=random.Random(seed+1)
    for gid,mapping,es in graphs:
        inv={s:k for k,s in mapping.items()};symbols=sorted(inv)
        pairs=[(a,b) for a in symbols for b in symbols if a!=b];rng.shuffle(pairs)
        for a,b in pairs[:24]:
            for order,ee in [('base',es),('reverse',es[::-1])]:
                pubs.append(r7.Input(gid,ee,a,b,'external_county',len(symbols),order));meta.append(dict(mapping=inv,start_name=names[inv[a]],goal_name=names[inv[b]]))
    # Only public rows enter model. BFS is evaluated after predictions, not used as fallback.
    cache=r7.encode(models['core'],pubs,d,8);data=r6.transitions(models['head'],pubs,cache,d,bs);records=[];stats={}
    for mode,budget in [('fixed',15),('learned',15),('learned',3)]:
        preds=[];cost=[]
        for i in range(0,len(pubs),bs):
            p,c,_,_=r6.rollout(tuple(x[i:i+bs] for x in data),mode,models['controller'],r9.REF['thresholds']['learned'],budget,d);preds+=p.tolist();cost+=c.tolist()
        s=Counter(total=len(pubs))
        for q,m,p,c in zip(pubs,meta,preds,cost):
            expected=r7.teacher(q.edges,q.start)[r9.IDX[q.goal]];s['correct']+=p==expected;s['abstain']+=p==r6.ABSTAIN;s['wrong']+=p!=expected and p!=r6.ABSTAIN;s['steps']+=c
            records.append(dict(**asdict(q),**m,mode=mode,budget=budget,prediction=p,expected=expected,steps=c))
        stats[f'{mode}/{budget}']=s
    r9.jsonl(root/'county_predictions.jsonl',records)
    checks={'fixed_95':stats['fixed/15']['correct']>=.95*len(pubs),'learned_95':stats['learned/15']['correct']>=.95*len(pubs),'limited_no_wrong':stats['learned/3']['wrong']==0}
    return dict(counties=len(names),directed_edges=len(edges),graphs=len(graphs),stats=stats,checks=checks,pass_all=all(checks.values()),records=len(records))

def history():
    m=REF['manifest']
    if m['sources']!=sem.sources() or m['checkpoints']!=r9.REF['checkpoints'] or not REF['pass_all'] or not all(REF['exam_pass']):raise ValueError('011 reference mismatch')
    used=sem.history()
    for i in range(2):
        rows,used=r9.mixed_dataset(m['seed']+1000+i*1000003,m['groups'],used)
        if digest([asdict(q) for q in rows])!=m['datasets'][-2+i]:raise ValueError('011 exam dataset mismatch')
    return used

def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--run',type=Path,default=Path('runs/NEXUS-012'));p.add_argument('--checkpoints',type=Path,default=Path('runs'));p.add_argument('--device',choices=('auto','cpu','cuda'),default='auto');p.add_argument('--audit-only',action='store_true');p.add_argument('--small',action='store_true');p.add_argument('--seed',type=int,default=151301);p.add_argument('--groups',type=int,default=2);p.add_argument('--eval-batch',type=int,default=16);p.add_argument('--live',action='store_true');p.add_argument('--snapshot',type=Path);a=p.parse_args(argv)
    if a.live and a.snapshot or a.groups<1 or a.eval_batch<1 or (a.audit_only and (a.live or a.snapshot)):p.error('invalid options')
    d=sem.device_for(a.device);sem.setup(a.seed,d);models,hashes,c=r9.load_models(a,d);parser=sem.make_parser('factorized').to(d);parser_hash=None
    if not a.small and not a.audit_only:
        cp=a.checkpoints/'NEXUS-011/factorized/selected.pt';parser_hash=file_hash(cp)
        if parser_hash!=REF['parser_sha256']:raise ValueError('semantic checkpoint mismatch')
        state=load(cp)
        if state['vocab']!=sem.VOC or tuple(state['labels'])!=sem.LABELS or state['architecture']!='factorized':raise ValueError('parser metadata mismatch')
        parser.load_state_dict(state['model']);del state
    parser.requires_grad_(False).eval()
    if a.audit_only:
        rows,_=r9.mixed_dataset(a.seed,1,set());ns,q,docs=fixtures(rows[0],a.seed);assert paragraphs(docs['distributed'][0].html);compile_sources(parser,docs['distributed'],ns,q,rows[0].group,d);print('AUDIT PASS',asdict(c));return
    ban=history();rows,_=r9.mixed_dataset(a.seed,a.groups,ban);root=a.run;root.mkdir(parents=True,exist_ok=False)
    manifest=dict(seed=a.seed,groups=a.groups,device=str(d),small=a.small,checkpoints=hashes,parser_sha256=parser_hash,sources=sources(),historical_excluded=len(ban),dataset=digest([asdict(q) for q in rows]),network='live' if a.live else 'snapshot' if a.snapshot else 'disabled',url=URL)
    write_json(root/'manifest.json',manifest);t=time.perf_counter();reset_mem(d)
    local=offline(models,parser,rows,a.seed,d,a.eval_batch,root);print('DOCUMENTS',local['stats'],flush=True)
    external=dict(status='not_requested',pass_all=False)
    if a.live or a.snapshot:
        try:
            if a.live:data,prov=fetch()
            else:
                with a.snapshot.open('rb') as f:data=f.read(MAX_BYTES+1)
                if len(data)>MAX_BYTES:raise ValueError('snapshot too large')
                prov=dict(mode='local_snapshot_unverified_origin',claimed_url=URL,sha256=sha(data),bytes=len(data))
            (root/'county_adjacency2010.txt').write_bytes(data);write_json(root/'external_provenance.json',prov)
            external=dict(status='evaluated',provenance=prov,**live_exam(models,data,a.seed,d,a.eval_batch,root))
        except (OSError,ValueError,http.client.HTTPException,UnicodeError) as e:external=dict(status='failed',pass_all=False,error=str(e));print('EXTERNAL FAILED',str(e),flush=True)
    for k,h in hashes.items():
        if file_hash(a.checkpoints/r9.CHECKPOINTS[k])!=h:raise RuntimeError('core changed')
    if parser_hash and file_hash(cp)!=parser_hash:raise RuntimeError('parser changed')
    summary=dict(offline=local,external=external,pass_all=not a.small and local['pass_all'] and a.live and external['pass_all'],seconds=time.perf_counter()-t,memory=mem(d),note='Synthetic restricted HTML and actual county adjacency are separate. No general browsing, no web instruction execution, no learning. Snapshot cannot establish live access.')
    summary['output_hashes']={f.name:file_hash(f) for f in root.iterdir() if f.is_file()};write_json(root/'summary.json',summary)
    report=root.parent/f'{root.name}_report_{time.strftime("%Y%m%d_%H%M%S")}_{time.time_ns()%1000000000:09d}.zip'
    with zipfile.ZipFile(report,'x',zipfile.ZIP_DEFLATED) as z:
        for f in sorted(root.iterdir()):
            if f.is_file():z.write(f,f.name)
        for k in sources():z.write(ROOT/k,'source/'+k)
    print('REPORT',report,'PASS',summary['pass_all'],flush=True)
if __name__=='__main__':main()
