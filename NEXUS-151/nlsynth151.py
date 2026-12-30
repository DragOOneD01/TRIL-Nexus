"""NEXUS-151 broad independent natural-language slot-program curriculum.

Synthetic general math word problems across common grade-school schemas
(totals, differences, equal groups, sharing, fractions, rates, comparisons,
multi-step chains, two-group totals) with varied owners/items, numbers up to
large values and optional irrelevant-number distractor sentences. Targets are
slot programs q0..qK; numbers are bound transparently at runtime by extracted
quantities. Independent of GSM8K; probe excluded from train/dev.
"""

from hashlib import sha256
import random
import re

OWNERS = ('Milo', 'Nora', 'Omar', 'Priya', 'Tessa', 'Ravi', 'Lina', 'Owen',
          'Aster', 'Bella', 'Cyrus', 'Dora')
ITEMS = ('pencils', 'books', 'apples', 'cups', 'boxes', 'marbles',
         'stickers', 'cookies', 'coins', 'ribbons', 'stamps', 'beads',
         'cards', 'shells', 'tokens', 'blocks', 'badges')
PLACEHOLDER_RE = re.compile(r'\{(\w+)\}')


def _expr_to_slot(expr, slot_index):
    if isinstance(expr, str):
        return slot_index[expr]
    op = expr[0]
    args = expr[1:]
    if op in ('add', 'sub', 'mul', 'div'):
        return dict(op=op, a=_expr_to_slot(args[0], slot_index),
                    b=_expr_to_slot(args[1], slot_index))
    if op == 'frac_of':
        return dict(op='frac_of', value=_expr_to_slot(args[0], slot_index),
                    p=_expr_to_slot(args[1], slot_index),
                    q=_expr_to_slot(args[2], slot_index))
    raise ValueError(f'unsupported expression op {op}')


def _add_distractor(template, values, rng):
    if rng.random() >= 0.30:
        return template
    extra = rng.randint(2, 60)
    thing = rng.choice(ITEMS)
    values['extra'] = extra
    sentence = rng.choice((
        f' A shelf nearby holds {{extra}} spare {thing}.',
        f' There are {{extra}} extra {thing} in a drawer.',
        f' In another room there are {{extra}} {thing}.',
        f' A bench holds {{extra}} {thing} as well.',
    ))
    if rng.random() < 0.5:
        return sentence + ' ' + template
    return template + ' ' + sentence


def _make(template, values, expr, skill, rng):
    values = dict(values)
    template = _add_distractor(template, values, rng)
    names = PLACEHOLDER_RE.findall(template)
    for name in names:
        if name not in values:
            raise ValueError(f'missing placeholder value: {name}')
    numeric_names = [name for name in names
                     if isinstance(values[name], int)
                     and not isinstance(values[name], bool)]
    if len(numeric_names) != len(set(numeric_names)):
        raise ValueError(f'repeated numeric placeholder: {template}')
    slot_index = {name: index for index, name in enumerate(numeric_names)}
    if any(name not in slot_index for name in re.findall(r'\{(\w+)\}', template)
           if isinstance(values.get(name), int)):
        raise ValueError('numeric placeholder mapping failed')
    question = template.format(**values)
    slot_program = _expr_to_slot(expr, slot_index)
    return dict(
        skill=skill,
        question=question,
        slot_program=slot_program,
        question_sha256=sha256(question.encode('utf-8')).hexdigest(),
    )


def _add_total(rng):
    owner = rng.choice(OWNERS)
    item = rng.choice(ITEMS)
    a, b = rng.randint(2, 500), rng.randint(2, 500)
    if rng.random() < 0.5:
        template = ('{owner} has {a} {item}. Later {owner} receives '
                    '{b} more {item}. How many {item} does {owner} have now?')
    else:
        template = ('There are {a} {item} in {owner} bag and {b} {item} on '
                    'the table. What is the total number of {item}?')
    return template, dict(owner=owner, item=item, a=a, b=b), \
        ('add', 'a', 'b'), 'add_total'


