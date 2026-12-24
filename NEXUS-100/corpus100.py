"""NEXUS-100 deterministic offline corpus for the factorial top-k parser.

The study corpus is copied from the NEXUS-099 offline paraphrase generator so
NEXUS-100 isolates the factorized top-k parser architecture from corpus changes.
Development, reverse-development and the sealed examination are unchanged from
NEXUS-094R1.
"""

import random

from lessons094 import (CLAIM_KEYS, KEYS, REAL_STATUS, SAID, STATUSES, SURFACE,
                        VALUES, lesson)
from lessons094r1 import EXTRA_SAID
import corpus097r1

SEED = 99101
NEW_KEYS = corpus097r1.NEW_KEYS
NEW_VALUES = corpus097r1.NEW_VALUES
NEW_NAMES = corpus097r1.NEW_NAMES

ASSERTION_EXTRA = (
    'I want my {k} to be {v}.',
    'Note that my {k} is {v}.',
    'Set the {k} value to {v}.',
    'The {k} is now {v}.',
)
CORRECTION_EXTRA = (
    'Please fix my {k}; it is {v}.',
    'Replace the {k} value with {v}.',
    'My {k} should be changed to {v}.',
    'Use {v} instead for my {k}.',
)
ASK_EXTRA = (
    'Can you tell me what my {k} is?',
    'What was my {k} again?',
    'Please recall the value of my {k}.',
    'What did you record for my {k}?',
)
MORE_SAID = {
    'open': ('hello dear', 'hi dear', 'greetings to you', 'welcome my friend',
             'good to see you again', 'i greet you', 'i am pleased to see you',
             'hello once again', 'warm greetings', 'good wishes to you'),
    'ack': ('i thank you for that', 'that is kind of you', 'i appreciate that',
            'many thanks to you', 'that helps me', 'thanks very much',
            'i am thankful for that', 'i find that helpful',
            'understood, many thanks', 'cheers for that'),
    'close': ('i am leaving now', 'i will see you soon', 'i must depart',
              'time for me to go', 'until later', 'take care of yourself',
              'i am off now', 'speak soon', 'i bid you farewell',
              'i am going away now'),
}
MORE_ASK = {
    'identity': ('what name shall i use', 'please share your name',
                 'what do people call you', 'what is your assistant name',
                 'how are you named', 'give me your name',
                 'what should i refer to you as', 'what is the name you use',
                 'tell me what to call you'),
    'skills': ('what abilities can you demonstrate', 'which skills do you have',
               'what tasks can you handle', 'what are you able to perform',
               'which competences are proven', 'what can you do well',
               'what abilities have you learned', 'which tasks are supported',
               'describe the things you can do'),
    'limits': ('what are your weak areas', 'which tasks are not shown',
               'what can you not do well', 'which abilities lack evidence',
               'what are your known gaps', 'what should i not expect from you',
               'which tasks are beyond you', 'what are your uncertain abilities',
               'what can you not perform yet'),
    'turn': ('what did i tell you earlier on', 'can you remember what i said',
             'what fact did i share', 'please repeat my earlier detail',
             'what information did i give you', 'which detail did i mention',
             'bring back what i shared with you', 'what did i say before now',
             'recall the fact i shared'),
}
CONTRAST_EXTRA = (
    ('i raised my hand to greet you', [['@contact', '@open']]),
    ('i thanked you for all your help', [['@contact', '@ack']]),
    ('i am leaving you for now', [['@contact', '@close']]),
    ('i would like to learn your name', [['@ask', '@self', '@identity']]),
    ('i would like to learn your abilities', [['@ask', '@self', '@skills']]),
    ('i would like to learn your limitations', [['@ask', '@self', '@limits']]),
    ('i waved at you to say hello', [['@contact', '@open']]),
    ('i expressed my thanks to you', [['@contact', '@ack']]),
    ('i am saying goodbye now', [['@contact', '@close']]),
    ('i am curious about what you are called', [['@ask', '@self', '@identity']]),
    ('i am curious what you are able to do', [['@ask', '@self', '@skills']]),
    ('i am curious what you are unable to do', [['@ask', '@self', '@limits']]),
)


def build():
    rows = [*corpus097r1.build()]
    all_keys = [*KEYS['train'], *NEW_KEYS]
    all_values = [*VALUES['train'], *NEW_VALUES]
    for ki, key in enumerate(all_keys):
        for vi, value in enumerate(all_values):
            for pattern in ASSERTION_EXTRA:
                rows.append(lesson(pattern.format(k=key, v=value),
                                   [['@assert', '@user', key, value]], family='assertion'))
            for pattern in CORRECTION_EXTRA:
                rows.append(lesson(pattern.format(k=key, v=value),
                                   [['@correct', '@user', key, value]], family='correction'))
        for pattern in ASK_EXTRA:
            rows.append(lesson(pattern.format(k=key), [['@ask', '@user', key]], family='fact'))
    for topic, texts in MORE_SAID.items():
        for text in texts:
            rows.append(lesson(text, [['@contact', '@' + topic]], family=topic))
    for topic, texts in MORE_ASK.items():
        for text in texts:
            rows.append(lesson(text, [['@ask', '@self', '@' + topic]], family=topic))
    for name in NEW_NAMES:
        rows.append(lesson(f'My name is {name}.', [['@read', '@self', '@identity', name]],
                           'tril', 'identity_response'))
    for text, frames in CONTRAST_EXTRA:
        rows.append(lesson(text, frames, family='contrast'))

    social = []
    for topic in ('open', 'ack', 'close'):
        for text in (*SAID['train'][topic], *EXTRA_SAID[topic], *MORE_SAID[topic]):
            social.append((topic, text))
    asks = []
    for topic in ('identity', 'skills', 'limits', 'turn'):
        for text in (*SAID['train'][topic], *MORE_ASK[topic]):
            asks.append((topic, text))
    rng = random.Random(SEED + 1)
    rng.shuffle(social)
    rng.shuffle(asks)
    composed = 0
    for social_topic, social_text in social:
        for ask_topic, ask_text in asks:
            if composed >= 600:
                break
            ask = ask_text.strip().rstrip('?') + '?'
            rows.append(lesson(f'{social_text}, {ask}',
                               [['@contact', '@' + social_topic],
                                ['@ask', '@self', '@' + ask_topic]],
                               family='composed'))
            composed += 1
        if composed >= 600:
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
