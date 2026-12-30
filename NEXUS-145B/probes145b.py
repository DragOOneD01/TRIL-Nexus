"""NEXUS-145B probes: semantic-category discovery without a supplied role.

Every stream uses a common observation format:
    {id, utterance, world, observed}
No `role` field is provided to runtime category generation.  Expected
category/outcomes are evaluator-only fields used after the loop for checks.

Streams:
- vora: attribute category discovered from utterance+world evidence;
  partial -> unique -> contradiction/retract -> category_unknown;
- shen: item category discovered; partial -> unique -> confirmed;
- frin: action category discovered; effect_resolved add -> confirmed;
- flarg: unknown/unsupported control -> category_unknown, no commit;
- beside: relation/unsupported control -> category_unknown, no commit.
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
            id='vora', surface='vora',
            observations=[
                _obs('vora-obs-0', 'how many vora apples does aster have?',
                     [init('aster', 'apples', 'blue', 5),
                      init('aster', 'apples', 'green', 5),
                      init('aster', 'apples', 'red', 2)], 5),
                _obs('vora-obs-1', 'how many vora apples does aster have?',
                     [init('aster', 'apples', 'blue', 6),
                      init('aster', 'apples', 'green', 2),
                      init('aster', 'apples', 'red', 1)], 6),
                _obs('vora-obs-2', 'how many vora apples does aster have?',
                     [init('aster', 'apples', 'blue', 2),
                      init('aster', 'apples', 'green', 7),
                      init('aster', 'apples', 'red', 1)], 7),
            ],
            stages=[
                dict(id='vora-stage-1', count=1,
                     expected_status='category_resolved',
                     expected_category='attribute', expected_effects=[],
                     expected_surfaces=['blue', 'green'],
                     expected_committed=False, expected_retracted=False),
                dict(id='vora-stage-2', count=2,
                     expected_status='category_resolved',
                     expected_category='attribute', expected_effects=[],
                     expected_surfaces=['blue'],
                     expected_committed=True, expected_retracted=False),
                dict(id='vora-stage-3', count=3,
                     expected_status='category_unknown',
                     expected_category=None, expected_effects=[],
                     expected_surfaces=[],
                     expected_committed=False, expected_retracted=True),
            ]),
        dict(
            id='shen', surface='shen',
            observations=[
                _obs('shen-obs-0', 'how many blue shen does aster have?',
                     [init('aster', 'boxes', 'blue', 5),
                      init('aster', 'cups', 'blue', 5),
                      init('aster', 'apples', 'blue', 2)], 5),
                _obs('shen-obs-1', 'how many blue shen does aster have?',
                     [init('aster', 'boxes', 'blue', 2),
                      init('aster', 'cups', 'blue', 6),
                      init('aster', 'apples', 'blue', 1)], 6),
                _obs('shen-obs-2', 'how many blue shen does aster have?',
                     [init('aster', 'boxes', 'blue', 1),
                      init('aster', 'cups', 'blue', 4),
                      init('aster', 'apples', 'blue', 1)], 4),
            ],
            stages=[
                dict(id='shen-stage-1', count=1,
                     expected_status='category_resolved',
                     expected_category='item', expected_effects=[],
                     expected_surfaces=['boxes', 'cups'],
                     expected_committed=False, expected_retracted=False),
                dict(id='shen-stage-2', count=2,
                     expected_status='category_resolved',
                     expected_category='item', expected_effects=[],
                     expected_surfaces=['cups'],
                     expected_committed=True, expected_retracted=False),
                dict(id='shen-stage-3', count=3,
                     expected_status='category_resolved',
                     expected_category='item', expected_effects=[],
                     expected_surfaces=['cups'],
                     expected_committed=True, expected_retracted=False),
            ]),
        dict(
            id='frin', surface='frin',
            observations=[
                _obs('frin-obs-0', 'aster frin 3 red apples.',
                     [init('aster', 'apples', 'red', 5)], 8),
                _obs('frin-obs-1', 'mira frin 2 blue boxes.',
                     [init('mira', 'boxes', 'blue', 7)], 9),
                _obs('frin-obs-2', 'aster frin 4 green bags.',
                     [init('aster', 'bags', 'green', 4)], 8),
            ],
            stages=[
                dict(id='frin-stage-1', count=1,
                     expected_status='category_resolved',
                     expected_category='action', expected_effects=['add'],
                     expected_surfaces=['gets', 'receives'],
                     expected_committed=True, expected_retracted=False),
                dict(id='frin-stage-2', count=2,
                     expected_status='category_resolved',
                     expected_category='action', expected_effects=['add'],
                     expected_surfaces=['gets', 'receives'],
                     expected_committed=True, expected_retracted=False),
                dict(id='frin-stage-3', count=3,
                     expected_status='category_resolved',
                     expected_category='action', expected_effects=['add'],
                     expected_surfaces=['gets', 'receives'],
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
        dict(
            id='beside', surface='beside',
            observations=[
                _obs('beside-obs-0', 'the boxes are beside the cups',
                     [init('aster', 'boxes', 'blue', 3),
                      init('aster', 'cups', 'blue', 4)], 99),
            ],
            stages=[
                dict(id='beside-stage-1', count=1,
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
                id='q-vora-pears',
                category='category_retracted_word',
                role='attribute', surface='vora',
                query_text='how many vora pears does aster have?',
                world=[init('aster', 'pears', 'blue', 4),
                       init('aster', 'pears', 'green', 2),
                       init('aster', 'pears', 'red', 1)],
                expected_objective=objective(
                    'current', 'aster', 'pears', 'blue'),
                expected_answer=4),
            dict(
                id='q-shen-cups',
                category='category_retained_item',
                role='item', surface='shen',
                query_text='how many blue shen does aster have?',
                world=[init('aster', 'boxes', 'blue', 3),
                       init('aster', 'cups', 'blue', 7),
                       init('aster', 'apples', 'blue', 1)],
                expected_objective=objective(
                    'current', 'aster', 'cups', 'blue'),
                expected_answer=7),
        ],
        action=[
            dict(
                id='q-frin-pens',
                category='category_retained_action',
                action_surface='frin',
                action_text='john frin 2 red pens.',
                initial_world=[init('john', 'pens', 'red', 9)],
                query_text='how many red pens does john have left?',
                expected_action_objective=objective(
                    'add', 'john', 'pens', 'red', 2),
                expected_query_objective=objective(
                    'current', 'john', 'pens', 'red'),
                expected_answer=11),
        ],
    )
