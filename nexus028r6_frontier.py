"""Bounded plan proposals and Frontier adjudication for frozen NEXUS-028R6."""

from collections import Counter
import json
import re
from types import SimpleNamespace

import torch

import nexus021r1 as composition
import nexus028 as old
import nexus028r3_contract as contract
import nexus028r4_diagnostic as diagnostic
import nexus028r5 as typed


BEAM_WIDTH = 6
PLAN_LIMIT = 3
MAX_TOKENS = 80
KINDS = ('@quantity', '@class', '@road', '@math', '@research')

# Surface spellings of the existing unit names. This schema identifies an
# explicit measurement span. It never picks an operation or gives an answer.
UNIT_FORMS = {'kmph': ('km/h', 'km / h', 'kph', 'kilometres per hour', 'kilometers per hour'),
              'km': ('kilometre', 'kilometer', 'kilometres', 'kilometers', 'km'),
              'm': ('metre', 'meter', 'metres', 'meters', 'm'),
              'h': ('hour', 'hours', 'hr', 'hrs', 'h'),
              'min': ('minute', 'minutes', 'min', 'mins')}
UNIT_LOOKUP = {word: unit for unit, names in UNIT_FORMS.items() for word in names}
UNIT_PATTERN = '|'.join(re.escape(word) for word in sorted(UNIT_LOOKUP, key=len, reverse=True))
MEASUREMENT = re.compile(r'(?<![\w.,+-])([0-9]{1,5})\s*(' + UNIT_PATTERN + r')(?![\w/])', re.I)
OUTPUT_UNIT = re.compile(r'\b(?:in|how\s+many)\s+(' + UNIT_PATTERN + r')(?![\w/])', re.I)
COPULA = re.compile(r'\b([A-Z][a-zA-Z0-9-]{0,30})\s+is\s+(?:(?:a|an|the)\s+)?([a-z][a-z-]{0,30})\b')
CLAUSE = re.compile(r'[^.!?\n]+[.!?]?')


def canonical(plan):
    if not isinstance(plan, dict):
        return None
    if plan['kind'] == 'quantity':
        return ('quantity', diagnostic.canonical_tree(plan))
    if plan['kind'] in ('class', 'road'):
        facts = tuple(sorted(set(map(tuple, plan['facts']))))
        queries = (tuple(sorted(set(plan['queries']))) if plan['kind'] == 'class'
                   else tuple(map(tuple, plan['queries'])))
        return plan['kind'], facts, queries
    return plan['kind'], json.dumps(plan, sort_keys=True)


def decoder_choices(vocab, source, tokens):
    if not tokens:
        return [vocab.stoi[marker] for marker in KINDS if marker in vocab.stoi]
    allowed = typed.admissible(tokens)
    if allowed is None:
        return None
    markers, pattern = allowed
    choices = [vocab.stoi[marker] for marker in markers if marker in vocab.stoi]
    if pattern is not None:
        choices.extend(vocab.n + i for i, word in enumerate(source) if i and pattern.fullmatch(word))
    return choices


def parse_candidate(tokens, session):
    plan = contract.parse({'tokens': tokens, 'terminated': True}, session.x)
    if plan['kind'] == 'class' and len(set(plan['queries'])) != len(plan['queries']):
        raise ValueError('The proposal repeats a class query.')
    if plan['kind'] == 'research' and not re.fullmatch(r'[A-Za-z]+(?:[ -][A-Za-z]+){0,5}', plan['term']):
        raise ValueError('The proposed search term has an unsupported form.')
    return plan


