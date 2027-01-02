#!/usr/bin/env python3
"""NEXUS-173-D control configuration definitions (no evaluator reference import)."""

from __future__ import annotations

import copy

CONTROL_CONFIGS = {
    "A": {
        "name": "historical_justification_retrieval_only",
        "native": True,
        "retrieval_only": True,
        "reassess_evidence": False,
        "explore_alternatives": False,
        "hrl_enabled": False,
    },
    "B": {
        "name": "native_self_evaluation_existing_mechanisms_hrl",
        "native": True,
        "retrieval_only": False,
        "reassess_evidence": True,
        "explore_alternatives": True,
        "hrl_enabled": True,
    },
    "C": {
        "name": "native_self_evaluation_hrl_disabled",
        "native": True,
        "retrieval_only": False,
        "reassess_evidence": True,
        "explore_alternatives": True,
        "hrl_enabled": False,
    },
    "D": {
        "name": "classical_epistemic_verification_reference",
        "native": False,
        "evaluator_side": True,
    },
    "E": {
        "name": "self_evaluation_without_alternative_exploration",
        "native": True,
        "retrieval_only": False,
        "reassess_evidence": True,
        "explore_alternatives": False,
        "hrl_enabled": False,
    },
    "F": {
        "name": "self_evaluation_without_evidence_reassessment",
        "native": True,
        "retrieval_only": False,
        "reassess_evidence": False,
        "explore_alternatives": True,
        "hrl_enabled": False,
    },
}


def get_control(control_id):
    key = str(control_id).upper()
    if key not in CONTROL_CONFIGS:
        raise ValueError(f"unknown NEXUS-173-D control: {control_id}")
    return copy.deepcopy(CONTROL_CONFIGS[key])


def list_controls():
    return copy.deepcopy(CONTROL_CONFIGS)
