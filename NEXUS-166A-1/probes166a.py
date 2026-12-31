"""NEXUS-166A-1 probes: native cognitive language grounding stages 1-3.

Stage 1 words -> existing concepts (attribute/item surfaces discovered from
public observation worlds via existing 145B category loop + frozen 136R4 model
+ native VM; HRL planner/Frontier).
Stage 2 expressions -> cognitive relations (new action surfaces vrin/dral
discovered from observed initial state + action utterance -> final quantity;
effect add/sub).
Stage 3 sentences -> state transformations (held-out action+query sentence
combinations verified by native VM), plus contrast/unknown/retracted probes.
All stimuli are newly authored bounded probes; no third-party data.
"""


def init(owner, item, attribute, quantity):
    return dict(op='init', owner=owner, item=item, attribute=attribute,
                quantity=quantity)


def objective(op, owner, item, attribute, quantity=None):
    result = dict(op=op, owner=owner, item=item, attribute=attribute)
    if quantity is not None:
        result['quantity'] = int(quantity)
    return result


def _obs(obs_id, utterance, world, observed):
    return dict(id=obs_id, utterance=utterance, world=world,
                observed=observed)


def build_streams():
    return [
        dict(
            id='zora', surface='zora',
            observations=[
                _obs('zora-obs-0', 'how many zora apples does aster have?',
                     [init('aster', 'apples', 'blue', 5),
                      init('aster', 'apples', 'green', 5),
                      init('aster', 'apples', 'red', 2)], 5),
                _obs('zora-obs-1', 'how many zora apples does aster have?',
                     [init('aster', 'apples', 'blue', 6),
                      init('aster', 'apples', 'green', 2),
                      init('aster', 'apples', 'red', 1)], 6),
                _obs('zora-obs-2', 'how many zora apples does aster have?',
                     [init('aster', 'apples', 'blue', 2),
                      init('aster', 'apples', 'green', 7),
                      init('aster', 'apples', 'red', 1)], 7),
            ],
            stages=[
                dict(id='zora-stage-1', count=1,
                     expected_status='partial', expected_category='attribute',
                     expected_effects=[],
                     expected_surfaces=['blue', 'green'],
                     expected_committed=False, expected_retracted=False),
                dict(id='zora-stage-2', count=2,
                     expected_status='resolved_unique',
                     expected_category='attribute', expected_effects=[],
                     expected_surfaces=['blue'],
                     expected_committed=True, expected_retracted=False),
                dict(id='zora-stage-3', count=3,
                     expected_status='category_unknown',
                     expected_category=None, expected_effects=[],
                     expected_surfaces=[],
                     expected_committed=False, expected_retracted=True),
            ]),
        dict(
            id='dela', surface='dela',
            observations=[
                _obs('dela-obs-0', 'how many blue dela does aster have?',
                     [init('aster', 'boxes', 'blue', 5),
                      init('aster', 'cups', 'blue', 5),
                      init('aster', 'apples', 'blue', 2)], 5),
                _obs('dela-obs-1', 'how many blue dela does aster have?',
                     [init('aster', 'boxes', 'blue', 2),
                      init('aster', 'cups', 'blue', 6),
                      init('aster', 'apples', 'blue', 1)], 6),
                _obs('dela-obs-2', 'how many blue dela does aster have?',
                     [init('aster', 'boxes', 'blue', 1),
                      init('aster', 'cups', 'blue', 4),
                      init('aster', 'apples', 'blue', 1)], 4),
            ],
            stages=[
                dict(id='dela-stage-1', count=1,
                     expected_status='partial', expected_category='item',
                     expected_effects=[], expected_surfaces=['boxes', 'cups'],
                     expected_committed=False, expected_retracted=False),
                dict(id='dela-stage-2', count=2,
                     expected_status='resolved_unique',
                     expected_category='item', expected_effects=[],
                     expected_surfaces=['cups'],
                     expected_committed=True, expected_retracted=False),
                dict(id='dela-stage-3', count=3,
                     expected_status='resolved_unique',
                     expected_category='item', expected_effects=[],
                     expected_surfaces=['cups'],
                     expected_committed=True, expected_retracted=False),
            ]),
        dict(
            id='vrin', surface='vrin',
            observations=[
                _obs('vrin-obs-0', 'aster vrin 3 red apples.',
                     [init('aster', 'apples', 'red', 5)], 8),
                _obs('vrin-obs-1', 'mira vrin 2 blue boxes.',
                     [init('mira', 'boxes', 'blue', 7)], 9),
                _obs('vrin-obs-2', 'aster vrin 4 green bags.',
                     [init('aster', 'bags', 'green', 4)], 8),
            ],
            stages=[
                dict(id='vrin-stage-1', count=1,
                     expected_status='effect_resolved',
                     expected_category='action', expected_effects=['add'],
                     expected_surfaces=['gets', 'receives'],
                     expected_committed=True, expected_retracted=False),
                dict(id='vrin-stage-2', count=2,
                     expected_status='effect_resolved',
                     expected_category='action', expected_effects=['add'],
                     expected_surfaces=['gets', 'receives'],
                     expected_committed=True, expected_retracted=False),
                dict(id='vrin-stage-3', count=3,
                     expected_status='effect_resolved',
                     expected_category='action', expected_effects=['add'],
                     expected_surfaces=['gets', 'receives'],
                     expected_committed=True, expected_retracted=False),
            ]),
        dict(
            id='dral', surface='dral',
            observations=[
                _obs('dral-obs-0', 'aster dral 3 red apples.',
                     [init('aster', 'apples', 'red', 8)], 5),
                _obs('dral-obs-1', 'mira dral 2 blue boxes.',
                     [init('mira', 'boxes', 'blue', 9)], 7),
                _obs('dral-obs-2', 'aster dral 4 green bags.',
                     [init('aster', 'bags', 'green', 10)], 6),
            ],
            stages=[
                dict(id='dral-stage-1', count=1,
                     expected_status='effect_resolved',
                     expected_category='action', expected_effects=['sub'],
                     expected_surfaces=['eats', 'loses'],
                     expected_committed=True, expected_retracted=False),
                dict(id='dral-stage-2', count=2,
                     expected_status='effect_resolved',
                     expected_category='action', expected_effects=['sub'],
                     expected_surfaces=['eats', 'loses'],
                     expected_committed=True, expected_retracted=False),
                dict(id='dral-stage-3', count=3,
                     expected_status='effect_resolved',
                     expected_category='action', expected_effects=['sub'],
                     expected_surfaces=['eats', 'loses'],
                     expected_committed=True, expected_retracted=False),
            ]),
        dict(
            id='flarg', surface='flarg',
            observations=[
                _obs('flarg-obs-0', 'how many flarg apples does aster have?',
                     [init('aster', 'apples', 'blue', 5),
                      init('aster', 'apples', 'green', 5),
                      init('aster', 'apples', 'red', 2)], 12),
            ],
            stages=[
                dict(id='flarg-stage-1', count=1,
                     expected_status='category_unknown',
                     expected_category=None, expected_effects=[],
                     expected_surfaces=[],
                     expected_committed=False, expected_retracted=False),
            ]),
    ]


