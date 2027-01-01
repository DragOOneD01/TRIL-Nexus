"""Synthetic resource-budget / accounting reference checker (design/test only).

Implements the R2R2-R1 contract (R2R2 clarifications retained) in
RESOURCE_BUDGET_CONTRACT.md for synthetic non-cognitive fixtures. It is NOT a native adapter, NOT native metering and NOT
evidence of transactional guarantees.
"""

from __future__ import annotations

import copy

import tril_canonical as canon

UNAVAILABLE = 'UNAVAILABLE'
BUDGET_FIELDS = {
    'max_teach_items': ('integer', 1, None),
    'max_observe_items': ('integer', 1, None),
    'max_feedback_items': ('integer', 1, None),
    'max_query_chars': ('integer', 1, 100000),
    'max_wall_seconds': ('number_exclusive_zero', 0, None),
    'max_steps': ('integer', 0, None),
    'max_hrl_calls': ('integer', 0, None),
    'max_candidate_evaluations': ('integer', 0, None),
    'max_evidence_items': ('integer', 0, None),
    'max_wall_ms': ('integer', 0, None),
}
REQUIRED_BUDGET_FIELDS = (
    'max_teach_items', 'max_observe_items', 'max_feedback_items',
    'max_query_chars', 'max_wall_seconds', 'max_steps', 'max_hrl_calls',
    'max_candidate_evaluations', 'max_evidence_items',
)
METRIC_KEYS = ('steps', 'hrl_calls', 'candidate_evaluations',
               'wall_seconds', 'evidence_items_consumed')
EXPOSURE_KEYS = ('offered', 'processed', 'consumed', 'rejected')


def _is_int(value):
    return isinstance(value, int) and not isinstance(value, bool)


def _is_num(value):
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def _add_metric(a, b):
    if a == UNAVAILABLE or b == UNAVAILABLE:
        return UNAVAILABLE
    return a + b


def _default_cumulative():
    return {
        'exposure': {key: 0 for key in EXPOSURE_KEYS},
        'consumption': {
            'steps': 0, 'hrl_calls': 0, 'candidate_evaluations': 0,
            'wall_seconds': 0.0, 'evidence_items_consumed': 0,
        },
        'transport': {
            'attempts': 0, 'wall_seconds': 0.0,
            'administrative_wall_seconds': 0.0,
        },
        'startup': {
            'startup_count': 0, 'startup_wall_seconds': 0.0,
            'cold_reload_count': 0, 'cold_reload_wall_seconds': 0.0,
        },
        'cognitive_executions': 0,
    }


def _merge_cumulative(raw):
    out = _default_cumulative()
    if not isinstance(raw, dict):
        return out
    for section in ('exposure', 'consumption', 'transport', 'startup'):
        if isinstance(raw.get(section), dict):
            out[section].update(copy.deepcopy(raw[section]))
    if isinstance(raw.get('cognitive_executions'), int) and not isinstance(raw.get('cognitive_executions'), bool):
        out['cognitive_executions'] = raw['cognitive_executions']
    return out


def _validate_budgets(budgets):
    if not isinstance(budgets, dict):
        return 'budgets_missing'
    for key in budgets:
        if key not in BUDGET_FIELDS:
            return 'unknown_budget_field:' + str(key)
    for key in REQUIRED_BUDGET_FIELDS:
        if key not in budgets:
            return 'missing_budget_field:' + key
    for key, value in budgets.items():
        kind, minimum, maximum = BUDGET_FIELDS[key]
        if kind == 'integer':
            if not _is_int(value):
                return 'budget_type_invalid:' + key
            if value < minimum:
                return 'budget_range_invalid:' + key
            if maximum is not None and value > maximum:
                return 'budget_range_invalid:' + key
        else:
            if not _is_num(value) or value <= 0:
                return 'budget_range_invalid:' + key
    if 'max_wall_ms' in budgets:
        if float(budgets['max_wall_seconds']) * 1000.0 != float(budgets['max_wall_ms']):
            return 'max_wall_ms_alias_mismatch'
    return None


