"""Variable-length typed boundary. Translation proposals carry no truth authority."""
import json
import re
import sys
from dataclasses import replace
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'NEXUS-080-C-R3'), str(ROOT)]
from cognition import Cognitive
from nexus076r2 import feedback_route
from nexus.checkpoint import file_hash

FIELDS = {'@stock': ('owner', 'item', 'quantity'), '@edge': ('source', 'relation', 'target'),
          '@identity': ('entity', 'class'), '@count': ('owner', 'item'),
          '@value': ('owner', 'item', 'quantity'), '@unknown': ()}
RELATIONS = {'before', 'above', 'behind'}
POLARIZED = {'@stock', '@edge', '@identity'}
CONTROL = {'@yes', '@no', '@fwd', '@rev', '@end', '@pad', '@unk', '@start'}
CAP = 64
MAX_RECORDS = 8


def write(path, data):
    with path.open('x', encoding='utf-8') as file:
        json.dump(data, file, ensure_ascii=False, indent=2, allow_nan=False)


def words(text):
    return re.findall(r"[\w]+(?:['’-][\w]+)*|[^\w\s]", text, flags=re.UNICODE)


def stream(frames):
    tokens = []
    for frame in frames:
        tag = frame[0]
        if tag in FIELDS:
            payload = tuple(frame[1:])
            if tag in POLARIZED:
                payload = (*payload[:-1], '@yes' if payload[-1] else '@no')
            tokens.extend((tag, *map(str, payload)))
    return tokens


def parse(tokens):
    frames = []
    while tokens:
        tag, *tokens = tokens
        if tag not in FIELDS or len(frames) >= MAX_RECORDS:
            raise ValueError('unsupported record or capacity')
        n = len(FIELDS[tag]) + (tag in POLARIZED)
        if len(tokens) < n:
            raise ValueError('incomplete record')
        values, tokens = tokens[:n], tokens[n:]
        if tag in POLARIZED and values[-1] not in ('@yes', '@no'):
            raise ValueError('missing polarity')
        fields = values[:-1] if tag in POLARIZED else values
        if any(not x[0].isalnum() or len(x) > 40 for x in fields):
            raise ValueError('invalid open argument')
        if tag in ('@stock', '@value'):
            if not fields[-1].isascii() or not fields[-1].isdigit():
                raise ValueError('quantity is outside digit pilot')
            fields[-1] = int(fields[-1])
            if not 0 <= fields[-1] <= 255:
                raise ValueError('quantity outside native contract')
        if tag == '@edge' and fields[1] not in RELATIONS:
            raise ValueError('unknown relation')
        frames.append((tag, *fields, *((values[-1] == '@yes',) if tag in POLARIZED else ())))
    if not frames or (('@unknown',) in frames and len(frames) != 1):
        raise ValueError('missing meaning or mixed uncertainty')
    return frames


def group(owner, item, quantity):
    return dict(entity=owner, attribute='inventory', item=item, quantity=quantity, multiplicity=1)


def inventory_plan(groups, events=(), targets=(0,), after=0):
    return dict(groups=list(groups), events=list(events), query=dict(targets=list(targets), after=after))


def relation_trial(cognitive, source, target, *, recurrence=False, verified_feedback=True):
    """Probe a public typed premise through original Frontier and native bind/repair."""
    rt = cognitive.rt
    r = rt.r9
    if source == target:
        return dict(status='UNRESOLVED', reason='self-edge outside pilot')
    mapping = dict(zip(sorted((source, target)), r.SYMBOLS[:2]))
    a, b, c = mapping[source], r.SYMBOLS[2], mapping[target]
    edges = ((a, b), (b, c))
    typed = r.Input('081-role-incidence', tuple(('R', x, y) for x, y in edges), edges, a,
                    (('R', 'forward'),) * 2, a, 'mixed', r.N, 'base')
    seed, _ = r.initial(rt.models['core'], [typed], 'clean', rt.a.seed, rt.d, rt.a.batch)
    fixed = r.repair(rt.models['core'], rt.models['verifier'], [typed], seed, 'top4', 2,
                     rt.vth, rt.d, rt.a.batch)[0]
    paths, calls = cognitive.engine.core.composer.paths(edges, [a], c, r.N, '081-role-incidence')
    landed = tuple(r.SYMBOLS[i] for i in fixed['trace'])
    status = 'VERIFIED' if landed == (b, c) and paths and paths[0]['distance'] == 2 else 'UNRESOLVED'
    result = dict(status=status, source=source, target=target, graph=edges,
                  aliases=mapping, binding=fixed, frontier=paths, frontier_calls=calls)
    if recurrence:
        native = r.r6.Input('081-feedback', edges, a, 'forward', 2, 'base')
        # R6 traverses both edges, while feedback_route repairs the first hop
        # separately and verifies the second from the repaired intermediate.
        hop_check = replace(typed, operations=typed.operations[:1])
        _, trace = feedback_route(rt, native, hop_check, {a: a, b: b, c: c}, None, verified_feedback)
        result['r6'] = trace
    return result


