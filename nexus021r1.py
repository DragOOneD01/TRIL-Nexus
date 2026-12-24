"""NEXUS-021R1. Frozen HRL/R7/R006 selects ready capabilities by predicted
reachability to a supplied goal. Host declares contracts, no ordered pipeline.
Bounded contract planning, not general intent recognition or language learning.
"""
import argparse, json, random, time, traceback, zipfile
from pathlib import Path
import nexus021 as base
ROOT=Path(__file__).resolve().parent
NAME='NEXUS-021R1-AUTONOMOUS-COMPOSITION'
SEED=210101
# (capability, required state fields, produced field)
CATALOG=(('recall',('key',),'record'),('soft_feedback',('prefix_input',),'prefix'),('acquire_program',('record','demos'),'program'),('typed_binding',('record','prefix','program'),'proposal'),('verify_repair',('proposal',),'endpoint'),('frontier',('record','endpoint','route_goal'),'distance'),('cost_vm',('distance','rate'),'cost'),('formal_vm',('expression',),'formal_answer'))
class Blocked(RuntimeError):pass

def graph(catalog,state,failed,goal,seed):
    pending=[(n,req,out) for n,req,out in catalog if n not in failed and out not in state]
    syms=list('ABCDEFGHIJKLMNOP');random.Random(seed).shuffle(syms)
    ids={c[0]:syms[i] for i,c in enumerate(pending)};target=syms[len(pending)];root=syms[len(pending)+1]
    edges={(root,v) for v in [*ids.values(),target]}
    for n,req,out in pending:
        if out==goal:edges.add((ids[n],target))
        for m,need,_ in pending:
            if out in need and out not in state:edges.add((ids[n],ids[m]))
    ready=[c for c in pending if set(c[1])<=state.keys()]
    size=next(s for s in (6,8,12,16) if s>=len(pending)+2)
    return ready,ids,target,tuple(sorted(edges)),size

