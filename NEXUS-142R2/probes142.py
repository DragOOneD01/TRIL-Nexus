"""NEXUS-142R2 progressive evidence probes (fixed data).

R2 fix: `maves-obs-1` has initial 7 + quantity 2 = observed final 9 (was
mistakenly 10), so the cumulative stage-2 evidence confirms add({gets,receives})
as intended and stage-3 contradictory evidence retracts that provisional commit.

Unknown verbs receive evidence incrementally:
- `maves`: stages 0..3 demonstrate underdetermined -> add({gets,receives})
  -> confirmed add -> contradictory observation retracts provisional commitment;
- `vorns`: stages 1..3 demonstrate consistent decrease({eats,loses});
- `zaps`: immediate inconsistent observation -> no commitment.

Expected stage outcomes and query answers are evaluator-only and never stored
in the progressive journal.
"""


def init(owner, item, attribute, quantity):
    return dict(op='init', owner=owner, item=item, attribute=attribute,
                quantity=quantity)


def objective(op, owner, item, attribute, quantity=None):
    result = dict(op=op, owner=owner, item=item, attribute=attribute)
    if quantity is not None:
        result['quantity'] = int(quantity)
    return result


def build_streams():
    all_space = sorted(('gets', 'receives', 'loses', 'eats'))
    return [
        dict(
            id='maves', surface='maves',
            observations=[
                dict(
                    id='maves-obs-0',
                    action_text='aster maves 3 red apples.',
                    initial_world=[init('aster', 'apples', 'red', 5)],
                    observed_final=8,
                    initial_text='aster initially has 5 red apples.',
                    final_text='aster now has 8 red apples.'),
                dict(
                    id='maves-obs-1',
                    action_text='mira maves 2 blue boxes.',
                    initial_world=[init('mira', 'boxes', 'blue', 7)],
                    observed_final=9,
                    initial_text='mira initially has 7 blue boxes.',
                    final_text='mira now has 9 blue boxes.'),
                dict(
                    id='maves-obs-2',
                    action_text='aster maves 3 red apples.',
                    initial_world=[init('aster', 'apples', 'red', 9)],
                    observed_final=6,
                    initial_text='aster initially has 9 red apples.',
                    final_text='aster now has 6 red apples.'),
            ],
            stages=[
                dict(
                    id='maves-stage-0', count=0,
                    expected_status='underdetermined',
                    expected_effects=[], expected_surfaces=all_space,
                    expected_committed=False, expected_retracted=False),
                dict(
                    id='maves-stage-1', count=1,
                    expected_status='effect_resolved',
                    expected_effects=['add'],
                    expected_surfaces=['gets', 'receives'],
                    expected_committed=True, expected_retracted=False),
                dict(
                    id='maves-stage-2', count=2,
                    expected_status='effect_resolved',
                    expected_effects=['add'],
                    expected_surfaces=['gets', 'receives'],
                    expected_committed=True, expected_retracted=False),
                dict(
                    id='maves-stage-3', count=3,
                    expected_status='inconsistent',
                    expected_effects=[], expected_surfaces=[],
                    expected_committed=False, expected_retracted=True),
            ]),
        dict(
            id='vorns', surface='vorns',
            observations=[
                dict(
                    id='vorns-obs-0',
                    action_text='aster vorns 2 red pens.',
                    initial_world=[init('aster', 'pens', 'red', 9)],
                    observed_final=7,
                    initial_text='aster initially has 9 red pens.',
                    final_text='aster now has 7 red pens.'),
                dict(
                    id='vorns-obs-1',
                    action_text='mira vorns 3 green bags.',
                    initial_world=[init('mira', 'bags', 'green', 10)],
                    observed_final=7,
                    initial_text='mira initially has 10 green bags.',
                    final_text='mira now has 7 green bags.'),
                dict(
                    id='vorns-obs-2',
                    action_text='aster vorns 4 blue cups.',
                    initial_world=[init('aster', 'cups', 'blue', 8)],
                    observed_final=4,
                    initial_text='aster initially has 8 blue cups.',
                    final_text='aster now has 4 blue cups.'),
            ],
            stages=[
                dict(
                    id='vorns-stage-1', count=1,
                    expected_status='effect_resolved',
                    expected_effects=['sub'],
                    expected_surfaces=['eats', 'loses'],
                    expected_committed=True, expected_retracted=False),
                dict(
                    id='vorns-stage-2', count=2,
                    expected_status='effect_resolved',
                    expected_effects=['sub'],
                    expected_surfaces=['eats', 'loses'],
                    expected_committed=True, expected_retracted=False),
                dict(
                    id='vorns-stage-3', count=3,
                    expected_status='effect_resolved',
                    expected_effects=['sub'],
                    expected_surfaces=['eats', 'loses'],
                    expected_committed=True, expected_retracted=False),
            ]),
        dict(
            id='zaps', surface='zaps',
            observations=[
                dict(
                    id='zaps-obs-0',
                    action_text='aster zaps 3 red apples.',
                    initial_world=[init('aster', 'apples', 'red', 5)],
                    observed_final=9,
                    initial_text='aster initially has 5 red apples.',
                    final_text='aster now has 9 red apples.'),
            ],
            stages=[
                dict(
                    id='zaps-stage-1', count=1,
                    expected_status='inconsistent',
                    expected_effects=[], expected_surfaces=[],
                    expected_committed=False, expected_retracted=False),
            ]),
    ]


def build_query_probes():
    return [
        dict(
            id='q-maves-provisional',
            category='maves_before_contradiction',
            action_surface='maves',
            action_text='john maves 6 green cups.',
            initial_world=[init('john', 'cups', 'green', 4)],
            query_text='how many green cups does john have left?',
            expected_action_objective=objective(
                'add', 'john', 'cups', 'green', 6),
            expected_query_objective=objective(
                'current', 'john', 'cups', 'green'),
            expected_answer=10),
        dict(
            id='q-vorns-pens',
            category='vorns_after_three_stages',
            action_surface='vorns',
            action_text='john vorns 2 red pens.',
            initial_world=[init('john', 'pens', 'red', 9)],
            query_text='how many red pens does john have left?',
            expected_action_objective=objective(
                'sub', 'john', 'pens', 'red', 2),
            expected_query_objective=objective(
                'current', 'john', 'pens', 'red'),
            expected_answer=7),
        dict(
            id='q-vorns-initial',
            category='vorns_initial_query',
            action_surface='vorns',
            action_text='aster vorns 3 green bags.',
            initial_world=[init('aster', 'bags', 'green', 8)],
            query_text='how many green bags did aster have initially?',
            expected_action_objective=objective(
                'sub', 'aster', 'bags', 'green', 3),
            expected_query_objective=objective(
                'initial', 'aster', 'bags', 'green'),
            expected_answer=8),
        dict(
            id='q-vorns-apples',
            category='vorns_unseen_combination',
            action_surface='vorns',
            action_text='aster vorns 2 red apples.',
            initial_world=[init('aster', 'apples', 'red', 6)],
            query_text='how many red apples does aster have left?',
            expected_action_objective=objective(
                'sub', 'aster', 'apples', 'red', 2),
            expected_query_objective=objective(
                'current', 'aster', 'apples', 'red'),
            expected_answer=4),
    ]
