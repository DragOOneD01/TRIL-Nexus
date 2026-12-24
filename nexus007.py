"""NEXUS-007 James Bond: continual typed binding with cumulative retention.
R6 core is adapted; R7 head and 006 controller stay frozen. Teacher targets
and reference graph algorithms are training/evaluation only. No target at inference.
"""
import argparse, itertools, json, random, time, zipfile
from collections import defaultdict
from dataclasses import dataclass, asdict
from pathlib import Path
import torch
from torch.nn import functional as F
import nexus006 as prev
from nexus.config import digest
from nexus.checkpoint import save, load, file_hash, write_json
from nexus.learning import setup, device_for
from nexus003 import cpu_state, mem, reset_mem, clean
r7=prev.r; r6=r7.r6; r5=r6.r5; r3=r6.r3; r4=r6.r4
ROOT=Path(__file__).resolve().parent
REF=json.loads((ROOT/'nexus007_reference.json').read_text())
ARMS=('base','full','replay','distill','protected')

def sources(): return {**prev.sources(),**{k:file_hash(ROOT/k) for k in ('nexus007.py','nexus007_reference.json')}}

def historical():
    m=REF['manifest']; assert m['sources']==prev.sources(), '006 source mismatch'
    old=prev.historical(); out=set(old)
    for i,k in enumerate(('train','dev','exam')):
        rows=prev.dataset(m['seed']+i,k,m['train_groups'] if k=='train' else m['groups'],old)
        assert digest([asdict(q) for q in rows])==m['datasets'][k], '006 dataset mismatch'
        out.update(r5.gh(q.edges) for q in rows)
    return out

@dataclass(frozen=True)
class Input:
    group:str
    edges:tuple
    query:str
    direction:str
    relation:str
    order:str
@dataclass(frozen=True)
class Task(Input):
    answer:str

def public(q): return Input(q.group,q.edges,q.query,q.direction,q.relation,q.order)
def gh(q): return r5.gh(tuple((a,b) for _,a,b in q.edges))

def typed_dataset(seed,split,groups,ban):
    rng=random.Random(seed); seen=set(ban); rows=[]
    for n in ((2,3,4) if split!='exam' else (2,3,4,6,8)):
        for g in range(groups):
            for _ in range(20000):
                nodes=rng.sample(r7.SYMBOLS,2*n); a,b=nodes[:n],nodes[n:]; c=b[:]; rng.shuffle(c)
                if any(x==y for x,y in zip(b,c)): continue
                es=[('R',x,y) for x,y in zip(a,b)]+[('S',x,y) for x,y in zip(a,c)]
                untyped=tuple((x,y) for _,x,y in es)
                if r6.r2.graph_ok(untyped,split,seen): break
            else: raise RuntimeError('typed graph exhaustion')
            seen.add(r5.gh(untyped)); rng.shuffle(es); es=tuple(es); gid=f'{split}_typed_{n}_{g}'
            for rel,x,y in es:
                for direction,q,ans in [('forward',x,y),('inverse',y,x)]:
                    for order,e in ([('base',es)] if split=='train' else [('base',es),('reverse',es[::-1])]):
                        rows.append(Task(gid,e,q,direction,rel,order,ans))
    return rows

def pack(rows,d):
    if any(type(q) is not Input for q in rows): raise TypeError('public Input required')
    slots=max(len(q.edges) for q in rows); seq=[]; masks=[]
    for q in rows:
        es=[r3.TOK.prompt(rel+':'+a+'>'+b) for rel,a,b in q.edges]
        qs=r3.TOK.prompt(('Q' if q.direction=='forward' else 'I')+':'+q.query)
        qs=qs[:-1]+[ord(q.relation),ord(' '),r3.TOK.SEP]
        assert len(qs)==len(es[0])==7
        seq.append(es+[es[0]]*(slots-len(es))+[qs]); masks.append([True]*len(es)+[False]*(slots-len(es)))
    return torch.tensor(seq,device=d),torch.tensor(masks,device=d,dtype=torch.bool)

def typed_logits(m,rows,d): return m.forward_task(pack(rows,d),'hierarchical')[0]

def protect(m):
    # All tensors upstream of the R7 head's interface remain identical.
    for mod in (m.token,m.position,m.blocks[0],m.blocks[1]): mod.requires_grad_(False)

