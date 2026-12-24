"""Matched progressive training with the existing R9 decoder and pointer head."""

from collections import Counter
from copy import deepcopy
from pathlib import Path
import random
import time

import torch

from corpus091r3 import load, sha, write
from diagnose091r4 import slots
from fit091r3 import fingerprint, grads, memory_peak
from learner091r2 import Learner, stream, tokens
from model091r4 import prepare, training_loss
from study091r4 import measure, restore as load_parent, rng, set_rng


ROOT=Path(__file__).resolve().parents[1]
PARENT=ROOT/'NEXUS-091R4/runs/pilot-v1/B/step-0256.pt'
PARENT_SHA='c3762a8f40722e1a752ab493822550614539cc9e717975004f0589ea213817cf'
STEPS=(128,256,512,1024,2048,4096)
BIND_WEIGHT=.35


def representation_positions(row):
    """Positions from authored clause provenance. No positions are used at inference."""
    pieces=row.get('pieces')
    if not pieces:
        return []
    length=0
    bounds=[]
    sources=tokens(row['text'])
    contextual='prior_text' in row
    for i,clause in enumerate(pieces):
        size=len(tokens(clause))
        bounds.append((length,length+size))
        length+=size+int(contextual and i<len(pieces)-1)
    if length!=len(sources):
        raise ValueError(f"Recorded clause boundaries differ: {row['id']}")
    proof=[]
    for position,(role,value,operation_index) in enumerate(slots(row['operations'])):
        if role=='op' or value=='@none':
            continue
        begin,end=bounds[row['clause_indices'][operation_index]]
        occurrences=[j+1 for j in range(begin,end) if sources[j]==value]
        if not occurrences and contextual and role=='owner':
            occurrences=[j+1 for left,right in bounds[:-1] for j in range(left,right) if sources[j]==value]
        if occurrences:
            proof.append((position,occurrences))
    return proof


def base_loss(model,batch,cache):
    ordinary=[r for r in batch if not r.get('reverse_text')]
    if len(ordinary)==len(batch):
        return training_loss(model,batch,cache,'A')
    losses=[]
    token_count=0
    if ordinary:
        value,logs=training_loss(model,ordinary,cache,'A')
        losses.append(value*len(ordinary))
        token_count+=logs['target_tokens']
    for row in batch:
        if not row.get('reverse_text'):
            continue
        formal=stream(row['operations'])
        context=cache.get(row['id'])
        if context is None:
            context=model.context(row['text']).detach().cpu()
            cache[row['id']]=context
        source=tokens(row['text'])
        response=tokens(row['reverse_text'])
        forward=model.loss(source,formal,'@fwd',context.to(model.device))
        backward=model.loss(formal,response,'@rev',model.context(None))
        losses.append((forward+backward)/2)
        token_count+=len(formal)+len(response)+2
    total=torch.stack(losses).sum()/len(batch)
    return total,dict(base=total,target_tokens=token_count)


def binding_loss(model,batch,cache):
    eligible=[(row,representation_positions(row)) for row in batch]
    eligible=[(row,p) for row,p in eligible if p]
    if not eligible:
        return model.net.word.weight.new_zeros(()),0
    dev=model.device
    devices=[dev.index if dev.index is not None else torch.cuda.current_device()] if dev.type=='cuda' else []
    # Keep B/C dropout streams aligned even when C has an additional objective.
    with torch.random.fork_rng(devices=devices):
        source=[tokens(row['text']) for row,_ in eligible]
        formal=[stream(row['operations']) for row,_ in eligible]
        contexts=[cache[row['id']].to(dev) for row,_ in eligible]
        _,_,_,logits,_,_=prepare(model,source,['@fwd']*len(source),contexts,formal)
    logp=logits.log_softmax(-1)
    count=len(model.vocab)
    parts=[]
    for i,(_,proof) in enumerate(eligible):
        parts.extend(-torch.logsumexp(logp[i,j,[count+p for p in occurrences]],0)
                     for j,occurrences in proof)
    return torch.stack(parts).mean(),len(parts)


