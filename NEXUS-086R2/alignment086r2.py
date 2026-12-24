"""Occurrence-preserving beam alignment of learned inventory frames."""

from dataclasses import dataclass
from itertools import groupby
import re

import grammar085 as g
from quant086 import QUESTIONS, Unresolved, candidate_memory, frames, token_value
from nexus071r3_grounder import TOKEN_ROLES


BEAM = 5
MAX_SPAN = 4
MAX_FRAMES = 8
MAX_TURN_PATHS = 4
MAX_COMPLETE = 8
# Conservative polarity markers already used by the native R14 engine.
NEGATION = {'not', 'never', 'no', 'cannot', 'lacks', 'without'}
MARKERS = {'NEGATION', 'TEMP_MARKER', 'COND_MARKER'}
WORD = re.compile(r"[A-Za-z]+(?:'[A-Za-z]+)?\Z")


@dataclass(frozen=True)
class Path:
    score: float
    locations: tuple = ()
    missing: tuple = ()
    gaps: tuple = ()


def role_at(roles, index):
    return TOKEN_ROLES[int(roles[index])]


def is_negative(word):
    return word in NEGATION or word.endswith("n't")


def segments(record, store):
    for lo, hi, punctuation in g.spans(record['tokens']):
        start = lo
        for i in range(lo, hi):
            if candidate_memory(store, 'separator', [record['tokens'][i].casefold()]):
                yield start, i, {'position': i, 'token': record['tokens'][i], 'kind': 'learned_separator'}
                start = i + 1
        yield start, hi, {'position': hi, 'token': punctuation, 'kind': 'clause_boundary'}


def orders(pattern, words):
    original = tuple(range(len(pattern)))
    yield original, ()
    if ',' not in words:
        return
    seen = {original}
    components = []
    for is_slot, group in groupby(original, key=lambda i: pattern[i].startswith('$')):
        span = tuple(group)
        components.append(span)
        if not is_slot and len(span)>1:
            components.extend(((span[0],),(span[-1],)))
    for block in components:
        rest = tuple(i for i in original if i not in block)
        for order in (block + rest, rest + block):
            # Keep same-type argument order. In particular, reordering cannot swap transfer roles.
            if order in seen or any(
                [i for i in order if pattern[i] == slot] != [i for i in original if pattern[i] == slot]
                for slot in ('$E', '$A', '$I', '$N')
            ):
                continue
            seen.add(order)
            yield order, block


def choices(code, words, record, offset, start, known, inventory, store, reserved):
    roles = record['native_roles']
    for stop in range(start + 1, min(len(words), start + MAX_SPAN) + 1):
        span = words[start:stop]
        phrase = ' '.join(span)
        known_value = (phrase in known if code == '$E' else
                       phrase in inventory.get(code, ()) if code in ('$A','$I') else False)
        polarity = any(is_negative(word) for word in span)
        if polarity or any(word in reserved for word in span):
            return
        if code == '$N' and stop > start + 1:
            if candidate_memory(store, 'number', span):
                yield stop, 1.5
            continue
        if stop > start + 1:
            named = (code == '$E' and all(
                record['tokens'][offset+i][0].isupper() and role_at(roles,offset+i)=='ENTITY'
                for i in range(start,stop)))
            if known_value or named:
                yield stop, 2.5 if known_value else 1.65
            continue
        token_role = role_at(roles, offset + start)
        if code != '$N' and (not WORD.fullmatch(span[0]) or (not known_value and token_role in MARKERS)):
            continue
        entity_signal = token_role == 'ENTITY'
        if code == '$E' and candidate_memory(store, 'reference', span):
            yield stop, 1.6
        elif code == '$N':
            try:
                token_value(span[0], code, known, store)
            except Unresolved:
                continue
            yield stop, 1.5
        else:
            score = 1.0 + .5 * entity_signal if code == '$E' else 1.0
            yield stop, 2.5 if known_value else score


def beam(pattern, order, words, slots):
    """K-best paths in the acyclic frame-component / input-position lattice."""
    width = len(words)
    buckets = [[[] for _ in range(width + 1)] for _ in range(len(order) + 1)]
    buckets[0][0].append(Path(0.0))

    def push(i, j, path):
        node = buckets[i][j]
        node.append(path)
        node.sort(key=lambda p: -p.score)
        del node[BEAM:]

    for i, current in enumerate(buckets):
        component = order[i] if i < len(order) else None
        part = pattern[component] if component is not None else ''
        for j, paths in enumerate(current):
            for path in paths:
                if j < width:
                    cost = .1 if words[j] == ',' else 1.25
                    push(i, j + 1, Path(path.score-cost, path.locations, path.missing, (*path.gaps,j)))
                if component is None:
                    continue
                push(i+1, j, Path(path.score-2.25, path.locations, (*path.missing,component), path.gaps))
                if j == width:
                    continue
                matched = slots.get((part,j), ()) if part.startswith('$') else (
                    ((j + 1, 2.5),) if part == words[j] else ())
                for stop, gain in matched:
                    push(i+1, stop, Path(path.score+gain, (*path.locations,(component,j,stop)),
                                         path.missing, path.gaps))
    return buckets[-1][-1]


