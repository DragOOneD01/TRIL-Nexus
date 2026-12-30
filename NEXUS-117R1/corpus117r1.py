"""NEXUS-117R1 hierarchical type curriculum corpus.

Extends the NEXUS-115/113 Semantic Contract v2 synthetic domain with explicit
container / person / animal type categories and fruit / object item categories.
The same 20 factorized templates and held-out factor combination are retained,
so NEXUS-117R1 can be compared directly with the NEXUS-115 baseline and with the
NEXUS-117 revision that failed only at post-step metric selection.

Revision fix: development/exam sampling uses category-balanced order, so both
item categories and all queried-entity type categories are exercised instead
of only the first subtype slice of each pool.

Rows carry two auxiliary supervision fields:
    type_category: @container, @person, @animal or @none
    item_category: @fruit or @object
These labels are curriculum supervision only; they are not a runtime lookup
table.  The model must learn them from raw token features in the same compact
128x2 transducer.
"""

from itertools import product
import random

import corpus113
import corpus115

INTENTS = corpus115.INTENTS
RELATIONS = corpus115.RELATIONS
STRUCTURES = corpus115.STRUCTURES
POLARITIES = corpus115.POLARITIES
CONSTRAINT_ATTRIBUTES = corpus115.CONSTRAINT_ATTRIBUTES
TEMPLATES = corpus115.TEMPLATES
NO_VERB_TEMPLATES = corpus115.NO_VERB_TEMPLATES
THIRD_TEMPLATES = corpus115.THIRD_TEMPLATES
STUDY_VERBS = corpus115.STUDY_VERBS
EVAL_VERBS = corpus115.EVAL_VERBS
STUDY_PAIR_GROUPS = corpus115.STUDY_PAIR_GROUPS
STUDY_SINGLETONS = corpus115.STUDY_SINGLETONS
EXTRA_STUDY_TEMPLATES = corpus115.EXTRA_STUDY_TEMPLATES
HELD_OUT = corpus115.HELD_OUT
combo = corpus115.combo

TYPE_CATEGORIES = (
    ('@container', '@container'),
    ('@person', '@person'),
    ('@animal', '@animal'),
    ('@none', '@none'),
)
TYPE_CATEGORY_LABELS = tuple(label for label, _ in TYPE_CATEGORIES)
ITEM_CATEGORY_LABELS = ('@fruit', '@object')

POSSESSION_OWNERS = (
    'alice', 'bob', 'carol', 'david', 'emma', 'frank', 'grace', 'henry',
    'irene', 'jack', 'karen', 'liam', 'mia',
)
CONTAINMENT_OWNERS = (
    'box', 'bag', 'basket', 'jar', 'crate', 'shelf', 'locker', 'chest',
    'barrel', 'can', 'bin', 'case', 'drawer',
)
POSSESSION_TYPES = (
    ('person', '@person'), ('worker', '@person'), ('child', '@person'),
    ('student', '@person'), ('farmer', '@person'), ('clerk', '@person'),
    ('driver', '@person'), ('doctor', '@person'), ('nurse', '@person'),
    ('cat', '@animal'), ('dog', '@animal'), ('bird', '@animal'),
    ('horse', '@animal'), ('rabbit', '@animal'),
)
CONTAINMENT_TYPES = (
    ('box', '@container'), ('bag', '@container'), ('basket', '@container'),
    ('jar', '@container'), ('crate', '@container'), ('shelf', '@container'),
    ('locker', '@container'), ('chest', '@container'), ('barrel', '@container'),
    ('can', '@container'), ('bin', '@container'), ('case', '@container'),
    ('drawer', '@container'),
)
ITEMS = (
    ('apples', '@fruit'), ('pears', '@fruit'), ('plums', '@fruit'),
    ('peaches', '@fruit'), ('cherries', '@fruit'), ('bananas', '@fruit'),
    ('oranges', '@fruit'), ('lemons', '@fruit'),
    ('books', '@object'), ('coins', '@object'), ('stones', '@object'),
    ('pens', '@object'), ('cups', '@object'), ('keys', '@object'),
    ('tokens', '@object'), ('seeds', '@object'),
)
COLORS = ('red', 'blue', 'green', 'yellow')
QUANTITIES = tuple(str(i) for i in range(1, 13))

