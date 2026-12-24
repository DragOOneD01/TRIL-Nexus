"""NEXUS-015I — bounded autonomous source discovery for formal naturals.
Run from TRIL-Nexus. Only public, authorized publisher catalogues are queried.
No fixed source file URL, no downloaded code execution, no model changes.
Source ranking is deterministic; the existing HLR/VM evaluates procedures.
A separate grader runs after freezing the acquired memory. No automatic promotion.
"""
import argparse, copy, hashlib, http.client, ipaddress, json, math, random, re, socket, ssl, time, traceback, zipfile
from pathlib import Path
from types import SimpleNamespace
from urllib.parse import quote, urlencode
import nexus015g as g
import nexus015h as h
import nexus015c as c
import nexus015f as f

CHECK=c.require
SEED=150901
DOMAIN='formal natural number operations (Coq/Rocq definitions)'
# Human-authorized publishers and supported formal language, not source URLs.
PUBLISHERS=('rocq-prover',)
API_HOST='api.github.com'
MAX_FILE=256*1024
HEX=re.compile(r'[0-9a-f]{40}\Z')
REPO=re.compile(r'[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+\Z')

class PublicAPI(http.client.HTTPSConnection):
    def connect(self):
        infos=socket.getaddrinfo(API_HOST,443,type=socket.SOCK_STREAM)
        if not infos or any(not ipaddress.ip_address(x[4][0]).is_global or ipaddress.ip_address(x[4][0]).is_multicast for x in infos):raise g.Blocked('nonpublic DNS')
        deadline=time.monotonic()+self.timeout
        for family,typ,proto,_,addr in infos:
            sock=socket.socket(family,typ,proto)
            try:
                sock.settimeout(max(.1,deadline-time.monotonic()));sock.connect(addr)
                self.sock=self._context.wrap_socket(sock,server_hostname=API_HOST);return
            except OSError:sock.close()
            if time.monotonic()>=deadline:break
        raise OSError('public TLS connection failed')

class Network:
    def __init__(self,run,budget):self.run=run;self.budget=budget;self.calls=0;self.trace=[]
    def charge(self):
        if self.calls>=self.budget:raise g.Blocked('network budget exhausted')
        self.calls+=1
    def api(self,path):
        CHECK(path.startswith(('/search/repositories?','/repos/')) and '\r' not in path and '\n' not in path,'invalid API path')
        self.charge();event={'kind':'API','path':path,'status':'ERROR'};self.trace.append(event)
        con=PublicAPI(API_HOST,443,timeout=12,context=ssl.create_default_context());start=time.monotonic()
        try:
            con.request('GET',path,headers={'User-Agent':'TRIL-Nexus/015I public read-only research','Accept':'application/vnd.github+json','Accept-Encoding':'identity','X-GitHub-Api-Version':'2022-11-28','Connection':'close'})
            with con.getresponse() as r:
                event['http_status']=r.status;event['rate_remaining']=r.getheader('X-RateLimit-Remaining')
                if r.status!=200:raise g.Blocked('GitHub API HTTP '+str(r.status))
                if r.getheader('Content-Encoding','identity').lower()!='identity' or 'json' not in r.getheader('Content-Type','').lower():raise g.Blocked('unexpected API encoding/type')
                raw=bytearray()
                while True:
                    if time.monotonic()-start>40:raise g.Blocked('API deadline')
                    x=r.read1(65536)
                    if not x:break
                    raw.extend(x)
                    if len(raw)>8*1024*1024:raise g.Blocked('API response too large')
                data=json.loads(raw);event.update(status='OK',bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())
                return data
        except Exception as exc:event['error']=str(exc);raise
        finally:con.close()
    def raw(self,entry):
        import nexus013a as acq
        validate_entry(entry);self.charge();key='015i-source';path='/'+entry['repo']+'/'+entry['commit']+'/'+entry['path'];event={'kind':'FETCH','path':path,'status':'ERROR'};self.trace.append(event)
        CHECK(acq.HOST=='raw.githubusercontent.com','013A host mismatch');old=acq.CATALOG.copy();acq.CATALOG[key]=(path,entry['repo']+' '+entry['path'],'text')
        try:
            data,meta=acq.fetch(key);verify_blob(entry,data);event.update(status='OK',sha256=hashlib.sha256(data).hexdigest(),bytes=len(data));return data,meta
        except Exception as exc:event['error']=str(exc);raise
        finally:acq.CATALOG.clear();acq.CATALOG.update(old)

