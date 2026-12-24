"""NEXUS-094 authored communicative study, development and sealed examination."""

from collections import Counter

from corpus091r3 import load, sha, write
from data092r1 import OLD_PREP, case as former_case, legacy_corpus
from language094 import CAP, flatten, literal, read_frames, tokens


KEYS = {
    'train': ('marker', 'badge', 'code', 'label', 'color', 'material', 'room', 'route'),
    'dev': ('tag', 'symbol', 'shade', 'shape', 'token', 'key'),
    'exam': ('password', 'nickname', 'mascot', 'alloy', 'ink', 'schedule',
             'signal', 'pattern', 'handle', 'logo', 'emblem', 'alias'),
}
VALUES = {
    'train': ('cedar', 'cobalt', 'silver', 'blue', 'satin', 'north', 'linen', 'oak',
              'copper', 'elm', 'bronze', 'amber'),
    'dev': ('jade', 'green', 'indigo', 'south', 'ash', 'violet', 'steel', 'black'),
    'exam': ('opal', 'bamboo', 'purple', 'quartz', 'glass', 'wool', 'maple', 'slate',
             'graphite', 'coral', 'flint', 'ivory', 'saffron', 'alder', 'hemlock',
             'crimson', 'umber', 'russet', 'onyx', 'seagreen', 'moss', 'walnut',
             'gold', 'spruce'),
}

STATUSES = ('@shown', '@partial', '@failed', '@unsupported', '@unknown')
SURFACE = {
    '@shown': 'is demonstrated',
    '@partial': 'is partially demonstrated',
    '@failed': 'failed its evaluation',
    '@unsupported': 'has no documented support',
    '@unknown': 'has no evaluation',
}

# A broad vocabulary teaches the copy mechanism to transport a literal argument
# rather than memorizing a short list of competency names.  The four native
# inventory records keep their truthful status; the other rows are authored
# language examples, not claims about the runtime.
CLAIM_KEYS = (
    'inventory', 'relations', 'mathematics', 'composition',
    'binding', 'planning', 'recall', 'revision', 'analysis', 'sorting',
    'counting', 'comparison', 'perception', 'reasoning', 'memory', 'language',
    'vision', 'control', 'synthesis', 'evaluation', 'selection', 'attention',
    'prediction', 'abstraction',
)
REAL_STATUS = {'inventory': '@shown', 'relations': '@shown',
               'mathematics': '@shown', 'composition': '@partial'}