def _validate_metrics(metrics, label='metrics'):
    if not isinstance(metrics, dict):
        return 'metrics_missing', []
    for key in metrics:
        if key not in METRIC_KEYS and key != 'wall_ms':
            return 'unknown_metric:' + key, []
    unavailable = []
    for key in METRIC_KEYS:
        if key not in metrics:
            return 'missing_metric:' + key, []
        value = metrics[key]
        if value == UNAVAILABLE:
            unavailable.append(key)
        elif key == 'wall_seconds':
            if not _is_num(value) or value < 0:
                return 'metric_range_invalid:' + key, []
        else:
            if not _is_int(value) or value < 0:
                return 'metric_range_invalid:' + key, []
    if 'wall_ms' in metrics:
        value = metrics['wall_ms']
        if value == UNAVAILABLE:
            unavailable.append('wall_ms')
        elif not _is_int(value) or value < 0:
            return 'metric_range_invalid:wall_ms', []
    return None, unavailable


def _validate_cumulative(cum):
    for key in EXPOSURE_KEYS:
        value = cum['exposure'].get(key)
        if not _is_int(value) or value < 0:
            return 'invalid_prior_exposure'
    for key in ('steps', 'hrl_calls', 'candidate_evaluations',
                'evidence_items_consumed'):
        value = cum['consumption'].get(key)
        if value == UNAVAILABLE:
            continue
        if not _is_int(value) or value < 0:
            return 'invalid_prior_consumption'
    value = cum['consumption'].get('wall_seconds')
    if value != UNAVAILABLE and (not _is_num(value) or value < 0):
        return 'invalid_prior_consumption'
    if not _is_int(cum['transport'].get('attempts')) or cum['transport']['attempts'] < 0:
        return 'invalid_prior_transport'
    for key in ('wall_seconds', 'administrative_wall_seconds'):
        value = cum['transport'].get(key)
        if value == UNAVAILABLE:
            continue
        if not _is_num(value) or value < 0:
            return 'invalid_prior_transport'
    if not _is_int(cum['startup'].get('startup_count')) or cum['startup']['startup_count'] < 0:
        return 'invalid_prior_startup'
    if not _is_int(cum['startup'].get('cold_reload_count')) or cum['startup']['cold_reload_count'] < 0:
        return 'invalid_prior_startup'
    for key in ('startup_wall_seconds', 'cold_reload_wall_seconds'):
        value = cum['startup'].get(key)
        if value == UNAVAILABLE:
            continue
        if not _is_num(value) or value < 0:
            return 'invalid_prior_startup'
    if not _is_int(cum['cognitive_executions']) or cum['cognitive_executions'] < 0:
        return 'invalid_prior_cognitive_executions'
    return None


def _apply_transport(cum, transport):
    attempts = transport.get('attempts', 0)
    wall = transport.get('wall_seconds', 0.0)
    admin = transport.get('administrative_wall_seconds', 0.0)
    if not _is_int(attempts) or attempts < 0:
        return 'transport_attempts_invalid'
    for label, value in (('wall_seconds', wall),
                         ('administrative_wall_seconds', admin)):
        if value != UNAVAILABLE and (not _is_num(value) or value < 0):
            return 'transport_%s_invalid' % label
    cum['transport']['attempts'] += attempts
    cum['transport']['wall_seconds'] = _add_metric(
        cum['transport']['wall_seconds'], wall)
    cum['transport']['administrative_wall_seconds'] = _add_metric(
        cum['transport']['administrative_wall_seconds'], admin)
    return None


