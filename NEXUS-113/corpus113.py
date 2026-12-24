"""NEXUS-113 Semantic Contract v2 corpus with generic queried-entity constraints.

New contract:
    factors: intent / relation / structure / polarity
    roles: owner / item / quantity
    constraints: generic set of (attribute, value) pairs, currently @type and
                 @color, with values copied from the utterance.

The old @which_container structure is generalized to @which_entity.  It is
used both for containment ("which red box ...") and possession ("which person
...") questions.  The held-out factor combination remains
(@ask_owner, @containment, @which_entity, @negative); both its uncolored and
colored surface templates are absent from study.
"""

from itertools import product
import random

import corpus109r1 as base

INTENTS = ('@statement', '@ask_count', '@ask_owner')
RELATIONS = ('@possession', '@containment')
STRUCTURES = ('@subject_verb_object', '@there_with', '@there_in',
              '@how_many_do', '@who_has', '@which_entity')
POLARITIES = ('@positive', '@negative')
CONSTRAINT_ATTRIBUTES = ('@type', '@color')
HELD_OUT = ('@ask_owner', '@containment', '@which_entity', '@negative')

ENTITIES113 = {
    'study': {
        'possession_owners': ('alice', 'bob', 'carol', 'david', 'emma', 'frank'),
        'containment_owners': ('box', 'bag', 'basket', 'jar', 'crate', 'shelf'),
        'items': ('apples', 'books', 'coins', 'stones', 'pens', 'cups'),
        'quantities': tuple(str(i) for i in range(1, 9)),
        'possession_types': ('person', 'worker', 'child'),
        'containment_types': ('box', 'bag', 'basket', 'jar', 'crate', 'shelf'),
        'colors': ('red', 'blue'),
    },
    'development': {
        'possession_owners': ('grace', 'henry', 'irene'),
        'containment_owners': ('drawer', 'bin', 'case'),
        'items': ('oranges', 'keys', 'tokens'),
        'quantities': tuple(str(i) for i in range(9, 13)),
        'possession_types': ('farmer', 'student', 'clerk'),
        'containment_types': ('drawer', 'bin', 'case'),
        'colors': ('green', 'yellow'),
    },
    'exam': {
        'possession_owners': ('jack', 'karen', 'liam', 'mia'),
        'containment_owners': ('chest', 'packet', 'barrel', 'can'),
        'items': ('marbles', 'plates', 'seeds'),
        'quantities': tuple(str(i) for i in range(13, 17)),
        'possession_types': ('driver', 'doctor', 'nurse'),
        'containment_types': ('chest', 'packet', 'barrel', 'can'),
        'colors': ('black', 'white'),
    },
}
PAIRS_PER_GROUP = 16
PER_TEMPLATE = 8

# (relation, intent, structure, polarity, pattern, colored)
TEMPLATES113 = (
    ('@possession', '@statement', '@subject_verb_object', '@positive', '{owner} {verb} {qty} {item}.', False),
    ('@possession', '@statement', '@subject_verb_object', '@negative', '{owner} does not {verb} {qty} {item}.', False),
    ('@possession', '@statement', '@there_with', '@positive', 'there are {qty} {item} with {owner}.', False),
    ('@possession', '@statement', '@there_with', '@negative', 'there are not {qty} {item} with {owner}.', False),
    ('@possession', '@ask_count', '@how_many_do', '@positive', 'how many {item} does {owner} {verb}?', False),
    ('@possession', '@ask_count', '@how_many_do', '@negative', 'how many {item} does {owner} not {verb}?', False),
    ('@possession', '@ask_owner', '@who_has', '@positive', 'who {verb} {qty} {item}?', False),
    ('@possession', '@ask_owner', '@who_has', '@negative', 'who does not {verb} {qty} {item}?', False),
    ('@containment', '@statement', '@subject_verb_object', '@positive', 'the {owner} {verb} {qty} {item}.', False),
    ('@containment', '@statement', '@subject_verb_object', '@negative', 'the {owner} does not {verb} {qty} {item}.', False),
    ('@containment', '@statement', '@there_in', '@positive', 'there are {qty} {item} in the {owner}.', False),
    ('@containment', '@statement', '@there_in', '@negative', 'there are not {qty} {item} in the {owner}.', False),
    ('@containment', '@ask_count', '@how_many_do', '@positive', 'how many {item} does the {owner} {verb}?', False),
    ('@containment', '@ask_count', '@how_many_do', '@negative', 'how many {item} does the {owner} not {verb}?', False),
    ('@containment', '@ask_owner', '@which_entity', '@positive', 'which {type} {verb} {qty} {item}?', False),
    ('@containment', '@ask_owner', '@which_entity', '@negative', 'which {type} does not {verb} {qty} {item}?', False),
    ('@containment', '@ask_owner', '@which_entity', '@positive', 'which {color} {type} {verb} {qty} {item}?', True),
    ('@containment', '@ask_owner', '@which_entity', '@negative', 'which {color} {type} does not {verb} {qty} {item}?', True),
    ('@possession', '@ask_owner', '@which_entity', '@positive', 'which {type} {verb} {qty} {item}?', False),
    ('@possession', '@ask_owner', '@which_entity', '@negative', 'which {type} does not {verb} {qty} {item}?', False),
)
STUDY_PAIR_GROUPS = (
    (0, 1), (2, 3), (4, 5), (6, 7),
    (8, 9), (10, 11), (12, 13), (18, 19),
)
STUDY_SINGLETONS = (14, 16)
HELD_OUT_TEMPLATES = (15, 17)


