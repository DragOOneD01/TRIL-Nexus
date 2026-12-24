"""015IR1: restore 012R5/R6 investigation for Academy, paired catalogue replay.
Uses 015I's *public file inventory only*, not its source outcomes or exam answers.
Re-fetches selected commit-pinned files using 013A. Same 015H starting memory and
015I examination; protects the already acquired 015I memory. No training or edits
of existing modules. Source usefulness is a local parse/closure observation,
not a claim of independent mathematical truth or publisher reliability.
"""
import argparse, copy, hashlib, json, time, traceback, zipfile
from pathlib import Path
from types import SimpleNamespace
import nexus015i as i

g,h,c,f=i.g,i.h,i.c,i.f
CHECK=c.require
SEED=i.SEED
Network,make_library,study,call,examination,grade_value,grade=(i.Network,i.make_library,i.study,i.call,i.examination,i.grade_value,i.grade)

def catalogue(report):
    # Strip all heuristic scores, actual results and previous source choices.
    fields=('repo','commit','path','blob','size')
    out=[];seen=set()
    for raw in report['discovery']['file_inventory']:
        e={k:raw[k] for k in fields};i.validate_entry(e)
        key=(e['repo'],e['commit'],e['path'])
        CHECK(key not in seen,'duplicate catalogue entry');seen.add(key);out.append(e)
    return sorted(out,key=lambda e:(e['repo'],e['path'],e['commit']))

def worlds(count):
    """Three uncertainty bits: does a candidate document contain compatible
    new material? One path per candidate; no content/answer is known yet.
    Target A->E; witnesses B/C/D->E (two hops through intermediates).
    """
    CHECK(1<=count<=3,'invalid window')
    slots='BCD';mids='FGH';nodes='ABCDEFGHIJKL'
    base={('A',slots[j]) for j in range(count)}|{(mids[j],'E') for j in range(count)}
    base|={('L',x) for x in nodes if x!='L'}
    out=[]
    for mask in range(8):
        edges=base|{(slots[j],mids[j]) for j in range(count) if mask>>j&1}
        out.append(tuple(sorted(edges)))
    return out

def observations(item):
    # A transport failure or unsupported source is UNKNOWN, not a negative.
    if item['status']=='ELIGIBLE':return 2
    if item['status']=='NO_COMPATIBLE_NEW_GOALS':return 16
    return None

def choose_action(r5,r6,net,verifier,torch,device,pp,wp,count,left):
    # The historic Investigator uses three source cards. No empirical reliability
    # history is available for this predicate, so all counts are honestly zero.
    # Known shared repository ancestry is not counted as independent evidence.
    cards=[r5.r.Card(j,0,0,0,0,0,0,0) if j<count else None for j in range(3)]
    u=tuple(0 if j<count else 3 for j in range(3));left=min(left,9-sum(u))
    CHECK(left>0,'empty acquisition budget')
    n=b=[.5]*3
    state=r5.public_state(pp,(n,b),cards,u)
    x,gg=r5.tensor_state(state,left)
    with torch.no_grad():scores=net(torch.tensor([x],dtype=torch.float32,device=device),torch.tensor([gg],dtype=torch.float32,device=device))[0].cpu().tolist()
    row={'states':{u:state},'policy':{r5.PRIMARY:{(u,left):scores}}}
    neural=r5.action(row,r5.PRIMARY,u,left,None)
    original_hybrid=r5.action(row,'hybrid',u,left,None)
    # R6's witness is the directly verifiable *local content property* after
    # fetching. No fabricated reliability statistics or hidden witness values.
    pub=dict(id='academy-catalogue',n=n,b=b,preds=pp,wp=wp,cards=[dict(pair=[s,'E'],certified=j<count,accuracy=1. if j<count else .5) for j,s in enumerate('BCDX')])
    weights=r6.neural(verifier,pub,{},device);inds=r6.allowed(pub,{})
    consensus=r6.consensus(pub,inds)
    action=original_hybrid;policy='012R5_hybrid'
    # A voluntary STOP under uncalibrated source cards is not proof of no useful
    # material. Original R6 acquisition can investigate a certified observation.
    # This is explicit orchestration, not a replacement neural score.
    if action==r5.STOP and consensus!=16:
        j=r6.choose(pub,{},weights,logical=True)
        if j is not None and j<count:action=j;policy='012R6_certified_query_after_R5_STOP'
    if action!=r5.STOP:CHECK(0<=action<count,'selected unavailable source')
    trace=dict(neural_action=neural,r5_hybrid_action=original_hybrid,action=action,policy=policy,source_scores=scores,public_state=state,world_predictions=pp,witness_predictions=wp,r6_weights_before=weights,r6_consensus_before=consensus,zero_history_cards=True)
    return action,pub,trace

