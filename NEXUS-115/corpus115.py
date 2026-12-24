"""NEXUS-115 open-predicate corpus.

Isolates predicate/morphology generalization:
- role and constraint vocabularies are the known study vocabularies in all splits,
  so argument masking remains exact;
- study contains base forms keep/store/house in non-third-person templates;
- dev/exam use unseen third-person forms keeps/stores/houses whose stems were
  seen only in base forms;
- shifted factor split keeps all @which_entity factor combinations in study and
  holds out (@statement, @containment, @there_in, @negative).
"""

from itertools import product
import random

import corpus113

INTENTS = corpus113.INTENTS
RELATIONS = corpus113.RELATIONS
STRUCTURES = corpus113.STRUCTURES
POLARITIES = corpus113.POLARITIES
CONSTRAINT_ATTRIBUTES = corpus113.CONSTRAINT_ATTRIBUTES
TEMPLATES = corpus113.TEMPLATES113
ENTITIES = corpus113.ENTITIES113['study']
combo = corpus113.combo
HELD_OUT = ('@statement', '@containment', '@there_in', '@negative')

NO_VERB_TEMPLATES = frozenset((2, 3, 10, 11))
THIRD_TEMPLATES = frozenset((0, 6, 8, 14, 16, 18))
STUDY_VERBS = {
    '@possession': {'third': ('has', 'owns', 'possesses'),
                    'base': ('have', 'own', 'possess', 'keep')},
    '@containment': {'third': ('contains', 'holds'),
                     'base': ('contain', 'hold', 'store', 'house')},
}
EVAL_VERBS = {
    '@possession': {'third': ('keeps',),
                    'base': ('have', 'own', 'possess', 'keep')},
    '@containment': {'third': ('stores', 'houses'),
                     'base': ('contain', 'hold', 'store', 'house')},
}
STUDY_PAIR_GROUPS = ((0, 1), (2, 3), (4, 5), (6, 7), (8, 9), (12, 13),
                     (14, 15), (16, 17), (18, 19))
STUDY_SINGLETONS = (10,)
EXTRA_STUDY_TEMPLATES = (1, 5, 7, 9, 13, 15, 17, 19)
PAIRS_PER_GROUP = 16
PER_TEMPLATE = 8
EXTRA_PER_TEMPLATE = 8


def _verbs_for(split, relation, template_index):
    if template_index in NO_VERB_TEMPLATES:
        return ('',)
    table = STUDY_VERBS if split == 'study' else EVAL_VERBS
    form = 'third' if template_index in THIRD_TEMPLATES else 'base'
    return table[relation][form]


def _predicate_class(split, template_index):
    if template_index in NO_VERB_TEMPLATES:
        return 'no_verb'
    if split != 'study' and template_index in THIRD_TEMPLATES:
        return 'unseen_inflection'
    return 'seen_form'


def _row(split, template_index, owner, item, quantity,
         type_token, color_token, verb):
    row = corpus113._make_row(template_index, ENTITIES, owner, item, quantity,
                              type_token, color_token, verb)
    row['predicate_class'] = _predicate_class(split, template_index)
    return row


def _pools(template_index):
    relation, intent, structure, polarity, pattern, colored = TEMPLATES[template_index]
    if structure == '@which_entity':
        types = (ENTITIES['possession_types'] if relation == '@possession'
                 else ENTITIES['containment_types'])
    else:
        types = (None,)
    colors = ENTITIES['colors'] if colored else (None,)
    owners = (ENTITIES['possession_owners'] if relation == '@possession'
              else ENTITIES['containment_owners'])
    return owners, types, colors, ENTITIES['items'], ENTITIES['quantities']


def _all_rows_for_template(split, template_index, seed):
    relation, intent, structure, polarity, pattern, colored = TEMPLATES[template_index]
    owners, types, colors, items, quantities = _pools(template_index)
    verbs = _verbs_for(split, relation, template_index)
    rng = random.Random(seed + template_index)
    rows, seen = [], set()
    for owner, type_token, color_token, item, quantity, verb in product(
            owners, types, colors, items, quantities, verbs):
        row = _row(split, template_index, owner, item, quantity,
                   type_token, color_token, verb)
        key = (corpus113.schema_key(row), row['text'])
        if key in seen:
            continue
        seen.add(key)
        rows.append(row)
    rng.shuffle(rows)
    return rows