def _apply_startup(cum, startup):
    actual_startup = bool(startup.get('actual_startup', False))
    actual_cold = bool(startup.get('actual_cold_reload', False))
    components = [
        startup.get('process_start_seconds', 0.0),
        startup.get('checkpoint_load_seconds', 0.0),
        startup.get('learner_init_seconds', 0.0),
    ]
    for value in components:
        if value != UNAVAILABLE and (not _is_num(value) or value < 0):
            return 'startup_component_invalid'
    cold_seconds = startup.get('cold_reload_seconds', 0.0)
    if cold_seconds != UNAVAILABLE and (not _is_num(cold_seconds) or cold_seconds < 0):
        return 'cold_reload_seconds_invalid'
    if not actual_startup:
        if any(value != UNAVAILABLE and value != 0 for value in components):
            return 'startup_cost_without_actual_startup'
        startup_increment = 0.0
        startup_count_increment = 0
    else:
        startup_increment = 0.0
        for value in components:
            startup_increment = _add_metric(startup_increment, value)
        startup_count_increment = 1
        cum['startup']['startup_count'] += 1
        cum['startup']['startup_wall_seconds'] = _add_metric(
            cum['startup']['startup_wall_seconds'], startup_increment)
    if not actual_cold:
        if cold_seconds != UNAVAILABLE and cold_seconds != 0:
            return 'cold_reload_cost_without_actual_cold_reload'
        cold_increment = 0.0
        cold_count_increment = 0
    else:
        cold_increment = cold_seconds
        cold_count_increment = 1
        cum['startup']['cold_reload_count'] += 1
        cum['startup']['cold_reload_wall_seconds'] = _add_metric(
            cum['startup']['cold_reload_wall_seconds'], cold_increment)
    return {
        'startup_count_increment': startup_count_increment,
        'startup_increment_seconds': startup_increment,
        'cold_reload_count_increment': cold_count_increment,
        'cold_reload_increment_seconds': cold_increment,
    }


def _apply_event_execution(cum, exposure, metrics):
    for key in EXPOSURE_KEYS:
        cum['exposure'][key] += exposure.get(key, 0)
    for key in METRIC_KEYS:
        cum['consumption'][key] = _add_metric(
            cum['consumption'][key], metrics.get(key, 0))
    cum['cognitive_executions'] += 1


def _result(valid, outcome, reason, session_before, session_after,
            arm_after, extra=None):
    exposure_changed = bool(
        session_after['exposure'] != session_before['exposure'])
    cognitive_counted = bool(
        session_after['cognitive_executions']
        != session_before['cognitive_executions'])
    result = {
        'resource_contract_valid': bool(valid),
        'event_outcome': outcome,
        'reason_code': reason,
        'exposure_changed': exposure_changed,
        'cognitive_execution_counted': cognitive_counted,
        'cognitive_correctness_separate': True,
        'resource_exhausted_not_cognitive_answer': outcome == 'resource_exhausted',
        'session_after': session_after,
        'arm_after': arm_after,
    }
    if extra:
        result.update(extra)
    return result


