"""NEXUS-144B probes: retrieval-driven hypothesis generation + persistent memory.

Evidence streams (attribute/item) have NO explicit definition:
- candidates are retrieved from public observation worlds (concept values
  present in observed inventory facts), not from a fixed role enumeration;
- candidate hypotheses are verified natively and selected/reconciled through
  frozen HRL Frontier reachability;
- progressive evidence narrows, confirms and retracts.

Memory phase:
- explicit definition episodes are acquired through NEXUS-140 binding;
- fresh probes use the retrieved aliases before/after cold reload.

All expected answers/objectives are evaluator-only and absent from journals.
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
    return [
        dict(
            id='vora', surface='vora', role='attribute',
            observations=[
                dict(
                    id='vora-obs-0',
                    query_text='how many vora apples does aster have?',
                    world=[
                        init('aster', 'apples', 'blue', 5),
                        init('aster', 'apples', 'green', 5),
                        init('aster', 'apples', 'red', 2),
                    ],
                    observed_answer=5),
                dict(
                    id='vora-obs-1',
                    query_text='how many vora apples does aster have?',
                    world=[
                        init('aster', 'apples', 'blue', 6),
                        init('aster', 'apples', 'green', 2),
                        init('aster', 'apples', 'red', 1),
                    ],
                    observed_answer=6),
                dict(
                    id='vora-obs-2',
                    query_text='how many vora apples does aster have?',
                    world=[
                        init('aster', 'apples', 'blue', 2),
                        init('aster', 'apples', 'green', 7),
                        init('aster', 'apples', 'red', 1),
                    ],
                    observed_answer=7),
            ],
            stages=[
                dict(id='vora-stage-1', count=1,
                     expected_status='partial', expected_effects=[],
                     expected_surfaces=['blue', 'green'],
                     expected_committed=False, expected_retracted=False),
                dict(id='vora-stage-2', count=2,
                     expected_status='resolved_unique', expected_effects=[],
                     expected_surfaces=['blue'],
                     expected_committed=True, expected_retracted=False),
                dict(id='vora-stage-3', count=3,
                     expected_status='inconsistent', expected_effects=[],
                     expected_surfaces=[],
                     expected_committed=False, expected_retracted=True),
            ]),
        dict(
            id='shen', surface='shen', role='item',
            observations=[
                dict(
                    id='shen-obs-0',
                    query_text='how many blue shen does aster have?',
                    world=[
                        init('aster', 'boxes', 'blue', 5),
                        init('aster', 'cups', 'blue', 5),
                        init('aster', 'apples', 'blue', 2),
                    ],
                    observed_answer=5),
                dict(
                    id='shen-obs-1',
                    query_text='how many blue shen does aster have?',
                    world=[
                        init('aster', 'boxes', 'blue', 2),
                        init('aster', 'cups', 'blue', 6),
                        init('aster', 'apples', 'blue', 1),
                    ],
                    observed_answer=6),
                dict(
                    id='shen-obs-2',
                    query_text='how many blue shen does aster have?',
                    world=[
                        init('aster', 'boxes', 'blue', 1),
                        init('aster', 'cups', 'blue', 4),
                        init('aster', 'apples', 'blue', 1),
                    ],
                    observed_answer=4),
            ],
            stages=[
                dict(id='shen-stage-1', count=1,
                     expected_status='partial', expected_effects=[],
                     expected_surfaces=['boxes', 'cups'],
                     expected_committed=False, expected_retracted=False),
                dict(id='shen-stage-2', count=2,
                     expected_status='resolved_unique', expected_effects=[],
                     expected_surfaces=['cups'],
                     expected_committed=True, expected_retracted=False),
                dict(id='shen-stage-3', count=3,
                     expected_status='resolved_unique', expected_effects=[],
                     expected_surfaces=['cups'],
                     expected_committed=True, expected_retracted=False),
            ]),
    ]


def build_evidence_query_probes():
    return [
        dict(
            id='q-vora-pears',
            category='retrieved_hypothesis_retracted_word',
            role='attribute', surface='vora',
            query_text='how many vora pears does aster have?',
            world=[
                init('aster', 'pears', 'blue', 4),
                init('aster', 'pears', 'green', 2),
                init('aster', 'pears', 'red', 1),
            ],
            expected_objective=objective(
                'current', 'aster', 'pears', 'blue'),
            expected_answer=4),
        dict(
            id='q-shen-cups',
            category='retrieved_hypothesis_retained_word',
            role='item', surface='shen',
            query_text='how many blue shen does aster have?',
            world=[
                init('aster', 'boxes', 'blue', 3),
                init('aster', 'cups', 'blue', 7),
                init('aster', 'apples', 'blue', 1),
            ],
            expected_objective=objective(
                'current', 'aster', 'cups', 'blue'),
            expected_answer=7),
    ]


def build_memory_seed_episodes():
    return [
        dict(
            id='zeph', surface='zeph', definition='zeph means blue.',
            calibration=dict(
                text='how many zeph apples does aster have?',
                world=[
                    init('aster', 'apples', 'blue', 5),
                    init('aster', 'apples', 'red', 3),
                ]),
            expected_target='blue'),
        dict(
            id='lorp', surface='lorp', definition='lorp means cups.',
            calibration=dict(
                text='how many blue lorp does aster have?',
                world=[
                    init('aster', 'cups', 'blue', 5),
                    init('aster', 'boxes', 'blue', 2),
                ]),
            expected_target='cups'),
        dict(
            id='frin', surface='frin', definition='frin means gets.',
            calibration=dict(
                text='aster frin 2 red apples.',
                world=[init('aster', 'apples', 'red', 5)]),
            expected_target='gets'),
    ]


def build_memory_probes():
    return [
        dict(
            id='mem-zeph', surface='zeph', role='attribute',
            text='how many zeph pears does aster have?',
            world=[
                init('aster', 'pears', 'blue', 4),
                init('aster', 'pears', 'red', 2),
            ],
            expected_objective=objective(
                'current', 'aster', 'pears', 'blue'),
            expected_answer=4),
        dict(
            id='mem-lorp', surface='lorp', role='item',
            text='how many blue lorp does aster have?',
            world=[
                init('aster', 'cups', 'blue', 6),
                init('aster', 'boxes', 'blue', 1),
            ],
            expected_objective=objective(
                'current', 'aster', 'cups', 'blue'),
            expected_answer=6),
        dict(
            id='mem-frin', surface='frin', role='action',
            text='aster frin 3 red apples.',
            world=[init('aster', 'apples', 'red', 5)],
            expected_objective=objective(
                'add', 'aster', 'apples', 'red', 3),
            expected_answer=8),
    ]
