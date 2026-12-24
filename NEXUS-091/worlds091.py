"""Typed experimental worlds. English realizations are supplied offline."""

import random


DOMAINS = ('entity_property', 'relation', 'action', 'quantity', 'question', 'negation',
           'ambiguity', 'context_reference')

# Disjoint symbol families prevent qualification material from entering the pilot.
VOCABULARY = {
    'qualification': ('Avel', 'Brena', 'Cador', 'Delia', 'Erven', 'Fenna', 'gallets', 'lorims', 'suvets', 'dorans'),
    'pilot': ('Havin', 'Ivara', 'Jorin', 'Kessa', 'Laero', 'Morin', 'pavels', 'meraks', 'zunets', 'velors'),
    'development': ('Nerin', 'Ovara', 'Pelor', 'Quessa', 'Ravin', 'Serin', 'tivaks', 'cerols', 'minats', 'widors'),
}


def inventory(op, owner, item, n=None, **fields):
    row = dict(op=op, owner=owner, item=item, **fields)
    if n is not None:
        row['quantity'] = n
    return row


def world(partition, index):
    domain = DOMAINS[index % len(DOMAINS)]
    variant = index // len(DOMAINS)
    rng = random.Random({'qualification': 90123, 'pilot': 91241, 'development': 92557}[partition] + index)
    vocabulary = VOCABULARY[partition]
    a, b = rng.sample(vocabulary[:6], 2)
    item, other = rng.sample(vocabulary[6:], 2)
    n = rng.randrange(3, 64)
    m = rng.randrange(1, n)
    stock = inventory('init', a, item, n)
    public = []
    if domain == 'entity_property':
        if variant % 2:
            target = dict(operations=[dict(op='attribute_query', owner=a, item=item, property='color')])
            contrast = dict(operations=[dict(op='attribute_query', owner=b, item=item, property='color')])
        else:
            target = dict(frames=[['@identity', a, item, True]])
            contrast = dict(frames=[['@identity', b, item, True]])
    elif domain == 'relation':
        target = dict(operations=[dict(op='edge', source=a, destination=b)])
        contrast = dict(operations=[dict(op='edge', source=b, destination=a)])
    elif domain == 'action':
        event = ('add', 'sub', 'move')[variant % 3]
        changed = ('sub', 'add', 'add')[variant % 3]
        public = [stock, inventory('init', b, item, n + 2)]
        target = dict(operations=[inventory(event, a, item, m, **({'recipient': b} if event == 'move' else {}))])
        contrast = dict(operations=[inventory(changed, a, item, m)])
    elif domain == 'quantity':
        attr = ('green', 'red', 'yellow', 'blue')[variant % 4]
        target = dict(operations=[inventory('init', a, item, n, attribute=attr)])
        contrast = dict(operations=[inventory('init', a, item, n + 1, attribute=attr)])
        if partition == 'pilot' and variant % 5 == 4:
            second = inventory('init', b, other, m)
            target['operations'].append(second)
            contrast['operations'].append(second)
        if partition == 'development':
            second = inventory('init', a, item, m, attribute='orange')
            target['operations'].append(second)
            contrast['operations'].append(second)
    elif domain == 'question':
        public = [stock, inventory('sub', a, item, m)]
        if partition == 'development':
            public.insert(1, inventory('add', a, item, n - m))
        before = ('current', 'initial')[variant % 2]
        after = 'initial' if before == 'current' else 'current'
        target = dict(operations=[inventory(before, a, item)])
        contrast = dict(operations=[inventory(after, a, item)])
    elif domain == 'negation':
        target = dict(operations=[inventory('negated_init', a, item, n)])
        contrast = dict(operations=[stock])
    elif domain == 'ambiguity':
        public = [stock, inventory('init', b, item, n + 1)]
        target = dict(frames=[['@unknown']])
        contrast = dict(operations=[inventory('current', a, item)])
        # Give the teacher what is ambiguous without giving it any answer.
        contrast2 = dict(operations=[inventory('current', b, item)])
    else:
        public = [stock, inventory('init', b, other, n + 7)]
        target = dict(operations=[inventory('current', a, item)])
        contrast = dict(operations=[inventory('current', b, other)])
    contrasts = [contrast]
    if domain == 'ambiguity':
        contrasts.append(contrast2)
    else:
        contrasts.append(dict(frames=[['@unknown']]))
    return dict(id=f'{partition}-{index + 1:04}', domain=domain, background=public,
                focus=dict(owner=a, other_owner=b, item=item), target=target, contrasts=contrasts,
                context_turns=domain in ('context_reference', 'ambiguity'))


def worlds(partition, count):
    return [world(partition, i) for i in range(count)]
