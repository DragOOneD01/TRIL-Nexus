"""NEXUS-139 Step B probes: in-context lexical binding + persistent reuse.

Each episode gives an explicit definition context and a calibration query.
Acquisition may use context + calibration world through direct-frozen model +
native verification, but never the held-out expected objective/answer.
Held-out queries reuse the new surface in new combinations and after reload.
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


def build_episodes():
    return [
        dict(
            id='cobalt',
            definition='cobalt means blue.',
            calibration=_calibration(
                'how many cobalt apples does aster have?',
                [init('aster', 'apples', 'blue', 5),
                 init('aster', 'apples', 'red', 3)]),
            heldout=[
                _heldout('cobalt-0', 'how many cobalt pears does aster have?',
                         [init('aster', 'pears', 'blue', 4),
                          init('aster', 'pears', 'red', 2)],
                         objective('current', 'aster', 'pears', 'blue'), 4),
                _heldout('cobalt-1', 'aster gets 2 cobalt apples.',
                         [init('aster', 'apples', 'blue', 4)],
                         objective('add', 'aster', 'apples', 'blue', 2), 6),
            ]),
        dict(
            id='crates',
            definition='crates means boxes.',
            calibration=_calibration(
                'how many green crates does aster have?',
                [init('aster', 'boxes', 'green', 6),
                 init('aster', 'boxes', 'red', 4)]),
            heldout=[
                _heldout('crates-0', 'aster loses 2 green crates.',
                         [init('aster', 'boxes', 'green', 7)],
                         objective('sub', 'aster', 'boxes', 'green', 2), 5),
                _heldout('crates-1',
                         'how many blue crates did aster have initially?',
                         [init('aster', 'boxes', 'blue', 5),
                          dict(op='add', owner='aster', item='boxes',
                               attribute='blue', quantity=2)],
                         objective('initial', 'aster', 'boxes', 'blue'), 5),
            ]),
        dict(
            id='gains',
            definition='gains means gets.',
            calibration=_calibration(
                'aster gains 3 red apples.',
                [init('aster', 'apples', 'red', 7)]),
            heldout=[
                _heldout('gains-0', 'aster gains 2 blue pears.',
                         [init('aster', 'pears', 'blue', 4)],
                         objective('add', 'aster', 'pears', 'blue', 2), 6),
                _heldout('gains-1', 'aster gains 4 green boxes.',
                         [init('aster', 'boxes', 'green', 3)],
                         objective('add', 'aster', 'boxes', 'green', 4), 7),
            ]),
        dict(
            id='drops',
            definition='drops means loses.',
            calibration=_calibration(
                'aster drops 2 red apples.',
                [init('aster', 'apples', 'red', 7)]),
            heldout=[
                _heldout('drops-0', 'aster drops 3 yellow bags.',
                         [init('aster', 'bags', 'yellow', 8)],
                         objective('sub', 'aster', 'bags', 'yellow', 3), 5),
                _heldout('drops-1', 'aster drops 2 blue cups.',
                         [init('aster', 'cups', 'blue', 6)],
                         objective('sub', 'aster', 'cups', 'blue', 2), 4),
            ]),
        dict(
            id='amber',
            definition='amber means yellow.',
            calibration=_calibration(
                'how many amber pears did aster have initially?',
                [init('aster', 'pears', 'yellow', 6),
                 dict(op='add', owner='aster', item='pears',
                      attribute='yellow', quantity=2)]),
            heldout=[
                _heldout('amber-0', 'how many amber pears does aster have?',
                         [init('aster', 'pears', 'yellow', 6),
                          dict(op='add', owner='aster', item='pears',
                               attribute='yellow', quantity=2)],
                         objective('current', 'aster', 'pears', 'yellow'), 8),
                _heldout('amber-1', 'aster gets 2 amber bags.',
                         [init('aster', 'bags', 'yellow', 4)],
                         objective('add', 'aster', 'bags', 'yellow', 2), 6),
            ]),
        dict(
            id='totes',
            definition='totes means bags.',
            calibration=_calibration(
                'how many red totes does aster have?',
                [init('aster', 'bags', 'red', 4)]),
            heldout=[
                _heldout('totes-0', 'aster gets 2 yellow totes.',
                         [init('aster', 'bags', 'yellow', 5)],
                         objective('add', 'aster', 'bags', 'yellow', 2), 7),
                _heldout('totes-1', 'aster loses 2 red totes.',
                         [init('aster', 'bags', 'red', 6)],
                         objective('sub', 'aster', 'bags', 'red', 2), 4),
            ]),
    ]
