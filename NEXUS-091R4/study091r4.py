"""Matched CUDA arms and native semantic measurement."""

from collections import Counter
from copy import deepcopy
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import random
import sys
import time

import torch

from corpus091r3 import load, reference, sha, write
from fit091r3 import fingerprint, grads, load_model, memory_peak
from learner091r2 import Learner, loss
from lessons091r2 import lesson
from model091r4 import OP_WEIGHT,ROLE_WEIGHT,COVERAGE_WEIGHT,EOS_WEIGHT,evaluate_sequences,training_loss


ROOT=Path(__file__).resolve().parents[1]
R3=ROOT/'NEXUS-091R3'
DATA=R3/'runs/diagnostic-v2/C'
BASE=R3/'runs/diagnostic-v1/B/learner-step-0128.pt'
MILESTONES=(128,256,512,1024)
VERSION='NEXUS-091R4'


def setup(device):
    os.environ.setdefault('CUBLAS_WORKSPACE_CONFIG',':4096:8')
    historical=ROOT/'NEXUS-090R3'/'run.py'
    sys.path.insert(1,str(historical.parent))
    spec=importlib.util.spec_from_file_location('nexus091r4_validated_runtime',historical)
    module=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    module.verify()
    core,base,lexical,family,head=module.setup(device)
    core.lexical=core.lexicons['R3']
    return module.parent,core,base,lexical,family,head


def evidence(core,source,proposal):
    trial=core.try_native(proposal,source['background'],True)
    trace=core.explore([trial]) if trial.get('plan') else None
    expected=source['operations']
    native=trial.get('native',{})
    delta=[op for op in expected if op['op'] not in ('current','initial')]
    executed=native.get('status')=='EXECUTED'
    return dict(executed=executed,answer=native.get('answer'),numeric=native.get('answer')==reference(source),
                world_exact=executed and trial.get('revised')==[*source['background'],*delta],
                objective_exact=executed and [op for op in proposal if op['op'] in ('current','initial')]==[
                    op for op in expected if op['op'] in ('current','initial')],
                plan=trial.get('plan'),issue=trial.get('issue'),frontier=bool(trace),
                binding_trace=[row.get('contract') for row in native.get('steps',[])])


def metrics(rows):
    counts=Counter()
    families={}
    forced_confusion=Counter()
    free_confusion=Counter()
    for row in rows:
        expected=row['expected']
        predicted=row['predicted']
        family=families.setdefault(row['family'],Counter())
        family['total']+=1
        exact=expected==predicted
        family['exact']+=exact
        family['forced_exact']+=row['gold']+['@end']==row['forced']
        family['reverse']+=row['reverse_exact']
        family['native_exact']+=exact and row['native']['executed'] and row['native']['world_exact']
        family['world_exact']+=row['native']['world_exact']
        gold_ops=Counter(op['op'] for op in expected)
        proposed_ops=Counter(op['op'] for op in predicted)
        family['operation_total']+=len(expected)
        family['predicted_total']+=len(predicted)
        family['operation_match']+=sum((gold_ops&proposed_ops).values())
        family['missing_ops']+=sum((gold_ops-proposed_ops).values())
        family['extra_ops']+=sum((proposed_ops-gold_ops).values())
        family['premature_eos']+=row['terminated'] and len(row['free'])<len(row['gold'])
        family['reverse_unsupported']+=row['reverse_unsupported']
        family['reverse_roles_exact']+=row['reverse_roles_exact']
        objectives=[op for op in expected if op['op'] in ('current','initial')]
        family['objective_total']+=len(objectives)
        family['objective_recalled']+=sum(op in predicted for op in objectives)
        for i,(role,value,operation_index) in enumerate(row['ordered']):
            if role=='op':
                forced_confusion[(value,row['forced'][i])]+=1
                label='@'+predicted[operation_index]['op'] if operation_index<len(predicted) else 'missing'
                free_confusion[(value,label)]+=1
                family['forced_operation_exact']+=value==row['forced'][i]
            elif operation_index<len(predicted) and predicted[operation_index]['op']==expected[operation_index]['op']:
                family['conditional_roles_total']+=1
                family['conditional_roles_exact']+=str(predicted[operation_index].get(role,'@none'))==value
    for row in families.values():
        counts.update(row)
    export=lambda d:[dict(target=a,prediction=b,count=n) for (a,b),n in sorted(d.items())]
    return dict(total=dict(counts),family={name:dict(v) for name,v in families.items()},
                forced_confusion=export(forced_confusion),free_confusion=export(free_confusion),cases=rows)


