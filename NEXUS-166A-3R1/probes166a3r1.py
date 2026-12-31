"""NEXUS-166A-3R1 probes: 166A-3 with native-limit-compliant counterfactual world.

NEXUS-166A-3 failed only because the five shared counterfactual probes used a
world with 5 distinct inventory groups, exceeding the frozen native VM limit
of 4 groups (quant086.plan_for: len(groups) > 4).  All architecture/integrity
gates passed; the 5 probes could not execute natively and cascaded into
baseline/ablation/cold-reload gate failures.

This fresh version imports the delivered NEXUS-166A-3 probe definitions
read-only and replaces only that shared counterfactual world with 4 groups:
- bella cups blue 7
- nora cups blue 3
- bella cups red 4
- bella boxes red 9
All five counterfactual probes still have their same expected objectives and
answers; no earlier file is modified.
"""

from copy import deepcopy

from probes166a import init
from probes166a3 import (
    build_streams as _build_streams,
    build_explanation_episodes as _build_explanation_episodes,
    build_conflict_episodes as _build_conflict_episodes,
    build_query_probes as _build_query_probes,
    NEW_ALIASES, PRIOR_BINDINGS, PRIOR_CATEGORIES)


COUNTERFACTUAL_IDS = (
    'c-owner-bella',
    'c-owner-nora',
    'c-attr-red',
    'c-item-boxes',
    'c-mixed-virel-boxes',
)


def _counterfactual_world():
    return [
        init('bella', 'cups', 'blue', 7),
        init('nora', 'cups', 'blue', 3),
        init('bella', 'cups', 'red', 4),
        init('bella', 'boxes', 'red', 9),
    ]


def build_streams():
    return deepcopy(_build_streams())


def build_explanation_episodes():
    return deepcopy(_build_explanation_episodes())


def build_conflict_episodes():
    return deepcopy(_build_conflict_episodes())


def build_query_probes():
    bundle = deepcopy(_build_query_probes())
    world = _counterfactual_world()
    updated = []
    for probe in bundle['query']:
        if probe['id'] in COUNTERFACTUAL_IDS:
            probe['world'] = deepcopy(world)
            updated.append(probe['id'])
    if set(updated) != set(COUNTERFACTUAL_IDS):
        raise RuntimeError(
            'Counterfactual probe set mismatch: '
            f'{sorted(updated)} vs {sorted(COUNTERFACTUAL_IDS)}')
    return bundle
