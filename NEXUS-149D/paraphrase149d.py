"""NEXUS-149D independent held-out paraphrase curriculum for Academy loop.

New general division-sharing wording ('distributes ... evenly among ...
friends; how many ... does each friend get?') NOT present in the base
NEXUS-149B/149C curriculum vocabulary. Used to demonstrate:
  before Academy -> active abstention on unseen lexical items;
  Academy trains on independent examples of the missing wording family;
  transfer to fresh, unseen probe questions of the same family.
Never derived from GSM8K; probe questions are excluded from Academy training.
"""

from hashlib import sha256
import random

OWNERS = ('Aster', 'Bella', 'Cyrus', 'Dora')
ITEMS = ('pencils', 'bags', 'books', 'apples', 'boxes', 'cups')


def _problem(rng):
    owner = rng.choice(OWNERS)
    item = rng.choice(ITEMS)
    groups = rng.randint(2, 12)
    per_group = rng.randint(2, 15)
    total = groups * per_group
    question = (
        f'{owner} distributes {total} {item} evenly among {groups} friends. '
        f'How many {item} does each friend get?')
    return dict(
        skill='div_sharing_paraphrase',
        question=question,
        program=dict(op='div', a=total, b=groups),
        question_sha256=sha256(question.encode('utf-8')).hexdigest(),
    )


def _generate(seed, count, forbidden):
    rng = random.Random(seed)
    rows = []
    attempts = 0
    while len(rows) < count:
        attempts += 1
        if attempts > count * 200:
            raise RuntimeError('cannot generate unique paraphrase rows')
        row = _problem(rng)
        if row['question_sha256'] in forbidden:
            continue
        forbidden.add(row['question_sha256'])
        rows.append(row)
    return rows


def build_splits(base_hashes=()):
    """Build Academy train/dev and a disjoint fresh transfer probe."""
    base_set = set(base_hashes)
    forbidden = set(base_set)
    academy_train = _generate(149501, 120, forbidden)
    academy_dev = _generate(149502, 28, forbidden)
    transfer_probe = _generate(149503, 24, forbidden)
    all_hashes = [row['question_sha256']
                  for row in academy_train + academy_dev + transfer_probe]
    return dict(
        academy_train=academy_train,
        academy_dev=academy_dev,
        transfer_probe=transfer_probe,
        counts=dict(academy_train=len(academy_train),
                    academy_dev=len(academy_dev),
                    transfer_probe=len(transfer_probe)),
        hashes_unique=len(all_hashes) == len(set(all_hashes)),
        disjoint_from_base=all(h not in base_set for h in all_hashes),
        transfer_disjoint_from_training=not (
            {r['question_sha256'] for r in transfer_probe}
            & {r['question_sha256']
               for r in academy_train + academy_dev}),
        independent_of_gsm8k=True,
        note=('independent general division-sharing paraphrase curriculum; '
              'probe questions excluded from Academy train/dev; no GSM8K data'),
    )
