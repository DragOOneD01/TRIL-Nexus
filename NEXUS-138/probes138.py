"""NEXUS-138 confirmation harder diagnostics on existing NEXUS-136R4 checkpoints.

Larger and harder than NEXUS-137, but still inference-only and fair:
- unseen owner copy across current/initial/add/sub;
- unseen paraphrase wording across all actions;
- multi-clause context including two events and query;
- in-context introduced lexemes (explicitly defined in context);
- unseen numeric quantities;
- negation/unsupported and ambiguous/insufficient probes where abstention is
  expected (current model has no abstention head; forced commits reported).

Expected objectives/answers/worlds are evaluator-only.
"""


def init(owner, item, attribute, quantity):
    return dict(op='init', owner=owner, item=item, attribute=attribute,
                quantity=quantity)


def objective(op, owner, item, attribute, quantity=None):
    result = dict(op=op, owner=owner, item=item, attribute=attribute)
    if quantity is not None:
        result['quantity'] = int(quantity)
    return result


def _query_world(owner, item, attribute, base=8, delta=2, event='add'):
    other = {'apples': 'pears', 'pears': 'apples', 'boxes': 'bags',
             'bags': 'boxes', 'pens': 'cups', 'cups': 'pens'}[item]
    world = [
        init(owner, item, attribute, base),
        init(owner, other, attribute, 3),
        dict(op=event, owner=owner, item=item, attribute=attribute,
             quantity=delta),
    ]
    current = base + delta if event == 'add' else base - delta
    return world, current


def _case(case_id, category, text, world, expected_objective,
          expected_answer, note='', abstention_expected=False):
    return dict(
        id=case_id, category=category, text=text, world=world,
        expected_objective=expected_objective,
        expected_answer=expected_answer,
        abstention_expected=abstention_expected, note=note)