@torch.no_grad()
def proposals(session, text, greedy):
    row = old.row('@forward', text, [], 'interactive')
    source = row['source']
    if len(source) > old.LIMIT:
        return [], {'reason': 'sequence exceeds bound', 'rejected': []}
    model, vocab, device = session.model, session.vocab, session.x.device
    ac, _ = old.academy_features(session.semantic, [row], device)
    s, h, ac, _, _ = old.batch(vocab, [row], ac, device)
    memory, pad = model.encode(s, h, ac)
    active = [((vocab.stoi['<bos>'],), [], 0.0)]
    complete = {}
    rejected = []
    exhausted = False
    for _ in range(MAX_TOKENS):
        if not active:
            break
        states = torch.tensor([ids for ids, _, _ in active], device=device)
        scores = torch.log_softmax(model.decode(memory.expand(len(active), -1, -1),
                                               pad.expand(len(active), -1), states)[:, -1], dim=-1)
        expanded = []
        for i, (ids, tokens, score) in enumerate(active):
            allowed = decoder_choices(vocab, source, tokens)
            if allowed == []:
                continue
            choices = None if allowed is None else torch.tensor(allowed, device=device)
            logits = scores[i] if choices is None else scores[i, choices]
            values, indexes = torch.topk(logits, min(BEAM_WIDTH, logits.numel()))
            found = indexes if choices is None else choices[indexes]
            for token_id, value in zip(found.tolist(), values.tolist()):
                new_score = score + value
                if token_id == vocab.stoi['<eos>']:
                    try:
                        plan = parse_candidate(tokens, session)
                    except (ValueError, IndexError) as exc:
                        if len(rejected) < PLAN_LIMIT:
                            rejected.append({'tokens': tokens, 'reason': str(exc)})
                        continue
                    key = canonical(plan)
                    ranked = new_score / len(ids)
                    if key not in complete or ranked > complete[key]['mean_log_probability']:
                        complete[key] = {'plan': plan, 'tokens': tokens, 'mean_log_probability': ranked,
                                         'origin': 'beam'}
                    continue
                if token_id in (vocab.stoi['<pad>'], vocab.stoi['<bos>'], vocab.stoi['<unk>']):
                    continue
                expanded.append(((*ids, token_id), tokens + vocab.output([token_id], source), new_score))
        active = sorted(expanded, key=lambda beam: beam[2], reverse=True)[:BEAM_WIDTH]
        if len(complete) >= PLAN_LIMIT and all(
                score / MAX_TOKENS <= sorted((c['mean_log_probability'] for c in complete.values()),
                                             reverse=True)[PLAN_LIMIT - 1]
                for _, _, score in active):
            break
    else:
        exhausted = True
    ranked = sorted(complete.values(), key=lambda candidate: candidate['mean_log_probability'], reverse=True)
    if greedy.get('plan') is not None and canonical(greedy['plan']) not in {canonical(z['plan']) for z in ranked[:PLAN_LIMIT]}:
        # Retain the successful legacy proposal as a control even if the beam
        # found different alternatives. Its greedy score is not a beam score.
        ranked = ranked[:PLAN_LIMIT - 1] + [{'plan': greedy['plan'], 'tokens': greedy['sequence']['tokens'],
                                            'mean_log_probability': None, 'origin': 'greedy_R5'}]
    return ranked[:PLAN_LIMIT], {'rejected': rejected, 'token_budget_reached': exhausted}


def observation_spans(text):
    def unit(word):
        return UNIT_LOOKUP[word.casefold()]

    measurements = [{'value': int(match[1]), 'unit': unit(match[2]), 'span': list(match.span())}
                    for match in MEASUREMENT.finditer(text)]
    # `in UNIT` is an explicit output-unit hint. Multiple distinct hints are
    # kept as ambiguous. The question type is still supplied by the translator.
    outputs = [{'unit': unit(match[1]), 'span': list(match.span())} for match in OUTPUT_UNIT.finditer(text)
               if not any(row['span'][0] <= match.start() < row['span'][1] for row in measurements)]
    clauses = list(CLAUSE.finditer(text))
    roles = [{'entity': match[1], 'role': match[2], 'span': [clause.start() + lo for lo in match.span()]}
             for clause in clauses if not clause[0].endswith('?') for match in COPULA.finditer(clause[0])]
    labels = sorted({row['role'].casefold() for row in roles})
    questions = [clause[0] for clause in clauses if clause[0].endswith('?')]
    query_roles = [label for label in labels if any(re.search(r'(?<![\w-])' + re.escape(label) +
                                                             r'(?![\w-])', question, re.I)
                                                    for question in questions)]
    return {'measurements': measurements, 'output_units': outputs, 'explicit_roles': roles,
            'explicit_query_roles': query_roles}