def _sub_diff(rng):
    owner = rng.choice(OWNERS)
    item = rng.choice(ITEMS)
    a = rng.randint(10, 900)
    b = rng.randint(1, a - 1)
    if rng.random() < 0.5:
        template = ('{owner} starts with {a} {item} and gives away {b} '
                    '{item}. How many {item} remain with {owner}?')
    else:
        template = ('A box holds {a} {item}, but {b} {item} are removed. '
                    'How many {item} are left in the box?')
    return template, dict(owner=owner, item=item, a=a, b=b), \
        ('sub', 'a', 'b'), 'sub_difference'


def _mul_groups(rng):
    owner = rng.choice(OWNERS)
    item = rng.choice(ITEMS)
    a, b = rng.randint(2, 60), rng.randint(2, 99)
    if rng.random() < 0.5:
        template = ('{owner} packs {a} bags and puts {b} {item} in every '
                    'bag. How many {item} are in all the bags?')
    else:
        template = ('There are {a} shelves, and each shelf contains {b} '
                    '{item}. What is the total number of {item} on the '
                    'shelves?')
    return template, dict(owner=owner, item=item, a=a, b=b), \
        ('mul', 'a', 'b'), 'mul_groups'


def _div_share(rng):
    owner = rng.choice(OWNERS)
    item = rng.choice(ITEMS)
    groups = rng.randint(2, 30)
    per = rng.randint(2, 99)
    total = groups * per
    if rng.random() < 0.5:
        template = ('{owner} shares {a} {item} equally among {b} friends. '
                    'How many {item} does each friend get?')
    else:
        template = ('A total of {a} {item} is split into {b} equal groups. '
                    'How many {item} are in each group?')
    return template, dict(owner=owner, item=item, a=total, b=groups), \
        ('div', 'a', 'b'), 'div_share'


def _add_mul(rng):
    owner = rng.choice(OWNERS)
    item = rng.choice(ITEMS)
    a, b, c = rng.randint(2, 30), rng.randint(2, 40), rng.randint(1, 80)
    if rng.random() < 0.5:
        template = ('{owner} buys {a} boxes with {b} {item} in each box, '
                    'and also has {c} extra {item}. How many {item} does '
                    '{owner} have in total?')
    else:
        template = ('There are {a} trays with {b} {item} on each tray, plus '
                    '{c} {item} on the table. How many {item} are there '
                    'altogether?')
    return template, dict(owner=owner, item=item, a=a, b=b, c=c), \
        ('add', ('mul', 'a', 'b'), 'c'), 'add_mul_groups'


def _mul_sub(rng):
    owner = rng.choice(OWNERS)
    item = rng.choice(ITEMS)
    a, b = rng.randint(2, 30), rng.randint(2, 40)
    total = a * b
    c = rng.randint(1, total - 1)
    if rng.random() < 0.5:
        template = ('{owner} has {a} packs with {b} {item} in each pack and '
                    'gives away {c} {item}. How many {item} does {owner} '
                    'have left?')
    else:
        template = ('There are {a} boxes with {b} {item} inside each box. '
                    'If {c} {item} are sold, how many {item} remain?')
    return template, dict(owner=owner, item=item, a=a, b=b, c=c), \
        ('sub', ('mul', 'a', 'b'), 'c'), 'mul_then_sub'


def _fraction_remaining(rng):
    owner = rng.choice(OWNERS)
    item = rng.choice(ITEMS)
    den = rng.choice((2, 3, 4, 5, 6))
    p = rng.randint(1, den - 1)
    base = rng.randint(2, 40) * den
    if rng.random() < 0.5:
        template = ('{owner} has {base} {item} and gives away {p}/{den} of '
                    'them. How many {item} does {owner} have left?')
    else:
        template = ('A basket holds {base} {item}. If {p}/{den} of the '
                    '{item} are donated, how many {item} are still in the '
                    'basket?')
    return template, dict(owner=owner, item=item, base=base, p=p, den=den), \
        ('sub', 'base', ('frac_of', 'base', 'p', 'den')), \
        'fraction_remaining'


