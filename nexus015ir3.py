"""015IR3: global versioned evidence, adaptive existence investigation, human console.
No training. Reuse 010 Journal/Index, 012R3/R5/R6, 013A transport, 015IR2 and Academy.
Global logical aggregation of local verified OR queries, not a joint probabilistic model.
Run from TRIL-Nexus. --interactive is read-only and can run independently of IR3.
"""
import argparse, copy, hashlib, json, random, re, time, traceback, zipfile
from pathlib import Path
from types import SimpleNamespace
import nexus015ir2 as ir
b,i,g,h,c,f=ir.b,ir.i,ir.g,ir.h,ir.c,ir.f
CHECK=c.require
POS,NEG,UNKNOWN=3,16,-1

def ident(scope,source):return c.digest([scope,source])
def bipolar(rid):return tuple(1 if byte & (1<<bit) else -1 for byte in bytes.fromhex(rid[:32]) for bit in range(8))

class EvidenceMemory:
    """010 original revision journal and complete-key lookup; no fuzzy authority.
    Opaque metadata payload in 010's tuple fields, not fabricated graph evidence.
    Scope includes predicate and immutable starting memory/interpreter identity.
    """
    def __init__(self,mod,journal=None):self.mod=mod;self.j=journal if journal is not None else mod.Journal()
    def lookup(self,scope,source):
        rid=ident(scope,source);key=bipolar(rid);rows=self.j.active()
        if len(rows)>=2:r=self.mod.Index(rows).exact_get(key)
        else:r=next((x for x in rows if x.key==key),None)
        if r is None:return [],None,False
        CHECK(r.id==rid and r.graph==(('scope',scope),('source',source)),'identity collision or corrupt metadata')
        events=[(None if x[0]=='?' else int(x[0]),x[1]) for x in r.typed]
        CHECK(all(v in (None,2,16) for v,_ in events),'bad evidence value')
        known={v for v,_ in events if v is not None};return events,next(iter(known)) if len(known)==1 else None,len(known)>1
    def record(self,scope,source,value,status):
        CHECK(value in (None,2,16) and isinstance(status,str),'bad observation')
        rid=ident(scope,source);events,_,_=self.lookup(scope,source)
        if (value,status) in events:return
        events.append((value,status));old=self.j.latest.get(rid)
        self.j.append(self.mod.Record(rid,1 if old is None else old.revision+1,bipolar(rid),tuple(('?' if v is None else str(v),s) for v,s in events),(('scope',scope),('source',source))))
    def save(self,path):self.j.save(path)
    @classmethod
    def restore(cls,mod,path):return cls(mod,mod.Journal.restore(path))

def aggregate(outcomes):
    # Existence of a witness in the union: no independence assumption.
    if POS in outcomes:return POS
    if outcomes and all(x==NEG for x in outcomes):return NEG
    return UNKNOWN

def source_id(e):return e['repo']+'@'+e['commit']+'/'+e['path']+'#'+e['blob']

def adaptive(keys,scope,mem,pubs,choose,post,fetch,budget,exhaustive=False):
    """Same fixed predicate in every window. Cached observations are projected
    by exact source ID, not transferred as a posterior or across scope changes.
    fetch returns certified local observation or unknown. Unknown is never false.
    """
    CHECK(len(set(keys))==len(keys) and 0<len(keys)<=48,'bad inventory')
    windows=[keys[j:j+3] for j in range(0,len(keys),3)];trace=[];attempted=set();queries=0;hits=set()
    def state(w):
        obs={};conf=set()
        for j,k in enumerate(w):
            _,v,x=mem.lookup(scope,k)
            if x:conf.add(j)
            elif v is not None:obs[j]=v
        return obs,conf
    def evaluate():
        results=[]
        for w in windows:
            obs,conf=state(w);z=post(pubs[len(w)],obs,conf);results.append(z)
        return results,aggregate([z['conclusion'] for z in results])
    for key in keys:
        _,v,conf=mem.lookup(scope,key)
        if v is not None and not conf:hits.add(key)
    while True:
        results,answer=evaluate()
        if not exhaustive and answer!=UNKNOWN:break
        if queries>=budget:break
        advanced=False
        for wi,w in enumerate(windows):
            obs,conf=state(w)
            if not exhaustive and results[wi]['conclusion']!=UNKNOWN:continue
            active={j for j,k in enumerate(w) if k not in attempted and j not in obs and j not in conf}
            if not active:continue
            action,event=choose(pubs[len(w)],obs,active,budget-queries,conf)
            if action is None:continue
            CHECK(action in active,'selected closed source');key=w[action];attempted.add(key);queries+=1
            value,status=fetch(key);mem.record(scope,key,value,status)
            trace.append(dict(window=wi,source=key,value=value,status=status,decision=event));advanced=True;break
        if not advanced:break
    results,answer=evaluate()
    return dict(answer=answer,queries=queries,cached_certified=len(hits),trace=trace,windows=results)

