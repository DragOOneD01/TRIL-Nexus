"""NEXUS-149B independent general math word-problem curriculum.

NOT derived from GSM8K; deterministic seeds/templates; skills cover add/sub/
mul/div/fractions/units/multi-step. Gold/program are evaluator/curriculum data,
not passed to frozen route during zero-shot probe.
"""

from hashlib import sha256
import random

OWNERS = ('Aster', 'Bella', 'Cyrus', 'Dora')
ITEMS = ('pencils', 'bags', 'books', 'apples', 'boxes', 'cups')
UNITS = (('pencils', 'boxes'), ('apples', 'baskets'), ('books', 'shelves'))


def _hash(text):
    return sha256(text.encode('utf-8')).hexdigest()


def _problem(skill, question, program):
    return dict(skill=skill, question=question, program=program,
                question_sha256=_hash(question))


def _add(rng):
    owner = rng.choice(OWNERS); item = rng.choice(ITEMS)
    a, b = rng.randint(2, 40), rng.randint(1, 30)
    q = f'{owner} has {a} {item}. {owner} gets {b} more {item}. How many {item} does {owner} have now?'
    return _problem('add', q, dict(op='add', a=a, b=b))


def _sub(rng):
    owner = rng.choice(OWNERS); item = rng.choice(ITEMS)
    a = rng.randint(15, 60); b = rng.randint(1, 14)
    q = f'{owner} has {a} {item}. {owner} gives away {b} {item}. How many {item} does {owner} have left?'
    return _problem('sub', q, dict(op='sub', a=a, b=b))


def _mul(rng):
    owner = rng.choice(OWNERS); item = rng.choice(ITEMS)
    a, b = rng.randint(2, 12), rng.randint(2, 12)
    q = f'{owner} has {a} boxes. Each box contains {b} {item}. How many {item} does {owner} have in total?'
    return _problem('mul', q, dict(op='mul', a=a, b=b))


def _div(rng):
    owner = rng.choice(OWNERS); item = rng.choice(ITEMS)
    b = rng.randint(2, 12); per = rng.randint(2, 15); a = b * per
    q = f'{owner} divides {a} {item} equally into {b} groups. How many {item} are in each group?'
    return _problem('div', q, dict(op='div', a=a, b=b))


def _fraction(rng):
    owner = rng.choice(OWNERS); item = rng.choice(ITEMS)
    q_den = rng.choice((2, 3, 4)); p = rng.randint(1, q_den - 1)
    base = rng.randint(2, 12) * q_den
    q = f'{owner} has {base} {item} and gives {p}/{q_den} of them away. How many {item} does {owner} have left?'
    prog = dict(op='sub', a=base,
                b=dict(op='frac_of', value=base, p=p, q=q_den))
    return _problem('fraction', q, prog)


def _units(rng):
    (small, big) = rng.choice(UNITS); owner = rng.choice(OWNERS)
    per = rng.randint(2, 12); groups = rng.randint(2, 12)
    total = per * groups
    singular = {'boxes': 'box', 'baskets': 'basket', 'shelves': 'shelf'}.get(big, big)
    q = (f'{owner} has {total} {small}. Each {singular} '
         f'holds {per} {small}. How many {big} can {owner} fill?')
    return _problem('units', q, dict(op='div', a=total, b=per))


def _multi(rng):
    owner = rng.choice(OWNERS); item = rng.choice(ITEMS)
    a, b, c = rng.randint(2, 10), rng.randint(2, 10), rng.randint(1, 8)
    q = (f'{owner} has {a} boxes with {b} {item} in each box. '
         f'{owner} gives away {c} {item}. How many {item} does {owner} have left?')
    prog = dict(op='sub', a=dict(op='mul', a=a, b=b), b=c)
    return _problem('multi_step', q, prog)


GENERATORS = (_add, _sub, _mul, _div, _fraction, _units, _multi)


def split(seed, count):
    rng = random.Random(seed)
    rows = []
    for index in range(count):
        gen = GENERATORS[index % len(GENERATORS)]
        rows.append(gen(rng))
    return rows


def build_curriculum():
    seen = set()
    splits = {}
    for name, seed, count in (('train', 149001, 140),
                              ('dev', 149002, 42),
                              ('exam', 149003, 70)):
        rng = random.Random(seed)
        rows = []
        attempts = 0
        while len(rows) < count:
            attempts += 1
            if attempts > count * 200:
                raise RuntimeError(f'cannot generate unique {name} questions')
            row = GENERATORS[attempts % len(GENERATORS)](rng)
            if row['question_sha256'] in seen:
                continue
            seen.add(row['question_sha256'])
            rows.append(row)
        splits[name] = rows
    train, dev, exam = splits['train'], splits['dev'], splits['exam']
    return dict(
        train=train, dev=dev, exam=exam,
        counts=dict(train=len(train), dev=len(dev), exam=len(exam)),
        hashes_unique=len(seen) == len(train) + len(dev) + len(exam),
        total=len(seen),
        independent_of_gsm8k=True)
