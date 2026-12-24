"""ALI-R2: investigate actual TRIL semantic encoder and R4 verifier.
No exam input to fit or selection. Diagnostic channel ablations are read-only.
Reuse R1, R4, R5 differentiable fusion, ACL transactions and ALI-R1 projection.
Graph construction remains discrete and fixed across arms (trained HLR/Frontier).
"""
import argparse, collections, copy, json, math, random, time, zipfile
from pathlib import Path
import torch
from torch.nn import functional as F
import nexus013dar5 as r5
import nexus013dar6 as loader
import nexus013dalir1 as ali
import acl_controller as tx
from nexus.checkpoint import file_hash, load, save, write_json
from nexus.learning import setup, device_for
from nexus003 import reset_mem
r4,r3,r2,r1,wn,r9,K=r5.r4,r5.r3,r5.r2,r5.r1,r5.wn,r5.r9,r5.K
ROOT=Path(__file__).resolve().parent
SEED=131820
ARMS=('static','combined','investigator')
ACTIONS=('uniform','curriculum','targeted','projected','both')


def split_groups(rows,seed,group=False):
    """Disjoint group partition, stratified by class for natural singleton rows."""
    rng=random.Random(seed); out=[[],[]]
    if group:
        gs=collections.defaultdict(list)
        for row in rows:gs[row['group']].append(row)
        keys=sorted(gs);rng.shuffle(keys)
        for i,k in enumerate(keys):out[i%2]+=gs[k]
    else:
        for c in sorted({r['label'] for r in rows}):
            rr=[r for r in rows if r['label']==c];rng.shuffle(rr)
            if len(rr)<2:raise ValueError('need two diagnostic examples per represented class')
            out[0]+=rr[::2];out[1]+=rr[1::2]
    if not all(out):raise ValueError('empty diagnostic/confirmation partition')
    return out


def subset(t,idx):return tuple(v[idx] for v in t)

def concat_ts(ts):return tuple(torch.cat(v) for v in zip(*ts))

def bidx(n,rng,k,d):return torch.tensor(rng.choices(range(n),k=k),device=d)


def logits(e,v,t,x):
    raw=e(*t[:3]);p=raw.softmax(-1);return raw,v(r5.fuse(x,p[:,None,:].expand(-1,x.shape[1],-1)))

@torch.no_grad()
def raw_predictions(e,t):return [a for a,_ in r1.predict(e,t)]

@torch.no_grad()
def infer(e,v,pack,d):
    t,x=pack;e.eval();v.eval();pri,pp=r5.predict(e,v,t,x,d);return r5.last_pred(pp),pri,pp


def delta(y,anchor,p):
    return dict(n=len(y),correct=sum(a==b for a,b in zip(y,p)),lost=sum(a==b and c!=a for a,b,c in zip(y,anchor,p)),gained=sum(a!=b and c==a for a,b,c in zip(y,anchor,p)))


def classstats(rows,p):
    return {str(c):dict(n=sum(r['label']==c for r in rows),correct=sum(r['label']==c and q==c for r,q in zip(rows,p))) for c in sorted({r['label'] for r in rows})}


def assess(e,v,data,anchors,d):
    p,_,_=infer(e,v,data['natural'],d);q,_,_=infer(e,v,data['roles'],d);f=raw_predictions(e,data['foundation']);y=data['natural'][0][-1].tolist();yr=data['roles'][0][-1].tolist();yf=data['foundation'][-1].tolist();cs=classstats([dict(label=k) for k in y],p)
    return dict(n=len(y),correct=sum(a==b for a,b in zip(y,p)),accuracy=sum(a==b for a,b in zip(y,p))/len(y),macro=sum(a['correct']/a['n'] for a in cs.values())/len(cs),classes=cs,foundation=delta(yf,anchors['foundation'],f),roles=delta(yr,anchors['roles'],q),natural=delta(y,anchors['natural'],p))