def encoder_names(m):
    return [k for k in m.state_dict() if k.startswith(('token.','position.','blocks.0.','blocks.1.'))]

def old_rows(seed,split,groups,ban):
    chain=r6.dataset(seed,split,groups,ban,split=='train'); used={r5.gh(q.edges) for q in chain}
    assoc=r5.dataset(seed+1000,split,groups,ban|used,split=='train')
    return chain+[r6.Task(q.group,q.edges,q.query,q.direction,1,q.order,(q.answer,)) for q in assoc]

def datasets(seed,train_groups,groups,ban):
    used=set(ban); result={}
    for i,k in enumerate(('train','dev','exam')):
        n=train_groups if k=='train' else groups
        typed=typed_dataset(seed+i,k,n,used); used.update(map(gh,typed))
        old=old_rows(seed+10000+i,k,n,used); used.update(r5.gh(q.edges) for q in old)
        graph=[] if k=='train' else prev.dataset(seed+20000+i,k,n,used)
        used.update(r5.gh(q.edges) for q in graph)
        result[k]={'typed':typed,'old':old,'graph':graph}
    return result

def sample(rows,seed,step,n,old=False):
    rng=random.Random(seed+step*10000019+(917 if old else 0))
    if not old: return rng.choices(rows,k=n)
    # Replay balanced across one-hop and multi-hop tasks; no dev/exam replay.
    a=[q for q in rows if q.hops==1]; b=[q for q in rows if q.hops>1]
    return [rng.choice(a if i%2==0 else b) for i in range(n)]

def kd_loss(student,teacher,mask,temp=2.):
    return F.kl_div(F.log_softmax(student[mask]/temp,-1),F.softmax(teacher[mask]/temp,-1),reduction='batchmean')*temp**2

def record(stats,records,group,keys,expected,predicted,trace_ok=None,**extra):
    correct=expected==predicted
    records.append(dict(group=group,keys=keys,expected=expected,prediction=predicted,correct=correct,trace_correct=trace_ok,**extra))
    for k in keys:
        s=stats[k]; s['total']+=1;s['correct']+=correct;s['trace_total']+=trace_ok is not None;s['trace_correct']+=trace_ok is True

def empty_stats(): return defaultdict(lambda:dict(total=0,correct=0,trace_total=0,trace_correct=0))

@torch.no_grad()
def assess(m,head,controller,rows,d,bs,threshold,seed):
    m.eval();head.eval();controller.eval(); stats=empty_stats(); records=[]; start=time.perf_counter()
    for i in range(0,len(rows['typed']),bs):
        batch=rows['typed'][i:i+bs]; pred=typed_logits(m,list(map(public,batch)),d).argmax(-1).cpu().tolist()
        for q,p in zip(batch,pred): record(stats,records,q.group,['new','new_'+q.relation,'new_'+q.direction,'new_ood' if len(q.edges)>8 else 'new_id'],ord(q.answer),p,order=q.order,edges=q.edges,query=q.query,relation=q.relation,direction=q.direction)
    for stress in (False,True):
        for i in range(0,len(rows['old']),bs):
            batch=rows['old'][i:i+bs]; final,trace=r6.rollout(m,list(map(r6.public,batch)),d,'soft_corrupt',seed,1. if stress else 0.)
            for q,p,t in zip(batch,final.argmax(-1).cpu().tolist(),trace.argmax(-1).cpu().tolist()):
                expected=list(map(ord,q.trace)); k='old_stress' if stress else 'old_clean'; typ='one' if q.hops==1 else 'multi'
                record(stats,records,q.group,[k,k+'_'+typ,k+'_'+q.direction,k+'_ood' if q.hops>3 else k+'_id'],expected[-1],p,t[:q.hops]==expected,order=q.order,edges=q.edges,query=q.query,direction=q.direction,hops=q.hops,expected_trace=expected,predicted_trace=t[:q.hops])
    rr=rows['graph']; pub=list(map(r7.public,rr)); cache=r7.encode(m,pub,d,8)
    data=prev.transitions(head,pub,cache,d,bs)
    for mode,budget in [('fixed',15),('learned',3),('learned',7),('learned',15)]:
        preds=[];cost=[]
        for i in range(0,len(rr),bs):
            p,c,_,_=prev.rollout(tuple(t[i:i+bs] for t in data),mode,controller,threshold,budget,d); preds.extend(p.tolist());cost.extend(c.tolist())
        for q,p,c in zip(rr,preds,cost):
            k=f'graph_{mode}_{budget}'; record(stats,records,q.group,[k],q.distance,p,order=q.order,edges=q.edges,start=q.start,goal=q.goal,steps=c,abstained=p==prev.ABSTAIN)
    return dict(metrics=dict(stats),predictions=records,seconds=time.perf_counter()-start)

