"""NEXUS-151 transparent quantity extraction + slot-program representation.

Programs reference quantity occurrences by slot qK instead of literal numbers,
allowing arbitrary magnitudes and unused distractor quantities while keeping
explicit, gold-free binding. Supports integer/decimal digit tokens and
number words zero..twenty. Never reads evaluator gold labels.
"""

from fractions import Fraction
import re

TOKEN_RE = re.compile(r'\d+(?:\.\d+)?|[a-z]+')
COMMA_RE = re.compile(r'(?<=\d),(?=\d{3}(?:\D|$))')
SLOT_RE = re.compile(r'^q(\d+)$')
OPS = ('add', 'sub', 'mul', 'div', 'frac_of')
SLOT_COUNT = 12  # q0..q11
SPECIAL_TOKENS = ('<pad>', '<start>', '<end>', '<unk>')

NUMBER_WORDS = {
    'zero': 0, 'one': 1, 'two': 2, 'three': 3, 'four': 4, 'five': 5,
    'six': 6, 'seven': 7, 'eight': 8, 'nine': 9, 'ten': 10,
    'eleven': 11, 'twelve': 12, 'thirteen': 13, 'fourteen': 14,
    'fifteen': 15, 'sixteen': 16, 'seventeen': 17, 'eighteen': 18,
    'nineteen': 19, 'twenty': 20,
}


def _normalize(text):
    return COMMA_RE.sub('', str(text).casefold())


def extract_quantities(question):
    """Return numeric quantities in textual occurrence order."""
    values = []
    for match in TOKEN_RE.finditer(_normalize(question)):
        token = match.group(0)
        if token[0].isdigit():
            values.append(Fraction(token) if '.' in token else int(token))
        elif token in NUMBER_WORDS:
            values.append(NUMBER_WORDS[token])
    return values


def extract_quantity_details(question):
    details = []
    for match in TOKEN_RE.finditer(_normalize(question)):
        token = match.group(0)
        if token[0].isdigit():
            value = Fraction(token) if '.' in token else int(token)
            details.append(dict(token=token, value=str(value),
                                start=match.start(), end=match.end()))
        elif token in NUMBER_WORDS:
            details.append(dict(token=token, value=str(NUMBER_WORDS[token]),
                                start=match.start(), end=match.end()))
    return details


def build_slot_vocab():
    words = list(OPS) + [f'q{index}' for index in range(SLOT_COUNT)]
    vocab = list(SPECIAL_TOKENS) + sorted(words)
    return vocab, {word: index for index, word in enumerate(vocab)}


def slot_program_tokens(program):
    if isinstance(program, int) and not isinstance(program, bool):
        if program < 0 or program >= SLOT_COUNT:
            raise ValueError(f'slot index out of vocabulary: {program}')
        return [f'q{program}']
    if not isinstance(program, dict) or 'op' not in program:
        raise ValueError('malformed slot program node')
    op = program['op']
    if op in ('add', 'sub', 'mul', 'div'):
        return [op] + slot_program_tokens(program['a']) \
            + slot_program_tokens(program['b'])
    if op == 'frac_of':
        return ['frac_of'] + slot_program_tokens(program['value']) \
            + slot_program_tokens(program['p']) \
            + slot_program_tokens(program['q'])
    raise ValueError(f'unsupported slot program op {op}')


def parse_slot_program(tokens):
    tokens = [str(token) for token in tokens]
    position = [0]

    def parse():
        if position[0] >= len(tokens):
            raise ValueError('incomplete program')
        token = tokens[position[0]]
        position[0] += 1
        if token in ('add', 'sub', 'mul', 'div'):
            return dict(op=token, a=parse(), b=parse())
        if token == 'frac_of':
            return dict(op='frac_of', value=parse(), p=parse(), q=parse())
        match = SLOT_RE.match(token)
        if match:
            index = int(match.group(1))
            if index >= SLOT_COUNT:
                raise ValueError(f'slot index out of vocabulary: {index}')
            return index
        raise ValueError(f'unexpected program token {token}')

    program = parse()
    if position[0] != len(tokens):
        raise ValueError('trailing program tokens')
    return program


def slot_program_signature(program):
    if isinstance(program, int) and not isinstance(program, bool):
        return ('q',)
    op = program['op']
    if op in ('add', 'sub', 'mul', 'div'):
        return (op, slot_program_signature(program['a']),
                slot_program_signature(program['b']))
    if op == 'frac_of':
        return ('frac_of', slot_program_signature(program['value']),
                slot_program_signature(program['p']),
                slot_program_signature(program['q']))
    raise ValueError(f'unsupported slot program op {op}')


