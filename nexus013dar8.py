"""Read-only neural cartography on actual TRIL checkpoints and recorded R4 graphs.
Historical retrospective, not a fresh exam. Discovery/confirmation split is fixed
before scoring. No optimizer, weight updates, promotion, or checkpoint writes.
"""
import argparse, collections, contextlib, hashlib, io, json, math, random, time, zipfile
from pathlib import Path
import torch
from torch.nn import functional as F
import nexus013dalir2 as m
from nexus.checkpoint import write_json, file_hash
ROOT=Path(__file__).resolve().parent
LAYERS=('project','context_ff','context','head','verifier_1','verifier_2')
SEED=138001


def require(ok,msg):
    if not ok: raise ValueError(msg)


def checked(z,n):
    b=z.read(n);s=json.loads(z.read('summary.json'))
    require(hashlib.sha256(b).hexdigest()==s['output_hashes'].get(n),'checksum mismatch '+n)
    return b


def state(z,n,key):return torch.load(io.BytesIO(checked(z,n)),map_location='cpu',weights_only=True)[key]


def encode_model(s,d):
    e=m.r1.ConceptEncoder(True);e.load_state_dict(s);return e.to(d).eval()


def verify_model(s,d):
    v=m.r4.PrefixVerifier();v.load_state_dict(s);return v.to(d).eval()


def modules(e,v):
    return {'project':(e.project[1],False),'context_ff':(e.context.linear2,True),'context':(e.context,False),'head':(e.head[2],False),'verifier_1':(v.net[1],False),'verifier_2':(v.net[3],False)}


def capture_summary(a,mask,layer):
    if layer in ('project','context_ff','context'):
        require(a.ndim==3 and a.shape[:2]==mask.shape,'token activation shape mismatch')
        return (a*mask[...,None]).sum(1)/mask.sum(1,keepdim=True).clamp_min(1)
    if layer.startswith('verifier'):
        # preserve class-specific activation, never average competing classes away
        return a[:,-1].flatten(1)
    return a


def patch_channels(a,donor,ids):
    require(a.shape==donor.shape,'incompatible activation donor shape')
    b=a.clone();b[...,ids]=donor.to(a.device,dtype=a.dtype)[...,ids];return b


@contextlib.contextmanager
def instrument(e,v,callback):
    hooks=[];old=torch.backends.mha.get_fastpath_enabled();torch.backends.mha.set_fastpath_enabled(False)
    try:
        for name,(mod,pre) in modules(e,v).items():
            if pre:
                def f(module,args,n=name):return (callback(n,args[0]),*args[1:])
                hooks.append(mod.register_forward_pre_hook(f))
            else:
                def f(module,args,out,n=name):return callback(n,out)
                hooks.append(mod.register_forward_hook(f))
        yield
    finally:
        for h in hooks:h.remove()
        torch.backends.mha.set_fastpath_enabled(old)


def corrupt_prior(p,shifts):
    # No class label enters this perturbation. Always swap argmax with another class.
    a=p.argmax(-1);b=(a+shifts.to(a.device))%p.shape[-1];q=p.clone();i=torch.arange(len(p),device=p.device);q[i,a]=p[i,b];q[i,b]=p[i,a];return q