ITEM_CATEGORY = dict(ITEMS)
TYPE_CATEGORY = {}
TYPE_CATEGORY.update(dict(POSSESSION_TYPES))
TYPE_CATEGORY.update(dict(CONTAINMENT_TYPES))


def _balanced_order(pool):
    """Interleave pool entries by category while preserving within-category order.

    This keeps every accepted 6-row development/exam template crossing both
    item categories and, for possession which-entity templates, both person and
    animal queried-entity categories.  The pool is rotated per template so
    different subtypes are exercised across the split.
    """
    order, buckets = [], {}
    for value in pool:
        category = value[1] if isinstance(value, tuple) and len(value) > 1 else None
        if category not in buckets:
            buckets[category] = []
            order.append(category)
        buckets[category].append(value)
    result = []
    position = 0
    while len(result) < len(pool):
        for category in order:
            bucket = buckets[category]
            if position < len(bucket):
                result.append(bucket[position])
        position += 1
    return tuple(result)


ITEM_ORDER = _balanced_order(ITEMS)

PAIRS_PER_GROUP = 12
PER_TEMPLATE = 6
EXTRA_PER_TEMPLATE = 8


def _pools(template_index):
    relation, intent, structure, polarity, pattern, colored = TEMPLATES[template_index]
    if structure == '@which_entity':
        types = POSSESSION_TYPES if relation == '@possession' else CONTAINMENT_TYPES
    else:
        types = ((None, '@none'),)
    owners = POSSESSION_OWNERS if relation == '@possession' else CONTAINMENT_OWNERS
    colors = COLORS if colored else (None,)
    return owners, types, colors, ITEMS, QUANTITIES


def _verbs_for(split, relation, template_index):
    return corpus115._verbs_for(split, relation, template_index)


def _predicate_class(split, template_index):
    return corpus115._predicate_class(split, template_index)


def _row(split, template_index, owner, item, quantity,
         type_token, type_category, color_token, verb):
    relation, intent, structure, polarity, pattern, colored = TEMPLATES[template_index]
    text = pattern.format(
        owner=owner or '', item=item, qty=quantity,
        verb=verb, type=type_token or '', color=color_token or '').lower()
    constraints = {}
    if structure == '@which_entity':
        if type_token is None:
            raise ValueError('which_entity requires a type token')
        constraints['@type'] = type_token
        if colored:
            if color_token is None:
                raise ValueError('colored which_entity requires a color')
            constraints['@color'] = color_token
    if item not in ITEM_CATEGORY:
        raise ValueError(f'Unknown item category for {item!r}')
    return dict(
        text=text,
        intent=intent,
        relation=relation,
        structure=structure,
        polarity=polarity,
        owner='@none' if intent == '@ask_owner' else owner,
        item=item,
        quantity='@none' if intent == '@ask_count' else quantity,
        constraints=constraints,
        type_category=type_category if structure == '@which_entity' else '@none',
        item_category=ITEM_CATEGORY[item],
        predicate_class=_predicate_class(split, template_index),
    )


def _sample_rows(split, template_index, count, seed, excluded_surfaces):
    relation, intent, structure, polarity, pattern, colored = TEMPLATES[template_index]
    owners, types, colors, items, quantities = _pools(template_index)
    types = _balanced_order(types)
    items = ITEM_ORDER
    verbs = _verbs_for(split, relation, template_index)
    rng = random.Random(seed + template_index * 101)
    used = set(excluded_surfaces)
    rows = []
    attempts = 0
    limit = max(1000, count * 500)
    type_offset = (seed + template_index * 3) % len(types)
    item_offset = (seed + template_index * 5) % len(items)
    while len(rows) < count and attempts < limit:
        attempts += 1
        row_index = len(rows)
        owner = rng.choice(owners)
        if len(types) > 1:
            type_token, type_category = types[(type_offset + row_index) % len(types)]
        else:
            type_token, type_category = types[0]
        if structure != '@which_entity':
            type_token, type_category = None, '@none'
        color_token = rng.choice(colors) if colored else None
        item, _ = items[(item_offset + row_index) % len(items)]
        quantity = rng.choice(quantities)
        verb = rng.choice(verbs)
        row = _row(split, template_index, owner, item, quantity,
                   type_token, type_category, color_token, verb)
        if row['text'] in used:
            continue
        used.add(row['text'])
        rows.append(row)
    if len(rows) < count:
        raise ValueError(f'Could not sample {count} unique rows for template {template_index}')
    return rows, used