# Per-case retention: a gained example cannot conceal a previously correct one lost.
# For low-budget controls compare new wrong actions too, including baseline abstentions.
RETENTION=('old_clean_one','old_clean_multi','old_stress_one','old_stress_multi','old_clean_forward','old_clean_inverse','old_stress_forward','old_stress_inverse','old_clean_ood','old_stress_ood','graph_fixed_15','graph_learned_3','graph_learned_7','graph_learned_15')
def compare(base,candidate):
    assert len(base['predictions'])==len(candidate['predictions']); out=defaultdict(lambda:dict(total=0,base_correct=0,lost=0,gained=0,changed=0,new_wrong=0,trace_lost=0,trace_base_correct=0,step_changes=0,base_steps=0,candidate_steps=0))
    for a,b in zip(base['predictions'],candidate['predictions']):
        assert (a['group'],a['keys'],a['expected'],a['order'])==(b['group'],b['keys'],b['expected'],b['order'])
        if a['keys'][0]=='new': continue
        for k in a['keys']:
            z=out[k];z['total']+=1;z['base_correct']+=a['correct'];z['lost']+=a['correct'] and not b['correct'];z['gained']+=not a['correct'] and b['correct'];z['changed']+=a['prediction']!=b['prediction'];z['trace_lost']+=a['trace_correct'] is True and b['trace_correct'] is not True;z['trace_base_correct']+=a['trace_correct'] is True
            if 'steps' in a: z['step_changes']+=a['steps']!=b['steps'];z['base_steps']+=a['steps'];z['candidate_steps']+=b['steps']
            z['new_wrong']+= (a['correct'] or a.get('abstained',False)) and not b['correct'] and not b.get('abstained',False)
    return dict(out)

def selection(base,res):
    c=compare(base,res); ratios=[max(v['lost']/max(v['base_correct'],1),v['trace_lost']/max(v['trace_base_correct'],1)) for k,v in c.items() if k in RETENTION]; maxloss=max(ratios,default=0.); wrong=sum(c[k]['new_wrong'] for k in RETENTION if k.startswith('graph_learned') and k in c)
    new=res['metrics']['new']; acc=new['correct']/new['total']; safe=maxloss<=.01 and wrong==0
    return (int(safe),acc if safe else -maxloss, -maxloss if safe else acc,-wrong)

