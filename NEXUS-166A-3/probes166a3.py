"""NEXUS-166A-3 probes: generalization, explanation chains and contrasts.

Fresh versioned probes built read-only on 166A-2 acquisition assets:
- reuses the 166A-2 acquisition streams (166A-1 surfaces + luma) and the
  base explanation definitions (kora=red, bela=cups, nira=gets);
- adds transitive/chain explanation definitions (sola->kora, virel->sola,
  fela->bela, tavi->nira, ruvo->tavi) and conflicting re-definition probes;
- adds template/phrasing coverage for all 4 query templates (current have /
  have left; initial have initially / start with), temporal current-vs-initial
  contrasts over the same world/event, all canonical action templates via
  gets/receives (vrin) and eats/loses (dral), action-then-initial contrasts,
  two/three-action sequences, multi-owner/counterfactual grounding probes and
  fail-closed negative probes (retracted zora, unknown flarg/quen, missing
  aliases under baseline journals).
All stimuli are newly authored; no third-party data/answers.
"""

from copy import deepcopy

from probes166a import init, objective
from probes166a2 import (
    build_streams as build_streams166a2,
    build_explanation_episodes as build_explanation_episodes166a2)


def _event(op, owner, item, attribute, quantity):
    return dict(op=op, owner=owner, item=item, attribute=attribute,
                quantity=int(quantity))


def build_streams():
    return deepcopy(build_streams166a2())


def build_explanation_episodes():
    episodes = deepcopy(build_explanation_episodes166a2())
    episodes.extend([
        dict(id='sola', surface='sola', definition='sola means kora.',
             calibration=dict(
                 text='how many sola boxes does bella have?',
                 world=[init('bella', 'boxes', 'red', 4),
                        init('bella', 'boxes', 'blue', 2)]),
             expected_target='red'),
        dict(id='virel', surface='virel', definition='virel means sola.',
             calibration=dict(
                 text='how many virel pears does bella have?',
                 world=[init('bella', 'pears', 'red', 3),
                        init('bella', 'pears', 'blue', 1)]),
             expected_target='red'),
        dict(id='fela', surface='fela', definition='fela means bela.',
             calibration=dict(
                 text='how many blue fela does bella have?',
                 world=[init('bella', 'cups', 'blue', 6),
                        init('bella', 'boxes', 'blue', 2)]),
             expected_target='cups'),
        dict(id='tavi', surface='tavi', definition='tavi means nira.',
             calibration=dict(
                 text='aster tavi 2 blue bags.',
                 world=[init('aster', 'bags', 'blue', 4)]),
             expected_target='gets'),
        dict(id='ruvo', surface='ruvo', definition='ruvo means tavi.',
             calibration=dict(
                 text='bella ruvo 3 red pens.',
                 world=[init('bella', 'pens', 'red', 5)]),
             expected_target='gets'),
    ])
    return episodes


def build_conflict_episodes():
    return [
        dict(id='conflict-kora-blue', surface='kora',
             definition='kora means blue.',
             calibration=dict(
                 text='how many kora apples does aster have?',
                 world=[init('aster', 'apples', 'red', 5),
                        init('aster', 'apples', 'blue', 2)]),
             expected_existing='red', expected_proposed='blue'),
        dict(id='conflict-nira-loses', surface='nira',
             definition='nira means loses.',
             calibration=dict(
                 text='aster nira 2 red apples.',
                 world=[init('aster', 'apples', 'red', 5)]),
             expected_existing='gets', expected_proposed='loses'),
        dict(id='conflict-tavi-receives', surface='tavi',
             definition='tavi means receives.',
             calibration=dict(
                 text='aster tavi 2 red apples.',
                 world=[init('aster', 'apples', 'red', 5)]),
             expected_existing='gets', expected_proposed='receives'),
    ]


