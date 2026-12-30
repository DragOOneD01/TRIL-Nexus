"""NEXUS-129 fresh in-contract probes and contrastive pairs.

All gold frames are scoring-only. No gold frame enters mask proposal or
prediction. Probes stay inside Semantic Contract v2:
intent / relation / structure / polarity / owner / item / quantity /
constraints @type and @color. New lexical forms are not from NEXUS-113 study,
development, exam, probes118 or probes115.
"""

import corpus113


FRESH = dict(
    possession_owners=('nora', 'oscar', 'pia'),
    containment_owners=('cabinet', 'tray', 'hamper'),
    items=('pencils', 'berries', 'magnets'),
    quantities=('19', '23', '27'),
    possession_types=('artisan', 'guard', 'ranger'),
    containment_types=('cabinet', 'tray', 'hamper'),
    colors=('amber', 'teal'),
)

# template index -> whether template uses third-person present form
THIRD_PERSON_TEMPLATES = {0, 6, 8, 14, 16, 18}


def _pick_verb(template_index, relation, base, third):
    return third if template_index in THIRD_PERSON_TEMPLATES else base


def _row(template_index, owner, item, quantity, type_token, color_token,
         relation, base_verb, third_verb):
    verb = _pick_verb(template_index, relation, base_verb, third_verb)
    return corpus113._make_row(
        template_index, {}, owner, item, quantity,
        type_token, color_token, verb)


def _add(cases, category, case_id, row, pair_id=None, contrast=None):
    cases.append(dict(
        id=case_id,
        source_id=f'129-{case_id}',
        category=category,
        text=row['text'],
        gold=dict(row),
        pair_id=pair_id,
        contrast=contrast,
        note='NEXUS-129 fresh in-contract probe',
    ))


def _add_pair(cases, pairs, label, contrast, left_row, right_row,
              pair_id):
    _add(cases, f'contrast_{contrast}_{label}', f'{label}_left',
         left_row, pair_id=pair_id, contrast=contrast)
    _add(cases, f'contrast_{contrast}_{label}', f'{label}_right',
         right_row, pair_id=pair_id, contrast=contrast)
    pairs.append(dict(
        label=label, contrast=contrast, pair_id=pair_id,
        left_id=f'{label}_left', right_id=f'{label}_right',
    ))


