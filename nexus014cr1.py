"""014C-R1: frozen cognitive verification of competing language interpretations.
One positive directed-road clause per document is designated ambiguous by the
fixture, not detected automatically. Other clauses use original 011 syntax.
Historical 012R6 worlds are replayed as complete graphs (not disputed premises).
Certified distance observations are simulated, independently of parser/HLR.
No training, no checkpoint changes, no teacher in the inference path.
"""
import argparse, collections, hashlib, itertools, json, random, time, traceback, zipfile
from pathlib import Path
from types import SimpleNamespace

SEED=141501
LABELS=('G12','G21')
ABSTAIN=-1
TEMPLATES=(('a road goes from {a} to {b}.',0),('a road goes to {b} from {a}.',1),('the road from {a} goes to {b}.',0),('the road to {b} goes from {a}.',1),('{a} is the source of the road to {b}.',0),('{b} is the target of the road from {a}.',1),('from {a} begins the road to {b}.',0),('at {b} ends the road from {a}.',1))

def require(ok,msg):
    if not ok: raise RuntimeError(msg)

def read(p): return json.loads(p.read_text(encoding='utf-8'))

def sha(p):
    h=hashlib.sha256()
    with p.open('rb') as f:
        for b in iter(lambda:f.read(1024*1024),b''): h.update(b)
    return h.hexdigest()

def edge_for(mentions,label):
    if label not in LABELS or len(mentions)!=2 or mentions[0]==mentions[1]: return None
    return tuple(mentions if label=='G12' else mentions[::-1])

def hypothesis_graphs(base,mentions):
    out=[]
    for label in LABELS:
        e=edge_for(mentions,label)
        if e is None or e in base: return None
        out.append(tuple(sorted((*base,e))))
    if out[0]==out[1]: return None
    return out

def menu_for(graphs,mentions,target,limit):
    # Only public candidate edges and query endpoints. No reference graph or
    # witness answers. Avoid asking either disputed edge directly or the goal.
    a,b=mentions; nodes=sorted({x for g in graphs for e in g for x in e})
    forbidden={(a,b),(b,a),tuple(target),tuple(target[::-1])}
    near={x for g in graphs for e in g if a in e or b in e for x in e}-{a,b}
    pairs=[p for p in itertools.permutations(nodes,2) if p not in forbidden]
    def key(p):
        x,y=p; endpoint=(x in (a,b) or y in (a,b)); adjacent=(x in near or y in near)
        return (not(endpoint and adjacent),not endpoint,p)
    return sorted(pairs,key=key)[:limit]

def adjudicate(predictions,reveal,budget,initial=None):
    """Rows: one pair of neural distances per independent public query.
    Only selected observations are revealed. Unknown prediction never falsifies
    a candidate; unique candidate requires positive discriminating support.
    This outer two-hypothesis controller is explicit, not a trained R6 verifier.
    """
    require(len(predictions)>0 and all(len(p)==2 for p in predictions),'two hypotheses required')
    alive=[0,1]; obs={}; trace=[]; supported=set(); answer=None
    for _ in range(budget):
        if len(alive)!=2: break
        options=[i for i,p in enumerate(predictions) if i not in obs and p[0]!=p[1] and ABSTAIN not in p]
        if not options: break
        i=options[0]; v=reveal(i); obs[i]=v; p=predictions[i]
        require(isinstance(v,int) and 0<=v<=16,'bad certified observation')
        alive=[j for j in alive if p[j] in (v,ABSTAIN)]
        supported.update(j for j in alive if p[j]==v)
        trace.append(dict(query=i,neural_predictions=list(p),observed=v,remaining=alive[:]))
    if len(alive)==1 and alive[0] in supported: answer=alive[0]
    return dict(selected=answer,initial=initial,revised=answer is not None and initial is not None and answer!=initial,remaining=alive,queries=len(obs),trace=trace)

def direct_control(predictions,observations):
    # Independent negative-control replay, not used to select real hypotheses.
    alive=[0,1]; support=set()
    for p,v in zip(predictions,observations):
        alive=[j for j in alive if p[j] in (v,ABSTAIN)]
        if p[0]!=p[1] and ABSTAIN not in p: support.update(j for j in alive if p[j]==v)
    return alive[0] if len(alive)==1 and alive[0] in support else None

