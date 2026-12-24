"""Grounded programs and independently attested lexical fragments."""

import json
from itertools import groupby

import grammar085 as g
from alignment086r2 import segments, is_negative
from quant086 import (Unresolved, token_value, candidate_memory, frames as old_frames, extract)


PROGRAM='equivalence.program'
FRAGMENT='equivalence.fragment'
g.CONTRACTS.update({PROGRAM:PROGRAM,FRAGMENT:FRAGMENT})
TYPES={'E','N','I','A','P','G'}
MAX_PATHS=6


def structure(tokens, marks, punctuation):
    """Derive a lexical-gap program from independently grounded slot occurrences."""
    positions=sorted((int(i),t) for i,t in marks.items())
    if not positions or any(i>=len(tokens) or i<0 or t not in TYPES for i,t in positions):
        raise ValueError('Malformed grounded occurrences')
    boundaries=[-1,*(i for i,_ in positions),len(tokens)]
    gaps=[g.words(tokens[a+1:b]) for a,b in zip(boundaries,boundaries[1:])]
    core=max(range(len(gaps)),key=lambda i:(len(gaps[i]),-i))
    if not gaps[core]:
        raise ValueError('An operation needs lexical evidence beyond its slots.')
    return [punctuation,[t for _,t in positions],core,list(gaps[core])],gaps,positions


def proposals(layout, domain):
    places={kind:[i for i,t in enumerate(layout) if t==kind] for kind in TYPES}
    definitions={
        'quantity': (('init','add','sub','negated_init'),{'owner':'E','quantity':'N','item':'I'}),
        'objective': (('current','initial'),{'owner':'E','item':'I'}),
        'property': (('attribute_query',),{'owner':'G','item':'I','property':'P'}),
        'edge': (('edge',),{'source':'E','destination':'E'}),
    }
    ops,fields=definitions[domain]
    fields=dict(fields)
    if places['A']:
        fields['attribute']='A'
    options=[]
    for reverse in (False,True) if domain=='edge' else (False,):
        remaining={key:list(positions) for key,positions in places.items()}
        if reverse:
            remaining['E'].reverse()
        try:
            binding={role:remaining[kind].pop(0) for role,kind in fields.items()}
        except IndexError as exc:
            raise ValueError('Grounding does not fit the requested native contract') from exc
        if any(remaining.values()):
            raise ValueError('Unused grounding occurrence')
        options.extend(dict(operation=op,binding=binding) for op in ops)
    return options


def bind(program, values):
    return dict(op=program['operation'],**{role:values[i] for role,i in program['binding'].items()})


def fragment_key(key, program, position, fragment):
    # Fragments can recombine across lexical anchors only when the full typed
    # layout, argument permutation and cognitive contract agree.
    return [key[0],key[1],program,position,list(fragment)]


def accepted_programs(store):
    indexed=[]
    for row in store.journal.active():
        kind,encoded=json.loads(row.id)
        if kind==PROGRAM:
            op=store.licensed(kind,encoded)
            if op:
                indexed.append((json.loads(encoded[0]),op))
    return indexed


def accepted_fragments(store):
    result={}
    for row in store.journal.active():
        kind,encoded=json.loads(row.id)
        if kind==FRAGMENT and store.licensed(kind,encoded):
            punctuation,shape,program,position,fragment=json.loads(encoded[0])
            result.setdefault(g.encode([punctuation,shape,program,position]),[]).append(tuple(fragment))
    return result


def read_slot(token, kind, store):
    if kind=='N':
        return token_value(token,'$N',(),store)
    if kind=='G':
        if not token.endswith("'s") or not token[:-2].isalpha():
            raise Unresolved('Possessor morphology is unresolved')
        return token[:-2]
    if not token.isalpha() or is_negative(token):
        raise Unresolved('Expected a grounded argument word')
    return token


def match(tokens,offset,punctuation,store,programs,fragments):
    """Bounded lexical-gap search, preserving each consumed occurrence."""
    words=g.words(tokens)
    results=[]
    for key,record in programs:
        mark,shape,core,anchor=key
        if mark!=punctuation or not any(words[i:i+len(anchor)]==tuple(anchor) for i in range(len(words))):
            continue
        program=record['binding_constraint']
        beam=[(0,[],[],[])]
        for i in range(len(shape)+1):
            allowed=[tuple(anchor)] if i==core else fragments.get(g.encode([mark,shape,program,i]),[])
            branches=[]
            for start,args,spans,cues in beam:
                for phrase in allowed:
                    stop=start+len(phrase)
                    if words[start:stop]!=phrase:
                        continue
                    trace=[*cues,dict(position=i,span=[offset+start,offset+stop],tokens=phrase)]
                    if i==len(shape):
                        if stop==len(words):
                            branches.append((stop,args,spans,trace))
                        continue
                    if stop==len(words):
                        continue
                    try:
                        value=read_slot(words[stop],shape[i],store)
                    except Unresolved:
                        continue
                    branches.append((stop+1,[*args,value],[*spans,[offset+stop,offset+stop+1]],trace))
            beam=branches[:MAX_PATHS]
            if not beam:
                break
        for _,args,spans,cues in beam:
            roles={role:dict(value=args[i],span=spans[i]) for role,i in program['binding'].items()}
            results.append(dict(operation=bind(program,args),anchor=anchor,lexical_evidence=cues,
                                arguments=roles,program_key=key,revision=record['revision'],
                                provenance=record['support'],unmatched=[]))
    distinct={}
    for row in results:
        key=g.encode([row['operation'],row['arguments']])
        distinct.setdefault(key,row)
    return list(distinct.values())


def segment_alignments(records, learned, base, established):
    programs=accepted_programs(learned)
    fragments=accepted_fragments(learned)
    known={n for op in established for n in (op['owner'],op.get('recipient')) if n}
    traced=[]
    for index,record in enumerate(records):
        inherited=None
        for lo,hi,boundary in segments(record,base):
            tokens=record['tokens'][lo:hi]
            punctuation=boundary['token'] if boundary['kind']=='clause_boundary' else '.'
            fresh=match(tokens,lo,punctuation,base,programs,fragments)
            if not fresh:
                # The learned 085 separator can leave an elliptical 086R1 inventory tail.
                for cue,operation in old_frames(base):
                    if (operation['status']!='verified' or len(cue)!=len(tokens)
                            or any(not part.startswith('$') and part!=t.casefold()
                                   for part,t in zip(cue,tokens))):
                        continue
                    try:
                        binding=operation['binding_constraint']
                        op=extract(tokens,record['native_roles'][lo:hi],cue,binding,known,base,inherited)
                    except Unresolved:
                        continue
                    if not any(is_negative(t.casefold()) for t in tokens):
                        arguments={role:dict(value=op[role],span=[lo+i,lo+i+1] if i is not None else None)
                                   for role,i in binding['binding'].items()}
                        fresh.append(dict(operation=op,arguments=arguments,source='086R1',
                                          unmatched=[]))
            if len(fresh)==1 and fresh[0]['operation']['op'] in ('init','add','sub','amend'):
                inherited=fresh[0]['operation']['owner']
                known.add(inherited)
            else:
                inherited=None
            traced.append(dict(record=index,span=[lo,hi],text=tokens,punctuation=punctuation,
                               candidates=fresh,unmatched=[] if fresh else tokens))
    return traced
