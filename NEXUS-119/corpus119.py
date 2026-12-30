"""NEXUS-119 synthetic new lesson for continual language acquisition.

New training/development entities, item types, colors and quantities are
disjoint from the frozen NEXUS-118 probes. Old NEXUS-115 study data are used
only as replay in the replay arm. No probe text is included in training.
"""

from itertools import product
import random

import corpus113


TEMPLATES = corpus113.TEMPLATES113
PER_TEMPLATE = 6

POSS_THIRD = ('keeps', 'has', 'owns', 'possesses')
POSS_BASE = ('keep', 'have', 'own', 'possess')
CONT_THIRD = ('stores', 'houses', 'contains', 'holds')
CONT_BASE = ('store', 'house', 'contain', 'hold')

TRAIN_ENTITIES = {
    'possession_owners': ('nora', 'oscar', 'pia', 'quinn'),
    'containment_owners': ('pouch', 'vault', 'tub', 'tote'),
    'items': ('mangoes', 'melons', 'radishes', 'carrots'),
    'quantities': ('17', '18', '19', '20'),
    'possession_types': ('baker', 'tailor'),
    'containment_types': ('pouch', 'vault', 'tub', 'tote'),
    'colors': ('violet', 'silver'),
}
DEV_ENTITIES = {
    'possession_owners': ('rosa', 'sven', 'tessa', 'umar'),
    'containment_owners': ('hamper', 'cask', 'caddy'),
    'items': ('ribbons', 'buttons', 'spools', 'tiles'),
    'quantities': ('21', '22', '23', '24'),
    'possession_types': ('sailor', 'pilot', 'barber'),
    'containment_types': ('hamper', 'cask', 'caddy'),
    'colors': ('amber',),
}


def _verb_pool(template_index):
    relation, intent, structure, polarity, pattern, colored = TEMPLATES[template_index]
    if template_index in (2, 3, 10, 11):
        return ('',)
    if relation == '@possession':
        if structure in ('@subject_verb_object', '@which_entity') and polarity == '@positive' and template_index != 4:
            return POSS_THIRD
        if template_index in (0, 6, 18):
            return POSS_THIRD
        return POSS_BASE
    if template_index in (8, 14, 16) and polarity == '@positive':
        return CONT_THIRD
    return CONT_BASE


def _rows(entities, seed):
    rows = []
    used = set()
    for template_index, spec in enumerate(TEMPLATES):
        relation, intent, structure, polarity, pattern, colored = spec
        owners = (entities['possession_owners'] if relation == '@possession'
                  else entities['containment_owners'])
        if structure == '@which_entity':
            owners = (None,)
            types = (entities['possession_types'] if relation == '@possession'
                     else entities['containment_types'])
        else:
            types = (None,)
        items = entities['items']
        quantities = entities['quantities']
        colors = entities['colors'] if colored else (None,)
        verbs = _verb_pool(template_index)
        candidates = []
        seen_local = set()
        for owner, type_token, color_token, item, qty, verb in product(
                owners, types, colors, items, quantities, verbs):
            row = corpus113._make_row(
                template_index, entities, owner, item, qty,
                type_token, color_token, verb)
            row['predicate_class'] = 'new_lesson'
            if row['text'] in used or row['text'] in seen_local:
                continue
            seen_local.add(row['text'])
            candidates.append(row)
        rng = random.Random(seed + template_index * 97)
        rng.shuffle(candidates)
        if len(candidates) < PER_TEMPLATE:
            raise ValueError('Not enough unique NEXUS-119 lesson rows')
        for row in candidates[:PER_TEMPLATE]:
            used.add(row['text'])
            rows.append(row)
    return rows


def build():
    return dict(
        train=_rows(TRAIN_ENTITIES, 119001),
        development=_rows(DEV_ENTITIES, 119002),
    )
