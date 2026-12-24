"""NEXUS-105 study corpus: richer multi-frame response phrasing for the realizer."""

import random

from lessons094 import CLAIM_KEYS, REAL_STATUS, STATUSES, SURFACE, lesson
import corpus100

SEED = 105101
FORMS = (
    lambda key, status: f'{key} {SURFACE[status]}.',
    lambda key, status: f'For {key}, the evidence {SURFACE[status]}.',
)
SOCIAL_PREFIX = (
    ('Hello.', '@open'),
    ('Greetings.', '@open'),
    ('Good to see you.', '@open'),
    ('Thanks.', '@ack'),
)


def build():
    rows = [*corpus100.build()]
    rng = random.Random(SEED)
    for _ in range(420):
        length = rng.choice((2, 3, 4, 5))
        keys = rng.sample(CLAIM_KEYS, length)
        sequence = [(key, REAL_STATUS.get(key, rng.choice(STATUSES))) for key in keys]
        clauses = [FORMS[rng.randrange(len(FORMS))](key, status)
                   for key, status in sequence]
        text = ' '.join(clauses)
        frames = [['@claim', status, key] for key, status in sequence]
        rows.append(lesson(text, frames, 'tril', 'claim_sequence'))
    for _ in range(120):
        length = rng.choice((2, 3, 4))
        keys = rng.sample(CLAIM_KEYS, length)
        sequence = [(key, REAL_STATUS.get(key, rng.choice(STATUSES))) for key in keys]
        prefix, social = rng.choice(SOCIAL_PREFIX)
        clauses = [FORMS[rng.randrange(len(FORMS))](key, status)
                   for key, status in sequence]
        text = prefix + ' ' + ' '.join(clauses)
        frames = [['@contact', social]] + [['@claim', status, key]
                                           for key, status in sequence]
        rows.append(lesson(text, frames, 'tril', 'claim_sequence'))
    merged = {}
    for row in rows:
        key = (row['speaker'], row['text'])
        if key in merged and merged[key]['frames'] != row['frames']:
            raise ValueError(f'Conflicting generated study target for {key!r}')
        merged[key] = row
    return list(merged.values())
