"""NEXUS-111 staged parse->reverse corpus with a fresh sealed exam vocabulary.

Study is the balanced NEXUS-110 15-template counterfactual corpus (read-only
import).  Development and exam are regenerated with fresh, disjoint
owner/container/item/quantity vocabularies because the NEXUS-110 exam was
already opened.  The held-out combination remains:
    (@ask_owner, @containment, @which_container, @negative)
"""

from itertools import product
import random

import corpus109r1 as base
import corpus110

INTENTS = base.INTENTS
RELATIONS = base.RELATIONS
STRUCTURES = base.STRUCTURES
POLARITIES = base.POLARITIES
HELD_OUT = base.HELD_OUT
combo = base.combo

ENTITIES111 = {
    'development': {
        'possession': ('nadia', 'oscar', 'paula'),
        'containment': ('trolley', 'pouch', 'caddy'),
        'items': ('peaches', 'notes', 'beads'),
        'quantities': tuple(str(i) for i in range(17, 21)),
    },
    'exam': {
        'possession': ('ruth', 'sam', 'tara', 'ulrich'),
        'containment': ('locker', 'hamper', 'tank'),
        'items': ('shells', 'tiles', 'pebbles'),
        'quantities': tuple(str(i) for i in range(21, 25)),
    },
}
PER_TEMPLATE = 10


def _fresh_rows(split, seed):
    entities = ENTITIES111[split]
    rows = []
    seen = set()
    for template_index, (relation, intent, structure, polarity, pattern) in enumerate(base.TEMPLATES):
        pool = entities['possession'] if relation == '@possession' else entities['containment']
        items = entities['items']
        quantities = entities['quantities']
        verbs = base._verbs(relation, intent, polarity)
        count = 0
        for owner, item, quantity, verb in product(pool, items, quantities, verbs):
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
            key = (row['text'], row['intent'], row['relation'], row['structure'],
                   row['polarity'], row['owner'], row['item'], row['quantity'])
            if key in seen:
                continue
            seen.add(key)
            rows.append(row)
            count += 1
            if count == PER_TEMPLATE:
                break
        if count != PER_TEMPLATE:
            raise ValueError(f'Could not generate {PER_TEMPLATE} rows for template {template_index} in {split}')
    random.Random(seed).shuffle(rows)
    return rows


def build():
    study = [dict(row) for row in corpus110.build()['study']]
    return dict(
        study=study,
        development=_fresh_rows('development', 111102),
        exam=_fresh_rows('exam', 111103),
    )
