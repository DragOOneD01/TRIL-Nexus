"""NEXUS-097R1 deterministic offline compositional corpus with paraphrase constructions.

Unlike NEXUS-097, this adds new syntactic paraphrases for user-facing
families (not only slot recombinations) and keeps claim-sequence expansion
controlled.  Development, reverse-development and the sealed examination remain
the NEXUS-094R1 splits.
"""

import random

from lessons094 import (CLAIM_KEYS, KEYS, REAL_STATUS, SAID, STATUSES, SURFACE,
                        VALUES, lesson)
from lessons094r1 import (EXTRA_ASK, EXTRA_ASSERTION, EXTRA_CORRECTION,
                          EXTRA_SAID, study as base_study)

SEED = 97101
NEW_KEYS = ('device', 'serial')
NEW_VALUES = ('hazel', 'marble')
NEW_NAMES = ('orion', 'lyra', 'vega', 'rigel')
ASSERTION_NEW = (
    'My {k} is set to {v}.',
    'Remember my {k} as {v}.',
    'Use {v} for my {k}.',
    'Keep my {k} as {v}.',
    'Record my {k} as {v}.',
    'My {k} should be {v}.',
)
CORRECTION_NEW = (
    'There is an error in my {k}; make it {v}.',
    'Please change my {k} to {v}.',
    'Set my {k} to {v} instead.',
    'My {k} is wrong; use {v}.',
    'Update the {k} value to {v}.',
    'Correct my {k} to {v}.',
    'The {k} should now be {v}.',
)
ASK_NEW = (
    'Do you know my {k}?',
    'Please tell me my {k} again.',
    'What did I set my {k} to?',
    'What is the value of my {k}?',
    'Remind me of my {k}.',
    'Can you recall my {k}?',
)
RESPONSE_NEW = (
    'Your {k} is {v}.',
    'I have your {k} as {v}.',
    'The value I have for your {k} is {v}.',
    'I recorded {v} for your {k}.',
)
UNCERTAINTY_NEW = (
    'I do not have evidence about your {k}.',
    'I cannot confirm your {k} yet.',
)
CLARIFY_NEW = (
    'What should your {k} be?',
    'Please clarify the value of your {k}.',
)
NEW_SAID = {
    'open': ('hello my friend', 'hi my friend', 'good morning to you',
             'good afternoon to you', 'nice to see you', 'welcome back',
             'i am glad to see you', 'hello again', 'good to have you here',
             'how are things'),
    'ack': ('thank you for your help', 'i appreciate your help',
            'that is very helpful', 'understood, thank you',
            'many thanks for that', 'thanks for that', 'i am thankful',
            'that works for me', 'good to know', 'i value your help'),
    'close': ('i am heading out', 'time to go', 'i must go now',
              'see you around', 'catch you later', 'i will talk to you soon',
              'that is all for now', 'i need to leave', 'speak to you later',
              'i am on my way out'),
}
NEW_ASK_PHRASES = {
    'identity': ('what name do you go by', 'please tell me your name',
                 'what are you named', 'how can i address you',
                 'tell me your name please', 'who is speaking'),
    'skills': ('which abilities do you have', 'what skills do you possess',
               'what competences can you demonstrate',
               'what tasks are you capable of',
               'what are your demonstrated abilities',
               'which tasks can you perform', 'tell me what you can do',
               'what abilities are documented'),
    'limits': ('what are your limitations', 'which tasks are not proven',
               'what are your limitations and gaps',
               'what can you not perform', 'which abilities are not shown',
               'what are your weaker areas', 'where do you lack evidence',
               'what tasks are beyond your ability'),
    'turn': ('what did i tell you before', 'can you recall what i said',
             'what was the fact i gave you', 'please repeat what i told you',
             'what information did i share', 'which detail did i mention',
             'bring back my earlier detail', 'what did i say earlier'),
}
CONTACT_TOPICS = ('open', 'ack', 'close')
ASK_TOPICS = ('identity', 'skills', 'limits', 'turn')


def build():
    rows = [*base_study()]
    all_keys = [*KEYS['train'], *NEW_KEYS]
    all_values = [*VALUES['train'], *NEW_VALUES]

    for ki, key in enumerate(all_keys):
        for vi, value in enumerate(all_values):
            j = (ki + vi) % len(ASSERTION_NEW)
            rows.append(lesson(ASSERTION_NEW[j].format(k=key, v=value),
                               [['@assert', '@user', key, value]], family='assertion'))
            rows.append(lesson(ASSERTION_NEW[(j + 1) % len(ASSERTION_NEW)].format(k=key, v=value),
                               [['@assert', '@user', key, value]], family='assertion'))
            rows.append(lesson(CORRECTION_NEW[j].format(k=key, v=value),
                               [['@correct', '@user', key, value]], family='correction'))
            rows.append(lesson(CORRECTION_NEW[(j + 1) % len(CORRECTION_NEW)].format(k=key, v=value),
                               [['@correct', '@user', key, value]], family='correction'))
            rows.append(lesson(RESPONSE_NEW[j % len(RESPONSE_NEW)].format(k=key, v=value),
                               [['@read', '@user', key, value]], 'tril', 'response'))
            rows.append(lesson(RESPONSE_NEW[(j + 1) % len(RESPONSE_NEW)].format(k=key, v=value),
                               [['@read', '@user', key, value]], 'tril', 'response'))
        for j, pattern in enumerate(ASK_NEW):
            rows.append(lesson(pattern.format(k=key), [['@ask', '@user', key]], family='fact'))
        for pattern in UNCERTAINTY_NEW:
            rows.append(lesson(pattern.format(k=key), [['@missing', '@user', key]],
                               'tril', 'uncertainty'))
        for pattern in CLARIFY_NEW:
            rows.append(lesson(pattern.format(k=key), [['@clarify', '@user', key]],
                               'tril', 'clarification'))

    for topic, texts in NEW_SAID.items():
        for text in texts:
            rows.append(lesson(text, [['@contact', '@' + topic]], family=topic))
    for topic, texts in NEW_ASK_PHRASES.items():
        for text in texts:
            rows.append(lesson(text, [['@ask', '@self', '@' + topic]], family=topic))
    for name in NEW_NAMES:
        rows.append(lesson(f'My name is {name}.', [['@read', '@self', '@identity', name]],
                           'tril', 'identity_response'))

    social = []
    for topic in CONTACT_TOPICS:
        for text in (*SAID['train'][topic], *EXTRA_SAID[topic], *NEW_SAID[topic]):
            social.append((topic, text))
    asks = []
    for topic in ASK_TOPICS:
        for text in (*SAID['train'][topic], *NEW_ASK_PHRASES[topic]):
            asks.append((topic, text))
    rng = random.Random(SEED + 1)
    rng.shuffle(social)
    rng.shuffle(asks)
    composed = 0
    for social_topic, social_text in social:
        for ask_topic, ask_text in asks:
            if composed >= 250:
                break
            ask = ask_text.strip().rstrip('?') + '?'
            rows.append(lesson(f'{social_text}, {ask}',
                               [['@contact', '@' + social_topic],
                                ['@ask', '@self', '@' + ask_topic]],
                               family='composed'))
            composed += 1
        if composed >= 250:
            break

    rng = random.Random(SEED + 2)
    for _ in range(80):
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
