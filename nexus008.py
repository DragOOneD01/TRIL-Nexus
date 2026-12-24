"""NEXUS-008: detect committed wrong steps, rollback and repair with a frozen 007 core.
A-P, functional directed graphs, known hop count. The learned verifier scores
local transitions; the rollback policy is explicit. No labels enter recovery.
All-state neural tables are cached for controlled policy comparison, not a
claim of online acceleration. Teacher graph lookups are train/calibration only.
"""
import argparse, itertools, json, random, time, zipfile
from collections import defaultdict
from dataclasses import asdict, replace
from pathlib import Path
import torch
from torch.nn import functional as F
import nexus007 as prev
from nexus.config import digest
from nexus.checkpoint import file_hash, load, save, write_json
from nexus.learning import setup, device_for
from nexus003 import cpu_state, mem, reset_mem
r6=prev.r6; r5=prev.r5; r4=prev.r4; r3=prev.r3
ROOT=Path(__file__).resolve().parent
REF=json.loads((ROOT/'nexus008_reference.json').read_text())
SYMBOLS=tuple(r5.SYMBOLS); N=len(SYMBOLS); IDX={x:i for i,x in enumerate(SYMBOLS)}
MODES=('clean','single','double')
POLICIES=('accept','restart','agreement','verify_only','rollback_top1','rollback_top4','verifier_only')
BUDGETS=(0,2,4,8,15)

def sources(): return {**prev.sources(),**{k:file_hash(ROOT/k) for k in ('nexus008.py','nexus008_reference.json')}}

def historical():
    m=REF['manifest']
    if m['sources']!=prev.sources(): raise ValueError('007 source mismatch')
    old=prev.historical(); rows=prev.datasets(m['seed'],m['train_groups'],m['groups'],old)
    observed={k:{f:digest([asdict(q) for q in rr]) for f,rr in ss.items()} for k,ss in rows.items()}
    if observed!=m['datasets']: raise ValueError('007 dataset mismatch')
    out=set(old)
    for ss in rows.values():
        out.update(map(prev.gh,ss['typed']))
        for f in ('old','graph'): out.update(r5.gh(q.edges) for q in ss[f])
    return out

def dataset(seed,split,groups,ban):
    rng=random.Random(seed); seen=set(ban); rows=[]
    for hops in ((1,2,3) if split!='exam' else (1,2,3,4,6,8,12,15)):
        for family in ('chain','cycle'):
            for g in range(groups):
                for _ in range(20000):
                    nodes=rng.sample(SYMBOLS,N)
                    length=min(N,max(hops+1,rng.randint(4,8))+rng.randrange(0,2))
                    main=nodes[:length]; other=nodes[length:]
                    es=list(zip(main,main[1:])); offset=rng.randrange(length-hops)
                    if family=='cycle':
                        es.append((main[-1],main[0])); offset=rng.randrange(length)
                        path=tuple(main[(offset+i)%length] for i in range(hops+1))
                    else: path=tuple(main[offset:offset+hops+1])
                    # Disjoint distractor path/cycle. All in/out degrees <=1.
                    if len(other)>1:
                        k=rng.randint(2,len(other)); es.extend(zip(other[:k],other[1:k]))
                        if rng.random()<.5: es.append((other[k-1],other[0]))
                    rng.shuffle(es); es=tuple(es)
                    if r6.r2.graph_ok(es,split,seen): break
                else: raise RuntimeError('graph exhaustion')
                seen.add(r5.gh(es)); gid=f'{split}_{family}_{hops}_{g}'
                for direction,p in [('forward',path),('inverse',path[::-1])]:
                    for order,e in ([('base',es)] if split=='train' else [('base',es),('reverse',es[::-1])]):
                        rows.append(r6.Task(gid,e,p[0],direction,hops,order,p[1:]))
    return rows

def local_queries(rows):
    """All possible current states in each presented graph/direction; public only."""
    if any(type(q) is not r6.Input for q in rows): raise TypeError('public Input required')
    keys=list(dict.fromkeys((q.edges,q.direction) for q in rows))
    return [r6.Input('',es,s,direction,1,'') for es,direction in keys for s in SYMBOLS]