SAID = {
    'train': {
        'open': ('hello', 'hi', 'hey', 'hello there', 'good morning', 'good afternoon',
                 'good evening', 'greetings', 'nice to meet you', 'good to see you',
                 'how are you', 'welcome'),
        'ack': ('thanks', 'thank you', 'thanks a lot', 'i appreciate it', 'got it',
                'understood', 'that helps', 'many thanks', 'cheers', 'noted', 'okay', 'great'),
        'close': ('bye', 'goodbye', 'see you', 'see you later', 'farewell', 'good night',
                  'talk to you later', 'until next time', 'that is all', 'i am leaving',
                  'take care', 'so long'),
        'identity': ('what is your name', 'tell me your name', 'who are you',
                     'what should i call you', 'how may i address you', 'what are you called'),
        'skills': ('what are your skills', 'what can you do', 'which abilities do you have',
                   'tell me your competences', 'what tasks have you mastered',
                   'which competences are documented', 'what are you able to do'),
        'limits': ('what are your limits', 'what can you not do', 'which tasks are beyond you',
                   'what are your weaknesses', 'which abilities are unproven', 'where do you fail'),
        'turn': ('what did i tell you', 'recall what i said', 'what was my earlier fact',
                 'bring back the earlier detail', 'what did i mention before',
                 'repeat my earlier fact'),
    },
    'dev': {
        'open': ('good day to you', 'hello friend', 'hi again', 'hey there',
                 'pleasant morning', 'greetings once more'),
        'ack': ('much appreciated', 'thanks for the help', 'i understand', 'that is helpful',
                'noted with thanks', 'i am grateful'),
        'close': ('farewell for now', 'see you next time', 'i will go now', 'goodbye friend',
                  'until we meet again', 'that will be all'),
        'identity': ('introduce yourself', 'what name do you use', 'how should i call you',
                     'tell me who you are', 'state your name', 'which name is yours'),
        'skills': ('what abilities have you shown', 'describe your competences',
                   'which tasks can you handle', 'what have you learned to do',
                   'list your demonstrated skills', 'what are you capable of'),
        'limits': ('where are you limited', 'which tasks are unproven', 'what can you not handle',
                   'describe your gaps', 'which abilities remain uncertain',
                   'what should i not ask you to do'),
        'turn': ('what fact did i give you', 'recall my earlier detail', 'what did i say before',
                 'bring back what i told you', 'which fact did i mention',
                 'repeat the detail i shared'),
    },
    'exam': {
        'open': ('howdy', 'what is up', 'good day', 'salutations', 'hello there assistant',
                 'a fine day to you'),
        'ack': ('thank you so much', 'i am grateful for that', 'that helps a lot',
                'understood and appreciated', 'cheers for the explanation',
                'noted with appreciation'),
        'close': ('goodbye for now', 'see you soon', 'i must leave now', 'farewell until later',
                  'let us stop here', 'talk to you another time'),
        'identity': ('who might you be', 'by what name are you known', 'how do i address you',
                     'please identify yourself', 'what name have you been given',
                     'under which name do you answer'),
        'skills': ('which skills can you prove', 'what can you perform reliably',
                   'describe your proven abilities', 'which competences have evidence',
                   'what are your established capabilities',
                   'which tasks are supported by evidence'),
        'limits': ('which abilities are not proven', 'what are your unproven tasks',
                   'where are your weak points', 'what can you not do yet',
                   'which tasks lack evidence', 'what should i avoid trusting you with'),
        'turn': ('what did i tell you earlier', 'which fact did i share before',
                 'bring back the fact i supplied', 'recall the detail i gave you',
                 'what was the information i provided', 'can you repeat my earlier detail'),
    },
}

CONTRAST = {
    'train': (
        ('i raised my hand to greet you', [['@contact', '@open']]),
        ('i thanked you for what you did', [['@contact', '@ack']]),
        ('i have to go now', [['@contact', '@close']]),
        ('i would like to learn your name', [['@ask', '@self', '@identity']]),
        ('i would like to learn your abilities', [['@ask', '@self', '@skills']]),
        ('i would like to learn your limitations', [['@ask', '@self', '@limits']]),
    ),
    'dev': (
        ('i waved at you in greeting', [['@contact', '@open']]),
        ('i thanked you for your help', [['@contact', '@ack']]),
        ('i am saying farewell now', [['@contact', '@close']]),
        ('i want to know your name', [['@ask', '@self', '@identity']]),
        ('i want to know what you can do', [['@ask', '@self', '@skills']]),
        ('i want to know what you cannot do', [['@ask', '@self', '@limits']]),
    ),
    'exam': (
        ('i waved hello at you', [['@contact', '@open']]),
        ('i thanked you for your assistance', [['@contact', '@ack']]),
        ('i am leaving you now', [['@contact', '@close']]),
        ('i need to know what you are called', [['@ask', '@self', '@identity']]),
        ('i need to know what you can perform', [['@ask', '@self', '@skills']]),
        ('i need to know what you cannot do', [['@ask', '@self', '@limits']]),
    ),
}
COMPOSED = {
    'train': (
        ('hello, what are your limits?', [['@contact', '@open'], ['@ask', '@self', '@limits']]),
        ('hi, what is your name?', [['@contact', '@open'], ['@ask', '@self', '@identity']]),
        ('thanks, recall what i said.', [['@contact', '@ack'], ['@ask', '@self', '@turn']]),
        ('goodbye, and thanks.', [['@contact', '@close'], ['@contact', '@ack']]),
        ('good morning, which competences are documented?',
         [['@contact', '@open'], ['@ask', '@self', '@skills']]),
        ('cheers, what are your weaknesses?', [['@contact', '@ack'], ['@ask', '@self', '@limits']]),
        ('hey, who are you?', [['@contact', '@open'], ['@ask', '@self', '@identity']]),
        ('that is helpful, repeat my earlier fact.',
         [['@contact', '@ack'], ['@ask', '@self', '@turn']]),
    ),
    'dev': (
        ('hello friend, what abilities have you shown?',
         [['@contact', '@open'], ['@ask', '@self', '@skills']]),
        ('thanks for the help, now tell me your limits.',
         [['@contact', '@ack'], ['@ask', '@self', '@limits']]),
        ('hi again, what name do you use?',
         [['@contact', '@open'], ['@ask', '@self', '@identity']]),
        ('goodbye friend, and thanks.', [['@contact', '@close'], ['@contact', '@ack']]),
        ('greetings once more, what are you capable of?',
         [['@contact', '@open'], ['@ask', '@self', '@skills']]),
        ('that is helpful, now describe your gaps.',
         [['@contact', '@ack'], ['@ask', '@self', '@limits']]),
    ),
    'exam': (
        ('howdy, which skills can you prove?',
         [['@contact', '@open'], ['@ask', '@self', '@skills']]),
        ('thanks, now tell me your limits.',
         [['@contact', '@ack'], ['@ask', '@self', '@limits']]),
        ('good day, by what name are you known?',
         [['@contact', '@open'], ['@ask', '@self', '@identity']]),
        ('farewell until later, and thank you.', [['@contact', '@close'], ['@contact', '@ack']]),
        ('hello there assistant, what can you perform reliably?',
         [['@contact', '@open'], ['@ask', '@self', '@skills']]),
        ('i am grateful for that, now describe your gaps.',
         [['@contact', '@ack'], ['@ask', '@self', '@limits']]),
    ),
}
AMBIGUOUS = {
    'dev': ('tell me about it', 'do that thing', 'which one is it', 'handle the numbers',
            'what about it', 'use the earlier one'),
    'exam': ('tell me about that thing', 'do the usual with it', 'which one did i mean',
             'can you handle the numbers from before', 'what about the other one',
             'use what i gave you earlier'),
}

