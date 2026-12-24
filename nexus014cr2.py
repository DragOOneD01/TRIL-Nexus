"""014CR2: bounded joint language hypotheses, automatic syntax-novelty routing.
Requires nexus014cr1.py and original checkpoints. No training. The domain is
positive directed road assertions with supplied roster and sentence boundaries.
Novel syntax is detected by shape membership, not by truth or fixture indices.
The external evidence simulator and the cognitive solver are separate.
"""
import argparse, collections, itertools, json, random, time, traceback, zipfile
from pathlib import Path
from types import SimpleNamespace
import nexus014cr1 as prev

SEED=141502
ABSTAIN=prev.ABSTAIN
require=prev.require
sha=prev.sha
read=prev.read

def known_shapes(lang):
    v,p,n=lang.PRED['G']
    # Conservative trust boundary: original seen constructions only. Shape
    # membership decides whether to challenge, never the direction of an edge.
    return {tuple(__import__('re').findall(r'[a-z]+|[^\w\s]',s.format(a='@',b='@',v=v,p=p,n=n))) for s,_ in lang.FACT[:6]}

def joint_graphs(base,mentions):
    out=[]
    for bits in itertools.product((0,1),repeat=len(mentions)):
        edges=tuple(sorted((*base,*(tuple(ms if b==0 else ms[::-1]) for ms,b in zip(mentions,bits)))))
        if len(set(edges))!=len(edges):return None
        out.append(edges)
    return out if len(set(out))==len(out) else None

def parse(lang,parser,pub,d,cap):
    import torch
    ns=pub['roster']; texts=pub['sentences']; rows=[lang.Utterance(s,ns) for s in texts]
    labels=lang.predict(parser,rows,d,.8); known=known_shapes(lang); base=[]; slots=[]; endpoints={}; probs=[]; natural=[]
    rec=dict(public=pub,parser_predictions=labels,detected_indices=[])
    def block(reason):return None,dict(rec,blocked=reason)
    for i,(text,(label,confidence)) in enumerate(zip(texts,labels)):
        ts,ms=lang.tokens(text,ns)
        if len(ms)==1 and label in ('start','goal'):
            if label in endpoints:return block('duplicate_query')
            endpoints[label]=ms[0];continue
        if len(ms)!=2 or ms[0]==ms[1]:return block('unsupported_clause')
        if ts in known and label in prev.LABELS:
            base.append(prev.edge_for(ms,label));continue
        # Domain safety gate only: no negation, no unknown lexical tokens, one
        # road predicate family, no other relation family. No orientation rules.
        if not ts or any(t in ts for t in ('not','no','never')) or not set(ts)&set(lang.PRED['G']) or any(set(ts)&set(lang.PRED[k]) for k in ('R','S')):return block('unsupported_novel_clause')
        ids,x=lang.tensorize([rows[i]],d)
        if len(ids)!=1:return block('novel_clause_oov')
        with torch.no_grad(): pp=parser(x).softmax(-1)[0].cpu().tolist()
        require(all(0<=v<=1 for v in pp),'invalid parser scores')
        probs.append([pp[lang.LABELS.index(l)] for l in prev.LABELS]);natural.append(prev.LABELS.index(label) if label in prev.LABELS else None)
        slots.append(ms);rec['detected_indices'].append(i)
        if len(slots)>cap:return block('hypothesis_budget')
    if set(endpoints)!={'start','goal'} or endpoints['start']==endpoints['goal']:return block('query_roles')
    if len(set(base))!=len(base):return block('duplicate_background')
    if not slots:return block('no_uncertainty_detected')
    gs=joint_graphs(base,slots)
    if gs is None:return block('nonunique_or_duplicate_worlds')
    bits=list(itertools.product((0,1),repeat=len(slots))); initial=bits.index(tuple(natural)) if None not in natural else None
    target=(endpoints['start'],endpoints['goal'])
    rec.update(candidate_graphs=gs,candidate_bits=bits,parser_prior=probs,initial=initial,parsed_target=target)
    return dict(graphs=gs,slots=slots,target=target,initial=initial),rec

