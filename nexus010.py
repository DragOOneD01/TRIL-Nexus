"""NEXUS-010: versioned, content-addressed episodic memory, frozen Nexus-009.
Synthetic bipolar keys, masked dot-product retrieval on CPU; no semantic encoder.
Calibration sees only separate development keys. Graph labels never enter retrieval
or inference. Exact metadata, revision and deletion rules are explicit software.
"""
import argparse, json, random, time, zipfile
from dataclasses import dataclass, asdict
from pathlib import Path
from collections import defaultdict
import torch
import nexus009 as r9
from nexus.config import digest
from nexus.checkpoint import file_hash, write_json
from nexus.learning import setup, device_for
from nexus003 import mem, reset_mem
ROOT=Path(__file__).resolve().parent
REF=json.loads((ROOT/'nexus010_reference.json').read_text())
D=128; SYMBOLS=r9.SYMBOLS
CONDITIONS={'clean':(128,0),'partial':(64,0),'noisy':(64,6),'severe':(32,6)}

def sources(): return {**r9.sources(),**{k:file_hash(ROOT/k) for k in ('nexus010.py','nexus010_reference.json')}}

def history():
    m=REF['manifest']
    if m['sources']!=r9.sources() or m['checkpoints']!=r9.REF['checkpoints'] or not all(v['pass_all'] for v in REF['verdicts']): raise ValueError('009 reference mismatch')
    used=r9.historical()
    for i in range(m['replicas']):
        rows,used=r9.exam_data(m['seed']+i*1000003,m['groups'],m['old_groups'],m['recovery_groups'],used)
        if {k:digest([asdict(q) for q in v]) for k,v in rows.items()}!=m['datasets'][i]: raise ValueError('009 dataset mismatch')
    return used

@dataclass(frozen=True)
class Record:
    id:str
    revision:int
    key:tuple
    typed:tuple
    graph:tuple
    deleted:bool=False

class Journal:
    def __init__(self):self.records=[];self.latest={};self.keys={}
    def append(self,r):
        if len(r.key)!=D or any(x not in (-1,1) for x in r.key):raise ValueError('invalid key')
        old=self.latest.get(r.id)
        if r.revision!=(1 if old is None else old.revision+1) or (old is not None and r.key!=old.key):raise ValueError('invalid revision or key mutation')
        if r.key in self.keys and self.keys[r.key]!=r.id:raise ValueError('duplicate key')
        if r.deleted and (old is None or old.deleted or r.typed or r.graph):raise ValueError('invalid tombstone')
        if not r.deleted and (not r.typed or not r.graph):raise ValueError('empty payload')
        self.records.append(r);self.latest[r.id]=r;self.keys[r.key]=r.id
    def active(self):return [r for r in self.latest.values() if not r.deleted]
    def save(self,path):r9.jsonl(path,[asdict(r) for r in self.records])
    @classmethod
    def restore(cls,path):
        j=cls()
        with open(path,encoding='utf-8') as f:
            for line in f:
                x=json.loads(line);j.append(Record(x['id'],x['revision'],tuple(x['key']),tuple(map(tuple,x['typed'])),tuple(map(tuple,x['graph'])),x['deleted']))
        return j

class Index:
    def __init__(self,records):
        self.records=list(records)
        if len(self.records)<2:raise ValueError('index needs >=2 records')
        self.matrix=torch.tensor([r.key for r in self.records],dtype=torch.float32,device='cpu')
        self.exact={r.key:i for i,r in enumerate(self.records)}
    def rank(self,cues,batch=64):
        out=[]
        for i in range(0,len(cues),batch):
            x=torch.tensor(cues[i:i+batch],dtype=torch.float32,device='cpu');n=x.abs().sum(1,keepdim=True)
            if (n==0).any():raise ValueError('empty cue')
            s=x@self.matrix.T/n;v,idx=s.topk(2,dim=1)
            for a,b in zip(v.tolist(),idx.tolist()):out.append((b[0],a[0],a[0]-a[1]))
        return out
    def choose(self,cue,rank,threshold):
        i,s,m=rank;return self.records[i] if m>0 and s>=threshold[0] and m>=threshold[1] else None
    def exact_get(self,cue):
        i=self.exact.get(tuple(cue));return None if i is None else self.records[i]
    def hybrid(self,cue,rank,threshold):
        # Protocol: a complete identifier is authoritative, never fuzzy-matched.
        return self.exact_get(cue) if all(cue) else self.choose(cue,rank,threshold)

