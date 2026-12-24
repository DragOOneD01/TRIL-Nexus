"""Typed language proposals and native execution for NEXUS-028R3."""

import re
import time

import nexus028 as old


# Scale to kilometres and hours. These are unit definitions, not task answers.
UNITS = {'km': ((1, 0), 1, 1, 'kilometres'), 'm': ((1, 0), 1, 1000, 'metres'),
         'h': ((0, 1), 1, 1, 'hours'), 'min': ((0, 1), 1, 60, 'minutes'),
         'kmph': ((1, -1), 1, 1, 'kilometres per hour')}
QUANTITY_NAMES = {(1, 0): 'distance', (0, 1): 'duration', (1, -1): 'average speed'}
OPERATIONS = ('add', 'mul', 'div')
RATE_QUALIFIER = ('if', 'the', 'stated', 'speeds', 'hold', 'over', 'their', 'intervals')


def unit_token(unit):
    return '@unit:' + unit


def quantity_target(plan):
    output = ['@quantity']
    for step in plan['steps']:
        if 'op' in step:
            output.append('@calc:' + step['op'])
        elif step['value'] is None:
            output.extend(('@missing', unit_token(step['unit'])))
        else:
            output.extend(('@lit', old.cp(step['value']), unit_token(step['unit'])))
    return [*output, '@out', unit_token(plan['unit']), '@end']


def validate_quantity(plan):
    if plan['unit'] not in UNITS or not 1 <= len(plan['steps']) <= 7:
        raise ValueError('Provide a supported output unit and one to seven expression steps.')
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
            if step['op'] == 'add':
                if left != right:
                    raise ValueError('Addition requires quantities of the same dimension.')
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
    tokens = proposal['tokens']
    if not tokens or tokens[0] != '@quantity':
        return old.parse_plan(proposal, x)
    if not proposal['terminated'] or len(tokens) < 6 or tokens[-3] != '@out' or tokens[-1] != '@end':
        raise ValueError('Incomplete quantity proposal.')
    steps = []
    index = 1
    while index < len(tokens) - 3:
        token = tokens[index]
        if isinstance(token, str) and token.startswith('@calc:'):
            steps.append({'op': token[6:]})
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
        if not isinstance(unit, str) or not unit.startswith('@unit:'):
            raise ValueError('Expected a supported quantity unit.')
        steps.append({'value': value, 'unit': unit[6:]})
        index += 1
    out = tokens[-2]
    if not isinstance(out, str) or not out.startswith('@unit:'):
        raise ValueError('Expected an output unit.')
    plan = {'kind': 'quantity', 'steps': steps, 'unit': out[6:]}
    validate_quantity(plan)
    return plan


def number(value):
    return ('num', value)


def call(name, *args):
    return ('call', name, list(args))


def product(left, right):
    if left == number(1):
        return right
    if right == number(1):
        return left
    if right[0] == left[0] == 'num' and left[1] > right[1]:
        left, right = right, left
    return call('tail_mul', left, right)


