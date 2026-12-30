"""NEXUS-143 progressive semantic differentiation across concept roles.

Extends NEXUS-142 to attributes and items as well as actions:
- `zorb` (attribute): no evidence -> partial {blue,green} -> resolved_unique
  {blue} -> contradictory observation -> inconsistent + retracted;
- `quill` (item): no evidence -> partial {boxes,cups} -> resolved_unique
  {cups} -> confirmed {cups} (retained in final journal);
- `blims` (action): no evidence -> effect_resolved add {gets,receives} ->
  confirmed -> contradictory observation -> inconsistent + retracted; also
  demonstrates the synonymy ceiling (two surfaces share native effect).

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
    all_attributes = sorted(('blue', 'green', 'red', 'yellow'))
    all_items = sorted(('apples', 'bags', 'boxes', 'cups', 'pears', 'pens'))
    all_actions = sorted(('eats', 'gets', 'loses', 'receives'))
    return [
        dict(
            id='zorb', surface='zorb', role='attribute',
            observations=[
                dict(
                    id='zorb-obs-0',
                    query_text='how many zorb apples does aster have?',
                    world=[
                        init('aster', 'apples', 'blue', 5),
                        init('aster', 'apples', 'green', 5),
                        init('aster', 'apples', 'red', 3),
                        init('aster', 'apples', 'yellow', 1),
                    ],
                    observed_answer=5),
                dict(
                    id='zorb-obs-1',
                    query_text='how many zorb apples does aster have?',
                    world=[
                        init('aster', 'apples', 'blue', 6),
                        init('aster', 'apples', 'green', 2),
                        init('aster', 'apples', 'red', 1),
                        init('aster', 'apples', 'yellow', 1),
                    ],
                    observed_answer=6),
                dict(
                    id='zorb-obs-2',
                    query_text='how many zorb apples does aster have?',
                    world=[
                        init('aster', 'apples', 'blue', 2),
                        init('aster', 'apples', 'green', 7),
                        init('aster', 'apples', 'red', 3),
                        init('aster', 'apples', 'yellow', 1),
                    ],
                    observed_answer=7),
            ],
            stages=[
                dict(
                    id='zorb-stage-0', count=0,
                    expected_status='underdetermined',
                    expected_effects=[], expected_surfaces=all_attributes,
                    expected_committed=False, expected_retracted=False),
                dict(
                    id='zorb-stage-1', count=1,
                    expected_status='partial',
                    expected_effects=[],
                    expected_surfaces=['blue', 'green'],
                    expected_committed=False, expected_retracted=False),
                dict(
                    id='zorb-stage-2', count=2,
                    expected_status='resolved_unique',
                    expected_effects=[],
                    expected_surfaces=['blue'],
                    expected_committed=True, expected_retracted=False),
                dict(
                    id='zorb-stage-3', count=3,
                    expected_status='inconsistent',
                    expected_effects=[], expected_surfaces=[],
                    expected_committed=False, expected_retracted=True),
            ]),
        dict(
            id='quill', surface='quill', role='item',
            observations=[
                dict(
                    id='quill-obs-0',
                    query_text='how many blue quill does aster have?',
                    world=[
                        init('aster', 'boxes', 'blue', 5),
                        init('aster', 'cups', 'blue', 5),
                        init('aster', 'apples', 'blue', 2),
                        init('aster', 'pears', 'blue', 2),
                        init('aster', 'bags', 'blue', 1),
                        init('aster', 'pens', 'blue', 1),
                    ],
                    observed_answer=5),
                dict(
                    id='quill-obs-1',
                    query_text='how many blue quill does aster have?',
                    world=[
                        init('aster', 'boxes', 'blue', 2),
                        init('aster', 'cups', 'blue', 6),
                        init('aster', 'apples', 'blue', 1),
                        init('aster', 'pears', 'blue', 1),
                        init('aster', 'bags', 'blue', 1),
                        init('aster', 'pens', 'blue', 1),
                    ],
                    observed_answer=6),
                dict(
                    id='quill-obs-2',
                    query_text='how many blue quill does aster have?',
                    world=[
                        init('aster', 'boxes', 'blue', 1),
                        init('aster', 'cups', 'blue', 4),
                        init('aster', 'apples', 'blue', 1),
                        init('aster', 'pears', 'blue', 1),
                        init('aster', 'bags', 'blue', 1),
                        init('aster', 'pens', 'blue', 1),
                    ],
                    observed_answer=4),
            ],
            stages=[
                dict(
                    id='quill-stage-0', count=0,
                    expected_status='underdetermined',
                    expected_effects=[], expected_surfaces=all_items,
                    expected_committed=False, expected_retracted=False),
                dict(
                    id='quill-stage-1', count=1,
                    expected_status='partial',
                    expected_effects=[],
                    expected_surfaces=['boxes', 'cups'],
                    expected_committed=False, expected_retracted=False),
                dict(
                    id='quill-stage-2', count=2,
                    expected_status='resolved_unique',
                    expected_effects=[],
                    expected_surfaces=['cups'],
                    expected_committed=True, expected_retracted=False),
                dict(
                    id='quill-stage-3', count=3,
                    expected_status='resolved_unique',
                    expected_effects=[],
                    expected_surfaces=['cups'],
                    expected_committed=True, expected_retracted=False),
            ]),
        dict(
            id='blims', surface='blims', role='action',
            observations=[
                dict(
                    id='blims-obs-0',
                    action_text='aster blims 3 red apples.',
                    initial_world=[init('aster', 'apples', 'red', 5)],
                    observed_final=8,
                    initial_text='aster initially has 5 red apples.',
                    final_text='aster now has 8 red apples.'),
                dict(
                    id='blims-obs-1',
                    action_text='mira blims 2 blue boxes.',
                    initial_world=[init('mira', 'boxes', 'blue', 7)],
                    observed_final=9,
                    initial_text='mira initially has 7 blue boxes.',
                    final_text='mira now has 9 blue boxes.'),
                dict(
                    id='blims-obs-2',
                    action_text='aster blims 3 red apples.',
                    initial_world=[init('aster', 'apples', 'red', 9)],
                    observed_final=6,
                    initial_text='aster initially has 9 red apples.',
                    final_text='aster now has 6 red apples.'),
            ],
            stages=[
                dict(
                    id='blims-stage-0', count=0,
                    expected_status='underdetermined',
                    expected_effects=[], expected_surfaces=all_actions,
                    expected_committed=False, expected_retracted=False),
                dict(
                    id='blims-stage-1', count=1,
                    expected_status='effect_resolved',
                    expected_effects=['add'],
                    expected_surfaces=['gets', 'receives'],
                    expected_committed=True, expected_retracted=False),
                dict(
                    id='blims-stage-2', count=2,
                    expected_status='effect_resolved',
                    expected_effects=['add'],
                    expected_surfaces=['gets', 'receives'],
                    expected_committed=True, expected_retracted=False),
                dict(
                    id='blims-stage-3', count=3,
                    expected_status='inconsistent',
                    expected_effects=[], expected_surfaces=[],
                    expected_committed=False, expected_retracted=True),
            ]),
    ]


def build_query_probes():
    return [
        dict(
            id='q-zorb-pears',
            category='attribute_resolved_query',
            role='attribute', surface='zorb',
            query_text='how many zorb pears does aster have?',
            world=[
                init('aster', 'pears', 'blue', 4),
                init('aster', 'pears', 'green', 2),
                init('aster', 'pears', 'red', 1),
                init('aster', 'pears', 'yellow', 1),
            ],
            expected_objective=objective(
                'current', 'aster', 'pears', 'blue'),
            expected_answer=4),
        dict(
            id='q-quill-cups',
            category='item_resolved_query',
            role='item', surface='quill',
            query_text='how many blue quill does aster have?',
            world=[
                init('aster', 'boxes', 'blue', 3),
                init('aster', 'cups', 'blue', 7),
                init('aster', 'apples', 'blue', 1),
                init('aster', 'pears', 'blue', 1),
                init('aster', 'bags', 'blue', 1),
                init('aster', 'pens', 'blue', 1),
            ],
            expected_objective=objective(
                'current', 'aster', 'cups', 'blue'),
            expected_answer=7),
    ]