class Composer:
    def __init__(self,rt):self.t=rt
    def paths(self,edges,starts,goal,size,case):
        t=self.t;r=t.r9;m=t.models;d=t.d;b=t.a.batch
        jobs=[r.r7.Input(case,edges,s,goal,'epistemic',size,'base') for s in starts]
        with t.torch.no_grad():
            cache=r.r7.encode(m['core'],jobs,d,8);data=r.r006.transitions(m['head'],jobs,cache,d,b);out=[];calls=0
            for i in range(0,len(jobs),b):
                p,steps,reason,cc=r.r006.rollout(tuple(x[i:i+b] for x in data),'learned',m['controller'],t.threshold,15,d)
                out.extend(dict(distance=int(a),steps=int(z),reason=int(c)) for a,z,c in zip(p,steps,reason));calls+=cc
        return out,calls
    def execute(self,name,s,p,corrupt,ev):
        t=self.t;r=t.r9;m=t.models;d=t.d;b=t.a.batch
        if name=='recall':
            rec=t.index.exact_get(s['key'])
            if rec is None:raise Blocked('memory absent')
            ev.update(record_id=rec.id,revision=rec.revision);return rec
        if name=='soft_feedback':
            path,scores,valid=t.native_prefix(p);ev.update(path=path,verifier_scores=scores)
            if not valid or not path or path[-1] not in p['nodes'] or path[-1] in {a for a,_ in p['demos']}:raise Blocked('prefix not verified')
            return path
        if name=='acquire_program':
            # Procedure can be inferred before prefix: probe is a public entity
            # outside demonstrations, not the hidden eventual start.
            q=next(x for x in p['nodes'] if x not in {a for a,_ in p['demos']})
            pub=t.c.Public(p['id'],p['nodes'],s['record'].typed,p['demos'],q,p['program_depth'])
            with t.torch.no_grad():dec=t.c.teacher_decisions(r,m,[pub],d,b)[0]
            ev.update(probe=q,inference=dec);surv=dec['survivors']
            if dec['answer'] is None or len(surv)!=1 or not surv[0]['complete']:raise Blocked('program ambiguous')
            return surv[0]['program']
        if name=='typed_binding':
            q=r.Input(p['id'],s['record'].typed,s['record'].graph,s['prefix'][-1],tuple((op,'forward') for op in s['program']),p['goal'],'mixed',r.N,'base')
            initial,inj=r.initial(m['core'],[q],'single' if corrupt else 'clean',t.a.seed,d,b);ev.update(proposal=[r.SYMBOLS[x] for x in initial[0]],injection=inj[0]);return q,initial
        if name=='verify_repair':
            q,initial=s['proposal'];rr=r.repair(m['core'],m['verifier'],[q],initial,'top4',15,t.vth,d,b)[0];ev.update(repair=rr,trajectory=[r.SYMBOLS[x] for x in rr['trace']])
            if len(rr['trace'])!=len(q.operations):raise Blocked('typed trace incomplete')
            return r.SYMBOLS[rr['trace'][-1]]
        if name=='frontier':
            pred,calls=self.paths(s['record'].graph,[s['endpoint']],p['goal'],r.N,p['id']);v=pred[0]['distance'];ev.update(frontier=pred[0],execution_controller_calls=calls)
            if v==r.r006.ABSTAIN:raise Blocked('distance undecided')
            return v
        if name=='cost_vm':
            if s['distance']==r.r7.UNREACH:return {'state':'unreachable','answer':None}
            ans=t.g.attempt([str(s['distance']),'*',str(s['rate'])],t.mem,t.select,t.nt,4000000,15);ev['vm']=ans
            if ans['answer'] is None:raise Blocked('cost not resolved')
            return {'state':'value','answer':int(ans['answer'])}
        if name=='formal_vm':
            ar={**t.g.PRIMS,**{k:len(v['params']) for k,v in t.mem.items()}}
            try:
                ast=t.g.Parser(s['expression'],ar,t.nt).parse();val,steps=t.g.VM(t.mem,t.select,4000000,15).run(ast)
            except t.g.Blocked as e:raise Blocked(str(e)) from e
            if type(val) is not int:raise Blocked('non-integer result')
            ev['vm_steps']=steps;return val
        raise RuntimeError('unregistered capability '+name)
    def run(self,p,goal,expr,corrupt,mode,seed,missing=False):
        r=self.t.r9;rng=random.Random(seed);catalog=list(CATALOG);rng.shuffle(catalog)
        s={'key':tuple(-x for x in p['key']) if missing else p['key'],'prefix_input':True,'demos':True,'route_goal':p['goal'],'rate':p['rate'],'expression':expr}
        failed=set();events=[];stop='budget';calls=0
        for k in range(9):
            if goal in s:stop='resolved';break
            ready,ids,target,edges,size=graph(catalog,s,failed,goal,seed+1009*k)
            if not ready:stop='no_ready_capability';break
            predictions,cc=self.paths(edges,[ids[c[0]] for c in ready],target,size,p['id']);calls+=cc
            choices=[(x['distance'],i) for i,x in enumerate(predictions) if 0<x['distance']<r.r7.UNREACH]
            selected=(min(choices)[1] if choices else None) if mode=='neural' else rng.randrange(len(ready))
            ev=dict(cycle=k,known=sorted(s),failed=sorted(failed),ready=[c[0] for c in ready],graph=edges,ids=ids,goal_node=target,predictions=predictions,selected=None if selected is None else ready[selected][0],planning_controller_calls=cc);events.append(ev)
            if selected is None:stop='no_supported_plan';break
            name,_,out=ready[selected]
            try:s[out]=self.execute(name,s,p,corrupt,ev);ev['produced']=out
            except Blocked as e:failed.add(name);ev['blocked']=str(e)
        if goal in s:stop='resolved'
        return dict(id=p['id'],goal=goal,mode=mode,corrupt=corrupt,missing=missing,seed=seed,status=stop,result=s.get(goal),events=events,controller_calls=calls)

# Grader only: exact graph paths never supply a dispatch decision.
def score(z,r,expected,missing):
    right=(z['status']=='resolved' and z['result']==expected) if not missing else z['status']!='resolved' and any(e['selected']=='recall' and e.get('blocked')=='memory absent' for e in z['events'])
    rel=selected=dc=total=best=0
    for e in z['events']:
        dist={n:r.r7.teacher(e['graph'],e['ids'][n])[r.IDX[e['goal_node']]] for n in e['ready']}
        for n,p in zip(e['ready'],e['predictions']):total+=1;dc+=p['distance']==dist[n]
        n=e['selected']
        if n is not None:selected+=1;rel+=dist[n]!=r.r7.UNREACH;best+=dist[n]<r.r7.UNREACH and dist[n]==min(dist.values())
    return dict(correct=bool(right),resolved=z['status']=='resolved',relevant_actions=rel,selected_actions=selected,shortest_choices=best,planning_distance_correct=dc,planning_distance_total=total)