def phase(root,arm,c,initial,head,controller,teacher,rows,baseline,d,a,mhash,threshold):
    folder=root/arm;folder.mkdir(exist_ok=True);done=folder/'outcome.json';final=folder/'selected.pt'; cp=folder/'resume.pt'
    if done.exists():
        out=json.loads(done.read_text());assert file_hash(final)==out['sha256'];return out
    m=r3.HLR(c).to(d);m.load_state_dict(initial)
    if arm=='protected': protect(m)
    opt=torch.optim.AdamW([p for p in m.parameters() if p.requires_grad],lr=a.lr,foreach=False,fused=False)
    step=0;best=None;best_key=None;best_step=0;hist=[];elapsed=0.;peak={};stream='0'*64; replay_stream='0'*64
    if cp.exists():
        st=load(cp);assert st['manifest_hash']==mhash and st['arm']==arm;m.load_state_dict(st['model']);opt.load_state_dict(st['optimizer']);step,best,best_key,best_step,hist,elapsed,peak,stream,replay_stream=(st[k] for k in ('step','best','best_key','best_step','history','elapsed','peak','stream','replay_stream'));del st
    def evaluate():
        nonlocal best,best_key,best_step
        res=assess(m,head,controller,rows['dev'],d,a.eval_batch,threshold,a.seed+77);key=selection(baseline['dev'],res);ret=compare(baseline['dev'],res)
        hist.append(dict(step=step,metrics=res['metrics'],selection_key=key,retention=ret))
        if best_key is None or tuple(key)>tuple(best_key): best=cpu_state(m);best_key=key;best_step=step
        print(arm,step,'new',res['metrics']['new'],'selection',key,flush=True)
    if not hist: evaluate()
    reset_mem(d)
    while step<a.steps:
        tick=time.perf_counter();step+=1;m.train();new=sample(rows['train']['typed'],a.seed,step,a.batch);stream=digest([stream,[asdict(q) for q in new]])
        opt.zero_grad(set_to_none=True);logits=typed_logits(m,list(map(public,new)),d); y=torch.tensor([ord(q.answer) for q in new],device=d);loss=F.cross_entropy(logits,y);loss.backward()
        if arm!='full':
            old=sample(rows['train']['old'],a.seed,step,a.replay_batch,True);replay_stream=digest([replay_stream,[asdict(q) for q in old]]);pub=list(map(r6.public,old));p,trace=r6.rollout(m,pub,d,'soft_corrupt',a.seed+step,.25)
            loss_old=r6.loss_for(p,trace,old,d,'soft_corrupt')
            if arm in ('distill','protected'):
                with torch.no_grad(): _,target=r6.rollout(teacher,pub,d,'soft_corrupt',a.seed+step,.25)
                loss_old=loss_old+kd_loss(trace,target,r6.targets(old,d).ne(-100))
            (.5*loss_old).backward()
        torch.nn.utils.clip_grad_norm_(m.parameters(),1.,error_if_nonfinite=True);opt.step()
        if d.type=='cuda': torch.cuda.synchronize(d)
        elapsed+=time.perf_counter()-tick
        if step%a.eval_every==0 or step==a.steps:
            for k,v in (mem(d) or {}).items(): peak[k]=max(peak.get(k,0),v)
            evaluate();save(cp,dict(manifest_hash=mhash,arm=arm,model=cpu_state(m),optimizer=opt.state_dict(),step=step,best=best,best_key=best_key,best_step=best_step,history=hist,elapsed=elapsed,peak=peak,stream=stream,replay_stream=replay_stream));reset_mem(d)
    m.load_state_dict(best); changed=[k for k in encoder_names(m) if not torch.equal(best[k],initial[k])]; assert arm!='protected' or not changed
    save(final,dict(model=best,config=asdict(c),arm=arm,step=best_step,base_sha256=REF['manifest']['base_sha256'] if not a.small else None))
    out=dict(arm=arm,sha256=file_hash(final),best_step=best_step,history=hist,training_seconds=elapsed,training_memory=peak,stream=stream,replay_stream=replay_stream,encoder_changed=changed,trainable_parameters=sum(p.numel() for p in m.parameters() if p.requires_grad))
    for k in ('dev','exam'):
        res=assess(m,head,controller,rows[k],d,a.eval_batch,threshold,a.seed+77);write_json(folder/(k+'.json'),res);ret=compare(baseline[k],res);out[k]=dict(metrics=res['metrics'],retention=ret,seconds=res['seconds'],strict_retention=all(v['lost']==v['trace_lost']==v['new_wrong']==0 for v in ret.values()));
        if arm=='protected': assert all(v['changed']==v['step_changes']==0 for key,v in ret.items() if key.startswith('graph_')), 'protected downstream parity failed'
    write_json(done,out);del m,opt,best;clean(d);return out

