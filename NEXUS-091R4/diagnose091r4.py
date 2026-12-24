"""Teacher-forced and autoregressive traces over the unchanged 081 decoder."""

import json
from pathlib import Path
import sys

import torch
import torch.nn.functional as F


ROOT=Path(__file__).resolve().parents[1]
sys.path[1:1]=[str(ROOT/name) for name in ('NEXUS-091R3','NEXUS-091R2','NEXUS-081R1','')]
from learner091r2 import CAP, CONTROL, SLOTS, parse, tokens
from translator081 import Translator


def slots(operations):
    return [(kind,value,ordinal) for ordinal,operation in enumerate(operations)
            for kind,value in [('op','@'+operation['op']),*[
                (key,str(operation.get(key,'@none'))) for key in SLOTS[operation['op']]]]]


def mask_logits(model,scores,source,direction):
    legal=CONTROL|{'@end'}
    invalid=[i for i,word in enumerate(model.vocab)
             if direction=='@fwd' and word not in legal
             or direction=='@rev' and word.startswith('@') and word!='@end']
    scores=scores.clone()
    scores[...,invalid]=-torch.inf
    valid=torch.tensor([i>0 and not x.startswith('@') for i,x in enumerate(source)],
                      device=model.device,dtype=torch.bool)
    scores[...,len(model.vocab):].masked_fill_(~valid,-torch.inf)
    return scores


def make_target(model,source,expected):
    vocab=model.ids
    out=[vocab['@start']]
    values=[]
    for word in [*expected,'@end']:
        matches=[i for i,token in enumerate(source) if i>0 and token==word and not word.startswith('@')]
        use_copy=bool(matches) and word not in vocab
        if not use_copy and word not in vocab:
            raise ValueError(f'Uncopyable target: {word!r}')
        allowed=[len(vocab)+i for i in matches] if use_copy else [vocab[word]]
        out.append(allowed[0])
        values.append(allowed)
    return out,values


def decoded(model,source,index):
    return model.vocab[index] if index<len(model.vocab) else source[index-len(model.vocab)]


@torch.no_grad()
def trace_row(model,row,context=None):
    text=row.get('text') or row['seed']
    english=tokens(text)
    context=model.context(text) if context is None else context
    source,mem,pad=model.encode(english,'@fwd',context)
    ordered=slots(row['operations'])
    gold=[value for _,value,_ in ordered]
    ids,accepted=make_target(model,source,gold)
    # The probe uses the same inference mask to isolate the effect of decoder history.
    raw=model.net.decode(mem,pad,torch.tensor([ids[:-1]],device=model.device))[0]
    forced=mask_logits(model,raw,source,'@fwd')
    predicted=forced.argmax(-1).tolist()
    forced_tokens=[decoded(model,source,i) for i in predicted]
    eos=model.ids['@end']
    raw_eos=raw.softmax(-1)[:,eos].tolist()
    masked_eos=forced.softmax(-1)[:,eos].tolist()
    free=[]
    free_eos=[]
    prefix=[model.ids['@start']]
    terminated=False
    for _ in range(min(CAP-1,2*len(english)+10)):
        scores=model.net.decode(mem,pad,torch.tensor([prefix],device=model.device))[0,-1]
        scores=mask_logits(model,scores,source,'@fwd')
        free_eos.append(float(scores.softmax(-1)[eos]))
        index=int(scores.argmax())
        if index==eos:
            terminated=True
            break
        free.append(decoded(model,source,index))
        prefix.append(index)
    record=dict(id=row['id'],family=row['family'],text=text,gold=gold,ordered=ordered,expected_length=len(gold),
          forced_tokens=forced_tokens,forced_correct=[word==truth for word,truth in zip(forced_tokens,[*gold,'@end'])],
          forced_pointer_index_correct=[index in options for index,options in zip(predicted,accepted)],
          raw_forced_eos=raw_eos,masked_forced_eos=masked_eos,free_tokens=free,free_eos=free_eos,
          expected_eos_index=len(gold),terminated=terminated,free_length=len(free),
          first_error=first_error([*gold,'@end'],free+(['@end'] if terminated else [])),
          raw_input_tokens=len(source),padding_tokens=int(pad.sum()),
          proposed=parse(free) if terminated else [])
    return record


def first_error(expected,actual):
    return next((i for i,(before,after) in enumerate(zip(expected,actual)) if before!=after),
                min(len(expected),len(actual)) if len(expected)!=len(actual) else None)