def gap_groups(gaps):
    for _, group in groupby(enumerate(sorted(gaps)), key=lambda pair: pair[1]-pair[0]):
        indices = [position for _, position in group]
        yield indices[0], indices[-1] + 1


def describe(record, lo, hi, pattern, op, binding, path, moved, known, inventories, store, inherited, exact):
    tokens = record['tokens'][lo:hi]
    normalized = g.words(tokens)
    locations = {i: (a,b) for i,a,b in path.locations}
    arguments, issues, values = {}, [], {}
    polarity = any(is_negative(word) for word in normalized)
    for name, pos in binding['binding'].items():
        if pos is None:
            if inherited is None:
                issues.append(dict(kind='missing_session_context', role=name))
            else:
                values[name] = inherited
                arguments[name] = dict(value=inherited, origin='preceding_clause', span=None)
            continue
        if pos not in locations:
            issues.append(dict(kind='unresolved_argument_binding', role=name))
            continue
        a,b = locations[pos]
        phrase = ' '.join(normalized[a:b])
        code = pattern[pos]
        try:
            if code in ('$E','$I','$A') and phrase not in known and phrase not in inventories.get(code,()):
                labels = {role_at(record['native_roles'],lo+i) for i in range(a,b)}
                if labels & MARKERS:
                    issues.append(dict(kind='unknown_linguistic_expression', reason='marker_inside_argument',
                                       role=name, tokens=tokens[a:b], span=[lo+a,lo+b], academy=sorted(labels & MARKERS)))
            if b-a == 1:
                value = token_value(tokens[a], code, known, store, int(record['native_roles'][lo+a]))
            elif code == '$N':
                value = candidate_memory(store, 'number', normalized[a:b])['binding_constraint']
            elif (code == '$E' and (phrase in known or all(
                tokens[i][0].isupper() and role_at(record['native_roles'],lo+i)=='ENTITY' for i in range(a,b)
            ))) or phrase in inventories.get(code, ()):
                value = phrase
            else:
                raise Unresolved('The multiword identity has no independent support.')
        except Unresolved as exc:
            ref = code == '$E' and candidate_memory(store, 'reference', normalized[a:b])
            issue = 'missing_session_context' if ref and not known else 'unresolved_argument_binding'
            issues.append(dict(kind=issue, role=name, text=phrase, detail=str(exc)))
            continue
        arguments[name] = dict(value=value, span=[lo+a,lo+b], tokens=tokens[a:b],
                               academy=[role_at(record['native_roles'],lo+i) for i in range(a,b)])
        values[name] = value
    anchors = [{'component': i, 'span': [lo+a,lo+b], 'tokens': tokens[a:b]}
               for i,a,b in path.locations if not pattern[i].startswith('$')]
    unmatched = []
    for a,b in gap_groups(path.gaps):
        layout = (all(t == ',' for t in tokens[a:b]) and
                  not (a > 0 and b < len(tokens) and tokens[a-1].isdigit() and tokens[b].isdigit()))
        types = sorted({role_at(record['native_roles'],lo+i) for i in range(a,b)} & MARKERS)
        entry = dict(span=[lo+a,lo+b], tokens=tokens[a:b], layout=layout, academy=types)
        unmatched.append(entry)
        if not layout:
            issues.append(dict(kind='unknown_linguistic_expression', reason='unmatched_content', **entry))
    if polarity:
        issues.append(dict(kind='unknown_linguistic_expression', reason='unsupported_polarity'))
    missing = [pattern[i] for i in path.missing if not pattern[i].startswith('$')]
    if missing:
        issues.append(dict(kind='unknown_linguistic_expression', reason='missing_learned_anchors', tokens=missing))
    if moved:
        edges = [locations[i] for i in moved if i in locations]
        if (len(edges) != len(moved) or not any(
            pos in path.gaps and tokens[pos] == ',' for pos in
            (min((x[0] for x in edges), default=0)-1,max((x[1] for x in edges),default=len(tokens)))
        )):
            issues.append(dict(kind='unresolved_argument_binding', reason='unverified_dislocation'))
    if op['status'] != 'verified':
        issues.append(dict(kind='unresolved_argument_binding', reason='unverified_learned_operation'))
    affinity = 0.0
    if op.get('context_cues') and anchors:
        import torch
        state = record['contextual'][lo:hi].mean(0)
        refs = torch.tensor(op['context_cues'], dtype=state.dtype, device=state.device)
        affinity = float(torch.nn.functional.cosine_similarity(refs,state.unsqueeze(0)).max())
    confidence = max(0., min(1., (path.score + .5*affinity) / max(1., 2.5*len(pattern))))
    return dict(operation=binding['operation'], revision=op['revision'], cue=pattern,
                arguments=arguments, matched_lexical_evidence=anchors, unmatched_token_spans=unmatched,
                unresolved_constraints=issues, confidence=round(confidence,4), fast_path=exact,
                moved_components=list(moved), academy_context_similarity=round(affinity,4),
                semantic=dict(op=binding['operation'],**values) if len(values)==len(binding['binding']) else None)


