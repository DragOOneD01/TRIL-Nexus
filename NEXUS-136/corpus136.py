"""NEXUS-136 concept-grounded language acquisition corpus.

The corpus separates:
- concept facts (identity/category/property/contrast/inverse), used to ground
  a learned concept memory;
- language/objective sentences, used to learn lexical associations and native
  inventory objectives.

Concept labels and surfaces are curriculum data, not runtime answer tables.
Study sees every concept word but only a subset of attribute-item combinations;
development and examination use held-out combinations of seen concepts.  Each
sentence row carries a native world and expected native answer/objective for
the sealed evaluator; training code uses only text and target frame labels.
"""

from itertools import product
import random
import re

TOKEN_RE = re.compile(r"[a-z0-9]+(?:['’-][a-z0-9]+)?")


def tokenize(text):
    return TOKEN_RE.findall(str(text).casefold())


OBJECTS = (
    ('obj:apple', 'apples', 'cat:fruit', 'prop:edible'),
    ('obj:pear', 'pears', 'cat:fruit', 'prop:edible'),
    ('obj:box', 'boxes', 'cat:object', 'prop:container'),
    ('obj:bag', 'bags', 'cat:object', 'prop:container'),
    ('obj:pen', 'pens', 'cat:object', 'prop:tool'),
    ('obj:cup', 'cups', 'cat:object', 'prop:container'),
)
ATTRIBUTES = (
    ('attr:red', 'red', 'cat:color'),
    ('attr:green', 'green', 'cat:color'),
    ('attr:blue', 'blue', 'cat:color'),
    ('attr:yellow', 'yellow', 'cat:color'),
)
ACTIONS = (
    ('act:current', 'current', 'cat:temporal_query'),
    ('act:initial', 'initial', 'cat:temporal_query'),
    ('act:add', 'add', 'cat:change'),
    ('act:sub', 'sub', 'cat:change'),
)
TARGET_CONCEPTS = (
    'cat:fruit', 'cat:object', 'cat:color', 'cat:temporal_query',
    'cat:change', 'prop:edible', 'prop:container', 'prop:tool',
)
CONCEPT_IDS = tuple(
    [row[0] for row in OBJECTS] + [row[0] for row in ATTRIBUTES]
    + [row[0] for row in ACTIONS] + list(TARGET_CONCEPTS))
CONCEPT_INDEX = {concept: index for index, concept in enumerate(CONCEPT_IDS)}
OBJECT_SURFACE = {concept: surface for concept, surface, _cat, _prop in OBJECTS}
OBJECT_BY_WORD = {surface: concept for concept, surface, _cat, _prop in OBJECTS}
ATTRIBUTE_SURFACE = {concept: surface for concept, surface, _cat in ATTRIBUTES}
ATTRIBUTE_BY_WORD = {surface: concept for concept, surface, _cat in ATTRIBUTES}
ACTION_OP = {concept: op for concept, op, _cat in ACTIONS}
OP_ACTION = {op: concept for concept, op, _cat in ACTIONS}
ACTION_BY_WORD = {
    'left': 'act:current',
    'initially': 'act:initial',
    'start': 'act:initial',
    'gets': 'act:add',
    'receives': 'act:add',
    'loses': 'act:sub',
    'eats': 'act:sub',
}

RELATIONS = ('category', 'property', 'contrast', 'inverse')
RELATION_INDEX = {name: index for index, name in enumerate(RELATIONS)}

OWNERS = ('aster', 'bella', 'cyrus', 'dora', 'evan', 'fiona', 'gina', 'hugo')
OTHER_ITEM = {'apples': 'pears', 'pears': 'apples', 'boxes': 'bags',
              'bags': 'boxes', 'pens': 'cups', 'cups': 'pens'}
