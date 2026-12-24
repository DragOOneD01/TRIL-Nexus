"""Evidence-conditioned English translation with Frontier prefix decisions."""

from collections import Counter
import re
from types import SimpleNamespace

import torch

import nexus021r1 as composition
import nexus028 as old
import nexus028r3_contract as contract
import nexus028r5 as typed
import nexus028r6_frontier as prior


WIDTH = 6
MAX_TOKENS = 80
MAX_DECISIONS = 32
SUBJECTS = {'distance', 'duration', 'speed'}
UNIT_WORDS = {'kilometres', 'metres', 'hours', 'minutes'}


def enrich(source):
    """Append observations derived from input tokens, never from row targets."""
    if source[0] != '@forward':
        return list(source), {}
    observed = prior.observation_spans(' '.join(source[1:]))
    extra = []
    for row in observed['measurements'][:8]:
        extra.extend(('@seen_amount', str(row['value']), contract.unit_token(row['unit'])))
    for row in observed['explicit_roles'][:8]:
        extra.extend(('@seen_role', row['entity'], row['role']))
    for unit in sorted({row['unit'] for row in observed['output_units']}):
        extra.extend(('@seen_goal', contract.unit_token(unit)))
    for role in observed['explicit_query_roles'][:6]:
        extra.extend(('@seen_query_role', role))
    # Existing attention position and copy limits still apply. Original text
    # is never truncated to make room for derived annotations.
    room = old.LIMIT - len(source)
    return list(source) + (extra if len(extra) <= room else []), observed


def quantity_context(prefix):
    stack, used = [], []
    index = 1
    while index < len(prefix):
        marker = prefix[index]
        if marker == '@out':
            break
        if marker in ('@lit', '@missing'):
            width = 3 if marker == '@lit' else 2
            if index + width > len(prefix):
                break
            unit = prefix[index + width - 1][6:]
            if unit not in contract.UNITS:
                break
            stack.append(contract.UNITS[unit][0])
            if marker == '@lit':
                used.append((int(prefix[index + 1]['copy']), unit))
            index += width
        elif isinstance(marker, str) and marker.startswith('@calc:') and len(stack) >= 2:
            left, right = stack[-2:]
            op = marker[6:]
            if op == 'add' and left != right:
                return [], used
            stack[-2:] = [left if op == 'add' else tuple(a + (b if op == 'mul' else -b)
                                                         for a, b in zip(left, right))]
            index += 1
        else:
            break
    return stack, used


def forward_choices(prefix, source, vocab):
    if not prefix:
        return [vocab.stoi[marker] for marker in (*prior.KINDS, '@reject') if marker in vocab.stoi]
    if prefix[0] == '@reject':
        return [vocab.stoi['@end' if len(prefix) == 1 else '<eos>']]
    allowed = typed.admissible(prefix)
    if allowed is None:
        return None
    markers, pattern = allowed
    choices = [vocab.stoi[marker] for marker in markers if marker in vocab.stoi]
    if pattern is not None:
        choices.extend(vocab.n + i for i, word in enumerate(source) if i and pattern.fullmatch(word))
    return choices