def ready(a,r):
    import nexus012r6 as m, nexus010 as memory, nexus014dr2 as dr
    from nexus.learning import setup,device_for
    device=device_for(a.device);setup(ir.SEED,device,threads=a.threads)
    prev=c.read(a.previous/'summary.json');CHECK(prev['status']=='SYSTEM_PERSISTENT_INVESTIGATION_PASS' and all(prev['gates'].values()) and prev['protected_unchanged'],'IR2 not validated')
    p=dict(prev['protected_after']);root=a.previous
    for name,key in [('formal_memory.json','memory_sha256'),('notation_map.json','notation_sha256'),('epistemic_journal.json','journal_sha256')]:
        q=root/name;CHECK(c.sha(q)==prev[key],name+' integrity mismatch');p[str(q)]=prev[key]
    for q in (root/'summary.json',root/'source_catalog.json',Path(ir.__file__),Path(memory.__file__)):
        if str(q) in p:CHECK(c.sha(q)==p[str(q)],'protected changed: '+str(q))
        p[str(q)]=c.sha(q)
    CHECK(all(Path(q).is_file() and c.sha(q)==v for q,v in p.items()),'protected state changed');r['protected_before']=p
    b.internet_preflight(a.checkpoints,r)
    r9=m.r.r9;models,_,_=r9.load_models(SimpleNamespace(small=False,audit_only=False,checkpoints=a.checkpoints),device)
    for v in models.values():v.eval().requires_grad_(False)
    r5,inv,ver,ev=ir.load_internet(a,r,m,device)
    def solve(mask):
        ed,cs,gs,size=g.graph_for_mask(mask,ir.SEED+int(c.digest(mask)[:8],16));jobs=[m.r.r7.Input('formal-branch',ed,x,y,'epistemic',size,'base') for x in cs for y in gs];out=dr.cr1.neural_solve(m,models,jobs,device,a.eval_batch)
        return [tuple(out[j:j+len(gs)]) for j in range(0,len(out),len(gs))]
    return SimpleNamespace(prev=prev,mod=memory,m=m,models=models,r5=r5,inv=inv,ver=ver,ev=ev,device=device,select=g.Selector(solve),mem=c.read(root/'formal_memory.json'),nt=c.read(root/'notation_map.json'))

def policies(a,x):
    pubs={n:ir.public(ir.predictions(a,x.m,x.models,x.device,n),[.5]*3,[.5]*3,n) for n in (1,2,3)}
    choose=lambda pub,obs,active,left,conf:ir.choose(x.r5,x.m,x.inv,x.ver,x.device,pub,obs,active,left,conf)
    post=lambda pub,obs,conf:ir.posterior(x.m,x.ver,x.device,pub,obs,conf)
    return pubs,choose,post

