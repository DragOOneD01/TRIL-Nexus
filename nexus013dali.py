"""ALI-A/B: controlled educational investigation, not an English benchmark."""
import argparse, json, random, time, zipfile
from dataclasses import dataclass
from pathlib import Path
import torch
from torch import nn
import torch.nn.functional as F
import acl_controller as tx
from nexus.checkpoint import write_json, file_hash

FAMILIES=('healthy','label_noise','missing_view','interference','mixed','unknown')
PROBES=('standard','audit','view','replay','low_lr','combined')
ACTIONS=PROBES+('view_replay','audit_replay')
BUDGET_BLOCKS=20
POLICIES=('static','static_combined','acl','ali')
CAUSES={'healthy':set(),'label_noise':{'label_noise'},'missing_view':{'missing_view'},'interference':{'interference'},'mixed':{'label_noise','missing_view'}}
@dataclass
class Batch:
    x:torch.Tensor
    raw:torch.Tensor
    y:torch.Tensor
@dataclass
class Observed:
    old_train:Batch
    new_train:Batch
    audit:Batch
    audit_observed:torch.Tensor
    old_diag:Batch
    new_diag:Batch
    old_confirm:Batch
    new_confirm:Batch
class Net(nn.Module):
    def __init__(self):
        super().__init__();self.net=nn.Sequential(nn.Linear(5,24),nn.Tanh(),nn.Linear(24,16),nn.Tanh(),nn.Linear(16,2))
    def forward(self,x):return self.net(x)
def make_episode(seed,family,device):
    def batch(n,split,old=False,train=False):
        g=torch.Generator().manual_seed(seed*1009+split*7919+71)
        z=torch.randn(n,6,generator=g);raw=torch.cat((z[:,:4],torch.full((n,1),-1. if old else 1.)),1)
        if old or family in ('healthy','label_noise'):signal=z[:,0]+.15*z[:,2]
        elif family in ('missing_view','mixed'):signal=z[:,1]+.15*z[:,2]
        elif family=='interference':signal=-z[:,0]+.15*z[:,2]
        else:signal=z[:,5]
        y=(signal>0).long();x=raw.clone();observed=y.clone()
        if not old and family in ('missing_view','mixed'):x[:,1]=0
        if train and not old and family in ('label_noise','mixed'):
            flip=torch.rand(n,generator=g)<.72;observed[flip]=1-observed[flip]
        return Batch(x.to(device),raw.to(device),observed.to(device)),y.to(device)
    old,_=batch(512,1,True,True);new,clean=batch(512,2,False,True)
    a=torch.randperm(512,generator=torch.Generator().manual_seed(seed*19+5))[:128].to(device)
    audit=Batch(new.x[a],new.raw[a],clean[a]);aud_obs=new.y[a]
    od,_=batch(192,3,True);nd,_=batch(192,4);oc,_=batch(192,5,True);nc,_=batch(192,6);oe,_=batch(384,7,True);ne,_=batch(384,8)
    return Observed(old,new,audit,aud_obs,od,nd,oc,nc),(oe,ne)
def options(action):
    if action not in ACTIONS:raise ValueError(action)
    return (action in ('audit','combined','audit_replay'),action in ('view','combined','view_replay'),1. if action in ('replay','combined','view_replay','audit_replay') else .10,.001 if action=='low_lr' else .004)
def take(b,rng,n=32,view=False):
    idx=rng.choices(range(len(b.y)),k=n);return (b.raw if view else b.x)[idx],b.y[idx]
def update(model,opt,obs,rng,action,steps,lr_override=None,replay_override=None):
    audit,view,replay,lr=options(action);lr=lr if lr_override is None else lr_override;replay=replay if replay_override is None else replay_override
    for g in opt.param_groups:g['lr']=lr
    model.train()
    for _ in range(steps):
        x,y=take(obs.audit if audit else obs.new_train,rng,view=view);xo,yo=take(obs.old_train,rng)
        opt.zero_grad(set_to_none=True);loss=F.cross_entropy(model(x),y)+replay*F.cross_entropy(model(xo),yo);loss.backward();torch.nn.utils.clip_grad_norm_(model.parameters(),1.);opt.step()
