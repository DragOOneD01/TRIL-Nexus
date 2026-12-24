"""NEXUS-015H: source-driven curriculum discovery in the existing 015G formal domain.
Only a domain/source policy and execution budgets are supplied to the learner.
Discover supported notation goals from the acquired document, diagnose using
persistent 015G memory, acquire missing definitions and freeze before exam.
No neural changes; no grading key or human-selected operation list in study.
Bounded autonomy: 015G source policy, parser and VM remain unchanged.
"""
import argparse, copy, math, random, time, traceback, zipfile
from pathlib import Path
from types import SimpleNamespace
import nexus015g as g
import nexus015c as c
import nexus015f as f

SEED=150801
CHECK=c.require
DOMAIN='natural number operations (formal notation)'

def discover(lib):
    lib.open('discover curriculum for '+DOMAIN)
    decls,nt,arity=lib.index
    # The existing 015G grammar is the capability boundary. No operation list
    # is provided here. Unnotated declarations are inventoried, not silently
    # counted as mastered or presented as a complete mathematics curriculum.
    goals={op:name for op,name in nt.items() if arity.get(name)==2 and name in decls}
    return goals,{'indexed_declarations':len(decls),'source_notations':dict(nt),
                  'eligible':goals,'outside_scope':sorted(set(decls)-set(goals.values()))}

def probe_rows(goals):
    # Identical generic operand design for every discovered binary notation.
    # No operation-specific expected result, exam key or grading here.
    return {op:[[str(x),op,str(y)] for x,y in ((1,1),(2,3),(4,2),(0,1))] for op in goals}

def assess(rows,mem,select,nt,limit,seconds):
    out=[dict(expr=q,**g.attempt(q,mem,select,nt,limit,seconds)) for q in rows]
    return dict(resolved=sum(x['answer'] is not None for x in out),total=len(out),details=out)

def organize(lib,prior,selector,limit,seconds,budget):
    goals,inventory=discover(lib);nt=lib.index[1];probes=probe_rows(goals)
    mem=copy.deepcopy(prior);trace=[];diagnosis={}
    for op,name in goals.items():
        diagnosis[op]={'definition':name,'present':name in mem,
                       'probe':assess(probes[op],mem,selector,nt,limit,seconds)}
    # A generic policy: first unresolved objectives whose dependencies may
    # already be known. Use source order as stable tie break. Each attempt is
    # transactional; unsupported syntax remains a real blocker.
    pending=[op for op in goals if diagnosis[op]['probe']['resolved']<len(probes[op])]
    failed=set();attempts=0
    while pending and attempts<budget:
        def priority(op):
            name=goals[op];decl=lib.index[0][name]
            try:
                ast=g.Parser(decl['body'],lib.index[2],nt).parse()
                missing=g.dependencies(ast)-set(mem)-set(g.PRIMS)-{name}
                return (len(missing),list(goals).index(op))
            except g.Blocked:return (10**6,list(goals).index(op))
        op=min(pending,key=priority);pending.remove(op);attempts+=1
        pre=assess(probes[op],mem,selector,nt,limit,seconds);start=len(lib.events)
        if pre['resolved']==pre['total']:
            trace.append(dict(goal=op,action='REUSE',before=pre,after=pre,added=[]));continue
        candidate=copy.deepcopy(mem);error=None
        try:g.Library.import_def(lib,goals[op],candidate)
        except (g.Blocked,RecursionError) as exc:error=str(exc)
        post=assess(probes[op],candidate,selector,nt,limit,seconds) if error is None else pre
        accepted=error is None and post['resolved']==post['total']
        added=sorted(set(candidate)-set(mem))
        if accepted:mem=candidate
        else:failed.add(op)
        trace.append(dict(goal=op,action='ACQUIRE' if accepted else 'BLOCKED',before=pre,after=post,added=added if accepted else [],rejected=added if not accepted else [],error=error,source_events=lib.events[start:]))
    readiness={op:assess(probes[op],mem,selector,nt,limit,seconds) for op in goals}
    return mem,dict(domain=DOMAIN,inventory=inventory,diagnosis=diagnosis,study_trace=trace,readiness=readiness,
                    budget=budget,attempts=attempts,pending=pending,failed=sorted(failed),
                    readiness_is_not_mastery=True,diagnostic_operands=probes)

