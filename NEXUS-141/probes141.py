"""NEXUS-141 semantic induction from observed consequences.

No explicit definition (`X means Y`) is given for the new action words.
Observations are independent initial states + action utterances + observed
final quantities.  The learner must find native-compatible action hypotheses
from the frozen model's known action lexicon, then answer held-out queries
using the induced effect class.

Expected outcomes/answers are evaluator-only and never stored in the induced
journal.
"""


def init(owner, item, attribute, quantity):
    return dict(op='init', owner=owner, item=item, attribute=attribute,
                quantity=quantity)


def objective(op, owner, item, attribute, quantity=None):
    result = dict(op=op, owner=owner, item=item, attribute=attribute)
    if quantity is not None:
        result['quantity'] = int(quantity)
    return result


def build_induction_episodes():
    """Observation-only action episodes (no explicit lexical definition)."""
    return [
        dict(
            id='daxes', surface='daxes', expected_status='effect_resolved',
            expected_effects=['add'],
            observations=[
                dict(
                    id='daxes-obs-0',
                    action_text='aster daxes 3 red apples.',
                    initial_world=[init('aster', 'apples', 'red', 5)],
                    observed_final=8,
                    initial_text='aster initially has 5 red apples.',
                    final_text='aster now has 8 red apples.'),
                dict(
                    id='daxes-obs-1',
                    action_text='mira daxes 2 blue boxes.',
                    initial_world=[init('mira', 'boxes', 'blue', 7)],
                    observed_final=9,
                    initial_text='mira initially has 7 blue boxes.',
                    final_text='mira now has 9 blue boxes.'),
            ]),
        dict(
            id='blorps', surface='blorps', expected_status='effect_resolved',
            expected_effects=['sub'],
            observations=[
                dict(
                    id='blorps-obs-0',
                    action_text='aster blorps 2 red pens.',
                    initial_world=[init('aster', 'pens', 'red', 9)],
                    observed_final=7,
                    initial_text='aster initially has 9 red pens.',
                    final_text='aster now has 7 red pens.'),
                dict(
                    id='blorps-obs-1',
                    action_text='mira blorps 3 green bags.',
                    initial_world=[init('mira', 'bags', 'green', 10)],
                    observed_final=7,
                    initial_text='mira initially has 10 green bags.',
                    final_text='mira now has 7 green bags.'),
            ]),
        dict(
            id='zaps', surface='zaps', expected_status='inconsistent',
            expected_effects=[],
            observations=[
                dict(
                    id='zaps-obs-0',
                    action_text='aster zaps 3 red apples.',
                    initial_world=[init('aster', 'apples', 'red', 5)],
                    observed_final=9,
                    initial_text='aster initially has 5 red apples.',
                    final_text='aster now has 9 red apples.'),
            ]),
        dict(
            id='plinks', surface='plinks', expected_status='inconsistent',
            expected_effects=[],
            observations=[
                dict(
                    id='plinks-obs-0',
                    action_text='aster plinks 2 red apples.',
                    initial_world=[init('aster', 'apples', 'red', 5)],
                    observed_final=7,
                    initial_text='aster initially has 5 red apples.',
                    final_text='aster now has 7 red apples.'),
                dict(
                    id='plinks-obs-1',
                    action_text='mira plinks 3 blue boxes.',
                    initial_world=[init('mira', 'boxes', 'blue', 8)],
                    observed_final=5,
                    initial_text='mira initially has 8 blue boxes.',
                    final_text='mira now has 5 blue boxes.'),
            ]),
    ]


def build_query_probes():
    """Held-out queries using induced action words in new situations."""
    return [
        dict(
            id='q-daxes-chatgpt-wording',
            category='chatgpt_exact_wording',
            action_surface='daxes',
            action_text='john daxes 6 green cups.',
            initial_world=[init('john', 'cups', 'green', 4)],
            query_text='how many green cups does john have now?',
            expected_action_objective=objective(
                'add', 'john', 'cups', 'green', 6),
            expected_query_objective=objective(
                'current', 'john', 'cups', 'green'),
            expected_answer=10),
        dict(
            id='q-daxes-canonical',
            category='canonical_template',
            action_surface='daxes',
            action_text='john daxes 6 green cups.',
            initial_world=[init('john', 'cups', 'green', 4)],
            query_text='how many green cups does john have left?',
            expected_action_objective=objective(
                'add', 'john', 'cups', 'green', 6),
            expected_query_objective=objective(
                'current', 'john', 'cups', 'green'),
            expected_answer=10),
        dict(
            id='q-daxes-bags',
            category='unseen_combination',
            action_surface='daxes',
            action_text='aster daxes 3 yellow bags.',
            initial_world=[init('aster', 'bags', 'yellow', 5)],
            query_text='how many yellow bags does aster have left?',
            expected_action_objective=objective(
                'add', 'aster', 'bags', 'yellow', 3),
            expected_query_objective=objective(
                'current', 'aster', 'bags', 'yellow'),
            expected_answer=8),
        dict(
            id='q-blorps-pens',
            category='canonical_template',
            action_surface='blorps',
            action_text='john blorps 2 red pens.',
            initial_world=[init('john', 'pens', 'red', 9)],
            query_text='how many red pens does john have left?',
            expected_action_objective=objective(
                'sub', 'john', 'pens', 'red', 2),
            expected_query_objective=objective(
                'current', 'john', 'pens', 'red'),
            expected_answer=7),
        dict(
            id='q-blorps-initial',
            category='initial_query',
            action_surface='blorps',
            action_text='aster blorps 3 green bags.',
            initial_world=[init('aster', 'bags', 'green', 8)],
            query_text='how many green bags did aster have initially?',
            expected_action_objective=objective(
                'sub', 'aster', 'bags', 'green', 3),
            expected_query_objective=objective(
                'initial', 'aster', 'bags', 'green'),
            expected_answer=8),
        dict(
            id='q-blorps-apples',
            category='unseen_combination',
            action_surface='blorps',
            action_text='aster blorps 2 red apples.',
            initial_world=[init('aster', 'apples', 'red', 6)],
            query_text='how many red apples does aster have left?',
            expected_action_objective=objective(
                'sub', 'aster', 'apples', 'red', 2),
            expected_query_objective=objective(
                'current', 'aster', 'apples', 'red'),
            expected_answer=4),
    ]