def graph_test():
    s={'key':0,'prefix_input':True,'demos':True,'route_goal':'A','rate':2,'expression':'2*3'}
    ready,ids,target,edges,_=graph(CATALOG,s,set(),'cost',3)
    assert {x[0] for x in ready}=={'recall','soft_feedback','formal_vm'}
    assert (ids['cost_vm'],target) in edges and (ids['formal_vm'],target) not in edges
    assert (ids['acquire_program'],ids['typed_binding']) in edges
    _,ids,target,edges,_=graph(CATALOG,s,set(),'formal_answer',4)
    assert (ids['formal_vm'],target) in edges and (ids['cost_vm'],target) not in edges
    s['record']=True;ready,*_=graph(CATALOG,s,set(),'program',4);assert 'acquire_program' in {x[0] for x in ready}

def metrics(xs):
    return {'total':len(xs),**{k:sum(int(x['grade'][k]) for x in xs) for k in ('correct','resolved','selected_actions','relevant_actions','shortest_choices','planning_distance_correct','planning_distance_total')},'controller_calls':sum(x['actual']['controller_calls'] for x in xs),'missing_correct':sum(x['grade']['correct'] for x in xs if x['expected_abstention']),'missing_total':sum(x['expected_abstention'] for x in xs),'corrupt_correct':sum(x['grade']['correct'] for x in xs if x['actual']['corrupt']),'corrupt_total':sum(x['actual']['corrupt'] for x in xs),'recovery_observed':sum(x['grade'].get('recovery_observed',False) for x in xs)}