def distance(edges,start,goal):
    """Environment simulator ONLY. Never passed to neural inference or selection."""
    adj=collections.defaultdict(list)
    for a,b in edges: adj[a].append(b)
    q=collections.deque([(start,0)]); seen={start}
    while q:
        x,k=q.popleft()
        if x==goal: return k
        for y in adj[x]:
            if y not in seen: seen.add(y); q.append((y,k+1))
    return 16

def self_test():
    checks={}
    def test(name,v): checks[name]=bool(v); require(v,'self test: '+name)
    test('role_order',edge_for(('A','B'),'G21')==('B','A'))
    test('reject_not_fact',edge_for(('A','B'),'reject') is None)
    gs=hypothesis_graphs((('A','C'),('C','D')),('A','B'))
    test('two_distinct_graphs',gs[0]!=gs[1] and ('A','B') in gs[0] and ('B','A') in gs[1])
    test('duplicate_edge_blocks',hypothesis_graphs((('A','B'),),('A','B')) is None)
    menu=menu_for(gs,('A','B'),('A','D'),32)
    test('no_direct_or_target_query',not set(menu)&{('A','B'),('B','A'),('A','D'),('D','A')})
    test('distance_environment',distance(gs[0],'A','D')==2 and distance(gs[0],'B','D')==16)
    calls=[]
    def reveal(i): calls.append(i); return 5
    x=adjudicate([(2,5),(3,3)],reveal,1,0)
    test('correct_wrong_prior',x['selected']==1 and x['revised'] and calls==[0])
    calls.clear();test('zero_budget',adjudicate([(2,5)],reveal,0,0)['selected'] is None and not calls)
    test('uninformative',adjudicate([(5,5)],reveal,2,0)['selected'] is None and not calls)
    test('solver_abstention',adjudicate([(-1,5)],reveal,2,0)['selected'] is None and not calls)
    test('contradiction',adjudicate([(2,5)],lambda _:7,1)['remaining']==[])
    test('swapped_predictions',adjudicate([(5,2)],lambda _:5,1)['selected']==0)
    test('contradictory_replay',direct_control([(2,5),(3,6)],[2,6]) is None)
    test('identical_observation_control',direct_control([(3,3)],[3]) is None)
    return dict(passed=sum(checks.values()),total=len(checks),checks=checks)

def neural_solve(m,models,jobs,d,bs):
    # Exact inference branch of 012R4 solve; omit its teacher scoring branch.
    import torch
    with torch.no_grad():
        cache=m.r.r7.encode(models['core'],jobs,d,8)
        data=m.r.r6.transitions(models['head'],jobs,cache,d,bs); pred=[]
        for i in range(0,len(jobs),bs):
            p,_,_,_=m.r.r6.rollout(tuple(x[i:i+bs] for x in data),'learned',models['controller'],m.r.r9.REF['thresholds']['learned'],15,d)
            pred.extend(p.tolist())
    require(len(pred)==len(jobs),'neural result size')
    return pred

def make_fixture(lang,row,i):
    # Historical truth selects the simulated world before text is rendered.
    # Only public document, roster and ambiguous clause index enter parsing.
    g=row['graph']; actual=tuple(sorted(tuple(e) for e in g['worlds'][g['truth_mask']]))
    eligible=[e for e in actual if e[::-1] not in actual]
    require(bool(eligible),'no reversible edge')
    rng=random.Random(SEED+i); edge=rng.choice(eligible); roster=lang.names(rng,'exam'); nm=dict(zip(lang.SYMBOLS,roster))
    text=[]; ix=None; template,order=TEMPLATES[i%len(TEMPLATES)]
    shuffled=list(actual);rng.shuffle(shuffled)
    for a,b in shuffled:
        if (a,b)==edge:
            ix=len(text); text.append(template.format(a=nm[a],b=nm[b]))
        else:
            # Original seen grammar; not a hard-coded semantic compiler.
            t,_,_=lang.fact_text('G',nm[a],nm[b],rng,'exam','seen');text.append(t)
    text.extend((lang.QSTART[0].format(a=nm[g['start']]),lang.QGOAL[0].format(a=nm[g['goal']])))
    pub=dict(id=row['id'],roster=roster,sentences=tuple(text),ambiguous_index=ix)
    hidden=dict(actual=actual,edge=edge,start=g['start'],goal=g['goal'],expected_index=order)
    return pub,hidden

