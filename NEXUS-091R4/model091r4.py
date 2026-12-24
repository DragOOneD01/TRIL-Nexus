"""Batch the unchanged R9 translator and calculate training-only supervision."""

import torch
import torch.nn.functional as F
from nexus028r8_model import encode_ngrams, token_shape
from learner091r2 import CAP, CONTROL, parse, stream, tokens
from lessons091r2 import output_frame
from diagnose091r4 import decoded, first_error, make_target, slots


OP_TOKENS=tuple(sorted(CONTROL-{'@none','@value'}))
OP_WEIGHT=.30
ROLE_WEIGHT=.20
COVERAGE_WEIGHT=.35
EOS_WEIGHT=.25


def encode_batch(model,sources,directions,contexts):
    rows=[[label,*source] for label,source in zip(directions,sources,strict=True)]
    width=max(map(len,rows))
    if width>CAP:
        raise ValueError('Source exceeds the original 081 token capacity')
    ids=torch.tensor([[model.ids.get(w,1) for w in row]+[0]*(width-len(row)) for row in rows],device=model.device)
    shapes=torch.tensor([[token_shape(w) for w in row]+[0]*(width-len(row)) for row in rows],device=model.device)
    grams,offsets=encode_ngrams(rows,width,model.device)
    memory,pad=model.net.encode(ids,shapes,grams,offsets,torch.stack(contexts))
    return rows,memory,pad


def prepare(model,sources,directions,contexts,expected):
    rows,mem,pad=encode_batch(model,sources,directions,contexts)
    targets=[make_target(model,row,y) for row,y in zip(rows,expected,strict=True)]
    length=max(len(ids)-1 for ids,_ in targets)
    width=pad.shape[1]
    vocab=len(model.vocab)
    prefix=torch.tensor([ids[:-1]+[0]*(length-len(ids)+1) for ids,_ in targets],device=model.device)
    logits=model.net.decode(mem,pad,prefix)
    vocab_gold=[[0]*length for _ in rows]
    matches=[[[False]*width for _ in range(length)] for _ in rows]
    is_copy=[[False]*length for _ in rows]
    active=[[False]*length for _ in rows]
    for i,(_,options) in enumerate(targets):
        for j,allowed in enumerate(options):
            active[i][j]=True
            if allowed[0]>=vocab:
                is_copy[i][j]=True
                for position in allowed:
                    matches[i][j][position-vocab]=True
            else:
                vocab_gold[i][j]=allowed[0]
    logp=logits.log_softmax(-1)
    regular=-logp.gather(2,torch.tensor(vocab_gold,device=model.device)[...,None]).squeeze(-1)
    pointer=-torch.logsumexp(logp[:,:,vocab:].masked_fill(
        ~torch.tensor(matches,device=model.device,dtype=torch.bool),-1e9),dim=-1)
    mask=torch.tensor(active,device=model.device,dtype=torch.bool)
    nll=torch.where(torch.tensor(is_copy,device=model.device,dtype=torch.bool),pointer,regular)
    return rows,mem,pad,logits,nll,mask


def training_loss(model,records,cache,arm):
    inputs,directions,contexts,targets,weights,tag_lists=[],[],[],[],[],[]
    for row in records:
        english=tokens(row['text'])
        formal=stream(row['operations'])
        if row['id'] not in cache:
            cache[row['id']]=model.context(row['text']).detach().cpu()
        declaration=len(row['operations'])==1 and row['operations'][0]['op']=='init'
        inputs.extend((english,formal))
        directions.extend(('@fwd','@rev'))
        contexts.extend((cache[row['id']].to(model.device),model.context(None)))
        targets.extend((formal,english))
        weights.extend((.5,.25 if declaration else .5))
        tag_lists.extend((slots(row['operations']),None))
        if declaration:
            op=row['operations'][0]
            value=output_frame(op['owner'],op['item'],op.get('attribute'),row['certificate']['answer'])
            inputs.append(stream([value]))
            directions.append('@rev')
            contexts.append(model.context(None))
            targets.append(english)
            weights.append(.25)
            tag_lists.append(None)
    _,_,_,logits,nll,active=prepare(model,inputs,directions,contexts,targets)
    per_example=(nll*active).sum(1)/active.sum(1)
    base=(per_example*per_example.new_tensor(weights)).sum()/len(records)
    zero=base.new_zeros(())
    operation=role=coverage=eos=zero
    if arm!='A':
        op_ids=[model.ids[tag] for tag in OP_TOKENS]
        op_indices={tag:i for i,tag in enumerate(OP_TOKENS)}
        operations,roles,tails,early=[],[],[],[]
        for i,labels in enumerate(tag_lists):
            if labels is None:
                continue
            tags=[(j,word) for j,(kind,word,_) in enumerate(labels) if kind=='op']
            positions=[j for j,_ in tags]
            gold=[op_indices[word] for _,word in tags]
            operations.append(F.cross_entropy(logits[i,positions][:,op_ids],
                                               torch.tensor(gold,device=model.device)))
            roles.append(nll[i,[j for j,(kind,_,_) in enumerate(labels) if kind!='op']].mean())
            if arm=='C' and len(tags)>1:
                first_later=positions[1]
                tails.append(nll[i,first_later:len(labels)+1].mean())
                # Only legal semantic boundaries with another annotated operation.
                scores=logits[i,positions[1:]]
                all_prob=scores.logsumexp(-1)
                without_end=scores.clone()
                without_end[:,model.ids['@end']]=-torch.inf
                early.append((all_prob-without_end.logsumexp(-1)).mean())
        operation=torch.stack(operations).mean()
        role=torch.stack(roles).mean()
        if tails:
            coverage=torch.stack(tails).mean()
            eos=torch.stack(early).mean()
    value=base+OP_WEIGHT*operation+ROLE_WEIGHT*role+COVERAGE_WEIGHT*coverage+EOS_WEIGHT*eos
    return value,dict(base=base,operation=operation,role=role,coverage=coverage,premature_eos=eos,
                      target_tokens=sum(len(t)+1 for t in targets))