INTERNET_ARTIFACTS=(('NEXUS-012R5','investigators.pt'),('NEXUS-012R6','premise_verifier.pt'))

def internet_preflight(ck,r,source_root=None):
    """Historical score is evidence, not a component-only promotion gate.
    Production provenance and integrity remain mandatory. Never use pilot/oracle
    or silently substitute a different checkpoint.
    """
    checks=r.setdefault('internet_checkpoint_audit',{})
    protected=r.setdefault('protected_before',{})
    def protect(p,expected=None):
        actual=c.sha(p)
        if expected is not None:CHECK(actual==expected,'checkpoint/manifest hash mismatch: '+str(p))
        if str(p) in protected:CHECK(actual==protected[str(p)],'protected hash mismatch: '+str(p))
        protected[str(p)]=actual
    for dirname,file in INTERNET_ARTIFACTS:
        d=ck/dirname;s=c.read(d/'summary.json');manifest=c.read(d/'manifest.json')
        audit=dict(historical_pass_all=s.get('pass_all'),historical_advantage=s.get('advantage_demonstrated'),small=manifest.get('small'),oracle_worlds=manifest.get('oracle_worlds'),pilot=manifest.get('pilot'),historical_exams=[dict(pass_all=e.get('pass_all'),checks=e.get('checks')) for e in s.get('exams',[])],integrity_verified=False)
        checks[dirname]=audit
        print('INTERNET PREFLIGHT',dirname,json.dumps(audit,ensure_ascii=False),flush=True)
        CHECK(type(audit['historical_pass_all']) is bool,dirname+' missing historical pass_all')
        # R5 serializes pilot; the original R6 writer does not. In R6,
        # --pilot requires both --small and --oracle-worlds, so explicit
        # false flags already exclude a pilot run. Never treat null as false.
        pilot_ok=(audit['pilot'] is False or (dirname=='NEXUS-012R6' and 'pilot' not in manifest))
        audit['pilot_field_present']='pilot' in manifest
        audit['pilot_excluded_by']='explicit_false' if audit['pilot'] is False else 'R6_small_and_oracle_worlds_flags' if pilot_ok else None
        CHECK(audit['small'] is False and audit['oracle_worlds'] is False and pilot_ok,dirname+' not a production checkpoint (see INTERNET PREFLIGHT flags)')
        hashes=s.get('output_hashes',{})
        for name in (file,'manifest.json'):
            CHECK(isinstance(hashes.get(name),str) and len(hashes[name])==64,dirname+' missing historical hash: '+name)
            protect(d/name,hashes[name])
        protect(d/'summary.json')
        audit['integrity_verified']=True
    for name in ('nexus012r3.py','nexus012r4.py','nexus012r5.py','nexus012r6.py','nexus013a.py'):
        p=(source_root if source_root is not None else Path(__file__).resolve().parent)/name
        expected=c.read(ck/'NEXUS-012R6'/'manifest.json')['sources'].get(name)
        protect(p,expected)

