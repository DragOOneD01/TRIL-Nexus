"""NEXUS-109 compositional-factorial corpus: hold out one factor combination only."""

import random

INTENTS = ('@statement', '@ask_count', '@ask_owner')
RELATIONS = ('@possession', '@containment')
STRUCTURES = (
    '@subject_verb_object', '@there_with', '@there_in',
    '@how_many_do', '@who_has', '@which_container',
)
POLARITIES = ('@positive', '@negative')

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
    ('@possession', '@statement', '@subject_verb_object', '@positive', '{owner} {verb} {qty} {item}.'),
    ('@possession', '@statement', '@subject_verb_object', '@negative', '{owner} does not {verb} {qty} {item}.'),
    ('@possession', '@statement', '@there_with', '@positive', 'there are {qty} {item} with {owner}.'),
    ('@possession', '@statement', '@there_with', '@negative', 'there are not {qty} {item} with {owner}.'),
    ('@possession', '@ask_count', '@how_many_do', '@positive', 'how many {item} does {owner} {verb}?'),
    ('@possession', '@ask_count', '@how_many_do', '@negative', 'how many {item} does {owner} not {verb}?'),
    ('@possession', '@ask_owner', '@who_has', '@positive', 'who {verb} {qty} {item}?'),
    ('@possession', '@ask_owner', '@who_has', '@negative', 'who does not {verb} {qty} {item}?'),
    ('@containment', '@statement', '@subject_verb_object', '@positive', 'the {owner} {verb} {qty} {item}.'),
    ('@containment', '@statement', '@subject_verb_object', '@negative', 'the {owner} does not {verb} {qty} {item}.'),
    ('@containment', '@statement', '@there_in', '@positive', 'there are {qty} {item} in the {owner}.'),
    ('@containment', '@statement', '@there_in', '@negative', 'there are not {qty} {item} in the {owner}.'),
    ('@containment', '@ask_count', '@how_many_do', '@positive', 'how many {item} does the {owner} {verb}?'),
    ('@containment', '@ask_count', '@how_many_do', '@negative', 'how many {item} does the {owner} not {verb}?'),
    ('@containment', '@ask_owner', '@which_container', '@positive', 'which {owner} {verb} {qty} {item}?'),
    ('@containment', '@ask_owner', '@which_container', '@negative', 'which {owner} does not {verb} {qty} {item}?'),
)

VERBS = {
    ('@possession', '@statement', '@positive'): ('has', 'owns', 'possesses'),
    ('@possession', '@statement', '@negative'): ('have', 'own', 'possess'),
    ('@possession', '@ask_count'): ('have', 'own', 'possess'),
    ('@possession', '@ask_owner', '@positive'): ('has', 'owns', 'possesses'),
    ('@possession', '@ask_owner', '@negative'): ('have', 'own', 'possess'),
    ('@containment', '@statement', '@positive'): ('contains', 'holds'),
    ('@containment', '@statement', '@negative'): ('contain', 'hold'),
    ('@containment', '@ask_count'): ('contain', 'hold'),
    ('@containment', '@ask_owner', '@positive'): ('contains', 'holds'),
    ('@containment', '@ask_owner', '@negative'): ('contain', 'hold'),
}
HELD_OUT = ('@containment', '@ask_owner', '@which_container', '@negative')


def combo(row):
    return (row['intent'], row['relation'], row['structure'], row['polarity'])


def _verbs(relation, intent, polarity):
    if (relation, intent, polarity) in VERBS:
        return VERBS[(relation, intent, polarity)]
    return VERBS[(relation, intent)]


def _rows_for(split, count, seed, allow):
    entities = ENTITIES[split]
    rng = random.Random(seed)
    rows, seen = [], set()
    attempts = 0
    while len(rows) < count and attempts < count * 40:
        attempts += 1
        relation, intent, structure, polarity, pattern = TEMPLATES[attempts % len(TEMPLATES)]
        if not allow(relation, intent, structure, polarity):
            continue
        owners = entities[relation[1:]]
        items = entities['items']
        quantities = entities['quantities']
        owner = owners[(attempts // len(TEMPLATES)) % len(owners)]
        item = items[(attempts // max(1, len(owners))) % len(items)]
        quantity = quantities[(attempts // max(1, len(owners) * len(items))) % len(quantities)]
        verbs = _verbs(relation, intent, polarity)
        verb = verbs[(attempts // max(1, len(TEMPLATES) * len(owners))) % len(verbs)]
        text = pattern.format(owner=owner, item=item, qty=quantity, verb=verb).lower()
        arg_owner = '@none' if intent == '@ask_owner' else owner
        arg_item = item
        arg_quantity = '@none' if intent == '@ask_count' else quantity
        key = (text, intent, relation, structure, polarity, arg_owner, arg_item, arg_quantity)
        if key in seen:
            continue
        seen.add(key)
        rows.append(dict(text=text, intent=intent, relation=relation, structure=structure,
                         polarity=polarity, owner=arg_owner, item=arg_item,
                         quantity=arg_quantity))
    rng.shuffle(rows)
    return rows


def build():
    def study_allow(relation, intent, structure, polarity):
        return (relation, intent, structure, polarity) != HELD_OUT
    def all_allow(relation, intent, structure, polarity):
        return True
    return dict(
        study=_rows_for('study', 260, 109101, study_allow),
        development=_rows_for('development', 160, 109102, all_allow),
        exam=_rows_for('exam', 160, 109103, all_allow),
    )