def supported(plan, observations):
    """Return observable witness obligations for one plan, without executing it."""
    kind = plan['kind']
    if kind == 'quantity':
        available = Counter((row['value'], row['unit']) for row in observations['measurements'])
        wanted = Counter((step['value'], step['unit']) for step in plan['steps']
                         if 'value' in step and step['value'] is not None)
        output_units = {item['unit'] for item in observations['output_units']}
        unmatched = sorted((wanted - available).elements())
        missing = [step['unit'] for step in plan['steps'] if 'value' in step and step['value'] is None]
        overlooked = sorted(set(missing) & {unit for _, unit in (available - wanted)})
        output_conflict = bool(len(output_units) == 1 and plan['unit'] not in output_units)
        verified = bool(wanted and not unmatched and not overlooked and not output_conflict)
        return {'supported': verified, 'strong': verified and output_units == {plan['unit']},
                'unmatched': unmatched, 'unused_values_for_missing_units': overlooked,
                'observed_output_units': sorted(output_units), 'output_conflict': output_conflict}
    if kind == 'class':
        facts = {(item['entity'].casefold(), item['role'].casefold()) for item in observations['explicit_roles']}
        requested = {(entity.casefold(), role.casefold()) for entity, role in plan['facts']}
        unmatched = sorted(requested - facts)
        proposed = {role.casefold() for role in plan['queries']}
        observed_queries = set(observations['explicit_query_roles'])
        query_mismatch = sorted(proposed ^ observed_queries)
        verified = bool(requested and not unmatched and not query_mismatch)
        return {'supported': verified, 'strong': verified, 'unmatched': unmatched,
                'unwitnessed_categories': query_mismatch}
    return {'supported': False, 'strong': False, 'reason': 'no independent witness schema for this contract'}


def nodes(count):
    """Use the trained Frontier graph sizes, with an independent padding root."""
    if count > 15:
        return None
    size = next(size for size in (6, 8, 12, 16) if count + 1 <= size)
    symbols = tuple('ABCDEFGHIJKLMNOP'[:size])
    root = symbols[-1]
    return symbols[:count], size, {(root, symbol) for symbol in symbols[:-1]}


def quantity_bindings(composer, plan, observations, witness):
    operands = [(step['value'], step['unit']) for step in plan['steps']
                if 'value' in step and step['value'] is not None]
    values = list(dict.fromkeys(value for value, _ in operands))
    if not operands:
        return {'supported': False, 'strong': False, 'controller_calls': 0, 'reason': 'no stated operand'}
    symbols, size, edges = nodes(len(operands) + len(values) + len(contract.UNITS))
    claims = symbols[:len(operands)]
    value_nodes = dict(zip(values, symbols[len(operands):len(operands) + len(values)]))
    unit_nodes = dict(zip(contract.UNITS, symbols[len(operands) + len(values):]))
    for symbol, (value, _) in zip(claims, operands):
        edges.add((symbol, value_nodes[value]))
    for measurement in observations['measurements']:
        if measurement['value'] in value_nodes:
            edges.add((value_nodes[measurement['value']], unit_nodes[measurement['unit']]))
    checks, calls = [], 0
    for unit in dict.fromkeys(unit for _, unit in operands):
        group = [(symbol, value) for symbol, (value, name) in zip(claims, operands) if name == unit]
        predictions, invoked = composer.paths(tuple(sorted(edges)), [symbol for symbol, _ in group],
                                              unit_nodes[unit], size, '028r6-quantity-binding')
        calls += invoked
        checks.extend({'value': value, 'unit': unit, 'prediction': row}
                      for (_, value), row in zip(group, predictions))
    # A single occurrence cannot witness two different operand slots. This
    # count check is independent of reachability and grants no evidence.
    counts = Counter((row['value'], row['unit']) for row in observations['measurements'])
    duplicates = sorted((value, unit) for (value, unit), required in Counter(operands).items()
                        if required > 1 and counts[value, unit] < required)
    verified = (all(check['prediction']['distance'] == 2 for check in checks) and not duplicates
                and not witness['unused_values_for_missing_units'] and not witness['output_conflict'])
    return {'supported': verified, 'strong': verified and witness['observed_output_units'] == [plan['unit']],
            'controller_calls': calls, 'checks': checks, 'edge_graph': sorted(edges), 'duplicate_claims': duplicates}