STUDY_COMPOSED = COMPOSED['train']
STUDY_COMPOSED_RESPONSES = (
    ('Hello. Inventory is demonstrated.',
     [['@contact', '@open'], ['@claim', '@shown', 'inventory']]),
    ('Greetings. Relations is demonstrated.',
     [['@contact', '@open'], ['@claim', '@shown', 'relations']]),
    ('Good day to you. Mathematics is demonstrated. Composition is partially demonstrated.',
     [['@contact', '@open'], ['@claim', '@shown', 'mathematics'],
      ['@claim', '@partial', 'composition']]),
    ('Hello. Inventory is demonstrated. Relations is demonstrated.',
     [['@contact', '@open'], ['@claim', '@shown', 'inventory'],
      ['@claim', '@shown', 'relations']]),
    ('Thanks. I have no evidence about my limits.',
     [['@contact', '@ack'], ['@missing', '@self', '@limits']]),
    ('Goodbye. I have no evidence about my turn.',
     [['@contact', '@close'], ['@missing', '@self', '@turn']]),
    ('Hello. Inventory is demonstrated. Relations is demonstrated. Mathematics is demonstrated. Composition is partially demonstrated.',
     [['@contact', '@open'], ['@claim', '@shown', 'inventory'],
      ['@claim', '@shown', 'relations'], ['@claim', '@shown', 'mathematics'],
      ['@claim', '@partial', 'composition']]),
    ('Thanks. Extended-composition failed its evaluation. New-conversation failed its evaluation. Open-conversation has no evaluation. Runtime-teacher has no documented support.',
     [['@contact', '@ack'], ['@claim', '@failed', 'extended-composition'],
      ['@claim', '@failed', 'new-conversation'], ['@claim', '@unknown', 'open-conversation'],
      ['@claim', '@unsupported', 'runtime-teacher']]),
    ('Hello. Binding is demonstrated. Planning is partially demonstrated. Recall failed its evaluation. Revision is demonstrated.',
     [['@contact', '@open'], ['@claim', '@shown', 'binding'],
      ['@claim', '@partial', 'planning'], ['@claim', '@failed', 'recall'],
      ['@claim', '@shown', 'revision']]),
    ('Goodbye. Analysis is partially demonstrated. Sorting is demonstrated. Counting is demonstrated. Comparison has no evaluation.',
     [['@contact', '@close'], ['@claim', '@partial', 'analysis'],
      ['@claim', '@shown', 'sorting'], ['@claim', '@shown', 'counting'],
      ['@claim', '@unknown', 'comparison']]),
)
STUDY_CLAIM_SEQUENCES = (
    (('inventory', '@shown'), ('relations', '@shown')),
    (('mathematics', '@shown'), ('composition', '@partial')),
    (('binding', '@shown'), ('planning', '@partial')),
    (('recall', '@failed'), ('revision', '@shown')),
    (('analysis', '@partial'), ('sorting', '@shown')),
    (('counting', '@shown'), ('comparison', '@unknown')),
    (('perception', '@shown'), ('reasoning', '@partial'), ('memory', '@shown')),
    (('language', '@failed'), ('vision', '@unsupported')),
    (('control', '@shown'), ('synthesis', '@partial')),
    (('evaluation', '@shown'), ('selection', '@shown'), ('attention', '@partial')),
    (('inventory', '@shown'), ('relations', '@shown'),
     ('mathematics', '@shown'), ('composition', '@partial')),
    (('extended-composition', '@failed'), ('new-conversation', '@failed'),
     ('open-conversation', '@unknown'), ('runtime-teacher', '@unsupported')),
    (('binding', '@shown'), ('planning', '@partial'),
     ('recall', '@failed'), ('revision', '@shown')),
    (('prediction', '@shown'), ('abstraction', '@partial'), ('memory', '@shown'),
     ('attention', '@partial'), ('selection', '@shown')),
)