def inference_mask(model,scores,rows,direction):
    legal=CONTROL|{'@end'}
    invalid=[i for i,w in enumerate(model.vocab) if direction=='@fwd' and w not in legal
             or direction=='@rev' and w.startswith('@') and w!='@end']
    scores=scores.clone()
    scores[...,invalid]=-torch.inf
    width=scores.shape[-1]-len(model.vocab)
    valid=[[(i>0 and not x.startswith('@')) for i,x in enumerate(row)]+[False]*(width-len(row)) for row in rows]
    valid=torch.tensor(valid,device=model.device,dtype=torch.bool)
    if scores.ndim==3:
        valid=valid[:,None,:]
    scores[...,len(model.vocab):].masked_fill_(~valid,-torch.inf)
    return scores


@torch.no_grad()
def decode_batch(model,rows,mem,pad,direction):
    lengths=[min(CAP-1,2*(len(row)-1)+10) for row in rows]
    indices=torch.full((len(rows),1),model.ids['@start'],device=model.device)
    values=[[] for _ in rows]
    probabilities=[[] for _ in rows]
    done=[False]*len(rows)
    stopped=[False]*len(rows)
    eos=model.ids['@end']
    for step in range(max(lengths)):
        scores=inference_mask(model,model.net.decode(mem,pad,indices)[:,-1],rows,direction)
        next_ids=scores.argmax(-1)
        probabilities_batch=scores.softmax(-1)[:,eos].tolist()
        for i,index in enumerate(next_ids.tolist()):
            if done[i]:
                continue
            probabilities[i].append(probabilities_batch[i])
            if index==eos:
                stopped[i]=done[i]=True
            else:
                values[i].append(decoded(model,rows[i],index))
                done[i]=step+1>=lengths[i]
        if all(done):
            break
        indices=torch.cat((indices,next_ids[:,None]),dim=1)
    return values,probabilities,stopped


@torch.no_grad()
def evaluate_sequences(model,records,contexts):
    english=[tokens(row.get('text') or row['seed']) for row in records]
    formal=[stream(row['operations']) for row in records]
    ordered=[slots(row['operations']) for row in records]
    directions=['@fwd']*len(records)
    rows,mem,pad,logits,_,_=prepare(model,english,directions,contexts,formal)
    scores=inference_mask(model,logits,rows,'@fwd')
    ids=scores.argmax(-1).tolist()
    eos=model.ids['@end']
    forced_eos=scores.softmax(-1)[:,:,eos].tolist()
    free,free_eos,stopped=decode_batch(model,rows,mem,pad,'@fwd')
    reverse_rows,reverse_mem,reverse_pad=encode_batch(model,formal,['@rev']*len(records),
                                                      [model.context(None)]*len(records))
    rev,_,rev_stopped=decode_batch(model,reverse_rows,reverse_mem,reverse_pad,'@rev')
    result=[]
    import re
    for i,row in enumerate(records):
        end=len(formal[i])
        forced=[decoded(model,rows[i],idx) for idx in ids[i][:end+1]]
        people={op[k] for op in row['operations'] for k in ('owner','recipient') if k in op}
        text=re.sub(r'\s+([.,!?])',r'\1',' '.join(w.capitalize() if w in people else w
                                                     for w in rev[i])) if rev_stopped[i] else ''
        result.append(dict(id=row['id'],family=row['family'],ordered=ordered[i],gold=formal[i],
            forced=forced,forced_eos=forced_eos[i][:end+1],free=free[i],free_eos=free_eos[i],
            terminated=stopped[i],predicted=parse(free[i]) if stopped[i] else [],reverse=text,
            first_error=first_error([*formal[i],'@end'],free[i]+(['@end'] if stopped[i] else []))))
    return result
