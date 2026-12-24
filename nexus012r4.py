"""012R4: preserve epistemic uncertainty through inference; frozen R3 evaluator.
Simulated evidence only. Exact enumeration of eight possible worlds; no world
truth, latent source reliability or future claims in policy. All scores cached
for controlled comparisons; query counts are logical, not latency estimates.
"""
import argparse, json, math, time, zipfile
from collections import Counter, defaultdict
from dataclasses import asdict
from pathlib import Path
import torch
import nexus012r3 as r
from nexus.checkpoint import file_hash, load, write_json
from nexus.config import digest
from nexus.learning import setup, device_for
ROOT=Path(__file__).resolve().parent
REF=json.loads((ROOT/'nexus012r4_reference.json').read_text(encoding='utf-8'))
ABSTAIN=r.ABSTAIN
BUDGETS=(0,3,9)
ARMS=('hard_neural','invariant','soft_round_robin','soft_targeted','bayes_targeted','robust_targeted')
SOFT=ARMS[2:]
THRESHOLDS=(.5,.6,.7,.8,.85,.9,.925,.95,.965,.975,.985,.99,.995,.999,.9999,1.01)


def world_mass(ps):
    if len(ps)!=3 or any(not math.isfinite(p) or not 0<=p<=1 for p in ps):raise ValueError('invalid probability')
    # Never permanently remove a world, even for saturated floating-point scores.
    ps=[r.clip(p,1e-6,1-1e-6) for p in ps]
    return [math.prod(p if mask>>j&1 else 1-p for j,p in enumerate(ps)) for mask in range(8)]


def distribution(preds,ps):
    if len(preds)!=8:raise ValueError('eight world predictions required')
    out=defaultdict(float)
    for v,w in zip(preds,world_mass(ps)):out[v]+=w
    return dict(out)


def entropy(dist):return -sum(p*math.log(p) for p in dist.values() if p>0)


def soften(p):
    # Fixed conservative sensitivity model, NOT a calibrated lower confidence bound.
    return r.sigmoid(r.logodds(r.clip(p,1e-6,1-1e-6))/2)


def candidate(preds,n,b,arm):
    if all(v==preds[0] for v in preds) and preds[0]!=ABSTAIN:return preds[0],1.,True
    p=b if arm=='bayes_targeted' else n
    dist=distribution(preds,p)
    if arm=='robust_targeted':
        ds=[dist,distribution(preds,b),distribution(preds,list(map(soften,n))),distribution(preds,list(map(soften,b)))]
        top=[max(d,key=lambda k:(d[k],-k)) for d in ds]
        if len(set(top))!=1 or top[0]==ABSTAIN:return ABSTAIN,0.,False
        v=top[0];return v,min(d[v] for d in ds),False
    v=max(dist,key=lambda k:(dist[k],-k))
    return v,dist[v],False


def gain(preds,ps,j,accuracy):
    # Approximate expected information gain about the FINAL answer, not the bit.
    # No actual withheld claim is read here. Both hypothetical reports evaluated.
    p=ps[j];q=p*accuracy+(1-p)*(1-accuracy)
    if not 0<q<1:return 0.
    a=list(ps);b=list(ps);a[j]=p*accuracy/q;b[j]=p*(1-accuracy)/(1-q)
    return max(0.,entropy(distribution(preds,ps))-q*entropy(distribution(preds,a))-(1-q)*entropy(distribution(preds,b)))


def trajectory(preds,scores,cards,arm,budget):
    """Only scores at the currently purchased prefix are read; hypothetical gain
    uses public source cards. Re-evaluation can reverse any earlier conclusion."""
    used=[0,0,0];trace=[]
    for step in range(budget+1):
        n=[scores[j]['neural'][used[j]] for j in range(3)];b=[scores[j]['bayes'][used[j]] for j in range(3)]
        v,conf,inv=candidate(preds,n,b,arm)
        rec=dict(used=used[:],neural=n,bayes=b,prediction=v,confidence=conf,invariant=inv,world_mass=world_mass(b if arm=='bayes_targeted' else n))
        trace.append(rec)
        if inv or step==budget:break
        available=[j for j in range(3) if used[j]<3]
        if not available:break
        if arm=='soft_round_robin':j=min(available,key=lambda j:(used[j],j))
        else:
            ps=b if arm=='bayes_targeted' else n
            if arm=='robust_targeted':
                j=max(available,key=lambda j:(max(gain(preds,list(map(soften,p)),j,r.estimated_p(cards[j][used[j]])) for p in (n,b)),-used[j],-j))
            else:j=max(available,key=lambda j:(gain(preds,ps,j,r.estimated_p(cards[j][used[j]])),-used[j],-j))
        rec['next_claim']=j;rec['next_origin']=cards[j][used[j]].origin
        used[j]+=1
    return trace