def synthetic(x,pubs,choose,post):
    """24 independent truth fixtures; two sequential overlapping objectives.
    First acquisition never sees second task's grades. Separate immutable scope
    for changed predicate; source revision is part of identity.
    """
    results=[];rng=random.Random(151303)
    for n in range(24):
        keys=[f's{j}' for j in range(7)];rng.shuffle(keys);family=n%4
        vals={k:16 for k in keys}
        if family==0:vals[keys[4]]=2
        if family==1:vals[keys[1]]=2
        if family==2:vals[keys[3]]=None
        # First objective overlaps second by four sources; second adds two.
        first=keys[:5];second=keys[1:];scope=f'fixture/{n}'
        def fetch(k):return vals[k],'SYNTHETIC_CERTIFIED' if vals[k] is not None else 'SYNTHETIC_UNSUPPORTED'
        def grade(ks):return POS if any(vals[k]==2 for k in ks) else NEG if all(vals[k]==16 for k in ks) else UNKNOWN
        mem=EvidenceMemory(x.mod);one=adaptive(first,scope,mem,pubs,choose,post,fetch,7)
        warm=adaptive(second,scope,mem,pubs,choose,post,fetch,7)
        cold=adaptive(second,scope,EvidenceMemory(x.mod),pubs,choose,post,fetch,7)
        results.append(dict(family=family,expected_first=grade(first),expected_second=grade(second),first=one,warm=warm,cold=cold))
    def score(arm,key):
        return dict(correct=sum(q[arm]['answer']==q[key] for q in results),queries=sum(q[arm]['queries'] for q in results),wrong=sum(q[arm]['answer'] not in (q[key],UNKNOWN) for q in results))
    # Contradiction cannot silently overwrite, including across investigations.
    mem=EvidenceMemory(x.mod);mem.record('scope','v1',2,'first');before=adaptive(['v1'],'scope',mem,pubs,choose,post,lambda k:(None,'UNEXPECTED'),0)
    mem.record('scope','v1',16,'counterevidence');after=adaptive(['v1'],'scope',mem,pubs,choose,post,lambda k:(None,'UNEXPECTED'),0)
    revision=adaptive(['v2'],'scope',mem,pubs,choose,post,lambda k:(16,'new revision'),1)
    return dict(first=score('first','expected_first'),warm=score('warm','expected_second'),cold=score('cold','expected_second'),conflict_recovery=dict(before=before['answer'],after=after['answer'],new_revision=revision['answer']),details=results)

def live(a,x,pubs,choose,post):
    """Replay immutable verified snapshots, not fresh online claims. Use the same
    015H starting memory. Do not equate compatible material with source truth.
    Cold uses same snapshot access operation as warm (warm may skip it).
    """
    root=a.previous;old=a.checkpoints/'NEXUS-015H-CURRICULUM-DISCOVERY';prior=c.read(old/'formal_memory.json')
    scope=c.digest(['compatible-new-goal-v1',c.sha(old/'formal_memory.json'),c.sha(Path(i.__file__)),c.sha(Path(g.__file__))]);entries=b.catalogue(x.prev);keys=[source_id(e) for e in entries];by=dict(zip(keys,entries));obs={source_id(e):e for e in x.prev['sources']}
    paths={}
    for k,e in by.items():
        z=obs[k];digest=z.get('source_sha256');CHECK(isinstance(digest,str) and len(digest)==64,'no verified snapshot for '+k)
        p=root/'sources'/(digest+'.snapshot');data=p.read_bytes();i.verify_blob(e,data);CHECK(hashlib.sha256(data).hexdigest()==digest==z['provenance']['sha256'],'snapshot integrity mismatch');paths[k]=p
    class Replay:
        def raw(self,e):
            k=source_id(e);raw=paths[k].read_bytes();return raw,dict(obs[k]['provenance'],mode='verified_immutable_snapshot_replay')
    def fetch(k):
        _,rows=i.inspect_sources(Replay(),[dict(by[k],path_score=0,repo_score=0)],prior,{v['source_sha256'] for v in prior.values()},None)
        return ir.observation(rows[0])
    warm=EvidenceMemory(x.mod)
    # Revalidate historical observation from bytes, not a stored exam label.
    for w in c.read(root/'epistemic_journal.json'):
        for event in w['ledger']['events']:
            matches=[k for k in keys if k.rsplit('#',1)[0]==event['key']];CHECK(len(matches)==1,'historical source identity mismatch');k=matches[0]
            v,status=fetch(k);CHECK(v==event['value'] and status==event['status'],'historical observation failed revalidation');warm.record(scope,k,v,status)
    p=a.run/'epistemic_memory.jsonl';warm.save(p);digest=c.sha(p);warm=EvidenceMemory.restore(x.mod,p)
    result=adaptive(keys,scope,warm,pubs,choose,post,fetch,len(keys));cold=adaptive(keys,scope,EvidenceMemory(x.mod),pubs,choose,post,fetch,len(keys))
    # Mandatory revalidation cost is reported separately, not called zero cost.
    return dict(scope=scope,sources=len(keys),snapshot_revalidations=len(keys),historical_observation_reclassifications=sum(len(w['ledger']['events']) for w in c.read(root/'epistemic_journal.json')),cold=cold,warm=result,journal_sha256=digest,journal_unchanged=c.sha(p)==digest,mode='verified snapshot replay, no fresh web request')