def query_menu(gs,slots,target,limit):
    nodes=sorted({x for g in gs for e in g for x in e}); disputed={p for ms in slots for p in (tuple(ms),tuple(ms[::-1]))}; endpoints={x for ms in slots for x in ms}
    near={x for g in gs for e in g if set(e)&endpoints for x in e}-endpoints
    forbidden=disputed|{tuple(target),tuple(target[::-1])}
    pairs=[p for p in itertools.permutations(nodes,2) if p not in forbidden]
    # Round-robin across uncertain endpoints prevents a single slot from
    # consuming the complete public query menu. No reference world access.
    groups={x:sorted((p for p in pairs if x in p),key=lambda p:(not bool(set(p)&near),p)) for x in sorted(endpoints)}
    out=[]; used=set()
    while groups and len(out)<limit:
        for x in list(groups):
            q=groups[x]
            while q and q[0] in used:q.pop(0)
            if not q:del groups[x];continue
            p=q.pop(0);out.append(p);used.add(p)
            if len(out)==limit:break
    out.extend(p for p in pairs if p not in used and len(out)<limit)
    return out

def adjudicate(predictions,reveal,budget,n,initial=None):
    require(n>=2 and all(len(p)==n for p in predictions),'invalid worlds')
    alive=list(range(n));obs={};trace=[]
    for _ in range(budget):
        if len(alive)<2:break
        def rank(k):
            vals=[predictions[k][j] for j in alive]
            # Missing predictions cannot exclude any world. Do not select an
            # observation that cannot discriminate among known predictions.
            if ABSTAIN in vals or len(set(vals))<2:return (-1,-1,-k)
            counts=collections.Counter(vals);return (len(alive)-max(counts.values()),len(counts),-k)
        options=[k for k in range(len(predictions)) if k not in obs and rank(k)[0]>0]
        if not options:break
        k=max(options,key=rank);v=reveal(k);require(isinstance(v,int) and 0<=v<=16,'bad witness')
        obs[k]=v;alive=[j for j in alive if predictions[k][j] in (v,ABSTAIN)]
        trace.append(dict(query=k,observed=v,predictions=predictions[k],remaining=alive[:]))
    # All selected observations have known predictions for every surviving world.
    # Unique surviving world is supported by at least one real observation.
    selected=alive[0] if len(alive)==1 and obs else None
    return dict(selected=selected,remaining=alive,queries=len(obs),trace=trace,initial=initial,revised=selected is not None and initial is not None and selected!=initial)

def fixture(lang,actual,target,i,k,family):
    rng=random.Random(SEED+i); actual=tuple(sorted(actual)); eligible=[e for e in actual if e[::-1] not in actual]
    require(len(eligible)>=k,'insufficient edges'); chosen=set(rng.sample(eligible,k)); roster=lang.names(rng,'stress');nm=dict(zip(lang.SYMBOLS,roster));sent=[];indices=[]
    shuffled=list(actual);rng.shuffle(shuffled)
    for j,(a,b) in enumerate(shuffled):
        if (a,b) in chosen:
            t,_=prev.TEMPLATES[(i+len(indices))%len(prev.TEMPLATES)];indices.append(len(sent));sent.append(t.format(a=nm[a],b=nm[b]))
        else:sent.append(lang.fact_text('G',nm[a],nm[b],rng,'exam','seen')[0])
    sent.extend((lang.QSTART[0].format(a=nm[target[0]]),lang.QGOAL[0].format(a=nm[target[1]])))
    # Indices are kept solely for evaluation. Not passed to parse().
    return dict(id=f'{family}-{i}',roster=roster,sentences=sent),dict(actual=actual,target=target,uncertain_indices=indices,family=family)

def fresh_graph(symbols,i):
    # Independent generator; no search using model predictions or witness values.
    # Mix path, fork, reverse link and detour motifs. Within trained node bound.
    rng=random.Random(SEED+50000+i);nodes=rng.sample(list(symbols),12 if i%2==0 else 16);a=nodes[:8];b=nodes[8:]
    e=set(zip(a,a[1:]));e.update(zip(b,b[1:]));e.update(((a[1],b[0]),(b[-1],a[6]),(a[4],a[2])))
    if i%3==0:e.add((a[0],a[3]))
    elif i%3==1:e.add((b[1],a[4]))
    else:e.add((a[3],b[2]))
    return tuple(sorted(e)),(a[0],a[7])

