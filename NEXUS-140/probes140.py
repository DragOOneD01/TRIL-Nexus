"""NEXUS-140 harder probes: noisy/multi-definition binding, fail-closed
negatives, deeper alias chains and larger composition library.

All definitions are explicit context.  Expected objectives/answers/worlds are
evaluator-only and are never stored in lexical journals.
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


def build_base_episodes():
    """16 base acquisitions: 8 noisy contexts + 8 from multi-definition contexts."""
    return [
        dict(
            id='navy', group='noisy_definition',
            definition='navy means blue. the word navy is a color like green or red.',
            calibration=_calibration(
                'how many navy apples does aster have?',
                [init('aster', 'apples', 'blue', 5),
                 init('aster', 'apples', 'red', 3)]),
            heldout=[_heldout(
                'base-navy-0', 'how many navy pears does aster have?',
                [init('aster', 'pears', 'blue', 4),
                 init('aster', 'pears', 'red', 2)],
                objective('current', 'aster', 'pears', 'blue'), 4)]),
        dict(
            id='emerald', group='noisy_definition',
            definition='emerald means green. the word emerald is a color like blue or yellow.',
            calibration=_calibration(
                'how many emerald boxes does aster have?',
                [init('aster', 'boxes', 'green', 6),
                 init('aster', 'boxes', 'red', 4)]),
            heldout=[_heldout(
                'base-emerald-0', 'aster gets 2 emerald boxes.',
                [init('aster', 'boxes', 'green', 3)],
                objective('add', 'aster', 'boxes', 'green', 2), 5)]),
        dict(
            id='crimson', group='noisy_definition',
            definition='crimson means red. the word crimson is a color like green or blue.',
            calibration=_calibration(
                'how many crimson pens does aster have?',
                [init('aster', 'pens', 'red', 7),
                 init('aster', 'pens', 'blue', 2)]),
            heldout=[_heldout(
                'base-crimson-0', 'aster loses 3 crimson pens.',
                [init('aster', 'pens', 'red', 8)],
                objective('sub', 'aster', 'pens', 'red', 3), 5)]),
        dict(
            id='saffron', group='noisy_definition',
            definition='saffron means yellow. the word saffron is a color like red or green.',
            calibration=_calibration(
                'how many saffron bags did aster have initially?',
                [init('aster', 'bags', 'yellow', 6),
                 dict(op='add', owner='aster', item='bags',
                      attribute='yellow', quantity=2)]),
            heldout=[_heldout(
                'base-saffron-0', 'how many saffron cups does aster have?',
                [init('aster', 'cups', 'yellow', 4),
                 init('aster', 'cups', 'blue', 2)],
                objective('current', 'aster', 'cups', 'yellow'), 4)]),
        dict(
            id='pouches', group='noisy_definition',
            definition='pouches means bags. pouches is an object word like boxes or cups.',
            calibration=_calibration(
                'how many red pouches does aster have?',
                [init('aster', 'bags', 'red', 4)]),
            heldout=[_heldout(
                'base-pouches-0', 'aster receives 2 blue pouches.',
                [init('aster', 'bags', 'blue', 5)],
                objective('add', 'aster', 'bags', 'blue', 2), 7)]),
        dict(
            id='bundles', group='noisy_definition',
            definition='bundles means boxes. bundles is an object word like bags or cups.',
            calibration=_calibration(
                'how many green bundles does aster have?',
                [init('aster', 'boxes', 'green', 5),
                 init('aster', 'boxes', 'red', 2)]),
            heldout=[_heldout(
                'base-bundles-0', 'how many blue bundles did aster have initially?',
                [init('aster', 'boxes', 'blue', 6),
                 dict(op='add', owner='aster', item='boxes',
                      attribute='blue', quantity=2)],
                objective('initial', 'aster', 'boxes', 'blue'), 6)]),
        dict(
            id='tubs', group='noisy_definition',
            definition='tubs means cups. tubs is an object word like boxes or bags.',
            calibration=_calibration(
                'how many blue tubs does aster have?',
                [init('aster', 'cups', 'blue', 5)]),
            heldout=[_heldout(
                'base-tubs-0', 'aster eats 2 red tubs.',
                [init('aster', 'cups', 'red', 6)],
                objective('sub', 'aster', 'cups', 'red', 2), 4)]),
        dict(
            id='tomes', group='noisy_definition',
            definition='tomes means pens. tomes is an object word like boxes or bags.',
            calibration=_calibration(
                'how many yellow tomes does aster have?',
                [init('aster', 'pens', 'yellow', 4)]),
            heldout=[_heldout(
                'base-tomes-0', 'how many red tomes does aster have left?',
                [init('aster', 'pens', 'red', 7),
                 init('aster', 'pens', 'blue', 2),
                 dict(op='add', owner='aster', item='pens',
                      attribute='red', quantity=2)],
                objective('current', 'aster', 'pens', 'red'), 9)]),
        dict(
            id='indigo', group='multi_definition_context',
            definition='indigo means blue ochre means yellow both are colors like red or green',
            calibration=_calibration(
                'how many indigo apples does aster have?',
                [init('aster', 'apples', 'blue', 5),
                 init('aster', 'apples', 'red', 3)]),
            heldout=[_heldout(
                'base-indigo-0', 'aster gets 2 indigo pears.',
                [init('aster', 'pears', 'blue', 4)],
                objective('add', 'aster', 'pears', 'blue', 2), 6)]),
        dict(
            id='ochre', group='multi_definition_context',
            definition='indigo means blue ochre means yellow both are colors like red or green',
            calibration=_calibration(
                'how many ochre pears did aster have initially?',
                [init('aster', 'pears', 'yellow', 6),
                 dict(op='add', owner='aster', item='pears',
                      attribute='yellow', quantity=2)]),
            heldout=[_heldout(
                'base-ochre-0', 'how many ochre bags does aster have?',
                [init('aster', 'bags', 'yellow', 4)],
                objective('current', 'aster', 'bags', 'yellow'), 4)]),
        dict(
            id='sacks', group='multi_definition_context',
            definition='sacks means bags vessels means cups both are objects like boxes or pens',
            calibration=_calibration(
                'how many red sacks does aster have?',
                [init('aster', 'bags', 'red', 4)]),
            heldout=[_heldout(
                'base-sacks-0', 'aster loses 2 green sacks.',
                [init('aster', 'bags', 'green', 7)],
                objective('sub', 'aster', 'bags', 'green', 2), 5)]),
        dict(
            id='vessels', group='multi_definition_context',
            definition='sacks means bags vessels means cups both are objects like boxes or pens',
            calibration=_calibration(
                'how many blue vessels does aster have?',
                [init('aster', 'cups', 'blue', 5)]),
            heldout=[_heldout(
                'base-vessels-0', 'how many yellow vessels did aster have initially?',
                [init('aster', 'cups', 'yellow', 6),
                 dict(op='add', owner='aster', item='cups',
                      attribute='yellow', quantity=2)],
                objective('initial', 'aster', 'cups', 'yellow'), 6)]),
        dict(
            id='obtains', group='multi_definition_context',
            definition='obtains means gets discards means loses both are actions like receives or eats',
            calibration=_calibration(
                'aster obtains 2 red apples.',
                [init('aster', 'apples', 'red', 6)]),
            heldout=[_heldout(
                'base-obtains-0', 'aster obtains 3 blue boxes.',
                [init('aster', 'boxes', 'blue', 4)],
                objective('add', 'aster', 'boxes', 'blue', 3), 7)]),
        dict(
            id='discards', group='multi_definition_context',
            definition='obtains means gets discards means loses both are actions like receives or eats',
            calibration=_calibration(
                'aster discards 2 green boxes.',
                [init('aster', 'boxes', 'green', 7)]),
            heldout=[_heldout(
                'base-discards-0', 'aster discards 2 yellow bags.',
                [init('aster', 'bags', 'yellow', 8)],
                objective('sub', 'aster', 'bags', 'yellow', 2), 6)]),
        dict(
            id='collects', group='multi_definition_context',
            definition='collects means receives consumes means eats both are actions like gets or loses',
            calibration=_calibration(
                'aster collects 2 red apples.',
                [init('aster', 'apples', 'red', 5)]),
            heldout=[_heldout(
                'base-collects-0', 'aster collects 3 green cups.',
                [init('aster', 'cups', 'green', 4)],
                objective('add', 'aster', 'cups', 'green', 3), 7)]),
        dict(
            id='consumes', group='multi_definition_context',
            definition='collects means receives consumes means eats both are actions like gets or loses',
            calibration=_calibration(
                'aster consumes 2 blue pears.',
                [init('aster', 'pears', 'blue', 6)]),
            heldout=[_heldout(
                'base-consumes-0', 'aster consumes 3 red pens.',
                [init('aster', 'pens', 'red', 9)],
                objective('sub', 'aster', 'pens', 'red', 3), 6)]),
    ]


def build_negative_episodes():
    """Fail-closed checks: no binding should be created or overwritten."""
    return [
        dict(
            id='neg-slate-alternatives',
            definition='slate means blue or red.',
            calibration=_calibration(
                'how many slate apples does aster have?',
                [init('aster', 'apples', 'blue', 5),
                 init('aster', 'apples', 'red', 3)]),
            expected_status='ambiguous'),
        dict(
            id='neg-taupe-conjunction',
            definition='taupe means green and yellow.',
            calibration=_calibration(
                'how many taupe boxes does aster have?',
                [init('aster', 'boxes', 'green', 6),
                 init('aster', 'boxes', 'yellow', 4)]),
            expected_status='ambiguous'),
        dict(
            id='neg-cobalt-unknown-target',
            definition='cobalt means qwerty.',
            calibration=_calibration(
                'how many cobalt apples does aster have?',
                [init('aster', 'apples', 'blue', 5)]),
            expected_status='unresolved'),
        dict(
            id='neg-zinc-self-reference',
            definition='zinc means zinc.',
            calibration=_calibration(
                'how many zinc apples does aster have?',
                [init('aster', 'apples', 'blue', 5)]),
            expected_status='unresolved'),
        dict(
            id='neg-missing-surface',
            definition='means blue.',
            calibration=_calibration(
                'how many cobalt apples does aster have?',
                [init('aster', 'apples', 'blue', 5)]),
            expected_status='unresolved'),
        dict(
            id='neg-conflict-navy-red',
            definition='navy means red.',
            calibration=_calibration(
                'how many navy apples does aster have?',
                [init('aster', 'apples', 'red', 3)]),
            expected_status='conflict'),
        dict(
            id='neg-conflict-pouches-boxes',
            definition='pouches means boxes.',
            calibration=_calibration(
                'how many green pouches does aster have?',
                [init('aster', 'bags', 'green', 5)]),
            expected_status='conflict'),
    ]


def build_chain_episodes():
    """16 chain definitions increasing library size and alias depth to 3."""
    return [
        dict(id='azure', definition='azure means navy.',
             calibration=_calibration(
                 'how many azure apples does aster have?',
                 [init('aster', 'apples', 'blue', 5),
                  init('aster', 'apples', 'red', 3)])),
        dict(id='cerulean', definition='cerulean means azure.',
             calibration=_calibration(
                 'how many cerulean boxes does aster have?',
                 [init('aster', 'boxes', 'blue', 6)])),
        dict(id='ultramarine', definition='ultramarine means cerulean.',
             calibration=_calibration(
                 'how many ultramarine pears does aster have?',
                 [init('aster', 'pears', 'blue', 4)])),
        dict(id='scarlet', definition='scarlet means crimson.',
             calibration=_calibration(
                 'how many scarlet apples does aster have?',
                 [init('aster', 'apples', 'red', 5)])),
        dict(id='vermilion', definition='vermilion means scarlet.',
             calibration=_calibration(
                 'how many vermilion pens does aster have?',
                 [init('aster', 'pens', 'red', 7)])),
        dict(id='jade', definition='jade means emerald.',
             calibration=_calibration(
                 'how many jade boxes does aster have?',
                 [init('aster', 'boxes', 'green', 6)])),
        dict(id='mint', definition='mint means jade.',
             calibration=_calibration(
                 'how many mint bags does aster have?',
                 [init('aster', 'bags', 'green', 4)])),
        dict(id='pales', definition='pales means ochre.',
             calibration=_calibration(
                 'how many pales pears does aster have?',
                 [init('aster', 'pears', 'yellow', 6)])),
        dict(id='ivory', definition='ivory means pales.',
             calibration=_calibration(
                 'how many ivory apples does aster have?',
                 [init('aster', 'apples', 'yellow', 5)])),
        dict(id='gains', definition='gains means obtains.',
             calibration=_calibration(
                 'aster gains 2 red apples.',
                 [init('aster', 'apples', 'red', 6)])),
        dict(id='presents', definition='presents means gains.',
             calibration=_calibration(
                 'aster presents 2 blue pears.',
                 [init('aster', 'pears', 'blue', 4)])),
        dict(id='forfeits', definition='forfeits means discards.',
             calibration=_calibration(
                 'aster forfeits 2 green boxes.',
                 [init('aster', 'boxes', 'green', 7)])),
        dict(id='rejects', definition='rejects means forfeits.',
             calibration=_calibration(
                 'aster rejects 2 yellow bags.',
                 [init('aster', 'bags', 'yellow', 8)])),
        dict(id='hoards', definition='hoards means sacks.',
             calibration=_calibration(
                 'how many red hoards does aster have?',
                 [init('aster', 'bags', 'red', 4)])),
        dict(id='flagons', definition='flagons means vessels.',
             calibration=_calibration(
                 'how many blue flagons does aster have?',
                 [init('aster', 'cups', 'blue', 5)])),
        dict(id='finishes', definition='finishes means consumes.',
             calibration=_calibration(
                 'aster finishes 2 red apples.',
                 [init('aster', 'apples', 'red', 6)])),
    ]


def build_composition_probes():
    """12 held-out compositions using base + deep-chain aliases."""
    return [
        _heldout(
            'comp-cerulean-bundles',
            'how many cerulean bundles does aster have?',
            [init('aster', 'boxes', 'blue', 5),
             init('aster', 'boxes', 'red', 2)],
            objective('current', 'aster', 'boxes', 'blue'), 5),
        _heldout(
            'comp-ultramarine-add',
            'aster gets 2 ultramarine bundles.',
            [init('aster', 'boxes', 'blue', 4)],
            objective('add', 'aster', 'boxes', 'blue', 2), 6),
        _heldout(
            'comp-vermilion-tomes',
            'how many vermilion tomes does aster have?',
            [init('aster', 'pens', 'red', 7),
             init('aster', 'pens', 'blue', 2)],
            objective('current', 'aster', 'pens', 'red'), 7),
        _heldout(
            'comp-mint-sacks-initial',
            'how many mint sacks did aster have initially?',
            [init('aster', 'bags', 'green', 6),
             dict(op='add', owner='aster', item='bags', attribute='green',
                  quantity=2)],
            objective('initial', 'aster', 'bags', 'green'), 6),
        _heldout(
            'comp-presents-ivory',
            'aster presents 2 ivory pears.',
            [init('aster', 'pears', 'yellow', 4)],
            objective('add', 'aster', 'pears', 'yellow', 2), 6),
        _heldout(
            'comp-crimson-pouches',
            'how many crimson pouches does aster have?',
            [init('aster', 'bags', 'red', 5)],
            objective('current', 'aster', 'bags', 'red'), 5),
        _heldout(
            'comp-rejects-emerald',
            'aster rejects 2 emerald bundles.',
            [init('aster', 'boxes', 'green', 7)],
            objective('sub', 'aster', 'boxes', 'green', 2), 5),
        _heldout(
            'comp-azure-vessels-left',
            'how many azure vessels does aster have left?',
            [init('aster', 'cups', 'blue', 7),
             dict(op='add', owner='aster', item='cups', attribute='blue',
                  quantity=2)],
            objective('current', 'aster', 'cups', 'blue'), 9),
        _heldout(
            'comp-forfeits-saffron',
            'aster forfeits 2 saffron sacks.',
            [init('aster', 'bags', 'yellow', 6)],
            objective('sub', 'aster', 'bags', 'yellow', 2), 4),
        _heldout(
            'comp-pales-apples',
            'how many pales apples does aster have?',
            [init('aster', 'apples', 'yellow', 5)],
            objective('current', 'aster', 'apples', 'yellow'), 5),
        _heldout(
            'comp-hoards-red',
            'how many red hoards does aster have?',
            [init('aster', 'bags', 'red', 4)],
            objective('current', 'aster', 'bags', 'red'), 4),
        _heldout(
            'comp-scarlet-tomes-loses',
            'aster loses 2 scarlet tomes.',
            [init('aster', 'pens', 'red', 6)],
            objective('sub', 'aster', 'pens', 'red', 2), 4),
    ]


def stepb_queries(episodes):
    rows = []
    for episode in episodes:
        for query in episode['heldout']:
            rows.append(dict(episode=episode['id'],
                             group=episode.get('group'), **query))
    return rows