def targets(rows,d):
    """Teacher only: local edge validity, including nodes with no continuation."""
    ys=[]
    for q in rows:
        es=set(q.edges if q.direction=='forward' else ((b,a) for a,b in q.edges))
        ys.append([(q.query,s) in es for s in SYMBOLS])
    return torch.tensor(ys,device=d,dtype=torch.float32)

def score(v,rows,d):
    if any(type(q) is not r6.Input for q in rows): raise TypeError('public Input required')
    candidates=torch.tensor(list(map(ord,SYMBOLS)),device=d).expand(len(rows),-1)
    return v(*r5.verifier_inputs(rows,d),candidates)

def calibrate(logits,y):
    """Dev only: balanced accuracy, then precision against false acceptance."""
    best=None; out=None
    for t in [-8.,-6.,-4.,-3.,-2.,-1.,0.,1.,2.,3.,4.,6.,8.]:
        pred=logits>=t; pos=y.bool(); tp=int((pred&pos).sum()); tn=int((~pred&~pos).sum()); fp=int((pred&~pos).sum()); fn=int((~pred&pos).sum())
        key=(tp/max(tp+fn,1)+tn/max(tn+fp,1),-fp,-abs(t))
        if best is None or key>best: best=key;out=dict(threshold=t,tp=tp,tn=tn,fp=fp,fn=fn,balanced_accuracy=key[0]/2)
    return out

@torch.no_grad()
def verifier_logits(v,rows,d,bs):
    return torch.cat([score(v,rows[i:i+bs],d).cpu() for i in range(0,len(rows),bs)])

def fit(root,train,dev,d,a,manifest_hash):
    cp=root/'verifier.pt'; resume=root/'verifier_resume.pt'; outcome=root/'verifier.json'
    v=r5.Verifier().to(d); opt=torch.optim.AdamW(v.parameters(),lr=a.lr,foreach=False,fused=False)
    if outcome.exists():
        out=json.loads(outcome.read_text()); assert file_hash(cp)==out['sha256']; v.load_state_dict(load(cp)['model']);return v.eval(),out
    tr=local_queries(list(map(r6.public,train))); dv=local_queries(list(map(r6.public,dev))); ydev=targets(dv,torch.device('cpu')); hist=[]; start=0; best=None; bestkey=None; elapsed=0.; beststep=0
    if resume.exists():
        s=load(resume); assert s['manifest_hash']==manifest_hash; v.load_state_dict(s['model']);opt.load_state_dict(s['optimizer']);start=s['step'];hist=s['history'];best=s['best'];bestkey=s['bestkey'];beststep=s['beststep'];elapsed=s['seconds']
    for step in range(start+1,a.steps+1):
        tick=time.perf_counter(); v.train(); rng=random.Random(a.seed+step*10000019); batch=rng.choices(tr,k=a.batch); y=targets(batch,d)
        z=score(v,batch,d); loss=F.binary_cross_entropy_with_logits(z,y,pos_weight=torch.tensor(15.,device=d))
        if not torch.isfinite(loss): raise FloatingPointError('nonfinite loss')
        opt.zero_grad(set_to_none=True);loss.backward();torch.nn.utils.clip_grad_norm_(v.parameters(),1.,error_if_nonfinite=True);opt.step()
        if d.type=='cuda': torch.cuda.synchronize(d)
        elapsed+=time.perf_counter()-tick
        if step%a.eval_every==0 or step==a.steps:
            v.eval(); cal=calibrate(verifier_logits(v,dv,d,a.eval_batch),ydev); key=(cal['balanced_accuracy'],-cal['fp']); hist.append(dict(step=step,loss=float(loss.detach()),**cal)); print('VERIFIER',hist[-1],flush=True)
            if bestkey is None or tuple(key)>tuple(bestkey): bestkey=key;best=cpu_state(v);beststep=step
            save(resume,dict(manifest_hash=manifest_hash,model=cpu_state(v),optimizer=opt.state_dict(),step=step,history=hist,best=best,bestkey=bestkey,beststep=beststep,seconds=elapsed))
    v.load_state_dict(best);v.eval(); cal=calibrate(verifier_logits(v,dv,d,a.eval_batch),ydev)
    save(cp,dict(model=best,threshold=cal['threshold'],step=beststep,manifest_hash=manifest_hash));out=dict(sha256=file_hash(cp),history=hist,selected_step=beststep,calibration=cal,training_seconds=elapsed,parameters=sum(p.numel() for p in v.parameters()));write_json(outcome,out);return v,out