def main():
    pa=argparse.ArgumentParser(description=__doc__);pa.add_argument('--device',choices=('cpu','cuda','auto'),default='cuda');pa.add_argument('--checkpoints',type=Path,default=ROOT/'runs');pa.add_argument('--formal-memory',type=Path);pa.add_argument('--count',type=int,default=32);pa.add_argument('--batch',type=int,default=8);pa.add_argument('--seed',type=int,default=SEED);pa.add_argument('--smoke',action='store_true');pa.add_argument('--self-test',action='store_true');a=pa.parse_args()
    graph_test()
    if a.self_test:print('CONTRACT GRAPH SELF-TEST PASS (not cognitive evaluation)');return 0
    base.require(8<=a.count<=128 and a.count%8==0 and 1<=a.batch<=16,'count multiple of 8; batch 1-16');a.checkpoints=a.checkpoints.resolve();a.count=8 if a.smoke else a.count
    tag=time.time_ns();a.run=ROOT/'runs'/f'{NAME}-{tag}';a.run.mkdir(parents=True,exist_ok=False)
    report=dict(status='ERROR',smoke=a.smoke,seed=a.seed,limits=['Native goals and contracts supplied by host. No free-language interpreter.','Host constructs dependency graph and checks readiness. R7/R006 predicts paths; host chooses shortest predicted ready candidate. No symbolic path fallback.','Bounded contract planning; no learned general intent recognition, automatic skill discovery or unified checkpoint.','Fresh synthetic worlds; historical disjointness not certified.']);t=time.monotonic();details=[];switches=[]
    try:
        rt=base.Runtime(a,report);r=rt.r9;rows=base.cases(rt.c,r,a.count,a.seed);
        for off in range(0,len(rows),8):rows[off+6],rows[off+7]=rows[off+7],rows[off+6]
        rt.store(rows);comp=Composer(rt);base.require(all(rt.index.exact_get(tuple(-x for x in row['public']['key'])) is None for row in rows),'missing-key collision');report['contracts']=CATALOG;report['inventory']['competence_selection']='R7/R006 dependency graph with ready contract dispatch';base.write(a.run/'manifest.json',rows)
        for i,row in enumerate(rows):
            p=row['public'];g=row['gold'];kind=i%8;goal=('prefix','program','endpoint','cost','distance','formal_answer','cost','cost')[kind]
            expr='2*3' if a.smoke or (i//8)%2 else '2+3*4';expr_answer=6 if expr=='2*3' else 14
            expected={'prefix':g['prefix'],'program':g['program'],'endpoint':g['typed_end'],'distance':g['distance'],'cost':{'state':'unreachable' if g['cost'] is None else 'value','answer':g['cost']},'formal_answer':expr_answer}[goal]
            missing=kind==6;corrupt=kind in (2,7)
            for mode,offset,perm in [('neural',0,False),('random',0,False),('neural',7919,True)]:
                z=comp.run(p,goal,expr,corrupt,mode,a.seed+i*10007+offset,missing);d=score(z,r,expected,missing)
                if not missing:
                    evs={e['selected']:e for e in z['events'] if 'produced' in e}
                    if 'soft_feedback' in evs:d['correct']=d['correct'] and evs['soft_feedback']['path']==g['prefix']
                    if 'verify_repair' in evs:
                        want=r.teacher_trace(row['typed'],g['prefix'][-1],tuple((op,'forward') for op in g['program']))
                        d['correct']=d['correct'] and tuple(evs['verify_repair']['trajectory'])==want
                        if corrupt:
                            d['recovery_observed']=bool(evs['typed_binding']['injection']) and tuple(evs['typed_binding']['proposal'])!=want and evs['verify_repair']['repair']['first_reject'] is not None and tuple(evs['verify_repair']['trajectory'])==want
                details.append(dict(actual=z,grade=d,expected=expected,expected_abstention=missing,expression=expr,permutation_control=perm))
                print(f'{i+1}/{len(rows)} {mode} perm={perm} goal={goal} corrupt={corrupt} missing={missing} {z["status"]} result={z["result"]} correct={d["correct"]} actions={[e["selected"] for e in z["events"]]}',flush=True)
            if kind==0:
                # Identical input state and node assignment, different goal.
                alt=comp.run(p,'formal_answer',expr,False,'neural',a.seed+i*10007)
                first=details[-3]['actual'];ok=first['status']=='resolved' and first['result']==g['prefix'] and alt['status']=='resolved' and alt['result']==expr_answer and [e['selected'] for e in first['events']]==['soft_feedback'] and [e['selected'] for e in alt['events']]==['formal_vm']
                switches.append({'id':p['id'],'correct':ok,'prefix_goal':first,'formal_goal':alt})
                print('GOAL SWITCH',p['id'],ok,flush=True)
            base.write(a.run/'cases.json',details);base.write(a.run/'goal_switches.json',switches)
        n=[x for x in details if x['actual']['mode']=='neural' and not x['permutation_control']];b=[x for x in details if x['actual']['mode']=='random'];v=[x for x in details if x['permutation_control']];nm,bm,vm=map(metrics,(n,b,v));report['metrics']=dict(neural=nm,random=bm,permuted=vm);report['per_goal']={k:metrics([x for x in n if x['actual']['goal']==k]) for k in sorted({x['actual']['goal'] for x in n})}
        report['goal_switches']={'correct':sum(x['correct'] for x in switches),'total':len(switches)};rt.finish();report['gates']=dict(goal_switch=all(x['correct'] for x in switches) and bool(switches),recovery_observed=nm['recovery_observed']==nm['corrupt_total']>0,frozen=all(report['weights_unchanged'].values()),goal_completion=nm['correct']==len(n),permutation=vm['correct']==len(v),missing_abstention=nm['missing_correct']==nm['missing_total']>0,corruption=nm['corrupt_correct']==nm['corrupt_total']>0,controller_used=nm['controller_calls']>0,neural_relevance=nm['selected_actions']>0 and nm['relevant_actions']/nm['selected_actions']>=.90,beats_random_relevance=nm['relevant_actions']*max(1,bm['selected_actions'])>bm['relevant_actions']*max(1,nm['selected_actions']))
        report['status']='SMOKE_ONLY' if a.smoke else 'BOUNDED_NATIVE_COMPOSITION_PASS' if all(report['gates'].values()) else 'PARTIAL_OR_FAILED_COMPOSITION'
    except Exception as e:report.update(error=str(e),traceback=traceback.format_exc());print(report['traceback'],flush=True)
    finally:
        report['protected_after']={k:base.sha(Path(k)) if Path(k).is_file() else None for k in report.get('protected_before',{})};report['protected_unchanged']=report['protected_after']==report.get('protected_before',{});report['seconds']=time.monotonic()-t
        if not report['protected_unchanged']:report['status']='INTEGRITY_FAILURE'
        base.write(a.run/'summary.json',report);out=a.run.parent/f'{NAME}_report_{tag}.zip'
        with zipfile.ZipFile(out,'x',zipfile.ZIP_DEFLATED) as z:
            for f in sorted(a.run.glob('*')):
                if f.is_file():z.write(f,f.name)
            z.write(Path(__file__),'source/nexus021r1.py');z.write(Path(base.__file__),'source/nexus021.py')
        print(report['status'],json.dumps(report.get('metrics',{}),indent=2),'REPORT',out,flush=True)
    return 1 if report['status'] in ('ERROR','INTEGRITY_FAILURE') else 0
if __name__=='__main__':raise SystemExit(main())
