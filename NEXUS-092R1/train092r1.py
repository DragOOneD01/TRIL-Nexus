"""Adaptive continuation with paired examples, budgets and restart states."""

from collections import Counter
from copy import deepcopy
import csv
import os
from pathlib import Path
import time

import torch

from corpus091r3 import load, sha, write
from data092r1 import CORPUS_SHA, PARENT, PARENT_SHA, legacy_corpus
from fit091r3 import fingerprint, grads, memory_peak
from learner091r2 import Learner
from metrics092r1 import lexical_controls, measure, selection_key
from sampler092r1 import Curriculum, INITIAL, WINDOW, account, allocation, competency
from study091r4 import rng, set_rng
from train092 import BIND_WEIGHT, base_loss, binding_loss, restore as restore_parent


VERSION='NEXUS-092R1'
STEPS=(128,256,512,1024,2048,4096)


def parent(core):
    if sha(PARENT)!=PARENT_SHA:
        raise ValueError(f'Protected B checkpoint changed: {PARENT}')
    model,state=restore_parent(PARENT,core)
    if (state['step'],state['arm'],state['dataset_sha256'])!=(2048,'B',CORPUS_SHA):
        raise ValueError('The selected 092 checkpoint provenance differs')
    if not state['optimizer']['state']:
        raise ValueError('The common starting optimizer state is missing')
    return model,state


def load_r1(path,core,digest=None):
    receipt=path.with_suffix('.sha256').read_text(encoding='ascii').strip()
    if (digest is not None and digest!=receipt) or sha(path)!=receipt:
        raise ValueError(f'Checkpoint integrity mismatch: {path}')
    state=torch.load(path,map_location='cpu',weights_only=True)
    if state['version']!=VERSION or state['parent']!=PARENT_SHA:
        raise ValueError('Unexpected checkpoint lineage')
    model=Learner(state['vocabulary'],core.engine.academy).to(core.rt.d)
    model.load_state_dict(state['weights'],strict=True)
    return model,state


def checkpoint(path,arm,state,step,args,development_sha):
    model=state['model']
    with path.open('xb') as f:
        torch.save(dict(version=VERSION,parent=PARENT_SHA,development=development_sha,
            arm=arm,step=step,seed=args.seed,device=model.device.type,vocabulary=model.vocab,
            weights=model.state_dict(),optimizer=state['optimizer'].state_dict(),
            rng=state['rng'],counts=dict(state['exposure'])),f)
    digest=sha(path)
    with path.with_suffix('.sha256').open('x',encoding='ascii') as f:
        f.write(digest+'\n')
    return dict(path=str(path.resolve()),sha256=digest,step=step)


def gradient_inspection(model,rows,cache):
    """Tiny diagnostic on certified lessons. No optimizer or random state changes."""
    devices=[model.device.index if model.device.index is not None else torch.cuda.current_device()
             ] if model.device.type=='cuda' else []
    parameters=tuple(model.parameters())
    with torch.random.fork_rng(devices=devices):
        model.eval()
        short,_=base_loss(model,rows[:1],cache)
        long,_=base_loss(model,rows[1:],cache)
        left=torch.autograd.grad(short,parameters,allow_unused=True)
        right=torch.autograd.grad(long,parameters,allow_unused=True)
    pair=[(a,b) for a,b in zip(left,right,strict=True) if a is not None and b is not None]
    norm_a=sum(float(a.square().sum()) for a,_ in pair)**.5
    norm_b=sum(float(b.square().sum()) for _,b in pair)**.5
    return dict(replay_loss=float(short.detach()),composition_loss=float(long.detach()),
                replay_shared_norm=norm_a,composition_shared_norm=norm_b,
                cosine=sum(float((a*b).sum()) for a,b in pair)/(norm_a*norm_b) if norm_a*norm_b else None,
                scope='One certified objective versus one certified composition. Diagnostic only.')


