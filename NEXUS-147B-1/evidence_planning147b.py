"""NEXUS-147B-1 evidence-need derivation and HRL Frontier selection.

Evidence needs are derived from public native issue/state (missing world facts,
category ambiguity, unsupported native operation, category_unknown,
contradictory evidence), never from evaluator expected labels. Candidate
evidence needs are supplied to the frozen HRL Frontier selector as
candidate -> goal edges; HRL predicts reachability; unique maximum selects,
ties/no reachable -> no selection (no Python fallback).
"""


def native_supported_operations():
    from quant086 import ROLE_ORDER, QUESTIONS
    return set(ROLE_ORDER) | set(QUESTIONS)


def select_evidence_need(selector, candidate_needs, goals, case_id):
    evidence_sets = [set(need.get('addresses') or [])
                     for need in candidate_needs]
    selection = selector.evaluate(
        evidence_sets, list(goals), case_id, 'NEXUS-147B-1')
    selected_need = None
    if (selection.get('status') == 'HRL_SELECTED'
            and selection.get('selected_index') is not None):
        selected_need = candidate_needs[selection['selected_index']]
    return dict(
        status=selection.get('status'),
        selected_index=selection.get('selected_index'),
        selected_need=selected_need,
        selection=selection,
    )


def derive_missing_fact_needs(objective, issue_kind):
    target = {
        'owner': objective.get('owner'),
        'item': objective.get('item'),
        'attribute': objective.get('attribute'),
        'op': objective.get('op'),
    }
    return [
        dict(kind='missing_world_fact', target=target,
             addresses=['resolve_original'], derived_from=issue_kind),
        dict(kind='definition_or_clarification', target=target,
             addresses=[], derived_from=issue_kind),
    ]


def derive_ambiguity_needs(outcome):
    surfaces = sorted(outcome.get('compatible_surfaces') or [])
    target = {
        'surface': outcome.get('word'),
        'category': outcome.get('category'),
        'hypotheses': surfaces,
        'status': outcome.get('status'),
    }
    addresses = ['resolve:ambiguity'] if surfaces else []
    return [
        dict(kind='distinguishing_observation', target=target,
             addresses=addresses, derived_from='partial_category_evidence'),
        dict(kind='definition_or_clarification', target=target,
             addresses=[], derived_from='partial_category_evidence'),
    ]


def derive_unsupported_operation_needs(required_operation, supported):
    target = dict(operation=required_operation,
                  supported_in_native_schema=bool(supported))
    addresses = [] if supported else ['resolve:operation']
    return [
        dict(kind='missing_native_operation', target=target,
             addresses=addresses, derived_from='native_operation_schema'),
        dict(kind='definition_or_clarification', target=target,
             addresses=[], derived_from='native_operation_schema'),
    ]


def derive_category_unknown_needs(outcome):
    target = {
        'surface': outcome.get('word'),
        'category_status': outcome.get('category_status'),
        'candidate_surfaces': sorted(
            outcome.get('compatible_surfaces') or []),
    }
    return [
        dict(kind='category_evidence_request', target=target,
             addresses=['resolve:category_unknown'],
             derived_from='category_unknown'),
        dict(kind='definition_or_clarification', target=target,
             addresses=[], derived_from='category_unknown'),
    ]


def derive_contradiction_needs(audit):
    target = {
        'contradictions': audit.get('contradictions') or [],
        'invalid_ids': sorted(
            key for key, row in audit['states'].items()
            if row.get('state') == 'INVALID'),
    }
    return [
        dict(kind='resolve_contradiction', target=target,
             addresses=['resolve:contradiction'], derived_from='evidence_conflict'),
        dict(kind='definition_or_clarification', target=target,
             addresses=[], derived_from='evidence_conflict'),
    ]
