"""NEXUS-094R1 enriched authored study with unchanged development and sealed exam."""

from collections import Counter

from corpus091r3 import load, sha, write
from data092r1 import OLD_PREP, case as former_case, legacy_corpus
from language094 import tokens
from lessons094 import (AMBIGUOUS, CLAIM_KEYS, COMPOSED, CONTRAST, KEYS, REAL_STATUS,
                        SAID, STATUSES, SURFACE, VALUES, assertion, ask_fact,
                        correction, goal, lesson, probes, reverse_development,
                        surfaces, study as base_study, transportable)


# Extra authored training paraphrases.  They are disjoint from the development
# and sealed examination surfaces; prepare() enforces that custody check.
EXTRA_SAID = {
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

EXTRA_CONTRAST = (
    ('i lifted my hand in greeting', [['@contact', '@open']]),
    ('i said thanks for your help', [['@contact', '@ack']]),
    ('i am heading out the door', [['@contact', '@close']]),
    ('i am curious about your name', [['@ask', '@self', '@identity']]),
    ('i am curious what you can do', [['@ask', '@self', '@skills']]),
    ('i am curious what you cannot do', [['@ask', '@self', '@limits']]),
)

EXTRA_COMPOSED = (
    ('hello my friend, what are your limits?',
     [['@contact', '@open'], ['@ask', '@self', '@limits']]),
    ('thank you for your help, what is your name?',
     [['@contact', '@ack'], ['@ask', '@self', '@identity']]),
    ('good morning to you, what are your skills?',
     [['@contact', '@open'], ['@ask', '@self', '@skills']]),
    ('i must go now, and thank you.',
     [['@contact', '@close'], ['@contact', '@ack']]),
    ('good to know, what can you not do?',
     [['@contact', '@ack'], ['@ask', '@self', '@limits']]),
    ('hi my friend, who are you?',
     [['@contact', '@open'], ['@ask', '@self', '@identity']]),
    ('that is very helpful, recall what i said.',
     [['@contact', '@ack'], ['@ask', '@self', '@turn']]),
    ('see you around, and thanks.',
     [['@contact', '@close'], ['@contact', '@ack']]),
)

EXTRA_ASSERTION = (
    'I would like my {k} to be {v}.',
    'Set my {k} to {v}.',
)
EXTRA_CORRECTION = (
    'There is a mistake in my {k}; it should be {v}.',
    'Change my {k} to {v}.',
)
EXTRA_ASK = (
    'Can you remind me of my {k}?',
    'What value did I give for my {k}?',
)

SURFACE_ALT = {
    '@shown': 'is clearly shown',
    '@partial': 'is only partly shown',
    '@failed': 'did not pass its evaluation',
    '@unsupported': 'has no supporting evidence',
    '@unknown': 'remains unevaluated',
}

EXTRA_CLAIM_SEQUENCES = (
    (('inventory', '@shown'), ('mathematics', '@shown'), ('composition', '@partial')),
    (('relations', '@shown'), ('binding', '@partial'), ('planning', '@shown'),
     ('recall', '@unknown')),
    (('analysis', '@shown'), ('sorting', '@partial'), ('counting', '@failed')),
    (('perception', '@unknown'), ('reasoning', '@shown')),
    (('language', '@shown'), ('vision', '@partial'), ('control', '@failed'),
     ('synthesis', '@unknown'), ('evaluation', '@unsupported')),
    (('selection', '@partial'), ('attention', '@shown'), ('prediction', '@failed')),
    (('abstraction', '@shown'), ('memory', '@partial')),
    (('revision', '@shown'), ('binding', '@shown'), ('mathematics', '@partial'),
     ('composition', '@shown')),
    (('inventory', '@shown'), ('relations', '@partial'), ('analysis', '@failed')),
    (('counting', '@partial'), ('comparison', '@shown'), ('evaluation', '@unknown'),
     ('selection', '@shown')),
)

EXTRA_CLAIM_RESPONSES = (
    ('open', (('@shown', 'perception'), ('@partial', 'reasoning'))),
    ('ack', (('@shown', 'binding'), ('@partial', 'planning'))),
    ('close', (('@failed', 'recall'), ('@unknown', 'comparison'))),
    ('open', (('@partial', 'analysis'), ('@shown', 'sorting'), ('@failed', 'counting'))),
    ('ack', (('@unsupported', 'vision'), ('@shown', 'control'))),
    ('close', (('@shown', 'language'), ('@partial', 'memory'), ('@unknown', 'attention'))),
    ('open', (('@shown', 'inventory'), ('@shown', 'relations'),
              ('@shown', 'mathematics'), ('@partial', 'composition'))),
    ('ack', (('@failed', 'prediction'), ('@unsupported', 'abstraction'))),
)

CONTACT_PREFIX = {'open': 'Hello.', 'ack': 'Thanks.', 'close': 'Goodbye.'}


def extra_study():
    rows = []
    for topic, texts in EXTRA_SAID.items():
        for text in texts:
            rows.append(lesson(text, [goal(topic)], family=topic))
    rows.extend(lesson(text, frames, family='contrast') for text, frames in EXTRA_CONTRAST)
    rows.extend(lesson(text, frames, family='composed') for text, frames in EXTRA_COMPOSED)

    for ki, key in enumerate(KEYS['train']):
        for vi, value in enumerate(VALUES['train']):
            for pattern in EXTRA_ASSERTION:
                rows.append(lesson(pattern.format(k=key, v=value),
                                   [['@assert', '@user', key, value]], family='assertion'))
            for pattern in EXTRA_CORRECTION:
                rows.append(lesson(pattern.format(k=key, v=value),
                                   [['@correct', '@user', key, value]], family='correction'))
        for pattern in EXTRA_ASK:
            rows.append(lesson(pattern.format(k=key), [['@ask', '@user', key]], family='fact'))

    for i, key in enumerate(CLAIM_KEYS):
        status = REAL_STATUS.get(key, STATUSES[(i + 1) % len(STATUSES)])
        rows.append(lesson(f'{key} {SURFACE_ALT[status]}.', [['@claim', status, key]],
                           'tril', 'competency_response'))

    for sequence in EXTRA_CLAIM_SEQUENCES:
        text = ' '.join(f'{key} {SURFACE[status]}.' for key, status in sequence)
        frames = [['@claim', status, key] for key, status in sequence]
        rows.append(lesson(text, frames, 'tril', 'claim_sequence'))

    for contact, claims in EXTRA_CLAIM_RESPONSES:
        body = ' '.join(f'{key} {SURFACE_ALT[status]}.' for status, key in claims)
        text = f'{CONTACT_PREFIX[contact]} {body}'
        frames = [['@contact', '@' + contact], *[['@claim', status, key]
                                                for status, key in claims]]
        rows.append(lesson(text, frames, 'tril', 'claim_sequence'))
    return rows


def study():
    rows = [*base_study(), *extra_study()]
    merged = {}
    for row in rows:
        key = (row['speaker'], row['text'])
        if key in merged and merged[key]['frames'] != row['frames']:
            raise ValueError(f'Conflicting authored study target for {key!r}')
        merged[key] = row
    return list(merged.values())


def prepare(folder):
    folder.mkdir()
    training = study()
    dev = probes('dev', 6)
    exam = probes('exam', 6)
    reverse_dev = reverse_development()
    for row in [*training, *dev, *exam, *reverse_dev]:
        if not transportable(row):
            raise ValueError(f'Untransportable authored target: {row}')
    train_surfaces = surfaces(training)
    dev_surfaces = surfaces(dev)
    exam_surfaces = surfaces(exam)
    reverse_surfaces = surfaces(reverse_dev)
    if (train_surfaces & (dev_surfaces | exam_surfaces | reverse_surfaces)
            or dev_surfaces & (exam_surfaces | reverse_surfaces)
            or exam_surfaces & reverse_surfaces):
        overlap = (train_surfaces & (dev_surfaces | exam_surfaces | reverse_surfaces)
                   or dev_surfaces & (exam_surfaces | reverse_surfaces)
                   or exam_surfaces & reverse_surfaces)
        raise ValueError(f'Communicative split overlaps a supervised surface: {sorted(overlap)[:2]}')

    old = [*load(OLD_PREP / 'development.json'), *load(OLD_PREP / 'exam.json')]
    corpus = legacy_corpus()
    excluded = {tuple(tokens(r['text'])) for r in [*old, *corpus['original'], *corpus['mechanical']]}
    r1 = OLD_PREP.parents[3] / 'NEXUS-092R1/runs/pilot-v1/prepared/exam.json'
    excluded.update(tuple(tokens(r['text'])) for r in load(r1))
    excluded |= train_surfaces | dev_surfaces | exam_surfaces | reverse_surfaces
    owners = ('Pentora', 'Rivander', 'Sellect', 'Tovinor', 'Undarin', 'Velloren')
    items = ('chisels', 'gaskets', 'wicks', 'washers')
    for i in range(6):
        row = former_case('dev', 4702 + 6 * i + (0, 1, 2)[i % 3], owners, items, set())
        key = tuple(tokens(row['text']))
        if not transportable(row):
            raise ValueError(f'Untransportable inventory exam target: {row["id"]}')
        if key in excluded:
            raise ValueError('Inventory exam surface overlaps historical training or examination')
        excluded.add(key)
        exam.append(dict(row, id=f'094-exam-inventory-{i:02}', family='inventory'))

    dynamic_texts = (
        ('which dynamic abilities are recorded', 'skills'),
        ('what runtime competences are shown', 'skills'),
        ('which added tasks have support', 'skills'),
        ('what new capabilities are documented', 'skills'),
        ('which recorded limits are known', 'limits'),
        ('what added limitations are recorded', 'limits'),
    )
    for i, (text, topic) in enumerate(dynamic_texts):
        key = ('telemetry', 'scheduling', 'diagnosis', 'negotiation', 'forecasting', 'orchestration')[i]
        group = '@' + topic
        status = STATUSES[i % len(STATUSES)]
        record = dict(id=key, description=f'Dynamic {key} capability', group=group, status=status,
                      metric=[1, 1], evidence={'kind': 'dynamic_exam_control'},
                      mechanism='Runtime record mutation', limitations='Synthetic dynamic control',
                      checkpoint=None, conditions='Sealed NEXUS-094 dynamic claim probe')
        row = dict(lesson(text, [['@ask', '@self', group]], family='dynamic_claim'),
                   id=f'094-exam-dynamic_claim-{i:02}', record=record, key=key)
        key_surface = tuple(tokens(row['text']))
        if not transportable(row):
            raise ValueError(f'Untransportable dynamic target: {row}')
        if key_surface in excluded:
            raise ValueError('Dynamic claim exam surface overlaps another partition')
        excluded.add(key_surface)
        exam.append(row)
    if len({tuple(tokens(row['text'])) for row in exam}) != len(exam):
        raise ValueError('Duplicate surface inside the sealed examination')

    paths = {}
    for name, rows in [('study', training), ('development', dev),
                       ('reverse-development', reverse_dev), ('exam', exam)]:
        dest = folder / f'{name}.json'
        write(dest, rows)
        paths[name] = dict(sha256=sha(dest), cases=len(rows),
                           families=dict(Counter(r['family'] for r in rows)))
    write(folder / 'seal.json', dict(
        partitions=paths,
        provenance=('Offline authored social, factual and dynamic-claim controls; '
                    'development and sealed examination identical to NEXUS-094; '
                    'typed inventory targets reused from historical custody'),
        independent_human='UNAVAILABLE'))
