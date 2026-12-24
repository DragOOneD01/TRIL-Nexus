"""Frozen semantic investigation across real bounded decoder proposals."""
from collections import Counter
import json

import torch

from bridge081 import execute
from nexus010 import Journal
import nexus010
import nexus012r6 as epistemic
from nexus015ir3 import EvidenceMemory
from nexus021r1 import graph
from nexus076r2 import feedback_route

ABSTAIN=epistemic.ABSTAIN


def normalized(frames):
    return [tuple(x.casefold() if isinstance(x,str) else x for x in f) for f in frames]


def inconsistent(left,right):
    if left[0]!=right[0]:
        return False
    if left[0]=='@stock' and left[1:3]==right[1:3]:
        return (left[3]==right[3] and left[4]!=right[4]) or (left[4] and right[4] and left[3]!=right[3])
    if left[0]=='@edge' and left[-1] and right[-1] and left[2]==right[2]:
        if left[1]==right[3] and left[3]==right[1] and left[1]!=left[3]:
            return True
    return left[0] in ('@edge','@identity') and left[:-1]==right[:-1] and left[-1]!=right[-1]


def evidence_cards(proposals,facts,scope,closed):
    facts=normalized(facts)
    scope=normalized(scope)
    claims=[normalized(p['frames']) for p in proposals]
    cards=[]
    for f in facts+scope:
        values=[]
        for candidate in claims:
            if f in candidate:
                values.append(2)
            elif any(inconsistent(f,k) for k in candidate) or (closed and candidate):
                values.append(16)
            else:
                values.append(ABSTAIN)
        cards.append((f,values))
    if closed and facts+scope:
        expected=Counter(facts+scope)
        cards.append((('closed ledger coverage',),[2 if Counter(c)==expected else 16 for c in claims]))
    # Choose useful public distinguishing tests before filling the native fixed aperture.
    return sorted(cards,key=lambda item:len(set(item[1])),reverse=True)[:4]


def investigate(cognitive,proposals,facts,scope,closed,case):
    if any(inconsistent(a,b) for i,a in enumerate(normalized(facts)) for b in normalized(facts)[i+1:]):
        return None,dict(status='CONTRADICTORY_INDEPENDENT_EVIDENCE',events=[],acquisitions=0)
    cards=evidence_cards(proposals,facts,scope,closed)
    if not cards:
        return None,dict(status='NO_DISTINGUISHING_EVIDENCE',events=[],acquisitions=0)
    worlds=[i%len(proposals) for i in range(8)]
    payload=dict(n=[.5]*3,b=[.5]*3,preds=worlds,wp=[],cards=[])
    for _,predictions in cards:
        payload['wp'].append([predictions[i] for i in worlds])
        payload['cards'].append(dict(certified=True,accuracy=1.))
    while len(payload['cards'])<4:
        payload['wp'].append([ABSTAIN]*8)
        payload['cards'].append(dict(certified=False,accuracy=0.))
    seen={i:ABSTAIN for i in range(len(cards),4)}
    journal=EvidenceMemory(nexus010,Journal())
    events=[]
    selection=None
    for _ in range(5):
        live=epistemic.allowed(payload,seen)
        if not live:
            break
        posterior=epistemic.neural(cognitive.engine.verifier,payload,seen,cognitive.rt.d)
        represented={worlds[i] for i in live}
        observed=[i for i in seen if i<len(cards)]
        certain=epistemic.consensus(payload,live)
        support=any(cards[i][1][certain]==2 for i in observed) if certain!=ABSTAIN else False
        events.append(dict(observed=observed,remaining=sorted(represented),posterior=posterior,supported=support))
        if certain!=ABSTAIN and support:
            selection=certain
            break
        weights=epistemic.normalized([p if i in live else 0. for i,p in enumerate(posterior)])
        pick=epistemic.choose(payload,seen,weights,logical=True)
        if pick is None or pick>=len(cards):
            break
        seen[pick]=2
        provenance='public-observation:'+str(pick)
        journal.record(case,provenance,2,json.dumps(cards[pick][0]))
        receipt,value,conflict=journal.lookup(case,provenance)
        events[-1].update(next_card=pick,statement=cards[pick][0],receipt=receipt,
                          verified_readback=value,source_conflict=conflict)
    return selection,dict(status='SUPPORTED' if selection is not None else 'UNRESOLVED',
                          events=events,acquisitions=sum(i<len(cards) for i in seen))


