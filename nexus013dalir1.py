"""ALI-R1: recursive recovery of learning side effects on independent synthetic episodes.
No exam labels or inputs are passed into the investigator. No architecture growth.
"""
import argparse, json, time, zipfile
from pathlib import Path
import torch
import torch.nn.functional as F
import nexus013dali as ali
import acl_controller as tx
from nexus.checkpoint import write_json, file_hash

MODES=('targeted','projected','recursive','combined_repair')
POLICIES=ali.POLICIES+MODES

def project(g,h):
    """One-sided PCGrad: protect old objective against new gradient conflict."""
    dot=torch.dot(g,h);den=torch.dot(h,h)
    return g-dot/den.clamp_min(1e-12)*h if dot<0 and den>1e-12 else g

@torch.no_grad()
def teacher_data(model,obs):
    model.eval();x=obs.old_train.x;logits=model(x).detach();mask=logits.argmax(1).eq(obs.old_train.y)
    return logits,mask

def flat(gs):return torch.cat([g.reshape(-1) for g in gs])

def repair_update(model,opt,rng,obs,teacher,action,steps,kind,lr=.002,replay=1.):
    audit,view,_,_=ali.options(action);ref,known=teacher;params=tuple(model.parameters());cos=[];conflicts=0;targeted=(kind in ('targeted','both'));projection=(kind in ('projected','both'))
    for group in opt.param_groups:group['lr']=lr
    model.train()
    for _ in range(steps):
        x,y=ali.take(obs.audit if audit else obs.new_train,rng,view=view)
        # Only old TRAIN inputs and baseline predictions. Prioritize actual lost and drifting points.
        with torch.no_grad():
            cur=model(obs.old_train.x);lost=known&cur.argmax(1).ne(obs.old_train.y)
            drift=(cur[:,1]-cur[:,0]-(ref[:,1]-ref[:,0])).abs();margin=(ref[:,1]-ref[:,0]).abs()
            score=8*lost.float()+drift/(.2+margin);score=score.masked_fill(~known,-1.)
            hard=score.argsort(descending=True)[:64].tolist()
        ids=rng.choices(range(len(ref)),k=32)+(rng.choices(hard,k=32) if targeted else rng.choices(range(len(ref)),k=32))
        idx=torch.tensor(ids,device=x.device);out=model(obs.old_train.x[idx]);r=ref[idx]
        # Distill logit differences, including near-boundary old points, plus label replay.
        old=F.cross_entropy(out,obs.old_train.y[idx])+ .5*F.mse_loss(out[:,1]-out[:,0],r[:,1]-r[:,0])
        new=F.cross_entropy(model(x),y)
        gn=flat(torch.autograd.grad(new,params));go=flat(torch.autograd.grad(old,params));dot=torch.dot(gn,go)
        cos.append(float(F.cosine_similarity(gn,go,dim=0)));conflicts+=int(dot<0)
        g=(project(gn,go) if projection else gn)+replay*go
        opt.zero_grad(set_to_none=True);offset=0
        for p in params:p.grad=g[offset:offset+p.numel()].reshape_as(p).clone();offset+=p.numel()
        torch.nn.utils.clip_grad_norm_(params,1.);opt.step()
    return {'steps':steps,'conflicts':conflicts,'mean_cosine':sum(cos)/max(1,len(cos)),'kind':kind,'lr':lr,'replay':replay}

def quality(m):
    # Strict mastery gate, then prioritize safety while retaining the high-learning candidate for repair.
    return (int(m['lost']==0 and m['new']>=.90),m['new']-3*m['loss_rate'],m['new'])

