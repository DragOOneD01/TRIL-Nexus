"""NEXUS-097 deterministic offline compositional corpus.

Extends the authored NEXUS-094R1 study with systematic slot recombinations,
train-only keys/values/names, composed social+request utterances and
multi-claim sequences.  No external LLM, no exam data and no runtime phrase
lookup are used.  Development, reverse-development and the sealed examination
remain the NEXUS-094R1 splits.
"""

import random

from lessons094 import (CLAIM_KEYS, KEYS, REAL_STATUS, SAID, STATUSES, SURFACE,
                        VALUES, ask_fact, assertion, correction, lesson)
from lessons094r1 import (EXTRA_ASK, EXTRA_ASSERTION, EXTRA_CORRECTION,
                          EXTRA_COMPOSED, EXTRA_CONTRAST, EXTRA_SAID,
                          study as base_study)

SEED = 97001
NEW_KEYS = ('device', 'serial')
NEW_VALUES = ('hazel', 'marble')
NEW_NAMES = ('orion', 'lyra', 'vega', 'rigel')
ASSERTION_PATTERNS = (
    'My {k} is {v}.',
    'Please remember that my {k} is {v}.',
    'I use {v} as my {k}.',
    'For this session, my {k} is {v}.',
    *EXTRA_ASSERTION,
)
CORRECTION_PATTERNS = (
    'Correction, my {k} is {v}.',
    'I need to correct my {k} to {v}.',
    'Update my {k} to {v}.',
    'I meant {v} for my {k}.',
    *EXTRA_CORRECTION,
)
ASK_PATTERNS = (
    'What is my {k}?',
    'Could you tell me my {k}?',
    'Which value is my {k}?',
    'What my {k} is?',
    'Please recall my {k}.',
    *EXTRA_ASK,
)
CONTACT_TOPICS = ('open', 'ack', 'close')
ASK_TOPICS = ('identity', 'skills', 'limits', 'turn')


def build():
    rows = [*base_study()]
    all_keys = [*KEYS['train'], *NEW_KEYS]
    all_values = [*VALUES['train'], *NEW_VALUES]

    for ki, key in enumerate(all_keys):
        for vi, value in enumerate(all_values):
            j = (ki + vi) % len(ASSERTION_PATTERNS)
            rows.append(lesson(ASSERTION_PATTERNS[j].format(k=key, v=value),
                               [['@assert', '@user', key, value]], family='assertion'))
            rows.append(lesson(CORRECTION_PATTERNS[j].format(k=key, v=value),
                               [['@correct', '@user', key, value]], family='correction'))
            rows.append(lesson(f'You reported {value} as your {key}.',
                               [['@read', '@user', key, value]], 'tril', 'response'))
            rows.append(lesson(f'For your {key}, you gave {value}.',
                               [['@read', '@user', key, value]], 'tril', 'response'))
        for j, pattern in enumerate(ASK_PATTERNS):
            rows.append(lesson(pattern.format(k=key), [['@ask', '@user', key]], family='fact'))
        rows.append(lesson(f'I have no evidence for your {key}.',
                           [['@missing', '@user', key]], 'tril', 'uncertainty'))
        rows.append(lesson(f'Could you clarify your {key}?',
                           [['@clarify', '@user', key]], 'tril', 'clarification'))

    for name in NEW_NAMES:
        rows.append(lesson(f'My name is {name}.', [['@read', '@self', '@identity', name]],
                           'tril', 'identity_response'))

    social = []
    for topic in CONTACT_TOPICS:
        for text in (*SAID['train'][topic], *EXTRA_SAID[topic]):
            social.append((topic, text))
    asks = []
    for topic in ASK_TOPICS:
        for text in SAID['train'][topic]:
            asks.append((topic, text))
    rng = random.Random(SEED + 1)
    rng.shuffle(social)
    rng.shuffle(asks)
    composed = 0
    for social_topic, social_text in social:
        for ask_topic, ask_text in asks:
            if composed >= 400:
                break
            ask = ask_text.strip().rstrip('?') + '?'
            rows.append(lesson(f'{social_text}, {ask}',
                               [['@contact', '@' + social_topic],
                                ['@ask', '@self', '@' + ask_topic]],
                               family='composed'))
            composed += 1
        if composed >= 400:
            break

    rng = random.Random(SEED + 2)
    for _ in range(300):
        length = rng.choice((2, 3, 4, 5))
        keys = rng.sample(CLAIM_KEYS, length)
        sequence = []
        for key in keys:
            status = REAL_STATUS.get(key, rng.choice(STATUSES))
            sequence.append((key, status))
        text = ' '.join(f'{key} {SURFACE[status]}.' for key, status in sequence)
        frames = [['@claim', status, key] for key, status in sequence]
        rows.append(lesson(text, frames, 'tril', 'claim_sequence'))

    merged = {}
    for row in rows:
        key = (row['speaker'], row['text'])
        if key in merged and merged[key]['frames'] != row['frames']:
            raise ValueError(f'Conflicting generated study target for {key!r}')
        merged[key] = row
    return list(merged.values())