def dimensions(report):
    r=Counter()
    by_position={}
    confusion=Counter()
    for row in report['cases']:
        gold=row['expected']
        got=row['predicted']
        for i,op in enumerate(gold):
            part=by_position.setdefault(i+1,Counter())
            actual=got[i] if i<len(got) else {}
            confusion[(i+1,op['op'],actual.get('op','missing'))]+=1
            part['operations']+=1
            part['operation_correct']+=actual.get('op')==op['op']
            part['operation_and_roles']+=actual==op
            roles=[field for field in ('owner','recipient','attribute','item','quantity') if field in op]
            part['arguments_exact']+=all(actual.get(field)==op[field] for field in roles)
            for field in roles:
                part[field+'_total']+=1
                part[field+'_correct']+=actual.get(field)==op[field]
        if len(gold)==2:
            r['two_total']+=1
            r['two_exact']+=got==gold
            r['binding_exact']+=len(got)==2 and all(
                {k:v for k,v in a.items() if k!='op'}=={k:v for k,v in b.items() if k!='op'}
                for a,b in zip(got,gold))
    return dict(by_position={str(k):dict(v) for k,v in by_position.items()},two=dict(r),
                operation_confusion=[dict(position=i,expected=a,predicted=b,count=count)
                                     for (i,a,b),count in sorted(confusion.items())])


def score(report):
    family=report['family']
    return (sum(family.get(f,{}).get('exact',0) for f in ('two','extended','objective','context')),
            report['dimensions']['two'].get('binding_exact',0),
            report['total'].get('objective_recalled',0), report['total'].get('exact',0))


def measured(model,core,base,data):
    report=measure(model,core,base,data)
    report['dimensions']=dimensions(report)
    return report


def restore(path,core):
    if sha(path)!=path.with_suffix('.sha256').read_text(encoding='ascii').strip():
        raise ValueError(f'Checkpoint hash mismatch: {path}')
    record=torch.load(path,map_location='cpu',weights_only=True)
    if record.get('version')!='NEXUS-092':
        raise ValueError('Checkpoint is outside NEXUS-092')
    model=Learner(record['vocabulary'],core.engine.academy).to(core.rt.d)
    model.load_state_dict(record['weights'],strict=True)
    return model,record


def save(path,arm,info,seed,data_sha,schedule):
    model=info['model']
    with path.open('xb') as f:
        torch.save(dict(version='NEXUS-092',arm=arm,step=info['step'],seed=seed,device=model.device.type,
            vocabulary=model.vocab,weights=model.state_dict(),optimizer=info['opt'].state_dict(),
            rng=info['rng'], counts=dict(info['exposure']),parent=PARENT_SHA,dataset_sha256=data_sha,
            schedule=schedule,level=info['level'],streak=info['streak']),f)
    digest=sha(path)
    with path.with_suffix('.sha256').open('x',encoding='ascii') as f:
        f.write(digest+'\n')
    return digest


def sample(rows,seed,step):
    # Common replay source and seed. B/C share exactly the same order.
    return random.Random(seed+step).choices(rows,k=2)


def stage_ready(report,level):
    buckets={1:('declaration','transition'),2:('two',),3:('two',),4:('extended',),
             5:('objective',),6:('context',)}
    families=[report['family'].get(name,{}) for name in buckets[level]]
    total=sum(group.get('total',0) for group in families)
    exact=sum(group.get('exact',0) for group in families)
    if level==2:
        matched=report['dimensions']['two']
        return matched.get('two_total',0)>0 and matched['binding_exact']/matched['two_total']>=.65
    return total>0 and exact/total>=.65