def repair_investigator(model,opt,rng,obs,device,block,mode):
    start=tx.capture((model,),opt,rng,device);anchor=ali.correct(model,obs.old_diag);ca=ali.correct(model,obs.old_confirm);teacher=teacher_data(model,obs);ev=ali.grad_evidence(model,obs)
    exact=True;used=0;probes={};archive=[];trace=[]
    def restore(s):
        nonlocal exact
        tx.restore(s,(model,),opt,rng,device);exact &= tx.identical(s,tx.capture((model,),opt,rng,device))
    def save(action,stage):
        m=ali.metrics(model,obs.old_diag,obs.new_diag,anchor,action);s=tx.capture((model,),opt,rng,device);archive.append((m,s,action,stage));return m,s
    initial=ali.metrics(model,obs.old_diag,obs.new_diag,anchor,'standard');archive.append((initial,start,'standard','initial'))
    # Six diagnostic probes; combined fixed control spends these updates on actual training instead.
    if mode=='combined_repair':
        action='combined';hyp=[]
        for _ in range(12):
            ali.update(model,opt,obs,rng,action,block);used+=block;save(action,'long')
    else:
        for a in ali.PROBES:
            restore(start);ali.update(model,opt,obs,rng,a,block);used+=block;probes[a]=ali.metrics(model,obs.old_diag,obs.new_diag,anchor,a)
        hyp=ali.assess(probes,ev)
        # Evidence identifies which interventions are worth a long trial; no family or exam passed in.
        noise=ev['audit_disagreement']>=.20;missing=ev['view_difference']>0
        action='combined' if noise and missing else 'audit_replay' if noise else 'view_replay' if missing else 'replay'
        restore(start)
        for _ in range(6):
            ali.update(model,opt,obs,rng,action,block);used+=block;save(action,'long')
        if not noise and not missing and probes['standard']['new']<.85 and max(x[0]['new'] for x in archive)>=.9 and 'interference' not in hyp:hyp.append('interference')
    # Preserve the strongest new learner, even if its old knowledge is degraded.
    current=max(archive[1:],key=lambda x:(x[0]['new']-x[0]['loss_rate']*.5,x[0]['new']));pre=current[0]
    for i in range(4):
        parent=current;children=[]
        adaptive_weight=2. if parent[0]['lost'] else .5 if parent[0]['new']<.9 else 1.
        adaptive_lr=.002/(1+.25*i)
        kinds=('targeted','projected') if mode=='recursive' else (('both','both') if mode=='combined_repair' else (mode,mode))
        # Two reversible equal-length interventions per round. Different strengths for fixed methods.
        for j,kind in enumerate(kinds):
            restore(parent[1]);lr=(.002 if j==0 else .001)/(1+.25*i);weight=(1. if j==0 else 2.)
            if mode=='recursive':lr,weight=adaptive_lr,adaptive_weight
            stat=repair_update(model,opt,rng,obs,teacher,parent[2],block,kind,lr,weight);used+=block
            m,s=save(parent[2],f'repair_{i}_{j}');children.append((m,s,parent[2],f'repair_{i}_{j}'));trace.append({'round':i,'branch':j,'parent':parent[0],'result':m,**stat})
        # Keep exploring from the best repair child if it improves the joint objective; otherwise rollback.
        current=max([parent]+children,key=lambda x:quality(x[0]))
        for entry in trace[-2:]:entry['selected_as_next_parent']=current[3]==f"repair_{i}_{entry['branch']}";entry['parent_retained']=current is parent
    assert used==ali.BUDGET_BLOCKS*block,(used,block)
    # Model selection on diagnostic set only, confirm once, exam never used in selection.
    healthy_evidence=initial['new']>=.90 and ev['audit_disagreement']<.20 and ev['view_difference']==0 and not hyp
    chosen=archive[0] if healthy_evidence and mode!='combined_repair' else max(archive,key=lambda x:quality(x[0]))
    restore(chosen[1]);c=ali.metrics(model,obs.old_confirm,obs.new_confirm,ca,chosen[2])
    commit=c['lost']==0 and c['new']>=.65
    if not commit:restore(start)
    final_action=chosen[2] if commit else 'standard'
    return final_action,{'hypotheses':hyp,'evidence':ev,'probes':probes,'proposal':action,'before_repair_dev':pre,'selected_dev':chosen[0],'selected_stage':chosen[3],'confirmation':c,'commit':commit,'decision':'intervene' if commit and chosen[3]!='initial' else 'continue' if commit else 'abstain','initial_state_retained':tx.identical(start,tx.capture((model,),opt,rng,device)),'rollback_exact':bool(exact),'updates_attempted':used,'repair_trace':trace,'natural_recovery_dev':chosen[3].startswith('repair') and chosen[0]['lost']<pre['lost'] and chosen[0]['new']>=pre['new']-.02}

def episode(seed,family,device,block):
    obs,(oe,ne)=ali.make_episode(seed,family,device);m,o,r=ali.warmup(obs,seed,device);s=tx.capture((m,),o,r,device);anchor=ali.correct(m,oe);before=ali.metrics(m,oe,ne,anchor,'standard');out={}
    for policy in POLICIES:
        tx.restore(s,(m,),o,r,device)
        if policy=='ali':action,details=ali.investigate(m,o,r,obs,device,block)
        elif policy in MODES:action,details=repair_investigator(m,o,r,obs,device,block,policy)
        else:action,details=ali.control(m,o,r,obs,device,block,policy)
        out[policy]={'action':action,'exam':ali.metrics(m,oe,ne,anchor,action),'details':details}
    return {'seed':seed,'family':family,'before':before,'policies':out}