def warmup(obs,seed,device):
    torch.manual_seed(seed+17);model=Net().to(device);opt=torch.optim.AdamW(model.parameters(),lr=.008);rng=random.Random(seed+23)
    for _ in range(96):
        x,y=take(obs.old_train,rng);opt.zero_grad(set_to_none=True);F.cross_entropy(model(x),y).backward();opt.step()
    return model,opt,rng
@torch.no_grad()
def correct(model,b,view=False):
    model.eval();return model(b.raw if view else b.x).argmax(1).eq(b.y)
def metrics(model,old,new,anchor,action):
    o=correct(model,old);n=correct(model,new,options(action)[1]);lost=int((anchor&~o).sum());base=int(anchor.sum())
    return {'old':float(o.float().mean()),'new':float(n.float().mean()),'lost':lost,'base_correct':base,'loss_rate':lost/max(1,base)}
def merit(m):return m['new']-2*m['loss_rate']
def allowed(m):return m['loss_rate']<=.02
def grad_evidence(model,obs):
    p=tuple(model.parameters());a=F.cross_entropy(model(obs.old_train.x[:64]),obs.old_train.y[:64]);b=F.cross_entropy(model(obs.new_train.x[:64]),obs.new_train.y[:64]);ga=torch.cat([v.flatten() for v in torch.autograd.grad(a,p)]);gb=torch.cat([v.flatten() for v in torch.autograd.grad(b,p)])
    return {'audit_disagreement':float((obs.audit.y!=obs.audit_observed).float().mean()),'view_difference':float((obs.new_train.raw!=obs.new_train.x).float().mean()),'gradient_cosine':float(F.cosine_similarity(ga,gb,dim=0))}
def assess(probes,evidence):
    """Evidence for hypotheses, not proof of unique causation."""
    s=probes['standard'];c=probes['combined'];out=[]
    if evidence['audit_disagreement']>=.20 and (probes['audit']['new']>=s['new']+.03 or c['new']>=probes['view']['new']+.03):out.append('label_noise')
    if evidence['view_difference']>0 and (probes['view']['new']>=s['new']+.03 or c['new']>=probes['audit']['new']+.03):out.append('missing_view')
    if evidence['gradient_cosine']<0 and probes['replay']['loss_rate']+.03<=s['loss_rate'] and probes['replay']['new']>=s['new']-.05:out.append('interference')
    return out