def fit(core,base,args,folder,prepared,emit):
    seal=load(prepared/'seal.json')
    dev_path=prepared/'development.json'
    dev_sha=sha(dev_path)
    if dev_sha!=seal['partitions']['development']['sha256'] or seal['corpus']!=CORPUS_SHA:
        raise ValueError('Development or curriculum custody mismatch')
    dev=load(dev_path)
    data=legacy_corpus()
    rows=[*data['original'],*data['mechanical']]
    schedule=Curriculum(rows)
    if schedule.missing:
        raise ValueError(f'No eligible verified material for: {schedule.missing}')
    parents,ancestor=parent(core)
    parent_print=fingerprint(parents)
    study=[next(r for r in rows if competency(r)==key) for key in schedule.families]
    baseline=measure(parents,core,base,dev)
    write(folder/'parent-development.json',baseline)
    write(folder/'parent-study.json',measure(parents,core,base,study))
    if not args.resume and not (prepared/'declaration-factorial.json').is_file():
        lexical_controls(parents,core,base,folder)
    base_profile=baseline['profile']
    del parents

    start=0
    history=[]
    policy=dict(weights=INITIAL,regressed_from_start=[],weakest_prerequisite='operation_identity',stagnant_windows=0)
    previous=base_profile
    stagnant=0
    prior=None
    if args.resume:
        resume_path=args.resume/f'resume-{args.resume_step:04}.json' if args.resume_step else args.resume/'training.json'
        prior=load(resume_path)
        if (prior['version'],prior['seed'],prior['development'],prior['exam'])!=(
                VERSION,args.seed,dev_sha,seal['partitions']['exam']['sha256']):
            raise ValueError('Resume requires the original development/exam seals and seed')
        start=prior['updates']
        if start not in STEPS or args.updates<=start:
            raise ValueError('Resume requires a completed milestone below the new budget')
        policy,previous,stagnant=prior['policy'],prior['previous_profile'],prior['stagnant_windows']
        history=prior['history'] if args.resume_step else load(args.resume/'sampling-history.json')

    torch.manual_seed(args.seed)
    seed_rng=rng(core.rt.d)
    torch.use_deterministic_algorithms(True)
    if core.rt.d.type=='cuda':
        torch.cuda.reset_peak_memory_stats(core.rt.d)
    states={}
    for arm in 'ABC':
        inherited=prior['arms'][arm] if prior else None
        if inherited:
            last=inherited['curves'][-1]['checkpoint']
            model,old=load_r1(Path(last['path']),core,last['sha256'])
            if (old['step'],old['arm'],old['development'],old['device'])!=(start,arm,dev_sha,core.rt.d.type):
                raise ValueError('Resume checkpoint metadata differs')
        else:
            model,old=parent(core)
        optimizer=torch.optim.AdamW(model.parameters(),lr=ancestor['optimizer']['param_groups'][0]['lr'])
        optimizer.load_state_dict(deepcopy(old['optimizer']))
        states[arm]=dict(model=model,optimizer=optimizer,rng=old['rng'] if inherited else seed_rng,
                         exposure=Counter(old['counts']) if inherited else Counter(),seconds=0.,
                         curves=list(inherited['curves']) if inherited else [],
                         selected=inherited['selected'] if inherited else None,
                         best=tuple(inherited['score']) if inherited else None)
        (folder/arm).mkdir()
    cache={}
    for end in range(start+WINDOW,args.updates+1,WINDOW):
        control,adaptive,plan=schedule.window(args.seed,end,policy,previous)
        planned=dict(step=end,policy=policy,**plan)
        for arm,state in states.items():
            model,optimizer=state['model'],state['optimizer']
            set_rng(state['rng'],core.rt.d)
            started=time.monotonic()
            exposure=state['exposure']
            for step,batch in enumerate(control if arm=='A' else adaptive,end-WINDOW+1):
                model.train()
                optimizer.zero_grad(set_to_none=True)
                base_objective,parts=base_loss(model,batch,cache)
                penalty,positions=(binding_loss(model,batch,cache) if arm=='C'
                                   else (base_objective.new_zeros(()),0))
                loss=base_objective+BIND_WEIGHT*penalty
                if not torch.isfinite(loss):
                    raise ValueError(f'Nonfinite loss at {arm}/{step}')
                loss.backward()
                clipped=torch.nn.utils.clip_grad_norm_(model.parameters(),1.)
                optimizer.step()
                before=exposure['target_tokens']
                account(exposure,batch)
                exposure['binding_positions']+=positions
                if exposure['target_tokens']-before!=parts['target_tokens']:
                    raise ValueError('Planned and actual target-token counts differ')
                if step==1 or step%32==0:
                    emit('TRAIN',arm=arm,step=step,base_loss=float(base_objective.detach()),
                         binding_loss=float(penalty.detach()),gradient_norm=float(clipped),
                         gradient_groups=grads(model),examples=exposure['examples'],
                         source_tokens=exposure['source_tokens'],target_tokens=exposure['target_tokens'])
            state['rng']=rng(core.rt.d)
            state['seconds']+=time.monotonic()-started
        budgets={arm:dict(s['exposure']) for arm,s in states.items()}
        if len({(b['target_tokens'],b['examples']) for b in budgets.values()})!=1:
            raise ValueError('Experimental exposure mismatch')
        planned['cumulative_exposure']=budgets
        reports={}
        for arm,state in states.items():
            result=measure(state['model'],core,base,dev)
            reports[arm]=result
            write(folder/arm/f'development-{end:04}.json',result)
            if end in STEPS:
                pick=checkpoint(folder/arm/f'step-{end:04}.pt',arm,state,end,args,dev_sha)
                score=selection_key(result,base_profile)
                state['curves'].append(dict(step=end,score=score,checkpoint=pick,profile=result['profile'],
                                            exposure=budgets[arm],optimizer_seconds=state['seconds']))
                if state['best'] is None or score>state['best']:
                    state['selected'],state['best']=pick,score
            emit('DEVELOPMENT',arm=arm,step=end,profile=result['profile'])
        current=reports['B']['profile']
        candidate=allocation(previous,current,base_profile,stagnant)
        meaningful=set(candidate['gains'])&{'declaration','transition','add','sub','two','extended',
                                           'binding','objective_scope','context','reverse'}
        stagnant=0 if meaningful else stagnant+1
        policy=allocation(previous,current,base_profile,stagnant)
        planned['next_policy']=policy
        if stagnant>=3:
            protected=schedule.families['objective'][0]
            composition=schedule.families['extended'][0]
            inspections={arm:gradient_inspection(states[arm]['model'],[protected,composition],cache) for arm in 'ABC'}
            planned['stagnation_diagnosis']=dict(gradients=inspections,
                target_scope='Certified native training targets and existing bidirectional pointer marginalization.',
                operation_confusion=reports['B']['operation_by_position'],
                forced_free={k:current.get(k) for k in ('forced_operation','forced_argument','forced_sequence',
                                                       'operation_identity','entity','binding','termination')},
                decision='Reweight the weakest measured prerequisite. Maintain family and replay floors.')
            emit('STAGNATION',step=end,diagnosis=planned['stagnation_diagnosis'])
        history.append(planned)
        write(folder/f'window-{end:04}.json',planned)
        previous=current
        if end in STEPS:
            write(folder/f'resume-{end:04}.json',dict(version=VERSION,seed=args.seed,updates=end,
                development=dev_sha,exam=seal['partitions']['exam']['sha256'],policy=policy,
                previous_profile=previous,stagnant_windows=stagnant,history=history,
                arms={arm:dict(curves=state['curves'],selected=state['selected'],score=state['best'])
                      for arm,state in states.items()}))
    write(folder/'sampling-history.json',history)
    with (folder/'learning-curves.csv').open('x',encoding='utf-8',newline='') as stream:
        table=csv.writer(stream)
        table.writerow(('arm','updates','competency','correct','total','examples','source_tokens','target_tokens'))
        for arm,state in states.items():
            for point in state['curves']:
                exposure=point['exposure']
                for skill,(correct,total) in sorted(point['profile'].items()):
                    table.writerow((arm,point['step'],skill,correct,total,exposure['examples'],
                                    exposure['source_tokens'],exposure['target_tokens']))
    if not core.unchanged():
        raise ValueError('Frozen historical cognition changed')
    return dict(version=VERSION,status='TRAINED_DIAGNOSTIC',teacher_calls=0,updates=args.updates,
                optimizer_parent_step=2048,development=dev_sha,exam=seal['partitions']['exam']['sha256'],
                seed=args.seed,training_pid=os.getpid(), policy=policy,
                previous_profile=previous,stagnant_windows=stagnant,
                batch=2,peak_process_bytes=memory_peak(),
                peak_cuda_bytes=torch.cuda.max_memory_allocated(core.rt.d) if core.rt.d.type=='cuda' else None,
                arms={arm:dict(curves=s['curves'],selected=s['selected'],score=s['best'],
                               exposure=dict(s['exposure']),seconds=s['seconds'],
                               weights_changed=fingerprint(s['model'])!=parent_print)
                      for arm,s in states.items()})
