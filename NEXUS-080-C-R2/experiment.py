"""Training, consequence feedback and evaluation for the bounded decoder."""
from collections import Counter, defaultdict
from copy import deepcopy
import json
import random
import time

import torch
from torch.nn import functional as F

import decoder as d
import curriculum


def canonical(plan):
    if plan is None:
        return None
    data=deepcopy(plan)
    for group in data['groups']:
        group.pop('positions',None)
        if group.get('multiplicity')==1:
            group.pop('multiplicity')
    for event in data['events']:
        event.pop('occurrence',None)
        event.pop('quantity_position',None)
    return data


def model_for(cognitive):
    academy=cognitive.engine.academy.model
    width=academy.norm2.normalized_shape[0]
    native_width=cognitive.rt.r6.token.weight.shape[-1]
    return d.Decoder(width,native_width).to(cognitive.rt.d)


def consequence(result,example,witness,mode):
    """The feedback channel contains observed outcomes and mismatch evidence only."""
    active=result.get('status')=='EXECUTED'
    has_observation=witness is not None
    delta=0.
    mismatch=0.
    if active and has_observation:
        delta=max(-3.,min(3.,(witness['answer']-result['answer'])/16))
        actual=result.get('snapshots',[])
        viewed=witness.get('snapshots')
        if viewed:
            mismatch=float(actual!=viewed)
    evidence=[1.,float(active),float(has_observation),delta,mismatch,
              float(active and has_observation and delta==0),float(not example),
              float(active and has_observation and (delta!=0 or mismatch))]
    return evidence if mode not in ('off','single') else [0.]*8


def prepared(cognitive,text):
    return d.encode_context(cognitive.engine,[text])


def infer(model,cognitive,text,*,use_memory=False,scope='',feedback='on',witness=None,perturb=False):
    memory=cognitive.memory_evidence(text,scope) if use_memory else dict(tensor=[0.]*5,action_refs=[],relation_refs=[])
    try:
        words,hidden,pad=prepared(cognitive,text)
    except ValueError as exc:
        return dict(text=text,plan=None,execution=cognitive.run(None),reason=str(exc),memory=memory)
    mem=torch.tensor([memory['tensor']],device=hidden.device,dtype=hidden.dtype)

    def decode(signal,single=False):
        candidates=[]
        for code,score in model.beam(words[0],hidden,pad,cognitive.rt.r6,signal=signal,mem=mem,single=single):
            plan=d.to_plan(code,words[0])
            result=cognitive.run(plan)
            candidates.append(dict(code=code,score=score,plan=plan,execution=result))
        return candidates

    initial=decode(None,single=feedback=='single')
    if perturb:
        # Perturb the actual model proposal, never the evaluator fixture.
        eligible=next((x for x in initial if x['plan'] and len(x['plan']['groups'])==2
                       and x['plan']['events']),None)
        if eligible:
            altered=deepcopy(eligible['plan'])
            altered['events'][0]['target']=1-altered['events'][0]['target']
            initial=[dict(code=eligible['code'],score=eligible['score'],plan=altered,
                          execution=cognitive.run(altered),injected='first action argument')]
    first=next((x for x in initial if x['execution']['status']=='EXECUTED'),None)
    previous=first['execution'] if first else cognitive.run(None)
    # A true observed contradiction enters the next decode before its semantic
    # decisions. Gold plans, slot indices and constructed repairs never enter it.
    observed=witness if feedback in ('on','shuffled') else None
    signal=consequence(previous,first,observed,feedback)
    proposed=decode(torch.tensor([signal],device=hidden.device,dtype=hidden.dtype)) if feedback not in ('off','single') else initial
    supported=[x for x in proposed if x['execution']['status']=='EXECUTED']
    if witness is not None and feedback=='on':
        supported=[x for x in supported if x['execution']['answer']==witness['answer'] and
                   (not witness.get('snapshots') or x['execution']['snapshots']==witness['snapshots'])]
    best=supported[0] if supported else None
    disputed=best is not None and any(x['execution']['answer']!=best['execution']['answer'] and
                                   abs(x['score']-best['score'])<.08 for x in supported[1:])
    if disputed:
        best=None
    return dict(text=text,memory=memory,initial=initial,revised=proposed,feedback=signal,disputed=disputed,
                plan=None if best is None else best['plan'],execution=cognitive.run(None) if best is None else best['execution'])


def typed_witness(cognitive,row):
    result=cognitive.run(row['plan'])
    if result['status']!='EXECUTED':
        return None
    return dict(answer=result['answer'],snapshots=result['snapshots'])


