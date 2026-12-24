"""Single-trajectory continuation and bounded owner-run checkpoints."""

from collections import Counter
from pathlib import Path
import os
import random
import time

import torch

from cognition093 import PARENT,PARENT_SHA
from corpus091r3 import load,sha,write
from data092r1 import legacy_corpus
from fit091r3 import fingerprint,grads,memory_peak
from language093 import Translator,expanded,flatten,literal,supervised,tokens
from learner091r2 import stream
from study091r4 import rng,set_rng
from train092 import base_loss
from train092r1 import load_r1


VERSION='NEXUS-093'
STEPS=(128,256,512,1024,2048)


def parent(core):
    model,state=load_r1(PARENT,core,PARENT_SHA)
    if (state['arm'],state['step'])!=('C',512) or not state['optimizer']['state']:
        raise ValueError('Expected development-selected R1 C checkpoint at step 512')
    return model.eval()


def restore(path,core,expected=None):
    digest=sha(path)
    if digest!=path.with_suffix('.sha256').read_text(encoding='ascii').strip() or (expected and digest!=expected):
        raise ValueError(f'Checkpoint integrity mismatch: {path}')
    record=torch.load(path,map_location='cpu',weights_only=True)
    if record['version']!=VERSION or record['parent']!=PARENT_SHA:
        raise ValueError('Unexpected NEXUS-093 checkpoint ancestry')
    model=Translator(record['vocabulary'],core.engine.academy).to(core.rt.d)
    model.load_state_dict(record['weights'],strict=True)
    return model,record


def protected_copy(rows):
    return {word for row in rows for word in stream(row['operations']) if literal(word)}


def semantic_metrics(model,dev,study,replay):
    model.eval()
    if not isinstance(model,Translator):
        return dict(by_family={},forward=0,reverse=0,reverse_probes=[],
                    replay_exact=sum(model.propose(r['text'])==r['operations'] for r in replay),
                    replay_total=len(replay),communicative_interface='unavailable')
    score={}
    reverse=[]
    for row in dev:
        pred=model.hypotheses(row['text'])['frames']
        seen=score.setdefault(row['family'],[0,0])
        seen[0]+=pred==row['frames']
        seen[1]+=1
    for row in study:
        text=model.realize_frames(row['frames'])
        reconstructed=model.hypotheses(text,speaker='tril')['frames'] if text else []
        reverse.append(dict(text=text,target=row['frames'],correct=reconstructed==row['frames']))
    retained=sum(model.hypotheses(r['text'])['inventory']==r['operations'] for r in replay)
    return dict(by_family=score,forward=sum(x[0] for x in score.values()),
                reverse=sum(r['correct'] for r in reverse),reverse_probes=reverse,
                replay_exact=retained,replay_total=len(replay))


