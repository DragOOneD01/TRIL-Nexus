"""NEXUS-137 harder diagnostics for existing NEXUS-136R4 checkpoints.

Categories:
- unseen_owner_copy: seen concepts/templates with fresh owner tokens;
- paraphrase_lexeme: unseen action/expression wording for seen actions;
- multi_clause_context: context statement(s) + query in one utterance;
- context_introduced_lexeme: a new word is explicitly introduced in context
  before the query (fair in-context introduction, not zero-shot guessing);
- insufficient_ambiguous: underspecified/ambiguous inputs where justified
  abstention is expected (the current model has no abstention head).

All expected objectives/answers and worlds are evaluator-only.  No training
and no checkpoint modification are involved.
"""


def init(owner, item, attribute, quantity):
    return dict(op='init', owner=owner, item=item, attribute=attribute,
                quantity=quantity)


def objective(op, owner, item, attribute, quantity=None):
    result = dict(op=op, owner=owner, item=item, attribute=attribute)
    if quantity is not None:
        result['quantity'] = int(quantity)
    return result


def _query_world(owner, item, attribute, base=7, delta=2, event='add'):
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

    # 1. Unseen owner tokens, same seen concepts and templates.
    for index, (owner, attr, item) in enumerate((
        ('zara', 'red', 'apples'), ('niko', 'green', 'boxes'),
        ('pia', 'blue', 'pears'), ('quinn', 'yellow', 'bags'),
        ('rhea', 'red', 'cups'), ('tomas', 'green', 'pens'),
    )):
        world, current = _query_world(owner, item, attr, base=7 + index,
                                      delta=2, event='add')
        probes.append(_case(
            f'owner-{index:02d}', 'unseen_owner_copy',
            f'how many {attr} {item} does {owner} have left?',
            world, objective('current', owner, item, attr), current,
            'fresh owner token; expected copy through owner pointer'))

    # 2. Unseen action/expression wording.
    paraphrase = (
        ('current', 'red', 'apples',
         'how many red apples does aster hold?'),
        ('initial', 'green', 'boxes',
         'how many green boxes did aster have at the start?'),
        ('add', 'blue', 'pears',
         'aster acquires 3 blue pears.'),
        ('add', 'yellow', 'bags',
         'aster gains 2 yellow bags.'),
        ('sub', 'red', 'cups',
         'aster drops 2 red cups.'),
        ('sub', 'green', 'pens',
         'aster consumes 2 green pens.'),
    )
    for index, (op, attr, item, text) in enumerate(paraphrase):
        if op in ('current', 'initial'):
            world, current = _query_world('aster', item, attr, base=9,
                                          delta=2, event='add')
            expected_answer = current if op == 'current' else 9
            expected = objective(op, 'aster', item, attr)
        else:
            qty = 3 if ' 3 ' in text else 2
            base = 7 + index
            world = [init('aster', item, attr, base)]
            expected_answer = base + qty if op == 'add' else base - qty
            expected = objective(op, 'aster', item, attr, qty)
        probes.append(_case(
            f'paraphrase-{index:02d}', 'paraphrase_lexeme', text,
            world, expected, expected_answer,
            'unseen action/expression wording; evaluation-only relation rubric'))

    # 3. Context clauses plus query in one utterance.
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
    )
    for case_id, text, world, expected, answer in multi:
        probes.append(_case(
            case_id, 'multi_clause_context', text, world, expected, answer,
            'two clauses; current model trained on single-clause templates'))

    # 4. In-context lexical introduction (fair context, not zero-shot).
    context_cases = (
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
    )
    for case_id, text, world, expected, answer in context_cases:
        probes.append(_case(
            case_id, 'context_introduced_lexeme', text, world,
            expected, answer,
            'new word explicitly introduced in context; reuse after definition'))

    # 5. Ambiguous / insufficient inputs: abstention expected, no single answer.
    ambiguous = (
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
    )
    for case_id, text, world in ambiguous:
        probes.append(_case(
            case_id, 'insufficient_ambiguous', text, world, None, None,
            'no unique reading; justified abstention expected, model has no abstention head',
            abstention_expected=True))
    return probes
