"""Variable-slot inventory adapter over the NEXUS-085 journal and inducer."""

import json
import re
from copy import deepcopy

import grammar085 as g


DOMAINS = {kind: 'inventory.' + kind for kind in ('frame', 'number', 'reference', 'separator')}
g.CONTRACTS.update({contract: contract for contract in DOMAINS.values()})
SLOTS = {'E', 'I', 'A', 'N'}
LITERAL = re.compile(r'[0-9]{1,3}\Z')
ROLE_ORDER = {
    'init': ('owner', 'quantity', 'item'), 'add': ('owner', 'quantity', 'item'),
    'sub': ('owner', 'quantity', 'item'), 'amend': ('owner', 'quantity', 'item'),
    'move': ('owner', 'recipient', 'quantity', 'item'),
    'current': ('owner', 'item'), 'initial': ('owner', 'item'),
}
QUESTIONS = {'current', 'initial'}


class Unresolved(ValueError):
    pass


def cue(tokens, slots):
    if any(not 0 <= i < len(tokens) for i in slots) or any(t not in SLOTS for t in slots.values()):
        raise ValueError('Malformed educational slot indices')
    return tuple('$' + slots[i] if i in slots else w.casefold() for i, w in enumerate(tokens))


def constraints(op, frame, swap=False):
    types = {'owner': 'E', 'recipient': 'E', 'quantity': 'N', 'item': 'I', 'attribute': 'A'}
    roles = (*ROLE_ORDER[op], 'attribute') if '$A' in frame else ROLE_ORDER[op]
    available = {kind: [i for i, t in enumerate(frame) if t == '$' + kind] for kind in SLOTS}
    if swap:
        available['E'].reverse()
    binding = {r: available[types[r]].pop(0) if available[types[r]] else None for r in roles}
    if any(available.values()) or any(v is None and r != 'owner' for r, v in binding.items()):
        raise Unresolved('Unsupported role cardinality')
    return dict(operation=op, binding=binding)


def schema_examples(shape, frame):
    if shape == 'quantity':
        return [constraints(op, frame) for op in ('init', 'add', 'sub', 'amend')]
    if shape == 'transfer':
        return [constraints('move', frame, swap) for swap in (False, True)]
    if shape == 'objective':
        return [constraints(op, frame) for op in ('current', 'initial')]
    raise ValueError('Unknown educational contract')


def candidate_memory(store, kind, key):
    return store.licensed(DOMAINS[kind], key)


def frames(store):
    for row in store.journal.active():
        kind, pattern = json.loads(row.id)
        if kind != DOMAINS['frame']:
            continue
        operation = store.retrieve(kind, pattern)
        yield tuple(pattern), operation


def token_value(token, code, entities, store, role=0):
    token_norm = token.casefold()
    if code == '$N':
        record = candidate_memory(store, 'number', [token_norm])
        value = int(token) if LITERAL.fullmatch(token) else record['binding_constraint'] if record else None
        if type(value) is not int or not 0 <= value <= 255:
            raise Unresolved('Quantity is missing or unrecognized')
        return value
    if not token.isalpha():
        raise Unresolved('Expected a word')
    if code == '$E':
        ref = candidate_memory(store, 'reference', [token_norm])
        if ref and ref['binding_constraint'] == 'single-established-entity':
            if len(entities) != 1:
                raise Unresolved('Which person does the reference identify?')
            return next(iter(entities))
        if token_norm not in entities and not (token[0].isupper() or role == 1):
            raise Unresolved('Entity identity is uncertain')
    return token_norm


def extract(tokens, roles, pattern, binding, entities, store, inherited):
    values = {}
    for name, pos in binding['binding'].items():
        if pos is None:
            if inherited is None:
                raise Unresolved('An owner must be established before an omitted owner can be used')
            values[name] = inherited
        else:
            values[name] = token_value(tokens[pos], pattern[pos], entities, store, roles[pos])
    return dict(op=binding['operation'], **values)


def split_clause(tokens, roles, store):
    lo = 0
    for i, token in enumerate(tokens):
        if candidate_memory(store, 'separator', [token.casefold()]):
            yield tokens[lo:i], roles[lo:i]
            lo = i + 1
    yield tokens[lo:], roles[lo:]


