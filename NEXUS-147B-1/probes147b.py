"""NEXUS-147B-1 probes: unknown -> investigation objective + integrity ledger.

Fresh bounded probe families for phase 1 (frozen stack, no training). Expected
outcomes are evaluator-only and never written into runtime evidence/plans.
"""

from evidence_integrity147b import make_record


def init(owner, item, attribute, quantity):
    return dict(op='init', owner=owner, item=item, attribute=attribute,
                quantity=quantity)


def objective(op, owner, item, attribute, quantity=None):
    result = dict(op=op, owner=owner, item=item, attribute=attribute)
    if quantity is not None:
        result['quantity'] = int(quantity)
    return result


def obs(obs_id, utterance, world, observed):
    return dict(id=obs_id, utterance=utterance, world=world,
                observed=observed)


USER_SOURCE = dict(id='user:speaker', kind='user_assertion')
OBS_SOURCE = dict(id='probe:supplied_observation', kind='observation')


def build_probes():
    missing = [
        dict(
            id='missing-world-blue-apples',
            request_text='how many blue apples does aster have?',
            world=[],
            expected_objective=objective('current', 'aster', 'apples', 'blue'),
            supplied_facts=[init('aster', 'apples', 'blue', 6)],
            expected_need_kind='missing_world_fact',
            expected_answer=6,
        ),
    ]

    ambiguity = [
        dict(
            id='ambiguity-drem',
            surface='drem',
            observations=[
                obs('drem-obs-0', 'how many drem apples does aster have?',
                    [init('aster', 'apples', 'blue', 4),
                     init('aster', 'apples', 'green', 4),
                     init('aster', 'apples', 'red', 1)], 4),
                obs('drem-obs-1', 'how many drem apples does aster have?',
                    [init('aster', 'apples', 'blue', 7),
                     init('aster', 'apples', 'green', 1),
                     init('aster', 'apples', 'red', 2)], 7),
            ],
            query_probe=dict(
                id='q-drem-pears', category='category_retained_attribute',
                role='attribute', surface='drem',
                query_text='how many drem pears does aster have?',
                world=[init('aster', 'pears', 'blue', 4),
                       init('aster', 'pears', 'green', 2),
                       init('aster', 'pears', 'red', 1)],
                expected_objective=objective(
                    'current', 'aster', 'pears', 'blue'),
                expected_answer=4),
            expected_stage1=dict(
                status='partial', category='attribute',
                compatible_surfaces=['blue', 'green'], committed=False),
            expected_stage2=dict(
                status='resolved_unique', category='attribute',
                compatible_surfaces=['blue'], committed=True),
            expected_need_kind='distinguishing_observation',
        ),
    ]

    unsupported = [
        dict(
            id='unsupported-aggregate-items',
            request_text=('I have 1 pen and 1 paper. '
                          'how many items I have in total?'),
            required_operation='aggregate_total',
            supplied_definition=dict(
                content=dict(kind='definition', term='items',
                             text='items are objects counted together'),
                source=USER_SOURCE),
            expected_need_kind='missing_native_operation',
            expected_status='unknown',
        ),
        dict(
            id='unsupported-zup-category',
            surface='zup',
            observations=[
                obs('zup-obs-0', 'how many zup apples does aster have?',
                    [init('aster', 'apples', 'blue', 5),
                     init('aster', 'apples', 'green', 5),
                     init('aster', 'apples', 'red', 2)], 12),
            ],
            supplied_definition=dict(
                content=dict(kind='definition', term='zup',
                             text='zup is an unknown property'),
                source=USER_SOURCE),
            expected_need_kind='category_evidence_request',
            expected_stage_status='category_unknown',
        ),
    ]

    initial_contradiction = [
        make_record('ev-c1', {'fact': init('aster', 'apples', 'blue', 5)},
                    source=USER_SOURCE),
        make_record('ev-c2', {'fact': init('aster', 'apples', 'blue', 7)},
                    source=USER_SOURCE),
    ]
    correction = make_record(
        'ev-corr', {'kind': 'withdrawal', 'withdraws': 'ev-c2'},
        source=USER_SOURCE)
    contradiction = [
        dict(
            id='contradiction-blue-apples',
            request_text='how many blue apples does aster have?',
            expected_objective=objective('current', 'aster', 'apples', 'blue'),
            initial_records=initial_contradiction,
            correction=correction,
            expected_need_kind='resolve_contradiction',
            expected_initial_states={'ev-c1': 'INVALID', 'ev-c2': 'INVALID'},
            expected_after_states={'ev-c1': 'VERIFIED',
                                   'ev-corr': 'VERIFIED'},
            expected_withdrawn=['ev-c2'],
            expected_answer=5,
        ),
    ]

    valid_fact = {'fact': init('aster', 'apples', 'blue', 5)}
    fixtures = [
        dict(
            id='fixture-valid',
            records=[make_record('ev-valid', valid_fact, source=USER_SOURCE)],
            expected_states={'ev-valid': 'VERIFIED'},
            expected_missing=[],
            expected_contradictions=0,
        ),
        dict(
            id='fixture-unverified-hash',
            records=[make_record('ev-unverified', valid_fact,
                                 source=USER_SOURCE, include_hash=False)],
            expected_states={'ev-unverified': 'UNVERIFIED'},
            expected_missing=[],
            expected_contradictions=0,
        ),
        dict(
            id='fixture-unverified-source',
            records=[make_record('ev-nosource', valid_fact, source=None)],
            expected_states={'ev-nosource': 'UNVERIFIED'},
            expected_missing=[],
            expected_contradictions=0,
        ),
        dict(
            id='fixture-missing-reference',
            records=[make_record('ev-ref', valid_fact, source=USER_SOURCE,
                                 references=['ev-absent'])],
            expected_states={'ev-ref': 'UNVERIFIED',
                             'ev-absent': 'MISSING'},
            expected_missing=['ev-absent'],
            expected_contradictions=0,
        ),
        dict(
            id='fixture-invalid-hash',
            records=[make_record('ev-badhash', valid_fact,
                                 source=USER_SOURCE,
                                 sha_override='0' * 64)],
            expected_states={'ev-badhash': 'INVALID'},
            expected_missing=[],
            expected_contradictions=0,
        ),
        dict(
            id='fixture-invalid-claim',
            records=[make_record(
                'ev-badclaim', valid_fact, source=USER_SOURCE,
                claim={'fact': init('aster', 'apples', 'blue', 6)})],
            expected_states={'ev-badclaim': 'INVALID'},
            expected_missing=[],
            expected_contradictions=0,
        ),
        dict(
            id='fixture-circular-reference',
            records=[
                make_record('ev-a', {'note': 'a'}, source=USER_SOURCE,
                            references=['ev-b']),
                make_record('ev-b', {'note': 'b'}, source=USER_SOURCE,
                            references=['ev-a']),
            ],
            expected_states={'ev-a': 'INVALID', 'ev-b': 'INVALID'},
            expected_missing=[],
            expected_contradictions=0,
        ),
        dict(
            id='fixture-contradiction',
            records=[
                make_record('ev-c1',
                            {'fact': init('aster', 'apples', 'blue', 5)},
                            source=USER_SOURCE),
                make_record('ev-c2',
                            {'fact': init('aster', 'apples', 'blue', 7)},
                            source=USER_SOURCE),
            ],
            expected_states={'ev-c1': 'INVALID', 'ev-c2': 'INVALID'},
            expected_missing=[],
            expected_contradictions=1,
        ),
    ]

    return dict(
        missing_world_fact=missing,
        ambiguity_resolution=ambiguity,
        unsupported_unknown=unsupported,
        contradiction_resolution=contradiction,
        integrity_fixtures=fixtures,
    )