class KeyFactory:
    def __init__(self,seed):self.rng=random.Random(seed);self.families=[tuple(self.rng.choice((-1,1)) for _ in range(32)) for _ in range(8)];self.used=set()
    def key(self):
        while True:
            x=self.rng.choice(self.families)+tuple(self.rng.choice((-1,1)) for _ in range(D-32))
            if x not in self.used:self.used.add(x);return x

def cue(key,condition,seed):
    rng=random.Random(seed);n,flips=CONDITIONS[condition];keep=rng.sample(range(D),n);bad=set(rng.sample(keep,flips));out=[0]*D
    for i in keep:out[i]=key[i]*(-1 if i in bad else 1)
    return tuple(out)

def filler(rng):
    nodes=list(SYMBOLS);a=nodes[:];rng.shuffle(a);b=a[1:]+a[:1];c=a[2:]+a[:2]
    typed=tuple([('R',u,v) for u,v in zip(a,b)]+[('S',u,v) for u,v in zip(a,c)]);graph=tuple(zip(a,b));return typed,graph

def build(seed,rows,size):
    """All worlds carry contexts, never question answers. Only active keys indexed."""
    rng=random.Random(seed);kf=KeyFactory(seed+1);j=Journal();worlds={}
    for q in rows:
        if q.group not in worlds:worlds[q.group]=q
    if len(worlds)>size:raise ValueError('too few slots')
    for i,(gid,q) in enumerate(worlds.items()):
        k=kf.key();updated=i%4==0
        if updated:
            # Wrong/stale context from a separately generated filler, same stable identity.
            t,g=filler(rng);j.append(Record(gid,1,k,t,g))
        j.append(Record(gid,2 if updated else 1,k,q.typed,q.graph))
    for i in range(size-len(worlds)):
        t,g=filler(rng);j.append(Record(f'filler_{i}',1,kf.key(),t,g))
    deleted=[];unknown=[]
    for i in range(128):
        t,g=filler(rng);k=kf.key();rid=f'deleted_{i}';j.append(Record(rid,1,k,t,g));j.append(Record(rid,2,k,(),(),True));deleted.append(k);unknown.append(kf.key())
    return j,deleted,unknown

def requests(j,deleted,unknown,seed,known_ids):
    out=[]
    for condition in CONDITIONS:
        for i,rid in enumerate(known_ids):
            r=j.latest[rid];out.append(dict(kind='known',id=rid,revision=r.revision,condition=condition,cue=cue(r.key,condition,seed+i)))
        for kind,keys in [('deleted',deleted),('unknown',unknown)]:
            for i,k in enumerate(keys):out.append(dict(kind=kind,id=None,revision=None,condition=condition,cue=cue(k,condition,seed+i+10000*(1 if kind=='deleted' else 2))))
    return out

def correct(r,x):return r is not None and r.id==x['id'] and r.revision==x['revision'] and not r.deleted

def calibrate(index,req,ranks):
    """Separate Dev, one threshold per observed coverage, not noise or answer label at inference.
    Maximize correct known retrieval with zero wrong accepts in the calibration set.
    """
    out={};stats={}
    for n in sorted(set(v[0] for v in CONDITIONS.values())):
        pairs=[(x,r) for x,r in zip(req,ranks) if sum(v!=0 for v in x['cue'])==n]
        # Grid includes strict reject-all. Both score and runner-up margin required.
        best=None
        for si in range(0,21):
            for mi in range(0,21):
                th=(si/20,mi/40);good=bad=0
                for x,r in pairs:
                    y=index.choose(x['cue'],r,th)
                    if y is not None:
                        if correct(y,x):good+=1
                        else:bad+=1
                if bad:continue
                rank=(good,-sum(th),-th[0]);
                if best is None or rank>best[0]:best=(rank,th)
        th=best[1] if best else (2.,2.);out[n]=th;stats[n]=dict(correct_known=best[0][0] if best else 0,total=len(pairs),wrong_accepts=0)
    return out,stats

