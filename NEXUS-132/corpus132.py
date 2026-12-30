"""NEXUS-132 Semantic Contract v3 corpus: fine-grained relations.

Contract v3 replaces the two coarse v2 relations (@possession/@containment)
with eight explicit relations so that lexical/semantic distinctions are no
longer collapsed into one internal label:

  possession-like: @ownership @keeping @contact @holding
  containment-like: @containment @storage @housing @enclosure

Every v3 template expresses the relation through a predicate verb.  The old
verbless ``there are``/``there in`` templates are intentionally absent because
they cannot encode a fine relation in this contract.  The held-out factor
combination remains one negative queried-container combination:
(@ask_owner, @enclosure, @which_entity, @negative).
"""

from itertools import product
import random
import re

TOKEN_RE = re.compile(r"[a-z0-9]+(?:['’-][a-z0-9]+)?")


def tokenize(text):
    return TOKEN_RE.findall(str(text).casefold())


INTENTS = ('@statement', '@ask_count', '@ask_owner')
RELATIONS = (
    '@ownership', '@keeping', '@contact', '@holding',
    '@containment', '@storage', '@housing', '@enclosure',
)
CONTAINMENT_RELATIONS = ('@containment', '@storage', '@housing', '@enclosure')
POSSESSION_RELATIONS = ('@ownership', '@keeping', '@contact', '@holding')
RELATION_GROUPS = {
    '@ownership': 'possession',
    '@keeping': 'possession',
    '@contact': 'possession',
    '@holding': 'possession',
    '@containment': 'containment',
    '@storage': 'containment',
    '@housing': 'containment',
    '@enclosure': 'containment',
}
STRUCTURES = ('@subject_verb_object', '@how_many_do', '@who_has',
              '@which_entity')
POLARITIES = ('@positive', '@negative')
CONSTRAINT_ATTRIBUTES = ('@type', '@color')
HELD_OUT = ('@ask_owner', '@enclosure', '@which_entity', '@negative')

VERBS = {
    '@ownership': {'base': ('own',), 'third': ('owns',)},
    '@keeping': {'base': ('keep',), 'third': ('keeps',)},
    '@contact': {'base': ('grasp',), 'third': ('grasps',)},
    '@holding': {'base': ('hold',), 'third': ('holds',)},
    '@containment': {'base': ('contain',), 'third': ('contains',)},
    '@storage': {'base': ('store',), 'third': ('stores',)},
    '@housing': {'base': ('house',), 'third': ('houses',)},
    '@enclosure': {'base': ('enclose',), 'third': ('encloses',)},
}

ENTITIES132 = {
    'study': {
        'possession_owners': ('alice', 'bob', 'carol', 'david'),
        'containment_owners': ('box', 'bag', 'basket', 'jar', 'crate', 'shelf'),
        'items': ('apples', 'books', 'coins', 'stones', 'pens', 'cups'),
        'quantities': tuple(str(i) for i in range(1, 9)),
        'possession_types': ('person', 'worker', 'child'),
        'containment_types': ('box', 'bag', 'basket', 'jar', 'crate', 'shelf'),
        'colors': ('red', 'blue'),
    },
    'development': {
        'possession_owners': ('emma', 'frank', 'grace', 'henry'),
        'containment_owners': ('drawer', 'bin', 'case', 'tray', 'bucket', 'bottle'),
        'items': ('oranges', 'keys', 'tokens', 'nails', 'beads', 'plates'),
        'quantities': tuple(str(i) for i in range(9, 17)),
        'possession_types': ('farmer', 'student', 'clerk'),
        'containment_types': ('drawer', 'bin', 'case', 'tray', 'bucket', 'bottle'),
        'colors': ('green', 'yellow'),
    },
    'exam': {
        'possession_owners': ('irene', 'jack', 'karen', 'liam'),
        'containment_owners': ('chest', 'packet', 'barrel', 'can', 'cask', 'urn'),
        'items': ('marbles', 'seeds', 'shells', 'beans', 'rings', 'cards'),
        'quantities': tuple(str(i) for i in range(17, 25)),
        'possession_types': ('driver', 'doctor', 'nurse'),
        'containment_types': ('chest', 'packet', 'barrel', 'can', 'cask', 'urn'),
        'colors': ('black', 'white'),
    },
}
PAIRS_PER_GROUP = 8
PER_TEMPLATE = 8


