"""NEXUS-021: frozen native competence composition, not a language interpreter.
R6 -> learned typed binding / demonstration-based program inference (015C)
-> original 009 verification & rollback -> Frontier / learned stopping
-> acquired formal procedure (015G/H). Original 010 versioned memory.
Host supplies the native objective and dataflow; general self-routing is NOT claimed.
"""
from __future__ import annotations
import argparse, dataclasses, hashlib, json, random, time, traceback, zipfile
from pathlib import Path
from types import SimpleNamespace

ROOT=Path(__file__).resolve().parent
NAME='NEXUS-021-COGNITIVE-INTEGRATION'
SEED=210021

def write(path,obj):
    path.write_text(json.dumps(obj,indent=2,ensure_ascii=False,allow_nan=False),encoding='utf-8')
def require(ok,msg):
    if not ok: raise RuntimeError(msg)
def sha(path):
    h=hashlib.sha256()
    with path.open('rb') as f:
        for b in iter(lambda:f.read(1024*1024),b''): h.update(b)
    return h.hexdigest()
def modelhash(m):
    h=hashlib.sha256()
    for k,v in m.state_dict().items():
        h.update(k.encode());h.update(v.detach().cpu().contiguous().numpy().tobytes())
    return h.hexdigest()

def cases(c,r9,count,seed):
    # Teacher only. Private grade is never passed to run_case.
    rng=random.Random(seed);seen=set();out=[];syms=list(r9.SYMBOLS)
    for idx in range(count):
        grade=c.make_case(rng,2+idx%2,8,seen,f'021-{idx:03d}')
        p=grade.public;h=2+idx%2;prefix=rng.sample([s for s in syms if s!=p.query],h)+[p.query]
        di='forward' if idx%2==0 else 'inverse'
        edges=list(zip(prefix,prefix[1:]));edges=edges if di=='forward' else [(b,a) for a,b in edges]
        u,v=rng.sample([s for s in syms if s not in prefix],2);edges.append((u,v));rng.shuffle(edges)
        nodes=rng.sample(syms,len(syms));groups=[nodes[:8],nodes[8:]];route=[]
        for gr in groups:route+=list(zip(gr,gr[1:]+gr[:1]))
        rng.shuffle(route);dist=r9.r7.teacher(route,grade.answer)
        reach=(idx%4!=3);goal=rng.choice([s for s in syms if s!=grade.answer and (dist[r9.IDX[s]]!=r9.r7.UNREACH)==reach]);distance=dist[r9.IDX[goal]]
        # Public objective: cost per traversed link, defined in natural-number domain.
        rate=2+idx%3;target=distance*rate if reach else None
        key=tuple(1 if byte&(1<<bit) else -1 for byte in hashlib.sha256(f'021:{seed}:{idx}'.encode()).digest()[:16] for bit in range(8))
        public=dict(id=p.id,key=key,prefix_edges=tuple(edges),prefix_start=prefix[0],prefix_direction=di,prefix_hops=h,nodes=p.nodes,demos=p.demos,program_depth=p.depth,goal=goal,rate=rate)
        out.append(dict(public=public,typed=p.edges,graph=tuple(route),gold=dict(prefix=prefix[1:],program=''.join(grade.hidden_program),typed_end=grade.answer,distance=distance,cost=target)))
    return out