def investigate(model,opt,rng,obs,device,block):
    snap=tx.capture((model,),opt,rng,device);anchor=correct(model,obs.old_diag);ca=correct(model,obs.old_confirm);ev=grad_evidence(model,obs);probes={};exact=True
    # Screening is diagnostic, not a promotion gate. Temporary learning interference is allowed.
    for action in PROBES:
        tx.restore(snap,(model,),opt,rng,device);exact &= tx.identical(snap,tx.capture((model,),opt,rng,device));update(model,opt,obs,rng,action,block);probes[action]=metrics(model,obs.old_diag,obs.new_diag,anchor,action)
    hypotheses=assess(probes,ev)
    # Allocate the longer trial using observed evidence, not the best short checkpoint.
    noise=ev['audit_disagreement']>=.20;missing=ev['view_difference']>0
    if noise and missing:proposal='combined'
    elif noise:proposal='audit_replay'
    elif missing:proposal='view_replay'
    else:proposal='replay'
    trials=[];states=[];anchors=[]
    # Equal longer horizons, same starting state and sampling stream.
    for action in ('standard',proposal):
        tx.restore(snap,(model,),opt,rng,device);rng.random()
        traj=[];best=None;best_score=-float('inf');best_state=None
        for i in range(6):
            update(model,opt,obs,rng,action,block);m=metrics(model,obs.old_diag,obs.new_diag,anchor,action);traj.append(m)
            # Select by Dev; do not reject the individual updates within a trial.
            score=merit(m)
            if score>best_score:best_score=score;best=m;best_state=tx.capture((model,),opt,rng,device)
        tx.restore(best_state,(model,),opt,rng,device);c=metrics(model,obs.old_confirm,obs.new_confirm,ca,action)
        trials.append({'action':action,'trajectory':traj,'selected_dev':best,'confirmation':c});states.append(best_state)
    ref,trial=[t['confirmation'] for t in trials]
    # The long comparison can support a replay hypothesis even when the initial gradient cosine was noisy.
    if not noise and not missing and probes['standard']['new']<.85 and trial['loss_rate']+.02<=ref['loss_rate'] and trial['new']>=ref['new']-.03 and 'interference' not in hypotheses:hypotheses.append('interference')
    # Require evidence of a meaningful gain, not merely a smaller harmful update.
    accepted=allowed(trial) and merit(trial)>=merit(ref)+.02 and trial['new']>=.65
    selected=1 if accepted else 0;chosen=trials[selected]['confirmation'];safe=allowed(chosen) and chosen['new']>=.65
    final_action=trials[selected]['action'] if safe else 'standard';tx.restore(states[selected] if safe else snap,(model,),opt,rng,device)
    pre=tx.capture((model,),opt,rng,device);before=metrics(model,obs.old_confirm,obs.new_confirm,ca,final_action)
    update(model,opt,obs,rng,final_action,2*block);after=metrics(model,obs.old_confirm,obs.new_confirm,ca,final_action)
    consolidated=safe and allowed(after) and merit(after)>=merit(before)-.01
    if not consolidated:tx.restore(pre,(model,),opt,rng,device)
    return final_action,{'evidence':ev,'probes':probes,'hypotheses':hypotheses,'proposal':proposal,'long_trials':trials,'intervention_accepted':accepted,'safe_commit':safe,'consolidated':consolidated,'rollback_exact':bool(exact),'updates_attempted':BUDGET_BLOCKS*block,'decision':('intervene' if accepted else 'continue' if safe else 'abstain')}
def control(model,opt,rng,obs,device,block,policy):
    anchor=correct(model,obs.old_diag);action='combined' if policy=='static_combined' else 'standard';best=tx.capture((model,),opt,rng,device);best_m=metrics(model,obs.old_diag,obs.new_diag,anchor,action);lr=.004;replay=.1;reject=0
    for _ in range(BUDGET_BLOCKS):
        pre=tx.capture((model,),opt,rng,device);update(model,opt,obs,rng,action,block,lr_override=lr if policy=='acl' else None,replay_override=replay if policy=='acl' else None);m=metrics(model,obs.old_diag,obs.new_diag,anchor,action)
        if policy=='acl' and (not allowed(m) or merit(m)<merit(best_m)-.01):
            tx.restore(pre,(model,),opt,rng,device);lr=max(.00001,lr*.5);replay=min(2.,replay*1.5);reject+=1;continue
        if merit(m)>merit(best_m):best=tx.capture((model,),opt,rng,device);best_m=m
    tx.restore(best,(model,),opt,rng,device);return action,{'updates_attempted':BUDGET_BLOCKS*block,'rejections':reject}
def episode(seed,family,device,block):
    obs,(oe,ne)=make_episode(seed,family,device);model,opt,rng=warmup(obs,seed,device);snap=tx.capture((model,),opt,rng,device);anchor=correct(model,oe);before=metrics(model,oe,ne,anchor,'standard');out={}
    for policy in POLICIES:
        tx.restore(snap,(model,),opt,rng,device);action,details=investigate(model,opt,rng,obs,device,block) if policy=='ali' else control(model,opt,rng,obs,device,block,policy);out[policy]={'action':action,'exam':metrics(model,oe,ne,anchor,action),'details':details}
    return {'seed':seed,'family':family,'before':before,'policies':out}
