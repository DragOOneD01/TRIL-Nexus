"""NEXUS-029 Domain-Agnostic Native TRIL Contract with Strict Physical-Unit Grounding.

Extends nexus028r13_contract without modifying any prior version:
1. Adds dimensionless '@unit:count' (dim=(0, 0)) for general everyday arithmetic
   (inventory, stock, items, boxes, money, etc.) executed natively in the 015IR3 VM.
2. Enforces strict physical-unit grounding: km/m/h/min/kmph are admissible ONLY when
   distance/time/speed cues are lexically present in the input text. Prevents hallucinating
   kilometres or hours on non-kinematic problems.
3. Fixes singular/plural @attr reverse realization ('Granite is grey.' vs 'Lemons are yellow and green.').
"""

import re

import nexus028 as old
import nexus028r3_contract as base_contract
import nexus028r5 as typed
import nexus028r13_contract as r13_contract
import nexus028r13_model as r13_model
import nexus028r13r5 as r13r5


UNITS = {
    **base_contract.UNITS,
    'count': ((0, 0), 1, 1, 'items'),
}
QUANTITY_NAMES = {
    **base_contract.QUANTITY_NAMES,
    (0, 0): 'total',
}
OPERATIONS = ('add', 'sub', 'mul', 'div')
UNIT_MARKERS = tuple('@unit:' + u for u in UNITS)

# Pure lexical domain cues for physical-unit grounding (never selects an answer)
DIST_CUE = re.compile(r'^(?:km|km/h|kmph|m|metres?|meters?|kilometres?|kilometers?|far|distance|length|long|highway|road|roads|route|track|trail|span|segment|segment[s]?|leg|away|ahead|offshore)$', re.I)
TIME_CUE = re.compile(r'^(?:h|hr|hrs|hours?|min|mins|minutes?|time|duration|elapsed|km/h|kmph|arrival|interval|intervals|takes?|took|lasts?|spends?|later|after|closing)$', re.I)
SPEED_CUE = re.compile(r'^(?:km/h|kmph|speed|speeds|rate|rates|fast|steady|constant|cruises?|velocity|per)$', re.I)


def unit_token(unit):
    return '@unit:' + unit


def allowed_physical_units(source):
    """Return the set of admissible unit tokens grounded in the input's lexical domain."""
    words = [w for w in source[1:] if isinstance(w, str)]
    has_dist = any(DIST_CUE.fullmatch(w) for w in words)
    has_time = any(TIME_CUE.fullmatch(w) for w in words)
    has_speed = any(SPEED_CUE.fullmatch(w) for w in words)

    allowed = {'@unit:count'}
    if has_dist or has_speed:
        allowed.update(('@unit:km', '@unit:m'))
    if has_time or has_speed:
        allowed.update(('@unit:h', '@unit:min'))
    if has_speed or (has_dist and has_time):
        allowed.add('@unit:kmph')
    return allowed


def validate_quantity(plan):
    if plan['unit'] not in UNITS or not 1 <= len(plan['steps']) <= 9:
        raise ValueError('Provide a supported output unit and one to nine expression steps.')
    stack = []
    missing = []
    for index, step in enumerate(plan['steps']):
        if not isinstance(step, dict):
            raise ValueError('A quantity step must be an object.')
        if set(step) == {'value', 'unit'} and step['unit'] in UNITS:
            value = step['value']
            if value is None:
                missing.append({'index': index, 'unit': step['unit']})
            elif type(value) is not int or not 0 <= value <= 99999:
                raise ValueError('Use a natural-number operand of at most five digits.')
            stack.append(UNITS[step['unit']][0])
        elif set(step) == {'op'} and step['op'] in OPERATIONS and len(stack) >= 2:
            right, left = stack.pop(), stack.pop()
            if step['op'] in ('add', 'sub'):
                if left != right:
                    raise ValueError('Addition and subtraction require quantities of the same dimension.')
                stack.append(left)
            elif step['op'] == 'mul':
                stack.append(tuple(a + b for a, b in zip(left, right)))
            else:
                stack.append(tuple(a - b for a, b in zip(left, right)))
        else:
            raise ValueError('An expression step is incomplete or unsupported.')
    if stack != [UNITS[plan['unit']][0]]:
        raise ValueError('The expression does not produce the requested unit.')
    return missing


