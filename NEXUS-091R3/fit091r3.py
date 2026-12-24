"""Matched optimizer arms using the unchanged R2 pointer architecture."""

from collections import defaultdict
import ctypes
import hashlib
import random
import sys
import time

import torch

from corpus091r3 import reference, sha, write
from learner091r2 import Learner, initialize, loss
from lessons091r2 import lesson


VERSION = 'NEXUS-091R3'


def memory_peak():
    if sys.platform != 'win32':
        import resource
        value=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
        return int(value*(1024 if sys.platform.startswith('linux') else 1))
    from ctypes import wintypes
    class Memory(ctypes.Structure):
        _fields_=[('size',wintypes.DWORD),('faults',wintypes.DWORD)]+[
            (field,ctypes.c_size_t) for field in ('peak','working','quota_peak','quota','nonpaged_peak',
             'nonpaged','pagefile','pagefile_peak')]
    record=Memory()
    record.size=ctypes.sizeof(record)
    kernel=ctypes.windll.kernel32
    kernel.GetCurrentProcess.restype=wintypes.HANDLE
    process_memory=ctypes.windll.psapi.GetProcessMemoryInfo
    process_memory.argtypes=(wintypes.HANDLE,ctypes.POINTER(Memory),wintypes.DWORD)
    process_memory.restype=wintypes.BOOL
    return int(record.peak) if process_memory(kernel.GetCurrentProcess(),ctypes.byref(record),record.size) else None


def fingerprint(model):
    digest=hashlib.sha256()
    for name,value in model.state_dict().items():
        digest.update(name.encode())
        digest.update(value.detach().cpu().contiguous().numpy().tobytes())
    return digest.hexdigest()


def save(path, model, optimizer, dataset_sha, step, initial):
    with path.open('xb') as stream:
        torch.save(dict(version=VERSION,step=step,vocabulary=model.vocab,weights=model.state_dict(),
             optimizer=optimizer.state_dict() if optimizer else None,initial=initial,dataset=dataset_sha,
             torch_rng=torch.get_rng_state(), device=model.device.type,
             cuda_rng=torch.cuda.get_rng_state(model.device) if model.device.type=='cuda' else None),stream)
    value=sha(path)
    with path.with_suffix('.sha256').open('x',encoding='ascii') as stream:
        stream.write(value+'\n')
    return value


def load_model(path, core):
    if sha(path)!=path.with_suffix('.sha256').read_text(encoding='ascii').strip():
        raise ValueError(f'Checkpoint integrity mismatch: {path}')
    record=torch.load(path,map_location='cpu',weights_only=True)
    if record.get('version')!=VERSION:
        raise ValueError('Wrong checkpoint version')
    model=Learner(record['vocabulary'],core.engine.academy).to(core.rt.d)
    model.load_state_dict(record['weights'],strict=True)
    return model,record


def summarize(rows):
    count=lambda group: dict(total=len(group),semantic=sum(r['semantic'] for r in group),
        native=sum(r['native'] for r in group),joint=sum(r['joint'] for r in group),
        reverse=sum(r['reverse'] for r in group),well_formed=sum(r['well_formed'] for r in group))
    return dict(**count(rows),families={family:count([row for row in rows if row['family']==family])
                          for family in sorted({r['family'] for r in rows})},cases=rows)


@torch.no_grad()
def measure(model,core,base,records):
    if model is not None:
        model.eval()
    result=[]
    for row in records:
        source=row.get('text') or row['seed']
        expected=row['operations']
        if model is None:
            literal,_=core.interpret(source,base,row['background'],True)
            predicted=literal.get('operations',[])
            native=literal.get('native',{})
            reverse=None
        else:
            predicted=model.propose(source)
            trial=core.try_native(predicted,row['background'],True)
            if trial.get('plan'):
                core.explore([trial])
            native=trial.get('native',{})
            generated=model.realize(expected)
            assessed,_=core.interpret(generated,base,row['background'],True) if generated else ({},[])
            reverse=generated
        exact=predicted==expected
        native_ok=native.get('status')=='EXECUTED' and native.get('answer')==reference(row)
        result.append(dict(id=row['id'],family=row['family'],text=source,predicted=predicted,expected=expected,
              semantic=exact,native=native_ok,joint=exact and native_ok,well_formed=bool(predicted),
              reverse=bool(model is not None and assessed.get('status')=='EXECUTED'
                  and assessed.get('operations')==expected),realization=reverse,native_answer=native.get('answer')))
    return summarize(result)


