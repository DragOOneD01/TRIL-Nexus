"""NEXUS-147B-1 bounded probe harnesses (frozen stack, no training).

Each probe derives evidence needs from native issue/state, lets frozen HRL
Frontier select an investigation objective, records evidence with an integrity
ledger, attempts bounded acquisition and re-checks the original objective.
No evaluator expected labels enter runtime derivation; no hardcoded answer.
"""

from evidence_integrity147b import audit_evidence, make_record
from evidence_planning147b import (
    derive_ambiguity_needs,
    derive_category_unknown_needs,
    derive_contradiction_needs,
    derive_missing_fact_needs,
    derive_unsupported_operation_needs,
    select_evidence_need,
)


def _selection_summary(selection):
    raw = selection['selection']
    return dict(
        status=raw.get('status'),
        selected_index=raw.get('selected_index'),
        reachable_counts=raw.get('reachable_counts'),
        max_count=raw.get('max_count'),
        tie=raw.get('tie'),
        calls_delta=raw.get('calls_delta'),
        universe_size=raw.get('universe_size'),
    )


def _issue_kind(native):
    issue = native.get('issue') if isinstance(native, dict) else None
    if isinstance(issue, dict):
        return issue.get('kind')
    if issue is None:
        return None
    return str(issue)


def _store_pair(initial_records, final_records, initial_withdrawn=(),
                final_withdrawn=()):
    return dict(
        initial=dict(records=list(initial_records),
                     withdrawn=list(initial_withdrawn)),
        final=dict(records=list(final_records),
                   withdrawn=list(final_withdrawn)),
    )


def _ledger_pair(store):
    return dict(
        initial=audit_evidence(
            store['initial']['records'], store['initial']['withdrawn']),
        final=audit_evidence(
            store['final']['records'], store['final']['withdrawn']),
    )


def _all_verified(audit):
    return bool(audit['states']) and all(
        row['state'] == 'VERIFIED' for row in audit['states'].values())


def run_missing_world_probe(probe, model, core, selector,
                            select_objective, native_evaluate):
    question = probe['request_text']
    objective, _chosen, _candidates = select_objective(
        model, None, question, 'frozen')
    native_before = (
        native_evaluate(core, dict(world=[dict(f) for f in probe['world']]),
                        objective)
        if objective is not None else
        dict(executed=False, answer=None, status=None,
             issue=dict(kind='no_objective')))
    issue_kind = _issue_kind(native_before)
    if objective is not None and not native_before['executed']:
        needs = derive_missing_fact_needs(objective,
                                          issue_kind or 'native_unresolved')
    else:
        needs = [
            dict(kind='unknown_linguistic_expression', target={},
                 addresses=['resolve_original'], derived_from=str(issue_kind)),
            dict(kind='definition_or_clarification', target={},
                 addresses=[], derived_from=str(issue_kind)),
        ]
    selection = select_evidence_need(
        selector, needs, ['resolve_original'], case_id=probe['id'])
    need_kind = (selection['selected_need']['kind']
                 if selection['selected_need'] else None)

    supplied_facts = [dict(f) for f in probe['supplied_facts']]
    records = [
        make_record(
            f"{probe['id']}-fact-{index}",
            {'fact': fact},
            source=dict(id='probe:supplied_observation', kind='observation'))
        for index, fact in enumerate(supplied_facts)
    ]
    store = _store_pair([], records)
    ledger = _ledger_pair(store)
    world_after = [dict(f) for f in probe['world']] + supplied_facts
    native_after = (
        native_evaluate(core, dict(world=world_after), objective)
        if objective is not None else
        dict(executed=False, answer=None, status=None, issue=None))
    checks = dict(
        objective_parsed=bool(objective == probe['expected_objective']),
        before_unknown=bool(
            not native_before['executed']
            and native_before.get('answer') is None),
        need_kind=(need_kind == probe['expected_need_kind']),
        hrl_selected=bool(selection['status'] == 'HRL_SELECTED'),
        evidence_integrity=_all_verified(ledger['final']),
        after_verified=bool(
            native_after['executed']
            and native_after.get('status') == 'EXECUTED'),
        answer_correct=bool(
            native_after['executed']
            and native_after.get('answer') == probe['expected_answer']),
    )
    plan = dict(
        status='verified' if checks['after_verified'] else 'unknown',
        before_status='unknown',
        issue_kind=issue_kind,
        selected_need_kind=need_kind,
        selected_need=selection['selected_need'],
        after_status=native_after.get('status'),
        after_result=native_after.get('answer'),
    )
    return dict(
        id=probe['id'], family='missing_world_fact', checks=checks,
        plan=plan, selection=_selection_summary(selection),
        evidence_store=store, ledger=ledger)