def _build_templates():
    """Build (relation, intent, structure, polarity, pattern, colored) specs."""
    specs = []
    for relation in RELATIONS:
        group = RELATION_GROUPS[relation]
        if group == 'possession':
            specs.extend([
                (relation, '@statement', '@subject_verb_object', '@positive',
                 '{owner} {verb} {qty} {item}.', False),
                (relation, '@statement', '@subject_verb_object', '@negative',
                 '{owner} does not {verb} {qty} {item}.', False),
                (relation, '@ask_count', '@how_many_do', '@positive',
                 'how many {item} does {owner} {verb}?', False),
                (relation, '@ask_count', '@how_many_do', '@negative',
                 'how many {item} does {owner} not {verb}?', False),
                (relation, '@ask_owner', '@who_has', '@positive',
                 'who {verb} {qty} {item}?', False),
                (relation, '@ask_owner', '@who_has', '@negative',
                 'who does not {verb} {qty} {item}?', False),
            ])
        else:
            specs.extend([
                (relation, '@statement', '@subject_verb_object', '@positive',
                 'the {owner} {verb} {qty} {item}.', False),
                (relation, '@statement', '@subject_verb_object', '@negative',
                 'the {owner} does not {verb} {qty} {item}.', False),
                (relation, '@ask_count', '@how_many_do', '@positive',
                 'how many {item} does the {owner} {verb}?', False),
                (relation, '@ask_count', '@how_many_do', '@negative',
                 'how many {item} does the {owner} not {verb}?', False),
                (relation, '@ask_owner', '@which_entity', '@positive',
                 'which {type} {verb} {qty} {item}?', False),
                (relation, '@ask_owner', '@which_entity', '@negative',
                 'which {type} does not {verb} {qty} {item}?', False),
                (relation, '@ask_owner', '@which_entity', '@positive',
                 'which {color} {type} {verb} {qty} {item}?', True),
                (relation, '@ask_owner', '@which_entity', '@negative',
                 'which {color} {type} does not {verb} {qty} {item}?', True),
            ])
    return tuple(specs)


TEMPLATES = _build_templates()


def template_combo(template_index):
    relation, intent, structure, polarity, _pattern, _colored = \
        TEMPLATES[template_index]
    return (intent, relation, structure, polarity)


def combo(row):
    return (row['intent'], row['relation'], row['structure'], row['polarity'])


def schema_key(row):
    constraints = tuple(sorted((row.get('constraints') or {}).items()))
    return (*combo(row), row['owner'], row['item'], row['quantity'], constraints)


def find_template(relation, intent, structure, polarity, colored=False):
    for index, spec in enumerate(TEMPLATES):
        if (spec[0], spec[1], spec[2], spec[3], spec[5]) == (
                relation, intent, structure, polarity, colored):
            return index
    raise KeyError((relation, intent, structure, polarity, colored))


def _is_held_out_template(template_index):
    return template_combo(template_index) == HELD_OUT


def _study_grouping():
    by_key = {}
    for index, spec in enumerate(TEMPLATES):
        relation, intent, structure, polarity, _pattern, colored = spec
        key = (relation, intent, structure, colored)
        by_key.setdefault(key, {})[polarity] = index
    pairs, singletons, held = [], [], []
    for key in sorted(by_key):
        forms = by_key[key]
        positive = forms.get('@positive')
        negative = forms.get('@negative')
        if positive is not None and negative is not None:
            p_held = _is_held_out_template(positive)
            n_held = _is_held_out_template(negative)
            if p_held or n_held:
                if not p_held:
                    singletons.append(positive)
                if not n_held:
                    singletons.append(negative)
                if p_held:
                    held.append(positive)
                if n_held:
                    held.append(negative)
            else:
                pairs.append((positive, negative))
        else:
            for polarity in ('@positive', '@negative'):
                index = forms.get(polarity)
                if index is None:
                    continue
                if _is_held_out_template(index):
                    held.append(index)
                else:
                    singletons.append(index)
    return tuple(pairs), tuple(sorted(singletons)), tuple(sorted(set(held)))


STUDY_PAIR_GROUPS, STUDY_SINGLETONS, HELD_OUT_TEMPLATES = _study_grouping()


def _verb_form(template_index):
    _relation, _intent, structure, polarity, _pattern, _colored = \
        TEMPLATES[template_index]
    if structure == '@how_many_do' or polarity == '@negative':
        return 'base'
    return 'third'


def _verbs_for(template_index):
    relation = TEMPLATES[template_index][0]
    return VERBS[relation][_verb_form(template_index)]


