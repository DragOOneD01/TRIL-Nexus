"""NEXUS-009: frozen integrated examination. No fitting, calibration or scaling.
Prior competencies on new graphs, recovery on new graphs, and a novel typed
multi-step -> verified rollback -> graph search -> bounded halt pipeline.
Teacher code is confined to dataset generation and evaluation. Typed filtering
is explicit routing, not learned. All graph labels are excluded at inference.
"""
import argparse, json, random, time, zipfile
from collections import defaultdict
from dataclasses import dataclass, asdict
from pathlib import Path
import torch
import nexus008 as r8
from nexus.config import digest
from nexus.checkpoint import file_hash, load, write_json
from nexus.learning import setup, device_for
from nexus003 import mem, reset_mem
r7=r8.prev.r7; r6=r8.r6; r5=r8.r5; r4=r8.r4; r3=r8.r3; r007=r8.prev; r006=r007.prev
ROOT=Path(__file__).resolve().parent
REF=json.loads((ROOT/'nexus009_reference.json').read_text())
SYMBOLS=r8.SYMBOLS; N=len(SYMBOLS); IDX=r8.IDX
CHECKPOINTS={'core':'NEXUS-007/replay/selected.pt','head':'NEXUS-005R7/frontier_deep/selected.pt','controller':'NEXUS-006/controller.pt','verifier':'NEXUS-008/verifier.pt'}
MODES=('clean','single','double')
POLICIES={'accept_fixed':('accept',0,'fixed',15),'verify_fixed':('verify',0,'fixed',15),'repair1_fixed':('top1',15,'fixed',15),'repair4_fixed':('top4',15,'fixed',15),'repair4_learned':('top4',15,'learned',15),'repair4_heuristic':('top4',15,'heuristic',15),'repair4_limited':('top4',2,'learned',7)}

def sources(): return {**r8.sources(),**{k:file_hash(ROOT/k) for k in ('nexus009.py','nexus009_reference.json')}}

def historical():
    m=REF['manifest']
    if m['sources']!=r8.sources(): raise ValueError('008 source mismatch')
    used=r8.historical()
    for i,(split,groups) in enumerate((('train',m['train_groups']),('dev',m['dev_groups']),('exam',m['groups']))):
        rows=r8.dataset(m['seed']+i,split,groups,used)
        if digest([asdict(q) for q in rows])!=m['datasets'][split]: raise ValueError('008 dataset mismatch '+split)
        used.update(r5.gh(q.edges) for q in rows)
    return used

@dataclass(frozen=True)
class Input:
    group:str
    typed:tuple
    graph:tuple
    start:str
    operations:tuple
    goal:str
    family:str
    size:int
    order:str
@dataclass(frozen=True)
class Task(Input):
    expected_trace:tuple
    distance:int

def public(q): return Input(q.group,q.typed,q.graph,q.start,q.operations,q.goal,q.family,q.size,q.order)

def teacher_trace(es,start,ops):
    # Used only by the dataset generator and scoring tests.
    cur=start; out=[]
    for rel,direction in ops:
        cand=[b if direction=='forward' else a for t,a,b in es if t==rel and (a if direction=='forward' else b)==cur]
        if len(cand)!=1: raise ValueError('ambiguous teacher transition')
        cur=cand[0];out.append(cur)
    return tuple(out)

def graph_keys(typed):
    return {r5.gh(tuple((a,b) for _,a,b in typed)),*(r5.gh(tuple((a,b) for t,a,b in typed if t==rel)) for rel in ('R','S'))}