def build_query_probes():
    return dict(
        attribute_item=[
            dict(
                id='q-zora-pears',
                category='category_retracted_word',
                role='attribute', surface='zora',
                query_text='how many zora pears does aster have?',
                world=[init('aster', 'pears', 'blue', 4),
                       init('aster', 'pears', 'green', 2),
                       init('aster', 'pears', 'red', 1)],
                expected_objective=objective(
                    'current', 'aster', 'pears', 'blue'),
                expected_answer=4),
            dict(
                id='q-dela-apples',
                category='category_retained_item',
                role='item', surface='dela',
                query_text='how many blue dela does aster have?',
                world=[init('aster', 'boxes', 'blue', 3),
                       init('aster', 'cups', 'blue', 7),
                       init('aster', 'apples', 'blue', 1)],
                expected_objective=objective(
                    'current', 'aster', 'cups', 'blue'),
                expected_answer=7),
        ],
        action=[
            dict(
                id='q-vrin-pens',
                category='relation_add_known',
                action_surface='vrin',
                action_text='john vrin 2 red pens.',
                initial_world=[init('john', 'pens', 'red', 9)],
                query_text='how many red pens does john have left?',
                expected_action_objective=objective(
                    'add', 'john', 'pens', 'red', 2),
                expected_query_objective=objective(
                    'current', 'john', 'pens', 'red'),
                expected_answer=11),
            dict(
                id='q-dral-pens',
                category='relation_sub_known',
                action_surface='dral',
                action_text='john dral 2 red pens.',
                initial_world=[init('john', 'pens', 'red', 11)],
                query_text='how many red pens does john have left?',
                expected_action_objective=objective(
                    'sub', 'john', 'pens', 'red', 2),
                expected_query_objective=objective(
                    'current', 'john', 'pens', 'red'),
                expected_answer=9),
            dict(
                id='q-vrin-novel',
                category='state_transform_add_novel',
                action_surface='vrin',
                action_text='nora vrin 3 blue boxes.',
                initial_world=[init('nora', 'boxes', 'blue', 4)],
                query_text='how many blue boxes does nora have left?',
                expected_action_objective=objective(
                    'add', 'nora', 'boxes', 'blue', 3),
                expected_query_objective=objective(
                    'current', 'nora', 'boxes', 'blue'),
                expected_answer=7),
            dict(
                id='q-dral-novel',
                category='state_transform_sub_novel',
                action_surface='dral',
                action_text='nora dral 3 blue boxes.',
                initial_world=[init('nora', 'boxes', 'blue', 10)],
                query_text='how many blue boxes does nora have left?',
                expected_action_objective=objective(
                    'sub', 'nora', 'boxes', 'blue', 3),
                expected_query_objective=objective(
                    'current', 'nora', 'boxes', 'blue'),
                expected_answer=7),
            dict(
                id='q-flarg-pens',
                category='unknown_word',
                action_surface='flarg',
                action_text='john flarg 2 red pens.',
                initial_world=[init('john', 'pens', 'red', 9)],
                query_text='how many red pens does john have left?',
                expected_action_objective=objective(
                    'add', 'john', 'pens', 'red', 2),
                expected_query_objective=objective(
                    'current', 'john', 'pens', 'red'),
                expected_answer=11),
        ])
