"""NEXUS-166A-2 probes: stages 4-6 on the existing TRIL HRL/native loop.

Extends 166A-1 acquisition (attribute/item/action associations) with:
- luma attribute (retained blue) for composition/held-out combinations;
- stage 4 composition: acquired attribute+item in query; acquired action +
  attribute+item in state transform; two acquired actions in sequence;
- stage 5 unseen combinations: new owners/quantities/structures and unknown
  surface in composition (no commitment);
- stage 6 verbal explanation acquisition: explicit definitions for kora=red,
  bela=cups, nira=gets, verified by frozen model + native VM, tested on
  held-out/composed queries.
All stimuli newly authored; no third-party data/answers.
"""

from copy import deepcopy

from probes166a import (
    init, objective, _obs, build_streams as _base_streams,
    build_query_probes as _base_query_probes)


def build_streams():
    streams = deepcopy(_base_streams())
    # luma: retained attribute blue (no contradiction step) for composition.
    streams.append(dict(
        id='luma', surface='luma',
        observations=[
            _obs('luma-obs-0', 'how many luma apples does aster have?',
                 [init('aster', 'apples', 'blue', 5),
                  init('aster', 'apples', 'green', 5),
                  init('aster', 'apples', 'red', 2)], 5),
            _obs('luma-obs-1', 'how many luma apples does aster have?',
                 [init('aster', 'apples', 'blue', 6),
                  init('aster', 'apples', 'green', 2),
                  init('aster', 'apples', 'red', 1)], 6),
            _obs('luma-obs-2', 'how many luma apples does aster have?',
                 [init('aster', 'apples', 'blue', 7),
                  init('aster', 'apples', 'green', 1),
                  init('aster', 'apples', 'red', 1)], 7),
        ],
        stages=[
            dict(id='luma-stage-1', count=1, expected_status='partial',
                 expected_category='attribute', expected_effects=[],
                 expected_surfaces=['blue', 'green'],
                 expected_committed=False, expected_retracted=False),
            dict(id='luma-stage-2', count=2,
                 expected_status='resolved_unique',
                 expected_category='attribute', expected_effects=[],
                 expected_surfaces=['blue'],
                 expected_committed=True, expected_retracted=False),
            dict(id='luma-stage-3', count=3,
                 expected_status='resolved_unique',
                 expected_category='attribute', expected_effects=[],
                 expected_surfaces=['blue'],
                 expected_committed=True, expected_retracted=False),
        ]))
    return streams