def forward_witness(prefix, token, observed):
    """Measure support for a next token, without selecting a complete plan."""
    values = Counter((row['value'], row['unit']) for row in observed.get('measurements', []))
    goals = {row['unit'] for row in observed.get('output_units', [])}
    facts = {(row['entity'].casefold(), row['role'].casefold()) for row in observed.get('explicit_roles', [])}
    categories = set(observed.get('explicit_query_roles', []))
    if not prefix:
        if token == '@quantity' and values:
            return 2, 'explicit_measurements'
        if token == '@class' and facts:
            return 2, 'explicit_role_relations'
        return 1, 'learned_contract_proposal'
    if prefix[0] == '@quantity':
        stack, used = quantity_context(prefix)
        remaining = values - Counter(used)
        if isinstance(token, dict) and prefix[-1] == '@lit' and values:
            number = int(token['copy'])
            return ((2, 'unused_observed_amount') if any(value == number for value, _ in remaining)
                    else (0, 'amount_without_remaining_witness'))
        if isinstance(token, str) and token.startswith('@unit:'):
            unit = token[6:]
            if prefix[-1] == '@out' and len(stack) == 1:
                if contract.UNITS[unit][0] != stack[0] or (len(goals) == 1 and unit not in goals):
                    return 0, 'output_dimension_or_explicit_unit_conflict'
                return 2, 'dimension_and_output_unit_compatible'
            if len(prefix) >= 2 and prefix[-2] == '@lit' and isinstance(prefix[-1], dict) and values:
                pair = int(prefix[-1]['copy']), unit
                return ((2, 'explicit_amount_unit_binding') if remaining[pair]
                        else (0, 'amount_unit_binding_unwitnessed'))
            if prefix[-1] == '@missing' and any(name == unit for _, name in remaining):
                return 0, 'operand_unit_already_supplied'
        if isinstance(token, str) and token.startswith('@calc:') and len(stack) >= 2:
            left, right = stack[-2:]
            if token == '@calc:add' and left != right:
                return 0, 'addition_dimension_conflict'
            if len(stack) == 2 and len(goals) == 1 and not remaining:
                op = token[6:]
                dimension = left if op == 'add' else tuple(a + (b if op == 'mul' else -b)
                                                            for a, b in zip(left, right))
                if dimension == contract.UNITS[next(iter(goals))][0]:
                    return 2, 'operation_can_reach_observed_output_dimension'
            return 1, 'dimensionally_available_operation'
        if token == '@out' and len(stack) == 1 and len(goals) == 1:
            if stack[0] != contract.UNITS[next(iter(goals))][0]:
                return 0, 'cannot_close_with_current_output_dimension'
            return 2, 'ready_to_express_observed_output'
    if prefix[0] == '@class' and isinstance(token, dict):
        label = token['copy'].casefold()
        if prefix[-1] == '@fact' and facts:
            return (2, 'observed_subject') if any(who == label for who, _ in facts) else (0, 'unwitnessed_subject')
        if len(prefix) >= 2 and prefix[-2] == '@fact' and isinstance(prefix[-1], dict) and facts:
            who = prefix[-1]['copy'].casefold()
            return (2, 'observed_role_binding') if (who, label) in facts else (0, 'unwitnessed_role_binding')
        if prefix[-1] == '@ask' and categories:
            return (2, 'observed_query_role') if label in categories else (0, 'unwitnessed_query_role')
    return 1, 'syntax_ready'


def reverse_witness(prefix, token, native):
    if native['kind'] == 'quantity':
        if isinstance(token, dict):
            if token['copy'] == str(native['answer']) and not any(isinstance(t, dict) for t in prefix):
                return 2, 'native_quantity_value'
            return 0, 'unsupported_or_repeated_quantity_value'
        if token in SUBJECTS and not any(isinstance(t, dict) for t in prefix):
            return ((2, 'native_quantity_subject') if token in native['quantity'].split()
                    else (0, 'quantity_subject_conflict'))
        if token in UNIT_WORDS and any(isinstance(t, dict) for t in prefix):
            return ((2, 'native_quantity_unit') if token in contract.UNITS[native['unit']][3].split()
                    else (0, 'quantity_unit_conflict'))
    elif native['kind'] == 'class' and isinstance(token, dict):
        copies = [t['copy'] for t in prefix if isinstance(t, dict)]
        remaining = Counter(map(tuple, native['answer'])) - Counter(zip(copies[::2], copies[1::2]))
        if len(copies) % 2:
            eligible = {role for (who, role) in remaining if who == copies[-1]}
        else:
            eligible = {who for who, _ in remaining}
        return ((2, 'native_role_payload') if token['copy'] in eligible else (0, 'unwitnessed_role_payload'))
    return 1, 'language_ready'


class StepRouter:
    def __init__(self, x, args):
        r9 = x.m.r.r9
        self.unreachable = r9.r7.UNREACH
        runtime = SimpleNamespace(r9=r9, models=x.models, d=x.device, torch=torch,
                                  a=SimpleNamespace(batch=args.eval_batch), threshold=r9.REF['thresholds']['learned'])
        self.composer = composition.Composer(runtime)

    def choose(self, ranked, trace):
        levels = [choice[2] for choice in ranked]
        if len(set(levels)) == 1:
            return next((choice for choice in ranked if choice[2] > 0), None)
        if len(trace) >= MAX_DECISIONS:
            return None
        count = len(ranked)
        symbols, size, edges = prior.nodes(2 * count + 1)
        starts, bridge, goal = symbols[:count], symbols[count:2 * count], symbols[-1]
        for start, path, level in zip(starts, bridge, levels):
            if level == 2:
                edges.add((start, goal))
            elif level == 1:
                edges.update(((start, path), (path, goal)))
        predicted, calls = self.composer.paths(tuple(sorted(edges)), starts, goal, size, '028r7-prefix')
        distances = [row['distance'] for row in predicted]
        obligations = [1 if level == 2 else 2 if level == 1 else self.unreachable for level in levels]
        chosen = None
        agreed = distances == obligations
        if agreed and min(distances) < self.unreachable:
            chosen = distances.index(min(distances))  # ranked by learned token score for ties
        trace.append({'options': [{'token': t, 'support': level, 'witness': reason}
                                  for _, t, level, reason in ranked],
                      'edges': sorted(edges), 'goal': goal, 'distances': distances,
                      'controller_calls': calls, 'agreed': agreed, 'selected': chosen})
        return None if chosen is None else ranked[chosen]