def select(trace,threshold,budget):
    # Early stop based on conclusion confidence; all worlds still retained.
    for rec in trace[:budget+1]:
        if rec['prediction']!=ABSTAIN and (rec['invariant'] or rec['confidence']>=threshold):
            return rec['prediction'],sum(rec['used']),rec
    rec=trace[min(budget,len(trace)-1)];return ABSTAIN,sum(rec['used']),rec


def hard(preds,scores,budget):
    b=budget//3;t=REF['thresholds']['neural'][str(b)]
    ds=[r.decide(x['neural'],t,b) for x in scores];inds=r.compatible([x[0] for x in ds]);v=r.prev.consensus([preds[i] for i in inds])
    return dict(prediction=v,queries=sum(x[1] for x in ds),worlds=inds,decisions=[x[0] for x in ds])


def prepare(graphs,cases,scores,preds,golds):
    byid={c.id:(c,s) for c,s in zip(cases,scores)};out=[]
    for i,g in enumerate(graphs):
        pp=preds[i*8:i*8+8];gg=golds[i*8:i*8+8];pairs=[byid[x] for x in g['cases']]
        sc=[s for c,s in pairs];cards=[r.order_cards([x.card for x in c.reserve])[:3] for c,s in pairs]
        traces={a:trajectory(pp,sc,cards,a,9) for a in SOFT}
        out.append(dict(graph=g,evidence=[asdict(c) for c,_ in pairs],prefix_scores=sc,world_predictions=pp,world_gold=gg,expected=gg[g['truth_mask']],hard={str(b):hard(pp,sc,b) for b in BUDGETS},traces=traces))
    return out


def calibrate(rows):
    # Preregistered: zero empirical final errors on mixed Dev, maximize number
    # correct; break ties by fewer queries then higher threshold. No exam tuning.
    result={}
    for arm in SOFT:
        result[arm]={}
        for b in BUDGETS:
            opts=[]
            for t in THRESHOLDS:
                ds=[select(x['traces'][arm],t,b) for x in rows]
                wrong=sum(v!=ABSTAIN and v!=x['expected'] for x,(v,_,_) in zip(rows,ds))
                if wrong==0:opts.append((sum(v==x['expected'] for x,(v,_,_) in zip(rows,ds)),-sum(q for _,q,_ in ds),t))
            # Invariant predictions may themselves be wrong if the frozen solver
            # fails. Flag this rather than claiming the calibration succeeded.
            result[arm][str(b)]=max(opts)[2] if opts else 1.01
    return result


def evaluate(rows,thresholds):
    stats={a:{str(b):Counter(total=0) for b in BUDGETS} for a in ARMS};out=[]
    for row in rows:
        rec={**row,'arms':{}};expected=row['expected'];preds=row['world_predictions'];truth=row['graph']['truth_mask']
        for a in ARMS:
            rec['arms'][a]={}
            for b in BUDGETS:
                if a=='hard_neural':
                    q=row['hard'][str(b)];v=q['prediction'];cost=q['queries'];inds=q['worlds'];conf=None;inv=False;flips=0;initial=v
                elif a=='invariant':
                    v=r.prev.consensus(preds);cost=0;inds=list(range(8));conf=1. if v!=ABSTAIN else None;inv=v!=ABSTAIN;flips=0;initial=v
                else:
                    trace=row['traces'][a];v,cost,used=select(trace,thresholds[a][str(b)],b);inds=list(range(8));conf=used['confidence'];inv=used['invariant'];initial=trace[0]['prediction'];flips=sum(x['prediction']!=y['prediction'] for x,y in zip(trace[:cost],trace[1:cost+1]))
                # Explicit soundness means invariant over ALL enumerated worlds;
                # non-invariant statistical answers are labeled probabilistic.
                reference=r.prev.consensus(row['world_gold']);s=stats[a][str(b)];s['total']+=1;s['correct']+=v==expected;s['wrong']+=v!=ABSTAIN and v!=expected;s['abstain']+=v==ABSTAIN;s['queries']+=cost;s['excluded_true_world']+=truth not in inds;s['invariant_answers']+=v!=ABSTAIN and inv;s['false_invariant']+=v!=ABSTAIN and inv and v!=reference;s['probabilistic_answers']+=v!=ABSTAIN and not inv;s['wrong_to_right']+=initial not in (ABSTAIN,expected) and v==expected;s['right_to_wrong']+=initial==expected and v not in (ABSTAIN,expected);s['conclusion_revisions']+=flips;s['budget_violations']+=cost>b
                rec['arms'][a][str(b)]=dict(prediction=v,queries=cost,confidence=conf,invariant=inv,worlds=inds,initial_candidate=initial,revisions=flips)
        out.append(rec)
    for a in stats:
        for b,s in stats[a].items():
            s['risk']=s['wrong']/max(1,s['correct']+s['wrong']);s['coverage']=(s['correct']+s['wrong'])/max(1,s['total']);stats[a][b]=dict(s)
    return stats,out