def _sample_pair(pos_template, neg_template, seed, excluded_surfaces):
    pos_spec = TEMPLATES[pos_template]
    neg_spec = TEMPLATES[neg_template]
    if pos_spec[:3] != neg_spec[:3]:
        raise ValueError('Pair templates do not share non-polarity factors')
    relation = pos_spec[0]
    owners, types, colors, items, quantities = _pools(pos_template)
    pos_verbs = _verbs_for('study', relation, pos_template)
    neg_verbs = _verbs_for('study', relation, neg_template)
    rng = random.Random(seed)
    used = set(excluded_surfaces)
    limit_count = 20000
    for _ in range(limit_count):
        owner = rng.choice(owners)
        type_token, type_category = rng.choice(types) if pos_spec[2] == '@which_entity' else (None, '@none')
        if pos_spec[2] != '@which_entity':
            type_token, type_category = None, '@none'
        color_token = rng.choice(colors) if pos_spec[5] else None
        item, _ = rng.choice(items)
        quantity = rng.choice(quantities)
        pos_verb = rng.choice(pos_verbs)
        neg_verb = rng.choice(neg_verbs)
        pos_row = _row('study', pos_template, owner, item, quantity,
                       type_token, type_category, color_token, pos_verb)
        neg_row = _row('study', neg_template, owner, item, quantity,
                       type_token, type_category, color_token, neg_verb)
        keys = (
            'intent', 'relation', 'structure', 'owner', 'item',
            'quantity', 'constraints', 'type_category', 'item_category',
        )
        if any(pos_row[key] != neg_row[key] for key in keys if key not in ('structure',)):
            # structure is shared by construction; defensive check for roles
            if any(pos_row[key] != neg_row[key] for key in keys
                   if key not in ('structure',)):
                continue
        if pos_row['text'] in used or neg_row['text'] in used or pos_row['text'] == neg_row['text']:
            continue
        used.update((pos_row['text'], neg_row['text']))
        return [pos_row, neg_row], used
    raise ValueError(f'Could not sample pair for templates {pos_template}/{neg_template}')


