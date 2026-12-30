"""NEXUS-131 fresh language-component probes: parser vs reverse/realizer.

All cases stay inside Semantic Contract v2. Gold frames are scoring-only and
never enter parser, reverse or realizer inference.
"""

import corpus113


FRESH = dict(
    possession_owners=('soren', 'tessa', 'ulric'),
    containment_owners=('cupboard', 'trolley', 'vault'),
    items=('stickers', 'pebbles', 'ribbons'),
    quantities=('31', '37', '41'),
    possession_types=('mechanic', 'pilot', 'tailor'),
    containment_types=('cupboard', 'trolley', 'vault'),
    colors=('violet', 'silver'),
)

THIRD_PERSON_TEMPLATES = {0, 6, 8, 14, 16, 18}


def _row(template_index, owner, item, quantity, type_token, color_token,
         base_verb, third_verb):
    verb = third_verb if template_index in THIRD_PERSON_TEMPLATES else base_verb
    return corpus113._make_row(
        template_index, {}, owner, item, quantity,
        type_token, color_token, verb)


def _add(cases, category, case_id, row, pair_id=None, contrast=None):
    cases.append(dict(
        id=case_id,
        source_id=f'131-{case_id}',
        category=category,
        text=row['text'],
        gold=dict(row),
        pair_id=pair_id,
        contrast=contrast,
        predicate_class=category,
    ))


def _add_pair(cases, pairs, label, contrast, left_row, right_row, pair_id):
    _add(cases, f'contrast_{contrast}_{label}', f'{label}_left',
         left_row, pair_id=pair_id, contrast=contrast)
    _add(cases, f'contrast_{contrast}_{label}', f'{label}_right',
         right_row, pair_id=pair_id, contrast=contrast)
    pairs.append(dict(label=label, contrast=contrast, pair_id=pair_id,
                      left_id=f'{label}_left', right_id=f'{label}_right'))


def build_cases():
    cases = []
    pairs = []

    # Seen study lexicon, fresh combinations (positive and negative).
    seen = [
        (0, 'alice', 'books', '7', None, None, 'have', 'has'),
        (1, 'bob', 'cups', '6', None, None, 'own', 'owns'),
        (8, 'jar', 'pens', '8', None, None, 'contain', 'contains'),
        (9, 'shelf', 'stones', '5', None, None, 'hold', 'holds'),
        (2, 'carol', 'coins', '6', None, None, 'have', 'has'),
        (10, 'crate', 'apples', '8', None, None, 'contain', 'contains'),
        (4, 'david', 'apples', '1', None, None, 'have', 'has'),
        (6, None, 'stones', '5', None, None, 'have', 'has'),
    ]
    for idx, (t, o, i, q, ty, co, bv, tv) in enumerate(seen, 1):
        _add(cases, 'fresh_seen_lexicon', f'seen_{idx:02d}',
             _row(t, o, i, q, ty, co, bv, tv))

    # New unseen entities, items, quantities, types/colors.
    unseen = [
        (0, 'soren', 'stickers', '31', None, None, 'have', 'has'),
        (1, 'tessa', 'pebbles', '37', None, None, 'own', 'owns'),
        (8, 'cupboard', 'ribbons', '31', None, None, 'contain', 'contains'),
        (9, 'trolley', 'pebbles', '37', None, None, 'hold', 'holds'),
        (2, 'ulric', 'stickers', '41', None, None, 'have', 'has'),
        (10, 'vault', 'ribbons', '31', None, None, 'contain', 'contains'),
        (14, None, 'stickers', '37', 'cupboard', None, 'contain', 'contains'),
        (16, None, 'pebbles', '41', 'trolley', 'violet', 'contain', 'contains'),
    ]
    for idx, (t, o, i, q, ty, co, bv, tv) in enumerate(unseen, 1):
        _add(cases, 'fresh_unseen_entities', f'unseen_{idx:02d}',
             _row(t, o, i, q, ty, co, bv, tv))

    # Fresh OOV predicate stems in both relation classes.
    oov = [
        (0, 'soren', 'stickers', '31', None, None, 'grasp', 'grasps'),
        (1, 'tessa', 'pebbles', '37', None, None, 'grasp', 'grasps'),
        (8, 'cupboard', 'ribbons', '31', None, None, 'encase', 'encases'),
        (9, 'trolley', 'pebbles', '37', None, None, 'encase', 'encases'),
        (6, None, 'stickers', '31', None, None, 'grasp', 'grasps'),
        (7, None, 'pebbles', '37', None, None, 'grasp', 'grasps'),
        (14, None, 'ribbons', '31', 'cupboard', None, 'encase', 'encases'),
        (15, None, 'pebbles', '37', 'trolley', None, 'encase', 'encases'),
    ]
    for idx, (t, o, i, q, ty, co, bv, tv) in enumerate(oov, 1):
        _add(cases, 'fresh_oov_predicates', f'oov_{idx:02d}',
             _row(t, o, i, q, ty, co, bv, tv))

    # Fresh unseen inflection contexts for keep/store/house.
    infl = [
        (0, 'soren', 'stickers', '31', None, None, 'keep', 'keeps'),
        (8, 'cupboard', 'ribbons', '31', None, None, 'store', 'stores'),
        (8, 'vault', 'pebbles', '37', None, None, 'house', 'houses'),
        (1, 'tessa', 'pebbles', '41', None, None, 'keep', 'keeps'),
        (9, 'trolley', 'stickers', '37', None, None, 'store', 'stores'),
        (14, None, 'ribbons', '31', 'cupboard', None, 'house', 'houses'),
    ]
    for idx, (t, o, i, q, ty, co, bv, tv) in enumerate(infl, 1):
        _add(cases, 'fresh_unseen_inflection', f'infl_{idx:02d}',
             _row(t, o, i, q, ty, co, bv, tv))

    pair_id = 0
    _add_pair(cases, pairs, 'owner_identity', 'owner',
              _row(0, 'soren', 'stickers', '31', None, None, 'have', 'has'),
              _row(0, 'tessa', 'stickers', '31', None, None, 'have', 'has'),
              pair_id); pair_id += 1
    _add_pair(cases, pairs, 'polarity', 'polarity',
              _row(0, 'soren', 'stickers', '31', None, None, 'have', 'has'),
              _row(1, 'soren', 'stickers', '31', None, None, 'have', 'has'),
              pair_id); pair_id += 1
    _add_pair(cases, pairs, 'relation', 'relation',
              _row(18, None, 'stickers', '31', 'cupboard', None, 'have', 'has'),
              _row(14, None, 'stickers', '31', 'cupboard', None, 'contain', 'contains'),
              pair_id); pair_id += 1
    _add_pair(cases, pairs, 'constraint_color', 'color',
              _row(16, None, 'pebbles', '41', 'trolley', 'violet', 'contain', 'contains'),
              _row(16, None, 'pebbles', '41', 'trolley', 'silver', 'contain', 'contains'),
              pair_id); pair_id += 1
    return cases, pairs