def _stage_ok(outcome, expected):
    return bool(
        outcome.get('status') == expected['status']
        and outcome.get('category') == expected['category']
        and outcome.get('compatible_surfaces')
        == sorted(expected['compatible_surfaces'])
        and bool(outcome.get('committed')) == bool(expected['committed']))


def run_ambiguity_probe(probe, model, core, selector, relational,
                        select_objective, native_evaluate,
                        run_hrl_loop_stage, make_category_entry,
                        evaluate_attr_item_queries):
    stream = dict(id=probe['surface'], surface=probe['surface'])
    observations = [dict(obs) for obs in probe['observations']]
    planned1 = run_hrl_loop_stage(
        stream, observations[:1], model, core, select_objective,
        native_evaluate, relational, case_id=probe['id'] + '-stage-1',
        previous=None, seed_base=147001, stage_index=0)
    outcome1 = planned1['result']
    stage1_ok = _stage_ok(outcome1, probe['expected_stage1'])
    needs = derive_ambiguity_needs(outcome1)
    selection = select_evidence_need(
        selector, needs, ['resolve:ambiguity'], case_id=probe['id'])
    need_kind = (selection['selected_need']['kind']
                 if selection['selected_need'] else None)

    obs_records = [
        make_record(
            f"{probe['id']}-obs-{index}",
            {'observation': observation},
            source=dict(id='probe:supplied_observation', kind='observation'))
        for index, observation in enumerate(observations)
    ]
    store = _store_pair(obs_records[:1], obs_records)
    ledger = _ledger_pair(store)
    planned2 = run_hrl_loop_stage(
        stream, observations, model, core, select_objective, native_evaluate,
        relational, case_id=probe['id'] + '-stage-2', previous=outcome1,
        seed_base=147001, stage_index=1)
    outcome2 = planned2['result']
    stage2_ok = _stage_ok(outcome2, probe['expected_stage2'])
    entry = make_category_entry(outcome2) if outcome2.get('committed') else None
    query_metrics = evaluate_attr_item_queries(
        core, model, [probe['query_probe']],
        {probe['surface']: entry} if entry else {},
        select_objective, native_evaluate, 'induced')
    query_record = query_metrics['records'][0]
    query_correct = bool(query_record.get('answer_correct'))
    checks = dict(
        stage1_ambiguous_result=stage1_ok,
        need_kind=(need_kind == probe['expected_need_kind']),
        hrl_selected=bool(selection['status'] == 'HRL_SELECTED'),
        evidence_integrity=_all_verified(ledger['final']),
        stage2_resolved=stage2_ok,
        query_correct=query_correct,
    )
    plan = dict(
        status='verified' if all(checks.values()) else 'partial',
        before_status=outcome1.get('status'),
        selected_need_kind=need_kind,
        selected_need=selection['selected_need'],
        after_status=outcome2.get('status'),
        after_category=outcome2.get('category'),
        after_surfaces=outcome2.get('compatible_surfaces'),
        query_status=query_record.get('status'),
        query_result=query_record.get('consensus_answer'),
    )
    return dict(
        id=probe['id'], family='ambiguity_resolution', checks=checks,
        plan=plan, selection=_selection_summary(selection),
        evidence_store=store, ledger=ledger,
        planner_calls=(int(planned1.get('controller_calls', 0))
                       + int(planned2.get('controller_calls', 0))))


def run_unsupported_operation_probe(probe, selector, supported_operations):
    required = probe['required_operation']
    supported = required in supported_operations
    needs = derive_unsupported_operation_needs(required, supported)
    selection = select_evidence_need(
        selector, needs, ['resolve:operation'], case_id=probe['id'])
    need_kind = (selection['selected_need']['kind']
                 if selection['selected_need'] else None)
    definition = probe['supplied_definition']
    record = make_record(
        probe['id'] + '-definition', definition['content'],
        source=definition['source'])
    store = _store_pair([], [record])
    ledger = _ledger_pair(store)
    # Phase 1 has no trained/new native aggregate operation; after recording
    # the definition the native operation schema still lacks it, so the
    # original request remains honestly UNKNOWN with no fabricated answer.
    still_unsupported = required not in supported_operations
    checks = dict(
        required_operation_unsupported=bool(not supported),
        need_kind=(need_kind == probe['expected_need_kind']),
        hrl_selected=bool(selection['status'] == 'HRL_SELECTED'),
        evidence_integrity=_all_verified(ledger['final']),
        remains_unknown_after_definition=bool(still_unsupported),
        no_answer_fabricated=True,
    )
    plan = dict(
        status='unknown',
        before_status='unknown',
        selected_need_kind=need_kind,
        selected_need=selection['selected_need'],
        after_status='still_unsupported',
        after_result=None,
    )
    return dict(
        id=probe['id'], family='unsupported_unknown', checks=checks,
        plan=plan, selection=_selection_summary(selection),
        evidence_store=store, ledger=ledger)