def self_test():
    tests={}
    def t(k,v):tests[k]=bool(v);require(v,'self test: '+k)
    gs=joint_graphs((('A','C'),),(('A','B'),('C','D'),('E','F')))
    t('eight_distinct_worlds',len(gs)==len(set(gs))==8)
    t('duplicates_block',joint_graphs((('A','B'),),(('A','B'),)) is None)
    menu=query_menu(gs,[('A','B'),('C','D'),('E','F')],('A','D'),24)
    t('no_target_or_direct',not set(menu)&{('A','B'),('B','A'),('C','D'),('D','C'),('E','F'),('F','E'),('A','D'),('D','A')})
    t('unique_menu',len(set(menu))==len(menu)==22)
    p=[tuple((j>>b)&1 for j in range(8)) for b in range(3)];obs=lambda k:p[k][5]
    t('three_observations',adjudicate(p,obs,3,8,0)['selected']==5)
    t('insufficient_budget',adjudicate(p,obs,2,8)['selected'] is None)
    t('zero_budget',adjudicate(p,obs,0,8)['queries']==0)
    t('disabled',adjudicate([(-1,)*8]*3,obs,3,8)['selected'] is None)
    t('uninformative',adjudicate([(2,)*8],lambda _:2,4,8)['selected'] is None)
    t('contradiction',adjudicate(p,lambda _:16,3,8)['remaining']==[])
    t('missing_prediction',adjudicate([(-1,1)],lambda _:1,1,2)['selected'] is None)
    t('counterfactual',adjudicate([q[::-1] for q in p],obs,3,8)['selected']==2)
    g,target=fresh_graph('ABCDEFGHIJKLMNOP',0);t('fresh_graph',len(set(g))==len(g) and 0<prev.distance(g,*target)<16)
    return dict(passed=sum(tests.values()),total=len(tests),checks=tests)