def authorized(repo):
    return isinstance(repo,str) and REPO.fullmatch(repo) is not None and repo.split('/')[0].lower() in PUBLISHERS and all(x not in ('.','..') for x in repo.split('/'))

def safe_path(path):
    return isinstance(path,str) and len(path)<=400 and re.fullmatch(r'[A-Za-z0-9_./-]+',path) is not None and all(x not in ('','.','..') for x in path.split('/')) and path.endswith('.v')

def validate_entry(e):
    CHECK(authorized(e['repo']) and safe_path(e['path']) and HEX.fullmatch(e['commit']) and HEX.fullmatch(e['blob']) and type(e['size']) is int and 0<e['size']<=MAX_FILE,'source outside policy')

def verify_blob(e,data):
    validate_entry(e)
    if len(data)!=e['size'] or hashlib.sha1(b'blob '+str(len(data)).encode()+b'\0'+data).hexdigest()!=e['blob']:raise g.Blocked('source blob integrity mismatch')

def repo_score(x):
    s=(x.get('name','')+' '+(x.get('description') or '')).lower()
    return (5*int('theorem prover' in s or 'proof assistant' in s)+4*int('standard library' in s)+2*int('core' in s)+int('rocq' in s),x.get('stargazers_count',0))

def path_score(path):
    # Lexical domain mapping (not a file address). Prefer small formal
    # definitions of natural numbers; keep lower-ranked alternatives visible.
    stem=path.rsplit('/',1)[-1][:-2].lower();parts=path.lower().split('/')
    if any(x in ('test','tests','test-suite','bench','benchmarks','examples') for x in parts):return 0
    if not any(t in stem for t in ('nat','peano','arith','number')):return 0
    return 1+10*int(stem in ('nat','naturals','natural'))+4*int('init' in parts)+3*int('corelib' in parts)+2*int('theories' in parts)

def discover(net,max_repos,max_sources):
    queries=[];repos={};errors=[];inventory=[]
    for owner in PUBLISHERS:
        q='org:'+owner+' archived:false fork:false';queries.append(q)
        try:
            data=net.api('/search/repositories?'+urlencode({'q':q,'sort':'stars','order':'desc','per_page':30}));items=data.get('items',[])
            if data.get('incomplete_results'):errors.append('incomplete repository search '+owner)
            for x in items:
                name=x.get('full_name');branch=x.get('default_branch')
                if authorized(name) and not x.get('private') and not x.get('archived') and isinstance(branch,str) and 0<len(branch)<=200 and repo_score(x)[0]>0:repos[name]=x
        except Exception as exc:errors.append(str(exc))
    ranked=sorted(repos.values(),key=lambda x:(-repo_score(x)[0],-repo_score(x)[1],x['full_name']))
    for repo in ranked[:max_repos]:
        name=repo['full_name']
        try:
            commit=net.api('/repos/'+name+'/commits/'+quote(repo['default_branch'],safe=''))['sha']
            CHECK(isinstance(commit,str) and HEX.fullmatch(commit),'invalid commit id')
            tree=net.api('/repos/'+name+'/git/trees/'+commit+'?recursive=1')
            if tree.get('truncated'):errors.append('truncated tree '+name)
            for x in tree.get('tree',[]):
                path=x.get('path');size=x.get('size');blob=x.get('sha')
                if x.get('type')!='blob' or x.get('mode') not in ('100644','100755') or not safe_path(path) or type(size) is not int or not 0<size<=MAX_FILE or not isinstance(blob,str) or not HEX.fullmatch(blob):continue
                score=path_score(path)
                if score:inventory.append(dict(repo=name,commit=commit,path=path,blob=blob,size=size,path_score=score,repo_score=repo_score(repo)[0]))
        except Exception as exc:errors.append(name+': '+str(exc))
    inventory.sort(key=lambda x:(-x['path_score'],-x['repo_score'],x['size'],x['repo'],x['path']))
    # Diversify candidate sources before filling the remaining budget.
    selected=[];seen=set()
    for e in inventory:
        if e['repo'] not in seen and len(selected)<max_sources:selected.append(e);seen.add(e['repo'])
    for e in inventory:
        if len(selected)>=max_sources:break
        if e not in selected:selected.append(e)
    return selected,dict(domain=DOMAIN,publishers=PUBLISHERS,queries=queries,repository_candidates=[{'repo':x['full_name'],'score':repo_score(x)[0]} for x in ranked],eligible_files=len(inventory),file_inventory=inventory,selected_for_inspection=selected,errors=errors)

