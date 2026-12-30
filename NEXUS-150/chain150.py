"""NEXUS-150 independent multi-step five-quantity planning curriculum.

New three-operation nested structure:
  sub(mul(add(a,b), c), add(d,e))
with five distinct quantities (a,b,c,d,e) and new owners/items/wording.
The program signature was never seen in prior curricula and no prior covered
signature can consume five distinct question quantities, so before Academy
the runtime verifier fails closed (uncovered structure / quantity mismatch).
Two wording variants are used for independent train/dev/transfer probe; a
third unseen-wording variant is an exploratory stress probe only.
Never derived from GSM8K; probe excluded from train/dev.
"""

from hashlib import sha256
import random

OWNERS = ('Tessa', 'Ravi', 'Lina', 'Owen')
ITEMS = ('beads', 'cards', 'shells', 'tokens', 'blocks', 'badges')


def _variant(owner, item, a, b, c, d, e, which):
    if which == 0:
        return (
            f'{owner} starts with {a} {item} and receives {b} more {item}. '
            f'{owner} puts that combined amount on each of {c} trays. '
            f'Separately, {owner} places {d} {item} in a pile and adds '
            f'{e} more {item} to that pile. How many more {item} are on the '
            f'trays than in the separate pile?')
    if which == 1:
        return (
            f'At first {owner} has {a} {item}, and then gets {b} additional '
            f'{item}. Each of the {c} shelves is loaded with that same '
            f'combined quantity. In another spot {owner} gathers {d} {item} '
            f'and then includes {e} more {item}. What is the difference '
            f'between the {item} on the shelves and the {item} in the other '
            f'spot?')
    return (
        f'{owner} initially holds {a} {item} before acquiring {b} further '
        f'{item}. That resulting quantity is placed on every shelf of a '
        f'{c}-shelf unit. Elsewhere {owner} assembles {d} {item} and then '
        f'treats it with {e} additional {item}. By how much does the shelf '
        f'unit exceed the elsewhere collection?')


def _problem(rng, which):
    while True:
        owner = rng.choice(OWNERS)
        item = rng.choice(ITEMS)
        a = rng.randint(2, 9)
        b = rng.randint(2, 9)
        c = rng.randint(2, 4)
        d = rng.randint(2, 9)
        e = rng.randint(2, 9)
        if len({a, b, c, d, e}) != 5:
            continue
        if (a + b) * c <= d + e:
            continue
        break
    question = _variant(owner, item, a, b, c, d, e, which)
    program = dict(
        op='sub',
        a=dict(op='mul', a=dict(op='add', a=a, b=b), b=c),
        b=dict(op='add', a=d, b=e))
    return dict(
        skill='multi_step_five_quantity_chain',
        wording_variant=which,
        question=question,
        program=program,
        question_sha256=sha256(question.encode('utf-8')).hexdigest(),
    )


def _generate(seed, count, forbidden, variant_mode='train'):
    rng = random.Random(seed)
    rows = []
    attempts = 0
    while len(rows) < count:
        attempts += 1
        if attempts > count * 2000:
            raise RuntimeError('cannot generate unique chain rows')
        if variant_mode == 'train':
            which = attempts % 2
        elif variant_mode == 'stress':
            which = 2
        else:
            which = attempts % 2
        row = _problem(rng, which)
        if row['question_sha256'] in forbidden:
            continue
        forbidden.add(row['question_sha256'])
        rows.append(row)
    return rows


def build_splits(forbidden_hashes=()):
    forbidden = set(forbidden_hashes)
    train = _generate(150101, 160, forbidden, 'train')
    dev = _generate(150102, 28, forbidden, 'train')
    transfer_probe = _generate(150103, 24, forbidden, 'train')
    stress_probe = _generate(150104, 12, forbidden, 'stress')
    all_rows = train + dev + transfer_probe + stress_probe
    all_hashes = [row['question_sha256'] for row in all_rows]
    prior = set(forbidden_hashes)
    return dict(
        train=train,
        dev=dev,
        transfer_probe=transfer_probe,
        stress_probe=stress_probe,
        counts=dict(train=len(train), dev=len(dev),
                    transfer_probe=len(transfer_probe),
                    stress_probe=len(stress_probe)),
        hashes_unique=len(all_hashes) == len(set(all_hashes)),
        disjoint_from_prior_curricula=all(h not in prior
                                          for h in all_hashes),
        transfer_disjoint_from_training=not (
            {r['question_sha256'] for r in transfer_probe}
            & {r['question_sha256'] for r in train + dev + stress_probe}),
        stress_disjoint_from_training=not (
            {r['question_sha256'] for r in stress_probe}
            & {r['question_sha256'] for r in train + dev + transfer_probe}),
        independent_of_gsm8k=True,
        note=('independent five-quantity multi-step chain curriculum; new '
              'three-operation structure and new wording; probe excluded from '
              'train/dev; stress variant unseen in training; no GSM8K data'),
    )