def execute_quantity(x, a, plan):
    missing = validate_quantity(plan)
    unit = plan['unit']
    result = {'kind': 'quantity', 'unit': unit, 'quantity': QUANTITY_NAMES[UNITS[unit][0]],
              'plan': plan, 'answer': None, 'basis': quantity_basis(plan)}
    if missing:
        return {**result, 'status': 'MISSING_VALUE', 'missing': missing}
    if x.select.solver is None:
        return {**result, 'status': 'ABSTAIN', 'reason': 'native_HRL_unavailable'}

    started = time.monotonic()
    vm = old.ir.g.VM(x.mem, x.select, a.steps, a.seconds_per_item)
    stack = []
    nonzero = []
    for step in plan['steps']:
        if 'op' not in step:
            _, factor, divisor, _ = UNITS[step['unit']]
            stack.append((product(number(step['value']), number(factor)), number(divisor)))
            continue
        rn, rd = stack.pop()
        ln, ld = stack.pop()
        if step['op'] == 'add':
            if ld == rd:
                stack.append((call('tail_add', ln, rn), ld))
            else:
                stack.append((call('tail_add', product(ln, rd), product(rn, ld)), product(ld, rd)))
        elif step['op'] == 'mul':
            stack.append((product(ln, rn), product(ld, rd)))
        else:
            nonzero.append(rn)
            stack.append((product(ln, rd), product(ld, rn)))
    numerator, denominator = stack.pop()
    _, factor, divisor, _ = UNITS[unit]
    numerator = product(numerator, number(divisor))
    denominator = product(denominator, number(factor))
    # Evaluate arithmetic and all divisor checks in the existing VM. The host
    # constructs typed calls and inspects their outputs, including exactness.
    compiled = call('@pair', numerator, denominator)
    for check in reversed(nonzero):
        compiled = call('@pair', check, compiled)
    trace = {'numerator_ast': numerator, 'denominator_ast': denominator}
    calls_before, masks_before = x.select.calls, len(x.select.trace)
    try:
        values, steps = vm.run(compiled)
        for _ in nonzero:
            value, values = values
            if value == 0:
                return {**result, 'status': 'ABSTAIN', 'reason': 'division_by_zero', 'trace': trace}
        n, d = values
        trace.update(numerator=n, denominator=d, preparation_steps=steps)
        if d == 0:
            return {**result, 'status': 'ABSTAIN', 'reason': 'division_by_zero', 'trace': trace}
        if d == 1:
            return {**result, 'status': 'ANSWER', 'answer': n, 'trace': trace}
        budget = a.steps - steps
        seconds = a.seconds_per_item - (time.monotonic() - started)
        if budget < 1 or seconds <= 0:
            raise old.ir.g.Blocked('Execution budget exhausted.')
        check = call('pred', number(d))
        division = call('@pair', check, call('divmod', number(n), check, number(0), check))
        (initial, (value, residual)), used = old.ir.g.VM(x.mem, x.select, budget, seconds).run(division)
        trace['division_steps'] = used
        if residual != initial:
            return {**result, 'status': 'ABSTAIN', 'reason': 'non_integral_result', 'trace': trace}
        return {**result, 'status': 'ANSWER', 'answer': value, 'trace': trace}
    except old.ir.g.Blocked as exc:
        return {**result, 'status': 'ABSTAIN', 'reason': str(exc), 'trace': trace}
    finally:
        trace['hrl_selector_calls'] = x.select.calls - calls_before
        trace['hrl_new_branch_decisions'] = x.select.trace[masks_before:]


def quantity_basis(plan):
    has_rate = any(step.get('unit') == 'kmph' for step in plan['steps'])
    return 'stated_rates' if has_rate and plan['unit'] != 'kmph' else 'provided_quantities'


def reverse_source(result):
    if result['kind'] == 'quantity' and result['status'] == 'ANSWER':
        return ['@result', '@quantity', unit_token(result['unit']), '@basis:' + result['basis'], str(result['answer'])]
    return old.result_tokens(result)


def reverse_quantity_target(result):
    qualifier = RATE_QUALIFIER if result['basis'] == 'stated_rates' else ()
    return ['the', *result['quantity'].split(), 'is', old.cp(result['answer']),
            *UNITS[result['unit']][3].split(), *qualifier, '.']


def checked_english(proposal, native):
    """Accept generated statements only in the supported, auditable grammar."""
    if not proposal['terminated'] or native['status'] != 'ANSWER':
        return None
    kind = native['kind']
    actual = proposal['tokens']
    if kind == 'class':
        if len(actual) != 4 * len(native['answer']):
            return None
        for i, (entity, role) in enumerate(native['answer']):
            who, relation, which, stop = actual[4 * i:4 * i + 4]
            if who != old.cp(entity) or relation != 'is' or which != old.cp(role) or stop != '.':
                return None
    elif kind in ('quantity', 'math', 'road'):
        if kind == 'road' and native['answer'] == old.ir.NEG:
            return None
        subject = native['quantity'] if kind == 'quantity' else 'result' if kind == 'math' else 'distance'
        suffix = UNITS[native['unit']][3].split() if kind == 'quantity' else []
        qualifier = RATE_QUALIFIER if kind == 'quantity' and native['basis'] == 'stated_rates' else ()
        header = ['the', *subject.split(), 'is']
        stop = len(header)
        if (actual[:stop] != header or actual[stop:stop + 1] != [old.cp(native['answer'])]
                or actual[stop + 1:] != [*suffix, *qualifier, '.']):
            return None
    else:
        return None
    if not actual:
        return None
    text = ' '.join(old.literal(actual)).replace(' .', '.')
    return text[0].upper() + text[1:]