@torch.no_grad()
def forward(e,v,pack,d,*,shifts=None,edits=None,donors=None,capture=False,batch=64):
    t,x=pack;e.eval();v.eval();pred=[];prior=[];logs=[];acts={k:[] for k in LAYERS};summ={k:[] for k in LAYERS};edits=edits or {};i=0;mask=None
    def callback(n,a):
        if n in edits:
            op,ids=edits[n]
            if op=='zero':a=a.clone();a[...,ids]=0
            elif op=='patch':a=patch_channels(a,donors[n][i//batch],ids)
            else:raise ValueError('unknown intervention')
        if capture:
            acts[n].append(a.detach().cpu().clone());summ[n].append(capture_summary(a,mask,n).detach().cpu())
        return a
    with instrument(e,v,callback):
        for i in range(0,len(x),batch):
            tt=tuple(q[i:i+batch] for q in t);n=int(tt[0].ne(0).sum(1).max());mask=tt[0][:,:n].ne(0);p=e(*tt[:3]).softmax(-1)
            if shifts is not None:p=corrupt_prior(p,shifts[i:i+batch])
            xx=x[i:i+batch].to(d);l=v(m.r5.fuse(xx,p[:,None,:].expand(-1,xx.shape[1],-1)))[:,-1];prior+=p.argmax(-1).cpu().tolist();pred+=l.argmax(-1).cpu().tolist();logs.append(l.cpu())
    if capture:require(all(len(a)==math.ceil(len(x)/batch) for a in acts.values()),'missing hook execution')
    return dict(pred=pred,prior=prior,logits=torch.cat(logs),acts=acts if capture else {},summ={k:torch.cat(a) for k,a in summ.items()} if capture else {})


def delta(y,p,q):
    require(len(y)==len(p)==len(q),'metric length mismatch');a=m.delta(y,p,q);g,l=a['gained'],a['lost'];n=g+l
    # exact two-sided paired sign/McNemar test, descriptive; family correction in report
    prob=min(1.,2*sum(math.comb(n,k) for k in range(min(g,l)+1))/2**n) if n else 1.
    return dict(**a,net=g-l,p_exact=prob)


def effective_rank(x):
    z=x.double()-x.double().mean(0);s=torch.linalg.svdvals(z).square();total=float(s.sum())
    if total<=1e-14:return 0.
    p=s/s.sum();return float(torch.exp(-(p*p.clamp_min(1e-30).log()).sum()))


def cka(a,b):
    a=a.double()-a.double().mean(0);b=b.double()-b.double().mean(0);aa=a.T@a;bb=b.T@b;den=float(aa.norm()*bb.norm());return float((a.T@b).square().sum()/den) if den>1e-14 else None


def summarize_channels(z,name):
    # for verifier, retain class dimensions for drift; channel rank averages absolute class-wise effects
    return z.reshape(len(z),m.K,-1) if name.startswith('verifier') else z[:,None,:]


def channel_rank(a,b,mask,name,k):
    if int(mask.sum())<3:return []
    diff=summarize_channels(a-b,name)[mask];std=summarize_channels(b,name).std(0,unbiased=False).clamp_min(1e-4);score=(diff.abs().mean(0)/std).mean(0)
    return score.topk(min(k,len(score))).indices.tolist()


def error_scores(a,y,p,name):
    # Condition on true class to limit class frequency confounds; discovery only.
    z=summarize_channels(a,name);scores=[]
    for c in sorted(set(y)):
        good=[i for i,(l,q) in enumerate(zip(y,p)) if l==c and q==c];bad=[i for i,(l,q) in enumerate(zip(y,p)) if l==c and q!=c]
        if len(good)<2 or len(bad)<2:continue
        diff=(z[bad].mean(0)-z[good].mean(0)).abs()/z[good+bad].std(0,unbiased=False).clamp_min(1e-4);scores.append(diff.mean(0))
    return torch.stack(scores).mean(0) if scores else None


def error_rank(a,y,p,name,k):
    score=error_scores(a,y,p,name)
    return [] if score is None else score.topk(min(k,len(score))).indices.tolist()


def communities(a,y,p,name,maxsize=8,threshold=.75):
    # Co-activation graph in the native channel basis, using class-centered
    # residuals. Verifier keeps each class-specific activation as a view.
    # Greedy complete-link groups; negative correlation is recorded but not
    # treated as co-activation. Groups are hypotheses, not causal circuits.
    z=summarize_channels(a,name).double();r=z.clone()
    for c in sorted(set(y)):
        ix=[i for i,t in enumerate(y) if t==c];r[ix]-=r[ix].mean(0)
    zz=r.flatten(0,1);zz=zz-zz.mean(0);norm=zz.norm(dim=0);u=zz/norm.clamp_min(1e-12);corr=(u.T@u).clamp(-1,1);w=z.shape[-1];groups=[[i] for i in range(w)]
    # Sort positive edges; complete-link merge only if every cross edge meets threshold.
    edges=sorted([(float(corr[i,j]),i,j) for i in range(w) for j in range(i+1,w) if corr[i,j]>=threshold],reverse=True);owner=list(range(w))
    for _,i,j in edges:
        x,b=owner[i],owner[j]
        if x==b or len(groups[x])+len(groups[b])>maxsize:continue
        if min(float(corr[c,d]) for c in groups[x] for d in groups[b])<threshold:continue
        for k in groups[b]:owner[k]=x
        groups[x]+=groups[b];groups[b]=[]
    groups=[sorted(g) for g in groups if g];scores=error_scores(a,y,p,name);details=[]
    for g in groups:
        vals=[float(corr[i,j]) for i in g for j in g if i<j];details.append(dict(channels=g,mean_correlation=sum(vals)/len(vals) if vals else None,error_association=float(scores[g].mean()) if scores is not None else None))
    selected=max((q for q in details if len(q['channels'])>=2 and q['error_association'] is not None),key=lambda q:q['error_association'],default=None)
    return dict(threshold=threshold,groups=details,selected=selected,profiles=[dict(channel=i,mean=float(z[...,i].mean()),std=float(z[...,i].std(unbiased=False)),near_zero_fraction=float((z[...,i].abs()<1e-4).double().mean()),class_centered_error_association=float(scores[i]) if scores is not None else None) for i in range(w)])


def centroid(a,b,ya,yb):
    cs=sorted(set(ya));c=torch.stack([a[[i for i,y in enumerate(ya) if y==k]].mean(0) for k in cs]);p=[cs[i] for i in torch.cdist(b.float(),c.float()).argmin(1).tolist()];return dict(n=len(yb),correct=sum(a==b for a,b in zip(yb,p)))


def probe(e,v,pack,d,baseline,ids,name,op,seed,controls,donor=None,shifts=None):
    if not ids:return dict(status='insufficient discovery contrast')
    y=pack[0][-1].tolist();width=baseline['acts'][name][0].shape[-1];rng=random.Random(seed)
    def run(ii):
        q=forward(e,v,pack,d,shifts=shifts,edits={name:(op,ii)},donors=donor)['pred'];return dict(channels=ii,**delta(y,baseline['pred'],q),predictions=q)
    selected=run(ids);random_results=[];seen={tuple(sorted(ids))}
    for _ in range(controls):
        for _attempt in range(100):
            q=rng.sample(range(width),len(ids));key=tuple(sorted(q))
            if key not in seen:seen.add(key);break
        else:break
        random_results.append(run(q))
    full=run(list(range(width))) if op=='patch' else None
    nets=[q['net'] for q in random_results];return dict(status='measured',selected=selected,controls=random_results,random_mean=sum(nets)/len(nets) if nets else None,random_max=max(nets) if nets else None,full_patch=full)


def pack_records(rows,records,memory,d):
    require(len(rows)==len(records),'record count mismatch');xx=[]
    for r,rec in zip(rows,records):
        require(rec['text']==r['gloss'],'text mismatch')
        for h in rec['heads']:
            for b in h['modes'].values():b['pred']={int(k):p for k,p in b['pred'].items()}
        xx.append([m.r4.evidence(dict(rec,heads=rec['heads'][:b])) for b in m.r4.BUDGETS])
    return m.r1.tensorize(rows,d,memory),torch.tensor(xx,dtype=torch.float32)


def partition(rows,pack,seed,role=False):
    parts=m.split_groups(rows,seed,group=role);index={r['id']:i for i,r in enumerate(rows)};require(len(index)==len(rows),'duplicate ids');out=[]
    for rr in parts:
        i=torch.tensor([index[r['id']] for r in rr]);out.append((m.subset(pack[0],i.to(pack[0][0].device)),pack[1][i]))
    return parts,out


def pair_score(rows,p):
    g=collections.defaultdict(list)
    for r,q in zip(rows,p):g[r['group']].append(r['label']==q)
    return dict(groups=len(g),both_correct=sum(all(v) and len(v)==2 for v in g.values()))


def cartography(e,v,other,ov,parts,packs,d,seed,k,controls):
    dis,con=packs;yd,yc=[q[0][-1].tolist() for q in packs];ad,ac=[forward(e,v,q,d,capture=True) for q in packs];bd,bc=[forward(other,ov,q,d,capture=True) for q in packs];sh=[torch.tensor([random.Random(seed+1000*j+i).randrange(1,m.K) for i in range(len(y))]) for j,y in enumerate((yd,yc))];cd,cc=[forward(e,v,q,d,shifts=s,capture=True) for q,s in zip(packs,sh)];result={};masks=torch.tensor([a!=y and b==y for a,b,y in zip(ad['pred'],bd['pred'],yd)]);forced=torch.tensor([a==y and b!=y for a,b,y in zip(ad['pred'],cd['pred'],yd)])
    for j,name in enumerate(LAYERS):
        z=ad['summ'][name];w=ac['summ'][name];ids=error_rank(z,yd,ad['pred'],name,k);q=dict(width=ad['acts'][name][0].shape[-1],effective_rank_discovery=effective_rank(z),effective_rank_confirmation=effective_rank(w),centroid_probe=centroid(z,w,yd,yc),cka_r1_r2=cka(w,bc['summ'][name]),ablation=probe(e,v,con,d,ac,ids,name,'zero',seed+j,controls))
        # R1 and R2 have identical architecture, but coordinates can drift; patch is a causal intervention, not semantic alignment proof.
        ids=channel_rank(bd['summ'][name],z,masks,name,k);q['checkpoint_patch']=probe(e,v,con,d,ac,ids,name,'patch',seed+30+j,controls,bc['acts'])
        q['communities']=communities(z,yd,ad['pred'],name,maxsize=k)
        selected=q['communities']['selected'];q['community_ablation']=probe(e,v,con,d,ac,selected['channels'] if selected else [],name,'zero',seed+90+j,controls)
        if name.startswith('verifier'):
            ids=channel_rank(z,cd['summ'][name],forced,name,k);q['corruption_patch']=probe(e,v,con,d,cc,ids,name,'patch',seed+60+j,controls,ac['acts'],sh[1]);
            if q['corruption_patch']['status']=='measured':require(q['corruption_patch']['full_patch']['predictions']==ac['pred'],'corruption full-patch positive control failed '+name)
        result[name]=q;print('MAP',name,'rank',round(q['effective_rank_confirmation'],2),'ablation',q['ablation'].get('selected',{}).get('net'),flush=True)
    tests=[q for z in result.values() for k0,q in z.items() if k0 in ('ablation','checkpoint_patch','corruption_patch','community_ablation') and q.get('status')=='measured'];n=len(tests)
    for q in tests:q['bonferroni_p']=min(1.,q['selected']['p_exact']*n);q['positive_signal']=q['selected']['net']>0 and q['random_max'] is not None and q['selected']['net']>q['random_max'] and q['bonferroni_p']<.05
    return dict(discovery_n=len(yd),confirmation_n=len(yc),discovery_ids=[r['id'] for r in parts[0]],confirmation_ids=[r['id'] for r in parts[1]],discovery_donor_helpful=int(masks.sum()),discovery_corruption_harmful=int(forced.sum()),baseline_confirmation=delta(yc,ac['pred'],ac['pred']),donor_confirmation=delta(yc,ac['pred'],bc['pred']),corrupted_confirmation=delta(yc,ac['pred'],cc['pred']),layers=result,selected_tests=n,positive_signals=sum(q['positive_signal'] for q in tests),predictions=dict(ids=[r['id'] for r in parts[1]],labels=yc,reference=ac['pred'],donor=bc['pred'],corrupted=cc['pred']))


def gradient_map(e,v,pack,foundation,rolepack,d,seed,batches=4):
    # Read-only gradients, never call optimizer.step. Label supervision diagnostic only.
    rng=random.Random(seed);pars=list(e.named_parameters())+[("verifier."+n,p) for n,p in v.named_parameters()];weights=[p for _,p in pars];group=collections.defaultdict(list)
    for j,(n,p) in enumerate(pars):group[n.split('.')[0]].append(j)
    out=collections.defaultdict(list);role_out=collections.defaultdict(list);e.eval();v.eval();t,x=pack
    old=torch.backends.mha.get_fastpath_enabled();torch.backends.mha.set_fastpath_enabled(False)
    try:
        for _ in range(batches):
            ix=torch.tensor(rng.sample(range(len(x)),min(32,len(x))));a=m.subset(t,ix.to(d));raw,l=m.logits(e,v,a,x[ix].to(d));loss=F.cross_entropy(l[:,-1],a[-1]);g=torch.autograd.grad(loss,weights,allow_unused=True)
            ix=torch.tensor(rng.sample(range(len(foundation[-1])),min(32,len(foundation[-1]))),device=d);a=m.subset(foundation,ix);loss=F.cross_entropy(e(*a[:3]),a[-1]);h=torch.autograd.grad(loss,weights,allow_unused=True)
            rt,rx=rolepack;ix=torch.tensor(rng.sample(range(len(rx)),min(32,len(rx))));a=m.subset(rt,ix.to(d));_,l=m.logits(e,v,a,rx[ix].to(d));role_grad=torch.autograd.grad(F.cross_entropy(l[:,-1],a[-1]),weights,allow_unused=True)
            for k,idx in group.items():
                aa=torch.cat([(g[j] if g[j] is not None else torch.zeros_like(weights[j])).flatten() for j in idx]);
                for target,gg in ((out,h),(role_out,role_grad)):
                    bb=torch.cat([(gg[j] if gg[j] is not None else torch.zeros_like(weights[j])).flatten() for j in idx]);den=float(aa.norm()*bb.norm());target[k].append(dict(cosine=float(torch.dot(aa,bb)/den) if den>1e-15 else None,new_norm=float(aa.norm()),old_norm=float(bb.norm())))
    finally:torch.backends.mha.set_fastpath_enabled(old)
    return {name:{k:dict(batches=v,conflicts=sum(q['cosine'] is not None and q['cosine']<0 for q in v),valid=sum(q['cosine'] is not None for q in v)) for k,v in results.items()} for name,results in (('natural_vs_foundation',out),('natural_vs_roles',role_out))}


def model_digest(e,v):
    h=hashlib.sha256()
    for model in (e,v):
        for k,t in model.state_dict().items():h.update(k.encode());h.update(t.detach().cpu().contiguous().numpy().tobytes())
    return h.hexdigest()


def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--reports',type=Path,default=Path('.'));p.add_argument('--r1-report',type=Path);p.add_argument('--r2-report',type=Path);p.add_argument('--r4-report',type=Path);p.add_argument('--ali-report',type=Path);p.add_argument('--run',type=Path,default=Path('runs/NEXUS-013DAR8'));p.add_argument('--device',choices=('cpu','cuda','auto'),default='cpu');p.add_argument('--seed',type=int,default=SEED);p.add_argument('--channels',type=int,default=8);p.add_argument('--controls',type=int,default=8);p.add_argument('--audit-only',action='store_true');a=p.parse_args(argv);require(1<=a.channels<=16 and 2<=a.controls<=24,'bounded intervention budget');d=m.device_for(a.device);m.setup(a.seed,d,threads=2);start=time.perf_counter()
    if a.audit_only:
        e=m.r1.ConceptEncoder(True).to(d);v=m.r4.PrefixVerifier().to(d);t=m.r1.tensorize([dict(gloss='dog near chair',label=0),dict(gloss='chair beside dog',label=1)],d,{});pack=(t,torch.zeros(2,3,m.K,m.r4.FEATURES));h=model_digest(e,v);b=forward(e,v,pack,d,capture=True);q=forward(e,v,pack,d,shifts=torch.ones(2,dtype=torch.long),edits={'verifier_2':('patch',list(range(32)))},donors=b['acts']);require(torch.allclose(b['logits'],q['logits'],atol=1e-6),'full patch parity');require(h==model_digest(e,v),'mutated weights');print('NEXUS-013DAR8 read-only activation audit PASS');return
    def resolve(q,pattern):
        if q:return q.resolve()
        paths=sorted(a.reports.glob(pattern));require(len(paths)==1,'need exactly one '+pattern+' in --reports, or explicit report path');return paths[0].resolve()
    r1p=resolve(a.r1_report,'NEXUS-013DAR1_report_*.zip');r2p=resolve(a.r2_report,'NEXUS-013DAR2_report_*.zip');r4p=resolve(a.r4_report,'NEXUS-013DAR4_report_*.zip');paths=[r1p,r2p,r4p];
    if a.ali_report:paths.append(a.ali_report.resolve())
    else:
        rr=sorted(a.reports.glob('NEXUS-013DALIR2_report_*.zip'))
        if len(rr)==1:paths.append(rr[0].resolve())
    hashes={str(q):file_hash(q) for q in paths};a.run.mkdir(parents=True,exist_ok=False)
    with zipfile.ZipFile(r1p) as z:base=encode_model(state(z,'progressive_hier/composition.pt','state'),d);f=json.loads(checked(z,'curriculum.json'))
    with zipfile.ZipFile(r2p) as z:e=encode_model(state(z,'direct_candidate.pt','state'),d);memory=json.loads(checked(z,'anchor_labels.json'))['words']
    with zipfile.ZipFile(r4p) as z:
        v=verify_model(state(z,'investigation_verifier.pt','model'),d);data=json.loads(checked(z,'curriculum.json'));natural=json.loads(checked(z,'normal_predictions.json'));roles=json.loads(checked(z,'role_predictions.json'))
    before=model_digest(e,v);before_base=model_digest(base,v);results={};drift={};packs={}
    for name,q,rows in [('natural',natural,data['exam']),('roles',roles,[dict(id=i,gloss=r['text'],label=y,group=f'pair:{j//2}') for j,(i,r,y) in enumerate(zip(roles['ids'],roles['fixed_records'],roles['labels']))])]:
        require(q['ids']==[r['id'] for r in rows] and q['labels']==[r['label'] for r in rows],'identity mismatch')
        if name=='roles':require(all(rows[i]['label']!=rows[i+1]['label'] and sorted(m.r1.tokenize(rows[i]['gloss']))==sorted(m.r1.tokenize(rows[i+1]['gloss'])) for i in range(0,len(rows),2)),'not same-token role pairs')
        pack=pack_records(rows,q['fixed_records'],memory,d);actual=forward(e,v,pack,d)['pred'];expected=[r['fixed16'] for r in q['outputs']];require(actual==expected,'recorded R4 fixed16 prediction mismatch '+name);print('PARITY',name,len(rows),flush=True);part,ps=partition(rows,pack,a.seed+(name=='roles'),name=='roles');packs[name]=(part,ps);results[name]=cartography(e,v,base,v,part,ps,d,a.seed,k=a.channels,controls=a.controls);results[name]['parity']=len(rows)
        if name=='roles':results[name]['role_pairs']=pair_score(part[1],results[name]['predictions']['reference'])
        del pack
    old=m.r1.tensorize([r for l in m.r1.LEVELS[:3] for r in f[l]['train']],d,{});grad=gradient_map(e,v,packs['natural'][1][0],old,packs['roles'][1][0],d,a.seed+9);write_json(a.run/'gradient_map.json',grad)
    # Compare actual post-education checkpoints on exactly the same R4 confirmation input.
    if len(paths)==4:
        ps=packs['natural'][1][1];yy=ps[0][-1].tolist();ref=forward(e,v,ps,d,capture=True)
        with zipfile.ZipFile(paths[3]) as z:
            for arm in ('static','combined','investigator'):
                payload=torch.load(io.BytesIO(checked(z,arm+'.pt')),weights_only=True,map_location='cpu');ce=encode_model(payload['encoder'],d);cv=verify_model(payload['verifier'],d);digest=model_digest(ce,cv);q=forward(ce,cv,ps,d,capture=True);require(digest==model_digest(ce,cv),'candidate weights changed');drift[arm]=dict(selected_step=payload.get('selected_step'),commit=payload.get('commit'),delta=delta(yy,ref['pred'],q['pred']),layers={n:dict(cka=cka(ref['summ'][n],q['summ'][n]),effective_rank=effective_rank(q['summ'][n])) for n in LAYERS});del ce,cv,q
    write_json(a.run/'cartography.json',results);write_json(a.run/'checkpoint_drift.json',drift)
    unchanged=before==model_digest(e,v) and before_base==model_digest(base,v) and hashes=={str(q):file_hash(q) for q in paths};require(unchanged,'read-only invariant violated');files=['nexus013dar8.py','tests/test_nexus013dar8.py','NEXUS-013DAR8.md','nexus013dalir2.py','nexus013dar5.py','nexus013dar4.py','nexus013dar3.py','nexus013dar1.py'];summary=dict(scope='historical R4 retrospective; recorded neural graph evidence, no live HLR inference or fresh exam; no training',read_only=unchanged,source_reports=hashes,source_hashes={n:file_hash(ROOT/n) for n in files},seed=a.seed,channels=a.channels,random_controls=a.controls,parity={k:q['parity'] for k,q in results.items()},positive_signals={k:q['positive_signals'] for k,q in results.items()},seconds=time.perf_counter()-start,peak_reserved_mib=torch.cuda.max_memory_reserved(d)/2**20 if d.type=='cuda' else None,promotion_authorized=False,output_hashes={p.name:file_hash(p) for p in a.run.iterdir() if p.is_file()});write_json(a.run/'summary.json',summary);report=a.run.parent/f'{a.run.name}_report_{time.time_ns()}.zip'
    with zipfile.ZipFile(report,'x',zipfile.ZIP_DEFLATED) as z:
        for q in sorted(a.run.iterdir()):z.write(q,q.name)
        for n in files:z.write(ROOT/n,'source/'+n)
    print('READ_ONLY',unchanged,'SIGNALS',summary['positive_signals'],'REPORT',report,flush=True)
if __name__=='__main__':main()
