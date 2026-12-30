"""NEXUS-133 fresh transfer probes for the frozen NEXUS-132 contract-v3 model.

Gold frames are scoring-only and never enter parser, mask or realization
inference.  The unseen-verb mapping below is an evaluation/HUMAN-AUDIT rubric,
not an inference synonym dictionary: it is used only to build probe gold rows
and to report whether the frozen model's output preserves the intended fine
relation.  Human semantic labels remain pending.
"""

import corpus132


FRESH = dict(
    possession_owners=('ruth', 'sam', 'tara', 'vera'),
    containment_owners=('locker', 'pouch', 'tote', 'canister', 'cabinet'),
    items=('buttons', 'pencils', 'stamps', 'grapes'),
    quantities=('51', '53', '57', '59'),
    possession_types=('baker', 'grocer', 'weaver'),
    containment_types=('locker', 'pouch', 'tote', 'canister', 'cabinet'),
    colors=('amber', 'teal'),
)

# Evaluation-only rubric for unseen lexical realizations of the same relation.
UNSEEN_VERBS = {
    '@ownership': (('possess', 'possesses'),),
    '@keeping': (('retain', 'retains'), ('preserve', 'preserves')),
    '@contact': (('grip', 'grips'), ('seize', 'seizes')),
    '@holding': (('carry', 'carries'), ('clutch', 'clutches')),
    '@containment': (('include', 'includes'), ('comprise', 'comprises')),
    '@storage': (('stash', 'stashes'), ('deposit', 'deposits')),
    '@housing': (('shelter', 'shelters'), ('accommodate', 'accommodates')),
    '@enclosure': (('surround', 'surrounds'), ('encase', 'encases')),
}


def _owners(relation):
    group = corpus132.RELATION_GROUPS[relation]
    return (FRESH['possession_owners'] if group == 'possession'
            else FRESH['containment_owners'])


def _make(relation, intent, structure, polarity, owner, item, quantity,
          type_token=None, color_token=None, verb=None):
    colored = color_token is not None
    index = corpus132.find_template(relation, intent, structure, polarity,
                                    colored=colored)
    if verb is None:
        verb = corpus132._verbs_for(index)[0]
    row = corpus132._make_row(index, owner, item, quantity,
                              type_token, color_token, verb)
    return row, verb


def _add(cases, case_id, category, text, gold, expected_verb=None,
         pair_id=None, contrast=None, relation=None, note='',
         contract_expected=True):
    cases.append(dict(
        id=case_id,
        source_id=f'133-{case_id}',
        category=category,
        text=text,
        gold=dict(gold) if gold is not None else None,
        relation=(relation if relation is not None
                  else (gold['relation'] if gold is not None else None)),
        expected_verb=expected_verb,
        pair_id=pair_id,
        contrast=contrast,
        contract_expected=contract_expected,
        note=note,
    ))


def _control_cases(cases):
    for index, spec in enumerate(corpus132.TEMPLATES):
        relation, intent, structure, polarity, _pattern, colored = spec
        owners = _owners(relation)
        items = FRESH['items']
        quantities = FRESH['quantities']
        for variant in range(2):
            owner = owners[(index + variant) % len(owners)]
            item = items[(index + variant) % len(items)]
            quantity = quantities[(index + variant) % len(quantities)]
            type_token = (FRESH['containment_types'][(index + variant)
                                                     % len(FRESH['containment_types'])]
                          if structure == '@which_entity' else None)
            color_token = (FRESH['colors'][(index + variant)
                                           % len(FRESH['colors'])]
                           if colored else None)
            row, verb = _make(relation, intent, structure, polarity,
                              owner, item, quantity, type_token, color_token)
            category = ('held_out_combination'
                        if corpus132.combo(row) == corpus132.HELD_OUT
                        else 'in_domain_control')
            _add(cases, f'control_{index:02d}_{variant}', category,
                 row['text'], row, expected_verb=verb,
                 note='canonical v3 template/verb with fresh entities; retained behavior control')


def _unseen_lexeme_cases(cases):
    for relation, verbs in UNSEEN_VERBS.items():
        group = corpus132.RELATION_GROUPS[relation]
        owners = _owners(relation)
        for verb_index, (base, third) in enumerate(verbs):
            specs = (
                ('statement_pos', '@statement', '@subject_verb_object',
                 '@positive', third),
                ('statement_neg', '@statement', '@subject_verb_object',
                 '@negative', base),
                ('ask_count_pos', '@ask_count', '@how_many_do',
                 '@positive', base),
                ('ask_owner_pos', '@ask_owner',
                 '@who_has' if group == 'possession' else '@which_entity',
                 '@positive', third),
            )
            for offset, (label, intent, structure, polarity, verb) in \
                    enumerate(specs):
                owner = owners[(verb_index + offset) % len(owners)]
                item = FRESH['items'][(verb_index + offset) % len(FRESH['items'])]
                quantity = FRESH['quantities'][(verb_index + offset)
                                                % len(FRESH['quantities'])]
                type_token = (FRESH['containment_types'][verb_index
                                                         % len(FRESH['containment_types'])]
                              if structure == '@which_entity' else None)
                row, expected = _make(relation, intent, structure, polarity,
                                      owner, item, quantity,
                                      type_token=type_token, verb=verb)
                _add(cases,
                     f'unseen_{relation[1:]}_{base}_{label}',
                     'unseen_lexeme_same_relation',
                     row['text'], row, expected_verb=expected,
                     note=('unseen predicate lexeme; evaluation-only fine-relation '
                           'rubric; human semantic audit pending'))