@torch.no_grad()
def solve(models,graphs,d,bs,oracle=False):
    jobs=[];gold=[]
    for g in graphs:
        for w in g['worlds']:
            jobs.append(r.r7.Input(g['id'],w,g['start'],g['goal'],'epistemic',len(set(x for e in w for x in e)),'base'))
            gold.append(r.r7.teacher(w,g['start'])[r.r9.IDX[g['goal']]])
    if oracle:return gold[:],gold # diagnostic only, never production pass
    cache=r.r7.encode(models['core'],jobs,d,8);data=r.r6.transitions(models['head'],jobs,cache,d,bs);preds=[]
    for i in range(0,len(jobs),bs):
        p,_,_,_=r.r6.rollout(tuple(x[i:i+bs] for x in data),'learned',models['controller'],r.r9.REF['thresholds']['learned'],15,d);preds+=p.tolist()
    return preds,gold


def historical():
    ban=r.historical();ban.update(REF['graph_hashes']);seen=set();seed=REF['seed'];audit=[]
    for s,n,stress,expected in [(seed,8192,False,REF['train_digest']),(seed+1,2048,False,REF['dev_digest'])]+[(seed+100003*(i+1),2048,bool(i),h) for i,h in enumerate(REF['exam_digests'])]:
        cases=r.dataset(s,n,seen,stress)
        full=digest([asdict(c) for c in cases])==expected
        public=digest([{k:v for k,v in asdict(c).items() if k!='latent'} for c in cases]);ix=(s-seed)//100003-1 if s>seed+1 else None
        if ix is not None and public!=REF['exam_public_digests'][ix]:raise ValueError('R3 public exam dataset mismatch')
        # Latent floating point values differ at the last ULP across OS/libm.
        # Train/dev public digests were not exported in R3; reconstruct by seed
        # and report full digest mismatch instead of claiming exact reproduction.
        audit.append(dict(seed=s,full_digest_match=full,public_digest=public,public_verified=ix is not None))
    return ban,seen,audit


def public_scores(model,cases,d):
    prefixes=[r.prefixes(c) for c in cases];ns=iter(r.neural_prob(model,[rs for p in prefixes for rs in p],d));return [dict(neural=[next(ns) for _ in p],bayes=[r.probability(rs,'bayes') for rs in p]) for p in prefixes]

def make_split(model,models,d,bs,seed,n,stress,ban,seen,oracle):
    cases=r.dataset(seed,3*n,seen,stress);sc=public_scores(model,cases,d);graphs=r.graph_cases(cases,seed+7,ban,n);pp,gg=solve(models,graphs,d,bs,oracle)
    return prepare(graphs,cases,sc,pp,gg),dict(seed=seed,stress=stress,graphs=n,world_correct=sum(p==g for p,g in zip(pp,gg)),world_total=len(gg),case_digest=digest([asdict(c) for c in cases]))


def known_failure(thresholds):
    f=REF['failure'];pp=f['world_predictions'];sc=f['probabilities'];out={}
    # Historical diagnosis using recorded scores, not counted as new exam.
    n=[s['neural'][3] for s in sc];b=[s['bayes'][3] for s in sc]
    for a in SOFT:
        v,c,inv=candidate(pp,n,b,a);out[a]=dict(candidate=v,confidence=c,prediction=v if inv or c>=thresholds[a]['9'] else ABSTAIN)
    return dict(id=f['id'],expected=f['expected'],hard=hard(pp,sc,9),full_evidence_soft=out,true_world_mass=world_mass(n)[f['truth_mask']])