def anchor_predictions(e,v,data,d):
    return {k:raw_predictions(e,t) if k=='foundation' else infer(e,v,t,d)[0] for k,t in data.items()}


def safe(m):return m['foundation']['lost']==0 and m['roles']['lost']==0

def merit(m):
    # Intermediate repair states may lose competencies; promotion never may.
    return (m['accuracy']+.25*m['macro']-2*m['foundation']['lost']/m['foundation']['n']-1.5*m['roles']['lost']/m['roles']['n'],m['accuracy'],-m['foundation']['lost']-m['roles']['lost'])


def selection_key(m):return (safe(m),m['accuracy'],m['macro'],-m['foundation']['lost']-m['roles']['lost'])


def diagnosis(rows,p,prior,x,known_words):
    """Evidence, not ground-truth causal labels. Lexical exposure is exact surface token overlap."""
    groups={};conf=collections.Counter();graph_miss=0;wrong=0
    for i,(r,q) in enumerate(zip(rows,p)):
        y=r['label'];hit=q==y;z=groups.setdefault(str(y),dict(n=0,correct=0,unknown_correct=[],unknown_wrong=[],wrong_with_graph=0,wrong_without_graph=0,direct_correct=0));z['n']+=1;z['correct']+=int(hit);z['direct_correct']+=int(r3.top(prior[i])==y)
        tokens=[w for w in r1.tokenize(r['gloss']) if w.isalpha() and w not in r2.STOP];u=sum(w not in known_words for w in tokens)/max(1,len(tokens));z['unknown_correct' if hit else 'unknown_wrong'].append(u)
        if not hit:
            wrong+=1;conf[(y,q)]+=1;reachable=bool(x[i,-1,y,46]);z['wrong_with_graph' if reachable else 'wrong_without_graph']+=1;graph_miss+=not reachable
    for z in groups.values():
        for k in ('unknown_correct','unknown_wrong'):
            a=z[k];z[k]={'n':len(a),'mean':sum(a)/len(a) if a else None}
    return dict(classes=groups,confusions=[dict(label=a,pred=b,n=n) for (a,b),n in conf.most_common()],wrong=wrong,wrong_without_graph=graph_miss)


def channel_capture(e,v,pack,d,ablation=None):
    """Actual post-normalization head channels and second verifier GELU channels.
    Hooks removed in finally; interventions only on forward activations.
    """
    e.eval();v.eval();t,x=pack;acts={'encoder':[],'verifier':[]};pred=[];hooks=[]
    def hook(name):
        def f(module,args,out):
            if ablation and name in ablation:
                out=out.clone();out[...,ablation[name]]=0
            # retain per-example activations; verifier has (B,prefix,class,channel).
            q=out if name=='encoder' else out[:,-1].mean(1)
            acts[name].append(q.detach().cpu());return out
        return f
    try:
        hooks=[e.head[2].register_forward_hook(hook('encoder')),v.net[3].register_forward_hook(hook('verifier'))]
        with torch.no_grad():
            for i in range(0,len(t[-1]),64):
                _,out=logits(e,v,subset(t,slice(i,i+64)),x[i:i+64].to(d));pred+=out[:,-1].argmax(-1).tolist()
    finally:
        for h in hooks:h.remove()
    return pred,{k:torch.cat(a) for k,a in acts.items()}