def combo(row):
    return (row['intent'], row['relation'], row['structure'], row['polarity'])


def schema_key(row):
    constraints = tuple(sorted((row.get('constraints') or {}).items()))
    return (*combo(row), row['owner'], row['item'], row['quantity'], constraints)


def _verbs(relation, intent, polarity):
    return base._verbs(relation, intent, polarity)


def _make_row(template_index, entities, owner, item, quantity,
              type_token, color_token, verb):
    relation, intent, structure, polarity, pattern, colored = TEMPLATES113[template_index]
    qty = str(quantity)
    text = pattern.format(
        owner=owner or '', item=item, qty=qty, verb=verb,
        type=type_token or '', color=color_token or '').lower()
    constraints = {}
    if structure == '@which_entity':
        if type_token is None:
            raise ValueError('which_entity requires a type constraint')
        constraints['@type'] = type_token
        if colored:
            if color_token is None:
                raise ValueError('colored template requires a color constraint')
            constraints['@color'] = color_token
    return dict(
        text=text, intent=intent, relation=relation, structure=structure,
        polarity=polarity,
        owner='@none' if intent == '@ask_owner' else owner,
        item=item,
        quantity='@none' if intent == '@ask_count' else qty,
        constraints=constraints)


def _pools(split, template_index):
    entities = ENTITIES113[split]
    relation, intent, structure, polarity, pattern, colored = TEMPLATES113[template_index]
    if structure == '@which_entity':
        type_pool = (entities['possession_types'] if relation == '@possession'
                     else entities['containment_types'])
    else:
        type_pool = (None,)
    color_pool = entities['colors'] if colored else (None,)
    owners = (entities['possession_owners'] if relation == '@possession'
              else entities['containment_owners'])
    return owners, type_pool, color_pool, entities['items'], entities['quantities']


def _all_rows_for_template(split, template_index, seed=113100):
    entities = ENTITIES113[split]
    relation, intent, structure, polarity, pattern, colored = TEMPLATES113[template_index]
    owners, types, colors, items, quantities = _pools(split, template_index)
    verbs = _verbs(relation, intent, polarity)
    rng = random.Random(seed + template_index)
    rows, seen = [], set()
    for owner, type_token, color_token, item, quantity, verb in product(
            owners, types, colors, items, quantities, verbs):
        row = _make_row(template_index, entities, owner, item, quantity,
                        type_token, color_token, verb)
        key = schema_key(row) + (row['text'],)
        if key in seen:
            continue
        seen.add(key)
        rows.append(row)
    rng.shuffle(rows)
    return rows


def _fresh_rows(split, count_per_template, seed):
    rows = []
    for template_index in range(len(TEMPLATES113)):
        candidates = _all_rows_for_template(split, template_index, seed)
        if len(candidates) < count_per_template:
            raise ValueError(f'Not enough rows for {split} template {template_index}')
        rows.extend(candidates[:count_per_template])
    return rows


def _matched_pairs(split, positive_template, negative_template, count, seed):
    entities = ENTITIES113[split]
    pos_relation, pos_intent, pos_structure, pos_polarity, _, pos_colored = TEMPLATES113[positive_template]
    neg_relation, neg_intent, neg_structure, neg_polarity, _, neg_colored = TEMPLATES113[negative_template]
    if ((pos_relation, pos_intent, pos_structure) !=
            (neg_relation, neg_intent, neg_structure)):
        raise ValueError('Pair templates do not share non-polarity factors')
    if pos_polarity != '@positive' or neg_polarity != '@negative':
        raise ValueError('Pair templates must be positive then negative')
    owners, types, colors, items, quantities = _pools(split, positive_template)
    pos_verbs = _verbs(pos_relation, pos_intent, pos_polarity)
    neg_verbs = _verbs(neg_relation, neg_intent, neg_polarity)
    if len(pos_verbs) != len(neg_verbs):
        raise ValueError('Paired templates must have equal verb alternation lengths')
    rng = random.Random(seed + positive_template * 100 + negative_template)
    pairs, seen = [], set()
    for owner, type_token, color_token, item, quantity, verb_index in product(
            owners, types, colors, items, quantities, range(len(pos_verbs))):
        pos_row = _make_row(positive_template, entities, owner, item, quantity,
                            type_token, color_token, pos_verbs[verb_index])
        neg_row = _make_row(negative_template, entities, owner, item, quantity,
                            type_token, color_token, neg_verbs[verb_index])
        key = (schema_key(pos_row), pos_row['text'], schema_key(neg_row), neg_row['text'])
        if key in seen:
            continue
        seen.add(key)
        pairs.append((pos_row, neg_row))
    if len(pairs) < count:
        raise ValueError(f'Not enough pairs for {positive_template}/{negative_template}')
    rng.shuffle(pairs)
    return pairs[:count]