def investigate(a,r,models,m,device,net,prior,entries,select):
    import torch,nexus012r5 as r5,nexus014cr1 as cr
    from nexus.checkpoint import load
    ck=a.checkpoints
    # Preflight already checked provenance and recorded historical outcomes.
    # Recheck just before loading, against the same recorded hashes.
    for dirname,file in INTERNET_ARTIFACTS:
        d=ck/dirname
        for p in (d/file,d/'summary.json',d/'manifest.json'):
            CHECK(c.sha(p)==r['protected_before'][str(p)],'preflight artifact changed: '+str(p))
    ss=load(ck/'NEXUS-012R5'/'investigators.pt');inv=r5.Investigator(use_gain=ss['use_gain'][r5.PRIMARY]).to(device)
    inv.load_state_dict(ss['models'][r5.PRIMARY]);inv.eval().requires_grad_(False)
    verifier=m.PremiseVerifier().to(device);verifier.load_state_dict(load(ck/'NEXUS-012R6'/'premise_verifier.pt')['model']);verifier.eval().requires_grad_(False)
    r['internet_architecture']=dict(investigator='012R5/'+r5.PRIMARY,premise_verifier='012R6',transport='013A via unchanged 015I Network.raw',source_evidence='local content verification; no empirical source accuracy history',evidence_net='not used for uncalibrated reliability; priors neutral',source_scores='original 012R5; no lexical ranking')
    pending=list(entries);mem=copy.deepcopy(prior);trace=[];ledger=[];study_trace=[];learned=set();observed={};attempts=0
    r['investigation']=trace;r['sources']=ledger
    while pending and net.calls<net.budget and attempts<a.study_budget:
        window=pending[:3];count=len(window);jobs=[]
        for edges in worlds(count):
            jobs.append(m.r.r7.Input('source-target',edges,'A','E','epistemic',12,'base'))
            jobs.extend(m.r.r7.Input('source-witness',edges,s,'E','epistemic',12,'base') for s in 'BCD')
        pred=cr.neural_solve(m,models,jobs,device,a.eval_batch)
        pp=pred[::4];wp=[pred[j::4] for j in range(1,4)]+[[m.ABSTAIN]*8]
        action,pub,event=choose_action(r5,m,inv,verifier,torch,device,pp,wp,count,net.budget-net.calls)
        event['window']=copy.deepcopy(window);trace.append(event)
        if action==r5.STOP:event['status']='STOP';break
        entry=window[action];pending.remove(entry);event['selected']=entry
        # i.inspect_sources expects the historic score fields for ordering; a
        # single selected entry makes ordering unnecessary. Constant placeholders
        # are not policy inputs and cannot rank anything.
        selected=dict(entry,path_score=0,repo_score=0)
        usable,items=i.inspect_sources(net,[selected],mem,{v['source_sha256'] for v in mem.values()},a.run)
        item=items[0];item.pop('path_score',None);item.pop('repo_score',None);ledger.append(item);obs=observations(item)
        event['status']=item['status'];event['observed']=obs
        if obs is not None:
            ob={action:obs};inds=m.allowed(pub,ob);weights=m.neural(verifier,pub,ob,device)
            event.update(r6_compatible=inds,r6_consensus_after=m.consensus(pub,inds) if inds else m.ABSTAIN,r6_weights_after=weights)
            if not inds:
                event['status']='CERTIFIED_OBSERVATION_CONFLICT';continue
        if usable:
            candidate,st=study(usable,mem,select,a.study_budget-attempts,a.steps,a.seconds_per_item)
            attempts+=st['attempts'];study_trace.extend(st['trace']);learned.update(st['learned_source_hashes']);observed.update(st['discovered_goals']);mem=candidate;event['new_definitions']=sorted({k for x in st['trace'] for k in x.get('added',[])})
    r['investigation_summary']=dict(decisions=len(trace),queries=net.calls,neural_choices=sum(e['action']<3 and e['action']==e['neural_action'] for e in trace),r5_hybrid_overrides=sum(e['action']<3 and e['policy']=='012R5_hybrid' and e['action']!=e['neural_action'] for e in trace),r6_fallback_queries=sum(e['policy']=='012R6_certified_query_after_R5_STOP' for e in trace),certified_conflicts=sum(e['status']=='CERTIFIED_OBSERVATION_CONFLICT' for e in trace),unknown_observations=sum(e.get('selected') is not None and e.get('observed') is None for e in trace),remaining_sources=len(pending))
    return mem,dict(attempts=attempts,budget=a.study_budget,trace=study_trace,discovered_goals=observed,learned_source_hashes=sorted(learned),unstudied_or_blocked=sorted(set(observed)-set(mem)),uninspected_sources=pending,readiness_is_not_mastery=True)

