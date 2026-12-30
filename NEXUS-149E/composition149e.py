"""NEXUS-149E independent known-vocabulary compositional curriculum.

New two-owner nested multiplication+addition structure:
  '<owner1> has a boxes with b items in each box. <owner2> has c boxes with d
   items in each box. How many items in total does <owner1> and <owner2> have?'
All question words, owners, items, numbers and program operators are already in
the NEXUS-149D parent vocabulary; the new program structure add(mul,mul) was
never seen in base/paraphrase training. Four distinct quantities per row make
the quantity-binding verifier fail-closed before Academy. Independent of
GSM8K; transfer probe excluded from Academy train/dev.
"""

from hashlib import sha256
import random

OWNERS = ('Aster', 'Bella', 'Cyrus', 'Dora')
ITEMS = ('pencils', 'bags', 'books', 'apples', 'boxes', 'cups')


def _problem(rng):
    while True:
        owner_a, owner_b = rng.sample(OWNERS, 2)
        item = rng.choice(ITEMS)
        a = rng.randint(2, 9)
        b = rng.randint(2, 9)
        c = rng.randint(2, 9)
        d = rng.randint(2, 9)
        if len({a, b, c, d}) == 4:
            break
    question = (
        f'{owner_a} has {a} boxes with {b} {item} in each box. '
        f'{owner_b} has {c} boxes with {d} {item} in each box. '
        f'How many {item} in total does {owner_a} and {owner_b} have?')
    program = dict(
        op='add', a=dict(op='mul', a=a, b=b),
        b=dict(op='mul', a=c, b=d))
    return dict(
        skill='two_owner_total_composition',
        question=question,
        program=program,
        question_sha256=sha256(question.encode('utf-8')).hexdigest(),
    )


def _generate(seed, count, forbidden):
    rng = random.Random(seed)
    rows = []
    attempts = 0
    while len(rows) < count:
        attempts += 1
        if attempts > count * 500:
            raise RuntimeError('cannot generate unique composition rows')
        row = _problem(rng)
        if row['question_sha256'] in forbidden:
            continue
        forbidden.add(row['question_sha256'])
        rows.append(row)
    return rows


def build_splits(base_hashes=(), paraphrase_hashes=()):
    base_set = set(base_hashes)
    para_set = set(paraphrase_hashes)
    forbidden = set(base_set) | set(para_set)
    academy_train = _generate(149601, 120, forbidden)
    academy_dev = _generate(149602, 28, forbidden)
    transfer_probe = _generate(149603, 24, forbidden)
    all_rows = academy_train + academy_dev + transfer_probe
    all_hashes = [row['question_sha256'] for row in all_rows]
    return dict(
        academy_train=academy_train,
        academy_dev=academy_dev,
        transfer_probe=transfer_probe,
        counts=dict(academy_train=len(academy_train),
                    academy_dev=len(academy_dev),
                    transfer_probe=len(transfer_probe)),
        hashes_unique=len(all_hashes) == len(set(all_hashes)),
        disjoint_from_base=all(h not in base_set for h in all_hashes),
        disjoint_from_paraphrase=all(h not in para_set for h in all_hashes),
        transfer_disjoint_from_training=not (
            {r['question_sha256'] for r in transfer_probe}
            & {r['question_sha256']
               for r in academy_train + academy_dev}),
        independent_of_gsm8k=True,
        note=('independent known-vocabulary two-owner composition curriculum; '
              'probe excluded from Academy train/dev; no GSM8K data'),
    )
