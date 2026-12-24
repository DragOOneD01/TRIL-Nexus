"""Train the residual head only, using verified educational occurrence receipts."""

import random
from collections import Counter

import torch
from head090 import RecoveryHead,prepared,losses
from history090 import evidence,lexicon


SEED=90089


def augmented(history):
    results=[]
    movable={'quantity','attribute','item','recipient'}
    for row in history:
        by_pos={p:k for k,p in row['bindings'].items() if k in movable}
        for i in sorted(by_pos):
            if i+1 not in by_pos:
                continue
            a,b=by_pos[i],by_pos[i+1]
            tokens=list(row['tokens'])
            tokens[i],tokens[i+1]=tokens[i+1],tokens[i]
            bind=dict(row['bindings'],**{a:i+1,b:i})
            results.append(dict(row,text=' '.join(tokens),tokens=tokens,bindings=bind,
                                source=row['source']+'/synthetic-occurrence-perturbation'))
            break
    return results


def observe(runtime,data):
    results=runtime.native.observe(data)
    if any(row['tokens']!=record['tokens'] for row,record in zip(data,results,strict=True)):
        raise ValueError('Historical witness tokenization differs from Academy')
    return [dict(row,contextual=result['contextual']) for row,result in zip(data,results,strict=True)]


def attach(runtime,mode,head,learned_lexicon,learned_shells):
    runtime.mode=mode
    runtime.head=head
    runtime.residual_lexicon=learned_lexicon if mode!='D' else {}
    runtime.residual_shells=learned_shells if mode!='D' else []


def grade_development(runtime,base,public,refs,baseline,emit,step):
    known={r['id']:r for r in refs}
    recovered=regressed=unsupported=0
    for row in public:
        ref=known[row['id']]
        result,_=runtime.interpret(row['text'],base)
        actual=result.get('native',{}).get('answer') if result['status']=='EXECUTED' else None
        expected=ref['answer']
        exact=(expected is not None and actual==expected and result.get('operations')==ref['operations'])
        prior=baseline[row['id']]
        recovered+=int(not prior and exact and ref['cohort']=='recovery')
        regressed+=int(prior and not exact)
        unsupported+=int(expected is None and actual is not None)
        emit('DEVELOPMENT',dict(step=step,id=row['id'],text=row['text'],status='PASS' if exact else result['status'],
                                result=result,running_recovered=recovered,running_regressed=regressed,
                                running_unsupported=unsupported))
    return dict(recovered=recovered,regressed=regressed,unsupported=unsupported)


def fit(runtime,base,public,refs,output,max_steps,emit,write,learned_shells):
    src=evidence()
    vocab=lexicon(src)
    data=observe(runtime,[*src,*augmented(src)])
    teach=Counter(row['source'].split('/')[0] for row in src)
    write(output/'education-receipt.json',dict(verified_by_source=dict(teach),
                                               synthetic_examples=len(data)-len(src),
                                               historical_087_exam_targets_used=False,
                                               sources=[r['source'] for r in src]))
    torch.manual_seed(SEED)
    width=data[0]['contextual'].shape[-1]
    head=RecoveryHead(width).to(runtime.rt.d)
    optimizer=torch.optim.AdamW(head.parameters(),lr=.0014,weight_decay=.005)
    def save(name,step):
        with (output/name).open('xb') as f:
            torch.save(dict(width=width,step=step,state=head.state_dict()),f)
    save('untrained.pt',0)
    emit('PILOT',dict(parameters=sum(p.numel() for p in head.parameters()),verified_sources=dict(teach),
                      synthetic_examples=len(data)-len(src),maximum=max_steps))
    rng=random.Random(SEED)
    refs_by_id={r['id']:r for r in refs}
    baseline={}
    attach(runtime,'A',None,vocab,learned_shells)
    for row in public:
        ref=refs_by_id[row['id']]
        result,_=runtime.interpret(row['text'],base)
        baseline[row['id']]=(ref['answer'] is not None and result['status']=='EXECUTED'
                             and result.get('operations')==ref['operations']
                             and result['native']['answer']==ref['answer'])
    history=[]
    best=None
    for step in range(1,max_steps+1):
        head.train()
        group=rng.sample(data,min(12,len(data)))
        x,z,op,pad,target,false=prepared(group,vocab,rng,runtime.rt.d)
        scores=head(x,z,op,pad)
        pointer,contrast,_=losses(scores,pad,target,false)
        params=tuple(head.parameters())
        def magnitude(v):
            values=torch.autograd.grad(v,params,retain_graph=True,allow_unused=True)
            return float(torch.stack([t.detach().square().sum() for t in values if t is not None]).sum().sqrt())
        separate=dict(pointer=magnitude(pointer),contrast=magnitude(.5*contrast))
        total=pointer+.5*contrast
        optimizer.zero_grad(set_to_none=True)
        total.backward()
        norm=torch.nn.utils.clip_grad_norm_(params,2.,error_if_nonfinite=True)
        optimizer.step()
        emit('UPDATE',dict(step=step,pointer=float(pointer.detach()),contrast=float(contrast.detach()),
                           total=float(total.detach()),weighted_gradients=separate,total_gradient=float(norm)))
        if step%32:
            continue
        head.eval()
        attach(runtime,'C',head,vocab,learned_shells)
        metrics=grade_development(runtime,base,public,refs,baseline,emit,step)
        name=f'recovery-{step:03}.pt'
        save(name,step)
        item=dict(step=step,checkpoint=name,**metrics)
        history.append(item)
        score=(item['regressed']==0,item['unsupported']==0,item['recovered'],-step)
        if best is None or score>tuple(best['score']):
            best=dict(item,score=list(score))
        if step==128 and max_steps==256:
            continued=(metrics['recovered']>history[-2]['recovered'] and
                       metrics['regressed']==metrics['unsupported']==0)
            emit('CONTINUATION',dict(step=step,approved_by_development=continued,metrics=metrics))
            if not continued:
                break
    if not runtime.unchanged():
        raise RuntimeError('Historical weights changed')
    write(output/'development.json',history)
    return dict(status='FIT_COMPLETE',best=best,steps=step,parameters=sum(p.numel() for p in head.parameters()),
                verified_sources=dict(teach),weights_unchanged=True)
