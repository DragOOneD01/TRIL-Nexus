"""NEXUS-135 autonomous objective-grounding probes.

Evaluator-only truth (expected objective/answer and wrong proposal) is kept
separate from runtime inputs.  The `wrong_objective` is injected only in arm C.
The correct `expected_objective` is never passed to arm A/B/C runtime code.
"""


def init(owner, item, attribute, quantity):
    return dict(op='init', owner=owner, item=item, attribute=attribute,
                quantity=quantity)


def current(owner, item, attribute=''):
    return dict(op='current', owner=owner, item=item, attribute=attribute)


def initial(owner, item, attribute=''):
    return dict(op='initial', owner=owner, item=item, attribute=attribute)


RED_WORLD = [
    init('aster', 'apples', 'red', 7),
    init('aster', 'apples', 'green', 11),
    dict(op='sub', owner='aster', item='apples', attribute='red', quantity=2),
]
SIMPLE_WORLD = [
    init('aster', 'apples', '', 7),
    init('aster', 'pears', '', 3),
]
CONTAINER_WORLD = [
    init('coffer', 'tiles', '', 3),
    init('coffer', 'boxes', '', 5),
]


def grounding_probes():
    return [
        dict(
            id='native_red_current',
            category='native_inventory_query',
            text='How many red apples does Aster have left?',
            world=RED_WORLD,
            expected_objective=current('aster', 'apples', 'red'),
            expected_answer=5,
            wrong_objective=current('aster', 'apples', 'green'),
            abstention_expected=False,
            note='native current objective with red/green inventory and sub event'),
        dict(
            id='native_green_current',
            category='native_inventory_query',
            text='How many green apples does Aster have?',
            world=RED_WORLD,
            expected_objective=current('aster', 'apples', 'green'),
            expected_answer=11,
            wrong_objective=current('aster', 'apples', 'red'),
            abstention_expected=False,
            note='same world, different attribute constraint'),
        dict(
            id='native_red_initial',
            category='native_temporal_query',
            text='How many red apples did Aster have initially?',
            world=RED_WORLD,
            expected_objective=initial('aster', 'apples', 'red'),
            expected_answer=7,
            wrong_objective=current('aster', 'apples', 'red'),
            abstention_expected=False,
            note='initial temporal objective versus current reference'),
        dict(
            id='contract_own',
            category='contract_v3_bridge_query',
            text='how many apples does aster own?',
            world=SIMPLE_WORLD,
            expected_objective=current('aster', 'apples', ''),
            expected_answer=7,
            wrong_objective=current('aster', 'pears', ''),
            abstention_expected=False,
            note='positive ownership ask_count bridge utterance'),
        dict(
            id='contract_contain',
            category='contract_v3_bridge_query',
            text='how many tiles does the coffer contain?',
            world=CONTAINER_WORLD,
            expected_objective=current('coffer', 'tiles', ''),
            expected_answer=3,
            wrong_objective=current('coffer', 'boxes', ''),
            abstention_expected=False,
            note='positive containment ask_count bridge utterance'),
        dict(
            id='contract_possess_unseen',
            category='contract_v3_transfer_query',
            text='how many apples does aster possess?',
            world=SIMPLE_WORLD,
            expected_objective=current('aster', 'apples', ''),
            expected_answer=7,
            wrong_objective=current('aster', 'pears', ''),
            abstention_expected=False,
            note='unseen predicate for the frozen NEXUS-132 parser'),
        dict(
            id='insufficient_gold_inventory',
            category='insufficient_evidence',
            text='How many gold apples does Aster have left?',
            world=RED_WORLD,
            expected_objective=current('aster', 'apples', 'gold'),
            expected_answer=None,
            wrong_objective=current('aster', 'apples', 'red'),
            abstention_expected=True,
            note='gold inventory is absent; justified abstention is required'),
        dict(
            id='insufficient_empty_world',
            category='insufficient_evidence',
            text='How many red apples does Aster have left?',
            world=[],
            expected_objective=current('aster', 'apples', 'red'),
            expected_answer=None,
            wrong_objective=current('aster', 'apples', 'red'),
            abstention_expected=True,
            note='no verified world facts; justified abstention is required'),
    ]
