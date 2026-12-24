"""NEXUS-110 balanced compositional-factorial corpus with polarity pairs.

Study keeps exactly one held-out factor combination:
    (@ask_owner, @containment, @which_container, @negative)
The other 15 templates are balanced at 24 rows each.  For the seven
structure/relation/intent groups that have both polarities in study, rows are
created as matched positive/negative counterfactual pairs sharing the same
owner/container, item, quantity and verb lemma.  The held-out combination is
never generated in study.
"""

import corpus109r1 as base

INTENTS = base.INTENTS
RELATIONS = base.RELATIONS
STRUCTURES = base.STRUCTURES
POLARITIES = base.POLARITIES
HELD_OUT = base.HELD_OUT
combo = base.combo

# Pairs of template indices differing only in polarity, in study.
PAIR_TEMPLATE_INDICES = (
    (0, 1), (2, 3), (4, 5), (6, 7),
    (8, 9), (10, 11), (12, 13),
)
# Template 14 is containment ask_owner which_container positive only.
# Template 15 is the held-out negative counterpart and must not be generated.
SINGLETON_TEMPLATE_INDEX = 14
PAIRS_PER_GROUP = 24


def _row(template_index, owner, item, quantity, verb_index=0, pair_id=None):
    relation, intent, structure, polarity, pattern = base.TEMPLATES[template_index]
    verbs = base._verbs(relation, intent, polarity)
    verb = verbs[verb_index % len(verbs)]
    qty = str(quantity)
    text = pattern.format(owner=owner, item=item, qty=qty, verb=verb).lower()
    row = dict(
        text=text,
        intent=intent,
        relation=relation,
        structure=structure,
        polarity=polarity,
        owner='@none' if intent == '@ask_owner' else owner,
        item=item,
        quantity='@none' if intent == '@ask_count' else qty,
    )
    if pair_id is not None:
        row['pair_id'] = pair_id
    return row


def _study_rows():
    entities = base.ENTITIES['study']
    owners = entities['possession']
    containers = entities['containment']
    items = entities['items']
    quantities = entities['quantities']
    rows = []
    pair_id = 0
    for positive_template, negative_template in PAIR_TEMPLATE_INDICES:
        relation, intent, structure, polarity, _ = base.TEMPLATES[positive_template]
        other_relation, other_intent, other_structure, other_polarity, _ = base.TEMPLATES[negative_template]
        if (relation, intent, structure) != (other_relation, other_intent, other_structure):
            raise ValueError('Pair templates do not share non-polarity factors')
        if polarity != '@positive' or other_polarity != '@negative':
            raise ValueError('Pair templates must be positive then negative')
        pool = owners if relation == '@possession' else containers
        positive_verbs = base._verbs(relation, intent, polarity)
        negative_verbs = base._verbs(relation, intent, other_polarity)
        if len(positive_verbs) != len(negative_verbs):
            raise ValueError('Paired templates must have matching verb alternations')
        for index in range(PAIRS_PER_GROUP):
            owner = pool[index % len(pool)]
            item = items[index % len(items)]
            quantity = quantities[index % len(quantities)]
            verb_index = index % len(positive_verbs)
            rows.append(_row(positive_template, owner, item, quantity, verb_index, pair_id))
            rows.append(_row(negative_template, owner, item, quantity, verb_index, pair_id))
            pair_id += 1
    relation, intent, structure, polarity, _ = base.TEMPLATES[SINGLETON_TEMPLATE_INDEX]
    if (intent, relation, structure, polarity) != ('@ask_owner', '@containment', '@which_container', '@positive'):
        raise ValueError('Unexpected singleton template')
    verbs = base._verbs(relation, intent, polarity)
    for index in range(PAIRS_PER_GROUP):
        owner = containers[index % len(containers)]
        item = items[index % len(items)]
        quantity = quantities[index % len(quantities)]
        rows.append(_row(SINGLETON_TEMPLATE_INDEX, owner, item, quantity,
                         index % len(verbs)))
    return rows


def build():
    base_splits = base.build()
    return dict(
        study=_study_rows(),
        development=base_splits['development'],
        exam=base_splits['exam'],
    )