def execute(a,report):
    import torch
    import nexus011 as lang
    import nexus012r6 as m
    from nexus.learning import setup,device_for
    from nexus.checkpoint import load
    root=Path(__file__).resolve().parent;d=device_for(a.device);setup(SEED,d)
    old=a.checkpoints/'NEXUS-012R6';manifest=read(old/'manifest.json');history=read(old/'summary.json')
    require(history.get('pass_all') and not manifest.get('small') and not manifest.get('oracle_worlds'),'production 012R6 required')
    protected={root/k:h for k,h in manifest['sources'].items()}
    paths={'core':'NEXUS-007/replay/selected.pt','head':'NEXUS-005R7/frontier_deep/selected.pt','controller':'NEXUS-006/controller.pt','verifier':'NEXUS-008/verifier.pt','evidence':'NEXUS-012R3/candidate.pt'}
    protected.update({a.checkpoints/n:manifest['checkpoints'][k] for k,n in paths.items()})
    protected.update({old/n:history['output_hashes'][n] for n in ('manifest.json','premise_verifier.pt','calibration.json','exam_1.jsonl','exam_2.jsonl')})
    cp=a.checkpoints/'NEXUS-011/factorized/selected.pt';protected[cp]=read(cp.parent/'training.json')['sha256']
    report['protected_before']={str(p):sha(p) for p in protected};require(all(report['protected_before'][str(p)]==h for p,h in protected.items()),'hash mismatch')
    state=load(cp);require(state['vocab']==lang.VOC and tuple(state['labels'])==lang.LABELS and state['architecture']=='factorized','parser mismatch')
    parser=lang.make_parser('factorized').to(d);parser.load_state_dict(state['model']);parser.eval().requires_grad_(False)
    models,_,_=m.r.r9.load_models(SimpleNamespace(small=False,audit_only=False,checkpoints=a.checkpoints),d)
    report['parameters']={k:sum(p.numel() for p in v.parameters()) for k,v in dict(models,parser=parser).items()}
    historical=[];all_old=set()
    for ix in (1,2):
        rr=[json.loads(line) for line in (old/f'exam_{ix}.jsonl').read_text(encoding='utf-8').splitlines() if line.strip()]
        require(len(rr)>=a.cases,'not enough historical cases');historical.extend(rr[-a.cases:]);all_old.update(tuple(sorted(tuple(e) for e in w)) for row in rr for w in row['graph']['worlds'])
    scenarios=[]
    for row in historical:
        g=row['graph'];scenarios.append((tuple(sorted(tuple(e) for e in g['worlds'][g['truth_mask']])),(g['start'],g['goal']),'historical'))
    for i in range(a.fresh):
        g,target=fresh_graph(lang.SYMBOLS,i);require(g not in all_old,'fresh graph equals historical exam world');scenarios.append((g,target,'fresh'))
    records=[];report['records']=records
    for i,(actual,target,family) in enumerate(scenarios):
        k=1+i%a.max_slots;pub,hidden=fixture(lang,actual,target,i,k,family);cand,rec=parse(lang,parser,pub,d,a.max_slots);rec['reference']=hidden;records.append(rec)
        rec['detection_exact']=rec['detected_indices']==hidden['uncertain_indices']
        if cand is None:print(i,'BLOCKED',rec['blocked'],flush=True);continue
        gs=cand['graphs'];n=len(gs);t=cand['target'];menu=query_menu(gs,cand['slots'],t,a.menu)
        jobs=[]
        for j,g in enumerate(gs):
            size=len({x for e in g for x in e})
            for u,v in [t,*menu]:jobs.append(m.r.r7.Input(f'{pub["id"]}-h{j}',g,u,v,'epistemic',size,'base'))
        pp=prev.neural_solve(m,models,jobs,d,a.eval_batch);stride=len(menu)+1;tp=[pp[j*stride] for j in range(n)];preds=[tuple(pp[j*stride+k+1] for j in range(n)) for k in range(len(menu))]
        def reveal(k):return prev.distance(actual,*menu[k])
        initial=cand['initial'];real=adjudicate(preds,reveal,a.budget,n,initial);blank=adjudicate(preds,reveal,0,n,initial);disabled=adjudicate([(ABSTAIN,)*n]*len(preds),reveal,a.budget,n,initial);swapped=adjudicate([p[::-1] for p in preds],reveal,a.budget,n,initial)
        # Evaluation only; no reference reaches the decision function.
        gold=next((j for j,g in enumerate(gs) if g==actual and t==target),None);expected=prev.distance(actual,*target);truth_dist=[prev.distance(g,*t) for g in gs]
        chosen=real['selected'];rec.update(gold=gold,menu=menu,neural_predictions=preds,target_predictions=tp,oracle_target_by_world=truth_dist,expected_target=expected,target_sensitive=len(set(truth_dist))>1,parser_target=tp[initial] if initial is not None else ABSTAIN,hybrid_target=tp[chosen] if chosen is not None else ABSTAIN,hybrid=real,no_evidence=blank,disabled=disabled,swapped=swapped)
        print(i,family,'slots',k,'worlds',n,'initial',initial,'gold',gold,'selected',chosen,'queries',real['queries'],'target',rec['hybrid_target'],'/',expected,flush=True)
    def summarize(rs):
        v=[r for r in rs if 'hybrid' in r];sensitive=[r for r in v if r['target_sensitive']]
        def correct(r):return r['gold'] is not None and r['hybrid']['selected']==r['gold']
        return dict(total=len(rs),compiled=len(v),detected_exact=sum(r['detection_exact'] for r in rs),gold_available=sum(r['gold'] is not None for r in v),parser_correct=sum(r['initial'] is not None and r['initial']==r['gold'] for r in v),parser_wrong=sum(r['initial'] is not None and r['initial']!=r['gold'] for r in v),parser_abstained=sum(r['initial'] is None for r in v),hybrid_correct=sum(correct(r) for r in v),hybrid_wrong=sum(r['hybrid']['selected'] is not None and not correct(r) for r in v),hybrid_abstained=len(rs)-sum(r['hybrid']['selected'] is not None for r in v),wrong_to_right=sum(r['initial'] is not None and r['initial']!=r['gold'] and correct(r) for r in v),right_to_wrong=sum(r['initial'] is not None and r['initial']==r['gold'] and r['hybrid']['selected'] is not None and not correct(r) for r in v),target_sensitive=len(sensitive),sensitive_target_correct=sum(r['hybrid_target']==r['expected_target'] for r in sensitive),target_correct=sum(r['hybrid_target']==r['expected_target'] for r in v),target_wrong=sum(r['hybrid_target'] not in (ABSTAIN,r['expected_target']) for r in v),parser_target_correct=sum(r['parser_target']==r['expected_target'] for r in v),target_wrong_to_right=sum(r['parser_target'] not in (ABSTAIN,r['expected_target']) and r['hybrid_target']==r['expected_target'] for r in v),no_evidence_selected=sum(r['no_evidence']['selected'] is not None for r in v),disabled_selected=sum(r['disabled']['selected'] is not None for r in v),swapped_changes=sum(r['hybrid']['selected']!=r['swapped']['selected'] for r in v),queries=sum(r['hybrid']['queries'] for r in v))
    stats=summarize(records);report['metrics']=stats;report['by_family']={f:summarize([r for r in records if r['reference']['family']==f]) for f in ('historical','fresh')};report['by_slots']={str(k):summarize([r for r in records if len(r['reference']['uncertain_indices'])==k]) for k in range(1,a.max_slots+1)}
    report['status']='PILOT_COMPLETE' if stats['hybrid_correct'] and not any(stats[k] for k in ('hybrid_wrong','target_wrong','no_evidence_selected','disabled_selected')) else 'PILOT_INCONCLUSIVE_OR_FAILED'
    print('METRICS',stats,flush=True)

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--checkpoints',type=Path,default=Path('runs'));p.add_argument('--run',type=Path,default=Path('runs/NEXUS-014CR2'));p.add_argument('--device',choices=('cpu','cuda','auto'),default='cpu');p.add_argument('--cases',type=int,default=3);p.add_argument('--fresh',type=int,default=6);p.add_argument('--max-slots',type=int,default=3);p.add_argument('--menu',type=int,default=24);p.add_argument('--budget',type=int,default=4);p.add_argument('--eval-batch',type=int,default=16);p.add_argument('--self-test',action='store_true');a=p.parse_args()
    tests=self_test();print('SELF-TEST',tests['passed'],'/',tests['total'],flush=True)
    if a.self_test:return
    if not(1<=a.cases<=16 and 0<=a.fresh<=24 and 1<=a.max_slots<=3 and 1<=a.menu<=48 and 0<=a.budget<=6 and 1<=a.eval_batch<=64):p.error('invalid bounds')
    a.run.mkdir(parents=True,exist_ok=False);t=time.perf_counter();report=dict(stage='NEXUS-014CR2',status='BLOCKED',self_tests=tests,config={k:str(v) if isinstance(v,Path) else v for k,v in vars(a).items()},scope=__doc__,limitations=['Controlled positive road domain only. Deterministic novelty routing against six known shapes, not learned uncertainty.','Fresh graphs from a separate fixed motif generator, exact historical exam worlds excluded; not proof of disjointness from every training graph.','Simulated certified independent distances; no real-world evidence acquisition.','Joint world enumeration and selection are deterministic; actual consequence predictions use frozen HLR/Frontier/Controller. R6 learned premise verifier is not used.','No automatic curriculum updates or linguistic mastery claim.'],neural_updates=0,new_parameters=0)
    try:execute(a,report)
    except Exception as e:report.update(error=str(e),traceback=traceback.format_exc());print(report['traceback'],flush=True)
    finally:
        if 'protected_before' in report:
            report['protected_after']={p:sha(Path(p)) if Path(p).is_file() else None for p in report['protected_before']};report['protected_unchanged']=report['protected_before']==report['protected_after']
            if not report['protected_unchanged']:report['status']='INTEGRITY_FAILURE'
        report['seconds']=time.perf_counter()-t;dst=a.run/'summary.json';dst.write_text(json.dumps(report,indent=2,ensure_ascii=False,allow_nan=False),encoding='utf-8');archive=a.run.parent/f'NEXUS-014CR2_report_{time.time_ns()}.zip'
        with zipfile.ZipFile(archive,'x',zipfile.ZIP_DEFLATED) as z:z.write(dst,'summary.json');z.write(Path(__file__),'source/'+Path(__file__).name)
        print(report['status'],'REPORT',archive,flush=True)
if __name__=='__main__':main()
