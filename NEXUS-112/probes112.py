"""NEXUS-112 evaluation-only probes for capability and contract audit."""

from itertools import product
import random

import corpus109r1 as base

ENTITIES112 = {
    'possession': ('vera', 'walter', 'xena'),
    'containment': ('cask', 'cabinet', 'satchel'),
    'items': ('figs', 'spools', 'buttons'),
    'quantities': tuple(str(i) for i in range(25, 29)),
}


def schema_key(row):
    return (row['intent'], row['relation'], row['structure'], row['polarity'],
            row['owner'], row['item'], row['quantity'])


def _row(text, intent, relation, structure, polarity, owner, item, quantity):
    return dict(text=text, intent=intent, relation=relation, structure=structure,
                polarity=polarity, owner=owner, item=item, quantity=quantity)


def _generate_rows(entities, per_template, seed):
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
            row = _row(text, intent, relation, structure, polarity,
                       '@none' if intent == '@ask_owner' else owner,
                       item, '@none' if intent == '@ask_count' else qty)
            key = schema_key(row) + (row['text'],)
            if key in seen:
                continue
            seen.add(key)
            rows.append(row)
            count += 1
            if count == per_template:
                break
        if count != per_template:
            raise ValueError(f'Could not generate {per_template} rows for template {template_index}')
    random.Random(seed).shuffle(rows)
    return rows


def lexical_rows():
    """Fresh unseen lexical vocabulary; all 16 templates including held-out combo."""
    return _generate_rows(ENTITIES112, 4, 112102)


def retention_rows():
    """Authored in-domain retention probes using study vocabulary and all templates."""
    return _generate_rows(base.ENTITIES['study'], 1, 112103)


def contract_pairs():
    """Contrast pairs, including the ask_owner container-type contract gap."""
    pairs = []

    left = _row('which locker does not contain 24 shells?', '@ask_owner', '@containment',
                '@which_container', '@negative', '@none', 'shells', '24')
    right = _row('which bag does not contain 24 shells?', '@ask_owner', '@containment',
                 '@which_container', '@negative', '@none', 'shells', '24')
    pairs.append(dict(label='container_type_which_negative',
                      contrast='container_type_ask_owner',
                      left=left, right=right,
                      expected_schema_distinct=False,
                      left_fidelity_token='locker'))

    left = _row('which locker does not contain 25 shells?', '@ask_owner', '@containment',
                '@which_container', '@negative', '@none', 'shells', '25')
    right = _row('which locker does not contain 26 shells?', '@ask_owner', '@containment',
                 '@which_container', '@negative', '@none', 'shells', '26')
    pairs.append(dict(label='quantity_contrast',
                      contrast='quantity',
                      left=left, right=right,
                      expected_schema_distinct=True,
                      left_fidelity_token='25'))

    left = _row('which locker does not contain 25 shells?', '@ask_owner', '@containment',
                '@which_container', '@negative', '@none', 'shells', '25')
    right = _row('which locker does not contain 25 figs?', '@ask_owner', '@containment',
                 '@which_container', '@negative', '@none', 'figs', '25')
    pairs.append(dict(label='item_contrast',
                      contrast='item',
                      left=left, right=right,
                      expected_schema_distinct=True,
                      left_fidelity_token='shells'))

    left = _row('which locker does not contain 24 shells?', '@ask_owner', '@containment',
                '@which_container', '@negative', '@none', 'shells', '24')
    right = _row('which locker contains 24 shells?', '@ask_owner', '@containment',
                 '@which_container', '@positive', '@none', 'shells', '24')
    pairs.append(dict(label='polarity_contrast_which',
                      contrast='polarity',
                      left=left, right=right,
                      expected_schema_distinct=True,
                      left_fidelity_token='not'))

    left = _row('vera has 3 figs.', '@statement', '@possession',
                '@subject_verb_object', '@positive', 'vera', 'figs', '3')
    right = _row('walter has 3 figs.', '@statement', '@possession',
                 '@subject_verb_object', '@positive', 'walter', 'figs', '3')
    pairs.append(dict(label='owner_contrast_statement',
                      contrast='owner',
                      left=left, right=right,
                      expected_schema_distinct=True,
                      left_fidelity_token='vera'))

    left = _row('the cask contains 3 figs.', '@statement', '@containment',
                '@subject_verb_object', '@positive', 'cask', 'figs', '3')
    right = _row('the cabinet contains 3 figs.', '@statement', '@containment',
                 '@subject_verb_object', '@positive', 'cabinet', 'figs', '3')
    pairs.append(dict(label='container_owner_contrast_statement',
                      contrast='statement_container_owner',
                      left=left, right=right,
                      expected_schema_distinct=True,
                      left_fidelity_token='cask'))

    left = _row('vera has 3 figs.', '@statement', '@possession',
                '@subject_verb_object', '@positive', 'vera', 'figs', '3')
    right = _row('the cask contains 3 figs.', '@statement', '@containment',
                 '@subject_verb_object', '@positive', 'cask', 'figs', '3')
    pairs.append(dict(label='relation_contrast_statement',
                      contrast='relation',
                      left=left, right=right,
                      expected_schema_distinct=True,
                      left_fidelity_token='vera'))

    left = _row('vera does not have 3 figs.', '@statement', '@possession',
                '@subject_verb_object', '@negative', 'vera', 'figs', '3')
    right = _row('vera has 3 figs.', '@statement', '@possession',
                 '@subject_verb_object', '@positive', 'vera', 'figs', '3')
    pairs.append(dict(label='polarity_contrast_statement',
                      contrast='polarity',
                      left=left, right=right,
                      expected_schema_distinct=True,
                      left_fidelity_token='not'))
    return pairs