@torch.no_grad()
def neural_tables(core,v,rows,d,bs):
    """Neural output only. Full precomputation deliberately shared across policies."""
    local=local_queries(rows); core.eval();v.eval();reset_mem(d); t=time.perf_counter(); all_logits=[]
    ids=torch.tensor(list(map(ord,SYMBOLS)),device=d)
    for i in range(0,len(local),bs):
        z=r4.logits(core,local[i:i+bs],d).index_select(-1,ids)
        if not torch.isfinite(z).all(): raise FloatingPointError('nonfinite core logits')
        all_logits.extend(z.cpu().tolist())
    if d.type=='cuda': torch.cuda.synchronize(d)
    core_seconds=time.perf_counter()-t;core_mem=mem(d);reset_mem(d); t=time.perf_counter(); raw=verifier_logits(v,local,d,bs)
    if not torch.isfinite(raw).all(): raise FloatingPointError('nonfinite verifier logits')
    scores=raw.tolist();verifier_seconds=time.perf_counter()-t; verifier_mem=mem(d)
    tables={}
    for i in range(0,len(local),N):
        key=(local[i].edges,local[i].direction); tables[key]=(all_logits[i:i+N],scores[i:i+N])
    return tables,dict(core_seconds=core_seconds,verifier_seconds=verifier_seconds,core_memory=core_mem,verifier_memory=verifier_mem,core_queries=len(local),verifier_queries=len(local),verifier_candidate_scores=len(local)*N)

def ranked(row,k): return sorted(range(N),key=lambda j:(-row[j],j))[:k]

def initial_trace(q,table,mode,seed):
    if type(q) is not r6.Input: raise TypeError('public Input required')
    rng=random.Random(int(digest([seed,q.edges,q.query,q.direction,q.hops,mode])[:16],16))
    count={'clean':0,'single':1,'double':2}[mode]; positions=set(rng.sample(range(q.hops),min(count,q.hops)))
    current=IDX[q.query]; trace=[]; injected=[]
    for hop in range(q.hops):
        pred=ranked(table[current],1)[0]; chosen=pred
        if hop in positions:
            chosen=rng.choice([j for j in range(N) if j!=pred]);injected.append(dict(hop=hop,proposed=pred,committed=chosen))
        trace.append(chosen);current=chosen # committed state, including wrong state, drives next hop
    return trace,injected

def recover(q,tables,initial,policy,budget,threshold):
    """No graph traversal, gold answer, or label. Explicit audit/rollback policy.
    Budget counts additional proposal steps; verifier candidate scores and HLR
    queries are tracked separately. The initial committed trace is common.
    """
    if type(q) is not r6.Input: raise TypeError('public Input required')
    if len(initial)!=q.hops or budget<0: raise ValueError('bad trace or budget')
    core,verify=tables; cur=IDX[q.query]; trace=[]; fail=None; steps=0; checks=0; calls=0
    if policy=='accept': return dict(trace=list(initial),abstained=False,first_reject=None,proposal_steps=0,core_calls=0,verifier_scores=0)
    if policy in ('restart','verifier_only'): trace=[]
    else:
        for i,j in enumerate(initial):
            if policy=='agreement': valid=j==ranked(core[cur],1)[0];calls+=1
            else: valid=verify[cur][j]>=threshold;checks+=1
            if not valid: fail=i;break
            trace.append(j);cur=j
        if fail is None: return dict(trace=trace,abstained=False,first_reject=None,proposal_steps=0,core_calls=calls,verifier_scores=checks)
    while policy!='verify_only' and len(trace)<q.hops and steps<budget:
        steps+=1
        if policy=='verifier_only': cand=list(range(N))
        else: cand=ranked(core[cur],4 if policy=='rollback_top4' else 1);calls+=1
        if policy in ('rollback_top1','rollback_top4','verifier_only'):
            checks+=len(cand);chosen=max(cand,key=lambda j:(verify[cur][j],-j))
            if verify[cur][chosen]<threshold: break
        else: chosen=cand[0]
        trace.append(chosen);cur=chosen
    return dict(trace=trace,abstained=len(trace)!=q.hops,first_reject=fail,proposal_steps=steps,core_calls=calls,verifier_scores=checks)