HELD_OUT_PAIRS = (
    ('green', 'boxes'), ('blue', 'apples'), ('yellow', 'bags'),
    ('green', 'cups'), ('blue', 'pears'), ('red', 'pens'),
)
DEV_PAIRS = HELD_OUT_PAIRS[:3]
EXAM_PAIRS = HELD_OUT_PAIRS[3:]
ATTRIBUTE_NAME = {concept: name for concept, name, _cat in ATTRIBUTES}
OBJECT_NAME = {concept: surface.rstrip('s') if surface.endswith('s') else surface
               for concept, surface, _cat, _prop in OBJECTS}
# Explicit object-name map for surfaces whose plural is not a simple suffix.
OBJECT_NAME.update({'boxes': 'box', 'glasses': 'glass'})
OBJECT_NAME_BY_SURFACE = {
    'apples': 'apple', 'pears': 'pear', 'boxes': 'box',
    'bags': 'bag', 'pens': 'pen', 'cups': 'cup',
}

TEMPLATES = (
    (0, 'current', 1, 'how many {attr} {item} does {owner} have?'),
    (1, 'current', 2, 'how many {attr} {item} does {owner} have left?'),
    (2, 'initial', 1, 'how many {attr} {item} did {owner} have initially?'),
    (3, 'initial', 2, 'how many {attr} {item} did {owner} start with?'),
    (4, 'add', 1, '{owner} gets {qty} {attr} {item}.'),
    (5, 'add', 2, '{owner} receives {qty} {attr} {item}.'),
    (6, 'sub', 1, '{owner} loses {qty} {attr} {item}.'),
    (7, 'sub', 2, '{owner} eats {qty} {attr} {item}.'),
)
QUERY_ACTIONS = ('current', 'initial')
STUDY_PAIRS = tuple(
    (attr, obj) for attr, obj in product(
        [name for name, _s, _c in ATTRIBUTES],
        [surface for _c, surface, _cat, _prop in OBJECTS])
    if (attr, obj) not in HELD_OUT_PAIRS)
QUANTITIES = tuple(str(i) for i in range(1, 13))
CONTROL_TOKENS = (
    '@pad', '@unk', '@start', '@end', '@none',
    *QUANTITIES,
)


def concept_facts():
    facts = []
    for concept, _surface, category, prop in OBJECTS:
        facts.append(dict(concept=concept, relation='category', target=category))
        facts.append(dict(concept=concept, relation='property', target=prop))
    for concept, _surface, category in ATTRIBUTES:
        facts.append(dict(concept=concept, relation='category', target=category))
    for concept, _op, category in ACTIONS:
        facts.append(dict(concept=concept, relation='category', target=category))
    contrasts = (
        ('attr:red', 'attr:green'), ('attr:green', 'attr:blue'),
        ('attr:blue', 'attr:yellow'), ('attr:yellow', 'attr:red'),
        ('obj:apple', 'obj:pear'), ('obj:box', 'obj:bag'),
        ('obj:pen', 'obj:cup'), ('act:current', 'act:initial'),
        ('act:add', 'act:sub'),
    )
    for left, right in contrasts:
        facts.append(dict(concept=left, relation='contrast', target=right))
        facts.append(dict(concept=right, relation='contrast', target=left))
    inverses = (('act:add', 'act:sub'), ('act:sub', 'act:add'))
    for left, right in inverses:
        facts.append(dict(concept=left, relation='inverse', target=right))
    rows = []
    for index, fact in enumerate(facts):
        rows.append(dict(
            id=f'concept-{index:03d}', kind='concept', stage=0,
            concept=fact['concept'], relation=fact['relation'],
            target=fact['target'], text='', tokens=[], token_concepts=[]))
    return rows