def cartography(e,v,diag,confirm,d,seed):
    y=diag[0][-1].tolist();p,z=channel_capture(e,v,diag,d);ok=torch.tensor([a==b for a,b in zip(y,p)]);cp,_=channel_capture(e,v,confirm,d);cy=confirm[0][-1].tolist();out={};rng=random.Random(seed)
    for name,a in z.items():
        centered=a-a.mean(0);sing=torch.linalg.svdvals(centered);prob=sing.square()/sing.square().sum().clamp_min(1e-12);rank=float(torch.exp(-(prob*prob.clamp_min(1e-12).log()).sum()))
        if not ok.any() or ok.all():out[name]=dict(status='insufficient correct/error contrast',effective_rank=rank);continue
        diff=(a[~ok].mean(0)-a[ok].mean(0))/a.std(0,unbiased=False).clamp_min(1e-5);k=min(8,a.shape[-1]);ids=diff.abs().topk(k).indices.tolist();controls=[]
        for _ in range(5):
            rand=rng.sample(range(a.shape[-1]),k);q,_=channel_capture(e,v,confirm,d,{name:rand});controls.append(dict(channels=rand,**delta(cy,cp,q)))
        q,_=channel_capture(e,v,confirm,d,{name:ids});out[name]=dict(status='ablation measured',effective_rank=rank,channels=ids,standardized_mean_differences=[float(diff[i]) for i in ids],baseline_correct=sum(a==b for a,b in zip(cy,cp)),ablation=delta(cy,cp,q),random_controls=controls)
    return out