def summarize(rows):
    metrics=defaultdict(lambda:dict(total=0,initial_correct=0,initial_path_correct=0,correct=0,path_correct=0,wrong=0,abstained=0,initial_wrong=0,recovered=0,regressed=0,initial_path_wrong=0,path_recovered=0,path_regressed=0,detected_wrong_path=0,false_reject=0,first_error_localized=0,proposal_steps=0,core_calls=0,verifier_scores=0))
    for x in rows:
        for key in ('all',f"hops_{x['hops']}",x['direction'],x['family'],'ood' if x['hops']>3 else 'id'):
            s=metrics[key];s['total']+=1
            for k in ('initial_correct','initial_path_correct','correct','path_correct','wrong','abstained','proposal_steps','core_calls','verifier_scores'): s[k]+=x[k]
            s['initial_wrong']+=not x['initial_correct'];s['recovered']+=not x['initial_correct'] and x['correct'];s['regressed']+=x['initial_correct'] and not x['correct']
            s['initial_path_wrong']+=not x['initial_path_correct'];s['path_recovered']+=not x['initial_path_correct'] and x['path_correct'];s['path_regressed']+=x['initial_path_correct'] and not x['path_correct']
            s['detected_wrong_path']+=not x['initial_path_correct'] and x['first_reject'] is not None;s['false_reject']+=x['initial_path_correct'] and x['first_reject'] is not None;s['first_error_localized']+=x['first_error'] is not None and x['first_error']==x['first_reject']
    return dict(metrics)

def evaluate(rows,tables,threshold,seed):
    results={}; detail=[]
    for mode in MODES:
        cache=[]
        for q in rows:
            pub=r6.public(q); table=tables[(q.edges,q.direction)]; trace,injected=initial_trace(pub,table[0],mode,seed); expected=[IDX[x] for x in q.trace]
            first=next((i for i,(a,b) in enumerate(zip(trace,expected)) if a!=b),None)
            cache.append((q,pub,table,trace,injected,expected,first))
        for policy in POLICIES:
            for budget in ((0,) if policy in ('accept','verify_only') else BUDGETS):
                batch=[]
                for q,pub,table,trace,injected,expected,first in cache:
                    r=recover(pub,table,trace,policy,budget,threshold); pred=None if r['abstained'] else r['trace'][-1]; correct=pred==expected[-1]
                    batch.append(dict(group=q.group,order=q.order,edges=q.edges,query=q.query,direction=q.direction,hops=q.hops,family=q.group.split('_')[1],expected_trace=expected,initial_trace=trace,injected=injected,first_error=first,initial_correct=trace[-1]==expected[-1],initial_path_correct=trace==expected,correct=correct,path_correct=r['trace']==expected,wrong=not correct and not r['abstained'],**r))
                key=f'{mode}/{policy}/{budget}'; results[key]=summarize(batch); detail.append((key,batch))
    return results,detail