def eval_index(index,req,thresholds):
    t=time.perf_counter();ranks=index.rank([x['cue'] for x in req]);elapsed=time.perf_counter()-t
    detail=[];stats=defaultdict(lambda:dict(total=0,correct=0,wrong_accept=0,abstained=0,top1_correct=0))
    for x,r in zip(req,ranks):
        for policy in ('exact','nearest','calibrated','hybrid'):
            y=index.exact_get(x['cue']) if policy=='exact' else index.records[r[0]] if policy=='nearest' else index.hybrid(x['cue'],r,thresholds[sum(v!=0 for v in x['cue'])]) if policy=='hybrid' else index.choose(x['cue'],r,thresholds[sum(v!=0 for v in x['cue'])])
            ok=correct(y,x);wrong=y is not None and not ok;abst=y is None
            detail.append(dict(**x,policy=policy,retrieved=None if y is None else y.id,retrieved_revision=None if y is None else y.revision,score=r[1],margin=r[2],correct=ok,wrong_accept=wrong,abstained=abst))
            s=stats[policy+'/'+x['condition']+'/'+x['kind']];s['total']+=1;s['correct']+=ok;s['wrong_accept']+=wrong;s['abstained']+=abst;s['top1_correct']+=correct(index.records[r[0]],x)
    return dict(metrics=dict(stats),rank_seconds=elapsed,index_bytes=index.matrix.numel()*index.matrix.element_size()),detail

def public_from(q,r):
    # No answer fields. Retrieve only payload, and respect presentation order.
    t,g=r.typed,r.graph
    if q.order=='reverse':t,g=t[::-1],g[::-1]
    return r9.Input(q.group,t,g,q.start,q.operations,q.goal,q.family,q.size,q.order)

def pipeline(models,rows,j,index,detail,seed,d,bs):
    core,head,controller,verifier=(models[k] for k in r9.CHECKPOINTS);thresholds=r9.REF['thresholds'];vth=r9.REF['verifier_threshold']
    chosen={(x['condition'],x['id']):x for x in detail if x['kind']=='known' and x['policy']=='hybrid'};byid={r.id:r for r in index.records};output=[];stats={}
    for condition in ('oracle',*CONDITIONS):
        for mode in ('clean','single'):
            jobs=[];ix=[];retrieval=[];t=time.perf_counter();reset_mem(d)
            for i,q in enumerate(rows):
                if condition=='oracle':r=j.latest[q.group]
                else:
                    x=chosen[condition,q.group];r=byid.get(x['retrieved'])
                retrieval.append(r is not None and r.id==q.group and r.revision==j.latest[q.group].revision)
                if r is not None:ix.append(i);jobs.append(public_from(q,r))
            result={}
            if jobs:
                tr,_=r9.initial(core,jobs,mode,seed,d,bs);rr=r9.repair(core,verifier,jobs,tr,'top4',15,vth,d,bs);pred,steps,_,_=r9.route(core,head,controller,jobs,rr,'learned',15,thresholds['learned'],d,bs)
                for i,z,p,g in zip(ix,rr,pred,steps):result[i]=(z['trace'],p,z['repair_steps'],g)
            r9.sync(d);s=dict(total=len(rows),retrieval_correct=0,joint_correct=0,wrong=0,abstained=0,invalid_accepted=0,repair_steps=0,graph_steps=0)
            for i,q in enumerate(rows):
                trace,p,rs,gs=result.get(i,([],r9.r006.ABSTAIN,0,0));path=trace==[r9.IDX[v] for v in q.expected_trace];joint=retrieval[i] and path and p==q.distance;abst=p==r9.r006.ABSTAIN;wrong=not joint and not abst
                x=dict(condition=condition,mode=mode,group=q.group,order=q.order,start=q.start,operations=q.operations,goal=q.goal,expected_trace=q.expected_trace,expected_distance=q.distance,retrieval_correct=retrieval[i],trace=trace,prediction=p,joint_correct=joint,wrong=wrong,abstained=abst,invalid_accepted=not path and not abst,repair_steps=rs,graph_steps=gs);output.append(x)
                for k in s:
                    if k!='total':s[k]+=x[k]
            s.update(seconds=time.perf_counter()-t,memory=mem(d));stats[condition+'/'+mode]=s;print('PIPE',condition,mode,s,flush=True)
    return stats,output