def grads(model):
    totals=defaultdict(float)
    count=defaultdict(int)
    for name,p in model.named_parameters():
        if p.grad is None:
            continue
        group='.'.join(name.split('.')[:2]) if name.startswith('net.') else name.split('.')[0]
        norm=float(p.grad.norm())
        totals[group]+=norm*norm
        count[group]+=p.numel()
    return {name:dict(l2=value**.5, parameters=count[name]) for name,value in totals.items()}


def metric(measurement):
    return tuple(measurement[key] for key in ('joint','reverse','semantic','well_formed'))


def recover_fit(source,core,base,initial,dataset_sha,updates,study):
    """Reconstruct metrics after a reporting failure without repeating optimizer work."""
    import json
    log=[json.loads(line) for line in (source.parent/'diagnostics.jsonl').read_bytes().splitlines()]
    steps=[row for row in log if row.get('stage')=='TRAIN' and row.get('arm')=='B']
    if [row['step'] for row in steps]!=list(range(1,updates+1)) or not steps[0].get('gradients'):
        raise ValueError('The interrupted arm does not contain a complete optimizer trace')
    marks=[row for row in log if row.get('stage')=='DEVELOPMENT' and row.get('arm')=='B']
    if not marks or marks[-1]['step']!=updates:
        raise ValueError('The interrupted arm lacks its final checkpoint selection evidence')
    baseline=json.loads((source/'baseline.json').read_bytes())
    dev=[lesson('dev',i) for i in range(24)]
    start,initial_record=load_model(initial,core)
    changes={}
    initial_state=fingerprint(start)
    start_weights={name:value.detach().cpu().clone() for name,value in start.named_parameters()}
    del start
    best=metric(baseline['development'])
    selected=initial
    curves=[]
    final_state=None
    for row in marks:
        path=source/row['checkpoint']
        model,record=load_model(path,core)
        if record['step']!=row['step'] or record['dataset']!=dataset_sha or record['initial']!=sha(initial):
            raise ValueError(f'Checkpoint provenance mismatch during recovery: {path}')
        result=measure(model,core,base,dev)
        if any(result[key]!=row['dev'][key] for key in ('semantic','joint','reverse','total')):
            raise ValueError(f'Checkpoint metrics differ from the original observations: {path}')
        curves.append(dict(step=row['step'],checkpoint=str(path.resolve()),sha256=sha(path),dev=result))
        if metric(result)>best:
            best,selected=metric(result),path
        if row['step']==updates:
            final_state=fingerprint(model)
            for name,parameter in model.named_parameters():
                group='.'.join(name.split('.')[:2]) if name.startswith('net.') else name.split('.')[0]
                b=changes.setdefault(group,dict(count=0,changed=0))
                b['count']+=parameter.numel()
                b['changed']+=int((parameter.detach().cpu()!=start_weights[name]).sum())
    if final_state==initial_state:
        raise RuntimeError('Recovered final checkpoint has no parameter changes')
    restored,_=load_model(selected,core)
    return dict(actual_updates=updates,starting_step=0,init_checkpoint=sha(initial),
         initial_parameters_sha256=initial_state,final_parameters_sha256=final_state,changes=changes,
         selected=str(selected.resolve()),selected_sha256=sha(selected),elapsed_seconds=None,
         peak_cuda_bytes=None,peak_process_bytes=None,recovered_from=str(source.parent.resolve()),
         baseline_development=baseline['development'],baseline_study=baseline['study'],
         selected_development=measure(restored,core,base,dev),selected_study=measure(restored,core,base,study),
         curve=curves,dataset_sha256=dataset_sha)