def verify_prior(lib,prior):
    decls,nt,arity=lib.index
    for name,d in prior.items():
        CHECK(name in decls,'previous definition absent: '+name)
        src=decls[name];ast=g.Parser(src['body'],arity,nt).parse()
        CHECK(d['source_sha256']==lib.source_hash and d['definition_sha256']==c.digest(src),'source provenance mismatch: '+name)
        CHECK(c.digest(ast)==c.digest(d['ast']) and d['params']==src['params'],'previous AST mismatch: '+name)
        CHECK(sorted(g.dependencies(ast)-{name}-set(g.PRIMS))==sorted(d['dependencies']),'dependency mismatch: '+name)
        CHECK(all(dep in prior for dep in d['dependencies']),'previous dependency absent: '+name)

def fresh_questions(goals,excluded,seed,per):
    # External assessment harness. Sample unseen operand tuples only after
    # the memory snapshot is frozen. A common bounded domain avoids huge
    # unary recursion for power, without changing the learner's procedure.
    rng=random.Random(seed);seen={tuple(x) for x in excluded};rows=[]
    for op in goals:
        pool=[[str(x),op,str(y)] for x in range(9) for y in range(1,6) if (str(x),op,str(y)) not in seen]
        rng.shuffle(pool);CHECK(len(pool)>=per,'insufficient unseen questions')
        rows.extend(pool[:per])
    rng.shuffle(rows);return rows