def make_library(data):
    lib=g.Library(None);lib.source_hash=hashlib.sha256(data).hexdigest();lib.index=g.source_index(data.decode('utf-8-sig'));return lib

def same(a,b):
    return all(c.digest(a[k])==c.digest(b[k]) for k in ('params','ast','dependencies'))

def bound_vars(p):
    if p[0]=='bind':return {p[1]}-{ '_'}
    if p[0]=='succ':return bound_vars(p[1])
    return set()

def scoped(ast,env):
    kind=ast[0]
    if kind=='var':return ast[1] in env
    if kind=='num':return True
    if kind=='call':return all(scoped(x,env) for x in ast[2])
    if kind=='match':return all(scoped(x,env) for x in ast[1]) and all(scoped(body,env|set().union(*(bound_vars(p) for p in ps))) for ps,body in ast[2])
    return False

def closure(lib,name,prior):
    trial={};lib.import_def(name,trial)
    for k,v in trial.items():
        if not scoped(v['ast'],set(v['params'])):raise g.Blocked('free/unsupported variable '+k)
        if k in prior and not same(prior[k],v):raise g.Blocked('conflicting definition '+k)
    return trial

def inspect_sources(net,entries,prior,old_hashes,run):
    usable=[];ledger=[]
    for e in entries:
        item=dict(e,status='REJECTED');ledger.append(item)
        try:
            data,meta=net.raw(e);verify_blob(e,data);digest=hashlib.sha256(data).hexdigest();item.update(source_sha256=digest,provenance=meta)
            header=data[:4096].decode('utf-8','replace').lower()
            # Current domain policy accepts only the explicit LGPL header of
            # the official formal library; a missing license is not inferred.
            if 'lesser general public license' not in header:raise g.Blocked('explicit supported source license absent')
            lib=make_library(data);decls,nt,arity=lib.index
            item.update(license='LGPL (explicit source header; see upstream LICENSE)',indexed=len(decls),previous_snapshot=digest in old_hashes,goals=[],rejected_goals={})
            # Every source-declared named function with one or two positional
            # arguments is a potential goal; no arithmetic answer map here.
            for name,d in decls.items():
                if len(d['params']) not in (1,2) or name in prior or name in g.PRIMS:continue
                try:
                    cl=closure(lib,name,prior)
                    item['goals'].append(dict(name=name,arity=len(d['params']),dependencies=cl[name]['dependencies'],new_closure=sorted(set(cl)-set(prior))))
                except (g.Blocked,RecursionError,ValueError,KeyError) as exc:item['rejected_goals'][name]=str(exc)
            item['status']='ELIGIBLE' if item['goals'] else 'NO_COMPATIBLE_NEW_GOALS'
            # Local immutable snapshot, not an executable file.
            if run is not None:(run/'sources'/ (digest+'.snapshot')).write_bytes(data)
            if item['goals']:usable.append((item,lib))
        except Exception as exc:item['error']=str(exc)
    # Prefer new usable knowledge, then novel source bytes, then relevance.
    usable.sort(key=lambda t:(-len(t[0]['goals']),t[0]['previous_snapshot'],-t[0]['path_score'],t[0]['repo'],t[0]['path']))
    return usable,ledger

