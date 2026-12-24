"""015IR2: preserve epistemic observations across acquisitions; no new model.
Live: same authorized 015I catalogue, same 015H start and independent exam.
Stress: controlled synthetic witnesses and R3 histories, separated from live data.
R5/R6 are unmodified; no fabricated live reliability, no component-only gate.
"""
import argparse, copy, json, random, time, traceback, zipfile
from pathlib import Path
from types import SimpleNamespace
import nexus015ir1 as b

i,g,h,c,f=b.i,b.g,b.h,b.c,b.f
CHECK=c.require
SEED=b.SEED
Network,make_library,study,call,examination,grade_value,grade=b.Network,b.make_library,b.study,b.call,b.examination,b.grade_value,b.grade

class Ledger:
    """Evidence for a FIXED predicate, source identity and starting memory.
    Unknown is not false. Conflicting certified observations quarantine the slot.
    Retain events even after a source is closed. No posterior is fed back as prior.
    """
    def __init__(self,keys):
        CHECK(1<=len(keys)<=3 and len(set(keys))==len(keys),'bad window identity')
        self.keys=tuple(keys);self.events=[];self.values={};self.conflicts=set()
    def record(self,j,value,status):
        CHECK(0<=j<len(self.keys) and value in (None,2,16),'invalid observation')
        self.events.append(dict(slot=j,key=self.keys[j],value=value,status=status))
        if value is None or j in self.conflicts:return
        if j in self.values and self.values[j]!=value:
            self.conflicts.add(j);self.values.pop(j)
        else:self.values[j]=value
    def snapshot(self):
        return dict(keys=list(self.keys),events=copy.deepcopy(self.events),values=dict(self.values),conflicts=sorted(self.conflicts))

def observation(item):
    if item['status']=='ELIGIBLE' and item.get('goals'):return 2,'COMPATIBLE_NEW_MATERIAL'
    if item.get('rejected_goals'):return None,'UNSUPPORTED_OR_CONFLICTING_DECLARATIONS'
    if item['status']=='NO_COMPATIBLE_NEW_GOALS':
        # Narrow claim: no new compatible goal in the indexed supported scope.
        # Not a statement about relevance, truth, or whole-document coverage.
        return 16,'NO_NEW_GOAL_IN_INDEXED_SCOPE'
    return None,'ACQUISITION_OR_INTERPRETATION_UNKNOWN'

def marginal(w):return [sum(w[k] for k in range(8) if k>>j&1) for j in range(3)]

def masked_weights(m,w,inds):
    if not inds:return None
    z=[w[j] if j in inds else 0. for j in range(8)]
    if sum(z)<=0:z=[float(j in inds) for j in range(8)]
    return m.normalized(z)

def posterior(m,verifier,device,pub,obs,conflicts=()):
    inds=m.allowed(pub,obs)
    nw=masked_weights(m,m.neural(verifier,pub,obs,device),inds)
    bw=masked_weights(m,m.bayes(pub,obs),inds)
    conclusion=m.consensus(pub,inds) if inds and not conflicts else m.ABSTAIN
    return dict(compatible=inds,neural=nw,bayes=bw,conclusion=conclusion,conflicts=sorted(conflicts))

