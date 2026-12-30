"""NEXUS-149B extended native arithmetic extension (new versioned module).

Adds exact Fraction arithmetic and multi-step expression execution for the
independent general math curriculum. Historical VM/core files are untouched.
"""

from fractions import Fraction


def evaluate(program):
    if isinstance(program, (int, float, Fraction)) and not isinstance(program, bool):
        return Fraction(program)
    if not isinstance(program, dict) or 'op' not in program:
        raise ValueError('malformed program')
    op = program['op']
    if op in ('const',):
        value = program['value']
        return value if isinstance(value, Fraction) else Fraction(value)
    if op in ('add', 'sub', 'mul', 'div'):
        a = evaluate(program['a'])
        b = evaluate(program['b'])
        if op == 'add':
            return a + b
        if op == 'sub':
            return a - b
        if op == 'mul':
            return a * b
        if b == 0:
            raise ValueError('division_by_zero')
        return a / b
    if op == 'frac_of':
        value = evaluate(program['value'])
        p = evaluate(program['p'])
        q = evaluate(program['q'])
        if q == 0:
            raise ValueError('division_by_zero')
        return value * p / q
    raise ValueError(f'unsupported operation {op}')


def execute(program):
    try:
        value = evaluate(program)
        if not isinstance(value, Fraction):
            value = Fraction(value)
        if value.denominator == 1:
            answer = int(value.numerator)
        else:
            answer = f'{value.numerator}/{value.denominator}'
        return dict(executed=True, answer=answer, exact=str(value), issue=None)
    except Exception as exc:
        return dict(executed=False, answer=None, exact=None,
                    issue=f'{type(exc).__name__}: {exc}')


def selfcheck():
    add = execute(dict(op='add', a=3, b=4))
    mul = execute(dict(op='mul', a=6, b=7))
    div = execute(dict(op='div', a=5, b=2))
    frac = execute(dict(op='frac_of', value=12, p=1, q=3))
    multi = execute(dict(op='sub', a=dict(op='mul', a=4, b=5), b=3))
    zero = execute(dict(op='div', a=9, b=0))
    checks = dict(
        add=bool(add['executed'] and add['answer'] == 7),
        mul=bool(mul['executed'] and mul['answer'] == 42),
        div_fraction=bool(div['executed'] and div['answer'] == '5/2'),
        fraction_of=bool(frac['executed'] and frac['answer'] == 4),
        multi_step=bool(multi['executed'] and multi['answer'] == 17),
        div_zero_fail_closed=bool(not zero['executed']
                                  and 'division_by_zero' in zero['issue']),
    )
    return dict(checks=checks, all_ok=all(checks.values()))
