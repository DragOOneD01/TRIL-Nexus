"""NEXUS-131R2 semantic information preservation probes.

Contrastive pairs keep the same Semantic Contract v2 frame (relation/roles/
quantity/constraints) while changing the fine relation conveyed by the verb
(ownership, keeping, physical contact, holding, containment, storage, housing,
enclosure). The contract cannot represent those fine distinctions; the audit
measures whether parser/realizer preserve them lexically/semantically.
"""

import corpus113


FRESH = dict(
    possession_owners=('mira', 'noah', 'otto'),
    containment_owners=('cask', 'crib', 'urn'),
    items=('gems', 'beans', 'beads'),
    quantities=('43', '47', '53'),
    possession_types=('mason', 'scout', 'clerk'),
    containment_types=('cask', 'crib', 'urn'),
    colors=('ivory', 'cobalt'),
)

THIRD_PERSON_TEMPLATES = {0, 6, 8, 14, 16, 18}


def _row(template_index, owner, item, quantity, type_token, color_token,
         base_verb, third_verb):
    verb = third_verb if template_index in THIRD_PERSON_TEMPLATES else base_verb
    return corpus113._make_row(
        template_index, {}, owner, item, quantity,
        type_token, color_token, verb)


def _add(cases, category, case_id, row, fine_relation, verb,
         pair_id=None, contrast=None):
    cases.append(dict(
        id=case_id,
        source_id=f'131R2-{case_id}',
        category=category,
        text=row['text'],
        gold=dict(row),
        contract_relation=row['relation'],
        fine_relation=fine_relation,
        verb=verb,
        pair_id=pair_id,
        contrast=contrast,
        predicate_class=category,
    ))


def _add_pair(cases, pairs, label, template, owner, item, qty, type_token,
              color_token, left, right):
    left_base, left_third, left_fine = left
    right_base, right_third, right_fine = right
    pair_id = len(pairs)
    left_row = _row(template, owner, item, qty, type_token, color_token,
                    left_base, left_third)
    right_row = _row(template, owner, item, qty, type_token, color_token,
                     right_base, right_third)
    left_id = f'{label}_left'
    right_id = f'{label}_right'
    _add(cases, f'pair_{label}', left_id, left_row, left_fine, left_third
         if template in THIRD_PERSON_TEMPLATES else left_base,
         pair_id=pair_id, contrast=label)
    _add(cases, f'pair_{label}', right_id, right_row, right_fine, right_third
         if template in THIRD_PERSON_TEMPLATES else right_base,
         pair_id=pair_id, contrast=label)
    pairs.append(dict(
        label=label, contrast=label, pair_id=pair_id,
        left_id=left_id, right_id=right_id,
        left_fine_relation=left_fine, right_fine_relation=right_fine,
        template=template, contract_relation=left_row['relation'],
    ))


def build_cases():
    cases = []
    pairs = []

    # Within-contract relation distinctions (same contract frame, different fine relation).
    _add_pair(cases, pairs, 'own_vs_keep', 0, 'mira', 'gems', '43',
              None, None,
              ('own', 'owns', 'ownership'),
              ('keep', 'keeps', 'keeping'))
    _add_pair(cases, pairs, 'own_vs_grasp', 0, 'mira', 'gems', '43',
              None, None,
              ('own', 'owns', 'ownership'),
              ('grasp', 'grasps', 'physical_contact'))
    _add_pair(cases, pairs, 'grasp_vs_hold', 0, 'mira', 'gems', '43',
              None, None,
              ('grasp', 'grasps', 'physical_contact'),
              ('hold', 'holds', 'holding'))
    _add_pair(cases, pairs, 'keep_vs_hold', 0, 'mira', 'gems', '43',
              None, None,
              ('keep', 'keeps', 'keeping'),
              ('hold', 'holds', 'holding'))
    _add_pair(cases, pairs, 'contain_vs_store', 8, 'cask', 'beans', '47',
              None, None,
              ('contain', 'contains', 'containment'),
              ('store', 'stores', 'storage'))
    _add_pair(cases, pairs, 'contain_vs_house', 8, 'cask', 'beans', '47',
              None, None,
              ('contain', 'contains', 'containment'),
              ('house', 'houses', 'housing'))
    _add_pair(cases, pairs, 'contain_vs_enclose', 8, 'cask', 'beans', '47',
              None, None,
              ('contain', 'contains', 'containment'),
              ('enclose', 'encloses', 'enclosure'))

    # In-contract controls (fresh entities/constraints/OOV/inflection).
    controls = [
        ('seen_control', 0, 'alice', 'books', '7', None, None,
         'have', 'has', 'general_possession', 'has'),
        ('seen_control', 8, 'jar', 'pens', '8', None, None,
         'contain', 'contains', 'containment', 'contains'),
        ('unseen_control', 0, 'mira', 'gems', '43', None, None,
         'have', 'has', 'general_possession', 'has'),
        ('unseen_control', 8, 'cask', 'beans', '47', None, None,
         'contain', 'contains', 'containment', 'contains'),
        ('unseen_control', 14, None, 'beads', '53', 'cask', None,
         'contain', 'contains', 'containment', 'contains'),
        ('unseen_control', 16, None, 'gems', '43', 'cask', 'ivory',
         'contain', 'contains', 'containment', 'contains'),
        ('oov_control', 0, 'mira', 'gems', '43', None, None,
         'grasp', 'grasps', 'physical_contact', 'grasps'),
        ('inflection_control', 8, 'cask', 'beans', '47', None, None,
         'store', 'stores', 'storage', 'stores'),
    ]
    for idx, (cat, t, o, i, q, ty, co, bv, tv, fine, verb) in enumerate(controls, 1):
        _add(cases, cat, f'control_{idx:02d}',
             _row(t, o, i, q, ty, co, bv, tv), fine, verb)
    return cases, pairs