def parse_document(lang,parser,pub,d):
    import torch
    ns=pub['roster']; sentences=pub['sentences']; ix=pub['ambiguous_index']; rows=[lang.Utterance(s,ns) for s in sentences]
    labels=lang.predict(parser,rows,d,.8); base=[]; endpoints={}
    rec=dict(public=pub,parser_predictions=labels)
    for i,(text,(label,confidence)) in enumerate(zip(sentences,labels)):
        if i==ix:continue
        _,ms=lang.tokens(text,ns)
        if i<len(sentences)-2:
            e=edge_for(ms,label)
            if e is None or e in base:return None,dict(rec,blocked='background_clause')
            base.append(e)
        else:
            if label not in ('start','goal') or len(ms)!=1 or label in endpoints:return None,dict(rec,blocked='query_clause')
            endpoints[label]=ms[0]
    if set(endpoints)!= {'start','goal'} or endpoints['start']==endpoints['goal']:return None,dict(rec,blocked='query_roles')
    ids,x=lang.tensorize([rows[ix]],d)
    if len(ids)!=1:return None,dict(rec,blocked='ambiguous_clause_oov')
    _,ms=lang.tokens(sentences[ix],ns); gs=hypothesis_graphs(tuple(base),ms)
    if gs is None:return None,dict(rec,blocked='candidate_compilation')
    with torch.no_grad(): probs=parser(x).softmax(-1)[0].cpu().tolist()
    require(all(0<=v<=1 for v in probs),'nonfinite parser scores')
    ps=[probs[lang.LABELS.index(l)] for l in LABELS]
    natural=LABELS.index(labels[ix][0]) if labels[ix][0] in LABELS else None
    return dict(graphs=gs,mentions=ms,target=(endpoints['start'],endpoints['goal']),initial=natural),dict(rec,candidate_labels=LABELS,candidate_probabilities=ps,parser_top1=natural,graph_hypotheses=gs,parsed_query=endpoints)