def parse(proposal, x):
    """Parse @quantity (with count + sub), @attr, or fallback to R13/base parsers."""
    tokens = proposal['tokens']
    if not tokens:
        raise ValueError('Empty proposal.')
    if tokens[0] == '@quantity':
        if not proposal['terminated'] or len(tokens) < 6 or tokens[-3] != '@out' or tokens[-1] != '@end':
            raise ValueError('Incomplete quantity proposal.')
        steps = []
        index = 1
        while index < len(tokens) - 3:
            token = tokens[index]
            if isinstance(token, str) and token.startswith('@calc:'):
                op = token[6:]
                if op not in OPERATIONS:
                    raise ValueError(f'Unsupported operation: {op}')
                steps.append({'op': op})
                index += 1
                continue
            if token not in ('@lit', '@missing'):
                raise ValueError('Expected a copied quantity, a missing operand or an operation.')
            index += 1
            value = None
            if token == '@lit':
                copied = tokens[index]
                raw = copied.get('copy', '') if isinstance(copied, dict) else ''
                if not re.fullmatch(r'[0-9]{1,5}', raw):
                    raise ValueError('The proposed operand is not a copied natural number.')
                value = int(raw)
                index += 1
            unit = tokens[index]
            if not isinstance(unit, str) or not unit.startswith('@unit:') or unit[6:] not in UNITS:
                raise ValueError('Expected a supported quantity unit.')
            steps.append({'value': value, 'unit': unit[6:]})
            index += 1
        out = tokens[-2]
        if not isinstance(out, str) or not out.startswith('@unit:') or out[6:] not in UNITS:
            raise ValueError('Expected an output unit.')
        plan = {'kind': 'quantity', 'steps': steps, 'unit': out[6:]}
        validate_quantity(plan)
        return plan
    return r13_contract.parse(proposal, x)


def execute_quantity(x, a, plan):
    """Execute @quantity (including dimensionless count & @calc:sub) in native 015IR3 VM."""
    # Temporarily bind UNITS and QUANTITY_NAMES into base_contract/r13_contract for shared VM execution
    old_base_units = base_contract.UNITS
    old_base_names = base_contract.QUANTITY_NAMES
    old_r13_units = r13_contract.UNITS
    old_r13_names = r13_contract.QUANTITY_NAMES
    old_r13_val = r13_contract.validate_quantity
    try:
        base_contract.UNITS = UNITS
        base_contract.QUANTITY_NAMES = QUANTITY_NAMES
        r13_contract.UNITS = UNITS
        r13_contract.QUANTITY_NAMES = QUANTITY_NAMES
        r13_contract.validate_quantity = validate_quantity
        return r13r5.execute_quantity_v5(x, a, plan)
    finally:
        base_contract.UNITS = old_base_units
        base_contract.QUANTITY_NAMES = old_base_names
        r13_contract.UNITS = old_r13_units
        r13_contract.QUANTITY_NAMES = old_r13_names
        r13_contract.validate_quantity = old_r13_val


def _quantity_next_029(tokens, grounded_units):
    index, depth, steps = 1, 0, 0
    while index < len(tokens):
        token = tokens[index]
        index += 1
        if token == '@lit':
            if index == len(tokens):
                return (), typed.NATURAL
            index += 1
        if token in ('@lit', '@missing'):
            if index == len(tokens):
                return tuple(u for u in UNIT_MARKERS if u in grounded_units), None
            index += 1
            depth += 1
            steps += 1
        elif token == '@out':
            if index == len(tokens):
                return tuple(u for u in UNIT_MARKERS if u in grounded_units), None
            if index + 1 == len(tokens):
                return ('@end',), None
            return ('<eos>',), None
        else:
            depth -= 1
            steps += 1
    markers = []
    if steps < 9:
        if steps + depth + 1 <= 9:
            markers.extend(('@lit', '@missing'))
        if depth >= 2:
            markers.extend('@calc:' + op for op in OPERATIONS)
    if depth == 1:
        markers.append('@out')
    return tuple(markers), None