def _pools(split, template_index):
    entities = ENTITIES132[split]
    relation, _intent, structure, _polarity, _pattern, colored = \
        TEMPLATES[template_index]
    group = RELATION_GROUPS[relation]
    if structure == '@which_entity':
        type_pool = (entities['possession_types'] if group == 'possession'
                     else entities['containment_types'])
    else:
        type_pool = (None,)
    color_pool = entities['colors'] if colored else (None,)
    owners = (entities['possession_owners'] if group == 'possession'
              else entities['containment_owners'])
    return owners, type_pool, color_pool, entities['items'], entities['quantities']


def _make_row(template_index, owner, item, quantity, type_token, color_token,
              verb):
    relation, intent, structure, polarity, pattern, colored = \
        TEMPLATES[template_index]
    qty = str(quantity)
    text = pattern.format(
        owner=owner or '', item=item, qty=qty, verb=verb,
        type=type_token or '', color=color_token or '').lower()
    constraints = {}
    if structure == '@which_entity':
        if type_token is None:
            raise ValueError('which_entity requires a type constraint')
        constraints['@type'] = type_token
        if colored:
            if color_token is None:
                raise ValueError('colored template requires a color constraint')
            constraints['@color'] = color_token
    return dict(
        text=text, intent=intent, relation=relation, structure=structure,
        polarity=polarity,
        owner='@none' if intent == '@ask_owner' else owner,
        item=item,
        quantity='@none' if intent == '@ask_count' else qty,
        constraints=constraints,
        lexical_verb=verb,
        relation_group=RELATION_GROUPS[relation])


def _all_rows_for_template(split, template_index, seed):
    owners, types, colors, items, quantities = _pools(split, template_index)
    verbs = _verbs_for(template_index)
    rng = random.Random(seed + template_index)
    rows, seen = [], set()
    for owner, type_token, color_token, item, quantity, verb in product(
            owners, types, colors, items, quantities, verbs):
        row = _make_row(template_index, owner, item, quantity,
                        type_token, color_token, verb)
        key = schema_key(row) + (row['text'],)
        if key in seen:
            continue
        seen.add(key)
        rows.append(row)
    rng.shuffle(rows)
    return rows


def _matched_pairs(positive_template, negative_template, count, seed):
    pos_spec = TEMPLATES[positive_template]
    neg_spec = TEMPLATES[negative_template]
    if (pos_spec[0], pos_spec[1], pos_spec[2], pos_spec[5]) != (
            neg_spec[0], neg_spec[1], neg_spec[2], neg_spec[5]):
        raise ValueError('Pair templates do not share non-polarity factors')
    if pos_spec[3] != '@positive' or neg_spec[3] != '@negative':
        raise ValueError('Pair templates must be positive then negative')
    owners, types, colors, items, quantities = _pools('study', positive_template)
    pos_verbs = _verbs_for(positive_template)
    neg_verbs = _verbs_for(negative_template)
    limit = min(len(pos_verbs), len(neg_verbs))
    rng = random.Random(seed + positive_template * 100 + negative_template)
    pairs, seen = [], set()
    for owner, type_token, color_token, item, quantity, verb_index in product(
            owners, types, colors, items, quantities, range(limit)):
        pos_row = _make_row(positive_template, owner, item, quantity,
                            type_token, color_token, pos_verbs[verb_index])
        neg_row = _make_row(negative_template, owner, item, quantity,
                            type_token, color_token, neg_verbs[verb_index])
        key = (schema_key(pos_row), pos_row['text'],
               schema_key(neg_row), neg_row['text'])
        if key in seen:
            continue
        seen.add(key)
        pairs.append((pos_row, neg_row))
    if len(pairs) < count:
        raise ValueError(f'Not enough pairs for {positive_template}/{negative_template}')
    rng.shuffle(pairs)
    return pairs[:count]


def _study_rows():
    rows = []
    pair_id = 0
    for positive_template, negative_template in STUDY_PAIR_GROUPS:
        pairs = _matched_pairs(positive_template, negative_template,
                               PAIRS_PER_GROUP, 132200)
        for pos_row, neg_row in pairs:
            rows.append(dict(pos_row, pair_id=pair_id))
            rows.append(dict(neg_row, pair_id=pair_id))
            pair_id += 1
    for template_index in STUDY_SINGLETONS:
        candidates = _all_rows_for_template('study', template_index, 132300)
        if len(candidates) < PAIRS_PER_GROUP:
            raise ValueError(f'Not enough singleton rows for template {template_index}')
        rows.extend(candidates[:PAIRS_PER_GROUP])
    rng = random.Random(132202)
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
    development, used = _fresh_rows('development', PER_TEMPLATE, 132102,
                                    study_surfaces)
    exam, _ = _fresh_rows('exam', PER_TEMPLATE, 132103, used)
    return dict(study=study, development=development, exam=exam)