def execute(a,report):
    import torch
    import nexus011 as lang
    import nexus012r6 as m
    from nexus.learning import setup,device_for
    from nexus.checkpoint import load
    root=Path(__file__).resolve().parent; d=device_for(a.device); setup(SEED,d)
    old=a.checkpoints/'NEXUS-012R6'; manifest=read(old/'manifest.json'); history=read(old/'summary.json')
    require(history.get('pass_all') and not manifest.get('small') and not manifest.get('oracle_worlds'),'production 012R6 required')
    protected={root/k:h for k,h in manifest['sources'].items()}
    paths={'core':'NEXUS-007/replay/selected.pt','head':'NEXUS-005R7/frontier_deep/selected.pt','controller':'NEXUS-006/controller.pt','verifier':'NEXUS-008/verifier.pt','evidence':'NEXUS-012R3/candidate.pt'}
    protected.update({a.checkpoints/n:manifest['checkpoints'][k] for k,n in paths.items()})
    protected.update({old/n:history['output_hashes'][n] for n in ('manifest.json','premise_verifier.pt','calibration.json','exam_1.jsonl','exam_2.jsonl')})
    cp=a.checkpoints/'NEXUS-011/factorized/selected.pt';protected[cp]=read(cp.parent/'training.json')['sha256']
    report['protected_before']={str(p):sha(p) for p in protected};require(all(report['protected_before'][str(p)]==h for p,h in protected.items()),'Historical source or checkpoint hash mismatch')
    state=load(cp);require(state['vocab']==lang.VOC and tuple(state['labels'])==lang.LABELS and state['architecture']=='factorized','011 parser contract mismatch')
    parser=lang.make_parser('factorized').to(d);parser.load_state_dict(state['model']);parser.eval().requires_grad_(False)
    models,_,_=m.r.r9.load_models(SimpleNamespace(small=False,audit_only=False,checkpoints=a.checkpoints),d)
    report['parameters']={k:sum(p.numel() for p in v.parameters()) for k,v in dict(models,parser=parser).items()}
    rows=[]
    for ix in (1,2):
        rr=[json.loads(line) for line in (old/f'exam_{ix}.jsonl').read_text(encoding='utf-8').splitlines() if line.strip()];require(len(rr)>=a.cases,'not enough historical cases');rows.extend(rr[:a.cases])
    records=[]
    for i,row in enumerate(rows):
        pub,hidden=make_fixture(lang,row,i); cand,rec=parse_document(lang,parser,pub,d); rec['reference']=hidden;records.append(rec)
        if cand is None:print('CASE',i,'BLOCKED',rec['blocked'],flush=True);continue
        gs=cand['graphs']; target=cand['target']; initial=cand['initial']; menu=menu_for(gs,cand['mentions'],target,a.menu)
        if not menu:rec['blocked']='no_independent_queries';continue
        # All graphs and both goal/witness queries are public. No gold graph,
        # teacher labels, true orientation or witness answers reach the solver.
        jobs=[]
        for j,g in enumerate(gs):
            size=len({x for e in g for x in e})
            for u,v in [target,*menu]: jobs.append(m.r.r7.Input(f'{pub["id"]}-h{j}',g,u,v,'epistemic',size,'base'))
        pp=neural_solve(m,models,jobs,d,a.eval_batch);n=len(menu)+1; target_preds=[pp[0],pp[n]]; preds=[(pp[k+1],pp[n+k+1]) for k in range(len(menu))]
        # The simulator reveals only the selected certified observation. It
        # never returns the direction, the target distance or a gold graph.
        def reveal(k):return distance(hidden['actual'],*menu[k])
        real=adjudicate(preds,reveal,a.budget,initial); blank=adjudicate(preds,reveal,0,initial)
        # Causal controls: same graph hypotheses and witness values, but HLR
        # outputs removed or swapped. Query selection must still be bounded.
        disabled=adjudicate([(ABSTAIN,ABSTAIN)]*len(preds),reveal,a.budget,initial)
        swapped=adjudicate([p[::-1] for p in preds],reveal,a.budget,initial)
        actual_idx=next((j for j,g in enumerate(gs) if g==hidden['actual'] and target==(hidden['start'],hidden['goal'])),None)
        forced=adjudicate(preds,reveal,a.budget,1-actual_idx) if actual_idx is not None else None
        selected=real['selected'];expected=distance(hidden['actual'],hidden['start'],hidden['goal'])
        # For a selected interpretation, report actual HLR prediction of the
        # original question. No symbolic distance fallback.
        rec.update(candidate_gold_index=actual_idx,query_menu=menu,neural_query_predictions=preds,neural_target_predictions=target_preds,expected_target=expected,parser_target=target_preds[initial] if initial is not None else ABSTAIN,hybrid_target=target_preds[selected] if selected is not None else ABSTAIN,hybrid=real,no_evidence=blank,hlr_disabled=disabled,swapped=swapped,forced_wrong_prior=forced)
        same=next((k for k,p in enumerate(preds) if p[0]==p[1] and p[0]!=ABSTAIN),None)
        if same is not None:rec['uninformative_control']=dict(query=same,predictions=preds[same],observed=reveal(same),selected=direct_control([preds[same]],[reveal(same)]))
        if real['trace']:
            t=real['trace'][0];bad=next(v for v in range(17) if v not in t['neural_predictions']);rec['contradiction_control']=adjudicate(preds,lambda _:bad,1,initial)
        print('CASE',i,'PARSER',initial,'EXPECTED',actual_idx,'HLR',selected,'QUERIES',real['queries'],'TARGET',rec['hybrid_target'],'/',expected,flush=True)
    valid=[r for r in records if 'hybrid' in r]; feasible=[r for r in valid if r['candidate_gold_index'] is not None]
    def interp(r,name):return r[name]['selected']
    def correct(r,name):return r['candidate_gold_index'] is not None and interp(r,name)==r['candidate_gold_index']
    def wrong(r,name):return interp(r,name) is not None and not correct(r,name)
    stats=dict(total=len(records),compiled=len(valid),gold_candidate_available=len(feasible),parser_correct=sum(r['parser_top1'] is not None and r['parser_top1']==r['candidate_gold_index'] for r in valid),parser_wrong=sum(r['parser_top1'] is not None and r['parser_top1']!=r['candidate_gold_index'] for r in valid),hybrid_correct=sum(correct(r,'hybrid') for r in valid),hybrid_wrong=sum(wrong(r,'hybrid') for r in valid),hybrid_abstain=len(records)-sum(interp(r,'hybrid') is not None for r in valid),natural_wrong_to_right=sum(r['parser_top1'] is not None and r['parser_top1']!=r['candidate_gold_index'] and correct(r,'hybrid') for r in valid),natural_right_to_wrong=sum(r['parser_top1'] is not None and r['parser_top1']==r['candidate_gold_index'] and wrong(r,'hybrid') for r in valid),forced_wrong_recovered=sum(correct(r,'forced_wrong_prior') for r in feasible),forced_wrong_total=len(feasible),parser_target_correct=sum(r['parser_target']==r['expected_target'] for r in valid),hybrid_target_correct=sum(r['hybrid_target']==r['expected_target'] for r in valid),hybrid_target_wrong=sum(r['hybrid_target'] not in (ABSTAIN,r['expected_target']) for r in valid),hlr_disabled_selected=sum(interp(r,'hlr_disabled') is not None for r in valid),no_evidence_selected=sum(interp(r,'no_evidence') is not None for r in valid),swapped_changes=sum(interp(r,'swapped')!=interp(r,'hybrid') for r in valid),queries=sum(r['hybrid']['queries'] for r in valid))
    stats['uninformative_controls']=sum('uninformative_control' in r for r in valid);stats['contradiction_controls']=sum('contradiction_control' in r for r in valid)
    gates=dict(no_false_accept=stats['hybrid_wrong']==0,no_wrong_target=stats['hybrid_target_wrong']==0,no_evidence_abstains=stats['no_evidence_selected']==0,disabled_abstains=stats['hlr_disabled_selected']==0,uninformative_abstains=all(r['uninformative_control']['selected'] is None for r in valid if 'uninformative_control' in r),contradiction_abstains=all(r['contradiction_control']['selected'] is None for r in valid if 'contradiction_control' in r),bounded=all(r['hybrid']['queries']<=a.budget for r in valid))
    report.update(records=records,metrics=stats,control_gates=gates,causal_recovery_observed=stats['natural_wrong_to_right']>0 and stats['swapped_changes']>0 and all(gates.values()),status=('PILOT_UNSAFE_OR_FAILED' if not all(gates.values()) else 'PILOT_COMPLETE' if stats['hybrid_correct'] else 'PILOT_INCONCLUSIVE'),neural_updates=0,new_parameters=0)
    print('METRICS',stats,flush=True)

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--checkpoints',type=Path,default=Path('runs'));p.add_argument('--run',type=Path,default=Path('runs/NEXUS-014CR1'));p.add_argument('--device',choices=('cpu','cuda','auto'),default='cpu');p.add_argument('--cases',type=int,default=4,help='cases per historical exam');p.add_argument('--menu',type=int,default=12);p.add_argument('--budget',type=int,default=2);p.add_argument('--eval-batch',type=int,default=16);p.add_argument('--self-test',action='store_true');a=p.parse_args()
    tests=self_test();print('SELF-TEST',tests['passed'],'/',tests['total'],flush=True)
    if a.self_test:return
    if not(1<=a.cases<=16 and 1<=a.menu<=32 and 0<=a.budget<=4 and 1<=a.eval_batch<=64):p.error('invalid bounds')
    a.run.mkdir(parents=True,exist_ok=False);t=time.perf_counter();report=dict(stage='NEXUS-014CR1',status='BLOCKED',self_tests=tests,config={k:str(v) if isinstance(v,Path) else v for k,v in vars(a).items()},scope=__doc__,limitations=['One designated ambiguous positive road clause; known entity roster and known domain; no unrestricted English.','Historical graphs, not novel graph generalization; complete-world fixtures, not simultaneous disputed premises.','Simulated certified independent distance witnesses, no live knowledge acquisition.','Outer language hypothesis adjudication is deterministic; HLR, Frontier and learned rollout produce the actual predicted distances. R6 eight-world premise verifier is not reused as a two-hypothesis classifier.','Forced wrong prior changes only the initial recorded choice, not parser logits or the witness selection policy. With two candidates one informative observation is sufficient for selection or contradiction.'])
    try:execute(a,report)
    except Exception as e:report.update(error=str(e),traceback=traceback.format_exc());print(report['traceback'],flush=True)
    finally:
        if 'protected_before' in report:
            report['protected_after']={p:sha(Path(p)) if Path(p).is_file() else None for p in report['protected_before']};report['protected_unchanged']=report['protected_before']==report['protected_after']
            if not report['protected_unchanged']:report['status']='INTEGRITY_FAILURE'
        report['seconds']=time.perf_counter()-t;dst=a.run/'summary.json';dst.write_text(json.dumps(report,indent=2,ensure_ascii=False,allow_nan=False),encoding='utf-8');archive=a.run.parent/f'NEXUS-014CR1_report_{time.time_ns()}.zip'
        with zipfile.ZipFile(archive,'x',zipfile.ZIP_DEFLATED) as z:z.write(dst,'summary.json');z.write(Path(__file__),'source/'+Path(__file__).name)
        print(report['status'],'REPORT',archive,flush=True)

if __name__=='__main__':main()
