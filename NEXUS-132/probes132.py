"""NEXUS-132 fresh contract-v3 probes and relation contrast pairs.

Gold frames are scoring-only and never enter parser, mask or realization
inference.  Probes use fresh role/constraint/quantity vocabularies disjoint
from NEXUS-132 study/development/exam.
"""

import corpus132


PROBE = dict(
    possession_owners=('nora', 'oscar', 'pia'),
    containment_owners=('vault', 'caddy', 'tank', 'hamper'),
    items=('gems', 'beans', 'beads'),
    quantities=('31', '37', '41'),
    possession_types=('mason', 'scout', 'tailor'),
    containment_types=('vault', 'caddy', 'tank', 'hamper'),
    colors=('violet', 'silver'),
)


def _row(relation, intent, structure, polarity, owner, item, quantity,
         type_token=None, color_token=None):
    colored = color_token is not None
    index = corpus132.find_template(
        relation, intent, structure, polarity, colored=colored)
    form = corpus132._verb_form(index)
    verb = corpus132.VERBS[relation][form][0]
    row = corpus132._make_row(index, owner, item, quantity,
                              type_token, color_token, verb)
    return row, verb


def _add(cases, case_id, category, row, expected_verb,
         pair_id=None, contrast=None, note=''):
    cases.append(dict(
        id=case_id,
        source_id=f'132-probe-{case_id}',
        category=category,
        text=row['text'],
        gold=dict(row),
        relation=row['relation'],
        expected_verb=expected_verb,
        pair_id=pair_id,
        contrast=contrast,
        note=note,
    ))


def relation_contrast_cases():
    cases, pairs = [], []
    pair_id = 0

    possession_pairs = (
        ('@ownership', '@keeping'),
        ('@ownership', '@contact'),
        ('@ownership', '@holding'),
        ('@keeping', '@contact'),
        ('@keeping', '@holding'),
        ('@contact', '@holding'),
    )
    containment_pairs = (
        ('@containment', '@storage'),
        ('@containment', '@housing'),
        ('@containment', '@enclosure'),
        ('@storage', '@housing'),
        ('@storage', '@enclosure'),
        ('@housing', '@enclosure'),
    )

    def add_contrast(left_relation, right_relation, owner, item, quantity):
        nonlocal pair_id
        left_row, left_verb = _row(
            left_relation, '@statement', '@subject_verb_object', '@positive',
            owner, item, quantity)
        right_row, right_verb = _row(
            right_relation, '@statement', '@subject_verb_object', '@positive',
            owner, item, quantity)
        label = f'{left_relation[1:]}_vs_{right_relation[1:]}'
        left_id = f'{label}_left'
        right_id = f'{label}_right'
        _add(cases, left_id, f'contrast_{label}', left_row, left_verb,
             pair_id=pair_id, contrast=label,
             note='same roles/quantity/constraints; only fine relation and verb differ')
        _add(cases, right_id, f'contrast_{label}', right_row, right_verb,
             pair_id=pair_id, contrast=label,
             note='same roles/quantity/constraints; only fine relation and verb differ')
        pairs.append(dict(
            label=label, contrast=label, pair_id=pair_id,
            left_id=left_id, right_id=right_id,
            left_relation=left_relation, right_relation=right_relation,
            left_expected_verb=left_verb, right_expected_verb=right_verb,
            category=('possession' if left_relation in corpus132.POSSESSION_RELATIONS
                      else 'containment'),
        ))
        pair_id += 1

    for left, right in possession_pairs:
        add_contrast(left, right, 'nora', 'gems', '43')
    for left, right in containment_pairs:
        add_contrast(left, right, 'vault', 'beans', '47')

    # Held-out combination probes: negative queried containment for every
    # containment relation (plus one colored variant), unseen in study.
    for relation in corpus132.CONTAINMENT_RELATIONS:
        row, verb = _row(relation, '@ask_owner', '@which_entity', '@negative',
                         None, 'gems', '31', type_token='caddy')
        _add(cases, f'heldout_{relation[1:]}_negative',
             'held_out_negative_which', row, verb,
             note='held-out factor combination; fresh type/item/quantity')

    row, verb = _row('@enclosure', '@ask_owner', '@which_entity', '@negative',
                     None, 'beans', '37', type_token='vault',
                     color_token='violet')
    _add(cases, 'heldout_enclosure_negative_colored',
         'held_out_negative_which_colored', row, verb,
         note='held-out colored which; fresh type/color/item/quantity')

    # Negative statement controls for every fine relation.
    for offset, relation in enumerate(corpus132.RELATIONS):
        if relation in corpus132.POSSESSION_RELATIONS:
            owner, item, qty = 'oscar', 'gems', str(37 + offset)
        else:
            owner, item, qty = 'tank', 'beans', str(37 + offset)
        row, verb = _row(relation, '@statement', '@subject_verb_object',
                         '@negative', owner, item, qty)
        _add(cases, f'negative_{relation[1:]}',
             'unseen_negative_statement', row, verb)

    return cases, pairs
