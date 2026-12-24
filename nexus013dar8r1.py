"""Controlled gradient homeostasis on the actual TRIL semantic stack.
Reuses ALI-R2 curriculum, training-only sampling, R1/R2/R4 and HLR/Frontier.
Historical benchmark replication, not a fresh language exam. No promotion.
"""
import argparse, collections, copy, json, math, random, time, zipfile
from pathlib import Path
import torch
from torch.nn import functional as F
import nexus013dalir2 as m
import nexus013dar8 as cart
from nexus.checkpoint import file_hash, load, save, write_json
ROOT=Path(__file__).resolve().parent
ARMS=('static','global_replay','balance','projection','homeostasis')
SEED=m.SEED


def projection(g,old,role):
    """Project descent gradient onto two retention halfspaces (local linear model).
    Normalize normals; enumerate active constraints. Zero is a feasible fallback.
    No guarantee after AdamW or a finite step.
    """
    normals=[h/h.norm() for h in (old,role) if float(h.norm())>1e-8]
    if not normals:return g
    tol=1e-6*max(float(g.norm()),1e-8)
    def feasible(q):return all(float(torch.dot(q,n))>=-tol for n in normals)
    if feasible(g):return g
    candidates=[torch.zeros_like(g)]
    for n in normals:
        q=g-torch.dot(g,n)*n
        if feasible(q):candidates.append(q)
    if len(normals)==2:
        a,b=normals;rho=torch.dot(a,b).clamp(-1,1);det=1-rho.square()
        if float(det)>1e-6:
            x,y=torch.dot(g,a),torch.dot(g,b);q=g-((x-rho*y)/det)*a-((y-rho*x)/det)*b
            if feasible(q):candidates.append(q)
    return min(candidates,key=lambda q:float((q-g).square().sum()))


def scale_for(new,old,cap=16.,target=.25,floor=1e-6):
    # Never amplify numerical noise, never suppress an existing retention gradient.
    if old<floor or new<floor:return 1.
    return max(1.,min(cap,target*new/old))


def combine(arm,g,h,r,cap=16.,target=.25):
    if arm not in ARMS:raise ValueError(arm)
    ns=[float(v.norm()) for v in (g,h,r)]
    a,b=(4.,4.) if arm=='global_replay' else (1.,1.)
    if arm in ('balance','homeostasis'):a,b=scale_for(ns[0],ns[1],cap,target),scale_for(ns[0],ns[2],cap,target)
    q=g+a*h+b*r
    if arm in ('projection','homeostasis'):q=projection(q,h,r)
    return q,dict(new_norm=ns[0],old_norm=ns[1],role_norm=ns[2],old_scale=a,role_scale=b,combined_norm=float(q.norm()))


def cos(a,b):
    den=float(a.norm()*b.norm());return float(torch.dot(a,b))/den if den>1e-15 else None


def aggregate(rows):
    out={}
    for key in rows[0]:
        a=[r[key] for r in rows if r[key] is not None]
        if a:out[key]={'mean':sum(a)/len(a),'min':min(a),'max':max(a),'n':len(a),'negative':sum(x<0 for x in a)}
    return out