def forward_admissible_029(prefix, ids, source, vocab):
    """Typed contract syntax mask with strict physical-unit grounding & non-duplication."""
    if not prefix:
        kinds = ('@quantity', '@attr', '@class', '@math', '@road', '@research', '@reject')
        return [vocab.stoi[m] for m in kinds if m in vocab.stoi]
    if prefix[0] == '@reject':
        return [vocab.stoi['@end' if len(prefix) == 1 else '<eos>']]

    if prefix[0] == '@quantity':
        grounded = allowed_physical_units(source)
        allowed = _quantity_next_029(prefix, grounded)
    elif prefix[0] == '@attr':
        allowed = r13_model._attr_next_r13(prefix)
    else:
        allowed = typed.admissible(prefix)
    if allowed is None:
        return None
    markers, pattern = allowed

    # Prevent immediate back-to-back duplication of the exact same number span
    last_lit_id = None
    if prefix[0] == '@quantity' and prefix[-1] == '@lit' and len(prefix) >= 4:
        if prefix[-4] == '@lit' and isinstance(prefix[-3], dict) and len(ids) >= 3:
            last_lit_id = ids[-3]

    # Also prevent duplicating the exact same (span_id, @unit:kmph) across two legs (fixes O04!)
    used_speed_ids = set()
    if prefix[0] == '@quantity' and prefix[-1] == '@lit':
        for pos in range(1, len(prefix) - 2):
            if (prefix[pos] == '@lit' and isinstance(prefix[pos + 1], dict)
                    and prefix[pos + 2] == '@unit:kmph' and pos + 2 < len(ids)):
                used_speed_ids.add(ids[pos + 2])

    choices = [vocab.stoi[m] for m in markers if m in vocab.stoi]
    if pattern is not None:
        for i in range(1, len(source)):
            if pattern.fullmatch(source[i]):
                tid = vocab.n + i
                if last_lit_id is not None and tid == last_lit_id:
                    continue
                if tid in used_speed_ids:
                    continue
                choices.append(tid)
    return choices


def reverse_source(result):
    if result.get('kind') == 'quantity' and result.get('unit') == 'count' and result.get('status') == 'ANSWER':
        return ['@result', '@quantity', '@unit:count', '@basis:provided_quantities', str(result['answer'])]
    if result.get('kind') == 'attr' and result.get('status') == 'ANSWER':
        num_tag = '@pl' if result['entity'].casefold().endswith('s') else '@sg'
        return ['@result', '@attr', num_tag, result['entity'], *result['attributes']]
    return r13_contract.reverse_source(result)


def reverse_count_target(result):
    return ['the', 'total', 'is', old.cp(result['answer']), '.']


def checked_english(proposal, native):
    if native.get('kind') == 'quantity' and native.get('unit') == 'count':
        if not proposal['terminated'] or native['status'] != 'ANSWER':
            return None
        expected = reverse_count_target(native)
        if proposal['tokens'] != expected:
            return None
        text = ' '.join(old.literal(proposal['tokens'])).replace(' .', '.')
        return text[0].upper() + text[1:]
    if native.get('kind') == 'attr':
        if not proposal['terminated'] or native['status'] != 'ANSWER':
            return None
        expected = r13_contract.reverse_attr_target(native)
        if proposal['tokens'] != expected:
            return None
        text = ' '.join(old.literal(proposal['tokens'])).replace(' .', '.')
        return text[0].upper() + text[1:]
    return r13_contract.checked_english(proposal, native)