def check_resource_case(case):
    data = case.get('input') or {}
    budgets = data.get('budgets')
    budget_error = _validate_budgets(budgets)
    prior = data.get('prior') or {}
    session_before = _merge_cumulative(prior.get('session'))
    arm_before = _merge_cumulative(prior.get('arm'))
    error = _validate_cumulative(session_before) or _validate_cumulative(arm_before)
    event = data.get('event')
    if budget_error or error or not isinstance(event, dict):
        return _result(False, 'invalid', budget_error or error or 'event_missing',
                       session_before, copy.deepcopy(session_before),
                       copy.deepcopy(arm_before))
    session_after = copy.deepcopy(session_before)
    arm_after = copy.deepcopy(arm_before)

    metrics = event.get('metrics')
    metrics_error, unavailable_metrics = _validate_metrics(metrics)
    if metrics_error:
        return _result(False, 'invalid', metrics_error, session_before,
                       session_after, arm_after)
    exposure = event.get('exposure') or {key: 0 for key in EXPOSURE_KEYS}
    for key in EXPOSURE_KEYS:
        if not _is_int(exposure.get(key)) or exposure.get(key) < 0:
            return _result(False, 'invalid', 'exposure_invalid', session_before,
                           session_after, arm_after)
    transport = event.get('transport') or {
        'attempts': 0, 'wall_seconds': 0.0,
        'administrative_wall_seconds': 0.0,
    }
    startup = event.get('startup') or {
        'actual_startup': False, 'process_start_seconds': 0.0,
        'checkpoint_load_seconds': 0.0, 'learner_init_seconds': 0.0,
        'actual_cold_reload': False, 'cold_reload_seconds': 0.0,
    }
    cognitive_executed = bool(event.get('cognitive_executed', False))
    replayed = bool(event.get('replayed', False))
    rejected_duplicate = bool(event.get('rejected_duplicate', False))
    budget_exhausted = bool(event.get('budget_exhausted', False))
    interrupted = bool(event.get('interrupted', False))
    op = event.get('op', 'teach')

    # Rejected conflicting duplicate: never execute or consume; actual
    # transport/administrative costs remain recorded.
    if rejected_duplicate:
        if cognitive_executed or any(exposure.get(k, 0) for k in EXPOSURE_KEYS) \
                or any(metrics.get(k) not in (0, UNAVAILABLE) for k in METRIC_KEYS):
            return _result(False, 'invalid',
                           'rejected_duplicate_must_not_execute_or_consume',
                           session_before, session_after, arm_after)
        err = _apply_transport(session_after, transport) \
            or _apply_transport(arm_after, transport)
        if err:
            return _result(False, 'invalid', err, session_before,
                           session_after, arm_after)
        startup_info = _apply_startup(session_after, startup)
        if isinstance(startup_info, str):
            return _result(False, 'invalid', startup_info, session_before,
                           session_after, arm_after)
        err = _apply_startup(arm_after, startup)
        if isinstance(err, str):
            return _result(False, 'invalid', err, session_before,
                           session_after, arm_after)
        return _result(
            True, 'rejected_duplicate', 'rejected_conflicting_duplicate',
            session_before, session_after, arm_after,
            {'transport_cost_counted': bool(
                transport.get('attempts', 0) > 0
                or transport.get('wall_seconds', 0) not in (0, UNAVAILABLE)
                or transport.get('administrative_wall_seconds', 0) not in (0, UNAVAILABLE)),
             'unavailable_metrics': unavailable_metrics,
             'startup_increment': startup_info})

    # Idempotent retry: no second exposure/cognitive execution; actual
    # transport/admin cost may be recorded and must not be hidden.
    if replayed:
        if cognitive_executed:
            return _result(False, 'invalid',
                           'idempotent_retry_must_not_reexecute_cognitive_event',
                           session_before, session_after, arm_after)
        if any(exposure.get(k, 0) for k in EXPOSURE_KEYS):
            return _result(False, 'invalid',
                           'idempotent_retry_must_not_duplicate_exposure',
                           session_before, session_after, arm_after)
        if any(metrics.get(k) not in (0, UNAVAILABLE) for k in METRIC_KEYS):
            return _result(False, 'invalid',
                           'idempotent_retry_must_not_report_second_cognitive_consumption',
                           session_before, session_after, arm_after)
        err = _apply_transport(session_after, transport) \
            or _apply_transport(arm_after, transport)
        if err:
            return _result(False, 'invalid', err, session_before,
                           session_after, arm_after)
        startup_info = _apply_startup(session_after, startup)
        if isinstance(startup_info, str):
            return _result(False, 'invalid', startup_info, session_before,
                           session_after, arm_after)
        err = _apply_startup(arm_after, startup)
        if isinstance(err, str):
            return _result(False, 'invalid', err, session_before,
                           session_after, arm_after)
        return _result(
            True, 'idempotent_replay',
            'idempotent_replay_no_new_exposure_cognitive_execution',
            session_before, session_after, arm_after,
            {'transport_cost_counted': bool(
                transport.get('attempts', 0) > 0
                or transport.get('wall_seconds', 0) not in (0, UNAVAILABLE)
                or transport.get('administrative_wall_seconds', 0) not in (0, UNAVAILABLE)),
             'unavailable_metrics': unavailable_metrics,
             'startup_increment': startup_info})

    # Static per-request/per-event limits (before native execution).
    item_count = event.get('item_count', 0)
    if not _is_int(item_count) or item_count < 0:
        return _result(False, 'invalid', 'item_count_invalid', session_before,
                       session_after, arm_after)
    evidence_offered = event.get('evidence_items_offered', item_count)
    if not _is_int(evidence_offered) or evidence_offered < 0:
        return _result(False, 'invalid', 'evidence_items_offered_invalid',
                       session_before, session_after, arm_after)
    limit_violations = []
    if op == 'teach' and item_count > budgets['max_teach_items']:
        limit_violations.append('max_teach_items')
    if op == 'observe' and item_count > budgets['max_observe_items']:
        limit_violations.append('max_observe_items')
    if op == 'feedback' and item_count > budgets['max_feedback_items']:
        limit_violations.append('max_feedback_items')
    if op == 'query':
        payload = event.get('query_payload')
        if payload is not None:
            query_chars = len(canon.canonicalize(payload))
        else:
            query_chars = event.get('query_chars', 0)
            if not _is_int(query_chars) or query_chars < 0:
                return _result(False, 'invalid', 'query_chars_invalid',
                               session_before, session_after, arm_after)
        if query_chars > budgets['max_query_chars']:
            limit_violations.append('max_query_chars')
    if evidence_offered > budgets['max_evidence_items']:
        limit_violations.append('max_evidence_items')
    if limit_violations:
        return _result(
            True, 'resource_exhausted', 'budget_exceeded_before_execution',
            session_before, session_after, arm_after,
            {'budget_exhausted': True,
             'limit_violations': limit_violations,
             'cognitive_execution_counted': False})

    runtime_violations = []
    if metrics['steps'] != UNAVAILABLE and metrics['steps'] > budgets['max_steps']:
        runtime_violations.append('max_steps')
    if metrics['hrl_calls'] != UNAVAILABLE and metrics['hrl_calls'] > budgets['max_hrl_calls']:
        runtime_violations.append('max_hrl_calls')
    if metrics['candidate_evaluations'] != UNAVAILABLE \
            and metrics['candidate_evaluations'] > budgets['max_candidate_evaluations']:
        runtime_violations.append('max_candidate_evaluations')
    if metrics['wall_seconds'] != UNAVAILABLE \
            and metrics['wall_seconds'] > budgets['max_wall_seconds']:
        runtime_violations.append('max_wall_seconds')
    runtime_exhausted = bool(runtime_violations or budget_exhausted)

    # Record actual execution consumption/exposure when native execution ran
    # (including partial runtime exhaustion/interruption); pre-execution
    # exhaustion has cognitive_executed=false.
    if cognitive_executed:
        _apply_event_execution(session_after, exposure, metrics)
        _apply_event_execution(arm_after, exposure, metrics)
    err = _apply_transport(session_after, transport) \
        or _apply_transport(arm_after, transport)
    if err:
        return _result(False, 'invalid', err, session_before, session_after,
                       arm_after)
    startup_info = _apply_startup(session_after, startup)
    if isinstance(startup_info, str):
        return _result(False, 'invalid', startup_info, session_before,
                       session_after, arm_after)
    err = _apply_startup(arm_after, startup)
    if isinstance(err, str):
        return _result(False, 'invalid', err, session_before, session_after,
                       arm_after)

    extra = {
        'unavailable_metrics': unavailable_metrics,
        'startup_increment': startup_info,
        'runtime_violations': runtime_violations,
        'budget_enforcement_status': (
            'NOT_ENFORCEABLE_UNAVAILABLE' if unavailable_metrics else 'ENFORCED'),
        'transport_cost_counted': bool(
            transport.get('attempts', 0) > 0
            or transport.get('wall_seconds', 0) not in (0, UNAVAILABLE)
            or transport.get('administrative_wall_seconds', 0) not in (0, UNAVAILABLE)),
    }
    if runtime_exhausted:
        extra['budget_exhausted'] = True
        extra['cognitive_outcome_correct'] = event.get('cognitive_outcome_correct')
        return _result(
            True, 'resource_exhausted', 'runtime_budget_exhausted',
            session_before, session_after, arm_after, extra)
    if interrupted:
        extra['cognitive_outcome_correct'] = event.get('cognitive_outcome_correct')
        return _result(
            True, 'interrupted_failure', 'interrupted_execution_partial_accounting',
            session_before, session_after, arm_after, extra)
    if unavailable_metrics:
        return _result(
            True, 'executed_with_unavailable_metric',
            'metric_unavailable_reported_not_zero',
            session_before, session_after, arm_after, extra)
    return _result(True, 'executed', 'event_accounted', session_before,
                   session_after, arm_after, extra)