def assertion(part, key, value, i):
    patterns = {
        'train': ('My {k} is {v}.', 'Please remember that my {k} is {v}.',
                  'I use {v} as my {k}.', 'For this session, my {k} is {v}.'),
        'dev': ('I have {v} for my {k}.', 'I want my {k} remembered as {v}.'),
        'exam': ('For the record, {v} is my {k}.', 'Please put {v} down as my {k}.',
                 'Let it be known that my {k} is {v}.', 'I have adopted {v} as my {k}.'),
    }
    forms = patterns[part]
    return forms[i % len(forms)].format(k=key, v=value)


def ask_fact(part, key, i):
    patterns = {
        'train': ('What is my {k}?', 'Could you tell me my {k}?', 'Which value is my {k}?',
                  'What my {k} is?', 'Please recall my {k}.'),
        'dev': ('How did I specify my {k}?', 'Please find my {k} in this session.'),
        'exam': ('What did I choose for my {k}?', 'What have you recorded as my {k}?',
                 'Could you retrieve the value of my {k}?', 'Which value was given for my {k}?'),
    }
    forms = patterns[part]
    return forms[i % len(forms)].format(k=key)


def correction(part, key, value, i):
    patterns = {
        'train': ('Correction, my {k} is {v}.', 'I need to correct my {k} to {v}.',
                  'Update my {k} to {v}.', 'I meant {v} for my {k}.'),
        'dev': ('There was an error in my {k}. It should be {v}.',
                'Amend my {k} to read {v}.'),
        'exam': ('I retract the earlier {k}. The right value is {v}.',
                 'Please replace my previous {k} with {v}.',
                 'The {k} I gave was mistaken, use {v}.',
                 'Revise the recorded {k} to {v}.'),
    }
    forms = patterns[part]
    return forms[i % len(forms)].format(k=key, v=value)


def goal(topic):
    return ['@contact', '@' + topic] if topic in ('open', 'ack', 'close') else ['@ask', '@self', '@' + topic]


def lesson(text, frames, speaker='user', family=''):
    return dict(text=text, frames=frames, speaker=speaker, family=family)