def choose(r5,m,inv,verifier,device,pub,obs,active,remaining,conflicts=(),cards=None):
    import torch
    post=posterior(m,verifier,device,pub,obs,conflicts)
    if not active or not remaining:return None,dict(posterior=post,policy='BUDGET_OR_EXHAUSTED')
    # R5 receives posterior marginals for selection only. R6 receives the fixed
    # original prior + complete evidence ledger; never double count evidence.
    n=marginal(post['neural']) if post['neural'] is not None else pub['n']
    q=marginal(post['bayes']) if post['bayes'] is not None else pub['b']
    # With no observed evidence preserve the actual R3 or neutral priors;
    # do not substitute the unconditioned R6 score for the evidence evaluator.
    if not obs:n,q=pub['n'],pub['b']
    u=tuple(0 if j in active else 3 for j in range(3));left=min(remaining,9-sum(u))
    cs=[(cards[j] if cards else r5.r.Card(j,0,0,0,0,0,0,0)) if j in active else None for j in range(3)]
    state=r5.public_state(pub['preds'],(n,q),cs,u);x,gg=r5.tensor_state(state,left)
    with torch.no_grad():scores=inv(torch.tensor([x],dtype=torch.float32,device=device),torch.tensor([gg],dtype=torch.float32,device=device))[0].cpu().tolist()
    row={'states':{u:state},'policy':{r5.PRIMARY:{(u,left):scores}}}
    neural=r5.action(row,r5.PRIMARY,u,left,None);hybrid=r5.action(row,'hybrid',u,left,None)
    action=hybrid;policy='012R5_hybrid'
    # R6's existing certified-query policy is useful when R5 has no calibrated
    # source history. Mask unavailable actions without adding fake observations.
    if hybrid==r5.STOP or (max(state['gains'][j] for j in active)<=1e-10 and post['conclusion']==m.ABSTAIN):
        p2=dict(pub,cards=[dict(card,certified=j in active,accuracy=card['accuracy'] if j in active else 0.) for j,card in enumerate(pub['cards'])])
        w=post['neural'] if post['neural'] is not None else m.p.world_mass(n)
        j=m.choose(p2,obs,w,logical=True)
        if j in active:action=j;policy='012R6_certified_query'
    if action==r5.STOP:return None,dict(posterior=post,policy='012R5_STOP',neural_action=neural,hybrid_action=hybrid,state=state,scores=scores)
    CHECK(action in active,'selected closed source')
    return action,dict(posterior=post,policy=policy,neural_action=neural,hybrid_action=hybrid,state=state,scores=scores)

def predictions(a,m,models,device,count):
    import nexus014cr1 as cr
    jobs=[]
    for edges in b.worlds(count):
        jobs.append(m.r.r7.Input('source-target',edges,'A','E','epistemic',12,'base'))
        jobs.extend(m.r.r7.Input('source-witness',edges,s,'E','epistemic',12,'base') for s in 'BCD')
    pred=cr.neural_solve(m,models,jobs,device,a.eval_batch)
    return pred[::4],[pred[j::4] for j in range(1,4)]+[[m.ABSTAIN]*8]

def public(pred,n,q,count):
    pp,wp=pred
    return dict(id='fixed-window',n=list(n),b=list(q),preds=pp,wp=wp,cards=[dict(pair=[s,'E'],certified=j<count,accuracy=1. if j<count else .5) for j,s in enumerate('BCDX')])

def load_internet(a,r,m,device):
    import nexus012r5 as r5
    from nexus.checkpoint import load
    ck=a.checkpoints
    for dirname,file in b.INTERNET_ARTIFACTS:
        d=ck/dirname
        for p in (d/file,d/'summary.json',d/'manifest.json'):
            CHECK(c.sha(p)==r['protected_before'][str(p)],'preflight changed '+str(p))
    ss=load(ck/'NEXUS-012R5'/'investigators.pt');inv=r5.Investigator(use_gain=ss['use_gain'][r5.PRIMARY]).to(device)
    inv.load_state_dict(ss['models'][r5.PRIMARY]);inv.eval().requires_grad_(False)
    ver=m.PremiseVerifier().to(device);ver.load_state_dict(load(ck/'NEXUS-012R6'/'premise_verifier.pt')['model']);ver.eval().requires_grad_(False)
    ep=ck/'NEXUS-012R3'/'candidate.pt';actual=c.sha(ep)
    CHECK(actual==r['protected_before'][str(ep)] and actual==r5.REF['checkpoint_sha'],'R3 evidence checkpoint integrity mismatch')
    ev=r5.r.EvidenceNet().to(device);ev.load_state_dict(load(ep)['model']);ev.eval().requires_grad_(False)
    return r5,inv,ver,ev