def call(name,args,mem,select,limit,seconds):
    try:
        ans,steps=g.VM(mem,select,limit,seconds).run(('call',name,[('num',x) for x in args]));return dict(answer=ans if type(ans) is int else None,steps=steps)
    except g.Blocked as exc:return dict(answer=None,reason=str(exc))

def probes(arity):return [(0,),(1,),(3,),(5,)] if arity==1 else [(0,1),(1,0),(2,3),(4,2)]

def study(usable,prior,select,budget,limit,seconds):
    mem=copy.deepcopy(prior);trace=[];attempts=0;observed={};learned_sources=set()
    for item,lib in usable:
        for goal in sorted(item['goals'],key=lambda x:(len(x['new_closure']),x['name'])):
            name=goal['name'];arity=goal['arity'];observed.setdefault(name,arity)
            if name in mem:continue
            if attempts>=budget:continue
            attempts+=1;event=dict(goal=name,source_sha256=lib.source_hash,source=item['repo']+'/'+item['path'],status='BLOCKED',probes=[]);trace.append(event)
            try:
                cl=closure(lib,name,mem);candidate=copy.deepcopy(mem);candidate.update({k:v for k,v in cl.items() if k not in candidate})
                # Readiness tests have no expected answer or grade. A later
                # independent exam is responsible for validating competence.
                for args in probes(arity):event['probes'].append(dict(args=args,before=call(name,args,mem,select,limit,seconds),after=call(name,args,candidate,select,limit,seconds)))
                if all(x['after']['answer'] is not None for x in event['probes']):
                    event.update(status='STORED',added=sorted(set(candidate)-set(mem)));mem=candidate;learned_sources.add(lib.source_hash)
                else:event['error']='unresolved study probes'
            except (g.Blocked,RecursionError,KeyError,ValueError) as exc:event['error']=str(exc)
    return mem,dict(attempts=attempts,budget=budget,trace=trace,discovered_goals=observed,learned_source_hashes=sorted(learned_sources),unstudied_or_blocked=sorted(set(observed)-set(mem)),readiness_is_not_mastery=True)

# INDEPENDENT EXAM HARNESS ONLY. These names and reference operations are not
# consulted by discovery, source ranking, closure building or study. The
# complete fixed assessment scope counts absent/unlearned skills as failures.
def examination(seed,per):
    rng=random.Random(seed);rows=[]
    for name in ('pred','double','min','max','gcd','square','sqrt','log2','div2','tail_add','tail_mul'):
        n=2 if name in ('min','max','gcd','tail_add','tail_mul') else 1
        pool=[(x,) for x in range(2,81) if (x,) not in probes(1)] if n==1 else [(x,y) for x in range(1,21) for y in range(1,21) if (x,y) not in probes(2)]
        rng.shuffle(pool);rows.extend(dict(goal=name,args=args) for args in pool[:per])
    rng.shuffle(rows);return rows

def grade_value(name,args):
    x=args[0]
    if name=='pred':return max(0,x-1)
    if name=='double':return 2*x
    if name=='square':return x*x
    if name=='sqrt':return math.isqrt(x)
    if name=='log2':return max(0,x.bit_length()-1)
    if name=='div2':return x//2
    y=args[1]
    if name=='min':return min(x,y)
    if name=='max':return max(x,y)
    if name=='gcd':return math.gcd(x,y)
    if name=='tail_add':return x+y
    if name=='tail_mul':return x*y
    raise ValueError('ungraded function')

def grade(rows,arm):
    return dict(total=len(rows),correct=sum(x[arm]['answer']==x['expected'] for x in rows),wrong=sum(x[arm]['answer'] is not None and x[arm]['answer']!=x['expected'] for x in rows),abstain=sum(x[arm]['answer'] is None for x in rows))