def build_cases():
    cases = []
    pairs = []

    # 1. Seen study lexicon, fresh combinations (retention/generalization control).
    seen_specs = [
        (0, 'alice', 'cups', '7', None, None, '@possession', 'have', 'has'),
        (1, 'bob', 'books', '6', None, None, '@possession', 'own', 'owns'),
        (8, 'jar', 'stones', '8', None, None, '@containment', 'contain', 'contains'),
        (9, 'shelf', 'pens', '5', None, None, '@containment', 'hold', 'holds'),
        (2, 'carol', 'coins', '6', None, None, '@possession', 'have', 'has'),
        (10, 'crate', 'apples', '8', None, None, '@containment', 'contain', 'contains'),
        (4, 'david', 'apples', '1', None, None, '@possession', 'have', 'has'),
        (6, None, 'stones', '5', None, None, '@possession', 'have', 'has'),
        (14, None, 'apples', '7', 'box', None, '@containment', 'contain', 'contains'),
        (16, None, 'pens', '8', 'basket', 'blue', '@containment', 'contain', 'contains'),
    ]
    for index, spec in enumerate(seen_specs, start=1):
        template, owner, item, qty, typ, color, rel, base_v, third_v = spec
        _add(cases, 'fresh_seen_lexicon', f'seen_{index:02d}',
             _row(template, owner, item, qty, typ, color, rel, base_v, third_v))

    # 2. Fresh unseen entities, constraints and combinations.
    unseen_specs = [
        (0, 'nora', 'pencils', '19', None, None, '@possession', 'have', 'has'),
        (1, 'oscar', 'berries', '23', None, None, '@possession', 'own', 'owns'),
        (8, 'cabinet', 'pencils', '19', None, None, '@containment', 'contain', 'contains'),
        (9, 'tray', 'magnets', '23', None, None, '@containment', 'hold', 'holds'),
        (2, 'pia', 'magnets', '27', None, None, '@possession', 'have', 'has'),
        (4, 'nora', 'pencils', '1', None, None, '@possession', 'have', 'has'),
        (14, None, 'berries', '19', 'cabinet', None, '@containment', 'contain', 'contains'),
        (16, None, 'pencils', '23', 'tray', 'amber', '@containment', 'contain', 'contains'),
    ]
    for index, spec in enumerate(unseen_specs, start=1):
        template, owner, item, qty, typ, color, rel, base_v, third_v = spec
        _add(cases, 'fresh_unseen_entities', f'unseen_{index:02d}',
             _row(template, owner, item, qty, typ, color, rel, base_v, third_v))

    # 3. Fresh OOV predicate stems (within the two contract relation classes).
    oov_specs = [
        (0, 'nora', 'pencils', '19', None, None, '@possession', 'clutch', 'clutches'),
        (1, 'oscar', 'berries', '23', None, None, '@possession', 'clutch', 'clutches'),
        (8, 'cabinet', 'pencils', '19', None, None, '@containment', 'envelop', 'envelops'),
        (9, 'tray', 'magnets', '23', None, None, '@containment', 'envelop', 'envelops'),
        (6, None, 'pencils', '19', None, None, '@possession', 'clutch', 'clutches'),
        (7, None, 'berries', '23', None, None, '@possession', 'clutch', 'clutches'),
        (14, None, 'pencils', '19', 'cabinet', None, '@containment', 'envelop', 'envelops'),
        (15, None, 'magnets', '23', 'tray', None, '@containment', 'envelop', 'envelops'),
    ]
    for index, spec in enumerate(oov_specs, start=1):
        template, owner, item, qty, typ, color, rel, base_v, third_v = spec
        _add(cases, 'fresh_oov_predicates', f'oov_{index:02d}',
             _row(template, owner, item, qty, typ, color, rel, base_v, third_v))

    # 4. Fresh unseen inflection forms: keep/keeps, store/stores, house/houses.
    inflection_specs = [
        (0, 'nora', 'pencils', '19', None, None, '@possession', 'keep', 'keeps'),
        (8, 'cabinet', 'pencils', '19', None, None, '@containment', 'store', 'stores'),
        (8, 'tray', 'magnets', '23', None, None, '@containment', 'house', 'houses'),
        (1, 'oscar', 'berries', '23', None, None, '@possession', 'keep', 'keeps'),
        (9, 'hamper', 'pencils', '27', None, None, '@containment', 'store', 'stores'),
        (14, None, 'pencils', '19', 'cabinet', None, '@containment', 'house', 'houses'),
        (6, None, 'berries', '23', None, None, '@possession', 'keep', 'keeps'),
    ]
    for index, spec in enumerate(inflection_specs, start=1):
        template, owner, item, qty, typ, color, rel, base_v, third_v = spec
        _add(cases, 'fresh_unseen_inflection', f'infl_{index:02d}',
             _row(template, owner, item, qty, typ, color, rel, base_v, third_v))

    # 5. Contrastive pairs inside the contract.
    pair_id = 0
    _add_pair(cases, pairs, 'owner_identity', 'owner',
              _row(0, 'nora', 'pencils', '19', None, None, '@possession', 'have', 'has'),
              _row(0, 'oscar', 'pencils', '19', None, None, '@possession', 'have', 'has'),
              pair_id); pair_id += 1
    _add_pair(cases, pairs, 'item_identity', 'item',
              _row(0, 'nora', 'pencils', '19', None, None, '@possession', 'have', 'has'),
              _row(0, 'nora', 'berries', '19', None, None, '@possession', 'have', 'has'),
              pair_id); pair_id += 1
    _add_pair(cases, pairs, 'polarity', 'polarity',
              _row(0, 'nora', 'pencils', '19', None, None, '@possession', 'have', 'has'),
              _row(1, 'nora', 'pencils', '19', None, None, '@possession', 'have', 'has'),
              pair_id); pair_id += 1
    _add_pair(cases, pairs, 'quantity', 'quantity',
              _row(0, 'nora', 'pencils', '19', None, None, '@possession', 'have', 'has'),
              _row(0, 'nora', 'pencils', '23', None, None, '@possession', 'have', 'has'),
              pair_id); pair_id += 1
    _add_pair(cases, pairs, 'relation', 'relation',
              _row(18, None, 'pencils', '19', 'cabinet', None, '@possession', 'have', 'has'),
              _row(14, None, 'pencils', '19', 'cabinet', None, '@containment', 'contain', 'contains'),
              pair_id); pair_id += 1
    _add_pair(cases, pairs, 'constraint_type', 'type',
              _row(14, None, 'pencils', '19', 'cabinet', None, '@containment', 'contain', 'contains'),
              _row(14, None, 'pencils', '19', 'tray', None, '@containment', 'contain', 'contains'),
              pair_id); pair_id += 1
    _add_pair(cases, pairs, 'constraint_color', 'color',
              _row(16, None, 'pencils', '23', 'tray', 'amber', '@containment', 'contain', 'contains'),
              _row(16, None, 'pencils', '23', 'tray', 'teal', '@containment', 'contain', 'contains'),
              pair_id); pair_id += 1
    _add_pair(cases, pairs, 'role_intent', 'role',
              _row(0, 'nora', 'pencils', '19', None, None, '@possession', 'have', 'has'),
              _row(6, None, 'pencils', '19', None, None, '@possession', 'have', 'has'),
              pair_id); pair_id += 1
    return cases, pairs
