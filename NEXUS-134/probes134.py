"""NEXUS-134 real HRL Frontier handoff probes.

These probes do not replace native execution with mocks.  Each probe supplies
a world state and an independent native objective derived from the probe's
authored setup, not from the language hypothesis.  The frozen NEXUS-132
parser is recorded separately as an advisory hypothesis and is never allowed
to veto native evidence access or authorize a state update.
"""


def init(owner, item, attribute, quantity):
    return dict(op='init', owner=owner, item=item, attribute=attribute,
                quantity=quantity)


def objective(owner, item, attribute):
    return dict(op='current', owner=owner, item=item, attribute=attribute)


RED_WORLD = [
    init('aster', 'apples', 'red', 7),
    init('aster', 'apples', 'green', 11),
    dict(op='sub', owner='aster', item='apples', attribute='red', quantity=2),
]
RED_OBJECTIVE = objective('aster', 'apples', 'red')
RED_ANSWER = 5

SIMPLE_ASTER_WORLD = [init('aster', 'apples', '', 7)]
SIMPLE_ASTER_OBJECTIVE = objective('aster', 'apples', '')
SIMPLE_ASTER_ANSWER = 7

CONTAINER_WORLD = [init('coffer', 'tiles', '', 3)]
CONTAINER_OBJECTIVE = objective('coffer', 'tiles', '')
CONTAINER_ANSWER = 3

MIXED_WORLD = [
    init('aster', 'apples', '', 7),
    init('coffer', 'tiles', '', 3),
]


def handoff_probes():
    return [
        dict(
            id='contract_bridge_ownership',
            category='contract_v3_advisory_bridge',
            text='how many apples does aster own?',
            world=SIMPLE_ASTER_WORLD,
            independent_objective=SIMPLE_ASTER_OBJECTIVE,
            expected_answer=SIMPLE_ASTER_ANSWER,
            collector_mode='empty',
            note='frozen NEXUS-132 frame is advisory; native evidence is the authored world'),
        dict(
            id='contract_bridge_unseen_possess',
            category='contract_v3_advisory_unmapped',
            text='how many apples does aster possess?',
            world=SIMPLE_ASTER_WORLD,
            independent_objective=SIMPLE_ASTER_OBJECTIVE,
            expected_answer=SIMPLE_ASTER_ANSWER,
            collector_mode='empty',
            note='unseen predicate may make the advisory frame wrong; native access must remain'),
        dict(
            id='contract_bridge_keeping',
            category='contract_v3_advisory_unmapped',
            text='how many apples does aster keep?',
            world=SIMPLE_ASTER_WORLD,
            independent_objective=SIMPLE_ASTER_OBJECTIVE,
            expected_answer=SIMPLE_ASTER_ANSWER,
            collector_mode='empty',
            note='keeping relation is outside the narrow ownership ask_count bridge'),
        dict(
            id='contract_bridge_containment',
            category='contract_v3_advisory_unmapped',
            text='how many tiles does the coffer contain?',
            world=CONTAINER_WORLD,
            independent_objective=CONTAINER_OBJECTIVE,
            expected_answer=CONTAINER_ANSWER,
            collector_mode='empty',
            note='containment relation is outside the narrow ownership ask_count bridge'),
        dict(
            id='contract_bridge_multi_relation',
            category='contract_v3_advisory_unmapped',
            text='aster owns 7 apples and the coffer contains 3 tiles.',
            world=MIXED_WORLD,
            independent_objective=SIMPLE_ASTER_OBJECTIVE,
            expected_answer=SIMPLE_ASTER_ANSWER,
            collector_mode='empty',
            note='single-frame advisory on a multi-relation utterance; native access remains'),
        dict(
            id='contract_bridge_non_contract',
            category='contract_v3_advisory_unmapped',
            text='Please examine the evidence about apples.',
            world=SIMPLE_ASTER_WORLD,
            independent_objective=SIMPLE_ASTER_OBJECTIVE,
            expected_answer=SIMPLE_ASTER_ANSWER,
            collector_mode='empty',
            note='out-of-contract wording; raw utterance preserved for Frontier'),
        dict(
            id='native_empty_parser',
            category='native_access_fault_handoff',
            text='How many red apples does Aster have left?',
            world=RED_WORLD,
            independent_objective=RED_OBJECTIVE,
            expected_answer=RED_ANSWER,
            collector_mode='empty',
            note='empty linguistic result; independent evidence reaches native Frontier'),
        dict(
            id='native_parser_exception',
            category='native_access_fault_handoff',
            text='How many red apples does Aster have left?',
            world=RED_WORLD,
            independent_objective=RED_OBJECTIVE,
            expected_answer=RED_ANSWER,
            collector_mode='exception',
            note='linguistic collection exception; independent evidence reaches native Frontier'),
        dict(
            id='native_wrong_high_confidence',
            category='native_access_fault_handoff',
            text='How many red apples does Aster have left?',
            world=RED_WORLD,
            independent_objective=RED_OBJECTIVE,
            expected_answer=RED_ANSWER,
            collector_mode='wrong',
            collector_objective=objective('aster', 'apples', 'green'),
            collector_confidence=0.9999,
            note='high-confidence wrong linguistic objective; independent evidence still prevails'),
    ]