def score(row,observed,witness):
    reference=canonical(row.get('plan'))
    pred=canonical(observed.get('plan'))
    actual=observed['execution']
    groups_expected=reference['groups'] if reference else []
    groups_taken=pred['groups'] if pred else []
    actions_expected=reference['events'] if reference else []
    actions_taken=pred['events'] if pred else []
    def compare_groups(field):
        return bool(reference) and len(groups_expected)==len(groups_taken) and all(
            a[field]==b[field] for a,b in zip(groups_expected,groups_taken))
    exact=reference is not None and pred==reference
    expected=row.get('expected',witness['answer'] if witness else None)
    answered=actual.get('status')=='EXECUTED'
    scalar=answered and expected is not None and actual['answer']==expected
    native_trace=bool(witness) and answered and actual['snapshots']==witness['snapshots']
    return dict(exact=exact,entity=compare_groups('entity'),attribute=compare_groups('attribute'),
        quantity=compare_groups('quantity'),
        operation=bool(reference) and len(actions_expected)==len(actions_taken) and all(a['op']==b['op'] for a,b in zip(actions_expected,actions_taken)),
        argument=bool(reference) and len(actions_expected)==len(actions_taken) and all(a['target']==b['target'] for a,b in zip(actions_expected,actions_taken)),
        relation=bool(reference) and len(actions_expected)==len(actions_taken) and all(a.get('after')==b.get('after') for a,b in zip(actions_expected,actions_taken)),
        query=bool(pred and reference and pred['query']==reference['query']),
        answer=scalar,trace=native_trace,joint=exact and scalar and native_trace,abstained=not answered,
        unsupported=answered and expected is None)


def evaluate(model,cognitive,cases,*,memory=False,feedback='on',with_witness=False,details=False):
    model.eval()
    totals=Counter()
    records=[]
    witnesses = [typed_witness(cognitive,row) if 'plan' in row else None for row in cases]
    for i,(row,witness) in enumerate(zip(cases,witnesses)):
        evidence=None
        if with_witness:
            evidence=witnesses[(i+1)%len(cases)] if feedback=='shuffled' else witness
        result=infer(model,cognitive,row['text'],use_memory=memory,scope=row.get('scope',''),
                     feedback=feedback,witness=evidence)
        grade=score(row,result,witness)
        totals['total']+=1
        totals.update({k:int(v) for k,v in grade.items()})
        if details:
            records.append(dict(id=row['id'],family=row.get('family'),grade=grade,output=result))
    return dict(counts=totals,rows=records)


def grade_sealed(cognitive,private,rows):
    truth={row['id']:row for row in private}
    witnesses={key:typed_witness(cognitive,value) if 'plan' in value else None for key,value in truth.items()}
    metrics=defaultdict(Counter)
    grades=[]
    for row in rows:
        ref=truth[row['id']]
        witness=witnesses[row['id']]
        result=score(ref,row['output'],witness)
        for key in (row['arm']+'/all',row['arm']+'/'+ref.get('family','unspecified')):
            metrics[key]['total']+=1
            metrics[key].update({k:int(v) for k,v in result.items()})
            metrics[key]['typed_reference_available']+=int(witness is not None)
            metrics[key]['determinate']+=int(ref.get('expected',witness['answer'] if witness else None) is not None)
        grades.append(dict(id=ref['id'],arm=row['arm'],**result))
    return dict(counts=metrics,rows=grades)


def sequence_loss(model,cognitive,case,encoding,signal=None,competitor=None):
    words,hidden,pad=encoding
    gold=torch.tensor([case['code']],dtype=torch.long,device=hidden.device)
    logits=model.scores(hidden,pad,cognitive.rt.r6,gold,signal=signal)
    supervised=F.cross_entropy(logits.reshape(-1,logits.shape[-1]),gold.reshape(-1))
    if competitor is None:
        return supervised
    wrong=torch.tensor([competitor],dtype=torch.long,device=hidden.device)
    wrong_logits=model.scores(hidden,pad,cognitive.rt.r6,wrong,signal=signal)
    alternative=F.cross_entropy(wrong_logits.reshape(-1,wrong_logits.shape[-1]),wrong.reshape(-1))
    return supervised + .35*F.softplus(supervised-alternative+.15)