def study():
    rows = []
    for topic, texts in SAID['train'].items():
        for text in texts:
            rows.append(lesson(text, [goal(topic)], family=topic))
    rows.extend(lesson(text, [['@contact', '@' + tag]], 'tril', 'social_response') for tag, text in (
        ('open', 'Hello.'), ('open', 'Hi there.'), ('open', 'Greetings.'),
        ('open', 'Good day to you.'), ('open', 'Welcome.'), ('open', 'Good to see you.'),
        ('ack', 'You are welcome.'), ('ack', 'Understood.'), ('ack', 'Noted.'),
        ('ack', 'Glad to help.'), ('close', 'Goodbye.'), ('close', 'See you soon.'),
        ('close', 'Farewell.'), ('close', 'Take care.'),
    ))
    for name in ('tril-nexus', 'ariel', 'atlas', 'elara', 'nadir', 'vela'):
        rows.append(lesson(f'My name is {name}.', [['@read', '@self', '@identity', name]],
                           'tril', 'identity_response'))
    rows.extend(lesson(text, frames, family='contrast') for text, frames in CONTRAST['train'])

    for ki, key in enumerate(KEYS['train']):
        for vi, value in enumerate(VALUES['train']):
            j = (ki + vi) % 4
            rows.append(lesson(assertion('train', key, value, j),
                               [['@assert', '@user', key, value]], family='assertion'))
            rows.append(lesson(correction('train', key, value, j),
                               [['@correct', '@user', key, value]], family='correction'))
            rows.append(lesson(f'You reported {value} as your {key}.',
                               [['@read', '@user', key, value]], 'tril', 'response'))
            rows.append(lesson(f'For your {key}, you gave {value}.',
                               [['@read', '@user', key, value]], 'tril', 'response'))
        for j in range(2):
            rows.append(lesson(ask_fact('train', key, j),
                               [['@ask', '@user', key]], family='fact'))
        rows.append(lesson(f'I have no evidence for your {key}.',
                           [['@missing', '@user', key]], 'tril', 'uncertainty'))
        rows.append(lesson(f'Could you clarify your {key}?',
                           [['@clarify', '@user', key]], 'tril', 'clarification'))

    for i, key in enumerate(CLAIM_KEYS):
        first = REAL_STATUS.get(key, STATUSES[i % len(STATUSES)])
        second = first if key in REAL_STATUS else STATUSES[(i + 2) % len(STATUSES)]
        rows.append(lesson(f'{key} {SURFACE[first]}.', [['@claim', first, key]],
                           'tril', 'competency_response'))
        rows.append(lesson(f'For {key}, the evidence {SURFACE[second]}.',
                           [['@claim', second, key]], 'tril', 'competency_response'))
    for sequence in STUDY_CLAIM_SEQUENCES:
        text = ' '.join(f'{key} {SURFACE[status]}.' for key, status in sequence)
        frames = [['@claim', status, key] for key, status in sequence]
        rows.append(lesson(text, frames, 'tril', 'claim_sequence'))

    rows.extend(lesson(f'I have no evidence about my {topic}.',
                       [['@missing', '@self', '@' + topic]], 'tril', 'uncertainty')
                for topic in ('skills', 'limits', 'identity', 'turn'))
    rows.append(lesson('Bring up my code for me.', [['@action', '@user', 'code']], family='action'))
    rows.append(lesson('Please retrieve my label.', [['@action', '@user', 'label']], family='action'))
    rows.extend(lesson(text, frames, family='composed') for text, frames in STUDY_COMPOSED)
    rows.extend(lesson(text, frames, 'tril', 'claim_sequence')
                for text, frames in STUDY_COMPOSED_RESPONSES)
    merged = {}
    for row in rows:
        key = (row['speaker'], row['text'])
        if key in merged and merged[key]['frames'] != row['frames']:
            raise ValueError(f'Conflicting authored study target for {key!r}')
        merged[key] = row
    return list(merged.values())