def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--run',type=Path,default=Path('runs/NEXUS-008'));p.add_argument('--checkpoints',type=Path,default=Path('runs'));p.add_argument('--device',choices=('auto','cpu','cuda'),default='auto');p.add_argument('--small',action='store_true');p.add_argument('--resume',action='store_true');p.add_argument('--audit-only',action='store_true');p.add_argument('--seed',type=int,default=100827);p.add_argument('--steps',type=int,default=1024);p.add_argument('--eval-every',type=int,default=128);p.add_argument('--batch',type=int,default=64);p.add_argument('--eval-batch',type=int,default=32);p.add_argument('--train-groups',type=int,default=48);p.add_argument('--dev-groups',type=int,default=8);p.add_argument('--groups',type=int,default=12);p.add_argument('--lr',type=float,default=.002);a=p.parse_args(argv)
    if min(a.steps,a.eval_every,a.batch,a.eval_batch,a.train_groups,a.dev_groups,a.groups)<1 or a.lr<=0: p.error('invalid sizes')
    d=device_for(a.device);setup(a.seed,d);c=r6.config(a.small);core=r3.HLR(c).to(d);path=a.checkpoints/'NEXUS-007/replay/selected.pt';sha=None
    if not a.small and not a.audit_only:
        sha=file_hash(path)
        if sha!=REF['checkpoint_sha256']: raise ValueError('007 replay checkpoint mismatch')
        s=load(path); assert s['config']==asdict(c) and s['arm']=='replay';core.load_state_dict(s['model']);del s
    core.requires_grad_(False).eval(); before=digest({k:str(v.shape) for k,v in core.state_dict().items()})
    if a.audit_only:
        rr=dataset(a.seed,'dev',1,set())[:2];pub=list(map(r6.public,rr));v=r5.Verifier().to(d);tab,info=neural_tables(core,v,pub,d,a.eval_batch)
        for q in pub:
            z=r4.logits(core,[q],d)[0,[ord(x) for x in SYMBOLS]].detach().cpu(); expected=torch.tensor(tab[(q.edges,q.direction)][0][IDX[q.query]])
            assert torch.allclose(z,expected,atol=2e-4,rtol=2e-4)
        print('AUDIT',dict(core_parameters=sum(p.numel() for p in core.parameters()),verifier_parameters=sum(p.numel() for p in v.parameters()),parity=True,**info),flush=True);return
    ban=historical(); used=set(ban); rows={}
    for i,(name,groups) in enumerate((('train',a.train_groups),('dev',a.dev_groups),('exam',a.groups))):
        rs=dataset(a.seed+i,name,groups,used);gs={r5.gh(q.edges) for q in rs};assert not gs&used;used.update(gs);rows[name]=rs
    cfg={k:getattr(a,k) for k in ('seed','steps','eval_every','batch','eval_batch','train_groups','dev_groups','groups','lr','small')};cfg.update(device=str(d),torch=str(torch.__version__),model=asdict(c),sources=sources(),checkpoint_sha256=sha,historical_excluded=len(ban),datasets={k:digest([asdict(q) for q in rs]) for k,rs in rows.items()},counts={k:len(rs) for k,rs in rows.items()},modes=MODES,policies=POLICIES,budgets=BUDGETS);cfg=json.loads(json.dumps(cfg));root=a.run
    if a.resume:
        if json.loads((root/'manifest.json').read_text())!=cfg: raise ValueError('resume configuration differs')
    else:root.mkdir(parents=True,exist_ok=False);write_json(root/'manifest.json',cfg)
    verifier,out=fit(root,rows['train'],rows['dev'],d,a,digest(cfg));threshold=out['calibration']['threshold']; summary={}
    for split in ('dev','exam'):
        sp=root/(split+'_summary.json'); dp=root/(split+'_predictions.jsonl')
        if sp.exists() and dp.exists(): summary[split]=json.loads(sp.read_text());assert summary[split]['predictions_sha256']==file_hash(dp);continue
        tables,info=neural_tables(core,verifier,list(map(r6.public,rows[split])),d,a.eval_batch);print(split,'TABLES',info,flush=True)
        result,details=evaluate(rows[split],tables,threshold,a.seed+739);tmp=dp.with_suffix('.tmp')
        with tmp.open('w',encoding='utf-8') as f:
            for key,rs in details:
                for x in rs:f.write(json.dumps(dict(configuration=key,**x),separators=(',',':'))+'\n')
        tmp.replace(dp);summary[split]=dict(metrics=result,cache=info,predictions_sha256=file_hash(dp));write_json(sp,summary[split]);print(split,{key:result[key]['all'] for key in ('clean/accept/0','single/accept/0','single/rollback_top4/15','double/rollback_top4/15')},flush=True)
    if sha is not None and file_hash(path)!=sha: raise RuntimeError('original checkpoint changed')
    write_json(root/'summary.json',dict(verifier=out,results=summary,note='Committed discrete state corruption, known hops, functional graph (no branching within a direction). Verifier learned local edge validity; explicit rollback policy. All-state table precompute costs separate from logical calls. No latency saving asserted. No exam labels used in proposals/selection. Small random smoke.'))
    report=root.parent/f'{root.name}_report_{time.strftime("%Y%m%d_%H%M%S")}_{time.time_ns()%1000000000:09d}.zip'
    with zipfile.ZipFile(report,'x',zipfile.ZIP_DEFLATED) as z:
        for f in sorted(root.glob('*.json*')): z.write(f,f.relative_to(root))
        for k in sources(): z.write(ROOT/k,'source/'+k)
    print('REPORT',report,flush=True)
if __name__=='__main__':main()