def self_test():
    import random
    # Adapter-only tests; no neural inference or hidden answers in this fixture.
    tests=[]
    def test(name,ok):CHECK(ok,name);tests.append(name)
    for n in (1,2,3):
        ws=worlds(n);test('eight worlds '+str(n),len(ws)==8)
        for mask,ed in enumerate(ws):
            for j in range(n):CHECK((('BCD'[j],'FGH'[j]) in ed)==bool(mask>>j&1),'wrong world encoding')
        test('source bit encoding '+str(n),True)
    test('positive observation',observations({'status':'ELIGIBLE'})==2)
    test('negative observation',observations({'status':'NO_COMPATIBLE_NEW_GOALS'})==16)
    test('failure is unknown',observations({'status':'REJECTED'}) is None)
    x=dict(repo='rocq-prover/rocq',commit='a'*40,path='theories/Nat.v',blob='b'*40,size=10,path_score=99,repo_score=99,status='ELIGIBLE',goals=['secret'])
    y=dict(x,path='theories/Alpha.v',path_score=0)
    entries=catalogue({'discovery':{'file_inventory':[x,y]},'exam':{'secret':1}})
    test('no score or outcome passed',all(set(e)=={'repo','commit','path','blob','size'} for e in entries))
    test('canonical unranked ordering',entries[0]['path']==y['path'])
    test('ordering independent of old ranking',entries==catalogue({'discovery':{'file_inventory':[dict(y,path_score=1000),dict(x,path_score=-1)]}}))
    test('exam scope unchanged',len(examination(SEED,12))==132)
    # Exercise the actual preflight on temporary artifacts, including the
    # historical FAIL condition that caused the previous startup error.
    import tempfile,contextlib,io
    with tempfile.TemporaryDirectory() as tmp:
        root=Path(tmp);src=root/'src';src.mkdir()
        for name in ('nexus012r3.py','nexus012r4.py','nexus012r5.py','nexus012r6.py','nexus013a.py'):(src/name).write_bytes(name.encode())
        for dirname,file in INTERNET_ARTIFACTS:
            dd=root/dirname;dd.mkdir();(dd/file).write_bytes(file.encode())
            manifest=dict(small=False,oracle_worlds=False,sources={name.name:c.sha(name) for name in src.iterdir()})
            if dirname=='NEXUS-012R5':manifest['pilot']=False
            c.write(dd/'manifest.json',manifest)
            c.write(dd/'summary.json',dict(pass_all=dirname!='NEXUS-012R5',exams=[],output_hashes={name:c.sha(dd/name) for name in (file,'manifest.json')}))
        def preflight_test():
            report={}
            with contextlib.redirect_stdout(io.StringIO()):internet_preflight(root,report,src)
            return report
        result=preflight_test();test('historical R5 FAIL recorded, production artifact accepted',result['internet_checkpoint_audit']['NEXUS-012R5']['historical_pass_all'] is False and result['internet_checkpoint_audit']['NEXUS-012R5']['integrity_verified'])
        audit=result['internet_checkpoint_audit']['NEXUS-012R6']
        test('original R6 schema without pilot accepted',audit['integrity_verified'] and not audit['pilot_field_present'] and audit['pilot_excluded_by']=='R6_small_and_oracle_worlds_flags')
        def reject(label,expected):
            try:preflight_test()
            except RuntimeError as e:test(label,expected in str(e))
            else:test(label,False)
        dd=root/'NEXUS-012R5';path=dd/'investigators.pt';original=path.read_bytes();path.write_bytes(b'changed');reject('changed checkpoint rejected','hash mismatch');path.write_bytes(original)
        mp=dd/'manifest.json';manifest=c.read(mp);summary=c.read(dd/'summary.json')
        for flag in ('small','oracle_worlds','pilot'):
            c.write(mp,dict(manifest,**{flag:True}));c.write(dd/'summary.json',dict(summary,output_hashes=dict(summary['output_hashes'],**{'manifest.json':c.sha(mp)})))
            reject(flag+' checkpoint rejected','not a production checkpoint')
        def replace_manifest(mp,summary,manifest):
            c.write(mp,manifest);c.write(mp.parent/'summary.json',dict(summary,output_hashes=dict(summary['output_hashes'],**{'manifest.json':c.sha(mp)})))
        replace_manifest(mp,summary,{k:v for k,v in manifest.items() if k!='pilot'})
        reject('R5 missing pilot rejected','not a production checkpoint')
        replace_manifest(mp,summary,manifest)
        dd=root/'NEXUS-012R6';mp=dd/'manifest.json';manifest=c.read(mp);summary=c.read(dd/'summary.json')
        for flag in ('small','oracle_worlds','pilot'):
            replace_manifest(mp,summary,dict(manifest,**{flag:True}))
            reject('R6 '+flag+' true rejected','not a production checkpoint')
        for flag in ('small','oracle_worlds'):
            replace_manifest(mp,summary,{k:v for k,v in manifest.items() if k!=flag})
            reject('R6 '+flag+' absent rejected','not a production checkpoint')
        replace_manifest(mp,summary,dict(manifest,pilot=None))
        reject('R6 explicit null pilot rejected','not a production checkpoint')
        replace_manifest(mp,summary,manifest)
        test('R6 original manifest restored and accepted',preflight_test()['internet_checkpoint_audit']['NEXUS-012R6']['integrity_verified'])
    print('SELF-TEST',len(tests),'PASS (adapter and preflight fixtures)',flush=True);return tests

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
    internet_preflight(a.checkpoints,r)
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
    entries=catalogue(c.read(oldroot/'source_catalog.json'))
    CHECK(entries==catalogue(old),'015I public inventory mismatch')
    r['discovery']=dict(mode='paired_public_inventory',file_inventory=entries,eligible_files=len(entries),no_old_source_outcomes_used=True)
    (a.run/'sources').mkdir()
    mem,study_result=investigate(a,r,models,m,device,net,prior,entries,select)
    r['study']=study_result;r['new_definitions']=sorted(set(mem)-set(prior));print('STUDY',r['new_definitions'],flush=True)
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
    r['unexamined_new_definitions']=sorted(set(r['new_definitions'])-set(r['by_goal']))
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
    r['gates']['original_investigation_executed']=bool(r['investigation']) and any(x.get('observed') is not None for x in r['investigation']);r['comparison_to_015i']=dict(previous_exam=old['exam']['integrated'],previous_fetches=sum(x['kind']=='FETCH' for x in old['network_trace']),current_fetches=net.calls,previous_definitions=old['new_definitions'],current_definitions=r['new_definitions']);r['status']='SYSTEM_INTERNET_BRIDGE_PASS' if all(r['gates'].values()) else 'SYSTEM_INTERNET_BRIDGE_PARTIAL';print('EXAM',r['exam'],'GATES',r['gates'],flush=True)

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--run',type=Path,default=Path('runs/NEXUS-015IR1-INTERNET-BRIDGE'));p.add_argument('--previous',type=Path,default=Path('runs/NEXUS-015H-CURRICULUM-DISCOVERY'));p.add_argument('--catalogue-run',type=Path,default=Path('runs/NEXUS-015I-SOURCE-DISCOVERY'));p.add_argument('--checkpoints',type=Path,default=Path('runs'));p.add_argument('--device',choices=('cpu','cuda','auto'),default='cpu');p.add_argument('--threads',type=int,default=4);p.add_argument('--eval-batch',type=int,default=12);p.add_argument('--history-cases',type=int,default=8);p.add_argument('--steps',type=int,default=4000000);p.add_argument('--seconds-per-item',type=float,default=15);p.add_argument('--network-budget',type=int,default=16);p.add_argument('--study-budget',type=int,default=24);p.add_argument('--per-goal',type=int,default=12);p.add_argument('--mastery',type=float,default=.90);p.add_argument('--exam-seed',type=int,default=150919);p.add_argument('--self-test',action='store_true');a=p.parse_args();tests=self_test()
    if a.self_test:return
    CHECK(1<=a.threads<=16 and 1<=a.eval_batch<=32 and 1<=a.history_cases<=64 and 1000<=a.steps<=30000000 and 1<=a.seconds_per_item<=60 and 1<=a.network_budget<=24 and 1<=a.study_budget<=48 and 1<=a.per_goal<=24 and .9<=a.mastery<=1,'invalid budget');a.run.mkdir(parents=True,exist_ok=False);t=time.perf_counter()
    r=dict(stage='NEXUS-015IR1',status='BLOCKED',new_parameters=0,weight_updates=0,self_tests=tests,limits=['Paired replay of 015I public inventory; no new repository discovery in this stage. 015I successful memory preserved.','012R5 originally models three uncertain binary relational claims, not web search ranking; adapter tests transfer. Unknown source histories remain neutral.','012R6 certification is about observable compatible source content, not mathematical truth or source reputation.','Same 015H starting memory, 015I exam and retention; symbolic control is diagnostic.','No automatic promotion or component-only gate.'])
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