def dev_rows(seed,size):
    # Independent key calibration, no core questions or graph labels needed.
    rng=random.Random(seed);kf=KeyFactory(seed+1);j=Journal();known=[]
    for i in range(size):
        rid=f'dev_{i}';t,g=filler(rng);j.append(Record(rid,1,kf.key(),t,g));
        if i<128:known.append(rid)
    deleted=[kf.key() for _ in range(128)];unknown=[kf.key() for _ in range(128)]
    return j,requests(j,deleted,unknown,seed+7,known)

def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--run',type=Path,default=Path('runs/NEXUS-010'));p.add_argument('--checkpoints',type=Path,default=Path('runs'));p.add_argument('--device',choices=('auto','cpu','cuda'),default='auto');p.add_argument('--small',action='store_true');p.add_argument('--audit-only',action='store_true');p.add_argument('--resume',action='store_true');p.add_argument('--seed',type=int,default=130201);p.add_argument('--replicas',type=int,default=2);p.add_argument('--groups',type=int,default=4);p.add_argument('--sizes',type=int,nargs='+',default=[128,1024,8192]);p.add_argument('--eval-batch',type=int,default=16);a=p.parse_args(argv)
    if min(a.replicas,a.groups,a.eval_batch)<1 or sorted(set(a.sizes))!=a.sizes or a.sizes[0]<max(8*a.groups,2):p.error('invalid sizes')
    d=device_for(a.device);setup(a.seed,d);models,hashes,c=r9.load_models(a,d)
    if a.audit_only:
        rows,_=r9.mixed_dataset(a.seed,1,set());j,_,_=build(a.seed,rows,16);q=rows[0];idx=Index(j.active());k=j.latest[q.group].key;assert idx.choose(k,idx.rank([k])[0],(.5,.01)).id==q.group
        pub=[public_from(q,j.latest[q.group])];tr,_=r9.initial(models['core'],pub,'clean',a.seed,d,1);rr=r9.repair(models['core'],models['verifier'],pub,tr,'top4',15,0,d,1);r9.route(models['core'],models['head'],models['controller'],pub,rr,'learned',15,(.5,.5),d,1);print('AUDIT PASS',asdict(c),flush=True);return
    ban=history();used=set(ban);exams=[]
    for i in range(a.replicas):rows,used=r9.mixed_dataset(a.seed+i*1000003,a.groups,used);exams.append(rows)
    cfg=dict(seed=a.seed,replicas=a.replicas,groups=a.groups,sizes=a.sizes,eval_batch=a.eval_batch,small=a.small,device=str(d),torch=str(torch.__version__),model=asdict(c),sources=sources(),checkpoints=hashes,historical_excluded=len(ban),datasets=[digest([asdict(q) for q in rows]) for rows in exams],conditions=CONDITIONS,pilot_seed=130101,primary_policy='hybrid');cfg=json.loads(json.dumps(cfg));root=a.run
    if a.resume:
        if json.loads((root/'manifest.json').read_text())!=cfg:raise ValueError('resume configuration differs')
    else:root.mkdir(parents=True,exist_ok=False);write_json(root/'manifest.json',cfg)
    # Calibrate once per capacity; no exam information used.
    calibrated={};dev={}
    for size in a.sizes:
        j,req=dev_rows(a.seed+7000000,size);idx=Index(j.active());calibrated[size],dev[size]=calibrate(idx,req,idx.rank([x['cue'] for x in req]));print('CALIBRATED',size,calibrated[size],flush=True)
    summaries=[]
    for i,rows in enumerate(exams):
        folder=root/f'exam_{i}';folder.mkdir(exist_ok=True);sp=folder/'summary.json';dp=folder/'predictions.jsonl';mp=folder/'journal.jsonl'
        if sp.exists() and dp.exists() and mp.exists():
            s=json.loads(sp.read_text())
            if file_hash(dp)!=s['predictions_sha256'] or file_hash(mp)!=s['journal_sha256']:raise ValueError('resume file hash mismatch')
            summaries.append(s);continue
        seed=a.seed+i*1000003;j,deleted,unknown=build(seed+300,rows,max(a.sizes));j.save(mp);j=Journal.restore(mp);known=list(dict.fromkeys(q.group for q in rows));req=requests(j,deleted,unknown,seed+500,known);stats={};detail=[]
        for size in a.sizes:
            idx=Index(j.active()[:size]);s,rs=eval_index(idx,req,calibrated[size]);stats[size]=s;detail.extend(dict(capacity=size,**x) for x in rs);print('MEMORY',i,size,s['rank_seconds'],flush=True)
        pipe,pred=pipeline(models,rows,j,idx,rs,seed,d,a.eval_batch);detail.extend(dict(capacity=max(a.sizes),policy='pipeline',**x) for x in pred);r9.jsonl(dp,detail)
        s=dict(memory=stats,pipeline=pipe,active=len(j.active()),journal_records=len(j.records),updated=sum(r.revision>1 for r in j.active()),deleted=len(deleted),unknown=len(unknown),predictions_sha256=file_hash(dp),journal_sha256=file_hash(mp),predictions=len(detail));write_json(sp,s);summaries.append(s)
    for k,sha in hashes.items():
        if file_hash(a.checkpoints/r9.CHECKPOINTS[k])!=sha:raise RuntimeError('checkpoint changed '+k)
    # Fixed acceptance criteria; no selection on exam.
    verdicts=[]
    for s in summaries:
        metrics=s['memory'][str(max(a.sizes))] if str(max(a.sizes)) in s['memory'] else s['memory'][max(a.sizes)];m=metrics['metrics'];p=s['pipeline']
        checks=dict(clean_exact_all=m['exact/clean/known']['correct']==m['exact/clean/known']['total'],clean_hybrid_all=m['hybrid/clean/known']['correct']==m['hybrid/clean/known']['total'],noisy_recall_95=m['hybrid/noisy/known']['correct']>=.95*m['hybrid/noisy/known']['total'],zero_false_accepts=all(v['wrong_accept']==0 for k,v in m.items() if k.startswith('hybrid/')),clean_pipeline_95=all(p['clean/'+mode]['joint_correct']>=.95*p['clean/'+mode]['total'] for mode in ('clean','single')),noisy_pipeline_90=all(p['noisy/'+mode]['joint_correct']>=.90*p['noisy/'+mode]['total'] for mode in ('clean','single')))
        verdicts.append(dict(checks=checks,pass_all=all(checks.values())))
    write_json(root/'summary.json',dict(exams=summaries,calibration=calibrated,dev=dev,verdicts=verdicts,note='Synthetic bipolar episode keys, masked dot-product attention, explicit versioning. No semantic retrieval, no neural parameter updates. Hybrid exact complete keys; masked attention for incomplete cues. Pilot seed 130101 informed hybrid; final default 130201. Unknown/deleted rejection for partial cues is empirical, not guaranteed. --small uses random weights.'))
    report=root.parent/f'{root.name}_report_{time.strftime("%Y%m%d_%H%M%S")}_{time.time_ns()%1000000000:09d}.zip'
    with zipfile.ZipFile(report,'x',zipfile.ZIP_DEFLATED) as z:
        for f in sorted(root.rglob('*.json*')):z.write(f,f.relative_to(root))
        for k in sources():z.write(ROOT/k,'source/'+k)
    print('REPORT',report,flush=True)
if __name__=='__main__':main()