def bind_branch(cognitive,index,budget,case,condition):
    """Use a scoped observation-backed link. The graph encodes the retrieved
    choice and does not infer a fact from a hypothetical translation."""
    rt=cognitive.rt
    r=rt.r9
    start=r.SYMBOLS[0]
    aliases=list(r.SYMBOLS[1:budget+1])
    target=aliases[index]
    edges=((start,target),)
    typed=r.Input(case,tuple(('R',a,b) for a,b in edges),edges,start,(('R','forward'),),start,'mixed',r.N,'base')
    models=rt.models
    args=rt.d,rt.a.batch
    seed=[[r.IDX[aliases[0]]]]
    trace=dict(target=target,candidate_symbols=aliases,source='012R6 observation consensus')
    if condition=='binding':
        ranked=r.propose(models['core'],[(typed,0,start)],*args)[0]
        trace['rank1']=r.SYMBOLS[ranked[0]]
        return ranked[0]==r.IDX[target],trace
    outcome=r.repair(models['core'],models['verifier'],[typed],seed,
                     'verify' if condition=='verification' else 'top4',1,rt.vth,*args)[0]
    trace['009']=outcome
    return outcome['trace']==[r.IDX[target]],trace


def localized_feedback(cognitive,index,case,verified=True):
    rt=cognitive.rt
    r=rt.r9
    start,witness,target,wrong=r.SYMBOLS[:4]
    edges=((start,witness),(witness,target))
    typed=r.Input(case,tuple(('R',a,b) for a,b in edges),edges,start,(('R','forward'),),start,'mixed',r.N,'base')
    native=r.r6.Input(case,edges,start,'forward',2,'base')
    value,trace=feedback_route(rt,native,typed,{target:index,wrong:-1},wrong,verified)
    if value!=index or not trace.get('accepted'):
        return None,trace
    return [1.,1.,trace['base_mass'],trace['reinjected_mass'],
            float(trace['accepted']),trace['native_008_logit']],trace


def compose(cognitive,frames,facts,scope,case):
    """Schedule composition through the 021R1 learned Frontier."""
    catalog=(('independent',('public',),'checked_public'),
             ('bind_selected',('proposals',),'checked_proposals'),
             ('compose',('checked_public','checked_proposals'),'result'))
    state=dict(public=tuple(facts),proposals=tuple(frames))
    steps=[]
    calls=0
    for i in range(len(catalog)):
        ready,aliases,goal,edges,size=graph(catalog,state,set(),'result',81401+i)
        if not ready:
            break
        pred,n=cognitive.engine.core.composer.paths(edges,[aliases[x[0]] for x in ready],
                                                  goal,size,case)
        calls+=n
        reachable=[(d['distance'],j) for j,d in enumerate(pred) if 0<d['distance']<16]
        steps.append(dict(ready=[x[0] for x in ready],frontier=pred))
        if not reachable:
            break
        _,j=min(reachable)
        name,_,out=ready[j]
        steps[-1]['selected']=name
        if name=='independent':
            state[out]=execute(cognitive,scope,facts)
        elif name=='bind_selected':
            state[out]=execute(cognitive,frames,facts)
        else:
            state[out]=state['checked_proposals']
    independent=state.get('checked_public')
    if independent is None:
        independent=execute(cognitive,scope,facts)
    return state.get('result',execute(cognitive,(),())),independent,dict(calls=calls,steps=steps,
           frontier_steps=sum(p.get('steps',0) for step in steps for p in step['frontier']),
           completed='result' in state)
