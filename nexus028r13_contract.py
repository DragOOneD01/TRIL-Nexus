"""Extended native TRIL contract for NEXUS-028R13.

Extends nexus028r3_contract without modifying it:
1. Adds @calc:sub (subtraction executed in the native 015IR3 VM via 'sub' procedure).
2. Supports shared missing variables (e.g. missing distance 'd' in d/v2 - d/v1 -> min).
3. Adds @attr (multi-valued entity->attribute graphs executed natively via HLR reachability,
   answering 'What is/are <entity>?' with multiple properties).
"""

import re
import time

import nexus028 as old
import nexus028r3_contract as base


UNITS = base.UNITS
QUANTITY_NAMES = base.QUANTITY_NAMES
OPERATIONS = ('add', 'sub', 'mul', 'div')
RATE_QUALIFIER = base.RATE_QUALIFIER


def unit_token(unit):
    return base.unit_token(unit)


def quantity_target(plan):
    return base.quantity_target(plan)


def attr_target(facts, query_entity):
    """Build @attr @fact <entity> <prop> ... @ask_entity <entity> @end target sequence."""
    out = ['@attr']
    for entity, prop in facts:
        out.extend(('@fact', old.cp(entity), old.cp(prop)))
    out.extend(('@ask_entity', old.cp(query_entity), '@end'))
    return out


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
    """Parse @quantity (with @calc:sub), @attr, or fallback to base/028 parsers."""
    tokens = proposal['tokens']
    if not tokens:
        raise ValueError('Empty proposal.')

    if tokens[0] == '@attr':
        if not proposal['terminated'] or len(tokens) < 7 or tokens[-1] != '@end':
            raise ValueError('Incomplete attribute proposal.')
        facts = []
        query_entity = None
        i = 1
        while i < len(tokens) - 1:
            tok = tokens[i]
            if tok == '@fact':
                if i + 2 >= len(tokens) - 1:
                    raise ValueError('Incomplete @fact in @attr.')
                e_tok, p_tok = tokens[i + 1], tokens[i + 2]
                if not (isinstance(e_tok, dict) and isinstance(p_tok, dict)):
                    raise ValueError('Attribute facts must be copied spans.')
                facts.append([e_tok['copy'], p_tok['copy']])
                i += 3
            elif tok == '@ask_entity':
                if i + 1 >= len(tokens) - 1:
                    raise ValueError('Incomplete @ask_entity in @attr.')
                q_tok = tokens[i + 1]
                if not isinstance(q_tok, dict):
                    raise ValueError('Attribute query must be a copied span.')
                query_entity = q_tok['copy']
                i += 2
            else:
                raise ValueError(f'Unexpected token in @attr: {tok!r}')
        if not facts or not query_entity:
            raise ValueError('Attribute plan needs at least one fact and one query entity.')
        return {'kind': 'attr', 'facts': facts, 'query': query_entity}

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

    return base.parse(proposal, x)


def execute_quantity(x, a, plan):
    """Execute @quantity plan (including @calc:sub) inside the native 015IR3 VM."""
    missing = validate_quantity(plan)
    unit = plan['unit']
    result = {
        'kind': 'quantity',
        'unit': unit,
        'quantity': QUANTITY_NAMES[UNITS[unit][0]],
        'plan': plan,
        'answer': None,
        'basis': base.quantity_basis(plan),
    }
    if missing:
        return {**result, 'status': 'MISSING_VALUE', 'missing': missing}
    if x.select.solver is None:
        return {**result, 'status': 'ABSTAIN', 'reason': 'native_HRL_unavailable'}

    # If no subtraction, delegate directly to proven 028R3 VM executor
    if not any(s.get('op') == 'sub' for s in plan['steps']):
        return base.execute_quantity(x, a, plan)

    started = time.monotonic()
    vm = old.ir.g.VM(x.mem, x.select, a.steps, a.seconds_per_item)
    stack = []
    nonzero = []
    for step in plan['steps']:
        if 'op' not in step:
            _, factor, divisor, _ = UNITS[step['unit']]
            stack.append((base.product(base.number(step['value']), base.number(factor)), base.number(divisor)))
            continue
        rn, rd = stack.pop()
        ln, ld = stack.pop()
        if step['op'] == 'add':
            if ld == rd:
                stack.append((base.call('tail_add', ln, rn), ld))
            else:
                stack.append((base.call('tail_add', base.product(ln, rd), base.product(rn, ld)), base.product(ld, rd)))
        elif step['op'] == 'sub':
            # Compute |ln*rd - rn*ld| via native sub; check ordering cleanly
            if ld == rd:
                left_num, right_num, den = ln, rn, ld
            else:
                left_num, right_num, den = base.product(ln, rd), base.product(rn, ld), base.product(ld, rd)
            # Use native VM 'sub' (saturating natural subtraction: sub(a,b) + sub(b,a) == |a - b|!)
            diff = base.call('tail_add', base.call('sub', left_num, right_num), base.call('sub', right_num, left_num))
            stack.append((diff, den))
        elif step['op'] == 'mul':
            stack.append((base.product(ln, rn), base.product(ld, rd)))
        else:
            nonzero.append(rn)
            stack.append((base.product(ln, rd), base.product(ld, rn)))

    numerator, denominator = stack.pop()
    _, factor, divisor, _ = UNITS[unit]
    numerator = base.product(numerator, base.number(divisor))
    denominator = base.product(denominator, base.number(factor))
    compiled = base.call('@pair', numerator, denominator)
    for check in reversed(nonzero):
        compiled = base.call('@pair', check, compiled)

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
        check = base.call('pred', base.number(d))
        division = base.call('@pair', check, base.call('divmod', base.number(n), check, base.number(0), check))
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