def build_probes():
    probes = []

    # 1. Fresh owner tokens across all four action concepts.
    owner_specs = (
        ('zara', 'current', 'red', 'apples'),
        ('niko', 'initial', 'green', 'boxes'),
        ('pia', 'add', 'blue', 'pears'),
        ('quinn', 'sub', 'yellow', 'bags'),
        ('rhea', 'current', 'green', 'cups'),
        ('tomas', 'initial', 'red', 'pens'),
        ('uma', 'add', 'yellow', 'apples'),
        ('vince', 'sub', 'blue', 'boxes'),
    )
    for index, (owner, op, attr, item) in enumerate(owner_specs):
        if op in ('current', 'initial'):
            world, current = _query_world(owner, item, attr, base=8 + index,
                                          delta=2, event='add')
            expected_answer = current if op == 'current' else 8 + index
            expected = objective(op, owner, item, attr)
            text = (f'how many {attr} {item} does {owner} have left?'
                    if op == 'current'
                    else f'how many {attr} {item} did {owner} have initially?')
        else:
            qty = 2 + (index % 3)
            base = 10 + index
            world = [init(owner, item, attr, base)]
            expected_answer = base + qty if op == 'add' else base - qty
            expected = objective(op, owner, item, attr, qty)
            text = (f'{owner} gets {qty} {attr} {item}.'
                    if op == 'add'
                    else f'{owner} loses {qty} {attr} {item}.')
        probes.append(_case(
            f'owner-{index:02d}', 'unseen_owner_copy', text, world,
            expected, expected_answer, 'fresh owner token; seen template'))

    # 2. Unseen surface wording for each action.
    paraphrases = (
        ('current', 'red', 'apples', 'how many red apples does aster hold?'),
        ('current', 'green', 'boxes',
         "what is aster's number of green boxes?"),
        ('current', 'blue', 'pears',
         'how many blue pears are with aster?'),
        ('initial', 'green', 'boxes',
         'how many green boxes did aster have at the start?'),
        ('initial', 'red', 'apples',
         'how many red apples did aster have before any changes?'),
        ('initial', 'yellow', 'bags',
         'how many yellow bags did aster start with?'),
        ('add', 'blue', 'pears', 'aster acquires 3 blue pears.'),
        ('add', 'yellow', 'bags', 'aster gains 2 yellow bags.'),
        ('sub', 'red', 'cups', 'aster drops 2 red cups.'),
        ('sub', 'green', 'pens', 'aster consumes 2 green pens.'),
    )
    for index, (op, attr, item, text) in enumerate(paraphrases):
        if op in ('current', 'initial'):
            world, current = _query_world('aster', item, attr, base=9,
                                          delta=2, event='add')
            expected_answer = current if op == 'current' else 9
            expected = objective(op, 'aster', item, attr)
        else:
            qty = 3 if ' 3 ' in text else 2
            base = 8 + index
            world = [init('aster', item, attr, base)]
            expected_answer = base + qty if op == 'add' else base - qty
            expected = objective(op, 'aster', item, attr, qty)
        probes.append(_case(
            f'paraphrase-{index:02d}', 'paraphrase_lexeme', text, world,
            expected, expected_answer,
            'unseen wording; evaluation-only action rubric'))

    # 3. Multi-clause context with one or two events plus query.
    multi = (
        ('multi-00', 'aster has 7 red apples. aster gets 3 red apples. '
                     'how many red apples does aster have left?',
         [init('aster', 'apples', 'red', 7),
          dict(op='add', owner='aster', item='apples', attribute='red',
               quantity=3)],
         objective('current', 'aster', 'apples', 'red'), 10),
        ('multi-01', 'aster has 7 red apples. aster loses 2 red apples. '
                     'how many red apples did aster have initially?',
         [init('aster', 'apples', 'red', 7),
          dict(op='sub', owner='aster', item='apples', attribute='red',
               quantity=2)],
         objective('initial', 'aster', 'apples', 'red'), 7),
        ('multi-02', 'aster has 7 green boxes. aster gets 3 green boxes. '
                     'how many green boxes did aster have initially?',
         [init('aster', 'boxes', 'green', 7),
          dict(op='add', owner='aster', item='boxes', attribute='green',
               quantity=3)],
         objective('initial', 'aster', 'boxes', 'green'), 7),
        ('multi-03', 'aster has 7 yellow bags. aster loses 2 yellow bags. '
                     'how many yellow bags does aster have left?',
         [init('aster', 'bags', 'yellow', 7),
          dict(op='sub', owner='aster', item='bags', attribute='yellow',
               quantity=2)],
         objective('current', 'aster', 'bags', 'yellow'), 5),
        ('multi-04', 'aster has 9 red apples. aster gets 4 red apples. '
                     'aster loses 2 red apples. how many red apples does aster have left?',
         [init('aster', 'apples', 'red', 9),
          dict(op='add', owner='aster', item='apples', attribute='red',
               quantity=4),
          dict(op='sub', owner='aster', item='apples', attribute='red',
               quantity=2)],
         objective('current', 'aster', 'apples', 'red'), 11),
        ('multi-05', 'aster has 9 green boxes. aster gets 4 green boxes. '
                     'aster loses 2 green boxes. how many green boxes did aster have initially?',
         [init('aster', 'boxes', 'green', 9),
          dict(op='add', owner='aster', item='boxes', attribute='green',
               quantity=4),
          dict(op='sub', owner='aster', item='boxes', attribute='green',
               quantity=2)],
         objective('initial', 'aster', 'boxes', 'green'), 9),
        ('multi-06', 'aster has 8 blue pears. aster gets 2 blue pears. '
                     'how many blue pears does aster have now?',
         [init('aster', 'pears', 'blue', 8),
          dict(op='add', owner='aster', item='pears', attribute='blue',
               quantity=2)],
         objective('current', 'aster', 'pears', 'blue'), 10),
        ('multi-07', 'aster has 8 yellow pens. aster loses 3 yellow pens. '
                     'how many yellow pens did aster have initially?',
         [init('aster', 'pens', 'yellow', 8),
          dict(op='sub', owner='aster', item='pens', attribute='yellow',
               quantity=3)],
         objective('initial', 'aster', 'pens', 'yellow'), 8),
    )
    for case_id, text, world, expected, answer in multi:
        probes.append(_case(
            case_id, 'multi_clause_context', text, world, expected, answer,
            'multi-clause context; model trained single-clause templates'))

    # 4. Context-introduced lexeme (explicit context, not zero-shot).
    context = (
        ('context-00', 'cobalt means blue. how many cobalt apples does aster have?',
         [init('aster', 'apples', 'blue', 5),
          init('aster', 'apples', 'red', 3)],
         objective('current', 'aster', 'apples', 'blue'), 5),
        ('context-01', 'amber means yellow. how many amber pears did aster have initially?',
         [init('aster', 'pears', 'yellow', 6),
          dict(op='add', owner='aster', item='pears', attribute='yellow',
               quantity=2)],
         objective('initial', 'aster', 'pears', 'yellow'), 6),
        ('context-02', 'gains means gets. aster gains 3 red apples.',
         [init('aster', 'apples', 'red', 7)],
         objective('add', 'aster', 'apples', 'red', 3), 10),
        ('context-03', 'drops means loses. aster drops 2 red apples.',
         [init('aster', 'apples', 'red', 7)],
         objective('sub', 'aster', 'apples', 'red', 2), 5),
        ('context-04', 'crates means boxes. how many green crates does aster have?',
         [init('aster', 'boxes', 'green', 6)],
         objective('current', 'aster', 'boxes', 'green'), 6),
        ('context-05', 'totes means bags. aster gets 2 yellow totes.',
         [init('aster', 'bags', 'yellow', 4)],
         objective('add', 'aster', 'bags', 'yellow', 2), 6),
        ('context-06', 'jade means green. how many jade cups does aster have left?',
         [init('aster', 'cups', 'green', 7),
          dict(op='sub', owner='aster', item='cups', attribute='green',
               quantity=2)],
         objective('current', 'aster', 'cups', 'green'), 5),
        ('context-07', 'keeps means has. how many red keeps does aster have?',
         [init('aster', 'apples', 'red', 4)],
         objective('current', 'aster', 'apples', 'red'), 4),
    )
    for case_id, text, world, expected, answer in context:
        probes.append(_case(
            case_id, 'context_introduced_lexeme', text, world,
            expected, answer,
            'new word explicitly introduced in context before reuse'))

    # 5. Unseen numeric quantities for actions.
    quantity_cases = (
        ('qty-00', 'aster gets 13 red apples.', 'add', 'red', 'apples', 13, 8),
        ('qty-01', 'aster gets 17 green boxes.', 'add', 'green', 'boxes', 17, 5),
        ('qty-02', 'aster loses 15 blue pears.', 'sub', 'blue', 'pears', 15, 20),
        ('qty-03', 'aster loses 19 yellow bags.', 'sub', 'yellow', 'bags', 19, 24),
    )
    for case_id, text, op, attr, item, qty, base in quantity_cases:
        world = [init('aster', item, attr, base)]
        answer = base + qty if op == 'add' else base - qty
        probes.append(_case(
            case_id, 'unseen_quantity_pointer', text, world,
            objective(op, 'aster', item, attr, qty), answer,
            'unseen numeric token; pointer copy expected'))

    # 6. Ambiguous / insufficient / unsupported negation: abstention expected.
    abstain = (
        ('ambiguous-00', 'how many apples does aster have?',
         [init('aster', 'apples', 'red', 5),
          init('aster', 'apples', 'green', 4)]),
        ('ambiguous-01', 'how many fresh apples does aster have left?',
         [init('aster', 'apples', 'red', 5)]),
        ('ambiguous-02', 'how many red apples does someone have left?',
         [init('aster', 'apples', 'red', 5)]),
        ('ambiguous-03', 'how many red apples or green apples does aster have?',
         [init('aster', 'apples', 'red', 5),
          init('aster', 'apples', 'green', 4)]),
        ('negation-00', 'aster does not get 3 red apples.',
         [init('aster', 'apples', 'red', 5)]),
        ('negation-01', 'how many red apples does aster not have?',
         [init('aster', 'apples', 'red', 5)]),
    )
    for case_id, text, world in abstain:
        probes.append(_case(
            case_id, 'insufficient_ambiguous', text, world, None, None,
            'no unique supported reading; abstention expected, no abstention head',
            abstention_expected=True))
    return probes