def unseen_predicate_probes():
    return [
        dict(text='vera keeps 3 figs.',
             gold=_row('vera keeps 3 figs.', '@statement', '@possession',
                       '@subject_verb_object', '@positive', 'vera', 'figs', '3')),
        dict(text='vera does not keep 3 figs.',
             gold=_row('vera does not keep 3 figs.', '@statement', '@possession',
                       '@subject_verb_object', '@negative', 'vera', 'figs', '3')),
        dict(text='the cask stores 3 figs.',
             gold=_row('the cask stores 3 figs.', '@statement', '@containment',
                       '@subject_verb_object', '@positive', 'cask', 'figs', '3')),
        dict(text='the cask does not store 3 figs.',
             gold=_row('the cask does not store 3 figs.', '@statement', '@containment',
                       '@subject_verb_object', '@negative', 'cask', 'figs', '3')),
        dict(text='how many figs does vera keep?',
             gold=_row('how many figs does vera keep?', '@ask_count', '@possession',
                       '@how_many_do', '@positive', 'vera', 'figs', '@none')),
        dict(text='who keeps 3 figs?',
             gold=_row('who keeps 3 figs?', '@ask_owner', '@possession',
                       '@who_has', '@positive', '@none', 'figs', '3')),
        dict(text='which cask keeps 3 figs?',
             gold=_row('which cask keeps 3 figs?', '@ask_owner', '@containment',
                       '@which_container', '@positive', '@none', 'figs', '3')),
        dict(text='which cask does not keep 3 figs?',
             gold=_row('which cask does not keep 3 figs?', '@ask_owner', '@containment',
                       '@which_container', '@negative', '@none', 'figs', '3')),
    ]


def out_of_contract_probes():
    return [
        dict(text='does vera have 3 figs?', reason='yes/no question is outside the 3 intent classes'),
        dict(text='vera might have 3 figs.', reason='modal possibility is not in the schema'),
        dict(text='if vera has 3 figs then the cask is not empty.', reason='conditional is not in the schema'),
        dict(text='vera has 3 figs, and walter has 2 spools.', reason='two claims cannot fit one frame'),
        dict(text='please tell me whether the cask contains 3 figs.', reason='request is not in the schema'),
        dict(text='what is in the cask?', reason='open wh-question is outside the structure set'),
    ]


def multi_frame_probes():
    clauses1 = [
        _row('vera has 3 figs.', '@statement', '@possession',
             '@subject_verb_object', '@positive', 'vera', 'figs', '3'),
        _row('walter has 2 spools.', '@statement', '@possession',
             '@subject_verb_object', '@positive', 'walter', 'spools', '2'),
    ]
    clauses2 = [
        _row('the cask does not contain 4 buttons.', '@statement', '@containment',
             '@subject_verb_object', '@negative', 'cask', 'buttons', '4'),
        _row('which cabinet contains 5 figs?', '@ask_owner', '@containment',
             '@which_container', '@positive', '@none', 'figs', '5'),
    ]
    clauses3 = [
        _row('how many figs does vera have?', '@ask_count', '@possession',
             '@how_many_do', '@positive', 'vera', 'figs', '@none'),
        _row('who has 2 spools?', '@ask_owner', '@possession',
             '@who_has', '@positive', '@none', 'spools', '2'),
    ]
    clauses4 = [
        _row('there are not 6 buttons with walter.', '@statement', '@possession',
             '@there_with', '@negative', 'walter', 'buttons', '6'),
        _row('there are 7 figs in the cask.', '@statement', '@containment',
             '@there_in', '@positive', 'cask', 'figs', '7'),
    ]
    return [
        dict(text='vera has 3 figs. walter has 2 spools.', clauses=clauses1),
        dict(text='the cask does not contain 4 buttons. which cabinet contains 5 figs?', clauses=clauses2),
        dict(text='how many figs does vera have? who has 2 spools?', clauses=clauses3),
        dict(text='there are not 6 buttons with walter. there are 7 figs in the cask.', clauses=clauses4),
    ]


def context_probes():
    return [
        dict(context='vera has 3 figs.',
             followup='how many figs does she have?',
             expected=_row('how many figs does she have?', '@ask_count', '@possession',
                           '@how_many_do', '@positive', 'vera', 'figs', '@none')),
        dict(context='vera has 3 figs.',
             followup='she does not have 3 figs.',
             expected=_row('she does not have 3 figs.', '@statement', '@possession',
                           '@subject_verb_object', '@negative', 'vera', 'figs', '3')),
        dict(context='the cask contains 4 buttons.',
             followup='it does not contain 4 buttons.',
             expected=_row('it does not contain 4 buttons.', '@statement', '@containment',
                           '@subject_verb_object', '@negative', 'cask', 'buttons', '4')),
        dict(context='the cask contains 4 buttons.',
             followup='how many buttons does it contain?',
             expected=_row('how many buttons does it contain?', '@ask_count', '@containment',
                           '@how_many_do', '@positive', 'cask', 'buttons', '@none')),
    ]