def summarize(rows):
    def agg(rr,p):
        es=[r['policies'][p]['exam'] for r in rr];n=len(es)
        return {'n':n,'new':sum(e['new'] for e in es)/max(1,n),'old':sum(e['old'] for e in es)/max(1,n),'lost':sum(e['lost'] for e in es),'zero_loss':sum(e['lost']==0 for e in es),'mastered':sum(e['new']>=.9 and e['lost']==0 for e in es)}
    overall={p:agg(rows,p) for p in POLICIES};by={f:{p:agg([r for r in rows if r['family']==f],p) for p in POLICIES} for f in ali.FAMILIES}
    fails=[r for r in rows if r['family'] not in ('healthy','unknown')];known=[r for r in rows if r['family'] in ali.CAUSES];unknown=[r for r in rows if r['family']=='unknown'];healthy=[r for r in rows if r['family']=='healthy'];p='recursive';a=agg(fails,p);diagnosed=sum(set(r['policies'][p]['details']['hypotheses'])==ali.CAUSES[r['family']] for r in known)
    checks={'diagnosis_90':diagnosed>=.9*len(known),'recovery_90':a['mastered']>=.9*len(fails),'zero_old_loss':overall[p]['zero_loss']==len(rows),'healthy_nonintervention':all(r['policies'][p]['details']['initial_state_retained'] for r in healthy),'unknown_abstention':all(r['policies'][p]['details']['decision']=='abstain' for r in unknown),'advantage':a['mastered']>max(agg(fails,q)['mastered'] for q in POLICIES if q!=p),'exact_rollback':all(r['policies'][p]['details']['rollback_exact'] for r in rows),'natural_repair':any(r['policies'][p]['details']['natural_recovery_dev'] and r['policies'][p]['exam']['new']>=.9 and r['policies'][p]['exam']['lost']==0 for r in fails)}
    return {'pass_all':all(checks.values()),'checks':checks,'diagnosed_exact':diagnosed,'diagnosed_n':len(known),'recovered':a['mastered'],'recovery_n':len(fails),'overall':overall,'by_family':by,'problem_only':{q:agg(fails,q) for q in POLICIES},'episodes':len(rows),'parameters':sum(p.numel() for p in ali.Net().parameters())}

def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--device',default='cpu',choices=('cpu','cuda'));ap.add_argument('--run',type=Path,default=Path('runs/NEXUS-013DALIR1'));ap.add_argument('--seeds',type=int,default=8);ap.add_argument('--block',type=int,default=24);ap.add_argument('--seed',type=int,default=130003);ap.add_argument('--audit-only',action='store_true');args=ap.parse_args()
    if args.seeds<1 or args.block<1:ap.error('positive seeds and block required')
    if args.device=='cuda' and not torch.cuda.is_available():raise RuntimeError('CUDA requested but unavailable')
    torch.set_num_threads(1);device=torch.device(args.device)
    if args.audit_only:
        obs,_=ali.make_episode(args.seed,'mixed',device);m,o,r=ali.warmup(obs,args.seed,device);s=tx.capture((m,),o,r,device);t=teacher_data(m,obs);repair_update(m,o,r,obs,t,'combined',2,'both');end=tx.capture((m,),o,r,device);tx.restore(s,(m,),o,r,device);assert tx.identical(s,tx.capture((m,),o,r,device));repair_update(m,o,r,obs,t,'combined',2,'both');assert tx.identical(end,tx.capture((m,),o,r,device));print('ALI-R1 transaction audit PASS');return
    args.run.mkdir(parents=True,exist_ok=False);start=time.perf_counter();rows=[]
    for i in range(args.seeds):
        for j,f in enumerate(ali.FAMILIES):
            row=episode(args.seed+i*100+j,f,device,args.block);rows.append(row);a=row['policies']['recursive'];print(f'{i+1}/{args.seeds} {f}: {a["action"]} {a["exam"]["new"]:.3f} old lost={a["exam"]["lost"]}',flush=True)
    s=summarize(rows);s.update(device=args.device,block=args.block,seed=args.seed,seconds=time.perf_counter()-start,scope='synthetic controlled learning; no semantic TRIL checkpoint',updates_per_policy=20*args.block)
    write_json(args.run/'episodes.json',rows);s['output_hashes']={'episodes.json':file_hash(args.run/'episodes.json')};root=Path(__file__).resolve().parent;names=('nexus013dalir1.py','nexus013dali.py','acl_controller.py','nexus/checkpoint.py','tests/test_nexus013dalir1.py','NEXUS-013DALIR1.md');s['source_hashes']={n:file_hash(root/n) for n in names};write_json(args.run/'summary.json',s)
    zpath=args.run.parent/(args.run.name+'_report_'+str(time.time_ns())+'.zip')
    with zipfile.ZipFile(zpath,'w',zipfile.ZIP_DEFLATED) as z:
        for p in args.run.iterdir():z.write(p,p.name)
        for n in names:z.write(root/n,'source/'+n)
    print(json.dumps(s,indent=2));print('REPORT',zpath)
if __name__=='__main__':main()