class Education:
    def __init__(self,e,v,train,roles,foundation,base,d,seed,batch):
        self.e,self.v=e,v;self.train,self.roles,self.old=train,roles,foundation;self.d=d;self.batch=batch;self.rng=random.Random(seed);self.pars=tuple(e.parameters())+tuple(v.parameters());e.requires_grad_(True);v.requires_grad_(True)
        self.opt=torch.optim.AdamW([{'params':e.parameters(),'lr':.00015},{'params':v.parameters(),'lr':.001}],foreach=False,fused=False)
        self.by=collections.defaultdict(list)
        for i,c in enumerate(train[0][-1].tolist()):self.by[c].append(i)
        with torch.no_grad():
            base.eval();self.teacher=torch.cat([base(*a[:3]).detach() for a in (subset(foundation,slice(i,i+128)) for i in range(0,len(foundation[-1]),128))])
    def capture(self):return tx.capture((self.e,self.v),self.opt,self.rng,self.d)
    def restore(self,s):tx.restore(s,(self.e,self.v),self.opt,self.rng,self.d);return tx.identical(s,self.capture())
    def update(self,action,steps,weak=(),scale=1.):
        assert action in ACTIONS;targeted=action in ('targeted','both');projection=action in ('projected','both');curr=action in ('curriculum','both');d=self.d;B=self.batch;cos=[];losses=[];group_cos=collections.defaultdict(list)
        for g,lr in zip(self.opt.param_groups,(.00015,.001)):g['lr']=lr*scale
        classes=sorted(self.by);focus=[c for c in weak if c in self.by] or classes
        for _ in range(steps):
            self.e.train();self.v.train();ids=[self.rng.choice(self.by[self.rng.choice(focus if curr and j%2==0 else classes)]) for j in range(B)];i=torch.tensor(ids,device=d);t,x=self.train;a=subset(t,i);raw,l=logits(self.e,self.v,a,x[i.cpu()].to(d));y=a[-1];new=F.cross_entropy(l.flatten(0,1),y.repeat_interleave(l.shape[1]))+.5*F.cross_entropy(raw,y)
            # Keep robustness against wrong priors as in R5, with common deterministic perturbation.
            p=raw.softmax(-1).roll(1,-1);q=self.v(r5.fuse(x[i.cpu()].to(d),p[:,None,:].expand(-1,l.shape[1],-1)));new=new+.25*F.cross_entropy(q.flatten(0,1),y.repeat_interleave(l.shape[1]))
            # Prioritize actual TRAIN errors and low true-class margin, never Dev/Exam examples.
            pool=bidx(len(self.old[-1]),self.rng,max(64,4*B),d)
            if targeted:
                with torch.no_grad():
                    a=subset(self.old,pool);z=self.e(*a[:3]);y=a[-1];true=z.gather(1,y[:,None]).squeeze(1);other=z.masked_fill(F.one_hot(y,K).bool(),-1e4).amax(1);hard=pool[(true-other).argsort()[:max(1,B//2)]]
                j=torch.cat((bidx(len(self.old[-1]),self.rng,B-len(hard),d),hard))
            else:j=pool[:B]
            a=subset(self.old,j);z=self.e(*a[:3]);old=F.cross_entropy(z,a[-1])+.25*F.kl_div(z.log_softmax(-1),self.teacher[j].softmax(-1),reduction='batchmean')
            t,x=self.roles;j=bidx(len(t[-1]),self.rng,max(4,B//2),d);a=subset(t,j);_,l=logits(self.e,self.v,a,x[j.cpu()].to(d));old=old+F.cross_entropy(l.flatten(0,1),a[-1].repeat_interleave(l.shape[1]))
            gn=torch.autograd.grad(new,self.pars,allow_unused=True);go=torch.autograd.grad(old,self.pars,allow_unused=True);gn=[torch.zeros_like(p) if g is None else g for p,g in zip(self.pars,gn)];go=[torch.zeros_like(p) if g is None else g for p,g in zip(self.pars,go)];g=ali.flat(gn);h=ali.flat(go);cos.append(float(F.cosine_similarity(g,h,dim=0)));nenc=len(tuple(self.e.parameters()))
            for name,start,end in [('encoder',0,nenc),('verifier',nenc,len(gn))]:group_cos[name].append(float(F.cosine_similarity(ali.flat(gn[start:end]),ali.flat(go[start:end]),dim=0)))
            # Same gradient measurements in every arm; projection only in designated arms.
            combined=(ali.project(g,h) if projection else g)+h*(1.5 if targeted else 1.)
            self.opt.zero_grad(set_to_none=True);off=0
            for p in self.pars:p.grad=combined[off:off+p.numel()].reshape_as(p).clone();off+=p.numel()
            torch.nn.utils.clip_grad_norm_(self.pars,1.,error_if_nonfinite=True);self.opt.step();losses.append(float(new.detach()+old.detach()))
        return dict(action=action,steps=steps,lr_scale=scale,mean_loss=sum(losses)/steps,gradient_cosine=sum(cos)/steps,conflict_fraction=sum(x<0 for x in cos)/steps,group_cosine={k:sum(v)/len(v) for k,v in group_cos.items()})


def weak_classes(m):return [int(c) for c,z in sorted(m['classes'].items(),key=lambda q:q[1]['correct']/q[1]['n'])[:3]]


def alternative(m,previous,attempt):
    # Evidence-driven proposal; exact intervention validated by reversible branch.
    if previous and previous['conflict_fraction']>=.35:return 'both' if not safe(m) else 'projected'
    if not safe(m):return 'targeted'
    return 'curriculum' if attempt%2==0 else 'both'


def fit(arm,edu,diag,confirm,d,steps,block):
    if steps%(2*block):raise ValueError('steps must be a multiple of 2*block')
    e,v=edu.e,edu.v;initial=edu.capture();ad=anchor_predictions(e,v,diag,d);ac=anchor_predictions(e,v,confirm,d);m0=assess(e,v,diag,ad,d);c0=assess(e,v,confirm,ac,d)
    parent=(m0,initial,'initial',0);best=parent;best_unconstrained=parent;log=[];used=0;exact=True;previous=None;tried=collections.Counter()
    def branch(action,from_state,scale,round_id):
        nonlocal used,exact,best,best_unconstrained
        exact &= edu.restore(from_state[1]);st=edu.update(action,block,weak_classes(from_state[0]),scale);used+=block;m=assess(e,v,diag,ad,d);s=edu.capture();q=(m,s,action,used)
        if selection_key(m)>selection_key(best[0]):best=q
        if m['accuracy']>best_unconstrained[0]['accuracy']:best_unconstrained=q
        changes=[sum(not torch.equal(p,old[k]) for k,p in new.items()) for new,old in zip(s['models'],from_state[1]['models'])]
        log.append(dict(round=round_id,attempted=used,parent_step=from_state[3],dev=m,changed_encoder_tensors=changes[0],changed_verifier_tensors=changes[1],**st));return q,st
    for rnd in range(steps//(2*block)):
        if arm=='investigator':
            # Both alternatives originate at exactly the same state and sampler.
            # Never repeat an identical failed action from an unchanged parent.
            key=(parent[3],'uniform');scale=.5**min(3,tried[key]);tried[key]+=1
            q,s=branch('uniform',parent,scale,rnd);alt=alternative(q[0],s,rnd)
            if tried[(parent[3],alt)]:
                alt=min((k for k in ACTIONS if k!='uniform'),key=lambda k:(tried[(parent[3],k)],k!=alt,k))
            key=(parent[3],alt);scale=(.5 if not safe(q[0]) else 1.)*.5**min(3,tried[key]);tried[key]+=1
            w,u=branch(alt,parent,scale,rnd)
            log[-1]['proposal_evidence']=dict(prior_conflict_fraction=s['conflict_fraction'],prior_foundation_lost=q[0]['foundation']['lost'],prior_roles_lost=q[0]['roles']['lost'],weak_classes=weak_classes(parent[0]))
            parent=max((parent,q,w),key=lambda j:merit(j[0]));previous=u
            for l in log[-2:]:l['next_parent_step']=parent[3]
        else:
            for _ in range(2):parent,previous=branch('uniform' if arm=='static' else 'both',parent,1.,rnd)
    assert used==steps
    # Confirmation used once; no repeated selection on confirmation.
    exact &= edu.restore(best[1]);cm=assess(e,v,confirm,ac,d);commit=safe(cm) and cm['accuracy']>=c0['accuracy']-.01 and best[3]>0
    proposed=dict(encoder=r1.snapshot(e),verifier=r1.snapshot(v));
    if not commit:exact &= edu.restore(initial)
    return dict(history=log,initial_dev=m0,initial_confirm=c0,selected_dev=best[0],selected_step=best[3],best_unconstrained_dev=best_unconstrained[0],best_unconstrained_step=best_unconstrained[3],confirmation=cm,commit=commit,rollback_exact=bool(exact),updates_attempted=used,proposed=proposed)


def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--run',type=Path,default=Path('runs/NEXUS-013DALIR2'));p.add_argument('--checkpoints',type=Path,default=Path('runs'));p.add_argument('--acl-run-name',default='NEXUS-013DACL-FIX');p.add_argument('--wordnet',type=Path);p.add_argument('--device',choices=('auto','cpu','cuda'),default='auto');p.add_argument('--seed',type=int,default=SEED);p.add_argument('--steps',type=int,default=384);p.add_argument('--block',type=int,default=32);p.add_argument('--batch',type=int,default=24);p.add_argument('--audit-only',action='store_true');p.add_argument('--smoke',action='store_true');p.add_argument('--smoke-foundation',type=Path);p.add_argument('--smoke-verifier',type=Path);p.add_argument('--smoke-reference',type=Path);p.add_argument('--smoke-curriculum',type=Path);a=p.parse_args(argv);a.small=False
    if not 2<=a.block<=128 or a.steps<2*a.block or a.steps>4096 or a.steps%(2*a.block) or not 4<=a.batch<=64:p.error('bounded budget; steps multiple of 2*block; batch 4..64')
    if (a.smoke_foundation or a.smoke_verifier or a.smoke_reference or a.smoke_curriculum) and not a.smoke:p.error('smoke paths require --smoke')
    d=device_for(a.device);setup(a.seed,d,threads=2);reset_mem(d);start=time.perf_counter()
    if a.audit_only:
        e=r1.ConceptEncoder(True).to(d);v=r4.PrefixVerifier().to(d);t=r1.tensorize([dict(gloss='a dog near a chair',label=0),dict(gloss='a chair near a dog',label=1)],d,{});x=torch.randn(2,3,K,r4.FEATURES);edu=Education(e,v,(t,x),(t,x),t,copy.deepcopy(e),d,a.seed,4);s=edu.capture();edu.update('both',2);after=edu.capture();assert edu.restore(s);edu.update('both',2);assert tx.identical(after,edu.capture());print('ALI-R2 actual encoder/verifier gradient and transaction audit PASS');return
    a.run=a.run.resolve();a.run.mkdir(parents=True,exist_ok=False)
    # Reuse source validation and lexical reconstruction; include every later natural curriculum.
    oldh,olds=loader.HIST,loader.SEED;loader.HIST=tuple(oldh)+('NEXUS-013DAR6','NEXUS-013DAR7',a.acl_run_name);loader.SEED=a.seed
    try:base,reference,v,lex,memory,public,data,history,foundation,models,paths,source=loader.load_material(a,d)
    finally:loader.HIST,loader.SEED=oldh,olds
    if a.smoke_verifier:paths.append(a.smoke_verifier);v.load_state_dict(load(a.smoke_verifier)['model'])
    if a.smoke_reference:paths.append(a.smoke_reference);reference.load_state_dict(load(a.smoke_reference)['state'])
    elif a.smoke_foundation:reference.load_state_dict(base.state_dict())
    if a.smoke_curriculum:
        paths.append(a.smoke_curriculum);raw=r2.read_json(a.smoke_curriculum);foundation={l:raw[l] for l in r1.LEVELS[:3]};r1.validate_foundation(foundation)
    # Start candidates from the R1 foundation (not R2's known six lost answers).
    enc=copy.deepcopy(base);base.requires_grad_(False).eval();refver=copy.deepcopy(v).eval();reference.eval();protected={str(q):file_hash(q) for q in paths};write_json(a.run/'curriculum.json',data)
    nr=split_groups(data['dev'],a.seed+1);fd=[[],[]];role_dev=[[],[]]
    for l in r1.LEVELS[:3]:
        q=split_groups(foundation[l]['dev'],a.seed+2,group=True)
        for j in (0,1):fd[j]+=q[j]
        if l!='anchors':
            # Bounded disjoint role probes, groups split before sampling.
            for j in (0,1):
                rr=q[j];rng=random.Random(a.seed+10+j);rr=rr.copy();rng.shuffle(rr);role_dev[j]+=rr[:60 if not a.smoke else 12]
    ft=[r for l in r1.LEVELS[:3] for r in foundation[l]['train']];rt=r3.replay_rows(foundation,'train',12);train=data['train']+history;known=set(w for r in train+ft for w in r1.tokenize(r['gloss']));stats={}
    def pack(rows,name):
        rec,x,_,ss=r4.get_prefixes(rows,lex,models,d,a.smoke,reference,base,memory,a.seed+len(stats)+100);stats[name]=ss;return (r1.tensorize(rows,d,memory),x)
    tr=pack(train,'train');roles=pack(rt,'role_train');old=r1.tensorize(ft,d,{})
    ds=[]
    for j in (0,1):ds.append(dict(natural=pack(nr[j],f'natural_dev_{j}'),roles=pack(role_dev[j],f'role_dev_{j}'),foundation=r1.tensorize(fd[j],d,{})))
    pp,pri,_=infer(enc,v,ds[0]['natural'],d);diag=diagnosis(nr[0],pp,pri,ds[0]['natural'][1],known);write_json(a.run/'diagnostic.json',diag)
    print('DIAG',diag['wrong'],'wrong;',diag['wrong_without_graph'],'without graph support',flush=True)
    maps={'initial':cartography(enc,v,ds[0]['natural'],ds[1]['natural'],d,a.seed+4)};results={};decisions={};checkpoints={}
    for arm in ARMS:
        setup(a.seed+30,d,threads=2);e=copy.deepcopy(enc);n=copy.deepcopy(v);edu=Education(e,n,tr,roles,old,base,d,a.seed+31,a.batch);fitresult=fit(arm,edu,*ds,d,a.steps,a.block);proposed=fitresult.pop('proposed');save(a.run/(arm+'_proposed.pt'),proposed);save(a.run/(arm+'.pt'),dict(encoder=r1.snapshot(e),verifier=r1.snapshot(n),commit=fitresult['commit'],selected_step=fitresult['selected_step']));decisions[arm]=fitresult;print('FIT',arm,fitresult['selected_step'],fitresult['commit'],fitresult['confirmation']['accuracy'],flush=True)
        if arm=='investigator':maps['investigator']=cartography(e,n,ds[0]['natural'],ds[1]['natural'],d,a.seed+4)
        del edu,e,n,proposed
    write_json(a.run/'training.json',decisions);write_json(a.run/'cartography.json',maps)
    # Exam features only constructed after all candidate selections are complete.
    examsets={'normal':data['exam'],'counterfactual':r5.swapped(data['exam'],a.seed+6),'role':r3.role_challenge(a.seed+7)}
    if not a.smoke:
        historic=r3.checked(a.checkpoints/'NEXUS-013DAR4','curriculum.json');examsets['historical_r4']=r2.read_json(historic)['exam']
    ex={k:pack(rr,k) for k,rr in examsets.items()};fe={l:r1.tensorize(foundation[l]['exam'],d,{}) for l in r1.LEVELS[:3]};anchor={l:raw_predictions(base,t) for l,t in fe.items()};predictions={}
    for arm in ('r4_reference','initial',*ARMS,*(k+'_proposed' for k in ARMS)):
        if arm=='r4_reference':e,n=reference,refver
        elif arm=='initial':e,n=enc,v
        else:
            e=copy.deepcopy(enc);n=copy.deepcopy(v);st=load(a.run/(arm+'.pt'));e.load_state_dict(st['encoder']);n.load_state_dict(st['verifier'])
        # Calibration uses only confirmation-independent diagnostic Dev.
        _,_,dp=infer(e,n,ds[0]['natural'],d);safe_cfg=r4.calibrate_safe(nr[0],dp,None);rr={};pr={}
        for k,t in ex.items():
            pp,pri,probs=infer(e,n,t,d);rr[k]=r2.metrics(examsets[k],pp);rr[k]['recovery']=r4.recovery(examsets[k],[r3.top(p) for p in pri],pp);rr[k]['macro']=sum(q['correct']/q['n'] for q in classstats(examsets[k],pp).values())/len(classstats(examsets[k],pp));rr[k]['class_counts']=classstats(examsets[k],pp);rr[k]['safe']=r2.metrics(examsets[k],[r4.selective(p[-1],safe_cfg) for p in probs]);pr[k]=pp
            if k in ('normal','counterfactual'):
                fp,ff=r5.predict(e,n,t[0],t[1],d,a.seed+99);rr[k]['forced_recovery']=r4.recovery(examsets[k],[r3.top(p) for p in fp],r5.last_pred(ff))
        rr['foundation']={l:delta(t[-1].tolist(),anchor[l],raw_predictions(e,t)) for l,t in fe.items()};results[arm]=rr;predictions[arm]=pr;print('EXAM',arm,rr['normal']['accuracy'],sum(x['lost'] for x in rr['foundation'].values()),flush=True)
    for arm in results:
        results[arm]['vs_initial']={k:r4.recovery(rows,predictions['initial'][k],predictions[arm][k]) for k,rows in examsets.items()}
        results[arm]['vs_r4']={k:r4.recovery(rows,predictions['r4_reference'][k],predictions[arm][k]) for k,rows in examsets.items()}
    write_json(a.run/'predictions.json',dict(ids={k:[r['id'] for r in rr] for k,rr in examsets.items()},labels={k:[r['label'] for r in rr] for k,rr in examsets.items()},predictions=predictions))
    m=results['investigator'];normal=m['normal'];cf=m['counterfactual'];fs=m['foundation'];g=normal['safe'];nclass=len(normal['class_counts']);old_delta=m['vs_initial']['normal'];role_delta=m['vs_initial']['role'];coreok=all(s.get('total',0)>0 and s['correct']/s['total']>=.99 for s in stats.values());negok=all(s.get('negative_total',0)>0 and s['negative_total']==s['negative_correct'] for s in stats.values());adv=normal['accuracy']>=max(results[k]['normal']['accuracy'] for k in ('r4_reference','initial','static','combined','static_proposed','combined_proposed'))+.03
    crit=dict(real_wordnet=not a.smoke,trained_core=not a.smoke,all_ten_fresh=nclass==K,normal=normal['accuracy']>=.9,counterfactual=cf['accuracy']>=.9,macro=min(normal['macro'],cf['macro'])>=.9,min_class=all(z['correct']/z['n']>=.8 for q in (normal,cf) for z in q['class_counts'].values()),selective_accuracy=g['selective_accuracy']>=.95,selective_coverage=g['coverage']>=.5,foundation_retention=all(z['lost']==0 and z['correct']==z['n'] for z in fs.values()),role_accuracy=m['role']['accuracy']>=.9,role_retention=role_delta['lost']==0,limited_deterioration=old_delta['lost']<=.05*old_delta['initial_correct'],historical_semantic_retention=not a.smoke and m['vs_r4']['historical_r4']['lost']==0,forced_recovery=normal['forced_recovery']['corrected']>normal['forced_recovery']['lost'],graph_accuracy=coreok,negative_probes=negok,investigator_commit=decisions['investigator']['commit'],exact_rollback=all(q['rollback_exact'] for q in decisions.values()),originals_unchanged=protected=={str(q):file_hash(q) for q in paths})
    files=['nexus013dalir2.py','nexus013dalir2_retrospective.py','tests/test_nexus013dalir2.py','NEXUS-013DALIR2.md','nexus013dar1.py','nexus013dar2.py','nexus013dar3.py','nexus013dar4.py','nexus013dar5.py','nexus013dar6.py','nexus013dalir1.py','acl_controller.py','nexus009.py'];write_json(a.run/'manifest.json',dict(seed=a.seed,source=source,protected=protected,source_hashes={n:file_hash(ROOT/n) for n in files},steps=a.steps,block=a.block,batch=a.batch,counts={k:len(rr) for k,rr in data.items()},history_train=len(history),fresh_classes=sorted(normal['class_counts']),smoke=a.smoke,encoder_parameters=sum(p.numel() for p in enc.parameters()),verifier_parameters=sum(p.numel() for p in v.parameters()),selection_scope='diagnostic Dev only, single confirmation gate; no Exam before selection',graph_scope='fixed full-prefix HLR/Frontier evidence, no adaptive inference'))
    summary=dict(pass_all=all(crit.values()),advantage=adv,diagnostic_executed=True,learning_gain=decisions['investigator']['commit'] and normal['accuracy']>results['initial']['normal']['accuracy'] and crit['foundation_retention'] and crit['role_retention'],promotion_authorized=False,criteria=crit,results=results,graph_stats=stats,seconds=time.perf_counter()-start,peak_reserved_mib=torch.cuda.max_memory_reserved(d)/2**20 if d.type=='cuda' else None,output_hashes={f.relative_to(a.run).as_posix():file_hash(f) for f in a.run.rglob('*') if f.is_file()});write_json(a.run/'summary.json',summary)
    report=a.run.parent/f'{a.run.name}_report_{time.time_ns()}.zip'
    with zipfile.ZipFile(report,'x',zipfile.ZIP_DEFLATED) as z:
        for f in sorted(a.run.rglob('*')):
            if f.is_file():z.write(f,f.relative_to(a.run).as_posix())
        for n in files:z.write(ROOT/n,'source/'+n)
    print('PASS',summary['pass_all'],'ADVANTAGE',adv,'REPORT',report,flush=True)
if __name__=='__main__':main()