class Runtime:
    def __init__(self,a,report):
        import torch, nexus009 as r9, nexus010 as memory, nexus015c as c, nexus015g as g
        self.torch,self.r9,self.memory,self.c,self.g=torch,r9,memory,c,g
        self.d=r9.device_for(a.device);r9.setup(a.seed,self.d,threads=2);self.a=a;self.report=report
        self.paths={};self.report['protected_before']=self.paths
        self.models,hashes,_=r9.load_models(SimpleNamespace(small=a.smoke,audit_only=False,checkpoints=a.checkpoints),self.d)
        if not a.smoke:
            for k,rel in r9.CHECKPOINTS.items():self.paths[str(a.checkpoints/rel)]=hashes[k]
        r6=r9.r6
        if a.smoke:
            self.r6=r6.r3.HLR(r6.config(True)).to(self.d);self.arm='soft_corrupt'
            # Synthetic procedure solely for wiring smoke; never used in real runs.
            text='Fixpoint walk a b := match a with | O => b | S k => S (walk k b) end.\nFixpoint repeat a b := match a with | O => O | S k => walk b (repeat k b) end.\nInfix "*" := repeat : nat_scope.\n'
            lib=g.Library(None,text);self.mem={};lib.import_def('repeat',self.mem);self.nt=lib.index[1]
        else:
            cp=a.checkpoints/'NEXUS-005R6/soft_corrupt/selected.pt';self.paths[str(cp)]=sha(cp)
            require(self.paths[str(cp)]==r9.r7.REF['checkpoint_sha256'],'R6 checkpoint hash mismatch')
            st=r9.load(cp);self.arm=st['arm'];require(self.arm=='soft_corrupt','Unexpected R6 arm')
            self.r6=r6.r3.HLR(r6.GrowthConfig(**st['config'])).to(self.d);self.r6.load_state_dict(st['model'],strict=True);del st
            mdir=a.formal_memory or a.checkpoints/'NEXUS-015H-CURRICULUM-DISCOVERY'
            mp,np,sp=(mdir/'formal_memory.json',mdir/'notation_map.json',mdir/'summary.json')
            sr=json.loads(sp.read_text(encoding='utf-8-sig'))
            for p,k in ((mp,'memory_sha256'),(np,'notation_sha256')):
                self.paths[str(p)]=sha(p);require(self.paths[str(p)]==sr[k],f'Formal memory integrity mismatch: {p}')
            self.paths[str(sp)]=sha(sp)
            require(sr.get('status')=='SYSTEM_CURRICULUM_DISCOVERY_PASS' and sr.get('protected_unchanged') and all(sr.get('gates',{}).values()),'015H formal memory not validated')
            self.mem=json.loads(mp.read_text(encoding='utf-8-sig'));self.nt=json.loads(np.read_text(encoding='utf-8-sig'))
            require('*' in self.nt and self.nt['*'] in self.mem,'Acquired multiplication not available')
        self.r6.eval().requires_grad_(False);self.allmodels={**self.models,'r6':self.r6}
        self.before={k:modelhash(m) for k,m in self.allmodels.items()}
        self.vth=float(r9.REF['verifier_threshold']);self.threshold=r9.REF['thresholds']['learned']
        self.select=g.Selector(self.solve_mask);self.journal=memory.Journal()
        report['inventory']={'R6':'005R6.rollout', 'binding':'015C.neural_tables / 007.typed_logits', 'program_inference':'015C.decide (finite public hypotheses)', 'rollback':'009.initial / repair', 'frontier':'009.route / 006.rollout', 'formal_math':'015G.VM / Selector, 015H acquired memory', 'memory':'010.Journal / Index', 'new_parameters':0,'weight_updates':0,'native_objective_supplied_by_host':True}
        print('Loaded frozen R6 and 009 competencies; device',self.d,'smoke',a.smoke,flush=True)
    def solve_mask(self,mask):
        r=self.r9;g=self.g;d=self.d;bs=self.a.batch
        edges,cs,gs,size=g.graph_for_mask(mask,SEED+int(self.c.digest(mask)[:8],16))
        jobs=[r.r7.Input('formal-branch',edges,x,y,'epistemic',size,'base') for x in cs for y in gs]
        with self.torch.no_grad():
            cache=r.r7.encode(self.models['core'],jobs,d,8);data=r.r006.transitions(self.models['head'],jobs,cache,d,bs);out=[]
            for i in range(0,len(jobs),bs):
                p,_,_,_=r.r006.rollout(tuple(x[i:i+bs] for x in data),'learned',self.models['controller'],self.threshold,15,d);out.extend(p.tolist())
        return [tuple(out[i:i+len(gs)]) for i in range(0,len(out),len(gs))]
    def store(self,rows):
        for row in rows:
            p=row['public'];self.journal.append(self.memory.Record(p['id'],1,p['key'],row['typed'],row['graph']))
        self.journal.save(self.a.run/'memory.jsonl');self.journal=self.memory.Journal.restore(self.a.run/'memory.jsonl');self.index=self.memory.Index(self.journal.active())
    def native_prefix(self,p):
        r=self.r9;d=self.d
        q=r.r6.Input(p['id'],p['prefix_edges'],p['prefix_start'],p['prefix_direction'],p['prefix_hops'],'base')
        with self.torch.no_grad():_,z=r.r6.rollout(self.r6,[q],d,self.arm)
        ids=z[0].argmax(-1).cpu().tolist();trace=[chr(x) for x in ids]
        # Use the original independent verifier; not a host graph traversal.
        checks=[];cur=q.query
        for x in trace:
            if cur not in r.SYMBOLS or x not in r.SYMBOLS:return trace,checks,False
            step=r.r6.Input(q.group,q.edges,cur,q.direction,1,q.order)
            with self.torch.no_grad():score=float(self.models['verifier'](*r.r5.verifier_inputs([step],d),self.torch.tensor([[ord(x)]],device=d))[0,0])
            checks.append(score);cur=x
        return trace,checks,all(s>=self.vth for s in checks)
    def run_case(self,p):
        # Only public request + independently retrieved world record.
        r=self.r9;m=self.models;d=self.d;bs=self.a.batch;out={'id':p['id'],'status':'UNRESOLVED','arms':{}}
        rec=self.index.exact_get(p['key'])
        if rec is None:return {**out,'reason':'memory miss'}
        out['memory_revision']=rec.revision;out['memory_id']=rec.id
        trace,scores,valid=self.native_prefix(p);out.update(prefix=trace,prefix_scores=scores,prefix_verified=valid)
        if not valid or not trace or trace[-1] not in p['nodes'] or trace[-1] in {a for a,b in p['demos']}:return {**out,'reason':'prefix unresolved / invalid program query'}
        pub=self.c.Public(p['id'],p['nodes'],rec.typed,p['demos'],trace[-1],p['program_depth'])
        with self.torch.no_grad():dec=self.c.teacher_decisions(r,m,[pub],d,bs)[0]
        out['program_inference']=dec;surv=dec['survivors']
        if dec['answer'] is None or len(surv)!=1 or not surv[0]['complete']:return {**out,'reason':'procedure not uniquely resolved from demonstrations'}
        prog=surv[0]['program'];out['program']=prog
        return self.execute_program(p,rec,trace[-1],prog,out)
    def execute_program(self,p,rec,start,prog,out):
        r=self.r9;m=self.models;d=self.d;bs=self.a.batch
        q=r.Input(p['id'],rec.typed,rec.graph,start,tuple((op,'forward') for op in prog),p['goal'],'mixed',r.N,'base')
        # All arms get the same task and same corrupted trace.
        clean,_=r.initial(m['core'],[q],'clean',self.a.seed,d,bs)
        corrupt,inj=r.initial(m['core'],[q],'single',self.a.seed,d,bs)
        out['clean_initial']=[r.SYMBOLS[x] for x in clean[0]];out['corrupted_initial']=[r.SYMBOLS[x] for x in corrupt[0]];out['injection']=inj[0]
        for name,initial,policy in [('clean_verified',clean,'top4'),('corrupted_accept',corrupt,'accept'),('corrupted_repair',corrupt,'top4')]:
            rr=r.repair(m['core'],m['verifier'],[q],initial,policy,15,self.vth,d,bs)
            pp,steps,reasons,calls=r.route(m['core'],m['head'],m['controller'],[q],rr,'learned',15,self.threshold,d,bs)
            pred=int(pp[0]);route_state='unknown' if pred==r.r006.ABSTAIN else 'unreachable' if pred==r.r7.UNREACH else 'reachable'
            a=dict(trace=[r.SYMBOLS[x] for x in rr[0]['trace']],first_reject=rr[0]['first_reject'],repair_steps=rr[0]['repair_steps'],verifier_scores=rr[0]['verifier_scores'],core_calls=rr[0]['core_calls'],distance=pred,route_state=route_state,frontier_steps=steps[0],frontier_reason=reasons[0],controller_calls=calls,cost=None)
            if route_state=='reachable':
                ans=self.g.attempt([str(pred),'*',str(p['rate'])],self.mem,self.select,self.nt,4000000,15);a['formal_execution']=ans
                if ans['answer'] is not None:a['cost']=int(ans['answer'])
            out['arms'][name]=a
        out['status']='EXECUTED';return out
    def diagnostics(self,rows):
        # Isolated controls run AFTER all main predictions are sealed. Gold
        # supplied at a stage boundary is explicitly labeled, never a fallback.
        r=self.r9;out=[]
        for row in rows[:min(4,len(rows))]:
            p=row['public'];gold=row['gold'];rec=self.index.exact_get(p['key']);start=gold['prefix'][-1]
            pub=self.c.Public(p['id'],p['nodes'],rec.typed,p['demos'],start,p['program_depth'])
            with self.torch.no_grad():dec=self.c.teacher_decisions(r,self.models,[pub],self.d,self.a.batch)[0]
            z=self.execute_program(p,rec,start,gold['program'],{'id':p['id'],'arms':{}})
            dist=gold['distance'];formal=None
            if dist!=r.r7.UNREACH:formal=self.g.attempt([str(dist),'*',str(p['rate'])],self.mem,self.select,self.nt,4000000,15)
            out.append(dict(id=p['id'],teacher_prefix_only_program_probe=dec,teacher_prefix_and_program_only_downstream_probe=z,teacher_distance_only_math_probe=formal,reference=gold))
        # Verify memory lookup refuses an absent complete key, no fuzzy fallback.
        key=tuple(-x for x in rows[0]['public']['key']);require(self.index.exact_get(key) is None,'unexpected key collision')
        return out
    def math_probes(self):
        # Formal notation only, not an English parser. Reference values are
        # used only after the actual VM returns. Unbound variables abstain.
        tests=[('2*3',6),('2+3*4',14),('(2+3)*4',20),('2+3*4/2',8),('c+d*e/f',None)]
        ar={**self.g.PRIMS,**{k:len(v['params']) for k,v in self.mem.items()}};out=[]
        for expr,expected in tests:
            try:
                ast=self.g.Parser(expr,ar,self.nt).parse();val,steps=self.g.VM(self.mem,self.select,4000000,15).run(ast)
                result={'answer':val if type(val) is int else None,'steps':steps}
            except self.g.Blocked as exc:result={'answer':None,'reason':str(exc)}
            out.append(dict(expression=expr,expected=expected,result=result,correct=result['answer']==expected))
        return out
    def finish(self):
        self.report['selector']={'calls':self.select.calls,'distinct_masks':len(self.select.cache),'trace':self.select.trace}
        self.report['weights_unchanged']={k:modelhash(m)==self.before[k] for k,m in self.allmodels.items()}