@torch.no_grad()
def decode(session, source, observed=None, native=None):
    vocab, model, device = session.vocab, session.model, session.x.device
    if len(source) > old.LIMIT:
        return {'tokens': [], 'terminated': False, 'reason': 'sequence exceeds bound', 'frontier': []}
    if native is None:
        expanded, evidence = enrich(source)
        observed = evidence if observed is None else observed
    else:
        expanded = source
    row = {'source': expanded, 'target': [], 'mode': source[0], 'group': 'runtime'}
    features, _ = old.academy_features(session.semantic, [{**row, 'source': source}], device)
    s, h, ac, _, _ = old.batch(vocab, [row], features, device)
    memory, pad = model.encode(s, h, ac)
    state = torch.ones((1, 1), dtype=torch.long, device=device)
    prefix, trace = [], []
    for _ in range(MAX_TOKENS):
        logits = torch.log_softmax(model.decode(memory, pad, state)[0, -1], dim=0)
        allowed = forward_choices(prefix, source, vocab) if native is None else None
        if allowed is None:
            # Derived annotations may inform attention. A copy pointer must
            # still refer to the unaugmented human or native input.
            reserved = {vocab.stoi[marker] for marker in ('<pad>', '<bos>', '<unk>')}
            allowed = [index for index in range(vocab.n + len(source)) if index not in reserved]
        if not allowed:
            return {'tokens': prefix, 'terminated': False, 'reason': 'no admissible token', 'frontier': trace}
        choice = torch.tensor(allowed, device=device)
        _, order = torch.topk(logits[choice], min(WIDTH, len(allowed)))
        ranked = []
        for index in choice[order].tolist():
            token = (vocab.output([index], source) or ['<eos>'])[0]
            level, reason = (forward_witness(prefix, token, observed) if native is None
                             else reverse_witness(prefix, token, native)) if session.router else (1, 'decoder_only')
            ranked.append((index, token, level, reason))
        selected = session.router.choose(ranked, trace) if session.router else ranked[0]
        if selected is None:
            return {'tokens': prefix, 'terminated': False, 'reason': 'no verified next step', 'frontier': trace}
        index, token, _, _ = selected
        if token == '<eos>':
            return {'tokens': prefix, 'terminated': True, 'frontier': trace}
        prefix.append(token)
        state = torch.cat((state, torch.tensor([[index]], device=device)), dim=1)
    return {'tokens': prefix, 'terminated': False, 'reason': 'decode budget exhausted', 'frontier': trace}


def checked_english(proposal, native):
    if native['kind'] != 'quantity':
        return contract.checked_english(proposal, native)
    if not proposal['terminated'] or native['status'] != 'ANSWER':
        return None
    tokens = proposal['tokens']
    copied = [token['copy'] for token in tokens if isinstance(token, dict)]
    if copied != [str(native['answer'])]:
        return None
    literal = ' '.join(old.literal(tokens)).replace(' .', '.')
    # This grammar grades generated English against the native result. It
    # does not supply the decoder with output text or choose its word order.
    unit = re.escape(contract.UNITS[native['unit']][3])
    subject = re.escape(native['quantity'])
    value = str(native['answer'])
    qualifier = ' ' + re.escape(' '.join(contract.RATE_QUALIFIER)) if native['basis'] == 'stated_rates' else ''
    alternatives = rf'(?:the (?:calculated )?{subject} is {value} {unit}|i get {value} {unit} for the {subject})'
    if not re.fullmatch(alternatives + qualifier + r'\.', literal, re.I):
        return None
    return literal[0].upper() + literal[1:]