def propose(records, store, established=()):
    known = set(established)
    parsed, traces, errors = [], [], []
    entry_list = list(frames(store))
    for record in records:
        inherited = None
        tokens_all = record['tokens']
        bounds = list(g.spans(tokens_all))
        if len(bounds) != 1:
            errors.append('Please separate independent statements with sentence punctuation.')
            continue
        start, end, _ = bounds[0]
        for tokens, roles in split_clause(tokens_all[start:end], record['native_roles'][start:end], store):
            matches = []
            if not tokens:
                errors.append('A clause is missing beside the connector.')
                continue
            for pattern, op in entry_list:
                if len(pattern) != len(tokens) or any(
                        not part.startswith('$') and part != t.casefold() for part, t in zip(pattern, tokens)):
                    continue
                span = dict(tokens=tokens, cue=pattern, revision=op['revision'], status=op['status'])
                alternatives = [op['binding_constraint']] if op['status'] == 'verified' else op['alternatives']
                span['hypotheses'] = alternatives
                for candidate in alternatives:
                    try:
                        value = extract(tokens, roles, pattern, candidate, known, store, inherited)
                    except Unresolved as exc:
                        span.setdefault('rejections', []).append(str(exc))
                        continue
                    if op['status'] == 'verified':
                        matches.append(value)
                traces.append(span)
            unique = {g.encode(value): value for value in matches}
            if len(unique) != 1:
                reason = next((r for span in reversed(traces) if span['tokens'] == tokens
                               for r in span.get('rejections', [])), None)
                errors.append(reason or ('Unrecognized or ambiguous clause: ' + ' '.join(tokens)))
                inherited = None
                continue
            value = next(iter(unique.values()))
            parsed.append(value)
            inherited = value['owner'] if value['op'] not in QUESTIONS else None
            if inherited:
                known.add(value['owner'])
                if 'recipient' in value:
                    known.add(value['recipient'])
    return parsed, traces, errors


def inventory_key(owner, item, attribute):
    return owner, attribute or '', item


def plan_for(operations, state=None, statement=False):
    state = deepcopy(list(state)) if state is not None else []
    goals, mutations = [], []
    for op in operations:
        if op['op'] in QUESTIONS:
            goals.append(op)
        else:
            mutations.append(op)
    if len(goals) > 1:
        raise Unresolved('Please ask one question at a time.')
    state.extend(mutations)
    groups, events, slots = [], [], {}
    for operation in state:
        op = operation['op']
        owner, item, attribute = (operation['owner'], operation['item'], operation.get('attribute', ''))
        key = inventory_key(owner, item, attribute)
        if op == 'init':
            if key in slots:
                raise Unresolved('Two initial quantities describe the same inventory. Please clarify.')
            slots[key] = len(groups)
            groups.append(dict(entity=owner, item=item, attribute=attribute, quantity=operation['quantity']))
            continue
        if op == 'amend':
            if key not in slots or any(slots[key] in (e['target'], e.get('destination')) for e in events):
                raise Unresolved('The initial fact is missing, or an event has already changed it.')
            groups[slots[key]]['quantity'] = operation['quantity']
            continue
        if key not in slots:
            raise Unresolved('The starting quantity for ' + owner + ' and ' + item + ' is missing.')
        event = dict(op=op, target=slots[key], quantity=operation['quantity'],
                     after=[len(events)-1] if events else [])
        if op == 'move':
            receiver = inventory_key(operation['recipient'], item, attribute)
            if receiver == key or receiver not in slots:
                raise Unresolved('The transfer needs a distinct recipient and a known starting inventory.')
            event['destination'] = slots[receiver]
        events.append(event)
    if not groups or len(groups) > 4 or len(events) > 5:
        raise Unresolved('The native inventory limit is four distinct groups and five events.')
    if not goals and not statement:
        return None, state
    if not goals:
        last = mutations[-1]
        targets = [slots[inventory_key(last['owner'], last['item'], last.get('attribute', ''))]]
        horizon = len(events)
    else:
        query = goals[0]
        targets = [i for key, i in slots.items() if key[0] == query['owner'] and key[2] == query['item']
                   and ('attribute' not in query or key[1] == query['attribute'])]
        if not targets:
            raise Unresolved('I lack a starting inventory for the requested person, object or attribute.')
        horizon = 0 if query['op'] == 'initial' else len(events)
    return dict(groups=groups, events=events, query=dict(targets=targets, after=horizon)), state