def gradient_alignment(model, records):
    from learner091r2 import stream
    partitions=[]
    model.eval()
    parameters=tuple(p for p in model.parameters() if p.requires_grad)
    for row in records:
        text=row.get('text') or row['seed']
        english=tokens(text)
        semantic=stream(row['operations'])
        pair=[Translator.loss(model,english,semantic,'@fwd',model.context(text)),
              Translator.loss(model,semantic,english,'@rev',model.context(None))]
        directions=[torch.autograd.grad(loss,parameters,allow_unused=True) for loss in pair]
        groups={}
        for (name,_),left,right in zip(model.named_parameters(),*directions):
            if left is None or right is None:
                continue
            group='.'.join(name.split('.')[:2])
            sums=groups.setdefault(group,[0.,0.,0.])
            sums[0]+=float((left*right).sum())
            sums[1]+=float(left.square().sum())
            sums[2]+=float(right.square().sum())
        partitions.append(dict(id=row['id'],family=row['family'],forward=float(pair[0]),reverse=float(pair[1]),
              groups={group:dict(cosine=dot/max((a*b)**.5,1e-12),forward_l2=a**.5,reverse_l2=b**.5)
                      for group,(dot,a,b) in groups.items()}))
    return partitions


def audit(args):
    import importlib.util
    import random
    from collections import Counter
    from corpus091r3 import load,sha,write
    from fit091r3 import load_model
    from lessons091r2 import lesson
    historical=ROOT/'NEXUS-091R3'
    spec=importlib.util.spec_from_file_location('nexus091r4_phase_a_native',historical/'run.py')
    r3=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(r3)
    r3.verify()
    b=historical/'runs/diagnostic-v1/B'
    c=historical/'runs/diagnostic-v2/C'
    selected=load(historical/'runs/diagnostic-v2/B/fit.json')
    _,core,_,_,_,_=r3.setup(args.device)
    records=load(c/'dataset.json')
    if sha(c/'dataset.json')!=load(c/'dataset.seal.json')['sha256']:
        raise ValueError('Recovered curriculum changed')
    original=load(b/'dataset.json')
    if sha(b/'dataset.json')!=load(b/'dataset.seal.json')['sha256']:
        raise ValueError('Original pilot corpus changed')
    study=[]
    for family in ('declaration','transition','objective','composition'):
        study.extend(random.Random(91423).sample([x for x in original if x['family']==family],6))
    dev=[lesson('dev',i) for i in range(24)]
    data={}
    for name,path in [('selected',Path(selected['selected'])),('terminal',b/'learner-step-0128.pt')]:
        model,checkpoint=load_model(path,core)
        if name=='selected' and sha(path)!=selected['selected_sha256']:
            raise ValueError('Selected R3 checkpoint digest mismatch')
        model.eval()
        from learner091r2 import transferable,stream
        if not all(transferable(row) and len(stream(row['operations']))+1<CAP for row in records):
            raise ValueError('Some targets exceed the inherited context or do not serialize')
        data[name]=dict(checkpoint=str(path.resolve()),sha256=sha(path),step=checkpoint['step'],
            study=[trace_row(model,row) for row in study],development=[trace_row(model,row) for row in dev])
        if name=='selected':
            data['gradient_alignment']=gradient_alignment(model,study[::5])
        print('AUDIT',name,'study',len(study),'development',len(dev),flush=True)
    logs=[json.loads(line) for line in (b.parent/'diagnostics.jsonl').read_bytes().splitlines()]
    doubled=Counter()
    for step in range(1,129):
        rng=random.Random(91202+step)
        doubled.update(original[rng.randrange(len(original))]['family'] for _ in range(2))
    data.update(corpus=dict(size=len(records),operations=dict(Counter(op['op'] for r in records for op in r['operations'])),
        max_target=max(len(slots(r['operations']))+1 for r in records),
        max_source=max(len(tokens(r['text']))+1 for r in records)),
        prior_sampler_exposure=dict(doubled),training_events=sum(r.get('stage')=='TRAIN' for r in logs),
        frozen_unchanged=core.unchanged())
    write(args.out/'phase-a.json',data)


if __name__=='__main__':
    import argparse
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out',required=True,type=Path)
    parser.add_argument('--device',choices=('cpu','cuda'),default='cuda')
    args=parser.parse_args()
    args.out=args.out.resolve()
    if not args.out.is_relative_to(Path(__file__).resolve().parent/'runs'):
        parser.error('--out must lie inside NEXUS-091R4/runs')
    args.out.mkdir(parents=True,exist_ok=False)
    audit(args)