@torch.no_grad()
def measure(model,core,base,rows,context_cache=None):
    model.eval()
    output=[]
    store={} if context_cache is None else context_cache
    for offset in range(0,len(rows),8):
        batch=rows[offset:offset+8]
        contexts=[]
        for row in batch:
            if row['id'] not in store:
                store[row['id']]=model.context(row.get('text') or row['seed']).detach().cpu()
            contexts.append(store[row['id']].to(model.device))
        translated=evaluate_sequences(model,batch,contexts)
        for row,result in zip(batch,translated,strict=True):
            probe=evidence(core,row,result['predicted'])
            reverse=result['reverse']
            interpreted,_=core.interpret(reverse,base,row['background'],True) if reverse else ({},[])
            read=interpreted.get('operations') or []
            def role_shape(ops):
                return [{k:v for k,v in op.items() if k!='op'} for op in ops]
            output.append(dict(result,expected=row['operations'], text=row.get('text') or row['seed'],
               native=probe,reverse_exact=interpreted.get('status')=='EXECUTED' and read==row['operations'],
               reverse_roles_exact=bool(read) and role_shape(read)==role_shape(row['operations']),
               reverse_unsupported=interpreted.get('status')=='EXECUTED' and any(op not in row['operations'] for op in read)))
    return metrics(output)


def objective_score(result):
    f=result['family']
    return (f.get('transition',{}).get('exact',0)+f.get('composition',{}).get('exact',0),
            result['total'].get('objective_recalled',0),result['total'].get('exact',0),
            result['total'].get('reverse',0))


def compact(result):
    return {f:{k:r.get(k,0) for k in ('total','exact','forced_exact','reverse','objective_recalled','premature_eos')}
            for f,r in result['family'].items()}


def save(path,arm,step,model,opt,state,seed,counts,dataset):
    with path.open('xb') as stream:
        torch.save(dict(version=VERSION,arm=arm,additional_updates=step,vocabulary=model.vocab,
            weights=model.state_dict(),optimizer=opt.state_dict(),torch_rng=state[0],cuda_rng=state[1],
            seed=seed,counts=dict(counts),historical_sha256=sha(BASE),dataset_sha256=dataset),stream)
    digest=sha(path)
    with path.with_suffix('.sha256').open('x',encoding='ascii') as stream:
        stream.write(digest+'\n')
    return digest


def restore(path,core):
    if sha(path)!=path.with_suffix('.sha256').read_text(encoding='ascii').strip():
        raise ValueError(f'Checkpoint integrity mismatch: {path}')
    record=torch.load(path,map_location='cpu',weights_only=True)
    if record.get('version')!=VERSION:
        raise ValueError('Expected an R4 checkpoint')
    model=Learner(record['vocabulary'],core.engine.academy).to(core.rt.d)
    model.load_state_dict(record['weights'],strict=True)
    return model,record


def rng(device):
    return torch.get_rng_state(),torch.cuda.get_rng_state(device) if device.type=='cuda' else None


def set_rng(state,device):
    torch.set_rng_state(state[0])
    if device.type=='cuda':
        torch.cuda.set_rng_state(state[1],device)


