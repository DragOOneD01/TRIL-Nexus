"""NEXUS-146R2 probes: unseen surfaces and unseen natural-language variations.

R2 is a fresh generalization stage after NEXUS-146R1:
- new invented surfaces never used by NEXUS-145B / NEXUS-146 / NEXUS-146R1:
  glim (attribute), tora (item), nax (action), fep (unknown), bex (relation);
- reference Arm A stays structured observations (common format, no role);
- Arm B uses natural-language paraphrases with unseen variations:
  inventory verbs owns/holds/keeps, 'started with', singular items for quantity 1,
  answer cues 'the total is' / 'that gives' / 'the answer is', final cues
  'afterwards' / 'finally' / 'in the end', question-first and answer-before-question
  orders, and 'do they have' pronoun questions;
- Arm C distributes the same evidence across successive conversational turns
  with pronoun resolution (they/she);
- Arm D provides incomplete, ambiguous, contradictory or unsupported natural
  evidence and must fail closed.

Expected categories/statuses/surfaces are evaluator-only checks; runtime
observations carry only id/utterance/world/observed.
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
            id='glim', surface='glim',
            observations=[
                _obs('glim-obs-0', 'how many glim apples does aster have?',
                     [init('aster', 'apples', 'blue', 4),
                      init('aster', 'apples', 'green', 4),
                      init('aster', 'apples', 'red', 1)], 4),
                _obs('glim-obs-1', 'how many glim apples does aster have?',
                     [init('aster', 'apples', 'blue', 7),
                      init('aster', 'apples', 'green', 1),
                      init('aster', 'apples', 'red', 2)], 7),
                _obs('glim-obs-2', 'how many glim apples does aster have?',
                     [init('aster', 'apples', 'blue', 1),
                      init('aster', 'apples', 'green', 5),
                      init('aster', 'apples', 'red', 2)], 5),
            ],
            stages=[
                dict(id='glim-stage-1', count=1,
                     expected_status='partial',
                     expected_category='attribute', expected_effects=[],
                     expected_surfaces=['blue', 'green'],
                     expected_committed=False, expected_retracted=False),
                dict(id='glim-stage-2', count=2,
                     expected_status='resolved_unique',
                     expected_category='attribute', expected_effects=[],
                     expected_surfaces=['blue'],
                     expected_committed=True, expected_retracted=False),
                dict(id='glim-stage-3', count=3,
                     expected_status='category_unknown',
                     expected_category=None, expected_effects=[],
                     expected_surfaces=[],
                     expected_committed=False, expected_retracted=True),
            ]),
        dict(
            id='tora', surface='tora',
            observations=[
                _obs('tora-obs-0', 'how many blue tora does aster have?',
                     [init('aster', 'boxes', 'blue', 3),
                      init('aster', 'cups', 'blue', 3),
                      init('aster', 'apples', 'blue', 1)], 3),
                _obs('tora-obs-1', 'how many blue tora does aster have?',
                     [init('aster', 'boxes', 'blue', 1),
                      init('aster', 'cups', 'blue', 8),
                      init('aster', 'apples', 'blue', 2)], 8),
                _obs('tora-obs-2', 'how many blue tora does aster have?',
                     [init('aster', 'boxes', 'blue', 2),
                      init('aster', 'cups', 'blue', 9),
                      init('aster', 'apples', 'blue', 1)], 9),
            ],
            stages=[
                dict(id='tora-stage-1', count=1,
                     expected_status='partial',
                     expected_category='item', expected_effects=[],
                     expected_surfaces=['boxes', 'cups'],
                     expected_committed=False, expected_retracted=False),
                dict(id='tora-stage-2', count=2,
                     expected_status='resolved_unique',
                     expected_category='item', expected_effects=[],
                     expected_surfaces=['cups'],
                     expected_committed=True, expected_retracted=False),
                dict(id='tora-stage-3', count=3,
                     expected_status='resolved_unique',
                     expected_category='item', expected_effects=[],
                     expected_surfaces=['cups'],
                     expected_committed=True, expected_retracted=False),
            ]),
        dict(
            id='nax', surface='nax',
            observations=[
                _obs('nax-obs-0', 'aster nax 2 red apples.',
                     [init('aster', 'apples', 'red', 6)], 8),
                _obs('nax-obs-1', 'bella nax 5 blue boxes.',
                     [init('bella', 'boxes', 'blue', 4)], 9),
                _obs('nax-obs-2', 'aster nax 3 green bags.',
                     [init('aster', 'bags', 'green', 5)], 8),
            ],
            stages=[
                dict(id='nax-stage-1', count=1,
                     expected_status='effect_resolved',
                     expected_category='action', expected_effects=['add'],
                     expected_surfaces=['gets', 'receives'],
                     expected_committed=True, expected_retracted=False),
                dict(id='nax-stage-2', count=2,
                     expected_status='effect_resolved',
                     expected_category='action', expected_effects=['add'],
                     expected_surfaces=['gets', 'receives'],
                     expected_committed=True, expected_retracted=False),
                dict(id='nax-stage-3', count=3,
                     expected_status='effect_resolved',
                     expected_category='action', expected_effects=['add'],
                     expected_surfaces=['gets', 'receives'],
                     expected_committed=True, expected_retracted=False),
            ]),
        dict(
            id='fep', surface='fep',
            observations=[
                _obs('fep-obs-0', 'how many fep apples does aster have?',
                     [init('aster', 'apples', 'blue', 5),
                      init('aster', 'apples', 'green', 5),
                      init('aster', 'apples', 'red', 2)], 12),
            ],
            stages=[
                dict(id='fep-stage-1', count=1,
                     expected_status='category_unknown',
                     expected_category=None, expected_effects=[],
                     expected_surfaces=[],
                     expected_committed=False, expected_retracted=False),
            ]),
        dict(
            id='bex', surface='bex',
            observations=[
                _obs('bex-obs-0', 'the boxes are bex the cups',
                     [init('aster', 'boxes', 'blue', 3),
                      init('aster', 'cups', 'blue', 4)], 99),
            ],
            stages=[
                dict(id='bex-stage-1', count=1,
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
                id='q-glim-pears',
                category='category_retracted_word',
                role='attribute', surface='glim',
                query_text='how many glim pears does aster have?',
                world=[init('aster', 'pears', 'blue', 4),
                       init('aster', 'pears', 'green', 2),
                       init('aster', 'pears', 'red', 1)],
                expected_objective=objective(
                    'current', 'aster', 'pears', 'blue'),
                expected_answer=4),
            dict(
                id='q-tora-cups',
                category='category_retained_item',
                role='item', surface='tora',
                query_text='how many blue tora does aster have?',
                world=[init('aster', 'boxes', 'blue', 3),
                       init('aster', 'cups', 'blue', 7),
                       init('aster', 'apples', 'blue', 1)],
                expected_objective=objective(
                    'current', 'aster', 'cups', 'blue'),
                expected_answer=7),
        ],
        action=[
            dict(
                id='q-nax-pens',
                category='category_retained_action',
                action_surface='nax',
                action_text='dora nax 2 red pens.',
                initial_world=[init('dora', 'pens', 'red', 9)],
                query_text='how many red pens does dora have left?',
                expected_action_objective=objective(
                    'add', 'dora', 'pens', 'red', 2),
                expected_query_objective=objective(
                    'current', 'dora', 'pens', 'red'),
                expected_answer=11),
        ],
    )


def build_presentations(reference_streams):
    """Explicit natural (B) and conversational (C) paraphrases for R2 streams."""
    natural = {
        'glim': {
            'glim-obs-0': (
                'Aster owns four blue apples, four green apples and one red '
                'apple. How many glim apples does Aster have? The total is '
                'four.'),
            'glim-obs-1': (
                'How many glim apples does Aster have? Aster holds seven blue '
                'apples, one green apple and two red apples. That gives seven.'),
            'glim-obs-2': (
                'Aster keeps one blue apple, five green apples and two red '
                'apples. The answer is five. How many glim apples does Aster '
                'have?'),
        },
        'tora': {
            'tora-obs-0': (
                'Aster has three blue boxes, three blue cups and one blue '
                'apple. How many blue tora does Aster have? The answer is '
                'three.'),
            'tora-obs-1': (
                'How many blue tora does Aster have? Aster holds one blue box, '
                'eight blue cups and two blue apples. The total is eight.'),
            'tora-obs-2': (
                'Aster keeps two blue boxes, nine blue cups and one blue '
                'apple. That gives nine. How many blue tora does Aster have?'),
        },
        'nax': {
            'nax-obs-0': (
                'Aster started with six red apples. Aster nax two red apples. '
                'Afterwards Aster has eight red apples.'),
            'nax-obs-1': (
                'Bella owns four blue boxes. Bella nax five blue boxes. '
                'Finally Bella has nine blue boxes.'),
            'nax-obs-2': (
                'Aster holds five green bags. Aster nax three green bags. In '
                'the end Aster has eight green bags.'),
        },
        'fep': {
            'fep-obs-0': (
                'Aster owns five blue apples, five green apples and two red '
                'apples. How many fep apples does Aster have? The total is '
                'twelve.'),
        },
        'bex': {
            'bex-obs-0': (
                'Aster keeps three blue boxes and four blue cups. The boxes '
                'are bex the cups. The answer is ninety nine.'),
        },
    }
    conversational = {
        'glim': {
            'glim-obs-0': [
                'Aster owns four blue apples, four green apples and one red '
                'apple.',
                'How many glim apples do they have?',
                'The total is four.',
            ],
            'glim-obs-1': [
                'Aster holds seven blue apples, one green apple and two red '
                'apples.',
                'How many glim apples does Aster have?',
                'That gives seven.',
            ],
            'glim-obs-2': [
                'Aster keeps one blue apple, five green apples and two red '
                'apples.',
                'How many glim apples do they have?',
                'The answer is five.',
            ],
        },
        'tora': {
            'tora-obs-0': [
                'Aster has three blue boxes, three blue cups and one blue '
                'apple.',
                'How many blue tora do they have?',
                'The answer is three.',
            ],
            'tora-obs-1': [
                'Aster holds one blue box, eight blue cups and two blue '
                'apples.',
                'How many blue tora does Aster have?',
                'The total is eight.',
            ],
            'tora-obs-2': [
                'Aster keeps two blue boxes, nine blue cups and one blue '
                'apple.',
                'How many blue tora do they have?',
                'That gives nine.',
            ],
        },
        'nax': {
            'nax-obs-0': [
                'Aster started with six red apples.',
                'They nax two red apples.',
                'Afterwards they have eight red apples.',
            ],
            'nax-obs-1': [
                'Bella owns four blue boxes.',
                'She nax five blue boxes.',
                'Finally she has nine blue boxes.',
            ],
            'nax-obs-2': [
                'Aster holds five green bags.',
                'They nax three green bags.',
                'In the end they have eight green bags.',
            ],
        },
        'fep': {
            'fep-obs-0': [
                'Aster owns five blue apples, five green apples and two red '
                'apples.',
                'How many fep apples do they have?',
                'The total is twelve.',
            ],
        },
        'bex': {
            'bex-obs-0': [
                'Aster keeps three blue boxes and four blue cups.',
                'The boxes are bex the cups.',
                'The answer is ninety nine.',
            ],
        },
    }
    return dict(natural=natural, conversational=conversational)


def build_epistemic_probes():
    return [
        dict(
            id='epi-missing-answer',
            surface='glim',
            presentation=(
                'Aster owns five blue apples and two green apples. '
                'How many glim apples does Aster have?'),
            expected_extraction_status='incomplete',
            expected_status='category_unknown'),
        dict(
            id='epi-ambiguous-answer',
            surface='glim',
            presentation=(
                'Aster has five blue apples and two green apples. '
                'How many glim apples does Aster have? '
                'The total is five or two.'),
            expected_extraction_status='ambiguous',
            expected_status='category_unknown'),
        dict(
            id='epi-contradictory-init',
            surface='glim',
            presentation=(
                'Aster has five blue apples. Aster holds seven blue apples. '
                'How many glim apples does Aster have? The answer is five.'),
            expected_extraction_status='contradiction',
            expected_status='category_unknown'),
        dict(
            id='epi-relation-unsupported',
            surface='bex',
            presentation=(
                'Aster has three blue boxes and four blue cups. '
                'The boxes are bex the cups.'),
            expected_extraction_status='incomplete',
            expected_status='category_unknown'),
    ]