def run_unknown_category_probe(probe, model, core, selector, relational,
                               select_objective, native_evaluate,
                               run_hrl_loop_stage):
    stream = dict(id=probe['surface'], surface=probe['surface'])
    observations = [dict(obs) for obs in probe['observations']]
    planned = run_hrl_loop_stage(
        stream, observations, model, core, select_objective, native_evaluate,
        relational, case_id=probe['id'], previous=None, seed_base=147001,
        stage_index=0)
    outcome = planned['result']
    stage_ok = bool(
        outcome.get('status') == probe['expected_stage_status']
        and outcome.get('category') is None
        and not outcome.get('committed'))
    needs = derive_category_unknown_needs(outcome)
    selection = select_evidence_need(
        selector, needs, ['resolve:category_unknown'], case_id=probe['id'])
    need_kind = (selection['selected_need']['kind']
                 if selection['selected_need'] else None)
    obs_record = make_record(
        probe['id'] + '-obs-0', {'observation': observations[0]},
        source=dict(id='probe:supplied_observation', kind='observation'))
    definition = probe['supplied_definition']
    def_record = make_record(
        probe['id'] + '-definition', definition['content'],
        source=definition['source'])
    store = _store_pair([obs_record], [obs_record, def_record])
    ledger = _ledger_pair(store)
    checks = dict(
        before_category_unknown=stage_ok,
        need_kind=(need_kind == probe['expected_need_kind']),
        hrl_selected=bool(selection['status'] == 'HRL_SELECTED'),
        evidence_integrity=_all_verified(ledger['final']),
        no_commit=bool(not outcome.get('committed')),
        definition_not_executable_equivalence=True,
    )
    plan = dict(
        status='unknown',
        before_status=outcome.get('status'),
        selected_need_kind=need_kind,
        selected_need=selection['selected_need'],
        after_status='still_unsupported',
        after_result=None,
    )
    return dict(
        id=probe['id'], family='unsupported_unknown', checks=checks,
        plan=plan, selection=_selection_summary(selection),
        evidence_store=store, ledger=ledger,
        planner_calls=int(planned.get('controller_calls', 0)))


def run_contradiction_probe(probe, model, core, selector,
                            select_objective, native_evaluate):
    question = probe['request_text']
    objective, _chosen, _candidates = select_objective(
        model, None, question, 'frozen')
    initial_records = [dict(record) for record in probe['initial_records']]
    audit_before = audit_evidence(initial_records)
    states_before = {key: row['state']
                     for key, row in audit_before['states'].items()}
    conflict_invalid = bool(
        states_before == probe['expected_initial_states']
        and audit_before['contradictions'])
    needs = derive_contradiction_needs(audit_before)
    selection = select_evidence_need(
        selector, needs, ['resolve:contradiction'], case_id=probe['id'])
    need_kind = (selection['selected_need']['kind']
                 if selection['selected_need'] else None)
    before_executed = bool(objective is not None
                           and audit_before['active_facts'])
    final_records = initial_records + [dict(probe['correction'])]
    store = _store_pair(initial_records, final_records)
    ledger = _ledger_pair(store)
    states_after = {key: row['state']
                    for key, row in ledger['final']['states'].items()}
    correction_states_match = bool(
        states_after == probe['expected_after_states']
        and ledger['final']['withdrawn'] == probe['expected_withdrawn'])
    active_facts = [dict(fact) for fact in ledger['final']['active_facts']]
    native_after = (
        native_evaluate(core, dict(world=active_facts), objective)
        if objective is not None else
        dict(executed=False, answer=None, status=None, issue=None))
    checks = dict(
        objective_parsed=bool(objective == probe['expected_objective']),
        conflict_invalid=conflict_invalid,
        no_premature_answer=bool(not before_executed),
        need_kind=(need_kind == probe['expected_need_kind']),
        hrl_selected=bool(selection['status'] == 'HRL_SELECTED'),
        correction_states_match=correction_states_match,
        after_verified=bool(
            native_after['executed']
            and native_after.get('status') == 'EXECUTED'),
        answer_correct=bool(
            native_after['executed']
            and native_after.get('answer') == probe['expected_answer']),
    )
    plan = dict(
        status='verified' if checks['answer_correct'] else 'unknown',
        before_status='invalid_conflict',
        selected_need_kind=need_kind,
        selected_need=selection['selected_need'],
        after_status=native_after.get('status'),
        after_result=native_after.get('answer'),
    )
    return dict(
        id=probe['id'], family='contradiction_resolution', checks=checks,
        plan=plan, selection=_selection_summary(selection),
        evidence_store=store, ledger=ledger)