def _coverage_rows(used, existing):
    """Ensure every study token used by dev/exam is in the study entity lexicon."""
    rows = list(existing)

    def add_unique(factory):
        nonlocal used
        for attempt in range(200):
            row = factory(attempt)
            if row['text'] not in used:
                used.add(row['text'])
                rows.append(row)
                return True
        raise ValueError('Could not create unique coverage row')

    # Every possession owner and containment owner.
    for index, owner in enumerate(POSSESSION_OWNERS):
        def make_owner_row(attempt, owner=owner, index=index):
            item, _ = ITEMS[(index + attempt) % len(ITEMS)]
            qty = QUANTITIES[(index + attempt) % len(QUANTITIES)]
            return _row('study', 0, owner, item, qty, None, '@none', None, 'has')
        add_unique(make_owner_row)
    for index, owner in enumerate(CONTAINMENT_OWNERS):
        def make_container_row(attempt, owner=owner, index=index):
            item, _ = ITEMS[(index + 3 + attempt) % len(ITEMS)]
            qty = QUANTITIES[(index + 2 + attempt) % len(QUANTITIES)]
            return _row('study', 8, owner, item, qty, None, '@none', None, 'holds')
        add_unique(make_container_row)

    # Every queried entity type and both type categories.
    for index, (type_token, type_category) in enumerate(CONTAINMENT_TYPES):
        def make_type_row(attempt, index=index, type_token=type_token,
                          type_category=type_category):
            item, _ = ITEMS[(index + attempt) % len(ITEMS)]
            qty = QUANTITIES[(index + attempt) % len(QUANTITIES)]
            verb = ('contains', 'holds', 'stores', 'houses')[attempt % 4]
            return _row('study', 14, None, item, qty, type_token,
                        type_category, None, verb)
        add_unique(make_type_row)
    for index, (type_token, type_category) in enumerate(POSSESSION_TYPES):
        def make_ptype_row(attempt, index=index, type_token=type_token,
                           type_category=type_category):
            item, _ = ITEMS[(index + 1 + attempt) % len(ITEMS)]
            qty = QUANTITIES[(index + attempt) % len(QUANTITIES)]
            verb = ('has', 'owns', 'possesses')[(index + attempt) % 3]
            return _row('study', 18, None, item, qty, type_token,
                        type_category, None, verb)
        add_unique(make_ptype_row)

    # Every item (fruit/object) and every quantity.
    for index, (item, category) in enumerate(ITEMS):
        def make_item_row(attempt, index=index, item=item):
            owner = POSSESSION_OWNERS[(index + attempt) % len(POSSESSION_OWNERS)]
            qty = QUANTITIES[(index + attempt) % len(QUANTITIES)]
            verb = ('has', 'owns', 'possesses')[(index + attempt) % 3]
            return _row('study', 0, owner, item, qty, None, '@none', None, verb)
        add_unique(make_item_row)
    for index, qty in enumerate(QUANTITIES):
        def make_qty_row(attempt, index=index, qty=qty):
            item, _ = ITEMS[(index + attempt) % len(ITEMS)]
            owner = POSSESSION_OWNERS[(index + 2 + attempt) % len(POSSESSION_OWNERS)]
            verb = ('has', 'owns', 'possesses')[(index + attempt) % 3]
            return _row('study', 0, owner, item, qty, None, '@none', None, verb)
        add_unique(make_qty_row)

    # Every color with containers.
    for index, color in enumerate(COLORS):
        def make_color_row(attempt, index=index, color=color):
            type_token, type_category = CONTAINMENT_TYPES[
                (index + attempt) % len(CONTAINMENT_TYPES)]
            item, _ = ITEMS[(index + attempt) % len(ITEMS)]
            qty = QUANTITIES[(index + attempt) % len(QUANTITIES)]
            return _row('study', 16, None, item, qty, type_token,
                        type_category, color, 'contains')
        add_unique(make_color_row)
    return rows


def _study_rows():
    rows = []
    used = set()
    pair_id = 0
    for offset, (pos_template, neg_template) in enumerate(STUDY_PAIR_GROUPS):
        for index in range(PAIRS_PER_GROUP):
            pair, used = _sample_pair(pos_template, neg_template,
                                      117200 + offset * 1000 + index, used)
            for row in pair:
                rows.append(dict(row, pair_id=pair_id))
            pair_id += 1
    for template_index in STUDY_SINGLETONS:
        added, used = _sample_rows('study', template_index, PAIRS_PER_GROUP,
                                   117300, used)
        rows.extend(added)
    for offset, template_index in enumerate(EXTRA_STUDY_TEMPLATES):
        added, used = _sample_rows('study', template_index,
                                   EXTRA_PER_TEMPLATE, 117400 + offset, used)
        rows.extend(added)
    rows = _coverage_rows(used, rows)
    # Recompute uniqueness after adding coverage rows.
    texts = [row['text'] for row in rows]
    if len(texts) != len(set(texts)):
        raise ValueError('Duplicate study surfaces after coverage')
    rng = random.Random(117202)
    rng.shuffle(rows)
    return rows


def _fresh_rows(split, count_per_template, seed, excluded_surfaces):
    rows = []
    used = set(excluded_surfaces)
    for template_index in range(len(TEMPLATES)):
        added, used = _sample_rows(split, template_index, count_per_template,
                                   seed, used)
        rows.extend(added)
    return rows, used


def build():
    study = _study_rows()
    study_surfaces = {row['text'] for row in study}
    development, used = _fresh_rows('development', PER_TEMPLATE, 117102, study_surfaces)
    exam, _ = _fresh_rows('exam', PER_TEMPLATE, 117103, used)
    return dict(study=study, development=development, exam=exam)