def summarize(rows):
    def mean(v):return sum(v)/len(v) if v else 0.
    def agg(rr,p):return {'new':mean([r['policies'][p]['exam']['new'] for r in rr]),'old':mean([r['policies'][p]['exam']['old'] for r in rr]),'zero_loss':sum(r['policies'][p]['exam']['lost']==0 for r in rr),'n':len(rr)}
    by={f:{p:agg([r for r in rows if r['family']==f],p) for p in POLICIES} for f in FAMILIES};overall={p:agg(rows,p) for p in POLICIES}
    diagnosed=[r for r in rows if r['family'] in CAUSES];exact=sum(set(r['policies']['ali']['details']['hypotheses'])==CAUSES[r['family']] for r in diagnosed);fail=[r for r in rows if r['family'] not in ('healthy','unknown')];recovered=sum(r['policies']['ali']['exam']['new']>=.9 and r['policies']['ali']['exam']['lost']==0 for r in fail);healthy=[r for r in rows if r['family']=='healthy'];unknown=[r for r in rows if r['family']=='unknown']
    checks={'diagnosis_90':exact>=.9*len(diagnosed),'recovery_90':recovered>=.9*len(fail),'zero_old_loss':overall['ali']['zero_loss']==len(rows),'healthy_nonintervention':all(not r['policies']['ali']['details']['intervention_accepted'] for r in healthy),'unknown_abstention':all(r['policies']['ali']['details']['decision']=='abstain' for r in unknown),'advantage':overall['ali']['new']>max(overall[p]['new'] for p in POLICIES if p!='ali')+.02,'exact_rollback':all(r['policies']['ali']['details']['rollback_exact'] for r in rows)}
    return {'pass_all':all(checks.values()),'checks':checks,'diagnosed_exact':exact,'diagnosed_n':len(diagnosed),'recovered':recovered,'recovery_n':len(fail),'overall':overall,'by_family':by,'episodes':len(rows),'parameters':sum(p.numel() for p in Net().parameters())}
def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--device',default='cpu',choices=('cpu','cuda'));ap.add_argument('--run',type=Path,default=Path('runs/NEXUS-013DALI'));ap.add_argument('--seeds',type=int,default=8);ap.add_argument('--block',type=int,default=24);ap.add_argument('--seed',type=int,default=74123);ap.add_argument('--audit-only',action='store_true');args=ap.parse_args()
    if args.seeds<1 or args.block<1:ap.error('positive seeds and block required')
    if args.device=='cuda' and not torch.cuda.is_available():raise RuntimeError('CUDA requested but unavailable')
    torch.set_num_threads(1);device=torch.device(args.device)
    if args.audit_only:
        obs,_=make_episode(args.seed,'mixed',device);m,o,r=warmup(obs,args.seed,device);s=tx.capture((m,),o,r,device);update(m,o,obs,r,'combined',2);tx.restore(s,(m,),o,r,device);assert tx.identical(s,tx.capture((m,),o,r,device));print('ALI transaction audit PASS');return
    args.run.mkdir(parents=True,exist_ok=False);start=time.perf_counter();rows=[]
    for i in range(args.seeds):
        for j,f in enumerate(FAMILIES):
            row=episode(args.seed+i*100+j,f,device,args.block);rows.append(row);a=row['policies']['ali'];print(f'{i+1}/{args.seeds} {f}: {a["action"]} {a["exam"]["new"]:.3f} old lost={a["exam"]["lost"]}',flush=True)
    s=summarize(rows);s.update(device=args.device,block=args.block,seed=args.seed,seconds=time.perf_counter()-start,scope='synthetic controlled learning mechanisms; no TRIL semantic checkpoint or WordNet training')
    write_json(args.run/'episodes.json',rows);s['output_hashes']={'episodes.json':file_hash(args.run/'episodes.json')};write_json(args.run/'summary.json',s)
    zpath=args.run.parent/(args.run.name+'_report_'+str(time.time_ns())+'.zip');root=Path(__file__).resolve().parent
    with zipfile.ZipFile(zpath,'w',zipfile.ZIP_DEFLATED) as z:
        for p in args.run.iterdir():z.write(p,p.name)
        for n in ('nexus013dali.py','acl_controller.py','tests/test_nexus013dali.py','NEXUS-013DALI.md'):z.write(root/n,'source/'+n)
    print(json.dumps(s,indent=2));print('REPORT',zpath)
if __name__=='__main__':main()
