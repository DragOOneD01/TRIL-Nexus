"""NEXUS-149F independent lexical/general-language math curriculum.

New owners/items/wording, number words (zero..twenty), mixed singular/plural
and distractor sentences with no numeric words. Uses only the general math
operations already validated (add/sub/mul/div/fraction/units/multi-step).
Split into Academy train/dev and a fresh lexical transfer probe. Not derived
from GSM8K; probe excluded from train/dev.
"""

from hashlib import sha256
import random

OWNERS = ('Milo', 'Nora', 'Omar', 'Priya')
ITEMS = ('marbles', 'stickers', 'cookies', 'coins', 'ribbons', 'stamps')
CONTAINERS = (('crates', 'crate'), ('trays', 'tray'), ('packs', 'pack'))
DISTRACTORS = (
    'The weather is calm today.',
    'Everyone is sitting near the window.',
    'The room is quiet and bright.',
    'A gentle breeze moves the curtain.',
)
NUMBER_WORDS = (
    'zero', 'one', 'two', 'three', 'four', 'five', 'six', 'seven', 'eight',
    'nine', 'ten', 'eleven', 'twelve', 'thirteen', 'fourteen', 'fifteen',
    'sixteen', 'seventeen', 'eighteen', 'nineteen', 'twenty')


def _num(value, word=False):
    return NUMBER_WORDS[value] if word else str(value)


def _problem(skill, question, program):
    return dict(
        skill=skill,
        question=question,
        program=program,
        question_sha256=sha256(question.encode('utf-8')).hexdigest(),
    )


def _distractor(rng, owner, item):
    if rng.random() < 0.5:
        other = rng.choice([name for name in OWNERS if name != owner])
        return f' {other} likes {item} very much.'
    return ' ' + rng.choice(DISTRACTORS)


def _add(rng):
    owner = rng.choice(OWNERS)
    item = rng.choice(ITEMS)
    a, b = rng.randint(1, 9), rng.randint(1, 9)
    q = (f'{owner} starts with {_num(a, True)} {item}. '
         f'Later, {owner} receives {_num(b, True)} additional {item}.'
         f'{_distractor(rng, owner, item)} '
         f'How many {item} does {owner} have now?')
    return _problem('add', q, dict(op='add', a=a, b=b))


def _sub(rng):
    owner = rng.choice(OWNERS)
    item = rng.choice(ITEMS)
    b = rng.randint(1, 4)
    a = rng.randint(6, 18)
    q = (f'{owner} begins with {_num(a, True)} {item} and hands out '
         f'{_num(b, True)} {item} to a friend.'
         f'{_distractor(rng, owner, item)} '
         f'How many {item} remain with {owner}?')
    return _problem('sub', q, dict(op='sub', a=a, b=b))


def _mul(rng):
    owner = rng.choice(OWNERS)
    item = rng.choice(ITEMS)
    a, b = rng.randint(2, 5), rng.randint(2, 5)
    q = (f'{owner} packs {_num(a, True)} crates, and every crate holds '
         f'{_num(b, True)} {item}.'
         f'{_distractor(rng, owner, item)} '
         f'What is the total number of {item} {owner} packs?')
    return _problem('mul', q, dict(op='mul', a=a, b=b))


def _div(rng):
    owner = rng.choice(OWNERS)
    item = rng.choice(ITEMS)
    groups = rng.randint(2, 6)
    per = rng.randint(2, 8)
    total = groups * per
    q = (f'{owner} splits {total} {item} into {groups} equal bundles.'
         f'{_distractor(rng, owner, item)} '
         f'How many {item} are in each bundle?')
    return _problem('div', q, dict(op='div', a=total, b=groups))


def _fraction(rng):
    owner = rng.choice(OWNERS)
    item = rng.choice(ITEMS)
    den = rng.choice((2, 3, 4))
    p = rng.randint(1, den - 1)
    base = rng.randint(2, 6) * den
    q = (f'{owner} has {base} {item} and donates {p}/{den} of the collection.'
         f'{_distractor(rng, owner, item)} '
         f'How many {item} are still with {owner}?')
    program = dict(op='sub', a=base,
                   b=dict(op='frac_of', value=base, p=p, q=den))
    return _problem('fraction', q, program)


def _units(rng):
    owner = rng.choice(OWNERS)
    item = rng.choice(ITEMS)
    big, singular = rng.choice(CONTAINERS)
    per = rng.randint(2, 8)
    groups = rng.randint(2, 8)
    total = per * groups
    q = (f'{owner} gathers {total} {item}. If each {singular} takes {per} '
         f'{item}, how many {big} can {owner} pack?'
         f'{_distractor(rng, owner, item)} ')
    return _problem('units', q, dict(op='div', a=total, b=per))


def _multi(rng):
    owner = rng.choice(OWNERS)
    item = rng.choice(ITEMS)
    a, b, c = rng.randint(2, 5), rng.randint(2, 6), rng.randint(1, 5)
    q = (f'{owner} arranges {a} trays with {b} {item} on every tray. '
         f'Afterward {owner} removes {c} {item}.'
         f'{_distractor(rng, owner, item)} '
         f'How many {item} does {owner} keep?')
    return _problem('multi_step', q,
                    dict(op='sub', a=dict(op='mul', a=a, b=b), b=c))


GENERATORS = (_add, _sub, _mul, _div, _fraction, _units, _multi)


def _generate(seed, count, forbidden):
    rng = random.Random(seed)
    rows = []
    attempts = 0
    while len(rows) < count:
        attempts += 1
        if attempts > count * 400:
            raise RuntimeError('cannot generate unique lexical rows')
        row = GENERATORS[attempts % len(GENERATORS)](rng)
        if row['question_sha256'] in forbidden:
            continue
        forbidden.add(row['question_sha256'])
        rows.append(row)
    return rows


def build_splits(forbidden_hashes=()):
    forbidden = set(forbidden_hashes)
    train = _generate(149701, 280, forbidden)
    dev = _generate(149702, 49, forbidden)
    transfer_probe = _generate(149703, 28, forbidden)
    all_rows = train + dev + transfer_probe
    all_hashes = [row['question_sha256'] for row in all_rows]
    base_set = set(forbidden_hashes)
    return dict(
        train=train,
        dev=dev,
        transfer_probe=transfer_probe,
        counts=dict(train=len(train), dev=len(dev),
                    transfer_probe=len(transfer_probe)),
        hashes_unique=len(all_hashes) == len(set(all_hashes)),
        disjoint_from_prior_curricula=all(h not in base_set
                                          for h in all_hashes),
        transfer_disjoint_from_training=not (
            {r['question_sha256'] for r in transfer_probe}
            & {r['question_sha256'] for r in train + dev}),
        independent_of_gsm8k=True,
        note=('independent lexical/wording curriculum: new owners/items, '
              'number words, distractor sentences; probe excluded from '
              'train/dev; no GSM8K data'),
    )