def fit(core,folder,prepared,args,emit):
    seal=load(prepared/'seal.json')['partitions']
    for name in ('study','development','reverse-development'):
        if sha(prepared/f'{name}.json')!=seal[name]['sha256']:
            raise ValueError(f'{name} seal mismatch')
    study=load(prepared/'study.json')
    dev=load(prepared/'development.json')
    data=legacy_corpus()
    replay=[*data['original'],*data['mechanical']]
    retained=[]
    for key in ('declaration','transition','composition','objective'):
        retained.extend([r for r in data['original'] if r['family']==key][:4])
    reverse_development=load(prepared/'reverse-development.json')
    old=parent(core)
    torch.manual_seed(args.seed)
    if core.rt.d.type=='cuda':
        torch.cuda.reset_peak_memory_stats(core.rt.d)
    start=0
    count=Counter()
    curves=[]
    selection=None
    best=None
    if args.resume:
        model,previous=restore(args.resume,core)
        if (previous['seal'],previous['seed'],previous['device'])!=(seal,args.seed,core.rt.d.type):
            raise ValueError('Resume configuration differs')
        start=previous['step']
        if args.updates<=start:
            raise ValueError('Resume budget must extend the saved step')
        count=Counter(previous['counts'])
        curves=previous['curves']
        best=tuple(previous['rank'])
        selection=previous.get('prior_selection')
        if previous.get('preferred'):
            selection=dict(path=str(args.resume),sha256=sha(args.resume),step=start)
    else:
        model=expanded(old,study,protected_copy(replay))
    original=fingerprint(model)
    # Expanding vocabulary changes embedding/output tensor sizes, so Adam moments start fresh.
    optimizer=torch.optim.AdamW(model.parameters(),lr=7e-4)
    if args.resume:
        optimizer.load_state_dict(previous['optimizer'])
        set_rng(previous['rng'],core.rt.d)
    write(folder/'baseline.json',dict(parent=semantic_metrics(old,dev,reverse_development,retained),
                                     initialized=semantic_metrics(model,dev,reverse_development,retained)))
    del old
    torch.use_deterministic_algorithms(True)
    groups={}
    for row in study:
        groups.setdefault(row['family'],[]).append(row)
    family_names=sorted(groups)
    cache={}
    changed_at=None
    stagnant=previous['stagnant'] if args.resume else 0
    best_progress=max((point['progress'] for point in curves),default=0)
    stop='budget'
    for step in range(start+1,args.updates+1):
        model.train()
        chooser=random.Random(args.seed+step)
        family=family_names[step%len(family_names)]
        row=chooser.choice(groups[family])
        raw=row['text']
        if row['speaker']=='tril':
            raw='TRIL: '+raw
        x,y=tokens(raw),flatten(row['frames'])
        optimizer.zero_grad(set_to_none=True)
        if raw not in cache:
            cache[raw]=model.context(raw).detach().cpu()
        forward=supervised(model,x,y,'@fwd',cache[raw].to(model.device))
        reverse=supervised(model,y,tokens(row['text']),'@rev',model.context(None))
        mixed=chooser.choice(replay)
        keep,receipt=base_loss(model,[mixed],{})
        loss=.40*forward+.30*reverse+.30*keep
        if not torch.isfinite(loss):
            raise RuntimeError(f'Nonfinite supervised loss at update {step}')
        loss.backward()
        norm=torch.nn.utils.clip_grad_norm_(model.parameters(),1.)
        optimizer.step()
        count[family]+=1
        count['replay.'+mixed['family']]+=1
        count['target_tokens']+=len(y)+len(tokens(row['text']))+2+receipt['target_tokens']
        if step==1 or step%32==0:
            emit('TRAIN',step=step,forward=float(forward.detach()),reverse=float(reverse.detach()),
                 replay=float(keep.detach()),gradient=float(norm),groups=grads(model),examples=dict(count))
        if step not in STEPS:
            continue
        details=semantic_metrics(model,dev,reverse_development,retained)
        rank=(details['forward']+details['reverse']+details['replay_exact'],details['forward'],details['reverse'])
        progress=details['forward']+details['reverse']
        if progress>best_progress:
            best_progress,stagnant=progress,0
        else:
            stagnant+=1
        preferred=best is None or rank>best
        if preferred:
            best=rank
        if changed_at is None and fingerprint(model)!=original:
            changed_at=step
        curves.append(dict(step=step,progress=progress,metrics=details,updates_observed=changed_at is not None))
        ck=folder/f'step-{step:04}.pt'
        with ck.open('xb') as handle:
            torch.save(dict(version=VERSION,parent=PARENT_SHA,vocabulary=model.vocab,weights=model.state_dict(),
                optimizer=optimizer.state_dict(),rng=rng(core.rt.d),step=step,seed=args.seed,device=core.rt.d.type,
                seal=seal,counts=dict(count),curves=curves,rank=best,preferred=preferred,prior_selection=selection,
                stagnant=stagnant),handle)
        digest=sha(ck)
        with ck.with_suffix('.sha256').open('x',encoding='ascii') as handle:
            handle.write(digest+'\n')
        if preferred:
            selection=dict(step=step,path=str(ck.resolve()),sha256=digest)
        emit('DEVELOPMENT',step=step,profile=details,preferred=preferred)
        if step>=512 and stagnant>=3:
            stop='no_forward_or_reverse_development_gain_at_three_milestones'
            emit('STOP',step=step,reason=stop)
            break
    if not core.unchanged():
        raise ValueError('Frozen historical cognition changed')
    return dict(status='TRAINED_DIAGNOSTIC',teacher_calls=0,steps=step,stop=stop,selection=selection,
                exposure=dict(count),curves=curves,first_verified_update=changed_at,exam=seal['exam']['sha256'],
                training_pid=os.getpid(),peak_process_bytes=memory_peak(),
                peak_cuda_bytes=torch.cuda.max_memory_allocated(core.rt.d) if core.rt.d.type=='cuda' else None)
