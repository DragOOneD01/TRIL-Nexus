"""NEXUS-139 Step C: bounded library reuse over acquired lexical abstractions.

Step C asks whether the Step B lexical library can be reused to acquire
subsequent definitions that refer to already-acquired surfaces (chain/alias
composition) and to interpret held-out queries combining several acquired
surfaces.  Definitions are explicit context; expected held-out objectives and
answers are evaluator-only.  This is a bounded alias/library test, not
DreamCoder-scale program synthesis or general concept induction.
"""


def init(owner, item, attribute, quantity):
    return dict(op='init', owner=owner, item=item, attribute=attribute,
                quantity=quantity)


def objective(op, owner, item, attribute, quantity=None):
    result = dict(op=op, owner=owner, item=item, attribute=attribute)
    if quantity is not None:
        result['quantity'] = int(quantity)
    return result


def _calibration(text, world):
    return dict(text=text, world=world)


def _heldout(case_id, text, world, expected, answer):
    return dict(id=case_id, text=text, world=world,
                expected_objective=expected, expected_answer=answer)


def build_chain_episodes():
    """Definitions that refer to surfaces acquired earlier in the library."""
    return [
        dict(
            id='azure',
            definition='azure means cobalt.',
            depends_on='cobalt',
            calibration=_calibration(
                'how many azure apples does aster have?',
                [init('aster', 'apples', 'blue', 5),
                 init('aster', 'apples', 'red', 3)])),
        dict(
            id='presents',
            definition='presents means gains.',
            depends_on='gains',
            calibration=_calibration(
                'aster presents 2 red apples.',
                [init('aster', 'apples', 'red', 6)])),
        dict(
            id='containers',
            definition='containers means crates.',
            depends_on='crates',
            calibration=_calibration(
                'how many green containers does aster have?',
                [init('aster', 'boxes', 'green', 6),
                 init('aster', 'boxes', 'red', 4)])),
        dict(
            id='pale',
            definition='pale means amber.',
            depends_on='amber',
            calibration=_calibration(
                'how many pale pears did aster have initially?',
                [init('aster', 'pears', 'yellow', 6),
                 dict(op='add', owner='aster', item='pears',
                      attribute='yellow', quantity=2)])),
        dict(
            id='handbags',
            definition='handbags means totes.',
            depends_on='totes',
            calibration=_calibration(
                'how many red handbags does aster have?',
                [init('aster', 'bags', 'red', 4)])),
    ]


def build_composition_probes():
    """Held-out compositional queries using multiple acquired surfaces."""
    return [
        _heldout(
            'comp-cobalt-crates-current',
            'how many cobalt crates does aster have?',
            [init('aster', 'boxes', 'blue', 5),
             init('aster', 'boxes', 'red', 2)],
            objective('current', 'aster', 'boxes', 'blue'), 5),
        _heldout(
            'comp-azure-crates-add',
            'aster gets 2 azure crates.',
            [init('aster', 'boxes', 'blue', 4)],
            objective('add', 'aster', 'boxes', 'blue', 2), 6),
        _heldout(
            'comp-amber-totes-initial',
            'how many amber totes did aster have initially?',
            [init('aster', 'bags', 'yellow', 6),
             dict(op='add', owner='aster', item='bags', attribute='yellow',
                  quantity=2)],
            objective('initial', 'aster', 'bags', 'yellow'), 6),
        _heldout(
            'comp-presents-amber-totes',
            'aster presents 2 amber totes.',
            [init('aster', 'bags', 'yellow', 4)],
            objective('add', 'aster', 'bags', 'yellow', 2), 6),
        _heldout(
            'comp-cobalt-handbags',
            'how many cobalt handbags does aster have?',
            [init('aster', 'bags', 'blue', 5)],
            objective('current', 'aster', 'bags', 'blue'), 5),
        _heldout(
            'comp-pale-pears-left',
            'how many pale pears does aster have left?',
            [init('aster', 'pears', 'yellow', 7),
             init('aster', 'pears', 'red', 3),
             dict(op='add', owner='aster', item='pears', attribute='yellow',
                  quantity=2)],
            objective('current', 'aster', 'pears', 'yellow'), 9),
        _heldout(
            'comp-azure-boxes-initial',
            'how many azure boxes did aster have initially?',
            [init('aster', 'boxes', 'blue', 5),
             dict(op='add', owner='aster', item='boxes', attribute='blue',
                  quantity=3)],
            objective('initial', 'aster', 'boxes', 'blue'), 5),
        _heldout(
            'comp-loses-azure-crates',
            'aster loses 2 azure crates.',
            [init('aster', 'boxes', 'blue', 6)],
            objective('sub', 'aster', 'boxes', 'blue', 2), 4),
    ]
