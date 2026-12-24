"""Causal diagnostics. Gold donors never enter the raw-language examination."""
import random

import torch

from bridge081 import effect,words
from cognition081r4 import compose
from capture083 import roles_for
import nexus019r1 as geometry


@torch.no_grad()
def donor(model,row,space):
    if space=='Academy':
        tokens,hidden,_=model.academy.encode([row['text']])
        return hidden[0], roles_for(tokens[0],row['roles'])
    source=words(row['text'])
    _,hidden,_=model.encode(source,'@fwd',model.context(row['text']))
    return hidden[0],roles_for(source,row['roles'],1)


def decode(model,cognitive,row):
    proposal=model.forward_proposal(row['text'])
    output,_,dispatch=compose(cognitive,proposal['frames'],(),(),row['id'])
    return dict(frames=proposal['frames'],tokens=proposal['tokens'],native=output,
                frontier=dispatch,answer=model.reverse(output['outputs']).get('text'))


@torch.no_grad()
def semantic_patches(model,cognitive,rows):
    axes={'entity':'owner','object':'item','quantity':'quantity',
          'direction':'source','negation':'quantity','query':'owner'}
    by={r['id']:r for r in rows}
    pairs=[r for r in rows if r['split']=='exam' and r['axis'] in axes and r['view']==0]
    results=[]
    for base in pairs:
        stem=base['triplet']
        equivalent,contrast=[by[stem+'-'+str(i)] for i in (1,2)]
        shuffled=next(r for r in pairs if r['axis']==base['axis'] and r['id']!=base['id'])
        role=axes[base['axis']]
        baseline=decode(model,cognitive,base)
        for space,module in [('Academy',model.academy.model.norm2),('Translator',model.net.encoder)]:
            _,positions=donor(model,base,space)
            conditions=[
                ('same_meaning_transfer',equivalent,role,role),
                ('semantic_contrast',contrast,role,role),
                ('shuffled',shuffled,role,role),
                ('swapped_roles',equivalent,role,'target' if role=='source' else 'item' if role=='owner' else 'owner')]
            if base['axis']=='query':
                conditions.append(('within_question_quantity_swap',base,'quantity','quantity_second'))
            for condition,other,target_role,donor_role in conditions:
                vectors,dmap=donor(model,other,space)
                origin=positions.get(target_role,[])
                replacement=dmap.get(donor_role,[])
                if not origin or not replacement:
                    continue
                replacement_vector=vectors[replacement].mean(0)
                hit=[]
                def splice(_m,_args,state):
                    x=state.clone()
                    x[:,origin,:]=replacement_vector.to(device=state.device,dtype=state.dtype)
                    hit.append(True)
                    return x
                handle=module.register_forward_hook(splice)
                try:
                    output=decode(model,cognitive,base)
                finally:
                    handle.remove()
                if not hit:
                    raise RuntimeError('intervention hook was not exercised')
                results.append(dict(id=base['id'],donor=other['id'],axis=base['axis'],space=space,
                                    condition=condition,role=target_role,donor_role=donor_role,
                                    destination_positions=origin,donor_positions=replacement,
                                    donor_value_in_recipient=str(other['roles'].get(donor_role,'')).casefold() in
                                    {token.casefold() for token in words(base['text'])},
                                    baseline=baseline,patched=output,
                                    frames_changed=output['frames']!=baseline['frames'],
                                    native_outputs_changed=output['native']['outputs']!=baseline['native']['outputs'],
                                    native_decisions_changed=effect(output['native'])!=effect(baseline['native'])))
    return results


@torch.no_grad()
def native_rectangles(cognitive):
    rt=cognitive.rt
    _,_,donors,manifest=geometry.manifest(83033)
    # Six independent held-out rectangles × four role interventions.
    subset=manifest[:24]
    targets=[tuple(row['target']) for row in subset]
    pairs=set(targets)
    for a,b in targets:
        u,v=donors[a,b]
        pairs.update(((a,v),(u,b),(u,v),(b,a)))
    for row in subset:
        pairs.add(tuple(row['base_edges'][row['slot']]))
    bank=geometry.encode(rt.r6,sorted(pairs),rt.d,rt.a.batch)['last']
    corners=geometry.rectangles(bank,targets,donors)
    slots=[row['slot'] for row in subset]
    base=[geometry.native(row['base_edges'],row['query'],row['direction'],row['hops']) for row in subset]
    expected=[geometry.native(row['target_edges'],row['query'],row['direction'],row['hops']) for row in subset]
    actual=geometry.rollout(rt.r6,base,rt.d,rt.arm)
    goal=geometry.rollout(rt.r6,expected,rt.d,rt.arm)
    order=list(range(len(targets)))
    random.Random(83035).shuffle(order)
    conditions={
        'reference_activation':torch.stack([bank[ab] for ab in targets]),
        'rectangle':torch.stack([corners[ab] for ab in targets]),
        'swapped_entity_roles':torch.stack([bank[b,a] for a,b in targets]),
        'shuffled':torch.stack([bank[targets[j]] for j in order]),
    }
    output={}
    for name,vectors in conditions.items():
        prediction=geometry.rollout(rt.r6,base,rt.d,rt.arm,vectors,slots)
        output[name]=[dict(id=row['id'],kind=row['kind'],
                           **geometry.compare(prediction[i],goal[i],row['expected'],actual[i]))
                      for i,row in enumerate(subset)]
    return output