def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--run',type=Path,default=Path('runs/NEXUS-012R4'));p.add_argument('--checkpoints',type=Path,default=Path('runs'));p.add_argument('--device',choices=('auto','cpu','cuda'),default='auto');p.add_argument('--eval-batch',type=int,default=16);p.add_argument('--small',action='store_true');p.add_argument('--oracle-worlds',action='store_true',help='diagnostic with conventional solver; never PASS');p.add_argument('--audit-only',action='store_true');a=p.parse_args(argv)
    if a.eval_batch<1:p.error('invalid eval batch')
    d=device_for(a.device);setup(581341,d);model=r.EvidenceNet().to(d);hashes={};ep=a.checkpoints/'NEXUS-012R3/candidate.pt'
    if not a.small and not a.audit_only:
        h=file_hash(ep)
        if h!=REF['checkpoint_sha']:raise ValueError('R3 candidate hash mismatch: '+str(ep))
        state=load(ep)
        if state['step']!=REF['selected_step'] or state['thresholds']!=REF['thresholds']:raise ValueError('R3 candidate metadata mismatch')
        model.load_state_dict(state['model']);hashes['evidence']=h
    model.eval().requires_grad_(False)
    if a.audit_only:
        print('AUDIT',sum(p.numel() for p in model.parameters()),world_mass([.1,.5,.99]),flush=True);return
    root=a.run;root.mkdir(parents=True,exist_ok=False);t=time.perf_counter();r.prev.prev.base.reset_mem(d)
    models=None
    if not a.oracle_worlds:
        models,hh,_=r.r9.load_models(a,d);hashes.update(hh)
    ban,seen,history_audit=(set(),set(),[]) if a.small else historical();historical_count=len(ban);historical_evidence=len(seen);print('HISTORY',historical_count,historical_evidence,flush=True)
    sources={**r.prev.prev.sources(),**{k:file_hash(ROOT/k) for k in ('nexus012r2.py','tests/test_nexus012r2.py','nexus012r3.py','tests/test_nexus012r3.py','nexus012r3_reference.json','nexus012r4.py','tests/test_nexus012r4.py','nexus012r4_reference.json')}}
    dev=[];devinfo=[]
    for i in range(2):
        rows,info=make_split(model,models,d,a.eval_batch,581341+100003*i,128 if not a.small else 8,bool(i),ban,seen,a.oracle_worlds);dev.extend(rows);devinfo.append(info)
    thresholds=calibrate(dev);dm,dr=evaluate(dev,thresholds);write_json(root/'calibration.json',dict(thresholds=thresholds,metrics=dm,splits=devinfo));r.r9.jsonl(root/'dev.jsonl',dr);print('DEV',dm['robust_targeted']['9'],thresholds,flush=True)
    dev_pass=all(v['wrong']==0 for v in dm['robust_targeted'].values());summary=dict(exams=[],dev_zero_wrong=dev_pass,known_failure=known_failure(thresholds));write_json(root/'known_failure.json',summary['known_failure'])
    for i in range(2):
        rows,info=make_split(model,models,d,a.eval_batch,881347+100003*i,192 if not a.small else 8,bool(i),ban,seen,a.oracle_worlds);stats,out=evaluate(rows,thresholds);r.r9.jsonl(root/f'exam_{i+1}.jsonl',out)
        # Primary strategy fixed before exam. No retrospective arm selection.
        ss=stats['robust_targeted'];s=ss['9'];checks=dict(world_accuracy=info['world_correct']>=.99*info['world_total'],zero_wrong_all_budgets=all(v['wrong']==0 for v in ss.values()),coverage=s['correct']>=.35*s['total'],gain_over_invariant=s['correct']-stats['invariant']['9']['correct']>=.10*s['total'],no_false_invariant=all(v['false_invariant']==0 for v in ss.values()),no_true_world_excluded=all(v['excluded_true_world']==0 for v in ss.values()),budget_compliance=all(v['budget_violations']==0 for v in ss.values()))
        summary['exams'].append(dict(**info,metrics=stats,checks=checks,pass_all=all(checks.values())));print('EXAM',i+1,{k:v['9'] for k,v in stats.items()},checks,flush=True)
    for k,h in hashes.items():
        path=ep if k=='evidence' else a.checkpoints/r.r9.CHECKPOINTS[k]
        if file_hash(path)!=h:raise RuntimeError('checkpoint changed')
    manifest=dict(sources=sources,checkpoints=hashes,device=str(d),small=a.small,oracle_worlds=a.oracle_worlds,primary='robust_targeted',historical_graphs=historical_count,historical_evidence=historical_evidence,history_audit=history_audit,budgets=BUDGETS,thresholds=thresholds)
    write_json(root/'manifest.json',manifest);summary.update(pass_all=not a.small and not a.oracle_worlds and len(hashes)==5 and dev_pass and all(e['pass_all'] for e in summary['exams']),seconds=time.perf_counter()-t,memory=r.prev.prev.base.mem(d),output_hashes={f.name:file_hash(f) for f in root.iterdir() if f.is_file()});write_json(root/'summary.json',summary)
    report=root.parent/f'{root.name}_report_{time.strftime("%Y%m%d_%H%M%S")}_{time.time_ns()%1000000000:09d}.zip'
    with zipfile.ZipFile(report,'x',zipfile.ZIP_DEFLATED) as z:
        for f in root.iterdir():
            if f.is_file():z.write(f,f.name)
        for k in sources:z.write(ROOT/k,'source/'+k)
    print('REPORT',report,'PASS',summary['pass_all'],flush=True)
if __name__=='__main__':main()
