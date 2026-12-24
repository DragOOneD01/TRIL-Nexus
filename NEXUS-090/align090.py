"""Bounded residual occurrence proposals over attested lexical shells."""

from itertools import permutations
from math import log

import torch
import grammar085 as g
from alignment086r2 import is_negative
from quant086 import Unresolved, candidate_memory, frames as base_frames, token_value
from transforms088 import accepted_programs,accepted_fragments
from head090 import OI,RI,features


BEAM=3
MAX_SHELLS=48
MIN_POINTER=.52
ROLE_TYPE={'owner':'$E','recipient':'$E','source':'$E','destination':'$E',
           'attribute':'$A','item':'$I','quantity':'$N'}
FAMILY={
    'owner':{'owner','source','destination','recipient'},
    'recipient':{'owner','source','destination','recipient'},
    'source':{'owner','source','destination','recipient'},
    'destination':{'owner','source','destination','recipient'},
    'attribute':{'attribute'},'item':{'item'},'quantity':{'quantity'},
}


def shells(learned,base):
    results=[]
    fragment=accepted_fragments(learned)
    for key,record in accepted_programs(learned):
        mark,shape,anchor,words=key
        program=record['binding_constraint']
        op=program['operation']
        if op not in OI or op=='edge' or any(r not in RI for r in program['binding']):
            continue
        by_position={i:role for role,i in program['binding'].items()}
        gaps=[(tuple(words),) if i==anchor else tuple(fragment.get(g.encode([mark,shape,program,i]),()))
              for i in range(len(shape)+1)]
        if all(gaps):
            results.append(dict(mark=mark,roles=[by_position[i] for i in range(len(shape))],
                                gaps=gaps,inherited=False,op=op,provenance=record['support'],source='088'))
    for pattern,record in base_frames(base):
        if record['status']!='verified':
            continue
        program=record['binding_constraint']
        op=program['operation']
        bound=program['binding']
        if op not in OI or any(r not in RI for r in bound):
            continue
        slots=sorted((p,role) for role,p in bound.items() if p is not None)
        cuts=[-1,*(p for p,_ in slots),len(pattern)]
        gaps=[(tuple(pattern[a+1:b]),) for a,b in zip(cuts,cuts[1:])]
        mark='?' if op in ('current','initial') else '.'
        results.append(dict(mark=mark,roles=[role for _,role in slots],gaps=gaps,
                            inherited=bound.get('owner',0) is None,op=op,
                            provenance=record['support'],source='086R1'))
    return results


def layouts(words,shell,omission):
    """Keep lexical fragments ordered and preserve each consumed occurrence."""
    beam=[(0,[],[],[],[])]
    roles=shell['roles']
    for i,fragments in enumerate(shell['gaps']):
        next_beam=[]
        for at,positions,cues,empty,missing in beam:
            options=[(fragment,False) for fragment in fragments]
            if omission and not missing and () not in fragments:
                options.append(((),True))
            for phrase,miss in options:
                end=at+len(phrase)
                if words[at:end]!=phrase:
                    continue
                lex=[*cues,dict(span=[at,end],words=list(phrase))] if phrase else cues
                lost=[i] if miss else missing
                if i==len(roles):
                    if end==len(words) and (lex or shell['inherited']):
                        next_beam.append((end,positions,lex,empty,lost))
                elif end<len(words) and (words[end].isalpha() or words[end].isdigit()):
                    next_beam.append((end+1,[*positions,end],lex,[*empty,not phrase and not miss],lost))
        beam=next_beam[:BEAM]
    return beam


def blocks(positions,roles,empty):
    groups=[]
    for i,(p,r) in enumerate(zip(positions,roles,strict=True)):
        if not groups or not empty[i]:
            groups.append(([],[]))
        groups[-1][0].append(p)
        groups[-1][1].append(r)
    return groups


def polarity_allowed(tokens):
    return not any(is_negative(t.casefold()) for t in tokens)


def value_at(token,role,base,known):
    if role=='quantity':
        return token_value(token,'$N',known,base)
    if not token.isalpha():
        raise Unresolved('Unsupported argument spelling')
    if role in FAMILY['owner']:
        ref=candidate_memory(base,'reference',[token.casefold()])
        if ref and ref['binding_constraint']=='single-established-entity':
            if len(known)!=1:
                raise Unresolved('The person referred to is ambiguous')
            return next(iter(known))
    return token.casefold()