def role_bindings(composer, plan, observations, witness):
    claims = list(dict.fromkeys((who.casefold(), role.casefold()) for who, role in plan['facts']))
    observed = [(item['entity'].casefold(), item['role'].casefold()) for item in observations['explicit_roles']]
    entities = list(dict.fromkeys(who for who, _ in [*claims, *observed]))
    roles = list(dict.fromkeys(role for _, role in [*claims, *observed]))
    layout = nodes(len(entities) + len(roles))
    if not claims or layout is None:
        return {'supported': False, 'strong': False, 'controller_calls': 0, 'reason': 'role graph capacity'}
    symbols, size, edges = layout
    entity_nodes = dict(zip(entities, symbols[:len(entities)]))
    role_nodes = dict(zip(roles, symbols[len(entities):]))
    edges.update((entity_nodes[who], role_nodes[role]) for who, role in observed)
    checks, calls = [], 0
    for role in dict.fromkeys(role for _, role in claims):
        group = [who for who, label in claims if label == role]
        predictions, invoked = composer.paths(tuple(sorted(edges)), [entity_nodes[who] for who in group],
                                              role_nodes[role], size, '028r6-role-binding')
        calls += invoked
        checks.extend({'entity': who, 'role': role, 'prediction': row} for who, row in zip(group, predictions))
    verified = all(check['prediction']['distance'] == 1 for check in checks) and not witness['unwitnessed_categories']
    return {'supported': verified, 'strong': verified, 'controller_calls': calls,
            'checks': checks, 'edge_graph': sorted(edges)}


def adjudicate(session, candidates, observations):
    if not candidates:
        return None, {'reason': 'no_complete_proposal', 'controller_calls': 0}
    count = len(candidates)
    starts = list('ABC'[:count])
    bridge = list('DEF'[:count])
    root, goal = 'G', 'H'
    edges = [(root, node) for node in 'ABCDEFGH' if node != root]
    x = session.x
    r9 = x.m.r.r9
    runtime = SimpleNamespace(r9=r9, models=x.models, d=x.device,
                              torch=torch, a=SimpleNamespace(batch=session.a.eval_batch),
                              threshold=r9.REF['thresholds']['learned'])
    composer = composition.Composer(runtime)
    witnesses = []
    for candidate in candidates:
        plan = candidate['plan']
        literal = supported(plan, observations)
        if plan['kind'] == 'quantity':
            routed = quantity_bindings(composer, plan, observations, literal)
        elif plan['kind'] == 'class':
            routed = role_bindings(composer, plan, observations, literal)
        else:
            routed = {'supported': False, 'strong': False, 'controller_calls': 0}
        routed['binding_route_agrees'] = (routed['supported'] == literal['supported'])
        # A spurious positive binding must never grant evidence authority.
        if not routed['binding_route_agrees']:
            routed.update(supported=False, strong=False)
        witnesses.append({'literal_control': literal, 'frontier_bindings': routed})
    for node, link, witness in zip(starts, bridge, witnesses):
        result = witness['frontier_bindings']
        if result['supported']:
            edges.extend(((node, link), (link, goal)))
            if result['strong']:
                edges.append((node, goal))
    predictions, calls = composer.paths(tuple(sorted(edges)), starts, goal, 8, '028r6-proposals')
    binding_calls = sum(item['frontier_bindings']['controller_calls'] for item in witnesses)
    trace = {'graph': edges, 'goal': goal, 'controller_calls': calls + binding_calls,
             'binding_controller_calls': binding_calls, 'ranking_controller_calls': calls,
             'predictions': predictions, 'witnesses': witnesses, 'candidate_nodes': starts, 'selected': None}
    unreachable = r9.r7.UNREACH

    def distances(key):
        return [(1 if item[key]['strong'] else 2) if item[key]['supported'] else unreachable for item in witnesses]

    structural_distances = distances('literal_control')
    best_structural = min(structural_distances)
    structural = [i for i, distance in enumerate(structural_distances) if distance == best_structural < unreachable]
    trace['structural_control'] = structural[0] if len(structural) == 1 else None
    # The graph encodes explicit witness obligations. A neural prediction
    # that disagrees with that construction never grants evidence authority.
    if [row['distance'] for row in predictions] != distances('frontier_bindings'):
        trace['reason'] = 'frontier_did_not_verify_witness_graph'
        return None, trace
    nearest = min(row['distance'] for row in predictions)
    if nearest == unreachable:
        trace['reason'] = 'no_witness_supported_plan'
        return None, trace
    winners = [i for i, row in enumerate(predictions) if row['distance'] == nearest]
    if len(winners) != 1:
        trace['reason'] = 'ambiguous_witness_support'
        return None, trace
    trace.update(selected=winners[0], reason='unique_frontier_preference')
    return winners[0], trace