def reference(q):
    # GRADER ONLY. Called after every prediction is complete. These reference
    # operations are not used in discovery, diagnostic selection or study.
    x,op,y=q;x,y=int(x),int(y)
    if op=='+':return str(x+y)
    if op=='-':return str(max(0,x-y))
    if op=='*':return str(x*y)
    if op=='/':return str(x//y)
    if op=='mod':return str(x%y)
    if op=='^':return str(x**y)
    return None

def grade(rows,arm):
    scored=[r for r in rows if r.get('expected') is not None]
    return dict(total=len(scored),ungraded=len(rows)-len(scored),correct=sum(r[arm]['answer']==r['expected'] for r in scored),wrong=sum(r[arm]['answer'] is not None and r[arm]['answer']!=r['expected'] for r in scored),abstain=sum(r[arm]['answer'] is None for r in scored))

def self_test():
    fixture='''Fixpoint walk a b :=\n match a with | O => b | S k => S (walk k b) end.\nFixpoint repeat a b :=\n match a with | O => O | S k => walk b (repeat k b) end.\nDefinition unseen a b := repeat a (walk b O).\nInfix "+" := walk : nat_scope.\nInfix "*" := repeat : nat_scope.\nInfix "^" := unseen : nat_scope.\n'''
    lib=g.Library(None,fixture);goals,inv=discover(lib);tests=[]
    def test(name,ok):CHECK(ok,'self-test: '+name);tests.append(name)
    test('source-driven goals',set(goals)=={'+','*','^'})
    prior={};lib.import_def('walk',prior);verify_prior(lib,prior);orig=c.digest(prior)
    m,r=organize(lib,prior,g.Selector(),10000,1,6)
    test('prior immutable',c.digest(prior)==orig)
    test('known goal diagnosed',r['diagnosis']['+']['probe']['resolved']==4)
    test('unknown goal diagnosed',r['diagnosis']['^']['probe']['resolved']==0)
    test('discover without fixed goal list',set(m)=={'walk','repeat','unseen'})
    test('all probes resolved',all(x['resolved']==4 for x in r['readiness'].values()))
    test('new procedure executable',g.attempt(['3','^','4'],m,g.Selector(),lib.index[1],10000,1)['answer']=='12')
    test('budget respected',organize(lib,prior,g.Selector(),10000,1,0)[1]['attempts']==0)
    test('HLR ablation abstains',g.attempt(['3','^','4'],m,g.Selector(lambda mask:[tuple(-1 for _ in row) for row in mask]),lib.index[1],10000,1)['answer'] is None)
    bad=copy.deepcopy(prior);bad['walk']['definition_sha256']='bad'
    try:verify_prior(lib,bad);raise AssertionError('tamper accepted')
    except RuntimeError:tests.append('tampered source rejected')
    exclude=[q for rows in probe_rows(goals).values() for q in rows];fresh=fresh_questions(goals,exclude,SEED,4)
    test('disjoint exam',len(fresh)==12 and not set(map(tuple,fresh))&set(map(tuple,exclude)))
    test('deterministic examination',fresh==fresh_questions(goals,exclude,SEED,4))
    test('no hidden answers in curriculum',all(set(x)=={'expr','answer','steps'} or set(x)=={'expr','answer','reason'} for v in r['readiness'].values() for x in v['details']))
    # Different source inventory, same organizer. No fixed operation goals.
    lib2=g.Library(None,fixture.replace('Infix "^" := unseen : nat_scope.',''))
    test('curriculum changes with source',set(discover(lib2)[0])=={'+','*'})
    # Source definitions using unsupported external functionality stay blocked.
    lib3=g.Library(None,fixture+'\nDefinition bad a b := unknown a b.\nInfix "mod" := bad : nat_scope.\n')
    m3,r3=organize(lib3,{},g.Selector(),10000,1,8)
    test('unsupported procedure not promoted','bad' not in m3 and 'mod' in r3['failed'])
    print('SELF-TEST',len(tests),'PASS (symbolic reference)',flush=True);return tests

def run(a,r):
    import nexus012r6 as m,nexus011 as lang,nexus014dr2 as dr
    from nexus.learning import setup,device_for
    device=device_for(a.device);setup(SEED,device,threads=a.threads)
    prev=c.read(a.previous/'summary.json');mp=a.previous/'formal_memory.json';np=a.previous/'notation_map.json'
    CHECK(prev['status']=='SYSTEM_FORMAL_ACQUISITION_PASS' and all(prev['gates'].values()) and prev['protected_unchanged'],'015G not validated')
    CHECK(c.sha(mp)==prev['memory_sha256'] and c.sha(np)==prev['notation_sha256'],'015G memory mismatch')
    protected=dict(prev['protected_after'])
    for p in (a.previous/'summary.json',mp,np,a.previous/'source.snapshot',a.previous/'source_provenance.json',Path(g.__file__),Path(c.__file__),Path(f.__file__)):
        if str(p) in protected:CHECK(c.sha(p)==protected[str(p)],'protected hash mismatch: '+str(p))
        protected[str(p)]=c.sha(p)
    CHECK(all(Path(p).is_file() and c.sha(p)==h for p,h in protected.items()),'protected state changed');r['protected_before']=protected
    prior=c.read(mp);old_nt=c.read(np)
    cp=a.checkpoints/'NEXUS-014DR2'/'selected.pt';dr2=c.read(cp.parent/'summary.json');CHECK(dr2['global_promotion'] and c.sha(cp)==dr2['candidate_sha256'],'DR2 checkpoint not promoted')
    r9=m.r.r9;models,_,_=r9.load_models(SimpleNamespace(small=False,audit_only=False,checkpoints=a.checkpoints),device);core=c.tensor_hash(models['core']);parser=dr.load_candidate(cp,device);old=dr.c.old_rows(lang);control,_=dr.rows_for(lang,[q for v in old for q in v])
    def history():
        h=c.history_probe(a,m,models,device);return {k:h[k] for k in ('total','matches')}
    r['history_before']=history();r['dr2_before']=c.dr2_probe(a,m,models,parser,lang,dr,control,device)
    CHECK(r['history_before']['matches']==r['history_before']['total'] and r['dr2_before']['correct']==82 and r['dr2_before']['documents']==23,'historical baseline mismatch')
    def solve(mask):
        ed,cs,gs,size=g.graph_for_mask(mask,SEED+int(c.digest(mask)[:8],16));jobs=[m.r.r7.Input('formal-branch',ed,x,y,'epistemic',size,'base') for x in cs for y in gs];out=dr.cr1.neural_solve(m,models,jobs,device,a.eval_batch)
        return [tuple(out[i:i+len(gs)]) for i in range(0,len(out),len(gs))]
    # Study does not receive previous or new exam rows. Prior report is used
    # above solely for artifact integrity, not passed to organizer.
    lib=g.Library(a.run);lib.open('domain discovery: '+DOMAIN);verify_prior(lib,prior)
    CHECK(lib.source_hash==prev['acquisition_trace'][0]['sha256'],'source revision changed; explicit migration required')
    selector=g.Selector(solve)
    mem,study=organize(lib,prior,selector,a.steps,a.seconds_per_item,a.budget);r['study']=study;r['acquisition_trace']=lib.events
    goals=study['inventory']['eligible'];nt=lib.index[1]
    r['new_definitions']=sorted(set(mem)-set(prior));r['new_goals']=[op for op,n in goals.items() if n not in prior];r['reused_goals']=[op for op,n in goals.items() if n in prior]
    out=a.run/'formal_memory.json';c.write(out,mem);mh=c.sha(out);mem=c.read(out);r['memory_sha256']=mh
    nm=a.run/'notation_map.json';c.write(nm,nt);nh=c.sha(nm);nt=c.read(nm);r['notation_sha256']=nh
    c.write(a.run/'curriculum.json',study);ch=c.sha(a.run/'curriculum.json');r['curriculum_sha256']=ch
    # Only now access assessment items. Previous exams are regression tests,
    # not independent evidence of new acquisition. New exam is disjoint.
    historical=prev['exam_details'];prior_fresh=prev['fresh_exam_details']
    excluded=[x['expr'] for x in historical+prior_fresh]+[q for v in study['diagnostic_operands'].values() for q in v]+[x['expr'] for x in prev['study']]
    fresh=fresh_questions(goals,excluded,a.exam_seed,a.per_goal);r['exam_seed']=a.exam_seed
    symbol=g.Selector();nohlr=g.Selector(lambda mask:[tuple(-1 for _ in row) for row in mask])
    def evaluate(q):
        return dict(expr=q,**{name:g.attempt(q,mm,ss,nn,a.steps,a.seconds_per_item) for name,mm,ss,nn in [('before',prior,selector,old_nt),('integrated',mem,selector,nt),('symbolic_control',mem,symbol,nt),('no_hlr',mem,nohlr,nt)]})
    results=[]
    for i,q in enumerate(fresh):
        results.append(evaluate(q));print('FRESH',i+1,len(fresh),' '.join(q),flush=True)
    for row in results:row['expected']=reference(row['expr'])
    arms=('before','integrated','symbolic_control','no_hlr');r['fresh_exam_details']=results;r['fresh_exam']={arm:grade(results,arm) for arm in arms}
    r['by_goal']={op:{arm:grade([x for x in results if x['expr'][1]==op],arm) for arm in arms} for op in goals}
    novel=[x for x in results if x['expr'][1] in r['new_goals']];r['new_goal_exam']={arm:grade(novel,arm) for arm in arms}
    replays=[]
    for i,item in enumerate(historical+prior_fresh):
        q=item['expr'];old_answer=item['integrated']['answer']
        # No need to repeat known timeouts in 4 separate arms; still run
        # every item with current system, using original execution budget.
        z=g.attempt(q,mem,selector,nt,a.steps,a.seconds_per_item)
        replays.append(dict(expr=q,integrated=z,expected=item['expected'],old_answer=old_answer));print('RETENTION MATH',i+1,len(historical+prior_fresh),flush=True)
    r['math_retention_details']=replays;r['math_retention']=grade(replays,'integrated');r['math_previous_correct']=sum(x['old_answer']==x['expected'] for x in replays)
    r['math_lost_correct']=sum(x['old_answer']==x['expected'] and x['integrated']['answer']!=x['expected'] for x in replays)
    r['hlr_trace']=selector.trace;r['hlr_calls']=selector.calls;r['hlr_unique_patterns']=len(selector.cache)
    pf=a.checkpoints/'NEXUS-015F-PREREQUISITE-DISCOVERY';pfs=c.read(pf/'summary.json');fm=pf/'adaptive_memory.json';CHECK(c.sha(fm)==pfs['memory_sha256']['adaptive'],'015F memory mismatch');retained=c.read(fm)
    for stage,dirname,field in [('015d','NEXUS-015D-PROCEDURAL-ACQUISITION','after'),('015e','NEXUS-015E-HIERARCHICAL-LEARNING','hierarchical'),('015f','NEXUS-015F-PREREQUISITE-DISCOVERY','adaptive')]:
        p=c.read(a.checkpoints/dirname/'summary.json');r[stage+'_retention']=f.replay(p['details'],r9,models,device,a.eval_batch,retained,field)
    r['history_after']=history();r['dr2_after']=c.dr2_probe(a,m,models,parser,lang,dr,control,device)
    new=r['new_goal_exam'];integ=r['fresh_exam']['integrated']
    r['gates']={'source_discovered':bool(goals) and bool(r['new_goals']),'prior_preserved':all(c.digest(mem.get(k))==c.digest(v) for k,v in prior.items()),'curriculum_ready':not study['pending'] and not study['failed'] and all(x['resolved']==x['total'] for x in study['readiness'].values()),'new_knowledge_gain':new['integrated']['total']>0 and new['integrated']['ungraded']==0 and new['integrated']['correct']>new['before']['correct'],'integrated_mastery':integ['total']>0 and integ['ungraded']==0 and all(x['integrated']['total']>0 and x['integrated']['correct']/x['integrated']['total']>=a.mastery for x in r['by_goal'].values()),'no_wrong_accept':integ['wrong']==r['math_retention']['wrong']==0,'memory_frozen':c.sha(out)==mh and c.sha(nm)==nh and c.sha(a.run/'curriculum.json')==ch and c.sha(a.run/'source.snapshot')==lib.source_hash,'retention':r['math_lost_correct']==0 and r['history_before']==r['history_after'] and r['dr2_before']==r['dr2_after'] and all(r[k]['matches']==r[k]['total'] for k in ('015d_retention','015e_retention','015f_retention')) and c.tensor_hash(models['core'])==core}
    r['status']='SYSTEM_CURRICULUM_DISCOVERY_PASS' if all(r['gates'].values()) else 'SYSTEM_CURRICULUM_DISCOVERY_PARTIAL'
    print('EXAM',r['fresh_exam'],'NEW',new,'GATES',r['gates'],flush=True)

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--run',type=Path,default=Path('runs/NEXUS-015H-CURRICULUM-DISCOVERY'));p.add_argument('--previous',type=Path,default=Path('runs/NEXUS-015G-AUTONOMOUS-ACQUISITION'));p.add_argument('--checkpoints',type=Path,default=Path('runs'));p.add_argument('--device',choices=('cpu','cuda','auto'),default='cpu');p.add_argument('--threads',type=int,default=4);p.add_argument('--eval-batch',type=int,default=12);p.add_argument('--history-cases',type=int,default=8);p.add_argument('--steps',type=int,default=4000000);p.add_argument('--seconds-per-item',type=float,default=15);p.add_argument('--budget',type=int,default=12);p.add_argument('--per-goal',type=int,default=12);p.add_argument('--mastery',type=float,default=.90);p.add_argument('--exam-seed',type=int,default=150809);p.add_argument('--self-test',action='store_true');a=p.parse_args();tests=self_test()
    if a.self_test:return
    CHECK(1<=a.threads<=16 and 1<=a.eval_batch<=32 and 1<=a.history_cases<=64 and 1000<=a.steps<=30000000 and 1<=a.seconds_per_item<=60 and 1<=a.budget<=64 and 1<=a.per_goal<=16 and .9<=a.mastery<=1,'invalid budget');a.run.mkdir(parents=True,exist_ok=False);t=time.perf_counter()
    r=dict(stage='NEXUS-015H',status='BLOCKED',new_parameters=0,weight_updates=0,self_tests=tests,limits=['Human-selected domain and 015G allowlisted source; no unrestricted web search or prose comprehension.','Curriculum discovers source-defined binary notations supported by the unchanged 015G parser; other declarations are inventoried, not learned.','Generic deterministic gap prioritization and dependency extraction; HLR evaluates branch evidence via 015G. Symbolic and HLR-ablation controls are diagnostic only.','Readiness is execution of ungraded study probes, not mastery. Independent assessment samples unseen operands after freezing memory.','No automatic production promotion, no component-only graduation.'])
    try:run(a,r)
    except Exception as exc:r.update(status='ERROR',error=str(exc),traceback=traceback.format_exc());print(r['traceback'],flush=True)
    finally:
        if 'protected_before' in r:
            r['protected_after']={p:c.sha(p) if Path(p).is_file() else None for p in r['protected_before']};r['protected_unchanged']=r['protected_before']==r['protected_after']
            if not r['protected_unchanged']:r['status']='INTEGRITY_FAILURE'
        r['seconds']=time.perf_counter()-t;c.write(a.run/'summary.json',r);out=a.run.parent/(a.run.name+'_report_'+str(time.time_ns())+'.zip')
        with zipfile.ZipFile(out,'x',zipfile.ZIP_DEFLATED) as z:
            z.write(a.run/'summary.json','summary.json');z.write(Path(__file__),'source/'+Path(__file__).name)
            for k in ('formal_memory.json','notation_map.json','curriculum.json','source_provenance.json'):
                if (a.run/k).is_file():z.write(a.run/k,k)
        print(r['status'],'REPORT',out,flush=True)
    if r['status'] in ('ERROR','INTEGRITY_FAILURE'):raise SystemExit(1)
if __name__=='__main__':main()