def _matched_pairs(pos_template, neg_template, count, seed):
    pos_spec = TEMPLATES[pos_template]
    neg_spec = TEMPLATES[neg_template]
    if pos_spec[:3] != neg_spec[:3]:
        raise ValueError('Pair templates do not share non-polarity factors')
    owners, types, colors, items, quantities = _pools(pos_template)
    pos_verbs = _verbs_for('study', pos_spec[0], pos_template)
    neg_verbs = _verbs_for('study', neg_spec[0], neg_template)
    limit = min(len(pos_verbs), len(neg_verbs))
    rng = random.Random(seed + pos_template * 100 + neg_template)
    pairs, seen = [], set()
    for owner, type_token, color_token, item, quantity, verb_index in product(
            owners, types, colors, items, quantities, range(limit)):
        pos_row = _row('study', pos_template, owner, item, quantity,
                       type_token, color_token, pos_verbs[verb_index])
        neg_row = _row('study', neg_template, owner, item, quantity,
                       type_token, color_token, neg_verbs[verb_index])
        key = (corpus113.schema_key(pos_row), pos_row['text'],
               corpus113.schema_key(neg_row), neg_row['text'])
        if key in seen:
            continue
        seen.add(key)
        pairs.append((pos_row, neg_row))
    if len(pairs) < count:
        raise ValueError(f'Not enough pairs for {pos_template}/{neg_template}')
    rng.shuffle(pairs)
    return pairs[:count]


def _study_rows():
    rows = []
    pair_id = 0
    for pos_template, neg_template in STUDY_PAIR_GROUPS:
        pairs = _matched_pairs(pos_template, neg_template, PAIRS_PER_GROUP, 115200)
        for pos_row, neg_row in pairs:
            rows.append(dict(pos_row, pair_id=pair_id))
            rows.append(dict(neg_row, pair_id=pair_id))
            pair_id += 1
    for template_index in STUDY_SINGLETONS:
        candidates = _all_rows_for_template('study', template_index, 115300)
        if len(candidates) < PAIRS_PER_GROUP:
            raise ValueError(f'Not enough singleton rows for template {template_index}')
        rows.extend(candidates[:PAIRS_PER_GROUP])
    surfaced = {row['text'] for row in rows}
    for offset, template_index in enumerate(EXTRA_STUDY_TEMPLATES):
        candidates = _all_rows_for_template('study', template_index, 115400 + offset)
        added = 0
        for candidate in candidates:
            if candidate['text'] in surfaced:
                continue
            surfaced.add(candidate['text'])
            rows.append(candidate)
            added += 1
            if added == EXTRA_PER_TEMPLATE:
                break
        if added != EXTRA_PER_TEMPLATE:
            raise ValueError(f'Could not add extra predicate rows for template {template_index}')
    rng = random.Random(115202)
    rng.shuffle(rows)
    return rows


def _fresh_rows(split, count_per_template, seed, excluded_surfaces):
    rows = []
    used = set(excluded_surfaces)
    for template_index in range(len(TEMPLATES)):
        candidates = _all_rows_for_template(split, template_index, seed)
        added = 0
        for candidate in candidates:
            if candidate['text'] in used:
                continue
            used.add(candidate['text'])
            rows.append(candidate)
            added += 1
            if added == count_per_template:
                break
        if added != count_per_template:
            raise ValueError(f'Not enough {split} rows for template {template_index}')
    return rows, used


def build():
    study = _study_rows()
    study_surfaces = {row['text'] for row in study}
    development, used = _fresh_rows('development', PER_TEMPLATE, 115102,
                                    study_surfaces)
    exam, _ = _fresh_rows('exam', PER_TEMPLATE, 115103, used)
    return dict(study=study, development=development, exam=exam)