def prepare(folder,core,base,arms,seed,emit,phase_a,resume=None):
    corpus=load(DATA/'dataset.json')
    dataset=sha(DATA/'dataset.json')
    if dataset!=load(DATA/'dataset.seal.json')['sha256'] or len(corpus)!=2014:
        raise ValueError('The independently verified R3 curriculum differs')
    if any(row['certificate']['status']!='EXECUTED' for row in corpus):
        raise ValueError('Invalid native supervision')
    check=load(phase_a)
    if check['terminal']['sha256']!=sha(BASE):
        raise ValueError('Mechanistic audit does not describe this initialization')
    original,history=load_model(BASE,core)
    original.eval()
    examples=[next(r for r in corpus if r['family']==kind) for kind in ('declaration','composition')]
    with torch.no_grad():
        normal=sum(loss(original,row,original.context(row['text'])) for row in examples)/2
        packed,_=training_loss(original,examples,{},'A')
        delta=abs(float(packed-normal))
        if delta>3e-5:
            raise RuntimeError(f'Batched control differs from inherited loss: {delta}')
    state=fingerprint(original)
    write(folder/'design.json',dict(seed=seed,parameter_sha256=state,initial=sha(BASE),dataset=dataset,
        corpus=len(corpus),parameters=sum(p.numel() for p in original.parameters()),
        milestones=MILESTONES,effective_batch=2,lr=history['optimizer']['param_groups'][0]['lr'],
        control_loss_difference=delta,weights=dict(operation=OP_WEIGHT,role=ROLE_WEIGHT,coverage=COVERAGE_WEIGHT,
             premature_eos=EOS_WEIGHT),exposure='common two examples per update, shuffled permutation cycles',
        phase_a_sha=sha(phase_a)))
    torch.manual_seed(seed)
    generator=rng(core.rt.d)
    models={}
    for arm in arms:
        if resume:
            model,record=restore(resume/arm/'step-0512.pt',core)
            if (record['arm']!=arm or record['seed']!=seed or record['dataset_sha256']!=dataset
                    or record['historical_sha256']!=sha(BASE)):
                raise ValueError('Resume configuration differs')
            old=load(resume/arm/'selection.json')
            initial_step=record['additional_updates']
            rng_state=(record['torch_rng'],record['cuda_rng'])
            steps=list(old['curves'])
            best=tuple(old['score'])
            selected=old['selected']
            counts=Counter(record['counts'])
            opt_state=record['optimizer']
        else:
            model,_=load_model(BASE,core)
            if fingerprint(model)!=state:
                raise RuntimeError('Matched arms have different initial weights')
            initial_step=0
            rng_state=generator
            steps=[]
            best=None
            selected=None
            counts=Counter()
            opt_state=history['optimizer']
        model.train()
        optimizer=torch.optim.AdamW(model.parameters(),lr=history['optimizer']['param_groups'][0]['lr'])
        optimizer.load_state_dict(deepcopy(opt_state))
        models[arm]=dict(model=model,opt=optimizer,rng=rng_state,step=initial_step,counts=counts,
            curves=steps,best=best,selected=selected,seconds=0.)
    return corpus,dataset,models,original,state