def execute(cognitive, frames, public=()):
    """Evaluate typed consequences. Independently supplied facts survive translator failure."""
    traces = []
    facts = {}
    relations = {}
    errors = []
    context = [(frame, 'independent', i) for i, frame in enumerate(public)]
    proposals = [(frame, 'translation', i) for i, frame in enumerate(frames)]
    for frame, provenance, occurrence in context + proposals:
        tag = frame[0]
        if tag == '@stock':
            key = frame[1:3]
            facts.setdefault(key, []).append((frame[3], frame[4], provenance))
        elif tag in ('@edge', '@identity'):
            key = frame[:-1]
            relations.setdefault(key, set()).add(frame[-1])
        traces.append(dict(frame=frame, source=provenance, occurrence=occurrence))
    for key, entries in facts.items():
        positives = {q for q, sign, _ in entries if sign}
        negatives = {q for q, sign, _ in entries if not sign}
        if len(positives) > 1 or positives.intersection(negatives):
            errors.append(dict(kind='inventory-conflict', key=key))
    for key, signs in relations.items():
        if len(signs) != 1:
            errors.append(dict(kind='polarity-conflict', key=key))
    decisions = []
    outputs = []
    for frame, provenance, _ in context + proposals:
        tag = frame[0]
        if tag in ('@stock', '@count'):
            owner, item = frame[1:3]
            entries = facts.get((owner, item), [])
            quantities = {q for q, sign, source in entries if sign and
                          (source == 'independent' or tag == '@stock' or not public)}
            if tag == '@stock' and not frame[-1]:
                result = dict(status='UNRESOLVED', reason='negative assertion retained as evidence')
            elif len(quantities) != 1 or any(e['key'] == (owner, item) for e in errors):
                result = dict(status='UNRESOLVED', reason='missing or inconsistent inventory evidence')
            else:
                result = cognitive.run(inventory_plan([group(owner, item, next(iter(quantities)))]))
                if tag == '@count' and result['status'] == 'EXECUTED':
                    outputs.append(('@value', owner, item, result['answer']))
            decisions.append(dict(frame=frame, source=provenance, native=result))
        elif tag in ('@edge', '@identity'):
            if not frame[-1] or len(relations[frame[:-1]]) != 1:
                result = dict(status='UNRESOLVED', reason='negative or contradictory assertion')
            else:
                result = relation_trial(cognitive, frame[1], frame[-2])
            decisions.append(dict(frame=frame, source=provenance, native=result))
    return dict(records=traces, diagnostics=errors, decisions=decisions, outputs=outputs)


def effect(native):
    return [(row['native']['status'], row['native'].get('answer'), row['native'].get('snapshots'),
             row['native'].get('graph'), row['native'].get('source'), row['native'].get('target'))
            for row in native['decisions']]


def witness_signal(cognitive, initial, public, *, verified=True):
    if not public:
        return [0.] * 6, {'status': 'NO_INDEPENDENT_WITNESS'}
    if not initial:
        return [0.] * 6, {'status': 'NO_EXECUTABLE_PROPOSAL'}
    baseline = execute(cognitive, initial, public)
    candidates = [frame for frame in public if frame[0] in ('@stock', '@edge', '@identity') and frame[-1]]
    if not candidates:
        return [0.] * 6, {'status': 'NO_POSITIVE_WITNESS'}
    frame = candidates[0]
    target = frame[2] if frame[0] == '@stock' else frame[-2]
    probe = relation_trial(cognitive, frame[1], target, recurrence=True, verified_feedback=verified)
    recurrent = probe.get('r6', {})
    signal = [0.] * 6
    if probe['status'] == 'VERIFIED' and 'reinjected_mass' in recurrent:
        signal = [1., float(bool(baseline['diagnostics'])), recurrent['base_mass'],
                  recurrent['reinjected_mass'], float(recurrent['accepted']),
                  float(recurrent['native_008_logit'])]
    return signal, dict(native=baseline, recurrent=probe, used_verified_splice=verified, witness=frame)