def slot_signature_name(signature):
    if signature == ('q',):
        return 'q'
    return signature[0] + '(' + ','.join(
        slot_signature_name(child) for child in signature[1:]) + ')'


def covered_signatures(rows):
    return {slot_program_signature(row['slot_program']) for row in rows}


def bind_slot_program(slot_program, quantities):
    def bind(node):
        if isinstance(node, int) and not isinstance(node, bool):
            if node < 0 or node >= len(quantities):
                raise ValueError(f'slot_out_of_range:{node}')
            return quantities[node]
        op = node['op']
        if op in ('add', 'sub', 'mul', 'div'):
            return dict(op=op, a=bind(node['a']), b=bind(node['b']))
        if op == 'frac_of':
            return dict(op='frac_of', value=bind(node['value']),
                        p=bind(node['p']), q=bind(node['q']))
        raise ValueError(f'unsupported slot program op {op}')
    return bind(slot_program)


def literal_to_slot_program(literal_program, quantities):
    """Convert a literal curriculum program to a slot program using values.

    Sequential leaf consumption in program traversal order; legitimate
    fraction alias sub(whole, frac_of(whole,p,q)) maps frac_of.value to the
    same whole slot. Fails closed if question quantities do not match leaves.
    """
    position = [0]

    def take(expected):
        if position[0] >= len(quantities):
            raise ValueError('insufficient quantities for literal program')
        index = position[0]
        actual = quantities[index]
        position[0] += 1
        if Fraction(expected) != Fraction(actual):
            raise ValueError(
                f'quantity mismatch at {index}: expected {expected} got {actual}')
        return index

    def convert(node):
        if isinstance(node, int) and not isinstance(node, bool):
            return take(node)
        op = node['op']
        if (op == 'sub' and isinstance(node['b'], dict)
                and node['b'].get('op') == 'frac_of'
                and isinstance(node['a'], int)
                and isinstance(node['b'].get('value'), int)
                and node['a'] == node['b']['value']):
            left = take(node['a'])
            p = take(node['b']['p'])
            q = take(node['b']['q'])
            return dict(op='sub', a=left,
                        b=dict(op='frac_of', value=left, p=p, q=q))
        if op in ('add', 'sub', 'mul', 'div'):
            return dict(op=op, a=convert(node['a']), b=convert(node['b']))
        if op == 'frac_of':
            return dict(op='frac_of', value=convert(node['value']),
                        p=convert(node['p']), q=convert(node['q']))
        raise ValueError(f'unsupported literal program op {op}')

    slot_program = convert(literal_program)
    if position[0] != len(quantities):
        raise ValueError(
            f'unused quantities in literal conversion: '
            f'{position[0]} of {len(quantities)}')
    return slot_program


def collect_slots(slot_program):
    if isinstance(slot_program, int) and not isinstance(slot_program, bool):
        return [slot_program]
    op = slot_program['op']
    if op in ('add', 'sub', 'mul', 'div'):
        return collect_slots(slot_program['a']) + collect_slots(
            slot_program['b'])
    if op == 'frac_of':
        return (collect_slots(slot_program['value'])
                + collect_slots(slot_program['p'])
                + collect_slots(slot_program['q']))
    raise ValueError(f'unsupported slot program op {op}')


def selfcheck():
    tokens = extract_quantities(
        'Milo has 5 pencils and three more pencils, plus 1,200 stickers.')
    slot = literal_to_slot_program(dict(op='add', a=5, b=3), [5, 3])
    encoded = slot_program_tokens(slot)
    decoded = parse_slot_program(encoded)
    fraction_slot = literal_to_slot_program(
        dict(op='sub', a=12,
             b=dict(op='frac_of', value=12, p=1, q=2)),
        [12, 1, 2])
    checks = dict(
        extraction_mixed=bool(tokens == [5, 3, 1200]),
        literal_conversion=bool(slot == dict(op='add', a=0, b=1)),
        token_roundtrip=bool(encoded == ['add', 'q0', 'q1']
                             and decoded == slot),
        fraction_alias_conversion=bool(
            fraction_slot == dict(
                op='sub', a=0,
                b=dict(op='frac_of', value=0, p=1, q=2))),
        collect_slots=bool(collect_slots(fraction_slot) == [0, 0, 1, 2]),
        vocabulary=bool(len(build_slot_vocab()[0]) == 4 + 5 + SLOT_COUNT),
    )
    return dict(checks=checks, all_ok=all(checks.values()))