def execute_attr(x, a, plan):
    """Execute @attr plan natively through HLR reachability (no hardcoded answer lookup)."""
    facts = plan['facts']
    query_raw = plan['query']
    q_cf = query_raw.casefold()

    # Build canonical casefolded node list for native HLR graph reachability
    entities = []
    props = []
    for e, p in facts:
        if e.casefold() not in [u.casefold() for u in entities]:
            entities.append(e)
        if p.casefold() not in [v.casefold() for v in props]:
            props.append(p)

    matched_entity = next((e for e in entities if e.casefold() == q_cf), None)
    if matched_entity is None:
        return {
            'status': 'UNKNOWN',
            'kind': 'attr',
            'entity': query_raw,
            'attributes': [],
            'plan': plan,
            'scope': 'Conditional on interlocutor-provided facts; no world-fact promotion.',
        }

    # Map entities and properties onto native HLR graph symbols
    nodes = entities + props
    if len(nodes) > 15:
        return {'status': 'ABSTAIN', 'kind': 'attr', 'reason': 'graph_capacity_exceeded', 'plan': plan}
    syms = list('ABCDEFGHIJKLMNOP')
    root = syms[0]
    node_sym = {n.casefold(): syms[i + 1] for i, n in enumerate(nodes)}
    edges = set()
    for e, p in facts:
        edges.add((node_sym[e.casefold()], node_sym[p.casefold()]))
    # Pad from root to supported graph size (6, 8, 12, 16)
    used = len(nodes) + 1
    target_size = next(n for n in (6, 8, 12, 16) if n >= used)
    for i in range(1, target_size):
        edges.add((root, syms[i]))
    edge_tuple = tuple(sorted(edges))

    # Query HLR reachability from matched_entity to every candidate property!
    src_sym = node_sym[matched_entity.casefold()]
    found_attrs = []
    native_calls = []
    for p in props:
        dst_sym = node_sym[p.casefold()]
        job = x.m.r.r7.Input('attr-query', edge_tuple, src_sym, dst_sym, 'epistemic', target_size, 'base')
        dist = x.dr.cr1.neural_solve(x.m, x.models, [job], x.device, a.eval_batch)[0]
        native_calls.append({'entity': matched_entity, 'attribute': p, 'distance': int(dist)})
        if dist == 1:
            found_attrs.append(p)

    if not found_attrs:
        return {
            'status': 'UNKNOWN',
            'kind': 'attr',
            'entity': matched_entity,
            'attributes': [],
            'native_calls': native_calls,
            'plan': plan,
            'scope': 'Conditional on interlocutor-provided facts; no world-fact promotion.',
        }
    return {
        'status': 'ANSWER',
        'kind': 'attr',
        'entity': matched_entity,
        'attributes': found_attrs,
        'native_calls': native_calls,
        'plan': plan,
        'scope': 'Conditional on interlocutor-provided facts; no world-fact promotion.',
    }


def reverse_source(result):
    if result.get('kind') == 'attr' and result.get('status') == 'ANSWER':
        return ['@result', '@attr', result['entity'], *result['attributes']]
    return base.reverse_source(result)


def reverse_attr_target(result):
    entity = result['entity']
    attrs = result['attributes']
    verb = 'are' if entity.casefold().endswith('s') else 'is'
    out = [old.cp(entity), verb]
    for i, attr in enumerate(attrs):
        if i > 0:
            out.append('and')
        out.append(old.cp(attr))
    out.append('.')
    return out


def checked_english(proposal, native):
    """Audit generated English against native result (including @attr multi-valued answers)."""
    if native.get('kind') == 'attr':
        if not proposal['terminated'] or native['status'] != 'ANSWER':
            return None
        actual = proposal['tokens']
        expected = reverse_attr_target(native)
        # Allow either 'is' or 'are' while strictly conserving entity + all attributes in order
        if len(actual) != len(expected):
            return None
        if actual[0] != expected[0] or actual[1] not in ('is', 'are') or actual[2:] != expected[2:]:
            return None
        text = ' '.join(old.literal(actual)).replace(' .', '.')
        return text[0].upper() + text[1:]
    return base.checked_english(proposal, native)