def _chain_three_op(rng):
    owner = rng.choice(OWNERS)
    item = rng.choice(ITEMS)
    a, b = rng.randint(2, 20), rng.randint(2, 30)
    total = a * b
    c = rng.randint(1, 60)
    d = rng.randint(1, total + c - 1)
    if rng.random() < 0.5:
        template = ('{owner} fills {a} crates with {b} {item} in each '
                    'crate, then adds {c} loose {item}, and finally removes '
                    '{d} {item}. How many {item} remain?')
    else:
        template = ('{owner} has {a} trays with {b} {item} on each tray, '
                    'adds {c} {item}, and removes {d} {item}. How many '
                    '{item} are left?')
    return template, dict(owner=owner, item=item, a=a, b=b, c=c, d=d), \
        ('sub', ('add', ('mul', 'a', 'b'), 'c'), 'd'), \
        'three_step_chain'


def _two_group_total(rng):
    owner, other = rng.sample(OWNERS, 2)
    item = rng.choice(ITEMS)
    a, b = rng.randint(2, 30), rng.randint(2, 40)
    c, d = rng.randint(2, 30), rng.randint(2, 40)
    template = ('{owner} has {a} boxes with {b} {item} in each box, while '
                '{other} has {c} bags with {d} {item} in each bag. How many '
                '{item} do they have together?')
    return template, dict(owner=owner, other=other, item=item,
                          a=a, b=b, c=c, d=d), \
        ('add', ('mul', 'a', 'b'), ('mul', 'c', 'd')), \
        'two_group_total'


def _rate_unit(rng):
    owner = rng.choice(OWNERS)
    item = rng.choice(ITEMS)
    qty = rng.randint(2, 25)
    per = rng.randint(2, 60)
    total = qty * per
    want = rng.randint(2, 40)
    template = ('{owner} pays {total} dollars for {qty} {item}. At this '
                'same price, how much do {want} {item} cost?')
    return template, dict(owner=owner, item=item, total=total, qty=qty,
                          want=want), \
        ('mul', ('div', 'total', 'qty'), 'want'), 'unit_rate_total'


def _comparison_more_total(rng):
    owner, other = rng.sample(OWNERS, 2)
    item = rng.choice(ITEMS)
    a, b = rng.randint(2, 400), rng.randint(2, 400)
    template = ('{owner} has {a} {item}. {other} has {b} more {item} than '
                '{owner}. How many {item} do they have altogether?')
    return template, dict(owner=owner, other=other, item=item, a=a, b=b), \
        ('add', 'a', ('add', 'a', 'b')), 'comparison_total'


GENERATORS = (
    _add_total, _sub_diff, _mul_groups, _div_share, _add_mul, _mul_sub,
    _fraction_remaining, _chain_three_op, _two_group_total, _rate_unit,
    _comparison_more_total,
)


def _generate(seed, count, forbidden):
    rng = random.Random(seed)
    rows = []
    attempts = 0
    while len(rows) < count:
        attempts += 1
        if attempts > count * 300:
            raise RuntimeError('cannot generate unique nlsynth rows')
        generator = GENERATORS[attempts % len(GENERATORS)]
        template, values, expr, skill = generator(rng)
        row = _make(template, values, expr, skill, rng)
        if row['question_sha256'] in forbidden:
            continue
        forbidden.add(row['question_sha256'])
        rows.append(row)
    return rows


def build_splits(forbidden_hashes=()):
    forbidden = set(forbidden_hashes)
    train = _generate(151101, 1200, forbidden)
    dev = _generate(151102, 140, forbidden)
    transfer_probe = _generate(151103, 120, forbidden)
    all_rows = train + dev + transfer_probe
    all_hashes = [row['question_sha256'] for row in all_rows]
    prior = set(forbidden_hashes)
    return dict(
        train=train,
        dev=dev,
        transfer_probe=transfer_probe,
        counts=dict(train=len(train), dev=len(dev),
                    transfer_probe=len(transfer_probe)),
        hashes_unique=len(all_hashes) == len(set(all_hashes)),
        disjoint_from_prior_curricula=all(h not in prior
                                          for h in all_hashes),
        transfer_disjoint_from_training=not (
            {r['question_sha256'] for r in transfer_probe}
            & {r['question_sha256'] for r in train + dev}),
        independent_of_gsm8k=True,
        note=('broad independent natural-language slot-program curriculum; '
              'synthetic templates, varied owners/items/numbers, optional '
              'irrelevant-number distractors; probe excluded from train/dev; '
              'no GSM8K data'),
    )
