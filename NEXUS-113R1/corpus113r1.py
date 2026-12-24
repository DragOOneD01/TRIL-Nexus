"""NEXUS-113R1 corpus variants for separate split/verifier checks.

arm 'original': same factor split as NEXUS-113; held-out
    (@ask_owner, @containment, @which_entity, @negative).
arm 'shifted': include all @which_entity factor combinations in study (so
    relation is not confounded with the which+negative frame) and hold out
    (@statement, @containment, @there_in, @negative) instead.

Development/exam use fresh disjoint vocabularies because the NEXUS-113 exam
was already opened.
"""

from itertools import product
import random

import corpus109r1 as base_verbs
import corpus113

INTENTS = corpus113.INTENTS
RELATIONS = corpus113.RELATIONS
STRUCTURES = corpus113.STRUCTURES
POLARITIES = corpus113.POLARITIES
CONSTRAINT_ATTRIBUTES = corpus113.CONSTRAINT_ATTRIBUTES
TEMPLATES113 = corpus113.TEMPLATES113
combo = corpus113.combo

HELD_OUT = {
    'original': ('@ask_owner', '@containment', '@which_entity', '@negative'),
    'shifted': ('@statement', '@containment', '@there_in', '@negative'),
}
STUDY_PAIR_GROUPS = {
    'original': ((0, 1), (2, 3), (4, 5), (6, 7),
                 (8, 9), (10, 11), (12, 13), (18, 19)),
    'shifted': ((0, 1), (2, 3), (4, 5), (6, 7), (8, 9),
                (12, 13), (14, 15), (16, 17), (18, 19)),
}
STUDY_SINGLETONS = {
    'original': (14, 16),
    'shifted': (10,),
}

ENTITIES_R1 = {
    'development': {
        'possession_owners': ('nora', 'owen', 'pia'),
        'containment_owners': ('urn', 'lockbox', 'holdall'),
        'items': ('plums', 'rivets', 'tacks'),
        'quantities': tuple(str(i) for i in range(29, 33)),
        'possession_types': ('baker', 'tailor', 'dean'),
        'containment_types': ('urn', 'lockbox', 'holdall'),
        'colors': ('orange', 'purple'),
    },
    'exam': {
        'possession_owners': ('quinn', 'ruben', 'sara', 'tomas'),
        'containment_owners': ('carrier', 'coffer', 'safe'),
        'items': ('corks', 'nails', 'beans'),
        'quantities': tuple(str(i) for i in range(33, 37)),
        'possession_types': ('pilot', 'chef', 'guard'),
        'containment_types': ('carrier', 'coffer', 'safe'),
        'colors': ('silver', 'gold'),
    },
}
STUDY_ENTITIES = corpus113.ENTITIES113['study']
PAIRS_PER_GROUP = 16
PER_TEMPLATE = 8


def _pools(entities, template_index):
    relation, intent, structure, polarity, pattern, colored = TEMPLATES113[template_index]
    if structure == '@which_entity':
        types = (entities['possession_types'] if relation == '@possession'
                 else entities['containment_types'])
    else:
        types = (None,)
    colors = entities['colors'] if colored else (None,)
    owners = (entities['possession_owners'] if relation == '@possession'
              else entities['containment_owners'])
    return owners, types, colors, entities['items'], entities['quantities']


def _all_rows_for_template(entities, template_index, seed):
    relation, intent, structure, polarity, pattern, colored = TEMPLATES113[template_index]
    owners, types, colors, items, quantities = _pools(entities, template_index)
    verbs = base_verbs._verbs(relation, intent, polarity)
    rng = random.Random(seed + template_index)
    rows, seen = [], set()
    for owner, type_token, color_token, item, quantity, verb in product(
            owners, types, colors, items, quantities, verbs):
        row = corpus113._make_row(template_index, entities, owner, item,
                                  quantity, type_token, color_token, verb)
        key = corpus113.schema_key(row) + (row['text'],)
        if key in seen:
            continue
        seen.add(key)
        rows.append(row)
    rng.shuffle(rows)
    return rows


def _fresh_rows(entities, count_per_template, seed):
    rows = []
    for template_index in range(len(TEMPLATES113)):
        candidates = _all_rows_for_template(entities, template_index, seed)
        if len(candidates) < count_per_template:
            raise ValueError(f'Not enough fresh rows for template {template_index}')
        rows.extend(candidates[:count_per_template])
    return rows


def _matched_pairs(entities, positive_template, negative_template, count, seed):
    pos_spec = TEMPLATES113[positive_template]
    neg_spec = TEMPLATES113[negative_template]
    if pos_spec[:3] != neg_spec[:3]:
        raise ValueError('Pair templates do not share non-polarity factors')
    if pos_spec[3] != '@positive' or neg_spec[3] != '@negative':
        raise ValueError('Pair templates must be positive then negative')
    owners, types, colors, items, quantities = _pools(entities, positive_template)
    pos_verbs = base_verbs._verbs(pos_spec[0], pos_spec[1], pos_spec[3])
    neg_verbs = base_verbs._verbs(neg_spec[0], neg_spec[1], neg_spec[3])
    if len(pos_verbs) != len(neg_verbs):
        raise ValueError('Paired templates need equal verb alternation length')
    rng = random.Random(seed + positive_template * 100 + negative_template)
    pairs, seen = [], set()
    for owner, type_token, color_token, item, quantity, verb_index in product(
            owners, types, colors, items, quantities, range(len(pos_verbs))):
        pos_row = corpus113._make_row(
            positive_template, entities, owner, item, quantity,
            type_token, color_token, pos_verbs[verb_index])
        neg_row = corpus113._make_row(
            negative_template, entities, owner, item, quantity,
            type_token, color_token, neg_verbs[verb_index])
        key = (corpus113.schema_key(pos_row), pos_row['text'],
               corpus113.schema_key(neg_row), neg_row['text'])
        if key in seen:
            continue
        seen.add(key)
        pairs.append((pos_row, neg_row))
    if len(pairs) < count:
        raise ValueError(f'Not enough pairs for templates {positive_template}/{negative_template}')
    rng.shuffle(pairs)
    return pairs[:count]


def _study_original():
    return [dict(row) for row in corpus113._study_rows()]


def _study_shifted():
    rows = []
    pair_id = 0
    for positive_template, negative_template in STUDY_PAIR_GROUPS['shifted']:
        pairs = _matched_pairs(STUDY_ENTITIES, positive_template, negative_template,
                               PAIRS_PER_GROUP, 113400)
        for pos_row, neg_row in pairs:
            rows.append(dict(pos_row, pair_id=pair_id))
            rows.append(dict(neg_row, pair_id=pair_id))
            pair_id += 1
    for template_index in STUDY_SINGLETONS['shifted']:
        candidates = _all_rows_for_template(STUDY_ENTITIES, template_index, 113500)
        if len(candidates) < PAIRS_PER_GROUP:
            raise ValueError(f'Not enough singleton rows for template {template_index}')
        rows.extend(candidates[:PAIRS_PER_GROUP])
    rng = random.Random(113402)
    rng.shuffle(rows)
    return rows


def build(split='original'):
    if split not in HELD_OUT:
        raise ValueError(f'Unknown split: {split}')
    study = _study_original() if split == 'original' else _study_shifted()
    return dict(
        study=study,
        development=_fresh_rows(ENTITIES_R1['development'], PER_TEMPLATE, 113602),
        exam=_fresh_rows(ENTITIES_R1['exam'], PER_TEMPLATE, 113603),
    )


contract_pairs = corpus113.contract_pairs