def independent(token,role,base,lexical,known):
    word=token.casefold()
    if role=='quantity':
        return (word.isascii() and word.isdecimal()) or bool(candidate_memory(base,'number',[word]))
    if role in FAMILY['owner']:
        return (word in known or bool(lexical.get(word,set())&FAMILY[role]) or
                (token[0].isupper() and not lexical.get(word,set())&{'attribute','item','quantity'}) or
                bool(candidate_memory(base,'reference',[word])) and len(known)==1)
    return bool(lexical.get(word,set())&FAMILY[role])


def assignment_scores(logits, groups):
    beam=[(0.,{},[])]
    for positions,roles in groups:
        if len(roles)>4:
            return []
        # Repeated underlying entity types retain their anchored relative order.
        original=[r for r in roles if ROLE_TYPE[r]=='$E']
        values=logits[positions].softmax(dim=0).cpu()
        scored=[]
        for permutation in permutations(roles):
            if [r for r in permutation if ROLE_TYPE[r]=='$E']!=original:
                continue
            scores=[float(values[i,RI[role]]) for i,role in enumerate(permutation)]
            scored.append((sum(log(max(score,1e-8)) for score in scores),
                           dict(zip(permutation,positions,strict=True)),scores))
        beam=sorted(((score+s,dict(binding,**v),[*p,*q])
                     for score,binding,p in beam for s,v,q in scored),key=lambda x:-x[0])[:BEAM]
    return beam


def proposal(runtime, record,lo,hi,mark,base,known,inherited,observed):
    tokens=record['tokens'][lo:hi]
    if not tokens or not polarity_allowed(tokens):
        return []
    words=g.words(tokens)
    suggestions=[]
    lexical=runtime.residual_lexicon
    hints={k:p-lo for k,p in observed.items() if lo<=p<hi and k in RI}
    for shell in runtime.residual_shells[:MAX_SHELLS]:
        if shell['mark']!=mark or shell['inherited'] and inherited is None:
            continue
        matches=layouts(words,shell,False) or layouts(words,shell,True)
        for _,positions,cues,empty,missing in matches:
            occupied={p for item in cues for p in range(*item['span'])}
            groups=blocks(positions,shell['roles'],empty)
            stable={r:p for ps,rs in groups if len(ps)==1 for p,r in zip(ps,rs,strict=True)}
            z=features(tokens,lexical,hints,stable,occupied,known,set(positions)-set(stable.values()),runtime.rt.d)
            states=record['contextual'][lo:hi].to(runtime.rt.d)
            op=torch.tensor([OI[shell['op']]],device=runtime.rt.d)
            with torch.no_grad():
                logits=runtime.head(states.unsqueeze(0),z.unsqueeze(0),op)[0]
            for score,binding,probabilities in assignment_scores(logits,groups):
                try:
                    values={r:value_at(tokens[p],r,base,known) for r,p in binding.items()}
                except Unresolved:
                    continue
                if shell['inherited']:
                    values['owner']=inherited
                disagreements=[r for r,p in binding.items() if not independent(tokens[p],r,base,lexical,known)]
                ambiguity=any(sum(independent(tokens[p],r,base,lexical,known) for r in rs)>1
                              for ps,rs in groups for p in ps)
                certified=not disagreements and not ambiguity and not missing and min(probabilities,default=0.)>=MIN_POINTER
                suggestions.append(dict(operation=dict(op=shell['op'],**values),
                                        arguments={r:p+lo for r,p in binding.items()},
                                        score=round(score,6),confidence=probabilities,certified=certified,
                                        preserved={r:p+lo for r,p in stable.items()},
                                        lexical_evidence=[dict(span=[lo+x['span'][0],lo+x['span'][1]],
                                                               words=x['words']) for x in cues],
                                        missing_anchor_positions=missing,unmatched=[],
                                        incompatible_roles=disagreements,ambiguity=ambiguity,
                                        provenance=shell['provenance'],source=shell['source']))
    unique={}
    for candidate in sorted(suggestions,key=lambda r:-r['score']):
        key=g.encode([candidate['operation'],candidate['arguments']])
        older=unique.get(key)
        if older is None or candidate['certified'] and not older['certified']:
            unique[key]=candidate
    return list(unique.values())[:BEAM]