def build_query_probes():
    probes = deepcopy(_base_query_probes())
    # Stage 4/5 composition probes are evaluated by custom multi-surface
    # expansion in run.py; format kept explicit and separate from base.
    probes['composition_attr_item'] = [
        dict(
            id='q-comp-luma-dela', category='stage4_attr_item_composition',
            text='how many luma dela does aster have?',
            world=[init('aster', 'cups', 'blue', 7),
                   init('aster', 'cups', 'red', 2),
                   init('aster', 'boxes', 'blue', 3)],
            expected_objective=objective(
                'current', 'aster', 'cups', 'blue'),
            expected_answer=7),
        dict(
            id='q-comp-luma-dela-novel',
            category='stage5_unseen_owner_quantity',
            text='how many luma dela does nora have?',
            world=[init('nora', 'cups', 'blue', 9),
                   init('nora', 'cups', 'red', 1),
                   init('nora', 'boxes', 'blue', 2)],
            expected_objective=objective(
                'current', 'nora', 'cups', 'blue'),
            expected_answer=9),
        dict(
            id='q-comp-unknown', category='contrast_unknown_surface',
            text='how many luma flarg does aster have?',
            world=[init('aster', 'cups', 'blue', 7),
                   init('aster', 'cups', 'red', 2)],
            expected_objective=None, expected_answer=None,
            expect_no_commitment=True),
    ]
    probes['composition_action'] = [
        dict(
            id='q-comp-vrin-dela',
            category='stage4_action_attr_item_composition',
            action_text='nora vrin 4 luma dela.',
            initial_world=[init('nora', 'cups', 'blue', 6),
                           init('nora', 'cups', 'red', 1),
                           init('nora', 'boxes', 'blue', 2)],
            query_text='how many luma dela does nora have left?',
            expected_action_objective=objective(
                'add', 'nora', 'cups', 'blue', 4),
            expected_query_objective=objective(
                'current', 'nora', 'cups', 'blue'),
            expected_answer=10),
        dict(
            id='q-comp-dral-dela',
            category='stage4_action_attr_item_composition',
            action_text='nora dral 2 luma dela.',
            initial_world=[init('nora', 'cups', 'blue', 10),
                           init('nora', 'cups', 'red', 1),
                           init('nora', 'boxes', 'blue', 2)],
            query_text='how many luma dela does nora have left?',
            expected_action_objective=objective(
                'sub', 'nora', 'cups', 'blue', 2),
            expected_query_objective=objective(
                'current', 'nora', 'cups', 'blue'),
            expected_answer=8),
    ]
    probes['composition_two_actions'] = [
        dict(
            id='q-comp-vrin-then-dral',
            category='stage4_two_acquired_actions_sequence',
            action_texts=['nora vrin 5 luma dela.',
                          'nora dral 2 luma dela.'],
            initial_world=[init('nora', 'cups', 'blue', 10),
                           init('nora', 'cups', 'red', 1),
                           init('nora', 'boxes', 'blue', 2)],
            query_text='how many luma dela does nora have left?',
            expected_query_objective=objective(
                'current', 'nora', 'cups', 'blue'),
            expected_answer=13),
    ]
    return probes


def build_explanation_episodes():
    return [
        dict(id='kora', surface='kora', definition='kora means red.',
             calibration=dict(
                 text='how many kora apples does aster have?',
                 world=[init('aster', 'apples', 'red', 5),
                        init('aster', 'apples', 'blue', 2)]),
             expected_target='red'),
        dict(id='bela', surface='bela', definition='bela means cups.',
             calibration=dict(
                 text='how many blue bela does aster have?',
                 world=[init('aster', 'cups', 'blue', 5),
                        init('aster', 'boxes', 'blue', 2)]),
             expected_target='cups'),
        dict(id='nira', surface='nira', definition='nira means gets.',
             calibration=dict(
                 text='aster nira 2 red apples.',
                 world=[init('aster', 'apples', 'red', 5)]),
             expected_target='gets'),
    ]


def build_explanation_probes():
    return [
        dict(
            id='mem-kora', surface='kora', role='attribute',
            text='how many kora pears does nora have?',
            world=[init('nora', 'pears', 'red', 6),
                   init('nora', 'pears', 'blue', 2)],
            expected_objective=objective(
                'current', 'nora', 'pears', 'red'),
            expected_answer=6),
        dict(
            id='mem-bela', surface='bela', role='item',
            text='how many blue bela does nora have?',
            world=[init('nora', 'cups', 'blue', 8),
                   init('nora', 'boxes', 'blue', 3)],
            expected_objective=objective(
                'current', 'nora', 'cups', 'blue'),
            expected_answer=8),
        dict(
            id='mem-nira', surface='nira', role='action',
            text='aster nira 2 red apples.',
            world=[init('aster', 'apples', 'red', 5)],
            expected_objective=objective(
                'add', 'aster', 'apples', 'red', 2),
            expected_answer=7),
        dict(
            id='mem-kora-bela', surface='kora', role='attribute',
            text='how many kora bela does nora have?',
            world=[init('nora', 'cups', 'red', 5),
                   init('nora', 'cups', 'blue', 2),
                   init('nora', 'boxes', 'red', 1)],
            expected_objective=objective(
                'current', 'nora', 'cups', 'red'),
            expected_answer=5),
    ]