def retention(a,x,r):
    import nexus011 as lang,nexus014dr2 as dr
    cp=a.checkpoints/'NEXUS-014DR2'/'selected.pt';dr2=c.read(cp.parent/'summary.json');CHECK(dr2['global_promotion'] and c.sha(cp)==dr2['candidate_sha256'],'DR2 not promoted');parser=dr.load_candidate(cp,x.device);old=dr.c.old_rows(lang);control,_=dr.rows_for(lang,[q for v in old for q in v]);m=x.m;models=x.models
    hist=c.history_probe(a,m,models,x.device);r['history']={k:hist[k] for k in ('total','matches')};r['dr2']=c.dr2_probe(a,m,models,parser,lang,dr,control,x.device)
    pm=a.checkpoints/'NEXUS-015F-PREREQUISITE-DISCOVERY';s=c.read(pm/'summary.json');q=pm/'adaptive_memory.json';CHECK(c.sha(q)==s['memory_sha256']['adaptive'],'015F memory changed');mem=c.read(q)
    for stage,dirname,field in [('015d','NEXUS-015D-PROCEDURAL-ACQUISITION','after'),('015e','NEXUS-015E-HIERARCHICAL-LEARNING','hierarchical'),('015f','NEXUS-015F-PREREQUISITE-DISCOVERY','adaptive')]:
        rows=c.read(a.checkpoints/dirname/'summary.json')['details'];r[stage]=f.replay(rows,m.r.r9,models,x.device,a.eval_batch,mem,field)
    details=[]
    for q in x.prev['exam_details']:
        y=i.call(q['goal'],q['args'],x.mem,x.select,a.steps,a.seconds_per_item);details.append(dict(goal=q['goal'],args=q['args'],expected=q['expected'],old=q['integrated']['answer'],new=y['answer']))
    for q in x.prev['math_retention_details']:
        y=g.attempt(q['expr'],x.mem,x.select,x.nt,a.steps,a.seconds_per_item);details.append(dict(expr=q['expr'],expected=q['expected'],old=q['integrated']['answer'],new=y['answer']))
    r['math_retention']=dict(total=len(details),correct=sum(q['new']==q['expected'] for q in details),lost=sum(q['old']==q['expected'] and q['new']!=q['expected'] for q in details),wrong=sum(q['new'] not in (None,q['expected']) for q in details),details=details)
    return r['history']==x.prev['history_after'] and r['dr2']==x.prev['dr2_after'] and all(r[k]['matches']==r[k]['total'] for k in ('015d','015e','015f')) and r['math_retention']['lost']==r['math_retention']['wrong']==0

def command(text,mem,nt,select,steps,seconds):
    """UI syntax only. No arithmetic evaluator or generated language model."""
    text=text.strip();text=re.sub(r'^what\s+is\s+','',text,flags=re.I).rstrip('?').strip()
    if text.lower()=='skills':return dict(status='OK',skills={k:len(v['params']) for k,v in mem.items() if len(v['params']) in (1,2)},notations=nt)
    hit=re.fullmatch(r'([0-9]{1,7})\s*(mod|[+*/^\-])\s*([0-9]{1,7})',text)
    if hit:name=nt.get(hit[2]);args=[int(hit[1]),int(hit[3])];
    else:
        hit=re.fullmatch(r'([A-Za-z_][A-Za-z_0-9]*)\s*\(\s*([0-9]{1,7})(?:\s*,\s*([0-9]{1,7}))?\s*\)',text)
        if not hit:return dict(status='CLARIFY',reason='Use a mathematical expression, a known function, skills, or graph JSON. Free conversation is not supported.')
        name=hit[1];args=[int(q) for q in hit.groups()[1:] if q is not None]
    if name not in mem:return dict(status='UNKNOWN',reason='Procedure not acquired',procedure=name)
    if len(args)!=len(mem[name]['params']):return dict(status='CLARIFY',reason='Wrong number of arguments',procedure=name)
    if name in (nt.get('/'),nt.get('mod')) and len(args)==2 and args[1]==0:return dict(status='CLARIFY',reason='Division by zero outside supported mathematical domain')
    ans=i.call(name,args,mem,select,steps,seconds)
    return dict(status='ANSWER' if ans['answer'] is not None else 'ABSTAIN',procedure=name,arguments=args,source_sha256=mem[name]['source_sha256'],**ans)