def train(model,cognitive,arm,updates,folder,progress=64):
    optimizer=torch.optim.AdamW(model.parameters(),lr=4e-4)
    rng=random.Random(82602)
    stage=1
    pools={}
    cache={}
    best=-1
    best_path=None
    no_gain=0
    curves=[]
    losses=[]
    diagnostics=[]
    hit=0
    start=time.monotonic()
    stop='budget'
    model.train()
    def sample(current):
        if current not in pools:
            pools[current]=curriculum.split('train',current,96)
        return rng.choice(pools[current])
    for step in range(1,updates+1):
        row=sample(rng.randrange(1,stage+1) if step%5==0 else stage)
        if row['id'] not in cache:
            words,h,p=prepared(cognitive,row['text'])
            cache[row['id']]=(words,h.cpu(),p.cpu())
        words,hidden,pad=cache[row['id']]
        hidden,pad=hidden.to(cognitive.rt.d),pad.to(cognitive.rt.d)
        signal=None
        competitor=None
        if arm=='grounded' and step%4==0:
            with torch.no_grad():
                witness=typed_witness(cognitive,row)
                proposed=model.beam(words[0],hidden,pad,cognitive.rt.r6,beam_size=2)
                if witness and proposed:
                    negative=[]
                    for code,_ in proposed:
                        outcome=cognitive.run(d.to_plan(code,words[0]))
                        if (outcome.get('status')!='EXECUTED' or outcome.get('snapshots')!=witness['snapshots']
                            or outcome.get('answer')!=witness['answer']):
                            negative.append((code,outcome))
                    if negative:
                        competitor,result=negative[0]
                        signal=torch.tensor([consequence(result,True,witness,'on')],device=hidden.device,dtype=hidden.dtype)
                        hit+=1
        optimizer.zero_grad(set_to_none=True)
        model.feedback_gradients.clear()
        loss=sequence_loss(model,cognitive,row,(words,hidden,pad),signal,competitor)
        if not torch.isfinite(loss):
            stop='nonfinite loss'
            break
        loss.backward()
        norms=defaultdict(float)
        for name,param in model.named_parameters():
            if param.grad is not None:
                norms[name.split('.')[0]]+=float(param.grad.detach().square().sum())
        if not all(__import__('math').isfinite(v) for v in norms.values()):
            stop='nonfinite gradient'
            break
        if step==1 or step%8==0 or signal is not None:
            diagnostics.append(dict(step=step,stage=stage,contrast=competitor is not None,
                soft_feedback_gradient_l2=float(torch.stack(model.feedback_gradients).sum().sqrt())
                if model.feedback_gradients else 0.,
                groups={name:value**.5 for name,value in norms.items()}))
        torch.nn.utils.clip_grad_norm_(model.parameters(),1.)
        optimizer.step()
        losses.append(float(loss.detach()))
        elapsed=time.monotonic()-start
        bound=elapsed>=1200
        if step==1 or step%progress==0 or step==updates or bound:
            dev=evaluate(model,cognitive,curriculum.split('dev',stage,12))['counts']
            fixed=evaluate(model,cognitive,curriculum.split('dev',8,12))['counts']
            curves.append(dict(step=step,stage=stage,loss=sum(losses[-64:])/len(losses[-64:]),
                               dev=dev,fixed_dev=fixed,grounded_contrasts=hit,seconds=elapsed))
            model.train()
            path=folder/f'{arm}_step_{step:04d}.pt'
            with path.open('xb') as fp:
                torch.save(dict(version='NEXUS-080-C-R2',arm=arm,step=step,model=model.state_dict()),fp)
            # Fixed, non-lexical-overlap development set controls selection.
            # Stage gates use observed performance, not elapsed update count.
            key=(fixed['joint']*10000+fixed['exact']*1000+fixed['trace']*100+
                 sum(fixed[k] for k in ('entity','attribute','quantity','operation','argument','relation','query')))
            if key>best:
                best,best_path=key,path
                no_gain=0
            elif step>=64:
                no_gain+=1
            if dev['joint']>=9 and stage<8:
                stage+=1
            print(f'{arm} step {step}/{updates} stage {stage}: dev joint {dev["joint"]}/12, contrast {hit}',flush=True)
            if bound:
                stop='20 minute wall-clock bound'
                break
            if no_gain>=3:
                stop='no improvement on fixed development across three checkpoints'
                break
            if step>=64 and not any(item['soft_feedback_gradient_l2']>1e-10 for item in diagnostics):
                stop='continuous feedback gradient absent'
                break
    if best_path is None:
        best_path=folder/f'{arm}_stopped.pt'
        with best_path.open('xb') as fp:
            torch.save(dict(version='NEXUS-080-C-R2',arm=arm,step=len(losses),model=model.state_dict()),fp)
    return dict(arm=arm,updates=len(losses),selected=str(best_path),stop=stop,
                curriculum_stage=stage,grounded_contrasts=hit,seconds=time.monotonic()-start,
                curves=curves,gradients=diagnostics,losses=losses)