def study(folder,core,base,args,emit):
    arms=tuple(args.arms)
    corpus,dataset,models,original,start_fingerprint=prepare(folder,core,base,arms,args.seed,emit,args.audit,args.resume)
    context={}
    dev=[lesson('dev',i) for i in range(24)]
    study_rows=[]
    for kind in ('declaration','transition','objective','composition'):
        study_rows+=random.Random(9147).sample([r for r in corpus if r['family']==kind],2)
    baseline=measure(original,core,base,dev)
    write(folder/'development-baseline.json',baseline)
    emit('DEVELOPMENT_BASELINE',semantic=baseline['total'].get('exact'),cases=24)
    del original
    torch.use_deterministic_algorithms(True)
    if core.rt.d.type=='cuda':
        torch.cuda.reset_peak_memory_stats(core.rt.d)
    sampler=random.Random(args.seed)
    order=[]
    while len(order)<args.max_updates*2:
        shuffled=list(range(len(corpus)))
        sampler.shuffle(shuffled)
        order.extend(shuffled)
    write(folder/'exposure.json',dict(seed=args.seed,order=order[:args.max_updates*2]))
    start=max(info['step'] for info in models.values())
    reached=start
    reason='budget'
    for mark in [i for i in MILESTONES if start<i<=args.max_updates]:
        for arm,info in models.items():
            path=folder/arm
            path.mkdir(exist_ok=True)
            model=info['model']
            optimizer=info['opt']
            set_rng(info['rng'],core.rt.d)
            begin=time.monotonic()
            for step in range(info['step']+1,mark+1):
                model.train()
                optimizer.zero_grad(set_to_none=True)
                batch=[corpus[index] for index in order[2*(step-1):2*step]]
                error,losses=training_loss(model,batch,context,arm)
                if not torch.isfinite(error):
                    raise RuntimeError(f'Nonfinite loss in {arm} at step {step}')
                error.backward()
                gradient=grads(model) if step==info['step']+1 or step%32==0 else None
                if gradient is not None and not all(gradient.get(k,{}).get('l2',0)>0 for k in (
                    'net.encoder','net.decoder','net.out','net.ptrq')):
                    raise RuntimeError(f'Inactive linguistic gradient in {arm} at {step}')
                torch.nn.utils.clip_grad_norm_(model.parameters(),1.)
                optimizer.step()
                info['counts']['examples']+=len(batch)
                info['counts']['target_tokens']+=losses['target_tokens']
                for row in batch:
                    info['counts'][row['family']]+=1
                if step==1 or step%16==0:
                    emit('TRAIN',arm=arm,step=step,loss=float(error.detach()),
                         losses={k:float(v.detach()) for k,v in losses.items() if k!='target_tokens'},
                         examples=info['counts']['examples'],target_tokens=info['counts']['target_tokens'],gradients=gradient)
            info['rng']=rng(core.rt.d)
            info['step']=mark
            info['seconds']+=time.monotonic()-begin
            checkpoint=path/f'step-{mark:04}.pt'
            checkpoint_sha=save(checkpoint,arm,mark,model,optimizer,info['rng'],args.seed,info['counts'],dataset)
            assessed=measure(model,core,base,dev,context)
            study_set=measure(model,core,base,study_rows,context)
            write(path/f'development-{mark:04}.json',assessed)
            write(path/f'study-{mark:04}.json',study_set)
            value=objective_score(assessed)
            info['curves'].append(dict(step=mark,score=value,summary=compact(assessed),study=compact(study_set),
                                       checkpoint=str(checkpoint.resolve()),sha256=checkpoint_sha))
            if info['best'] is None or value>info['best']:
                info['best']=value
                info['selected']=dict(path=str(checkpoint.resolve()),sha256=checkpoint_sha,step=mark)
            emit('DEVELOPMENT',arm=arm,step=mark,metrics=compact(assessed),selected=info['selected']['step'])
        reached=mark
        if args.max_updates>512 and mark==512 and all(len(info['curves'])>=3 and
                tuple(info['curves'][-1]['score'])<=max(tuple(row['score']) for row in info['curves'][:-1])
                for info in models.values()):
            reason='all_arms_plateau_at_512'
            break
    results={}
    for arm,info in models.items():
        if info['selected'] is None:
            raise ValueError('No matching training milestones were requested')
        result=dict(arm=arm,additional_updates=info['step'],actual_examples=info['counts']['examples'],
                    target_tokens=info['counts']['target_tokens'],family_exposure=dict(info['counts']),
                    selected=info['selected'],score=info['best'],curves=info['curves'],
                    optimization_seconds=info['seconds'],weight_sha256=fingerprint(info['model']),
                    weights_changed=fingerprint(info['model'])!=start_fingerprint)
        write(folder/arm/'selection.json',result)
        results[arm]=result
    if not core.unchanged():
        raise RuntimeError('Frozen native weights changed')
    return dict(status='TRAINED_DIAGNOSTIC',milestone=reached,stop=reason,arms=results,
                teacher_calls=0,peak_process_bytes=memory_peak(),
                peak_cuda_bytes=torch.cuda.max_memory_allocated(core.rt.d) if core.rt.d.type=='cuda' else None)