def graph_command(text,x,a):
    # Direct evidence is independent of parser output. No parser veto.
    import nexus014cr1 as cr
    q=json.loads(text);edges=q.get('edges');start=q.get('start');goal=q.get('goal');CHECK(isinstance(edges,list) and 1<=len(edges)<=100,'provide directed edge list')
    CHECK(all(isinstance(e,list) and len(e)==2 and all(isinstance(v,str) and 0<len(v)<=32 for v in e) for e in edges),'bad edges')
    CHECK(isinstance(start,str) and isinstance(goal,str) and start!=goal,'provide different endpoints')
    nodes=sorted({v for e in edges for v in e}|{start,goal});CHECK(2<=len(nodes)<=16,'graph size 2–16');symbols=x.m.r.r7.SYMBOLS;CHECK(len(symbols)>=len(nodes),'symbol capacity');mapping=dict(zip(nodes,symbols));ee=tuple(sorted({(mapping[u],mapping[v]) for u,v in edges}));job=x.m.r.r7.Input('human',ee,mapping[start],mapping[goal],'epistemic',len(nodes),'base');v=cr.neural_solve(x.m,x.models,[job],x.device,a.eval_batch)[0]
    return dict(status='ABSTAIN' if v==UNKNOWN else 'ANSWER',distance=None if v==UNKNOWN else v,interpretation='unreachable' if v==16 else 'distance in directed edges',evidence='human supplied graph; no independent truth certification')

def english_command(text,x,a,ask=input):
    """Existing DR2 language hypothesis generator + CR2 independent witness
    acquisition. Parser is advisory; explicit graph evidence always reaches HLR.
    Human witnesses are assumptions supplied by the interlocutor, not web truth.
    """
    import nexus011 as lang,nexus014dr2 as dr
    q=json.loads(text);CHECK(isinstance(q,dict),'provide a JSON object')
    # Independent evidence is allowed even if parsing raises or rejects.
    if 'edges' in q:return graph_command(json.dumps(q),x,a)
    roster=q.get('roster');sent=q.get('sentences');CHECK(isinstance(roster,list) and 2<=len(roster)<=len(lang.SYMBOLS) and all(isinstance(v,str) and re.fullmatch('[a-zA-Z]{1,32}',v) for v in roster),'provide entity names as roster');roster=[v.lower() for v in roster];CHECK(len(set(roster))==len(roster),'duplicate entities')
    CHECK(isinstance(sent,list) and 1<=len(sent)<=60 and all(isinstance(v,str) and 1<=len(v)<=300 for v in sent),'provide English clauses')
    for j in range(len(lang.SYMBOLS)):
        filler='unusedentity'+chr(97+j)
        if len(roster)==len(lang.SYMBOLS):break
        if filler not in roster:roster.append(filler)
    CHECK(len(roster)==len(lang.SYMBOLS),'roster padding failed')
    if not hasattr(x,'parser'):
        cp=a.checkpoints/'NEXUS-014DR2'/'selected.pt';summary=c.read(cp.parent/'summary.json');CHECK(summary['global_promotion'] and c.sha(cp)==summary['candidate_sha256'],'DR2 checkpoint integrity');x.parser=dr.load_candidate(cp,x.device)
    pub=dict(id='human-english',roster=roster,sentences=sent)
    try:candidate,labels=dr.parse_joint(lang,x.parser,pub,x.device,3)
    except Exception as exc:return dict(status='CLARIFY',reason='Language interpretation unavailable; provide independent graph evidence.',parser_error=str(exc))
    if candidate is None:return dict(status='CLARIFY',reason='No supported set of text hypotheses; provide independent graph evidence with graph JSON.',parser_labels=labels)
    gs=candidate['graphs'];target=candidate['target'];menu=dr.cr2.query_menu(gs,candidate['slots'],target,24);jobs=[]
    for graph in gs:
        n=len({v for e in graph for v in e}|set(target));jobs.extend(x.m.r.r7.Input('human-text',graph,u,v,'epistemic',n,'base') for u,v in [target,*menu])
    pp=dr.cr1.neural_solve(x.m,x.models,jobs,x.device,a.eval_batch);stride=len(menu)+1;preds=[tuple(pp[j*stride+k+1] for j in range(len(gs))) for k in range(len(menu))];tp=[pp[j*stride] for j in range(len(gs))];nm=dict(zip(lang.SYMBOLS,roster));observations=[]
    def reveal(k):
        u,v=menu[k];raw=ask('TRIL asks: independently known directed distance from '+nm[u]+' to '+nm[v]+'? (0-15, 16=unreachable, ?=unknown) ').strip();observations.append(dict(pair=[nm[u],nm[v]],input=raw))
        if not re.fullmatch(r'(?:[0-9]|1[0-6])',raw):raise g.Blocked('Independent evidence unavailable')
        return int(raw)
    try:verdict=dr.cr2.adjudicate(preds,reveal,4,len(gs),candidate['initial'])
    except (g.Blocked,EOFError,KeyboardInterrupt):return dict(status='ABSTAIN',reason='Independent evidence insufficient',parser_labels=labels,human_observations=observations)
    chosen=verdict['selected'];ans=tp[chosen] if chosen is not None else UNKNOWN
    return dict(status='ANSWER' if ans!=UNKNOWN else 'ABSTAIN',distance=ans if ans!=UNKNOWN else None,target=[nm[v] for v in target],parser_labels=labels,human_observations=observations,verification=verdict,evidence='Conditional on the supported text hypotheses and human observations; no independent source truth certification')