def _unseen_contrast_pairs(cases, pairs):
    specs = (
        ('@ownership', '@keeping', 'possess', 'retain', 'possess_vs_retain'),
        ('@contact', '@holding', 'grip', 'carry', 'grip_vs_carry'),
        ('@containment', '@enclosure', 'include', 'surround',
         'include_vs_surround'),
        ('@storage', '@housing', 'stash', 'shelter', 'stash_vs_shelter'),
    )
    third_forms = {
        verb: third for verbs in UNSEEN_VERBS.values()
        for base, third in verbs for verb in (base, third)
    }
    for pair_id, (left_rel, right_rel, left_verb, right_verb, label) in \
            enumerate(specs):
        group = corpus132.RELATION_GROUPS[left_rel]
        owner = _owners(left_rel)[pair_id % len(_owners(left_rel))]
        item = FRESH['items'][pair_id % len(FRESH['items'])]
        quantity = FRESH['quantities'][pair_id % len(FRESH['quantities'])]
        left_row, left_expected = _make(
            left_rel, '@statement', '@subject_verb_object', '@positive',
            owner, item, quantity, verb=third_forms.get(left_verb, left_verb))
        right_row, right_expected = _make(
            right_rel, '@statement', '@subject_verb_object', '@positive',
            owner, item, quantity, verb=third_forms.get(right_verb, right_verb))
        left_id, right_id = f'{label}_left', f'{label}_right'
        _add(cases, left_id, 'unseen_lexeme_contrast_pair', left_row['text'],
             left_row, expected_verb=left_expected, pair_id=pair_id,
             contrast=label, note='same roles/quantity; only unseen fine relation verb differs')
        _add(cases, right_id, 'unseen_lexeme_contrast_pair', right_row['text'],
             right_row, expected_verb=right_expected, pair_id=pair_id,
             contrast=label, note='same roles/quantity; only unseen fine relation verb differs')
        pairs.append(dict(
            label=label, contrast=label, pair_id=pair_id,
            left_id=left_id, right_id=right_id,
            left_relation=left_rel, right_relation=right_rel,
            left_expected_verb=left_expected,
            right_expected_verb=right_expected,
        ))


def _paraphrase_cases(cases):
    for relation in corpus132.RELATIONS:
        group = corpus132.RELATION_GROUPS[relation]
        owner = _owners(relation)[2]
        item = FRESH['items'][2]
        quantity = FRESH['quantities'][2]
        type_token = (FRESH['containment_types'][2]
                      if group == 'containment' else None)
        base, third = corpus132.VERBS[relation]['base'][0], \
            corpus132.VERBS[relation]['third'][0]
        subject = f'the {owner}' if group == 'containment' else owner
        gold_stmt, _ = _make(relation, '@statement', '@subject_verb_object',
                             '@positive', owner, item, quantity,
                             type_token=type_token, verb=third)
        gold_count, _ = _make(relation, '@ask_count', '@how_many_do',
                              '@positive', owner, item, quantity,
                              type_token=type_token, verb=base)
        benign_extra = f'{subject} really {third} {quantity} {item}.'
        benign_trailing = f'{subject} {third} {quantity} {item} today.'
        hard_between = f'{subject} {third} today {quantity} {item}.'
        hard_question = (f'how many {item} does {subject} {base} at most?')
        for label, category, text, gold, expected in (
            ('extra_word', 'paraphrase_benign_extra_word',
             benign_extra, gold_stmt, third),
            ('trailing', 'paraphrase_benign_trailing',
             benign_trailing, gold_stmt, third),
            ('between_verb_qty', 'paraphrase_hard_between_verb_qty',
             hard_between, gold_stmt, third),
            ('question_trailing', 'paraphrase_hard_question_trailing',
             hard_question, gold_count, base),
        ):
            g = dict(gold)
            g['text'] = text
            _add(cases, f'para_{relation[1:]}_{label}', category, text,
                 g, expected_verb=expected,
                 note='canonical verb; surface paraphrase outside NEXUS-132 templates')


def _out_of_contract_cases(cases):
    ambiguity = (
        ('the locker holds 51 buttons.', 'container subject with @holding verb'),
        ('the pouch keeps 53 stamps.', 'container subject with @keeping verb'),
        ('ruth holds 51 grapes.', 'person subject with @holding verb'),
        ('sam keeps 57 pencils.', 'person subject with @keeping verb'),
    )
    for index, (text, note) in enumerate(ambiguity):
        _add(cases, f'ambiguity_{index:02d}', 'ambiguity_out_of_contract',
             text, None, relation=None, contract_expected=False,
             note=f'ambiguous/out-of-contract; {note}; model has no abstention head')
    multi = (
        'ruth owns 51 buttons and the locker contains 53 stamps.',
        'sam keeps 57 pencils and the pouch stores 59 grapes.',
        'tara grasps 51 stamps and the tote houses 53 pencils.',
        'vera holds 57 grapes and the cabinet encloses 59 buttons.',
    )
    for index, text in enumerate(multi):
        _add(cases, f'multi_{index:02d}', 'multi_relation_unsupported',
             text, None, relation=None, contract_expected=False,
             note='two fine relations; contract v3 model emits one frame only')


def build_cases():
    cases, pairs = [], []
    _control_cases(cases)
    _unseen_lexeme_cases(cases)
    _unseen_contrast_pairs(cases, pairs)
    _paraphrase_cases(cases)
    _out_of_contract_cases(cases)
    return cases, pairs
