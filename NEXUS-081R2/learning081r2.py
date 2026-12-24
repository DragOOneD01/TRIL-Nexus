"""Training-only pointer and geometry diagnostics, with one intervention per arm."""
from collections import Counter
import math

import torch
from torch.nn import functional as F

from bridge081 import FIELDS, execute, stream, words
from curriculum081 import render
from curriculum081r2 import dev_rows
from diagnostics081r2 import comparison
from examiner081 import same, score

TARGETS = dict(atomic_forward=.85,atomic_reverse=.85,entity_copy=.90,
               quantity_preserved=.95,equivalence=.85,native_behavior=.85)


def teacher_states(model, row):
    src=words(row['text'])
    tokens,mem,pad=model.encode(src,'@fwd',model.context(row['text']))
    clauses,clause=[],0
    for token in tokens:
        clauses.append(clause)
        clause+=token in ('.','?','!')
    y=[model.ids['@start']]
    slots=[]
    for i,frame in enumerate(row['graph']):
        fields=FIELDS[frame[0]]
        for j,token in enumerate(stream([frame])):
            matching=[k for k in range(1,len(tokens)) if tokens[k]==token]
            if token in model.ids:
                y.append(model.ids[token])
            elif matching:
                role=fields[j-1]
                local=[k for k in matching if clauses[k]==i]
                slots.append((len(y)-1,role,matching,local or matching))
                y.append(len(model.vocab)+matching[0])
            else:
                return None, []
    logits=model.net.decode(mem,pad,torch.tensor([y],device=model.device))[0]
    return logits,slots


def pointer_loss(model, row):
    logits,slots=teacher_states(model,row)
    if not slots:
        return None
    loss=[]
    for step,role,matching,local in slots:
        if role not in ('owner','entity','source','target','quantity'):
            continue
        token_scores=F.log_softmax(logits[step],dim=0)
        allowed=[len(model.vocab)+i for i in local]
        loss.append(-torch.logsumexp(token_scores[allowed],dim=0))
    return torch.stack(loss).mean() if loss else None


@torch.no_grad()
def forced_pointer_metrics(model, rows):
    counts={}
    for row in rows:
        logits,slots=teacher_states(model,row)
        for step,role,matching,local in slots:
            # Exclude the direction marker, matching the runtime pointer support.
            pos=int(logits[step,len(model.vocab)+1:].argmax())+1
            counts.setdefault(role,Counter()).update(total=1,token_rank1=pos in matching,
                occurrence_rank1=pos in local,copied_rank1=int(logits[step].argmax()) in
                [len(model.vocab)+k for k in matching])
    return counts


@torch.no_grad()
def trace_attention(model,row):
    """Observe the original cross-attention using a post hoc, gold-prefix probe."""
    layer=model.net.decoder.layers[-1].multihead_attn
    captured=[]

    def request_weights(_module,args,kwargs):
        return args,dict(kwargs,need_weights=True,average_attn_weights=False)

    pre=layer.register_forward_pre_hook(request_weights,with_kwargs=True)
    post=layer.register_forward_hook(lambda _module,_args,result: captured.append(result[1]))
    try:
        logits,slots=teacher_states(model,row)
    finally:
        pre.remove()
        post.remove()
    tokens=['@fwd',*words(row['text'])]
    if not captured or logits is None:
        return dict(tokens=tokens,slots=[])
    heads=captured[-1][0]
    return dict(tokens=tokens,slots=[
        dict(role=role,gold_positions=matching,
             cross_attention_top_by_head=heads[:,step].argmax(dim=-1).tolist(),
             gold_attention_mass_by_head=heads[:,step,matching].sum(-1).tolist(),
             pointer_top=logits[step,len(model.vocab)+1:].topk(min(3,len(tokens)-1)).indices.add(1).tolist())
        for step,role,matching,_ in slots
    ])


def component_gradients(model, alignment, supervised):
    params=tuple(model.net.encoder.parameters())
    def magnitude(term):
        grads=torch.autograd.grad(term,params,retain_graph=True,allow_unused=True)
        return math.sqrt(sum(float(g.detach().square().sum()) for g in grads if g is not None))
    return dict(encoder_alignment_l2=magnitude(alignment),encoder_forward_l2=magnitude(supervised))


@torch.no_grad()
def detailed_dev(model,cognitive):
    totals={}
    compound=[]
    for row in dev_rows():
        expected=row['graph']
        forward=model.forward_proposal(row['text'])
        inverse=model.reverse(expected)
        cycle1=model.reverse(forward['frames'])
        cycle2=model.forward_proposal(inverse['text']) if inverse.get('text') else {}
        native=execute(cognitive,forward['frames'],row['public'])
        native_ref=execute(cognitive,expected,row['public'])
        vectors=[model.representation(words(row[k]),'@fwd',model.context(row[k]))
                 for k in ('text','paraphrase','distractor')]
        eq=comparison(*vectors)
        result=score(row,dict(proposal=dict(initial=forward,revised=forward,status='HYPOTHESIS',native=native),
                              native_input=expected,reverse=inverse,answer=model.reverse(native['outputs']),
                              cycle1=cycle1,cycle2=cycle2,equivalence=eq['separated']),native_ref)
        families=['all',row['family']]
        if row['family'] in ('entity','quantity','item','negation','identity','negative-identity','direction','negative-edge'):
            families.append('atomic')
        for family in families:
            bucket=totals.setdefault(family,{})
            for key,val in result.items():
                if val is not None:
                    pair=bucket.setdefault(key,[0,0])
                    pair[0]+=int(val)
                    pair[1]+=1
        compound.append(dict(id=row['id'],grade=result,equivalence=eq))
    return dict(metrics=totals,rows=compound,forced_pointer=forced_pointer_metrics(model,dev_rows()))


def convergence(dev):
    all_cases=dev['metrics']['all']
    atom=dev['metrics']['atomic']
    counts={**{k:all_cases.get(k,[0,0]) for k in ('entity_copy','quantity_preserved','equivalence','native_behavior')},
            'atomic_forward':atom['forward'],'atomic_reverse':atom['reverse']}
    return {k: counts[k][1]>0 and counts[k][0]/counts[k][1]>=goal for k,goal in TARGETS.items()}