def fit(folder,core,base,initial,records,dataset_sha,updates,study,emit,resume=None):
    started=time.monotonic()
    model,record=load_model(resume or initial,core)
    initial_sha=sha(initial)
    if resume and (record['initial']!=initial_sha or record['dataset']!=dataset_sha
                   or record['step']>=updates or record['device']!=model.device.type):
        raise ValueError('Resume requires the same initial checkpoint, dataset and device, and a larger budget')
    start=record['step'] if resume else 0
    optimizer=torch.optim.AdamW(model.parameters(),lr=3e-4)
    if resume:
        optimizer.load_state_dict(record['optimizer'])
    torch.set_rng_state(record['torch_rng'])
    if model.device.type=='cuda':
        torch.cuda.set_rng_state(record['cuda_rng'], model.device)
        torch.cuda.reset_peak_memory_stats(model.device)
    initial_state=fingerprint(model)
    dev=[lesson('dev',i) for i in range(24)]
    baseline=measure(model,core,base,dev)
    before_study=measure(model,core,base,study)
    write(folder/'baseline.json',dict(development=baseline,study=before_study))
    emit('BASELINE',updates=start,dev={k:baseline[k] for k in ('semantic','joint','reverse','total')})
    best=metric(baseline)
    selected=initial if not resume else resume
    start_state={name:p.detach().cpu().clone() for name,p in model.named_parameters()}
    cached={}
    curves=[]
    torch.use_deterministic_algorithms(True)
    for step in range(start+1,updates+1):
        model.train()
        optimizer.zero_grad(set_to_none=True)
        picker=random.Random(91202+step)
        accumulated=0.
        for _ in range(2):
            row=records[picker.randrange(len(records))]
            if row['id'] not in cached:
                cached[row['id']]=model.context(row['text']).detach().cpu()
            value=loss(model,row,cached[row['id']].to(model.device))/2
            if not torch.isfinite(value):
                raise RuntimeError(f'Non-finite training loss at {step}')
            value.backward()
            accumulated+=float(value.detach())
        gradient=grads(model) if step==start+1 or step%16==0 else None
        if step==start+1 and not all((gradient or {}).get(name,{}).get('l2',0)>0
                                    for name in ('net.encoder','net.decoder','net.ptrq','net.out')):
            raise RuntimeError('No verified gradient through the trainable linguistic path')
        torch.nn.utils.clip_grad_norm_(model.parameters(),1.)
        optimizer.step()
        emit('TRAIN',step=step,total=updates,loss=round(accumulated,6),gradients=gradient)
        if step%32==0 or step==updates:
            checkpoint=folder/f'learner-step-{step:04}.pt'
            checkpoint_sha=save(checkpoint,model,optimizer,dataset_sha,step,initial_sha)
            after=measure(model,core,base,dev)
            curves.append(dict(step=step,checkpoint=checkpoint.name,sha256=checkpoint_sha,dev=after))
            if metric(after)>best:
                selected,best=checkpoint,metric(after)
            emit('DEVELOPMENT',step=step,checkpoint=checkpoint.name,dev={
                k:after[k] for k in ('semantic','joint','reverse','total')})
    changes={}
    for name,parameter in model.named_parameters():
        group='.'.join(name.split('.')[:2]) if name.startswith('net.') else name.split('.')[0]
        change=changes.setdefault(group,dict(count=0,changed=0))
        after=parameter.detach().cpu()
        change['count']+=after.numel()
        change['changed']+=int((after!=start_state[name]).sum())
    final_state=fingerprint(model)
    if final_state==initial_state:
        raise RuntimeError('No parameter changed despite optimizer execution')
    restored,_=load_model(selected,core)
    result=dict(actual_updates=updates-start,starting_step=start,init_checkpoint=initial_sha,
         initial_parameters_sha256=initial_state,final_parameters_sha256=final_state,changes=changes,
         selected=str(selected.resolve()),selected_sha256=sha(selected),elapsed_seconds=time.monotonic()-started,
         peak_cuda_bytes=torch.cuda.max_memory_allocated(model.device) if model.device.type=='cuda' else None,
         peak_process_bytes=memory_peak(),baseline_development=baseline,baseline_study=before_study,
         selected_development=measure(restored,core,base,dev),selected_study=measure(restored,core,base,study),
         curve=curves,dataset_sha256=dataset_sha)
    write(folder/'fit.json',result)
    return result