def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--run',type=Path,default=Path('runs/NEXUS-007'));p.add_argument('--checkpoints',type=Path,default=Path('runs'));p.add_argument('--device',choices=('auto','cpu','cuda'),default='auto');p.add_argument('--small',action='store_true');p.add_argument('--resume',action='store_true');p.add_argument('--audit-only',action='store_true');p.add_argument('--seed',type=int,default=90727);p.add_argument('--steps',type=int,default=768);p.add_argument('--eval-every',type=int,default=128);p.add_argument('--batch',type=int,default=6);p.add_argument('--replay-batch',type=int,default=4);p.add_argument('--eval-batch',type=int,default=12);p.add_argument('--train-groups',type=int,default=64);p.add_argument('--groups',type=int,default=4);p.add_argument('--lr',type=float,default=.0003);a=p.parse_args(argv)
    if min(a.steps,a.eval_every,a.batch,a.replay_batch,a.eval_batch,a.train_groups,a.groups)<1 or a.replay_batch<2 or a.lr<=0: p.error('invalid sizes')
    d=device_for(a.device);setup(a.seed,d);c=r6.config(a.small);core=r3.HLR(c).to(d);head=r7.Head(c.width,'frontier_deep').to(d);controller=prev.Controller().to(d);m=REF['manifest']; threshold=tuple(REF['threshold']); paths={}
    if not a.small and not a.audit_only:
        for label,rel,sha in [('core','NEXUS-005R6/soft_corrupt/selected.pt',m['base_sha256']),('head','NEXUS-005R7/frontier_deep/selected.pt',m['head_sha256']),('controller','NEXUS-006/controller.pt',REF['controller_sha256'])]:
            path=a.checkpoints/rel
            if file_hash(path)!=sha: raise ValueError('checkpoint mismatch: '+str(path))
            st=load(path);paths[label]=(str(path),sha)
            if label=='core': assert st['config']==asdict(c);core.load_state_dict(st['model'])
            elif label=='head': assert st['base_sha256']==m['base_sha256'] and st['width']==c.width;head.load_state_dict(st['model'])
            else: controller.load_state_dict(st['model'])
            del st
    initial=cpu_state(core);core.requires_grad_(False).eval();head.requires_grad_(False).eval();controller.requires_grad_(False).eval()
    if a.audit_only:
        student=r3.HLR(c).to(d);student.load_state_dict(initial);protect(student);rr=typed_dataset(a.seed,'dev',1,set())[:4];x=typed_logits(student,list(map(public,rr)),d);assert torch.isfinite(x).all();x.sum().backward();assert all(p.grad is None for k,p in student.named_parameters() if k in encoder_names(student));print('AUDIT',dict(core_parameters=sum(p.numel() for p in student.parameters()),protected_parameters=sum(p.numel() for p in student.parameters() if not p.requires_grad),finite=True),flush=True);return
    ban=historical();rows=datasets(a.seed,a.train_groups,a.groups,ban)
    cfg={k:getattr(a,k) for k in ('seed','steps','eval_every','batch','replay_batch','eval_batch','train_groups','groups','lr','small')};cfg.update(device=str(d),torch=str(torch.__version__),model=asdict(c),sources=sources(),checkpoints={k:v[1] for k,v in paths.items()},historical_excluded=len(ban),datasets={k:{f:digest([asdict(q) for q in rr]) for f,rr in ss.items()} for k,ss in rows.items()},counts={k:{f:len(rr) for f,rr in ss.items()} for k,ss in rows.items()});root=a.run
    if a.resume:
        if json.loads((root/'manifest.json').read_text())!=cfg: raise ValueError('resume configuration differs')
    else:root.mkdir(parents=True,exist_ok=False);write_json(root/'manifest.json',cfg)
    folder=root/'base';folder.mkdir(exist_ok=True);baseline={}
    for k in ('dev','exam'):
        path=folder/(k+'.json')
        if path.exists(): baseline[k]=json.loads(path.read_text())
        else: baseline[k]=assess(core,head,controller,rows[k],d,a.eval_batch,threshold,a.seed+77);write_json(path,baseline[k])
    print('BASE', {k:v['metrics']['new'] for k,v in baseline.items()},flush=True)
    results={arm:phase(root,arm,c,initial,head,controller,core,rows,baseline,d,a,digest(cfg),threshold) for arm in ARMS[1:]}
    for label,(path,sha) in paths.items(): assert file_hash(path)==sha, 'original checkpoint changed: '+label
    write_json(root/'summary.json',dict(base={k:v['metrics'] for k,v in baseline.items()},arms=results,note='Typed binding; R6 + frozen R7/006 evaluated on fresh graphs. Replay adds extra compute. Protected freezes embeddings and first two blocks. Dev selection permits <=1% loss per prior stratum and no new wrong adaptive decisions; strict per-case losses reported separately. L0-L2 raw decoder not tested. No automatic promotion. Small random smoke.'))
    report=root.parent/f'{root.name}_report_{time.strftime("%Y%m%d_%H%M%S")}_{time.time_ns()%1000000000:09d}.zip'
    with zipfile.ZipFile(report,'x',zipfile.ZIP_DEFLATED) as z:
        for f in sorted(root.rglob('*.json')): z.write(f,f.relative_to(root))
        for k in sources(): z.write(ROOT/k,'source/'+k)
    print('REPORT',report,flush=True)
if __name__=='__main__': main()