def propose_clause(record, lo, hi, known, inventories, store, inherited, entries, reserved):
    words = g.words(record['tokens'][lo:hi])
    exacts = []
    for pattern, op in entries:
        if len(pattern)==len(words) and all(t.startswith('$') or t==w for t,w in zip(pattern,words)):
            # Slots cannot absorb lexical control tokens, even on the fast path.
            if any(w in reserved or is_negative(w) for t,w in zip(pattern,words) if t.startswith('$')):
                continue
            path = Path(2.5*len(words), tuple((i,i,i+1) for i in range(len(words))))
            if op['status']=='verified':
                exacts.append(describe(record,lo,hi,pattern,op,op['binding_constraint'],path,(),
                                       known,inventories,store,inherited,True))
    if any(not c['unresolved_constraints'] for c in exacts):
        return exacts[:MAX_COMPLETE]
    eligible = [(p,op) for p,op in entries if any(t in words for t in p if not t.startswith('$'))
                or (inherited is not None and all(t.startswith('$') for t in p))]
    eligible.sort(key=lambda row: -sum(w in words for w in set(row[0]) if not w.startswith('$')))
    slots = {(s,j):tuple(choices(s,words,record,lo,j,known,inventories,store,reserved))
             for s in ('$E','$I','$A','$N') for j in range(len(words))}
    result = exacts.copy()
    for pattern, op in eligible[:MAX_FRAMES]:
        bindings = [op['binding_constraint']] if op['status']=='verified' else op['alternatives']
        for order,moved in orders(pattern,words):
            for path in beam(pattern,order,words,slots):
                if (not any(not pattern[i].startswith('$') for i,_,_ in path.locations)
                        and not (inherited is not None and all(t.startswith('$') for t in pattern))):
                    continue
                for binding in bindings:
                    if binding:
                        result.append(describe(record,lo,hi,pattern,op,binding,path,moved,
                                               known,inventories,store,inherited,False))
    result.sort(key=lambda c:(bool(c['unresolved_constraints']),c['semantic'] is None,
                              -c['confidence'],len(c['moved_components'])))
    unique = {}
    for c in result:
        # Keep distinct role occurrences even when repeated names collapse to the same values.
        key = g.encode([c['operation'], c['arguments'], c['unmatched_token_spans'],c['unresolved_constraints']])
        unique.setdefault(key,c)
    return list(unique.values())[:MAX_COMPLETE]


def proposed_turn(records, store, state):
    entries = list(frames(store))
    # Learned numeral/reference/conjunction semantics are checked separately in the slot reader.
    reserved = {w for p,_ in entries for w in p if not w.startswith('$')}
    known = {value for op in state for value in (op['owner'],op.get('recipient')) if value}
    inventory = {code:{op.get(role) for op in state if op.get(role)}
                 for code,role in (('$A','attribute'),('$I','item'))}
    paths = [dict(operations=[],constraints=[],score=0.,known=known,inventory=inventory,inherited=None)]
    trace = []
    for number,record in enumerate(records):
        for path in paths:
            path['inherited'] = None
        for lo,hi,boundary in segments(record,store):
            next_paths, observed = [], []
            for path in paths:
                candidates = propose_clause(record,lo,hi,path['known'],path['inventory'],store,
                                            path['inherited'],entries,reserved)
                observed.extend(candidates)
                if not candidates:
                    issue = dict(kind='unknown_linguistic_expression',tokens=record['tokens'][lo:hi],
                                 span=[lo,hi])
                    next_paths.append(dict(path,constraints=[*path['constraints'],issue],inherited=None))
                    continue
                complete = [c for c in candidates if c['semantic'] and not c['unresolved_constraints']]
                # Retain clean operational ambiguity. Incomplete paths remain visible in the trace.
                for c in complete or candidates[:MAX_TURN_PATHS]:
                    op = c['semantic']
                    verified = op is not None and not c['unresolved_constraints']
                    participants = {op['owner'],op.get('recipient')} - {None} if verified and op['op'] not in QUESTIONS else set()
                    next_paths.append(dict(operations=[*path['operations'],op] if op else path['operations'],
                        constraints=[*path['constraints'],*c['unresolved_constraints']],score=path['score']+c['confidence'],
                        known=path['known']|participants,inherited=op['owner'] if participants else None,
                        inventory={label:values|{op[role]} if verified and role in op and participants else values
                                   for (label,values),role in zip(path['inventory'].items(),('attribute','item'))}))
            ids = {}
            for variant in sorted(next_paths,key=lambda p:(bool(p['constraints']),-p['score'])):
                ids.setdefault(g.encode([variant['operations'],variant['constraints']]),variant)
            paths = list(ids.values())[:MAX_TURN_PATHS]
            if sum(not path['constraints'] for path in ids.values()) > MAX_TURN_PATHS:
                for path in paths:
                    path['constraints'] = [*path['constraints'],dict(kind='unresolved_argument_binding',
                                                                      reason='turn_candidate_budget')]
            trace.append(dict(record=number, span=[lo,hi], boundary=boundary, candidates=observed))
    return paths, trace