def self_test():
    tests=[]
    def test(name,ok):CHECK(ok,'self-test: '+name);tests.append(name)
    raw=b'(* GNU Lesser General Public License Version 2.1 *)\nFixpoint walk a b := match a with | O => b | S k => S (walk k b) end.\nDefinition twofold n := walk n n.\nDefinition invalid n := mystery.\n'
    other=b'(* GNU Lesser General Public License Version 2.1 *)\nDefinition dummy n := missing.\n'
    def ent(path,buf):return dict(repo='rocq-prover/example',path=path,commit='a'*40,blob=hashlib.sha1(b'blob '+str(len(buf)).encode()+b'\0'+buf).hexdigest(),size=len(buf),path_score=15,repo_score=5)
    e=ent('theories/Init/Nat.v',raw);e2=ent('theories/OtherNat.v',other)
    class Mock:
        def api(self,path):
            if path.startswith('/search/'):return {'items':[dict(full_name='rocq-prover/example',name='example',description='proof assistant',default_branch='main',stargazers_count=10),dict(full_name='untrusted/example',name='example',description='proof assistant',default_branch='main')]}
            if '/commits/' in path:return {'sha':'a'*40}
            return {'tree':[dict(type='blob',mode='100644',path=x['path'],sha=x['blob'],size=x['size']) for x in (e,e2)]+[dict(type='blob',mode='120000',path='Nat.v',sha='a'*40,size=12)]}
        def raw(self,e):return (raw if e['path'].endswith('/Nat.v') else other),{'mode':'fixture'}
    mock=Mock();entries,inventory=discover(mock,2,4)
    test('discovery from live-shaped catalogue, no file URL',len(entries)==2 and len(inventory['repository_candidates'])==1)
    test('publisher boundary',not authorized('evil/example'))
    test('path traversal rejected',not safe_path('theories/../Nat.v'))
    test('domain ranking',path_score(e['path'])>path_score(e2['path']))
    try:verify_blob(e,raw+b'x');raise AssertionError('bad blob accepted')
    except g.Blocked:tests.append('corrupt blob rejected')
    usable,ledger=inspect_sources(mock,entries,{},set(),None)
    test('source comparison and rejection',len(usable)==1 and len(ledger)==2)
    test('discover named functions',set(x['name'] for x in usable[0][0]['goals'])=={'walk','twofold'})
    test('free variable rejected','invalid' in usable[0][0]['rejected_goals'])
    mem,r=study(usable,{},g.Selector(),10,10000,1)
    test('acquired from selected source',set(mem)=={'walk','twofold'})
    test('transfer',call('twofold',(8,),mem,g.Selector(),10000,1)['answer']==16)
    test('no knowledge before acquisition',call('twofold',(8,),{},g.Selector(),10000,1)['answer'] is None)
    test('ablation',call('twofold',(8,),mem,g.Selector(lambda m:[tuple(-1 for _ in row) for row in m]),10000,1)['answer'] is None)
    test('budget',study(usable,{},g.Selector(),0,10000,1)[1]['attempts']==0)
    test('prior immutable',c.digest(mem)==c.digest(study(usable,mem,g.Selector(),10,10000,1)[0]))
    conflict=make_library(raw.replace(b'walk n n',b'walk n O'))
    try:closure(conflict,'twofold',mem);raise AssertionError('conflict accepted')
    except g.Blocked:tests.append('conflicting existing definition rejected')
    exam=examination(SEED,8);test('exam independent of source inventory',len(exam)==88 and all(x['args'] not in probes(len(x['args'])) for x in exam))
    print('SELF-TEST',len(tests),'PASS (mock catalogue, symbolic transitions)',flush=True);return tests

