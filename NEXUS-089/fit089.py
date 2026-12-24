"""Matched progressive pilot with development-only model selection."""

import random
from collections import defaultdict

import torch

from encoder089 import (batch,binding_loss,decode,equivalence,graph_of,magnitude,native_loss,new_model)
from scoring089 import structural


ARMS=('A','B','C','D','L')
TRAINABLE=('B','C','D','L')
SEED=89071
WEIGHTS={'binding':1.,'equivalence':.45,'native':.65}
ACTIVE={'B':('binding',),'C':('binding','equivalence'),'D':('binding','equivalence','native'),
        'L':('binding',)}


def channel(arm):
    return 'ordered_lexical' if arm=='L' else 'contextual'


def model_states(runtime,rows):
    records=runtime.native.observe(rows)
    return {row['id']:dict(record,contextual=record['contextual'].to(runtime.rt.d),
                           ordered_lexical=record['ordered_lexical'].to(runtime.rt.d))
            for row,record in zip(rows,records,strict=True)}


def fit(runtime,study,study_refs,dev,dev_refs,out,max_updates,emit,write):
    material=model_states(runtime,[*study,*dev])
    refs={row['id']:row for row in study_refs}
    for row in (*study_refs,*dev_refs):
        if material[row['id']]['tokens']!=row['tokens']:
            raise ValueError(f'Academy tokenization mismatch at {row["id"]}')
    width=material[study[0]['id']]['contextual'].shape[-1]
    lexical_width=material[study[0]['id']]['ordered_lexical'].shape[-1]
    device=runtime.rt.d
    models={arm:new_model(lexical_width if arm=='L' else width,arm,SEED,device) for arm in ARMS}
    params={arm:sum(p.numel() for p in model.parameters()) for arm,model in models.items()}
    # B/C/D start with identical state dictionaries and consume identical batches.
    common=[list(models[a].state_dict().values()) for a in ('B','C','D')]
    if not all(torch.equal(x,y) and torch.equal(x,z) for x,y,z in zip(*common,strict=True)):
        raise RuntimeError('Matched initialization failed')
    del common
    opt={a:torch.optim.AdamW(models[a].parameters(),lr=.0014,weight_decay=.01) for a in TRAINABLE}
    grouped=defaultdict(list)
    for row in study_refs:
        grouped[row['group']].append(row['id'])
    by_stage={s:[name for name,ids in grouped.items() if refs[ids[0]]['stage']==s] for s in 'ABC'}
    rng=random.Random(SEED)
    best,history={},[]
    stage='A'
    emit('PILOT',dict(parameters=params,seed=SEED,device=str(device),precision='float32'))

    def save(arm,step):
        path=out/f'{arm}-{step:04d}.pt'
        with path.open('xb') as f:
            torch.save(dict(arm=arm,step=step,width=lexical_width if arm=='L' else width,
                            state=models[arm].state_dict(),
                            optimizer=opt[arm].state_dict() if arm in opt else None),f)
        return path.name

    def development(arm,step):
        model=models[arm].eval()
        predictions=[]
        with torch.no_grad():
            for offset in range(0,len(dev),12):
                group=dev[offset:offset+12]
                x,pad=batch([material[r['id']] for r in group],channel(arm),device)
                output=model(x,pad)
                for i,row in enumerate(group):
                    tokens=material[row['id']]['tokens']
                    graph=decode(output,i,len(tokens))
                    predictions.append(dict(id=row['id'],tokens=tokens,graph=graph))
        metrics=structural(predictions,dev_refs)
        references={r['id']:r for r in dev_refs}
        utterances={r['id']:r['text'] for r in dev}
        running=0
        for i,row in enumerate(predictions,1):
            target=graph_of(references[row['id']])
            exact=(row['graph']['nodes']==target['nodes'] and row['graph']['edges']==target['edges']
                   and not row['graph']['rejected'])
            running+=exact
            emit('DEVELOPMENT',dict(arm=arm,step=step,stage=stage,id=row['id'],text=utterances[row['id']],
                                    predicted=row['graph'],status='PASS' if exact else
                                    'UNRESOLVED' if not row['graph']['nodes'] else 'FAIL',
                                    running_exact=[running,i]))
        checkpoint=save(arm,step)
        score=(metrics['all']['exact'],metrics['unseen']['exact'],metrics['all']['binding_f1'],
               metrics['all']['equivalence_accuracy'],-step)
        if arm not in best or score>tuple(best[arm]['score']):
            best[arm]=dict(checkpoint=checkpoint,step=step,score=list(score),dev=metrics)
        emit('DEVELOPMENT_SUMMARY',dict(arm=arm,step=step,stage=stage,metrics=metrics,selected=best[arm]['step']))
        return metrics

    development('A',0)
    for arm in TRAINABLE:
        development(arm,0)
    for step in range(1,max_updates+1):
        current=rng.sample(by_stage[stage],3 if stage=='A' else 2)
        if stage!='A':
            pool=[name for s in 'ABC' if s<stage for name in by_stage[s]]
            current.append(rng.choice(pool))
        ids=[record for group in current for record in grouped[group]]
        samples=[material[i] for i in ids]
        labels=[refs[i] for i in ids]
        native_targets=runtime.teachers(labels)
        for arm in TRAINABLE:
            model=models[arm].train()
            x,pad=batch(samples,channel(arm),device)
            output=model(x,pad)
            losses={'binding':binding_loss(output,labels,pad)}
            if 'equivalence' in ACTIVE[arm]:
                losses['equivalence']=equivalence(output,labels)
            if 'native' in ACTIVE[arm]:
                losses['native']=native_loss(model,output,native_targets)
            parameters=tuple(model.parameters())
            norms={objective:magnitude(v,parameters) for objective,v in losses.items()}
            opt[arm].zero_grad(set_to_none=True)
            total=sum(WEIGHTS[k]*v for k,v in losses.items())
            if not torch.isfinite(total).item():
                raise FloatingPointError(f'Nonfinite pilot objective in {arm} at {step}')
            total.backward()
            combined=float(torch.nn.utils.clip_grad_norm_(parameters,2.0,error_if_nonfinite=True))
            opt[arm].step()
            emit('UPDATE',dict(arm=arm,stage=stage,step=step,total=float(total.detach()),
                               losses={k:float(v.detach()) for k,v in losses.items()},gradient_norms=norms,
                               weighted_gradient_norms={k:WEIGHTS[k]*v for k,v in norms.items()},
                               total_gradient_norm=combined,native_witnesses=len(native_targets)
                               if 'native' in losses else 0,batch_groups=current))
        if step%32:
            continue
        measured={arm:development(arm,step) for arm in TRAINABLE}
        history.append(dict(step=step,stage=stage,development=measured))
        previous=stage
        if stage=='A' and all(measured[a]['A']['atomic_f1']>=.70 for a in ('B','C','D')):
            stage='B'
        elif stage=='B' and all(measured[a]['B']['directed_f1']>=.70 and
                               measured[a]['A']['atomic_f1']>=.70 for a in ('B','C','D')):
            stage='C'
        if step==128 and max_updates==256:
            earlier=history[-2]['development']
            continuation=(previous=='C' and all(
                measured[a]['unseen']['exact']-earlier[a]['unseen']['exact']>=.02 and
                measured[a]['A']['atomic_f1']>=.70 and measured[a]['B']['directed_f1']>=.70
                for a in ('B','C','D')))
            emit('CONTINUATION',dict(step=step,approved_by_development=continuation))
            if not continuation:
                emit('CURRICULUM',dict(step=step,trained_stage=previous,next_stage=stage))
                break
        emit('CURRICULUM',dict(step=step,trained_stage=previous,next_stage=stage))
    if not runtime.unchanged():
        raise RuntimeError('Historical in-memory weights changed')
    write(out/'development.json',history)
    return dict(status='FIT_COMPLETE',parameters=params,initialization_seed=SEED,updates=step,
                stage_trained=history[-1]['stage'],selection=best,requested_budget=max_updates,
                matched_initializations=True,weights_unchanged=True)