def investigate(a,r,models,m,device,net,prior,entries,select):
    r5,inv,ver,ev=load_internet(a,r,m,device)
    cache={k:predictions(a,m,models,device,k) for k in set(len(entries[j:j+3]) for j in range(0,len(entries),3))|{3}}
    r['internet_architecture']=dict(investigator='012R5',verifier='012R6',evidence_net='012R3 used in controlled stress only; real reliability not known',transport='013A',epistemic='fixed window, cumulative certified observations, original priors',scope='compatible new goal relative to frozen 015H memory')
    mem=copy.deepcopy(prior);trace=[];items=[];journal=[];attempts=0;learned=set();observed={};st_trace=[];uninspected=[]
    for start in range(0,len(entries),3):
        window=entries[start:start+3];count=len(window);led=Ledger([e['repo']+'@'+e['commit']+'/'+e['path'] for e in window]);pub=public(cache[count],[.5]*3,[.5]*3,count)
        active=set(range(count));tries={j:0 for j in active}
        while active and net.calls<net.budget and attempts<a.study_budget:
            action,event=choose(r5,m,inv,ver,device,pub,led.values,active,net.budget-net.calls,led.conflicts)
            if action is None:
                # Curriculum discovery is exhaustive within the bounded inventory,
                # not the OR question 'does at least one source contain material?'.
                # No fabricated evidence or premature mastery claim on R5 STOP.
                w=event['posterior']['neural'] or m.p.world_mass(pub['n']);p2=dict(pub,cards=[dict(x,certified=j in active,accuracy=1. if j in active else 0.) for j,x in enumerate(pub['cards'])]);action=m.choose(p2,led.values,w,logical=True)
                if action not in active:break
                event['policy']='012R6_remaining_curriculum_coverage'
            entry=window[action];tries[action]+=1;event.update(window=start//3,selected=entry,slot=action,before=led.snapshot());trace.append(event)
            # Classify against the fixed starting memory, not the changing memory.
            # This keeps the truth conditions of all eight worlds stable.
            usable,rows=i.inspect_sources(net,[dict(entry,path_score=0,repo_score=0)],prior,{v['source_sha256'] for v in prior.values()},a.run)
            item=rows[0];item.pop('path_score',None);item.pop('repo_score',None);items.append(item);val,status=observation(item);led.record(action,val,status)
            event.update(status=status,observed=val,after=led.snapshot(),posterior_after=posterior(m,ver,device,pub,led.values,led.conflicts))
            if val is not None or item['status']!='REJECTED' or tries[action]>=2:active.remove(action)
            if usable:
                candidate,st=study(usable,mem,select,a.study_budget-attempts,a.steps,a.seconds_per_item);attempts+=st['attempts'];st_trace.extend(st['trace']);learned.update(st['learned_source_hashes']);observed.update(st['discovered_goals']);mem=candidate;event['new_definitions']=sorted({k for x in st['trace'] for k in x.get('added',[])})
        journal.append(dict(window=start//3,public=pub,ledger=led.snapshot(),remaining=sorted(active),final=posterior(m,ver,device,pub,led.values,led.conflicts)))
        uninspected.extend(window[j] for j in sorted(active))
    r['investigation']=trace;r['sources']=items;r['epistemic_journal']=journal
    r['investigation_summary']=dict(decisions=len(trace),queries=net.calls,unknown=sum(x['observed'] is None for x in trace),max_retained=max((len(x['ledger']['values']) for x in journal),default=0),uninspected=len(uninspected),r6_choices=sum(x['policy'].startswith('012R6') for x in trace),certified_conflicts=sum(len(x['ledger']['conflicts']) for x in journal))
    r['stress']=stress(a,r5,m,inv,ver,ev,device,cache[3])
    c.write(a.run/'epistemic_journal.json',journal)
    return mem,dict(attempts=attempts,budget=a.study_budget,trace=st_trace,discovered_goals=observed,learned_source_hashes=sorted(learned),unstudied_or_blocked=sorted(set(observed)-set(mem)),uninspected_sources=uninspected,readiness_is_not_mastery=True)

FAMILIES=('ordinary','wrong_prior','transport_retry','unsupported','redundant','forced_failed_first')

def stress(a,r5,m,inv,ver,ev,device,pred):
    """Paired synthetic experiment. Teacher truth only creates replies/grades.
    R3 generates measured-history fixtures, not invented real-web histories.
    Exact same initial prior, budget and fault schedule in both arms.
    """
    rr=r5.r;rng=random.Random(151202);details=[]
    for family in FAMILIES:
        for mask in range(8):
            cases=[]
            for j in range(3):
                for trial in range(100):
                    q=rr.make_case(rng,'duplicates' if family=='redundant' else 'mixed',f'ir2-{family}-{mask}-{j}-{trial}',True)
                    if q.truth==(mask>>j&1):cases.append(q);break
                else:raise RuntimeError('fixture truth sampling exhausted')
            rows=[q.initial for q in cases];n=rr.neural_prob(ev,rows,device);bb=[rr.probability(x,'bayes') for x in rows]
            # Forced erroneous premise only in the labelled recovery family.
            if family=='wrong_prior':n=bb=[.005 if mask else .995]*3
            pub=public(pred,n,bb,3);expected=3 if mask else 16
            def reply(j,attempt):
                if family in ('transport_retry','forced_failed_first') and j==0 and attempt==1:return None,'TRANSPORT_FAILURE'
                if family=='unsupported' and j==0:return None,'UNSUPPORTED'
                if family=='redundant' and j==0 and attempt==1:return None,'DUPLICATE_NOT_INDEPENDENT'
                return (2 if mask>>j&1 else 16),'CERTIFIED_LOCAL_OBSERVATION'
            row=dict(family=family,mask=mask,expected=expected,initial_n=n,initial_b=bb,initial_candidate=m.p.candidate(pub['preds'],n,bb,'robust_targeted')[0]);
            for arm in ('reset','persistent'):
                led=Ledger(['s0','s1','s2']);active={0,1,2};tries=[0]*3;last={};trace=[];out=m.ABSTAIN
                for step in range(4):
                    obs=led.values if arm=='persistent' else last
                    post=posterior(m,ver,device,pub,obs,led.conflicts if arm=='persistent' else ())
                    if post['conclusion']!=m.ABSTAIN:out=post['conclusion'];break
                    j,event=choose(r5,m,inv,ver,device,pub,obs,active,4-step,led.conflicts if arm=='persistent' else ())
                    if family=='forced_failed_first' and step==0:j=0;event['policy']='FORCED_FAILED_QUERY_TEST_ONLY'
                    if j is None:break
                    used=dict(obs);tries[j]+=1;v,status=reply(j,tries[j]);led.record(j,v,status);last={} if v is None else {j:v};event.update(slot=j,value=v,status=status,used_observations=used);trace.append(event)
                    if v is not None or tries[j]>=2 or status=='UNSUPPORTED':active.remove(j)
                obs=led.values if arm=='persistent' else last;final=posterior(m,ver,device,pub,obs,led.conflicts if arm=='persistent' else ())
                out=final['conclusion'];row[arm]=dict(answer=out,queries=len(trace),trace=trace,ledger=led.snapshot(),final=final)
            # Even with full available evidence, unsupported source zero may
            # leave existence unidentifiable. Grade as justified abstention.
            known={j:(2 if mask>>j&1 else 16) for j in range(3) if not (family=='unsupported' and j==0)}
            # Independent truth contract, not model's own world predictions.
            row['recoverable']=any(v==2 for v in known.values()) or len(known)==3
            details.append(row)
    def score(arm):
        z=[x for x in details if x['recoverable']];bad=[x for x in z if x['initial_candidate'] not in (m.ABSTAIN,x['expected'])]
        return dict(total=len(details),recoverable=len(z),correct=sum(x[arm]['answer']==x['expected'] for x in details),recoverable_correct=sum(x[arm]['answer']==x['expected'] for x in z),wrong=sum(x[arm]['answer'] not in (m.ABSTAIN,x['expected']) for x in details),unjustified_accept=sum(not x['recoverable'] and x[arm]['answer']!=m.ABSTAIN for x in details),abstain=sum(x[arm]['answer']==m.ABSTAIN for x in details),queries=sum(x[arm]['queries'] for x in details),wrong_initial=len(bad),wrong_to_right=sum(x[arm]['answer']==x['expected'] for x in bad))
    result={arm:score(arm) for arm in ('reset','persistent')}
    # Contradictory certified local observations on same identity must quarantine.
    led=Ledger(['x','y','z']);led.record(0,2,'first');led.record(0,16,'conflicting');led.record(0,2,'repeat')
    p=public(pred,[.5]*3,[.5]*3,3);z=posterior(m,ver,device,p,led.values,led.conflicts)
    result['conflict_quarantine']=bool(led.conflicts=={0} and not led.values and z['conclusion']==m.ABSTAIN)
    result['details']=details;return result

def self_test():
    tests=[]
    def check(name,condition):CHECK(condition,name);tests.append(name)
    L=Ledger(['a','b','c']);L.record(0,16,'known');L.record(1,None,'unsupported');L.record(2,2,'known');check('persistent two known',L.values=={0:16,2:2});check('unknown retained in journal',len(L.events)==3 and 1 not in L.values)
    L.record(0,16,'duplicate');check('duplicate not independent',len(L.values)==2);L.record(0,2,'contradiction');check('quarantine conflicting source',L.conflicts=={0} and L.values=={2:2});L.record(0,16,'retry');check('quarantine not silently cleared',0 not in L.values)
    check('eligible positive',observation(dict(status='ELIGIBLE',goals=['x']))[0]==2);check('rejected syntax unknown',observation(dict(status='NO_COMPATIBLE_NEW_GOALS',rejected_goals={'x':'syntax'}))[0] is None);check('scope negative',observation(dict(status='NO_COMPATIBLE_NEW_GOALS',rejected_goals={}))[0]==16);check('failed fetch unknown',observation(dict(status='REJECTED'))[0] is None)
    check('marginal identity',marginal([0,0,0,0,0,1,0,0])==[1,0,1]);check('snapshot isolated',L.snapshot()['values']=={2:2});q=L.snapshot();q['values'].clear();check('snapshot mutation safe',L.values=={2:2})
    print('SELF-TEST',len(tests),'PASS',flush=True);return tests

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
    baseline=c.read(a.bridge_run/'summary.json')
    CHECK(baseline['status']=='SYSTEM_INTERNET_BRIDGE_PASS' and baseline['protected_unchanged'] and all(baseline['gates'].values()),'015IR1 baseline invalid')
    for pp,sha in baseline['protected_after'].items():
        CHECK(Path(pp).is_file() and c.sha(pp)==sha,'015IR1 protected artifact changed: '+pp)
        protected[pp]=sha
    for name in ('summary.json','formal_memory.json','notation_map.json','study.json','source_catalog.json'):
        pp=a.bridge_run/name;protected[str(pp)]=c.sha(pp)
    CHECK(c.sha(a.bridge_run/'formal_memory.json')==baseline['memory_sha256'] and c.sha(a.bridge_run/'notation_map.json')==baseline['notation_sha256'],'015IR1 memory mismatch')
    protected[str(Path(b.__file__))]=c.sha(Path(b.__file__))
    b.internet_preflight(a.checkpoints,r)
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
    # Paired counterfactual: use the same public inventory, initial memory and
    # exam scope as 015I. Never discard the successful 015I artifacts.
    oldroot=a.catalogue_run; old=c.read(oldroot/'summary.json')
    CHECK(old['status']=='SYSTEM_SOURCE_DISCOVERY_PASS' and old['protected_unchanged'] and all(old['gates'].values()),'015I not validated')
    CHECK(c.sha(oldroot/'formal_memory.json')==old['memory_sha256'] and c.sha(oldroot/'notation_map.json')==old['notation_sha256'],'015I memory mismatch')
    for pp in (oldroot/'summary.json',oldroot/'formal_memory.json',oldroot/'notation_map.json',oldroot/'source_catalog.json',Path(i.__file__)):
        r['protected_before'][str(pp)]=c.sha(pp)
    entries=b.catalogue(c.read(oldroot/'source_catalog.json'))
    CHECK(entries==b.catalogue(old),'015I public inventory mismatch')
    r['discovery']=dict(mode='paired_public_inventory',file_inventory=entries,eligible_files=len(entries),no_old_source_outcomes_used=True)
    (a.run/'sources').mkdir()
    mem,study_result=investigate(a,r,models,m,device,net,prior,entries,select)
    journal_hash=c.sha(a.run/'epistemic_journal.json');r['journal_sha256']=journal_hash;r['study']=study_result;r['new_definitions']=sorted(set(mem)-set(prior));print('STUDY',r['new_definitions'],flush=True)
    c.write(a.run/'source_catalog.json',dict(discovery=r['discovery'],sources=r['sources'],network_trace=net.trace,investigation=r['investigation']))
    # Freeze acquired candidate prior to any examination or reference answers.
    out=a.run/'formal_memory.json';c.write(out,mem);mh=c.sha(out);mem=c.read(out);r['memory_sha256']=mh
    nm=a.run/'notation_map.json';c.write(nm,nt);nh=c.sha(nm);r['notation_sha256']=nh
    c.write(a.run/'study.json',study_result);sh=c.sha(a.run/'study.json');catalog_hash=c.sha(a.run/'source_catalog.json')
    snapshots={str(p):c.sha(p) for p in (a.run/'sources').glob('*.snapshot')}
    rows=examination(a.exam_seed,a.per_goal);nohlr=g.Selector(lambda mask:[tuple(-1 for _ in row) for row in mask]);arms=('before','integrated','symbolic_control','no_hlr')
    for exam_idx,x in enumerate(rows):
        for arm,mm,ss in [('before',prior,select),('integrated',mem,select),('symbolic_control',mem,symbol),('no_hlr',mem,nohlr)]:x[arm]=call(x['goal'],x['args'],mm,ss,a.steps,a.seconds_per_item)
        print('EXAM',exam_idx+1,len(rows),x['goal'],x['args'],flush=True)
    for x in rows:x['expected']=grade_value(x['goal'],x['args'])
    r['exam_details']=rows;r['exam']={arm:grade(rows,arm) for arm in arms};r['by_goal']={name:{arm:grade([x for x in rows if x['goal']==name],arm) for arm in arms} for name in sorted({x['goal'] for x in rows})}
    r['ir1_lost_correct']=sum(x['integrated']['answer']!=x['expected'] for x in rows if any(y['goal']==x['goal'] and y['args']==list(x['args']) and y['integrated']['answer']==y['expected'] for y in baseline['exam_details']));r['ir1_exam_scope_match']=sorted((x['goal'],tuple(x['args'])) for x in rows)==sorted((x['goal'],tuple(x['args'])) for x in baseline['exam_details']);r['unexamined_new_definitions']=sorted(set(r['new_definitions'])-set(r['by_goal']))
    # Replay every previous formal-math item, plus the same historical neural
    # and procedural retention suites used in 015H. No old grade used in study.
    replays=[]
    for replay_idx,item in enumerate(prev['math_retention_details']+prev['fresh_exam_details']):
        q=item['expr'];z=g.attempt(q,mem,select,nt,a.steps,a.seconds_per_item);replays.append(dict(expr=q,integrated=z,expected=item['expected'],old_answer=item['integrated']['answer']));print('RETENTION MATH',replay_idx+1,len(prev['math_retention_details'])+len(prev['fresh_exam_details']),flush=True)
    r['math_retention_details']=replays;r['math_retention']=h.grade(replays,'integrated');r['math_lost_correct']=sum(x['old_answer']==x['expected'] and x['integrated']['answer']!=x['expected'] for x in replays)
    pf=a.checkpoints/'NEXUS-015F-PREREQUISITE-DISCOVERY';pfs=c.read(pf/'summary.json');fm=pf/'adaptive_memory.json';CHECK(c.sha(fm)==pfs['memory_sha256']['adaptive'],'015F memory mismatch');retained=c.read(fm)
    for stage,dirname,field in [('015d','NEXUS-015D-PROCEDURAL-ACQUISITION','after'),('015e','NEXUS-015E-HIERARCHICAL-LEARNING','hierarchical'),('015f','NEXUS-015F-PREREQUISITE-DISCOVERY','adaptive')]:
        p=c.read(a.checkpoints/dirname/'summary.json');r[stage+'_retention']=f.replay(p['details'],r9,models,device,a.eval_batch,retained,field)
    r['history_after']=history();r['dr2_after']=c.dr2_probe(a,m,models,parser,lang,dr,control,device)
    r['hlr_trace']=select.trace;r['hlr_calls']=select.calls;r['hlr_unique_patterns']=len(select.cache)
    r['new_source_bytes']=bool(set(study_result['learned_source_hashes'])-{v['source_sha256'] for v in prior.values()})
    r['gates']=dict(discovered_live_source=bool(study_result['learned_source_hashes']),prior_preserved=all(c.digest(mem.get(k))==c.digest(v) for k,v in prior.items()),new_knowledge_gain=r['exam']['integrated']['correct']>r['exam']['before']['correct'],integrated_mastery=all(x['integrated']['correct']/x['integrated']['total']>=a.mastery for x in r['by_goal'].values()),no_wrong_accept=r['exam']['integrated']['wrong']==r['math_retention']['wrong']==0,memory_frozen=c.sha(out)==mh and c.sha(nm)==nh and c.sha(a.run/'study.json')==sh and c.sha(a.run/'source_catalog.json')==catalog_hash and all(c.sha(p)==v for p,v in snapshots.items()),retention=r['math_lost_correct']==0 and r['history_before']==r['history_after'] and r['dr2_before']==r['dr2_after'] and all(r[k]['matches']==r[k]['total'] for k in ('015d_retention','015e_retention','015f_retention')) and c.tensor_hash(models['core'])==core)
    r['gates']['original_investigation_executed']=bool(r['investigation']) and any(x.get('observed') is not None for x in r['investigation']);r['comparison_to_015i']=dict(previous_exam=old['exam']['integrated'],previous_fetches=sum(x['kind']=='FETCH' for x in old['network_trace']),current_fetches=net.calls,previous_definitions=old['new_definitions'],current_definitions=r['new_definitions']);st=r['stress'];s=st['persistent'];base=st['reset'];r['gates'].update(ir1_retained=r['ir1_exam_scope_match'] and r['ir1_lost_correct']==0 and all(c.digest(mem.get(k))==c.digest(v) for k,v in c.read(a.bridge_run/'formal_memory.json').items()),journal_frozen=c.sha(a.run/'epistemic_journal.json')==journal_hash,stress_safe=s['wrong']==s['unjustified_accept']==0 and st['conflict_quarantine'],stress_recovery=s['wrong_initial']>0 and s['wrong_to_right']==s['wrong_initial'] and s['recoverable_correct']==s['recoverable'],persistence_gain=s['recoverable_correct']>base['recoverable_correct']);r['status']='SYSTEM_PERSISTENT_INVESTIGATION_PASS' if all(r['gates'].values()) else 'SYSTEM_PERSISTENT_INVESTIGATION_PARTIAL';print('EXAM',r['exam'],'STRESS',base,s,'GATES',r['gates'],flush=True)


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--run',type=Path,default=Path('runs/NEXUS-015IR2-PERSISTENT-INVESTIGATION'));p.add_argument('--bridge-run',type=Path,default=Path('runs/NEXUS-015IR1-INTERNET-BRIDGE-R4'));p.add_argument('--previous',type=Path,default=Path('runs/NEXUS-015H-CURRICULUM-DISCOVERY'));p.add_argument('--catalogue-run',type=Path,default=Path('runs/NEXUS-015I-SOURCE-DISCOVERY'));p.add_argument('--checkpoints',type=Path,default=Path('runs'));p.add_argument('--device',choices=('cpu','cuda','auto'),default='cpu');p.add_argument('--threads',type=int,default=4);p.add_argument('--eval-batch',type=int,default=12);p.add_argument('--history-cases',type=int,default=8);p.add_argument('--steps',type=int,default=4000000);p.add_argument('--seconds-per-item',type=float,default=15);p.add_argument('--network-budget',type=int,default=16);p.add_argument('--study-budget',type=int,default=24);p.add_argument('--per-goal',type=int,default=12);p.add_argument('--mastery',type=float,default=.90);p.add_argument('--exam-seed',type=int,default=150919);p.add_argument('--self-test',action='store_true');a=p.parse_args();tests=self_test()
    if a.self_test:return
    CHECK(1<=a.threads<=16 and 1<=a.eval_batch<=32 and 1<=a.history_cases<=64 and 1000<=a.steps<=30000000 and 1<=a.seconds_per_item<=60 and 1<=a.network_budget<=24 and 1<=a.study_budget<=48 and 1<=a.per_goal<=24 and .9<=a.mastery<=1,'invalid budget');a.run.mkdir(parents=True,exist_ok=False);t=time.perf_counter()
    r=dict(stage='NEXUS-015IR2',status='BLOCKED',new_parameters=0,weight_updates=0,self_tests=tests,limits=['Fixed three-source windows; journal retained across windows, no joint posterior over entire catalogue.','Same live catalogue, frozen initial memory; no new web domain.','Local compatibility is not mathematical truth or publisher reliability. Real source history remains neutral.','Synthetic fault and reliability experiment separate from live study.','Reset control is a deliberately memoryless variant of the same stable-window policy, not exact IR1 replay.','No new model or automatic promotion.'])
    try:run(a,r)
    except Exception as exc:r.update(status='ERROR',error=str(exc),traceback=traceback.format_exc());print(r['traceback'],flush=True)
    finally:
        if 'protected_before' in r:
            r['protected_after']={p:c.sha(p) if Path(p).is_file() else None for p in r['protected_before']};r['protected_unchanged']=r['protected_before']==r['protected_after']
            if not r['protected_unchanged']:r['status']='INTEGRITY_FAILURE'
        r['seconds']=time.perf_counter()-t;c.write(a.run/'summary.json',r);out=a.run.parent/(a.run.name+'_report_'+str(time.time_ns())+'.zip')
        with zipfile.ZipFile(out,'x',zipfile.ZIP_DEFLATED) as z:
            z.write(a.run/'summary.json','summary.json');z.write(Path(__file__),'source/'+Path(__file__).name)
            for k in ('formal_memory.json','notation_map.json','study.json','source_catalog.json','epistemic_journal.json'):
                if (a.run/k).is_file():z.write(a.run/k,k)
        print(r['status'],'REPORT',out,flush=True)
    if r['status'] in ('ERROR','INTEGRITY_FAILURE'):raise SystemExit(1)
if __name__=='__main__':main()