class Education(m.Education):
    def __init__(self,*args,cap=16.,target=.25,**kw):
        super().__init__(*args,**kw);self.cap=cap;self.target=target
        names=[n for n,_ in self.e.named_parameters()]+['verifier.'+n for n,_ in self.v.named_parameters()];self.groups=collections.defaultdict(list)
        for i,n in enumerate(names):self.groups[n.split('.')[0]].append(i)
    def update_arm(self,arm,steps):
        d=self.d;B=self.batch;rows=collections.defaultdict(list);losses=[];classes=sorted(self.by)
        for _ in range(steps):
            self.e.train();self.v.train();i=torch.tensor([self.rng.choice(self.by[self.rng.choice(classes)]) for j in range(B)],device=d);t,x=self.train;a=m.subset(t,i);xx=x[i.cpu()].to(d);raw,l=m.logits(self.e,self.v,a,xx);y=a[-1];new=F.cross_entropy(l.flatten(0,1),y.repeat_interleave(l.shape[1]))+.5*F.cross_entropy(raw,y)
            p=raw.softmax(-1).roll(1,-1);q=self.v(m.r5.fuse(xx,p[:,None,:].expand(-1,l.shape[1],-1)));new=new+.25*F.cross_entropy(q.flatten(0,1),y.repeat_interleave(l.shape[1]))
            j=m.bidx(len(self.old[-1]),self.rng,max(64,4*B),d)[:B];a=m.subset(self.old,j);z=self.e(*a[:3]);old=F.cross_entropy(z,a[-1])+.25*F.kl_div(z.log_softmax(-1),self.teacher[j].softmax(-1),reduction='batchmean')
            t,x=self.roles;j=m.bidx(len(t[-1]),self.rng,max(4,B//2),d);a=m.subset(t,j);_,l=m.logits(self.e,self.v,a,x[j.cpu()].to(d));role=F.cross_entropy(l.flatten(0,1),a[-1].repeat_interleave(l.shape[1]))
            grad=[]
            for loss in (new,old,role):
                gg=torch.autograd.grad(loss,self.pars,allow_unused=True);grad.append([torch.zeros_like(p) if g is None else g for p,g in zip(self.pars,gg)])
            self.opt.zero_grad(set_to_none=True);before=[p.detach().clone() for p in self.pars];details={}
            for name,ids in self.groups.items():
                g,h,r=[m.ali.flat([gg[i] for i in ids]) for gg in grad];q,st=combine(arm,g,h,r,self.cap,self.target);off=0
                for i in ids:
                    p=self.pars[i];p.grad=q[off:off+p.numel()].reshape_as(p).clone();off+=p.numel()
                details[name]=(g,h,r,st,cos(g,h),cos(g,r),cos(q,h),cos(q,r))
            clip=float(torch.nn.utils.clip_grad_norm_(self.pars,1.,error_if_nonfinite=True));self.opt.step()
            for name,ids in self.groups.items():
                g,h,r,st,c1,c2,c3,c4=details[name];update=m.ali.flat([before[i]-self.pars[i].detach() for i in ids]);rows[name].append(dict(**st,new_old_cos=c1,new_role_cos=c2,proposed_old_cos=c3,proposed_role_cos=c4,actual_old_cos=cos(update,h),actual_role_cos=cos(update,r),actual_new_cos=cos(update,g),actual_update_norm=float(update.norm()),preclip_global_norm=clip))
            losses.append([float(a.detach()) for a in (new,old,role)])
        return dict(steps=steps,losses={n:sum(x[j] for x in losses)/steps for j,n in enumerate(('new','old','role'))},groups={k:aggregate(v) for k,v in rows.items()})


def fit(edu,arm,diag,confirm,d,steps,block):
    e,v=edu.e,edu.v;initial=edu.capture();ad=m.anchor_predictions(e,v,diag,d);ac=m.anchor_predictions(e,v,confirm,d);m0=m.assess(e,v,diag,ad,d);c0=m.assess(e,v,confirm,ac,d);best=(m0,initial,0);unconstrained=(m0,initial,0);history=[]
    for step in range(block,steps+1,block):
        stats=edu.update_arm(arm,block);q=m.assess(e,v,diag,ad,d);s=edu.capture()
        if m.selection_key(q)>m.selection_key(best[0]):best=(q,s,step)
        if q['accuracy']>unconstrained[0]['accuracy']:unconstrained=(q,s,step)
        history.append(dict(step=step,dev=q,**stats));print('TRAIN',arm,step,round(q['accuracy'],4),q['foundation']['lost'],q['roles']['lost'],flush=True)
    exact=edu.restore(best[1]);cm=m.assess(e,v,confirm,ac,d);commit=m.safe(cm) and cm['accuracy']>=c0['accuracy']-.01 and best[2]>0;proposed=dict(encoder=m.r1.snapshot(e),verifier=m.r1.snapshot(v));exact &= edu.restore(unconstrained[1]);peak=dict(encoder=m.r1.snapshot(e),verifier=m.r1.snapshot(v));exact &= edu.restore(best[1] if commit else initial)
    return dict(history=history,initial_dev=m0,initial_confirm=c0,selected_dev=best[0],selected_step=best[2],peak_dev=unconstrained[0],peak_step=unconstrained[2],confirmation=cm,commit=commit,rollback_exact=bool(exact),updates_attempted=steps),proposed,peak


def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--run',type=Path,default=Path('runs/NEXUS-013DAR8R1'));p.add_argument('--checkpoints',type=Path,default=Path('runs'));p.add_argument('--acl-run-name',default='NEXUS-013DACL-FIX');p.add_argument('--wordnet',type=Path);p.add_argument('--device',choices=('auto','cpu','cuda'),default='auto');p.add_argument('--seed',type=int,default=SEED);p.add_argument('--steps',type=int,default=384);p.add_argument('--block',type=int,default=32);p.add_argument('--batch',type=int,default=24);p.add_argument('--cap',type=float,default=16.);p.add_argument('--target',type=float,default=.25);p.add_argument('--audit-only',action='store_true');p.add_argument('--smoke',action='store_true');p.add_argument('--smoke-foundation',type=Path);p.add_argument('--smoke-verifier',type=Path);p.add_argument('--smoke-reference',type=Path);p.add_argument('--smoke-curriculum',type=Path);a=p.parse_args(argv);a.small=False
    if not(2<=a.block<=128 and a.block<=a.steps<=4096 and a.steps%a.block==0 and 4<=a.batch<=64 and 1<=a.cap<=32 and .05<=a.target<=1):p.error('invalid bounded budget or amplification')
    if any((a.smoke_foundation,a.smoke_verifier,a.smoke_reference,a.smoke_curriculum)) and not a.smoke:p.error('smoke paths require --smoke')
    d=m.device_for(a.device);m.setup(a.seed,d,threads=2);m.reset_mem(d);start=time.perf_counter()
    if a.audit_only:
        e=m.r1.ConceptEncoder(True).to(d);v=m.r4.PrefixVerifier().to(d);t=m.r1.tensorize([dict(gloss='dog near chair',label=0),dict(gloss='chair near dog',label=1)],d,{});x=torch.randn(2,3,m.K,m.r4.FEATURES);edu=Education(e,v,(t,x),(t,x),t,copy.deepcopy(e),d,a.seed,4);s=edu.capture();edu.update_arm('homeostasis',2);after=edu.capture();assert not m.tx.identical(s,after);assert edu.restore(s);edu.update_arm('homeostasis',2);assert m.tx.identical(after,edu.capture());print('AUDIT PASS: actual encoder/verifier, exact transaction');return
    a.run=a.run.resolve();a.run.mkdir(parents=True,exist_ok=False)
    oldh,olds=m.loader.HIST,m.loader.SEED;m.loader.HIST=tuple(oldh)+('NEXUS-013DAR6','NEXUS-013DAR7',a.acl_run_name);m.loader.SEED=a.seed
    try:base,reference,v,lex,memory,public,data,history,foundation,models,paths,source=m.loader.load_material(a,d)
    finally:m.loader.HIST,m.loader.SEED=oldh,olds
    if a.smoke_verifier:paths.append(a.smoke_verifier);v.load_state_dict(load(a.smoke_verifier)['model'])
    if a.smoke_reference:paths.append(a.smoke_reference);reference.load_state_dict(load(a.smoke_reference)['state'])
    elif a.smoke_foundation:reference.load_state_dict(base.state_dict())
    if a.smoke_curriculum:
        paths.append(a.smoke_curriculum);raw=m.r2.read_json(a.smoke_curriculum);foundation={l:raw[l] for l in m.r1.LEVELS[:3]};m.r1.validate_foundation(foundation)
    # Exact ALI-R2 natural curriculum recreation at default seed. Historical test only.
    matched=None;prior=a.checkpoints/'NEXUS-013DALIR2'/'curriculum.json'
    if not a.smoke and prior.is_file():
        paths.append(m.r3.checked(prior.parent,prior.name));matched=(data==m.r2.read_json(prior));
        if a.seed==SEED and not matched:raise ValueError('ALI-R2 curriculum replication mismatch')
    enc=copy.deepcopy(base);base.requires_grad_(False).eval();refver=copy.deepcopy(v).eval();reference.eval();protected={str(q):file_hash(q) for q in paths};write_json(a.run/'curriculum.json',data)
    nr=m.split_groups(data['dev'],a.seed+1);fd=[[],[]];role_dev=[[],[]]
    for l in m.r1.LEVELS[:3]:
        q=m.split_groups(foundation[l]['dev'],a.seed+2,group=True)
        for j in (0,1):fd[j]+=q[j]
        if l!='anchors':
            for j in (0,1):
                rr=q[j].copy();random.Random(a.seed+10+j).shuffle(rr);role_dev[j]+=rr[:60 if not a.smoke else 12]
    ft=[r for l in m.r1.LEVELS[:3] for r in foundation[l]['train']];rt=m.r3.replay_rows(foundation,'train',12);stats={}
    def pack(rows,name):
        _,x,_,ss=m.r4.get_prefixes(rows,lex,models,d,a.smoke,reference,base,memory,a.seed+len(stats)+100);stats[name]=ss;return m.r1.tensorize(rows,d,memory),x
    tr=pack(data['train']+history,'train');roles=pack(rt,'role_train');old=m.r1.tensorize(ft,d,{})
    ds=[dict(natural=pack(nr[j],f'natural_dev_{j}'),roles=pack(role_dev[j],f'role_dev_{j}'),foundation=m.r1.tensorize(fd[j],d,{})) for j in (0,1)]
    # CKA and effective rank for all candidates at their committed state, on Dev only.
    initial_acts=cart.forward(enc,v,ds[0]['natural'],d,capture=True)['summ'];maps={};decisions={}
    for arm in ARMS:
        m.setup(a.seed+30,d,threads=2);e=copy.deepcopy(enc);n=copy.deepcopy(v);edu=Education(e,n,tr,roles,old,base,d,a.seed+31,a.batch,cap=a.cap,target=a.target);decision,proposed,peak=fit(edu,arm,*ds,d,a.steps,a.block);decisions[arm]=decision
        for suffix,payload in (('',dict(encoder=m.r1.snapshot(e),verifier=m.r1.snapshot(n))),('_proposed',proposed),('_peak',peak)):save(a.run/(arm+suffix+'.pt'),payload)
        act=cart.forward(e,n,ds[0]['natural'],d,capture=True)['summ'];maps[arm]={k:dict(cka=cart.cka(initial_acts[k],act[k]),effective_rank=cart.effective_rank(act[k])) for k in cart.LAYERS};del edu,e,n,proposed,peak
    write_json(a.run/'training.json',decisions);write_json(a.run/'cartography.json',maps)
    # No Exam graph construction or inference before every candidate is selected.
    examsets={'normal':data['exam'],'counterfactual':m.r5.swapped(data['exam'],a.seed+6),'role':m.r3.role_challenge(a.seed+7)};ex={k:pack(rr,k) for k,rr in examsets.items()};fe={l:m.r1.tensorize(foundation[l]['exam'],d,{}) for l in m.r1.LEVELS[:3]};anchor={l:m.raw_predictions(base,t) for l,t in fe.items()};results={};predictions={}
    for arm in ('r4_reference','initial',*ARMS,*(k+'_proposed' for k in ARMS),*(k+'_peak' for k in ARMS)):
        if arm=='r4_reference':e,n=reference,refver
        elif arm=='initial':e,n=enc,v
        else:
            e=copy.deepcopy(enc);n=copy.deepcopy(v);st=load(a.run/(arm+'.pt'));e.load_state_dict(st['encoder']);n.load_state_dict(st['verifier'])
        _,_,dp=m.infer(e,n,ds[0]['natural'],d);safe_cfg=m.r4.calibrate_safe(nr[0],dp,None);rr={};pr={}
        for k,t in ex.items():
            pp,pri,probs=m.infer(e,n,t,d);rr[k]=m.r2.metrics(examsets[k],pp);cs=m.classstats(examsets[k],pp);rr[k]['macro']=sum(q['correct']/q['n'] for q in cs.values())/len(cs);rr[k]['class_counts']=cs;rr[k]['safe']=m.r2.metrics(examsets[k],[m.r4.selective(p[-1],safe_cfg) for p in probs]);pr[k]=pp
        rr['foundation']={l:m.delta(t[-1].tolist(),anchor[l],m.raw_predictions(e,t)) for l,t in fe.items()};results[arm]=rr;predictions[arm]=pr;print('EXAM',arm,rr['normal']['accuracy'],sum(x['lost'] for x in rr['foundation'].values()),flush=True)
    for arm in results:results[arm]['vs_initial']={k:m.r4.recovery(rows,predictions['initial'][k],predictions[arm][k]) for k,rows in examsets.items()}
    write_json(a.run/'predictions.json',dict(ids={k:[r['id'] for r in rr] for k,rr in examsets.items()},labels={k:[r['label'] for r in rr] for k,rr in examsets.items()},predictions=predictions))
    h=results['homeostasis'];c=results['static'];f=h['foundation'];g=h['normal']['safe'];ret=all(z['lost']==0 and z['correct']==z['n'] for z in f.values()) and h['vs_initial']['role']['lost']==0;unchanged=protected=={str(q):file_hash(q) for q in paths};coreok=all(s.get('total',0)>0 and s['correct']/s['total']>=.99 for s in stats.values());negok=all(s.get('negative_total',0)>0 and s['negative_total']==s['negative_correct'] for s in stats.values());adv=h['normal']['accuracy']>=max(results[k]['normal']['accuracy'] for k in ('static','global_replay','balance','projection','r4_reference'))+.03 and h['counterfactual']['accuracy']>=c['counterfactual']['accuracy'] and ret
    criteria=dict(real_wordnet=not a.smoke,trained_core=not a.smoke,normal=h['normal']['accuracy']>=.9,counterfactual=h['counterfactual']['accuracy']>=.9,macro=min(h['normal']['macro'],h['counterfactual']['macro'])>=.9,all_ten=len(h['normal']['class_counts'])==m.K,min_class=all(z['correct']/z['n']>=.8 for q in (h['normal'],h['counterfactual']) for z in q['class_counts'].values()),selective_accuracy=g['selective_accuracy']>=.95,selective_coverage=g['coverage']>=.5,retention=ret,role_accuracy=h['role']['accuracy']>=.9,limited_deterioration=h['vs_initial']['normal']['lost']<=.05*h['vs_initial']['normal']['initial_correct'],graph_accuracy=coreok,negative_probes=negok,committed=decisions['homeostasis']['commit'],exact_rollback=all(q['rollback_exact'] for q in decisions.values()),originals_unchanged=unchanged)
    files=['nexus013dar8r1.py','tests/test_nexus013dar8r1.py','NEXUS-013DAR8R1.md','nexus013dar8.py','nexus013dalir2.py','nexus013dar5.py','nexus013dar6.py','nexus013dar4.py','nexus013dar3.py','nexus013dar1.py','acl_controller.py'];write_json(a.run/'manifest.json',dict(seed=a.seed,source=source,protected=protected,source_hashes={n:file_hash(ROOT/n) for n in files},steps=a.steps,block=a.block,batch=a.batch,cap=a.cap,target=a.target,counts={k:len(rr) for k,rr in data.items()},historical_replication_match=matched,smoke=a.smoke,selection_scope='Dev only, one Confirm gate; Exam after selection',scope='historical ALI-R2 benchmark at default seed; no fresh language exam or promotion'))
    summary=dict(pass_all=all(criteria.values()),advantage=adv,learning_gain=ret and h['normal']['accuracy']>results['initial']['normal']['accuracy'] and decisions['homeostasis']['commit'],promotion_authorized=False,criteria=criteria,results=results,graph_stats=stats,seconds=time.perf_counter()-start,peak_reserved_mib=torch.cuda.max_memory_reserved(d)/2**20 if d.type=='cuda' else None,output_hashes={f.relative_to(a.run).as_posix():file_hash(f) for f in a.run.rglob('*') if f.is_file()});write_json(a.run/'summary.json',summary);report=a.run.parent/f'{a.run.name}_report_{time.time_ns()}.zip'
    with zipfile.ZipFile(report,'x',zipfile.ZIP_DEFLATED) as z:
        for f in sorted(a.run.rglob('*')):
            if f.is_file():z.write(f,f.relative_to(a.run).as_posix())
        for n in files:z.write(ROOT/n,'source/'+n)
    print('PASS',summary['pass_all'],'ADVANTAGE',adv,'LEARNING_GAIN',summary['learning_gain'],'REPORT',report,flush=True)
if __name__=='__main__':main()