def probes(split, count):
    rows = []
    variants = SAID[split]
    keys, values = KEYS[split], VALUES[split]
    for i in range(count):
        key = keys[i % len(keys)]
        value = values[i % len(values)]
        new = values[(i + 5) % len(values)]
        for family, topic in (('social_open', 'open'), ('social_ack', 'ack'), ('social_close', 'close')):
            text = variants[topic][i % len(variants[topic])]
            rows.append(dict(lesson(text, [['@contact', '@' + topic]], family=family),
                             id=f'094-{split}-{family}-{i:02}'))
        for family, topic in (('identity', 'identity'), ('competency', 'skills'), ('limitations', 'limits')):
            text = variants[topic][i % len(variants[topic])]
            rows.append(dict(lesson(text, [['@ask', '@self', '@' + topic]], family=family),
                             id=f'094-{split}-{family}-{i:02}'))
        initial = assertion(split, key, value, i)
        changed = correction(split, key, new, i)
        question = ask_fact(split, key, i)
        rows.append(dict(lesson(question, [['@ask', '@user', key]], family='memory'),
                         id=f'094-{split}-memory-{i:02}', initial=initial, key=key, value=value))
        rows.append(dict(lesson(changed, [['@correct', '@user', key, new]], family='correction'),
                         id=f'094-{split}-correction-{i:02}', initial=initial, key=key,
                         value=value, changed=new))
        if i % 2 == 0:
            rows.append(dict(lesson(initial, [['@assert', '@user', key, value]], family='information'),
                             id=f'094-{split}-information-{i:02}', key=key, value=value))
        else:
            rows.append(dict(lesson(ask_fact(split, key, i + 1), [['@ask', '@user', key]],
                                    family='information'),
                             id=f'094-{split}-information-{i:02}', initial=initial,
                             key=key, value=value))
        text, frames = CONTRAST[split][i % len(CONTRAST[split])]
        rows.append(dict(lesson(text, frames, family='contrast'),
                         id=f'094-{split}-contrast-{i:02}'))
        text, frames = COMPOSED[split][i % len(COMPOSED[split])]
        rows.append(dict(lesson(text, frames, family='composed'),
                         id=f'094-{split}-composed-{i:02}'))
        text = AMBIGUOUS[split][i % len(AMBIGUOUS[split])]
        rows.append(dict(lesson(text, None, family='ambiguous'),
                         id=f'094-{split}-ambiguous-{i:02}', expect_abstention=True))
    return rows


def reverse_development():
    rows = []
    for key, status in zip(('tag', 'symbol', 'shade', 'shape', 'token', 'key'), STATUSES):
        rows.append(lesson(f'{key} {SURFACE[status]}.', [['@claim', status, key]],
                           'tril', 'reverse_claim'))
    rows.append(lesson('Tag is demonstrated. Symbol is partially demonstrated.',
                       [['@claim', '@shown', 'tag'], ['@claim', '@partial', 'symbol']],
                       'tril', 'reverse_sequence'))
    rows.append(lesson('Shade failed its evaluation. Shape has no documented support. Token has no evaluation.',
                       [['@claim', '@failed', 'shade'], ['@claim', '@unsupported', 'shape'],
                        ['@claim', '@unknown', 'token']], 'tril', 'reverse_sequence'))
    for key, status in zip(('devtelemetry', 'devscheduling', 'devdiagnosis'),
                           ('@shown', '@partial', '@failed')):
        rows.append(lesson(f'{key} {SURFACE[status]}.', [['@claim', status, key]],
                           'tril', 'reverse_unseen_argument'))
    rows.extend(lesson(text, [frame], 'tril', 'grounded_development') for text, frame in (
        ('I am called vela.', ['@read', '@self', '@identity', 'vela']),
        ('There is evidence for revision.', ['@claim', '@shown', 'revision']),
        ('On recall, the evaluation failed.', ['@claim', '@failed', 'recall']),
        ('Your shade is unknown to me.', ['@missing', '@user', 'shade']),
        ('Good evening to you.', ['@contact', '@open']),
    ))
    return rows


def transportable(row):
    frames = row.get('frames')
    if frames is None:
        return True
    target = flatten(frames)
    text = tokens(row['text'])
    return (len(text) < CAP - 2 and len(target) < CAP and read_frames(target) == frames
            and all(not literal(x) or x in text for x in target))


def surfaces(rows):
    found = set()
    for row in rows:
        found.add(tuple(tokens(row['text'])))
        if row.get('initial'):
            found.add(tuple(tokens(row['initial'])))
    return found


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
        provenance='Offline authored social, factual and dynamic-claim controls; typed inventory targets reused from historical custody',
        independent_human='UNAVAILABLE'))