def console(a,x):
    print('TRIL / first human interaction — read-only. skills | 7+5 | gcd(84,30) | graph {JSON} | english {JSON} | quit',flush=True)
    log=[]
    while True:
        try:text=input('You > ').strip()
        except (EOFError,KeyboardInterrupt):break
        if text.lower() in ('quit','exit'):break
        if not text:continue
        try:
            CHECK(len(text)<=12000,'input bound')
            if text.startswith('graph '):out=graph_command(text[6:],x,a)
            elif text.startswith('english '):out=english_command(text[8:],x,a)
            else:out=command(text,x.mem,x.nt,x.select,a.steps,a.seconds_per_item)
        except Exception as exc:out=dict(status='ABSTAIN',reason=str(exc))
        print('TRIL > '+json.dumps(out,ensure_ascii=False),flush=True);log.append(dict(input=text,output=out))
        if len(log)>=1000:break
    c.write(a.run/'human_session.json',log);return len(log)

def self_test(mod):
    import tempfile
    tests=[]
    def test(name,ok):CHECK(ok,'self-test: '+name);tests.append(name)
    m=EvidenceMemory(mod);m.record('s','a',16,'negative');m.record('s','b',None,'unknown');m.record('s','c',2,'positive');test('exact lookup',m.lookup('s','a')[1]==16);test('unknown',m.lookup('s','b')[1] is None);test('scope separation',m.lookup('new','a')==([],None,False));m.record('s','a',16,'negative');test('duplicate',len(m.lookup('s','a')[0])==1);m.record('s','a',2,'conflict');test('quarantine',m.lookup('s','a')[1:]==(None,True));test('version separation',m.lookup('s','a2')==([],None,False));test('OR positive',aggregate([UNKNOWN,POS])==POS);test('OR negative',aggregate([NEG,NEG])==NEG);test('OR unknown',aggregate([NEG,UNKNOWN])==UNKNOWN)
    with tempfile.TemporaryDirectory() as d:
        p=Path(d)/'journal';m.save(p);rest=EvidenceMemory.restore(mod,p);test('010 journal roundtrip',rest.lookup('s','a')==m.lookup('s','a') and rest.lookup('s','c')==m.lookup('s','c'))
    test('unknown syntax asks',command('hello',{}, {},None,1000,1)['status']=='CLARIFY');test('missing skill abstains',command('gcd(2,3)',{}, {},None,1000,1)['status']=='UNKNOWN');test('no eval injection',command('__import__("os")',{}, {},None,1000,1)['status']=='CLARIFY')
    print('SELF-TEST',len(tests),'PASS',flush=True);return tests