def mixed_dataset(seed,groups,ban):
    """Independent generator: two typed bijections + separate route graph.
    Disjoint family alternates direction; overlap family allows arbitrary direction.
    Both types present in each program. Each graph pair has two questions, two orders.
    """
    rng=random.Random(seed);seen=set(ban);rows=[]
    for family in ('disjoint','overlap'):
        for n in (8,16):
            for depth in (3,6):
                for g in range(groups):
                    for _ in range(20000):
                        nodes=rng.sample(SYMBOLS,n)
                        a=nodes[:n//2] if family=='disjoint' else nodes
                        b=nodes[n//2:] if family=='disjoint' else nodes
                        x=rng.sample(b,len(b));y=rng.sample(b,len(b))
                        if any(u==v for u,v in zip(x,y)) or any(u==v for u,v in zip(a,x)) or any(u==v for u,v in zip(a,y)): continue
                        es=[('R',u,v) for u,v in zip(a,x)]+[('S',u,v) for u,v in zip(a,y)]
                        keys=graph_keys(es)
                        if len(keys)!=3 or keys&seen: continue
                        if not r6.r2.graph_ok(tuple((a,b) for _,a,b in es),'exam',seen): continue
                        rng.shuffle(es);es=tuple(es);break
                    else: raise RuntimeError('typed graph exhaustion')
                    seen.update(keys)
                    for _ in range(20000):
                        # Two disconnected components, each with a directed spine and cycles/shortcuts.
                        route_nodes=rng.sample(SYMBOLS,N); cut=rng.randrange(6,11); edges=set()
                        for part in (route_nodes[:cut],route_nodes[cut:]):
                            edges.update(zip(part,part[1:]));edges.add((part[-1],part[0]))
                            # Directed cycle ensures reachable within component, not across components.
                            extra=[(u,v) for u in part for v in part if u!=v and (u,v) not in edges]
                            edges.update(rng.sample(extra,min(len(extra),rng.randrange(0,4))))
                        e=sorted(edges);rng.shuffle(e);e=tuple(e)
                        if r6.r2.graph_ok(e,'exam',seen): break
                    else: raise RuntimeError('route graph exhaustion')
                    seen.add(r5.gh(e));gid=f'mix_{seed}_{family}_{n}_{depth}_{g}'
                    for question in (0,1):
                        start=rng.choice(a if family=='disjoint' and question==0 else b if family=='disjoint' else nodes)
                        rels=[rng.choice(('R','S')) for _ in range(depth)];rels[0]='R' if question==0 else 'S';rels[1]='S' if question==0 else 'R'
                        dirs=[('forward' if (i+question)%2==0 else 'inverse') if family=='disjoint' else rng.choice(('forward','inverse')) for i in range(depth)]
                        ops=tuple(zip(rels,dirs));trace=teacher_trace(es,start,ops);ds=r7.teacher(e,trace[-1])
                        candidates=[v for v in SYMBOLS if (ds[IDX[v]]!=r7.UNREACH)==(question==0) and v!=trace[-1]]
                        goal=rng.choice(candidates);distance=ds[IDX[goal]]
                        for order,te,ge in (('base',es,e),('reverse',es[::-1],e[::-1])):
                            rows.append(Task(gid,te,ge,start,ops,goal,family,n,order,trace,distance))
    return rows,seen

def exam_data(seed,groups,old_groups,recovery_groups,ban):
    used=set(ban)
    typed=r007.typed_dataset(seed+101,'exam',old_groups,used);used.update(map(r007.gh,typed))
    old=r007.old_rows(seed+202,'exam',old_groups,used);used.update(r5.gh(q.edges) for q in old)
    graph=r006.dataset(seed+303,'exam',old_groups,used);used.update(r5.gh(q.edges) for q in graph)
    recovery=r8.dataset(seed+404,'exam',recovery_groups,used);used.update(r5.gh(q.edges) for q in recovery)
    mixed,used=mixed_dataset(seed+505,groups,used)
    return dict(typed=typed,old=old,graph=graph,recovery=recovery,mixed=mixed),used

def check_public(rows):
    if any(type(q) is not Input for q in rows): raise TypeError('public Input required')

def sync(d):
    if d.type=='cuda': torch.cuda.synchronize(d)

@torch.no_grad()
def propose(core,jobs,d,bs):
    check_public([q for q,_,_ in jobs])
    rows=[r007.Input(q.group,q.typed,cur,q.operations[i][1],q.operations[i][0],q.order) for q,i,cur in jobs]
    out=[]; ids=torch.tensor(list(map(ord,SYMBOLS)),device=d)
    for i in range(0,len(rows),bs):
        z=r007.typed_logits(core,rows[i:i+bs],d).index_select(-1,ids)
        if not torch.isfinite(z).all(): raise FloatingPointError('nonfinite typed logits')
        out.extend(z.cpu().tolist())
    return [r8.ranked(z,N) for z in out]

@torch.no_grad()
def verify(verifier,jobs,candidates,d,bs):
    check_public([q for q,_,_ in jobs])
    # Explicit relation routing; the verifier scores the proposed edge, never finds it symbolically.
    rows=[r6.Input(q.group,tuple((a,b) for t,a,b in q.typed if t==q.operations[i][0]),cur,q.operations[i][1],1,q.order) for q,i,cur in jobs]
    out=[]
    for i in range(0,len(rows),bs):
        c=torch.tensor([[ord(SYMBOLS[j]) for j in rr] for rr in candidates[i:i+bs]],device=d)
        z=verifier(*r5.verifier_inputs(rows[i:i+bs],d),c)
        if not torch.isfinite(z).all(): raise FloatingPointError('nonfinite verifier logits')
        out.extend(z.cpu().tolist())
    return out

def initial(core,rows,mode,seed,d,bs):
    check_public(rows); traces=[[] for q in rows]; injected=[[] for q in rows]; positions=[];rngs=[]
    for q in rows:
        # Same intervention positions and relative draw for reversed presentation (order-independent seed).
        rng=random.Random(int(digest([seed,q.group,q.start,q.operations,q.goal,mode])[:16],16));rngs.append(rng)
        positions.append(set(rng.sample(range(len(q.operations)),min({'clean':0,'single':1,'double':2}[mode],len(q.operations)))))
    for step in range(max(len(q.operations) for q in rows)):
        active=[i for i,q in enumerate(rows) if step<len(q.operations)]
        jobs=[(rows[i],step,rows[i].start if not traces[i] else SYMBOLS[traces[i][-1]]) for i in active]
        for i,ranking in zip(active,propose(core,jobs,d,bs)):
            j=ranking[0]
            if step in positions[i]:
                old=j;j=rngs[i].choice([x for x in range(N) if x!=j]);injected[i].append(dict(step=step,proposal=old,committed=j))
            traces[i].append(j)
    return traces,injected

def repair(core,verifier,rows,traces,policy,budget,threshold,d,bs):
    check_public(rows)
    if any(len(t)!=len(q.operations) for t,q in zip(traces,rows)) or len(traces)!=len(rows): raise ValueError('bad initial traces')
    n=len(rows);out=[[] for q in rows];first=[None]*n;steps=[0]*n;checks=[0]*n;calls=[0]*n;blocked=set()
    if policy=='accept': return [dict(trace=list(t),first_reject=None,repair_steps=0,verifier_scores=0,core_calls=0) for t in traces]
    for step in range(max(len(q.operations) for q in rows)):
        active=[i for i,q in enumerate(rows) if step<len(q.operations) and first[i] is None]
        if not active:break
        jobs=[(rows[i],step,rows[i].start if not out[i] else SYMBOLS[out[i][-1]]) for i in active]
        for i,z in zip(active,verify(verifier,jobs,[[traces[i][step]] for i in active],d,bs)):
            checks[i]+=1
            if z[0]>=threshold:out[i].append(traces[i][step])
            else:first[i]=step
    if policy!='verify':
        k=4 if policy=='top4' else 1
        for _ in range(budget):
            active=[i for i,q in enumerate(rows) if first[i] is not None and i not in blocked and len(out[i])<len(q.operations)]
            if not active:break
            jobs=[(rows[i],len(out[i]),rows[i].start if not out[i] else SYMBOLS[out[i][-1]]) for i in active]
            rankings=propose(core,jobs,d,bs);cand=[rank[:k] for rank in rankings]
            for i,cs,z in zip(active,cand,verify(verifier,jobs,cand,d,bs)):
                steps[i]+=1;calls[i]+=1;checks[i]+=len(cs)
                j=max(range(len(cs)),key=lambda j:(z[j],-cs[j]))
                if z[j]<threshold:blocked.add(i)
                else:out[i].append(cs[j])
    return [dict(trace=t,first_reject=first[i],repair_steps=steps[i],verifier_scores=checks[i],core_calls=calls[i]) for i,t in enumerate(out)]

@torch.no_grad()
def route(core,head,controller,rows,repairs,mode,budget,threshold,d,bs):
    check_public(rows);active=[i for i,q in enumerate(rows) if len(repairs[i]['trace'])==len(q.operations)]
    pred=[r006.ABSTAIN]*len(rows);steps=[0]*len(rows);reasons=[-1]*len(rows);calls=0
    if active:
        pub=[r7.Input(rows[i].group,rows[i].graph,SYMBOLS[repairs[i]['trace'][-1]],rows[i].goal,'mixed',N,rows[i].order) for i in active]
        cache=r7.encode(core,pub,d,8);data=r006.transitions(head,pub,cache,d,bs)
        for start in range(0,len(pub),bs):
            p,c,r,cc=r006.rollout(tuple(t[start:start+bs] for t in data),mode,controller,threshold,budget,d);calls+=cc
            for i,a,b,j in zip(active[start:start+bs],p.tolist(),c.tolist(),r.tolist()):pred[i]=a;steps[i]=b;reasons[i]=j
    return pred,steps,reasons,calls

def evaluate_mixed(core,head,controller,verifier,rows,seed,thresholds,vth,d,bs):
    pub=list(map(public,rows));results={};records=[]
    for mode in MODES:
        sync(d);reset_mem(d);t=time.perf_counter();traces,inj=initial(core,pub,mode,seed,d,bs);sync(d);initial_time=time.perf_counter()-t;initial_memory=mem(d)
        for name,(pol,rb,route_mode,gb) in POLICIES.items():
            reset_mem(d);sync(d);t=time.perf_counter();rr=repair(core,verifier,pub,traces,pol,rb,vth,d,bs);sync(d);repair_time=time.perf_counter()-t
            t=time.perf_counter();pred,steps,reasons,calls=route(core,head,controller,pub,rr,route_mode,gb,thresholds.get(route_mode,(.5,.5)),d,bs);sync(d);route_time=time.perf_counter()-t
            batch=[];stats=defaultdict(lambda:dict(total=0,joint_correct=0,distance_correct=0,path_correct=0,wrong=0,abstained=0,accepted_invalid_trace=0,initial_path_wrong=0,path_recovered=0,path_regressed=0,first_error_localized=0,false_reject=0,repair_steps=0,verifier_scores=0,core_calls=0,graph_steps=0))
            for i,(q,r,p,g,reason) in enumerate(zip(rows,rr,pred,steps,reasons)):
                expected=[IDX[x] for x in q.expected_trace];trace=r['trace'];first=next((j for j,(a,b) in enumerate(zip(traces[i],expected)) if a!=b),None)
                abstained=p==r006.ABSTAIN;path_ok=trace==expected;distance_ok=p==q.distance;joint=path_ok and distance_ok
                x=dict(configuration=mode+'/'+name,**asdict(q),initial_trace=traces[i],injected=inj[i],first_error=first,initial_path_wrong=first is not None,path_correct=path_ok,distance_correct=distance_ok,joint_correct=joint,wrong=not joint and not abstained,abstained=abstained,accepted_invalid_trace=len(trace)==len(q.operations) and not path_ok,path_recovered=first is not None and path_ok,path_regressed=first is None and not path_ok,first_error_localized=first is not None and first==r['first_reject'],false_reject=first is None and r['first_reject'] is not None,prediction=p,graph_steps=g,graph_reason=reason,**r)
                if r['repair_steps']>rb or g>gb:raise RuntimeError('budget violated')
                batch.append(x)
                for key in ('all',q.family,f'nodes_{q.size}',f'hops_{len(q.operations)}','reachable' if q.distance!=r7.UNREACH else 'unreachable'):
                    s=stats[key];s['total']+=1
                    for k in s:
                        if k!='total':s[k]+=x[k]
            pairs={}
            for x in batch:
                pair=(x['group'],x['start'],tuple(x['operations']),x['goal']);pairs.setdefault(pair,[]).append(x)
            order_pairs=[v for v in pairs.values() if len(v)==2]
            if len(order_pairs)*2!=len(batch):raise RuntimeError('order pairs mismatch')
            key=mode+'/'+name;results[key]=dict(metrics=dict(stats),order_pairs=len(order_pairs),order_joint_agreement=sum((v[0]['trace'],v[0]['prediction'])==(v[1]['trace'],v[1]['prediction']) for v in order_pairs),initial_seconds=initial_time,initial_memory=initial_memory,repair_seconds=repair_time,route_seconds=route_time,estimated_pipeline_seconds=initial_time+repair_time+route_time,memory=mem(d),controller_calls=calls)
            records.extend(batch);print('MIX',key,stats['all'],flush=True)
    return results,records

def load_models(a,d):
    c=r6.config(a.small);core=r3.HLR(c).to(d);head=r7.Head(c.width,'frontier_deep').to(d);controller=r006.Controller().to(d);verifier=r5.Verifier().to(d)
    models=dict(core=core,head=head,controller=controller,verifier=verifier);hashes={}
    if not a.small and not a.audit_only:
        for k,m in models.items():
            path=a.checkpoints/CHECKPOINTS[k];sha=file_hash(path)
            if sha!=REF['checkpoints'][k]:raise ValueError('checkpoint mismatch '+str(path))
            st=load(path)
            if k=='core' and (st['config']!=asdict(c) or st['arm']!='replay'):raise ValueError('core config mismatch')
            if k=='head' and st['width']!=c.width:raise ValueError('head width mismatch')
            if k=='verifier' and st['threshold']!=REF['verifier_threshold']:raise ValueError('verifier threshold mismatch')
            m.load_state_dict(st['model']);hashes[k]=sha;del st
    for m in models.values():m.requires_grad_(False).eval()
    return models,hashes,c

def jsonl(path,records):
    tmp=path.with_suffix('.tmp')
    with tmp.open('w',encoding='utf-8') as f:
        for row in records:f.write(json.dumps(row,separators=(',',':'),allow_nan=False)+'\n')
    tmp.replace(path)

def verdict(summary):
    """Fixed criteria; descriptive per-seed verdict, never chooses a checkpoint or policy."""
    ret=summary['retention']['metrics'];rec=summary['recovery']['metrics'];mix=summary['mixed']['metrics']
    def frac(s,key='correct',den='total'): return s[key]/max(1,s[den])
    old={k:frac(ret[k]) for k in ('new','old_clean','old_stress','graph_fixed_15','graph_learned_15')}
    recovery={mode:rec[mode+'/rollback_top4/15']['all'] for mode in MODES}
    mixed={mode:mix[mode+'/repair4_learned']['metrics'] for mode in MODES}
    checks={
        'retention_99pct_each':min(old.values())>=.99,
        'retention_no_wrong_at_limited_budget':all(summary['retention']['budget_audit'][k]['wrong']==0 for k in ('graph_learned_3','graph_learned_7')),
        'recovery_99pct_each':min(frac(v) for v in recovery.values())>=.99,
        'recovery_zero_regressions':all(v['regressed']==0 for v in recovery.values()),
        'mixed_joint_95pct_each_family_mode':all(frac(v[k],'joint_correct')>=.95 for v in mixed.values() for k in ('disjoint','overlap')),
        'mixed_no_invalid_accepted_trace':all(v['all']['accepted_invalid_trace']==0 for v in mixed.values()),
        'mixed_no_wrong_at_limited_budget':all(mix[mode+'/repair4_limited']['metrics']['all']['wrong']==0 for mode in MODES),
    }
    return dict(checks=checks,pass_all=all(checks.values()),retention_accuracy=old,primary_policy='repair4_learned',note='99% retention and reference recovery; zero wrong outputs at limited retention budget; 95% joint for each mixed family/mode; zero invalid accepted traces and wrong limited-budget outputs. Criteria fixed before examination; no post-exam tuning.')

def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--run',type=Path,default=Path('runs/NEXUS-009'));p.add_argument('--checkpoints',type=Path,default=Path('runs'));p.add_argument('--device',choices=('auto','cpu','cuda'),default='auto');p.add_argument('--small',action='store_true');p.add_argument('--audit-only',action='store_true');p.add_argument('--resume',action='store_true');p.add_argument('--seed',type=int,default=120927);p.add_argument('--replicas',type=int,default=2);p.add_argument('--groups',type=int,default=8);p.add_argument('--old-groups',type=int,default=4);p.add_argument('--recovery-groups',type=int,default=4);p.add_argument('--eval-batch',type=int,default=16);a=p.parse_args(argv)
    if min(a.replicas,a.groups,a.old_groups,a.recovery_groups,a.eval_batch)<1:p.error('invalid sizes')
    d=device_for(a.device);setup(a.seed,d);models,hashes,c=load_models(a,d);core,head,controller,verifier=(models[k] for k in CHECKPOINTS);thresholds=REF['thresholds'];vth=REF['verifier_threshold']
    if a.audit_only:
        rows,_=mixed_dataset(a.seed,1,set());pub=list(map(public,rows[:2]));traces,_=initial(core,pub,'single',a.seed,d,a.eval_batch);rr=repair(core,verifier,pub,traces,'accept',0,vth,d,a.eval_batch);route(core,head,controller,pub,rr,'fixed',15,(.5,.5),d,a.eval_batch);jobs=[(pub[0],0,pub[0].start)];assert len(verify(verifier,jobs,[[0,1,2,3]],d,a.eval_batch)[0])==4;print('AUDIT',dict(parameters={k:sum(p.numel() for p in m.parameters()) for k,m in models.items()},finite=True,random_weights=True),flush=True);return
    ban=historical();used=set(ban);exams=[]
    for i in range(a.replicas):
        rows,used=exam_data(a.seed+i*1000003,a.groups,a.old_groups,a.recovery_groups,used);exams.append(rows)
    cfg={k:getattr(a,k) for k in ('seed','replicas','groups','old_groups','recovery_groups','eval_batch','small')};cfg.update(device=str(d),torch=str(torch.__version__),model=asdict(c),sources=sources(),checkpoints=hashes,historical_excluded=len(ban),datasets=[{k:digest([asdict(q) for q in rr]) for k,rr in rows.items()} for rows in exams],counts=[{k:len(rr) for k,rr in rows.items()} for rows in exams],thresholds=thresholds,verifier_threshold=vth,policies=POLICIES,modes=MODES);cfg=json.loads(json.dumps(cfg));root=a.run
    if a.resume:
        if json.loads((root/'manifest.json').read_text())!=cfg:raise ValueError('resume configuration differs')
    else:root.mkdir(parents=True,exist_ok=False);write_json(root/'manifest.json',cfg)
    summaries=[]
    for i,rows in enumerate(exams):
        folder=root/f'exam_{i}';folder.mkdir(exist_ok=True);summary={}
        for suite in ('retention','recovery','mixed'):
            sp=folder/(suite+'_summary.json');dp=folder/(suite+'_predictions.jsonl')
            if sp.exists() and dp.exists():
                s=json.loads(sp.read_text())
                if s['predictions_sha256']!=file_hash(dp):raise ValueError('resume prediction hash mismatch')
                summary[suite]=s;continue
            sync(d);reset_mem(d);start=time.perf_counter()
            if suite=='retention':
                result=r007.assess(core,head,controller,rows,d,a.eval_batch,tuple(thresholds['learned']),a.seed+77+i);detail=result.pop('predictions');s=result
                s['budget_audit']={k:dict(total=len(sub),correct=sum(x['correct'] for x in sub),abstained=sum(x['abstained'] for x in sub),wrong=sum(not x['correct'] and not x['abstained'] for x in sub),steps=sum(x['steps'] for x in sub)) for k in ('graph_learned_3','graph_learned_7','graph_learned_15') for sub in [[x for x in detail if x['keys'][0]==k]]}
            elif suite=='recovery':
                tables,info=r8.neural_tables(core,verifier,list(map(r6.public,rows['recovery'])),d,a.eval_batch)
                result,detailsets=r8.evaluate(rows['recovery'],tables,vth,a.seed+739+i)
                # Full-budget and limited-budget reference strategies; no new thresholds or selection.
                selected={k for k in result if k.endswith('/15') or k.endswith('/0') or k.endswith('/4')}
                detail=[dict(configuration=k,**x) for k,rs in detailsets if k in selected for x in rs];s=dict(metrics={k:v for k,v in result.items() if k in selected},cache=info)
                del tables,detailsets
            else:
                result,detail=evaluate_mixed(core,head,controller,verifier,rows['mixed'],a.seed+i,thresholds,vth,d,a.eval_batch);s=dict(metrics=result)
            sync(d);s.update(seconds=time.perf_counter()-start,memory=mem(d));jsonl(dp,detail);s['predictions_sha256']=file_hash(dp);write_json(sp,s);summary[suite]=s;print('DONE',i,suite,'seconds',s['seconds'],flush=True)
        summaries.append(summary)
    for k,sha in hashes.items():
        if file_hash(a.checkpoints/CHECKPOINTS[k])!=sha:raise RuntimeError('original checkpoint changed: '+k)
    write_json(root/'summary.json',dict(exams=summaries,verdicts=[verdict(s) for s in summaries],note='Frozen exam, no training or threshold tuning. Mixed typed routing explicit, graph propagation and rollback explicit. Joint correctness requires exact typed trace and correct route distance. Online mixed inference uses no all-state tables; initial trajectory cost shared and reported separately. Recovery reference suite retains 008 precomputation. Random weights for --small. No general intelligence claim.'))
    report=root.parent/f'{root.name}_report_{time.strftime("%Y%m%d_%H%M%S")}_{time.time_ns()%1000000000:09d}.zip'
    with zipfile.ZipFile(report,'x',zipfile.ZIP_DEFLATED) as z:
        for f in sorted(root.rglob('*.json*')):z.write(f,f.relative_to(root))
        for k in sources():z.write(ROOT/k,'source/'+k)
    print('REPORT',report,flush=True)
if __name__=='__main__':main()