def run(a,r):
    import nexus012r6 as m,nexus011 as lang,nexus014dr2 as dr
    from nexus.learning import setup,device_for
    device=device_for(a.device);setup(SEED,device,threads=a.threads)
    prev=c.read(a.previous/'summary.json');mp=a.previous/'formal_memory.json';np=a.previous/'notation_map.json'
    CHECK(prev['status']=='SYSTEM_CURRICULUM_DISCOVERY_PASS' and all(prev['gates'].values()) and prev['protected_unchanged'],'015H not validated')
    CHECK(c.sha(mp)==prev['memory_sha256'] and c.sha(np)==prev['notation_sha256'],'015H memory mismatch')
    protected=dict(prev['protected_after'])
    for p in (a.previous/'summary.json',mp,np,a.previous/'source.snapshot',a.previous/'source_provenance.json',a.previous/'curriculum.json',Path(h.__file__),Path(g.__file__),Path(c.__file__),Path(f.__file__)):
        if str(p) in protected:CHECK(c.sha(p)==protected[str(p)],'protected hash mismatch: '+str(p))
        protected[str(p)]=c.sha(p)
    CHECK(c.sha(a.previous/'source.snapshot')==prev['acquisition_trace'][0]['sha256'],'015H source mismatch')
    CHECK(c.sha(a.previous/'curriculum.json')==prev['curriculum_sha256'],'015H curriculum mismatch')
    CHECK(all(Path(p).is_file() and c.sha(p)==v for p,v in protected.items()),'protected state changed');r['protected_before']=protected
    prior=c.read(mp);nt=c.read(np);h.verify_prior(make_library((a.previous/'source.snapshot').read_bytes()),prior)
    cp=a.checkpoints/'NEXUS-014DR2'/'selected.pt';dr2=c.read(cp.parent/'summary.json');CHECK(dr2['global_promotion'] and c.sha(cp)==dr2['candidate_sha256'],'DR2 checkpoint not promoted')
    r9=m.r.r9;models,_,_=r9.load_models(SimpleNamespace(small=False,audit_only=False,checkpoints=a.checkpoints),device);core=c.tensor_hash(models['core']);parser=dr.load_candidate(cp,device);old=dr.c.old_rows(lang);control,_=dr.rows_for(lang,[q for v in old for q in v])
    def history():
        x=c.history_probe(a,m,models,device);return {k:x[k] for k in ('total','matches')}
    r['history_before']=history();r['dr2_before']=c.dr2_probe(a,m,models,parser,lang,dr,control,device)
    CHECK(r['history_before']['matches']==r['history_before']['total'] and r['dr2_before']['correct']==82 and r['dr2_before']['documents']==23,'historical baseline mismatch')
    def solve(mask):
        ed,cs,gs,size=g.graph_for_mask(mask,SEED+int(c.digest(mask)[:8],16));jobs=[m.r.r7.Input('formal-branch',ed,x,y,'epistemic',size,'base') for x in cs for y in gs];out=dr.cr1.neural_solve(m,models,jobs,device,a.eval_batch)
        return [tuple(out[i:i+len(gs)]) for i in range(0,len(out),len(gs))]
    select=g.Selector(solve);symbol=g.Selector();net=Network(a.run,a.network_budget);r['network_trace']=net.trace
    entries,inventory=discover(net,a.repositories,a.sources);r['discovery']=inventory;print('DISCOVERY',len(entries),'candidate files',flush=True)
    (a.run/'sources').mkdir();usable,ledger=inspect_sources(net,entries,prior,{v['source_sha256'] for v in prior.values()},a.run);r['sources']=ledger
    c.write(a.run/'source_catalog.json',dict(discovery=inventory,sources=ledger,network_trace=net.trace))
    if not usable:
        r.update(status='SOURCE_DISCOVERY_BLOCKED',blocker='No compatible licensed source found within policy and budget; no fallback to old URL.');return
    mem,study_result=study(usable,prior,select,a.study_budget,a.steps,a.seconds_per_item);r['study']=study_result;r['new_definitions']=sorted(set(mem)-set(prior));print('STUDY',r['new_definitions'],flush=True)
    # Freeze acquired candidate prior to any examination or reference answers.
    out=a.run/'formal_memory.json';c.write(out,mem);mh=c.sha(out);mem=c.read(out);r['memory_sha256']=mh
    nm=a.run/'notation_map.json';c.write(nm,nt);nh=c.sha(nm);r['notation_sha256']=nh
    c.write(a.run/'study.json',study_result);sh=c.sha(a.run/'study.json');catalog_hash=c.sha(a.run/'source_catalog.json')
    snapshots={str(p):c.sha(p) for p in (a.run/'sources').glob('*.snapshot')}
    rows=examination(a.exam_seed,a.per_goal);nohlr=g.Selector(lambda mask:[tuple(-1 for _ in row) for row in mask]);arms=('before','integrated','symbolic_control','no_hlr')
    for i,x in enumerate(rows):
        for arm,mm,ss in [('before',prior,select),('integrated',mem,select),('symbolic_control',mem,symbol),('no_hlr',mem,nohlr)]:x[arm]=call(x['goal'],x['args'],mm,ss,a.steps,a.seconds_per_item)
        print('EXAM',i+1,len(rows),x['goal'],x['args'],flush=True)
    for x in rows:x['expected']=grade_value(x['goal'],x['args'])
    r['exam_details']=rows;r['exam']={arm:grade(rows,arm) for arm in arms};r['by_goal']={name:{arm:grade([x for x in rows if x['goal']==name],arm) for arm in arms} for name in sorted({x['goal'] for x in rows})}
    r['unexamined_new_definitions']=sorted(set(r['new_definitions'])-set(r['by_goal']))
    # Replay every previous formal-math item, plus the same historical neural
    # and procedural retention suites used in 015H. No old grade used in study.
    replays=[]
    for i,item in enumerate(prev['math_retention_details']+prev['fresh_exam_details']):
        q=item['expr'];z=g.attempt(q,mem,select,nt,a.steps,a.seconds_per_item);replays.append(dict(expr=q,integrated=z,expected=item['expected'],old_answer=item['integrated']['answer']));print('RETENTION MATH',i+1,len(prev['math_retention_details'])+len(prev['fresh_exam_details']),flush=True)
    r['math_retention_details']=replays;r['math_retention']=h.grade(replays,'integrated');r['math_lost_correct']=sum(x['old_answer']==x['expected'] and x['integrated']['answer']!=x['expected'] for x in replays)
    pf=a.checkpoints/'NEXUS-015F-PREREQUISITE-DISCOVERY';pfs=c.read(pf/'summary.json');fm=pf/'adaptive_memory.json';CHECK(c.sha(fm)==pfs['memory_sha256']['adaptive'],'015F memory mismatch');retained=c.read(fm)
    for stage,dirname,field in [('015d','NEXUS-015D-PROCEDURAL-ACQUISITION','after'),('015e','NEXUS-015E-HIERARCHICAL-LEARNING','hierarchical'),('015f','NEXUS-015F-PREREQUISITE-DISCOVERY','adaptive')]:
        p=c.read(a.checkpoints/dirname/'summary.json');r[stage+'_retention']=f.replay(p['details'],r9,models,device,a.eval_batch,retained,field)
    r['history_after']=history();r['dr2_after']=c.dr2_probe(a,m,models,parser,lang,dr,control,device)
    r['hlr_trace']=select.trace;r['hlr_calls']=select.calls;r['hlr_unique_patterns']=len(select.cache)
    r['new_source_bytes']=bool(set(study_result['learned_source_hashes'])-{v['source_sha256'] for v in prior.values()})
    r['gates']=dict(discovered_live_source=bool(study_result['learned_source_hashes']),prior_preserved=all(c.digest(mem.get(k))==c.digest(v) for k,v in prior.items()),new_knowledge_gain=r['exam']['integrated']['correct']>r['exam']['before']['correct'],integrated_mastery=all(x['integrated']['correct']/x['integrated']['total']>=a.mastery for x in r['by_goal'].values()),no_wrong_accept=r['exam']['integrated']['wrong']==r['math_retention']['wrong']==0,memory_frozen=c.sha(out)==mh and c.sha(nm)==nh and c.sha(a.run/'study.json')==sh and c.sha(a.run/'source_catalog.json')==catalog_hash and all(c.sha(p)==v for p,v in snapshots.items()),retention=r['math_lost_correct']==0 and r['history_before']==r['history_after'] and r['dr2_before']==r['dr2_after'] and all(r[k]['matches']==r[k]['total'] for k in ('015d_retention','015e_retention','015f_retention')) and c.tensor_hash(models['core'])==core)
    r['status']='SYSTEM_SOURCE_DISCOVERY_PASS' if all(r['gates'].values()) else 'SYSTEM_SOURCE_DISCOVERY_PARTIAL';print('EXAM',r['exam'],'GATES',r['gates'],flush=True)

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--run',type=Path,default=Path('runs/NEXUS-015I-SOURCE-DISCOVERY'));p.add_argument('--previous',type=Path,default=Path('runs/NEXUS-015H-CURRICULUM-DISCOVERY'));p.add_argument('--checkpoints',type=Path,default=Path('runs'));p.add_argument('--device',choices=('cpu','cuda','auto'),default='cpu');p.add_argument('--threads',type=int,default=4);p.add_argument('--eval-batch',type=int,default=12);p.add_argument('--history-cases',type=int,default=8);p.add_argument('--steps',type=int,default=4000000);p.add_argument('--seconds-per-item',type=float,default=15);p.add_argument('--repositories',type=int,default=3);p.add_argument('--sources',type=int,default=6);p.add_argument('--network-budget',type=int,default=16);p.add_argument('--study-budget',type=int,default=24);p.add_argument('--per-goal',type=int,default=12);p.add_argument('--mastery',type=float,default=.90);p.add_argument('--exam-seed',type=int,default=150919);p.add_argument('--self-test',action='store_true');a=p.parse_args();tests=self_test()
    if a.self_test:return
    CHECK(1<=a.threads<=16 and 1<=a.eval_batch<=32 and 1<=a.history_cases<=64 and 1000<=a.steps<=30000000 and 1<=a.seconds_per_item<=60 and 1<=a.repositories<=4 and 1<=a.sources<=8 and 1<=a.network_budget<=24 and 1<=a.study_budget<=48 and 1<=a.per_goal<=24 and .9<=a.mastery<=1,'invalid budget');a.run.mkdir(parents=True,exist_ok=False);t=time.perf_counter()
    r=dict(stage='NEXUS-015I',status='BLOCKED',new_parameters=0,weight_updates=0,self_tests=tests,limits=['Human-selected domain, formal language, trusted publisher policy and fixed external exam scope. No fixed source-file URL or unrestricted web search.','Public GitHub metadata search and deterministic source ranking, not neural internet browsing. New revision of the same upstream library is not independent source corroboration.','Existing 015G VM and parser, named one/two-argument definitions; unsupported syntax and unexamined definitions are reported.','Source trust/integrity and executable probes are not proofs of mathematical correctness. HLR evaluates procedure branches; symbolic control and ablation are diagnostic only.','No automatic production promotion or individual component graduation.'])
    try:run(a,r)
    except Exception as exc:r.update(status='ERROR',error=str(exc),traceback=traceback.format_exc());print(r['traceback'],flush=True)
    finally:
        if 'protected_before' in r:
            r['protected_after']={p:c.sha(p) if Path(p).is_file() else None for p in r['protected_before']};r['protected_unchanged']=r['protected_before']==r['protected_after']
            if not r['protected_unchanged']:r['status']='INTEGRITY_FAILURE'
        r['seconds']=time.perf_counter()-t;c.write(a.run/'summary.json',r);out=a.run.parent/(a.run.name+'_report_'+str(time.time_ns())+'.zip')
        with zipfile.ZipFile(out,'x',zipfile.ZIP_DEFLATED) as z:
            z.write(a.run/'summary.json','summary.json');z.write(Path(__file__),'source/'+Path(__file__).name)
            for k in ('formal_memory.json','notation_map.json','study.json','source_catalog.json'):
                if (a.run/k).is_file():z.write(a.run/k,k)
        print(r['status'],'REPORT',out,flush=True)
    if r['status'] in ('ERROR','INTEGRITY_FAILURE'):raise SystemExit(1)
if __name__=='__main__':main()