def _world_and_answer(action_op, owner, item, attribute, quantity, seed):
    if action_op in QUERY_ACTIONS:
        base = 7 + (seed % 5)
        delta = 1 + ((seed // 5) % 3)
        event_op = 'add' if (seed % 2 == 0) else 'sub'
        if event_op == 'sub' and base <= delta:
            base += delta + 2
        world = [
            dict(op='init', owner=owner, item=item, attribute=attribute,
                 quantity=base),
            dict(op='init', owner=owner, item=OTHER_ITEM[item],
                 attribute=attribute, quantity=3),
            dict(op=event_op, owner=owner, item=item, attribute=attribute,
                 quantity=delta),
        ]
        expected = base + delta if event_op == 'add' else base - delta
        if action_op == 'initial':
            expected = base
        objective = dict(op=action_op, owner=owner, item=item,
                         attribute=attribute)
        return world, objective, expected
    quantity = int(quantity)
    if action_op == 'sub':
        base = quantity + 9
    else:
        base = 5 + quantity
    world = [dict(op='init', owner=owner, item=item, attribute=attribute,
                  quantity=base)]
    expected = base + quantity if action_op == 'add' else base - quantity
    objective = dict(op=action_op, owner=owner, item=item,
                     attribute=attribute, quantity=quantity)
    return world, objective, expected


def _sentence_row(row_id, template_index, action_op, stage, pattern,
                  attr_name, object_surface, owner, quantity, seed):
    attribute = attr_name
    item_concept = OBJECT_BY_WORD[object_surface]
    attribute_concept = ATTRIBUTE_BY_WORD[attr_name]
    action_concept = OP_ACTION[action_op]
    text = pattern.format(
        owner=owner, item=object_surface, attr=attribute,
        qty=quantity if quantity is not None else '').lower()
    tokens = tokenize(text)
    token_concepts = []
    for token in tokens:
        if token == object_surface:
            token_concepts.append(item_concept)
        elif token == attr_name:
            token_concepts.append(attribute_concept)
        elif token in ACTION_BY_WORD:
            token_concepts.append(ACTION_BY_WORD[token])
        else:
            token_concepts.append(None)
    world, objective, expected = _world_and_answer(
        action_op, owner, object_surface, attribute, quantity, seed)
    return dict(
        id=row_id, kind='sentence', stage=stage,
        template=template_index, text=text, tokens=tokens,
        token_concepts=token_concepts,
        action_concept=action_concept,
        item_concept=item_concept,
        attribute_concept=attribute_concept,
        owner=owner,
        item=object_surface,
        attribute=attribute,
        quantity=(None if quantity is None else int(quantity)),
        expected_objective=objective,
        expected_answer=expected,
        world=world,
    )


def _sentence_rows(pairs, seeds, templates, count_per_template_pair):
    rows, seen = [], set()
    for template_index, action_op, stage, pattern in templates:
        for pair_index, (attr_name, object_surface) in enumerate(pairs):
            added = 0
            attempt = 0
            while added < count_per_template_pair and attempt < count_per_template_pair * 8:
                seed = seeds + template_index * 1009 + pair_index * 37 + attempt
                owner = OWNERS[(template_index * 3 + pair_index + attempt) % len(OWNERS)]
                if action_op in QUERY_ACTIONS:
                    quantity = None
                else:
                    quantity = QUANTITIES[(template_index + pair_index * 2 + attempt * 3)
                                          % len(QUANTITIES)]
                row_id = f's{seed}-{template_index}-{pair_index}-{attempt}'
                row = _sentence_row(
                    row_id, template_index, action_op, stage, pattern,
                    attr_name, object_surface, owner, quantity, seed)
                attempt += 1
                if row['text'] in seen:
                    continue
                seen.add(row['text'])
                rows.append(row)
                added += 1
            if added != count_per_template_pair:
                raise ValueError('Could not create enough sentence rows')
    return rows


def build():
    study = concept_facts()
    study += _sentence_rows(STUDY_PAIRS, 136101, TEMPLATES, 2)
    development = _sentence_rows(DEV_PAIRS, 136201, TEMPLATES, 4)
    exam = _sentence_rows(EXAM_PAIRS, 136301, TEMPLATES, 4)
    return dict(study=study, development=development, exam=exam)