def main():
    import nexus010 as mod
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--run',type=Path,default=Path('runs/NEXUS-015IR3-GLOBAL-INVESTIGATION'));p.add_argument('--previous',type=Path,default=Path('runs/NEXUS-015IR2-PERSISTENT-INVESTIGATION'));p.add_argument('--checkpoints',type=Path,default=Path('runs'));p.add_argument('--device',choices=('cpu','cuda','auto'),default='cpu');p.add_argument('--threads',type=int,default=4);p.add_argument('--eval-batch',type=int,default=12);p.add_argument('--history-cases',type=int,default=8);p.add_argument('--steps',type=int,default=4000000);p.add_argument('--seconds-per-item',type=float,default=15);p.add_argument('--interactive',action='store_true');p.add_argument('--self-test',action='store_true');a=p.parse_args();tests=self_test(mod)
    if a.self_test:return
    CHECK(1<=a.threads<=16 and 1<=a.eval_batch<=32 and 1<=a.history_cases<=64 and 1000<=a.steps<=30000000 and 1<=a.seconds_per_item<=60,'invalid budget');a.run.mkdir(parents=True,exist_ok=False);t=time.perf_counter();r=dict(stage='NEXUS-015IR3',status='BLOCKED',new_parameters=0,weight_updates=0,self_tests=tests,limits=['Global exact identity and logical OR across local three-source windows; not global joint probability.','Live material is immutable snapshot replay, not fresh web discovery.','No invented publisher reliability; R3 reused in historical stress replay, not calibrated for real sources.','Human console supports mathematical syntax, explicit graph evidence and restricted English DR2 road clauses; not open natural-language dialogue.'])
    try:
        x=ready(a,r);core=c.tensor_hash(x.models['core'])
        if a.interactive:r['human_turns']=console(a,x);r['status']='HUMAN_SESSION_COMPLETE'
        else:
            pubs,choose,post=policies(a,x);r['global_stress']=synthetic(x,pubs,choose,post);r['snapshot_reuse']=live(a,x,pubs,choose,post);r['ir2_stress']=ir.stress(a,x.r5,x.m,x.inv,x.ver,x.ev,x.device,ir.predictions(a,x.m,x.models,x.device,3));print('GLOBAL STRESS', {k:v for k,v in r['global_stress'].items() if k!='details'},flush=True)
            s=r['global_stress'];l=r['snapshot_reuse'];st=r['ir2_stress']['persistent'];ret=retention(a,x,r)
            r['gates']=dict(global_correct=all(s[k]['correct']==24 and s[k]['wrong']==0 for k in ('first','warm','cold')),reuse_gain=s['warm']['queries']<s['cold']['queries'],conflict_recovery=s['conflict_recovery']==dict(before=POS,after=UNKNOWN,new_revision=NEG),snapshot_reuse=l['warm']['answer']==l['cold']['answer']==POS and l['warm']['queries']<l['cold']['queries'] and l['journal_unchanged'],retention=ret,ir2_recovery=st['recoverable_correct']==st['recoverable'] and st['wrong']==st['unjustified_accept']==0 and st['wrong_to_right']==st['wrong_initial'],core_unchanged=c.tensor_hash(x.models['core'])==core);r['status']='SYSTEM_GLOBAL_INVESTIGATION_PASS' if all(r['gates'].values()) else 'SYSTEM_GLOBAL_INVESTIGATION_PARTIAL';print('GATES',r['gates'],flush=True)
    except Exception as exc:r.update(status='ERROR',error=str(exc),traceback=traceback.format_exc());print(r['traceback'],flush=True)
    finally:
        if 'protected_before' in r:
            r['protected_after']={q:c.sha(q) if Path(q).is_file() else None for q in r['protected_before']};r['protected_unchanged']=r['protected_before']==r['protected_after']
            if not r['protected_unchanged']:r['status']='INTEGRITY_FAILURE'
        r['seconds']=time.perf_counter()-t;c.write(a.run/'summary.json',r);out=a.run.parent/(a.run.name+'_report_'+str(time.time_ns())+'.zip')
        with zipfile.ZipFile(out,'x',zipfile.ZIP_DEFLATED) as z:
            z.write(a.run/'summary.json','summary.json');z.write(Path(__file__),'source/'+Path(__file__).name)
            for k in ('epistemic_memory.jsonl','human_session.json'):
                if (a.run/k).is_file():z.write(a.run/k,k)
        print(r['status'],'REPORT',out,flush=True)
    if r['status'] in ('ERROR','INTEGRITY_FAILURE'):raise SystemExit(1)
if __name__=='__main__':main()