def build_query_probes():
    """Uniform probe schema for NEXUS-166A-3.

    Query probes: id, category, text, world, expected_objective,
      expected_answer, uses (surfaces), optional expect_no_commitment.
    Action probes: id, category, action_texts (list), initial_world,
      query_text, expected_action_objectives (list), expected_query_objective,
      expected_answer, uses, optional expect_no_commitment.
    """
    shared_world = [
        init('bella', 'cups', 'blue', 7),
        init('nora', 'cups', 'blue', 3),
        init('bella', 'boxes', 'blue', 9),
        init('bella', 'boxes', 'red', 9),
        init('bella', 'cups', 'red', 4),
    ]
    query_probes = [
        # Regression / prior 166A-2 level (retained under new journal).
        dict(id='r-dela-current', category='regression_166a2',
             text='how many luma dela does aster have?',
             world=[init('aster', 'cups', 'blue', 7),
                    init('aster', 'cups', 'red', 2),
                    init('aster', 'boxes', 'blue', 3)],
             expected_objective=objective('current', 'aster', 'cups', 'blue'),
             expected_answer=7, uses=['luma', 'dela']),
        dict(id='r-kora-bela', category='regression_166a2',
             text='how many kora bela does nora have?',
             world=[init('nora', 'cups', 'red', 5),
                    init('nora', 'cups', 'blue', 2),
                    init('nora', 'boxes', 'red', 1)],
             expected_objective=objective('current', 'nora', 'cups', 'red'),
             expected_answer=5, uses=['kora', 'bela']),
        dict(id='r-zora-no-commit', category='negative_retracted',
             text='how many zora pears does aster have?',
             world=[init('aster', 'pears', 'blue', 4),
                    init('aster', 'pears', 'red', 2)],
             expected_objective=None, expected_answer=None,
             expect_no_commitment=True, uses=['zora']),
        dict(id='r-quen-no-commit', category='negative_unacquired',
             text='how many quen apples does aster have?',
             world=[init('aster', 'apples', 'red', 4),
                    init('aster', 'apples', 'blue', 2)],
             expected_objective=None, expected_answer=None,
             expect_no_commitment=True, uses=['quen']),

        # All 4 query templates with acquired attribute+item (temporal event).
        dict(id='t-current-have-luma-dela',
             category='template_current_have',
             text='how many luma dela does bella have?',
             world=[init('bella', 'cups', 'blue', 7),
                    init('bella', 'cups', 'red', 2),
                    _event('add', 'bella', 'cups', 'blue', 2)],
             expected_objective=objective('current', 'bella', 'cups', 'blue'),
             expected_answer=9, uses=['luma', 'dela']),
        dict(id='t-current-left-luma-dela',
             category='template_current_left',
             text='how many luma dela does bella have left?',
             world=[init('bella', 'cups', 'blue', 7),
                    init('bella', 'cups', 'red', 2),
                    _event('add', 'bella', 'cups', 'blue', 2)],
             expected_objective=objective('current', 'bella', 'cups', 'blue'),
             expected_answer=9, uses=['luma', 'dela']),
        dict(id='t-initial-initially-luma-dela',
             category='template_initial_initially',
             text='how many luma dela did bella have initially?',
             world=[init('bella', 'cups', 'blue', 7),
                    init('bella', 'cups', 'red', 2),
                    _event('add', 'bella', 'cups', 'blue', 2)],
             expected_objective=objective('initial', 'bella', 'cups', 'blue'),
             expected_answer=7, uses=['luma', 'dela']),
        dict(id='t-initial-start-luma-dela',
             category='template_initial_start',
             text='how many luma dela did bella start with?',
             world=[init('bella', 'cups', 'blue', 7),
                    init('bella', 'cups', 'red', 2),
                    _event('add', 'bella', 'cups', 'blue', 2)],
             expected_objective=objective('initial', 'bella', 'cups', 'blue'),
             expected_answer=7, uses=['luma', 'dela']),

        # All 4 query templates with chain explanation surfaces.
        dict(id='t2-current-have-virel-fela',
             category='template_current_have_chain',
             text='how many virel fela does cyrus have?',
             world=[init('cyrus', 'cups', 'red', 5),
                    init('cyrus', 'cups', 'blue', 2),
                    _event('sub', 'cyrus', 'cups', 'red', 1)],
             expected_objective=objective('current', 'cyrus', 'cups', 'red'),
             expected_answer=4, uses=['virel', 'fela']),
        dict(id='t2-current-left-virel-fela',
             category='template_current_left_chain',
             text='how many virel fela does cyrus have left?',
             world=[init('cyrus', 'cups', 'red', 5),
                    init('cyrus', 'cups', 'blue', 2),
                    _event('sub', 'cyrus', 'cups', 'red', 1)],
             expected_objective=objective('current', 'cyrus', 'cups', 'red'),
             expected_answer=4, uses=['virel', 'fela']),
        dict(id='t2-initial-initially-virel-fela',
             category='template_initial_initially_chain',
             text='how many virel fela did cyrus have initially?',
             world=[init('cyrus', 'cups', 'red', 5),
                    init('cyrus', 'cups', 'blue', 2),
                    _event('sub', 'cyrus', 'cups', 'red', 1)],
             expected_objective=objective('initial', 'cyrus', 'cups', 'red'),
             expected_answer=5, uses=['virel', 'fela']),
        dict(id='t2-initial-start-virel-fela',
             category='template_initial_start_chain',
             text='how many virel fela did cyrus start with?',
             world=[init('cyrus', 'cups', 'red', 5),
                    init('cyrus', 'cups', 'blue', 2),
                    _event('sub', 'cyrus', 'cups', 'red', 1)],
             expected_objective=objective('initial', 'cyrus', 'cups', 'red'),
             expected_answer=5, uses=['virel', 'fela']),

        # Single chain-alias probes.
        dict(id='e-sola-current', category='explanation_chain',
             text='how many sola pears does bella have?',
             world=[init('bella', 'pears', 'red', 6),
                    init('bella', 'pears', 'blue', 2)],
             expected_objective=objective('current', 'bella', 'pears', 'red'),
             expected_answer=6, uses=['sola']),
        dict(id='e-virel-current', category='explanation_chain',
             text='how many virel pears does bella have?',
             world=[init('bella', 'pears', 'red', 6),
                    init('bella', 'pears', 'blue', 2)],
             expected_objective=objective('current', 'bella', 'pears', 'red'),
             expected_answer=6, uses=['virel']),
        dict(id='e-fela-current', category='explanation_chain',
             text='how many blue fela does bella have?',
             world=[init('bella', 'cups', 'blue', 8),
                    init('bella', 'boxes', 'blue', 3)],
             expected_objective=objective('current', 'bella', 'cups', 'blue'),
             expected_answer=8, uses=['fela']),

        # Conflicts must not overwrite existing explanations.
        dict(id='e-conflict-kora-still-red', category='conflict_retention',
             text='how many kora apples does bella have?',
             world=[init('bella', 'apples', 'red', 4),
                    init('bella', 'apples', 'blue', 2)],
             expected_objective=objective('current', 'bella', 'apples', 'red'),
             expected_answer=4, uses=['kora']),

        # Multi-owner / attribute / item counterfactuals on one shared world.
        dict(id='c-owner-bella', category='counterfactual_owner',
             text='how many luma dela does bella have?',
             world=shared_world,
             expected_objective=objective('current', 'bella', 'cups', 'blue'),
             expected_answer=7, uses=['luma', 'dela']),
        dict(id='c-owner-nora', category='counterfactual_owner',
             text='how many luma dela does nora have?',
             world=shared_world,
             expected_objective=objective('current', 'nora', 'cups', 'blue'),
             expected_answer=3, uses=['luma', 'dela']),
        dict(id='c-attr-red', category='counterfactual_attribute',
             text='how many virel fela does bella have?',
             world=shared_world,
             expected_objective=objective('current', 'bella', 'cups', 'red'),
             expected_answer=4, uses=['virel', 'fela']),
        dict(id='c-item-boxes', category='counterfactual_item',
             text='how many kora boxes does bella have?',
             world=shared_world,
             expected_objective=objective('current', 'bella', 'boxes', 'red'),
             expected_answer=9, uses=['kora']),
        dict(id='c-mixed-virel-boxes', category='counterfactual_item',
             text='how many virel boxes does bella have?',
             world=shared_world,
             expected_objective=objective('current', 'bella', 'boxes', 'red'),
             expected_answer=9, uses=['virel']),
    ]

    action_probes = [
        # Prior 166A-2 action-state behavior retained.
        dict(id='r-vrin-state', category='regression_166a2_action',
             action_texts=['aster vrin 2 luma dela.'],
             initial_world=[init('aster', 'cups', 'blue', 6),
                            init('aster', 'cups', 'red', 1),
                            init('aster', 'boxes', 'blue', 2)],
             query_text='how many luma dela does aster have left?',
             expected_action_objectives=[
                 objective('add', 'aster', 'cups', 'blue', 2)],
             expected_query_objective=objective(
                 'current', 'aster', 'cups', 'blue'),
             expected_answer=8, uses=['vrin', 'luma', 'dela']),
        dict(id='r-dral-state', category='regression_166a2_action',
             action_texts=['aster dral 2 luma dela.'],
             initial_world=[init('aster', 'cups', 'blue', 9),
                            init('aster', 'cups', 'red', 1),
                            init('aster', 'boxes', 'blue', 2)],
             query_text='how many luma dela does aster have left?',
             expected_action_objectives=[
                 objective('sub', 'aster', 'cups', 'blue', 2)],
             expected_query_objective=objective(
                 'current', 'aster', 'cups', 'blue'),
             expected_answer=7, uses=['dral', 'luma', 'dela']),

        # Canonical action templates via synonym-expanded action surfaces.
        dict(id='t-action-add-vrin', category='template_action_add',
             action_texts=['bella vrin 3 luma dela.'],
             initial_world=[init('bella', 'cups', 'blue', 4),
                            init('bella', 'cups', 'red', 1)],
             query_text='how many luma dela does bella have left?',
             expected_action_objectives=[
                 objective('add', 'bella', 'cups', 'blue', 3)],
             expected_query_objective=objective(
                 'current', 'bella', 'cups', 'blue'),
             expected_answer=7, uses=['vrin', 'luma', 'dela']),
        dict(id='t-action-sub-dral', category='template_action_sub',
             action_texts=['bella dral 3 luma dela.'],
             initial_world=[init('bella', 'cups', 'blue', 10),
                            init('bella', 'cups', 'red', 1)],
             query_text='how many luma dela does bella have left?',
             expected_action_objectives=[
                 objective('sub', 'bella', 'cups', 'blue', 3)],
             expected_query_objective=objective(
                 'current', 'bella', 'cups', 'blue'),
             expected_answer=7, uses=['dral', 'luma', 'dela']),
        dict(id='t-action-add-tavi', category='template_action_add_chain',
             action_texts=['bella tavi 4 virel fela.'],
             initial_world=[init('bella', 'cups', 'red', 6),
                            init('bella', 'cups', 'blue', 1),
                            init('bella', 'boxes', 'red', 2)],
             query_text='how many virel fela does bella have left?',
             expected_action_objectives=[
                 objective('add', 'bella', 'cups', 'red', 4)],
             expected_query_objective=objective(
                 'current', 'bella', 'cups', 'red'),
             expected_answer=10, uses=['tavi', 'virel', 'fela']),
        dict(id='t-action-add-ruvo', category='template_action_add_chain2',
             action_texts=['bella ruvo 2 virel fela.'],
             initial_world=[init('bella', 'cups', 'red', 6),
                            init('bella', 'cups', 'blue', 1),
                            init('bella', 'boxes', 'red', 2)],
             query_text='how many virel fela does bella have left?',
             expected_action_objectives=[
                 objective('add', 'bella', 'cups', 'red', 2)],
             expected_query_objective=objective(
                 'current', 'bella', 'cups', 'red'),
             expected_answer=8, uses=['ruvo', 'virel', 'fela']),

        # Initial query after action must return the pre-action quantity.
        dict(id='t-initial-after-add', category='temporal_action_contrast',
             action_texts=['bella vrin 3 luma dela.'],
             initial_world=[init('bella', 'cups', 'blue', 4),
                            init('bella', 'cups', 'red', 1)],
             query_text='how many luma dela did bella have initially?',
             expected_action_objectives=[
                 objective('add', 'bella', 'cups', 'blue', 3)],
             expected_query_objective=objective(
                 'initial', 'bella', 'cups', 'blue'),
             expected_answer=4, uses=['vrin', 'luma', 'dela']),
        dict(id='t-initial-after-sub', category='temporal_action_contrast',
             action_texts=['bella dral 2 virel fela.'],
             initial_world=[init('bella', 'cups', 'red', 7),
                            init('bella', 'cups', 'blue', 1)],
             query_text='how many virel fela did bella have initially?',
             expected_action_objectives=[
                 objective('sub', 'bella', 'cups', 'red', 2)],
             expected_query_objective=objective(
                 'initial', 'bella', 'cups', 'red'),
             expected_answer=7, uses=['dral', 'virel', 'fela']),

        # Counterfactual action: action on nora leaves bella unchanged.
        dict(id='c-action-owner', category='counterfactual_action_owner',
             action_texts=['nora vrin 3 luma dela.'],
             initial_world=[init('nora', 'cups', 'blue', 10),
                            init('nora', 'cups', 'red', 1),
                            init('bella', 'cups', 'blue', 4),
                            init('bella', 'cups', 'red', 1)],
             query_text='how many luma dela does bella have left?',
             expected_action_objectives=[
                 objective('add', 'nora', 'cups', 'blue', 3)],
             expected_query_objective=objective(
                 'current', 'bella', 'cups', 'blue'),
             expected_answer=4, uses=['vrin', 'luma', 'dela']),
        dict(id='c-action-vrin-pair', category='counterfactual_action_effect',
             action_texts=['nora vrin 3 luma dela.'],
             initial_world=[init('nora', 'cups', 'blue', 10),
                            init('nora', 'cups', 'red', 1)],
             query_text='how many luma dela does nora have left?',
             expected_action_objectives=[
                 objective('add', 'nora', 'cups', 'blue', 3)],
             expected_query_objective=objective(
                 'current', 'nora', 'cups', 'blue'),
             expected_answer=13, uses=['vrin', 'luma', 'dela']),
        dict(id='c-action-dral-pair', category='counterfactual_action_effect',
             action_texts=['nora dral 3 luma dela.'],
             initial_world=[init('nora', 'cups', 'blue', 10),
                            init('nora', 'cups', 'red', 1)],
             query_text='how many luma dela does nora have left?',
             expected_action_objectives=[
                 objective('sub', 'nora', 'cups', 'blue', 3)],
             expected_query_objective=objective(
                 'current', 'nora', 'cups', 'blue'),
             expected_answer=7, uses=['dral', 'luma', 'dela']),

        # Action sequences (two and three acquired actions).
        dict(id='s-vrin-then-nira', category='action_sequence_two',
             action_texts=['bella vrin 5 luma dela.',
                           'bella nira 2 luma dela.'],
             initial_world=[init('bella', 'cups', 'blue', 4),
                            init('bella', 'cups', 'red', 1)],
             query_text='how many luma dela does bella have left?',
             expected_action_objectives=[
                 objective('add', 'bella', 'cups', 'blue', 5),
                 objective('add', 'bella', 'cups', 'blue', 2)],
             expected_query_objective=objective(
                 'current', 'bella', 'cups', 'blue'),
             expected_answer=11, uses=['vrin', 'nira', 'luma', 'dela']),
        dict(id='s-dral-then-tavi', category='action_sequence_two',
             action_texts=['bella dral 3 luma dela.',
                           'bella tavi 4 luma dela.'],
             initial_world=[init('bella', 'cups', 'blue', 10),
                            init('bella', 'cups', 'red', 1)],
             query_text='how many luma dela does bella have left?',
             expected_action_objectives=[
                 objective('sub', 'bella', 'cups', 'blue', 3),
                 objective('add', 'bella', 'cups', 'blue', 4)],
             expected_query_objective=objective(
                 'current', 'bella', 'cups', 'blue'),
             expected_answer=11, uses=['dral', 'tavi', 'luma', 'dela']),
        dict(id='s-three-actions', category='action_sequence_three',
             action_texts=['bella vrin 4 virel fela.',
                           'bella dral 2 virel fela.',
                           'bella ruvo 3 virel fela.'],
             initial_world=[init('bella', 'cups', 'red', 5),
                            init('bella', 'cups', 'blue', 1)],
             query_text='how many virel fela does bella have left?',
             expected_action_objectives=[
                 objective('add', 'bella', 'cups', 'red', 4),
                 objective('sub', 'bella', 'cups', 'red', 2),
                 objective('add', 'bella', 'cups', 'red', 3)],
             expected_query_objective=objective(
                 'current', 'bella', 'cups', 'red'),
             expected_answer=10,
             uses=['vrin', 'dral', 'ruvo', 'virel', 'fela']),

        # Conflict attempts must not change nira/tavi actions.
        dict(id='n-conflict-nira-still-add', category='conflict_retention',
             action_texts=['bella nira 2 red apples.'],
             initial_world=[init('bella', 'apples', 'red', 5)],
             query_text='how many red apples does bella have left?',
             expected_action_objectives=[
                 objective('add', 'bella', 'apples', 'red', 2)],
             expected_query_objective=objective(
                 'current', 'bella', 'apples', 'red'),
             expected_answer=7, uses=['nira']),
        dict(id='n-conflict-tavi-still-gets', category='conflict_retention',
             action_texts=['bella tavi 2 red apples.'],
             initial_world=[init('bella', 'apples', 'red', 5)],
             query_text='how many red apples does bella have left?',
             expected_action_objectives=[
                 objective('add', 'bella', 'apples', 'red', 2)],
             expected_query_objective=objective(
                 'current', 'bella', 'apples', 'red'),
             expected_answer=7, uses=['tavi']),

        # Fail-closed unknown action surface in a composition.
        dict(id='n-unknown-flarg-action', category='negative_unknown_action',
             action_texts=['aster flarg 2 red apples.'],
             initial_world=[init('aster', 'apples', 'red', 5)],
             query_text='how many red apples does aster have left?',
             expected_action_objectives=None,
             expected_query_objective=objective(
                 'current', 'aster', 'apples', 'red'),
             expected_answer=None, expect_no_commitment=True,
             uses=['flarg']),
    ]
    return dict(query=query_probes, action=action_probes)


NEW_ALIASES = ('sola', 'virel', 'fela', 'tavi', 'ruvo')
PRIOR_BINDINGS = ('kora', 'bela', 'nira')
PRIOR_CATEGORIES = ('dela', 'vrin', 'dral', 'luma')