def grade(row,actual,r):
    gold=row['gold'];out={'id':row['public']['id'],'prefix_correct':actual.get('prefix')==gold['prefix'],'program_correct':actual.get('program')==gold['program'],'arms':{}}
    for k,a in actual['arms'].items():
        end_ok=bool(a['trace']) and a['trace'][-1]==gold['typed_end'] and len(a['trace'])==len(gold['program'])
        # Full trajectory ground truth confined to grader.
        p=row['public'];expected=r.teacher_trace(row['typed'],gold['prefix'][-1],tuple((x,'forward') for x in gold['program']))
        path_ok=tuple(a['trace'])==expected
        distance_ok=a['distance']==gold['distance'];cost_ok=a['cost']==gold['cost'];joint=out['prefix_correct'] and out['program_correct'] and path_ok and distance_ok and cost_ok
        out['arms'][k]={'path_correct':path_ok,'endpoint_correct':end_ok,'distance_correct':distance_ok,'cost_correct':cost_ok,'joint_correct':joint}
    return out

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--device',choices=('cpu','cuda','auto'),default='cuda');p.add_argument('--checkpoints',type=Path,default=ROOT/'runs');p.add_argument('--formal-memory',type=Path);p.add_argument('--count',type=int,default=32);p.add_argument('--batch',type=int,default=8);p.add_argument('--seed',type=int,default=SEED);p.add_argument('--smoke',action='store_true');a=p.parse_args();require(2<=a.count<=128 and 1<=a.batch<=16,'Invalid bounds');a.checkpoints=a.checkpoints.resolve();a.count=2 if a.smoke else a.count
    tag=time.time_ns();a.run=ROOT/'runs'/f'{NAME}-{tag}';a.run.mkdir(parents=True,exist_ok=False);report={'status':'ERROR','smoke':a.smoke,'seed':a.seed,'count':a.count,'limits':['Structured native objectives only. Host defines the dataflow; no autonomous cross-domain router or free-language comprehension.','015C hypothesis enumeration, 015G VM, 010 memory and Frontier recurrence are existing hybrid mechanisms, not fully learned cognition.','Two distinct frozen HLR checkpoints; no claim of single-weight integration.','Fresh seeded worlds, not certified disjoint from all historical training.']};t=time.monotonic();runtime=None;details=[]
    try:
        runtime=Runtime(a,report);r=runtime.r9;rows=cases(runtime.c,r,a.count,a.seed);write(a.run/'manifest.json',rows);runtime.store(rows)
        for i,row in enumerate(rows):
            actual=runtime.run_case(row['public']);g=grade(row,actual,r);details.append({'actual':actual,'grade':g,'gold':row['gold']});write(a.run/'cases.json',details)
            print(f'{i+1}/{len(rows)} {actual["status"]} prefix={actual.get("prefix")} program={actual.get("program")} '+ ' '.join(f'{k}: trace={v["trace"]} distance={v["distance"]} cost={v["cost"]} joint={g["arms"][k]["joint_correct"]}' for k,v in actual['arms'].items())+' '+actual.get('reason',''),flush=True)
        total=len(rows);metrics={k:{'total':total,'executed':sum(k in x['grade']['arms'] for x in details),**{f:sum(x['grade']['arms'].get(k,{}).get(f,False) for x in details) for f in ('path_correct','endpoint_correct','distance_correct','cost_correct','joint_correct')}} for k in ('clean_verified','corrupted_accept','corrupted_repair')}
        informative=[x for x in details if x['grade']['arms'].get('clean_verified',{}).get('joint_correct') and not x['grade']['arms'].get('corrupted_accept',{}).get('joint_correct')]
        recovered=sum(x['grade']['arms'].get('corrupted_repair',{}).get('joint_correct',False) for x in informative)
        report.update(metrics=metrics,prefix_correct=sum(x['grade']['prefix_correct'] for x in details),program_correct=sum(x['grade']['program_correct'] for x in details),informative_corruption=len(informative),recovered=recovered)
        # Preserve primary selector statistics before teacher-boundary diagnostics.
        primary_calls=runtime.select.calls;report['primary_formal_neural_calls']=primary_calls
        write(a.run/'stage_controls.json',runtime.diagnostics(rows));math=runtime.math_probes();write(a.run/'formal_probes.json',math);report['formal_probes']={"correct":sum(x['correct'] for x in math),"total":len(math)};runtime.finish();report['gates']={'frozen':all(report['weights_unchanged'].values()),'clean_joint':metrics['clean_verified']['joint_correct']==total,'recovery_informative':len(informative)>0,'recovery_joint':bool(informative) and recovered==len(informative),'formal_neural_calls':primary_calls>0,'formal_probes':all(x['correct'] for x in math)};report['status']='SMOKE_ONLY' if a.smoke else 'NATIVE_COMPOSITION_PASS' if all(report['gates'].values()) else 'PARTIAL_OR_FAILED_INTEGRATION'
    except Exception as e:
        report.update(error=str(e),traceback=traceback.format_exc());print(report['traceback'],flush=True)
    finally:
        report['protected_after']={k:sha(Path(k)) if Path(k).is_file() else None for k in report.get('protected_before',{})};report['protected_unchanged']=report['protected_after']==report.get('protected_before',{});report['seconds']=time.monotonic()-t
        if not report['protected_unchanged']:report['status']='INTEGRITY_FAILURE'
        write(a.run/'summary.json',report);out=a.run.parent/f'{NAME}_report_{tag}.zip'
        with zipfile.ZipFile(out,'x',zipfile.ZIP_DEFLATED) as z:
            for f in sorted(a.run.glob('*')):
                if f.is_file():z.write(f,f.name)
            z.write(Path(__file__),'source/nexus021.py')
        print(report['status'], '\n',json.dumps(report.get('metrics',{}),indent=2),'\nREPORT',out,flush=True)
    return 1 if report['status'] in ('ERROR','INTEGRITY_FAILURE') else 0
if __name__=='__main__':raise SystemExit(main())