def training(core,base,args,folder,prepared,emit):
    source=prepared/'curriculum.json'
    data_sha=sha(source)
    if data_sha!=load(prepared/'curriculum-manifest.json')['sha256']:
        raise ValueError('Prepared curriculum differs from its manifest')
    dev_path=prepared/'development.json'
    if sha(dev_path)!=load(prepared/'split-seal.json')['development']:
        raise ValueError('Development partition seal mismatch')
    data=load(source)
    original=data['original']
    mechanical=data['mechanical']
    dev=load(dev_path)
    if sha(PARENT)!=PARENT_SHA:
        raise ValueError('Selected 091R4 B checkpoint differs from the expected reference')
    initial,parent=load_parent(PARENT,core)
    initial_hash=fingerprint(initial)
    study = [next(row for row in original if row['family']==family)
             for family in ('declaration','transition','objective','composition')]
    study += [next(row for row in mechanical if row['level']==level) for level in range(2,7)]
    baseline=measured(initial,core,base,dev)
    write(folder/'development-baseline.json',baseline)
    write(folder/'design.json',dict(parent=PARENT_SHA,weights_before=initial_hash,corpus=data_sha,
        seed=args.seed,base_control='091R4 original mixed inventory loss and restored AdamW',
        bracket={'A':'all original rows','B':'progressive same base with recombinations and replay',
                 'C':'same paired progression and replay, occurrence loss'},
        common_batch=2,binding_weight=BIND_WEIGHT,levels_gated_on_B_development=True,
        learning_rate=parent['optimizer']['param_groups'][0]['lr']))
    del initial
    torch.manual_seed(args.seed)
    seed_rng=rng(core.rt.d)
    states={}
    schedule=[]
    start=0
    if args.resume:
        previous=load(args.resume/'training.json')
        if previous['dataset']!=data_sha or previous['seed']!=args.seed or previous['stop']!='budget':
            raise ValueError('Resume requires the same released corpus and completed stage')
        start=previous['updates']
        schedule=list(load(args.resume/'progression.json'))
    for arm in 'ABC':
        if args.resume:
            model,old=restore(args.resume/arm/f'step-{start:04}.pt',core)
            if old['dataset_sha256']!=data_sha or old['seed']!=args.seed or old['device']!=core.rt.d.type:
                raise ValueError('Resume checkpoint differs from the requested setup')
            state_rng,exposure=old['rng'],Counter(old['counts'])
            opt_state=old['optimizer']
            prior=previous['arms'][arm]
        else:
            model,_=load_parent(PARENT,core)
            opt_state=parent['optimizer']
            state_rng,exposure=seed_rng,Counter()
            prior=None
        optimizer=torch.optim.AdamW(model.parameters(),lr=parent['optimizer']['param_groups'][0]['lr'])
        optimizer.load_state_dict(deepcopy(opt_state))
        states[arm]=dict(model=model,opt=optimizer,rng=state_rng,step=start,exposure=exposure,
          level=old['level'] if args.resume else 1,streak=old['streak'] if args.resume else 0,
          curves=list(prior['curves']) if prior else [],selected=prior['selected'] if prior else None,
          best=tuple(prior['score']) if prior else None, seconds=0.)
        (folder/arm).mkdir(exist_ok=False)
    if args.updates<=start:
        raise ValueError('Update budget must extend the checkpoint')
    torch.use_deterministic_algorithms(True)
    if core.rt.d.type=='cuda':
        torch.cuda.reset_peak_memory_stats(core.rt.d)
    cache={}
    reached=start
    stop='budget'
    level=states['B']['level']
    streak=states['B']['streak']
    for end in range(start+64,args.updates+1,64):
        if end>2048 and states['B']['curves'] and not any(
            len(st['curves'])>=2 and tuple(st['curves'][-1]['score'])>tuple(st['curves'][-2]['score'])
            for st in states.values()
        ):
            stop='no_development_gain_to_authorize_4096'
            break
        progressive=([r for r in original if len(r['operations'])==1] if level==1 else
                     [r for r in mechanical if r['level']==level])
        replay=original+[r for r in mechanical if r['level']<level]
        schedule.append(dict(from_step=end-63,to_step=end,level=level,replay='one example per update'))
        for arm,info in states.items():
            path=folder/arm
            model=info['model']
            optimizer=info['opt']
            set_rng(info['rng'],core.rt.d)
            started=time.monotonic()
            for step in range(end-63,end+1):
                model.train()
                optimizer.zero_grad(set_to_none=True)
                if arm=='A':
                    batch=sample(original,args.seed,step)
                else:
                    batch=[sample(replay,args.seed,step)[0],sample(progressive,args.seed+19,step)[1]]
                objective,parts=base_loss(model,batch,cache)
                auxiliary,positions=binding_loss(model,batch,cache) if arm=='C' else (objective.new_zeros(()),0)
                loss=objective+BIND_WEIGHT*auxiliary
                if not torch.isfinite(loss):
                    raise RuntimeError(f'Nonfinite loss in {arm} at step {step}')
                loss.backward()
                gradient=grads(model) if step==1 or step%32==0 else None
                torch.nn.utils.clip_grad_norm_(model.parameters(),1.)
                optimizer.step()
                exposure=info['exposure']
                exposure['examples']+=len(batch)
                exposure['target_tokens']+=parts['target_tokens']
                exposure['binding_positions']+=positions
                exposure.update('level_'+str(r.get('level','original')) for r in batch)
                if step==1 or step%32==0:
                    emit('TRAIN',arm=arm,step=step,level=level,loss=float(loss.detach()),
                         binding=float(auxiliary.detach()),exposure=dict(exposure),gradients=gradient)
            info['rng']=rng(core.rt.d)
            info['step']=end
            info['seconds']+=time.monotonic()-started
        if end in STEPS:
            snapshots={}
            for arm,info in states.items():
                path=folder/arm
                model=info['model']
                diagnostic=measured(model,core,base,dev)
                study_result=measured(model,core,base,study)
                snapshots[arm]=diagnostic
                write(path/f'development-{end:04}.json',diagnostic)
                write(path/f'study-{end:04}.json',study_result)
            passed=stage_ready(snapshots['B'],level)
            streak=streak+1 if passed else 0
            if streak>=2 and level<6:
                level,streak=level+1,0
            for arm,info in states.items():
                info.update(level=level,streak=streak)
                path=folder/arm
                checkpoint=path/f'step-{end:04}.pt'
                digest=save(checkpoint,arm,info,args.seed,data_sha,schedule)
                assessed=snapshots[arm]
                metric=score(assessed)
                info['curves'].append(dict(step=end,score=metric,metrics=assessed['total'],
                    checkpoint=str(checkpoint.resolve()),sha256=digest,exposure=dict(info['exposure'])))
                if info['best'] is None or metric>info['best']:
                    info['best']=metric
                    info['selected']=dict(path=str(checkpoint.resolve()),sha256=digest,step=end)
                emit('DEVELOPMENT',arm=arm,step=end,metrics=assessed['total'],
                     level_next=level,level_stable=passed,selected=info['selected']['step'])
        else:
            # Intermediate readings are for level progression only, never for model selection.
            gate=measured(states['B']['model'],core,base,dev)
            streak=streak+1 if stage_ready(gate,level) else 0
            if streak>=2 and level<6:
                level,streak=level+1,0
            emit('STAGE',step=end,level_next=level,streak=streak)
        reached=end
    write(folder/'progression.json',schedule)
    result={arm:dict(curves=st['curves'],selected=st['selected'],score=st['best'],exposure=dict(st['exposure']),
                     seconds=st['seconds'],weight_sha256=fingerprint(st['model']),
                     weights_changed=fingerprint(st['model'])!=initial_hash)
            for arm,st in states.items()}
    if not core.unchanged():
        raise RuntimeError('Frozen historical cognition changed')
    return dict(status='TRAINED_DIAGNOSTIC',teacher_calls=0,updates=reached,seed=args.seed,dataset=data_sha,
        stop=stop,final_level=level,arms=result,peak_process_bytes=memory_peak(),
        peak_cuda_bytes=torch.cuda.max_memory_allocated(core.rt.d) if core.rt.d.type=='cuda' else None)