def _study_rows():
    rows = []
    pair_id = 0
    for positive_template, negative_template in STUDY_PAIR_GROUPS:
        pairs = _matched_pairs('study', positive_template, negative_template,
                               PAIRS_PER_GROUP, 113200)
        for pos_row, neg_row in pairs:
            pos = dict(pos_row, pair_id=pair_id)
            neg = dict(neg_row, pair_id=pair_id)
            rows.extend([pos, neg])
            pair_id += 1
    for template_index in STUDY_SINGLETONS:
        candidates = _all_rows_for_template('study', template_index, 113300)
        if len(candidates) < PAIRS_PER_GROUP:
            raise ValueError(f'Not enough singleton rows for template {template_index}')
        rows.extend(candidates[:PAIRS_PER_GROUP])
    rng = random.Random(113202)
    rng.shuffle(rows)
    return rows


def build():
    return dict(
        study=_study_rows(),
        development=_fresh_rows('development', PER_TEMPLATE, 113102),
        exam=_fresh_rows('exam', PER_TEMPLATE, 113103),
    )


def contract_pairs():
    """Direct contract-v2 probes, including the old locker/bag gap."""
    def row(text, relation, intent, structure, polarity, owner, item, quantity, constraints):
        return dict(text=text, intent=intent, relation=relation, structure=structure,
                    polarity=polarity, owner=owner, item=item, quantity=quantity,
                    constraints=dict(constraints))

    pairs = []
    left = row('which locker does not contain 24 shells?', '@containment', '@ask_owner',
               '@which_entity', '@negative', '@none', 'shells', '24', {'@type': 'locker'})
    right = row('which bag does not contain 24 shells?', '@containment', '@ask_owner',
                '@which_entity', '@negative', '@none', 'shells', '24', {'@type': 'bag'})
    pairs.append(dict(label='type_contrast_negative', contrast='type', left=left, right=right,
                      left_fidelity_token='locker', right_fidelity_token='bag'))

    left = row('which locker contains 24 shells?', '@containment', '@ask_owner',
               '@which_entity', '@positive', '@none', 'shells', '24', {'@type': 'locker'})
    right = row('which bag contains 24 shells?', '@containment', '@ask_owner',
                '@which_entity', '@positive', '@none', 'shells', '24', {'@type': 'bag'})
    pairs.append(dict(label='type_contrast_positive', contrast='type', left=left, right=right,
                      left_fidelity_token='locker', right_fidelity_token='bag'))

    left = row('which red box contains 3 apples?', '@containment', '@ask_owner',
               '@which_entity', '@positive', '@none', 'apples', '3',
               {'@type': 'box', '@color': 'red'})
    right = row('which blue box contains 3 apples?', '@containment', '@ask_owner',
                '@which_entity', '@positive', '@none', 'apples', '3',
                {'@type': 'box', '@color': 'blue'})
    pairs.append(dict(label='color_contrast', contrast='color', left=left, right=right,
                      left_fidelity_token='red', right_fidelity_token='blue'))

    left = row('which red box contains 3 apples?', '@containment', '@ask_owner',
               '@which_entity', '@positive', '@none', 'apples', '3',
               {'@type': 'box', '@color': 'red'})
    right = row('which red bag contains 3 apples?', '@containment', '@ask_owner',
                '@which_entity', '@positive', '@none', 'apples', '3',
                {'@type': 'bag', '@color': 'red'})
    pairs.append(dict(label='type_color_contrast', contrast='type', left=left, right=right,
                      left_fidelity_token='box', right_fidelity_token='bag'))

    left = row('which person has 3 apples?', '@possession', '@ask_owner',
               '@which_entity', '@positive', '@none', 'apples', '3', {'@type': 'person'})
    right = row('which worker has 3 apples?', '@possession', '@ask_owner',
                '@which_entity', '@positive', '@none', 'apples', '3', {'@type': 'worker'})
    pairs.append(dict(label='person_type_contrast', contrast='type', left=left, right=right,
                      left_fidelity_token='person', right_fidelity_token='worker'))
    return pairs
