"""NEXUS-107 authored compositional relation corpus for factorized semantics.

Tests reusable semantic factors (intent, relation, structure) with explicit
copy/binding of owner, item and quantity on held-out entity/item/quantity sets.
"""

import random

INTENTS = ('@statement', '@ask_count', '@ask_owner')
RELATIONS = ('@possession', '@containment')
STRUCTURES = (
    '@subject_verb_object', '@there_with', '@there_in',
    '@how_many_do', '@who_has', '@which_container',
)

ENTITIES = {
    'study': {
        'possession': ('alice', 'bob', 'carol', 'david', 'emma', 'frank'),
        'containment': ('box', 'bag', 'basket', 'jar', 'crate', 'shelf'),
        'items': ('apples', 'books', 'coins', 'stones', 'pens', 'cups'),
        'quantities': tuple(str(i) for i in range(1, 9)),
    },
    'development': {
        'possession': ('grace', 'henry', 'irene'),
        'containment': ('drawer', 'bin', 'case'),
        'items': ('oranges', 'keys', 'tokens'),
        'quantities': tuple(str(i) for i in range(9, 13)),
    },
    'exam': {
        'possession': ('jack', 'karen', 'liam', 'mia'),
        'containment': ('chest', 'packet', 'barrel', 'can'),
        'items': ('marbles', 'plates', 'seeds'),
        'quantities': tuple(str(i) for i in range(13, 17)),
    },
}

TEMPLATES = (
    ('@possession', '@statement', '@subject_verb_object', '{owner} {verb} {qty} {item}.'),
    ('@possession', '@statement', '@there_with', 'there are {qty} {item} with {owner}.'),
    ('@possession', '@ask_count', '@how_many_do', 'how many {item} does {owner} {verb}?'),
    ('@possession', '@ask_owner', '@who_has', 'who {verb} {qty} {item}?'),
    ('@containment', '@statement', '@subject_verb_object', 'the {owner} {verb} {qty} {item}.'),
    ('@containment', '@statement', '@there_in', 'there are {qty} {item} in the {owner}.'),
    ('@containment', '@ask_count', '@how_many_do', 'how many {item} does the {owner} {verb}?'),
    ('@containment', '@ask_owner', '@which_container', 'which {owner} {verb} {qty} {item}?'),
)

VERBS = {
    ('@possession', '@statement'): ('has', 'owns', 'possesses'),
    ('@possession', '@ask_count'): ('have', 'own', 'possess'),
    ('@possession', '@ask_owner'): ('has', 'owns', 'possesses'),
    ('@containment', '@statement'): ('contains', 'holds'),
    ('@containment', '@ask_count'): ('contain', 'hold'),
    ('@containment', '@ask_owner'): ('contains', 'holds'),
}


def _rows_for(split, count, seed):
    entities = ENTITIES[split]
    rng = random.Random(seed)
    rows, seen = [], set()
    attempts = 0
    while len(rows) < count and attempts < count * 20:
        attempts += 1
        relation, intent, structure, pattern = TEMPLATES[attempts % len(TEMPLATES)]
        owners = entities[relation]
        items = entities['items']
        quantities = entities['quantities']
        owner = owners[(attempts // len(TEMPLATES)) % len(owners)]
        item = items[(attempts // max(1, len(owners))) % len(items)]
        quantity = quantities[(attempts // max(1, len(owners) * len(items))) % len(quantities)]
        verbs = VERBS[(relation, intent)]
        verb = verbs[(attempts // max(1, len(TEMPLATES) * len(owners))) % len(verbs)]
        text = pattern.format(owner=owner, item=item, qty=quantity, verb=verb).lower()
        arg_owner = '@none' if intent == '@ask_owner' else owner
        arg_item = item
        arg_quantity = '@none' if intent == '@ask_count' else quantity
        key = (text, intent, relation, structure, arg_owner, arg_item, arg_quantity)
        if key in seen:
            continue
        seen.add(key)
        rows.append(dict(text=text, intent=intent, relation=relation, structure=structure,
                         owner=arg_owner, item=arg_item, quantity=arg_quantity))
    rng.shuffle(rows)
    return rows


def build():
    return dict(
        study=_rows_for('study', 900, 107101),
        development=_rows_for('development', 160, 107102),
        exam=_rows_for('exam', 160, 107103),
    )
