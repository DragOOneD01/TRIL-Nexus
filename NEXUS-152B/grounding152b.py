"""NEXUS-152B semantic justification layer (evidence-graph proof checker).

Given a PUBLIC evidence graph (entities/quantities/roles/relations/goal) and a
candidate slot program, checks J1-J8 justification predicates. Accepts
JUSTIFIED + native execution agreement only; returns evidence_need gaps for
insufficient/conflicting evidence. Never receives evaluator gold/answer labels,
never synthesizes programs and never uses confidence as authority.
"""

from copy import deepcopy
from hashlib import sha256
import json

import quantities151 as q151
import slot_runtime151 as slot_runtime

SCHEMA_VERSION = '152b.justification.v1'
JUSTIFIED = 'JUSTIFIED'
UNJUSTIFIED = 'UNJUSTIFIED'
INSUFFICIENT_EVIDENCE = 'INSUFFICIENT_EVIDENCE'
CONFLICT = 'CONFLICT'
EXECUTION_FAILED = 'EXECUTION_FAILED'
OPS = ('add', 'sub', 'mul', 'div')


def _canonical(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':'),
                      default=str)


def _record_hash(value):
    return sha256(_canonical(value).encode('utf-8')).hexdigest()


def _base_record(tokens):
    return dict(
        schema_version=SCHEMA_VERSION,
        candidate_tokens=[str(token) for token in tokens],
        status=UNJUSTIFIED,
        answer=None,
        predicates={
            'J1_quantity_grounding': False,
            'J2_operation_support': False,
            'J3_role_entity_binding': False,
            'J4_goal_correspondence': False,
            'J5_distractor_handling': False,
            'J6_conflict_or_insufficiency': True,
            'J7_structural_execution_necessary': False,
            'J8_traceability_revisability': True,
        },
        link_map=[],
        issues=[],
        evidence_need=[],
        execution_trace=[],
        provenance=dict(
            schema_version=SCHEMA_VERSION,
            uses_gold_labels=False,
            evidence_first=True,
            confidence_used_as_authority=False,
            revisable=True,
        ),
    )


def _finalize(record):
    record['record_sha256'] = _record_hash(dict(
        candidate_tokens=record['candidate_tokens'],
        status=record['status'],
        predicates=record['predicates'],
        link_map=record['link_map'],
        issues=record['issues'],
        evidence_need=record['evidence_need'],
        answer=record['answer'],
        provenance=record['provenance'],
    ))
    return record


def justify(evidence, tokens):
    """Return a justification record for candidate tokens under evidence graph."""
    tokens = list(tokens)
    record = _base_record(tokens)
    issues = record['issues']
    needs = record['evidence_need']
    predicates = record['predicates']
    link_map = record['link_map']

    def add_issue(issue):
        if issue not in issues:
            issues.append(issue)

    def add_need(need):
        if need not in needs:
            needs.append(need)

    if not isinstance(evidence, dict):
        add_need('public_evidence_graph')
        add_issue('missing_evidence_graph')
        record['status'] = INSUFFICIENT_EVIDENCE
        predicates['J6_conflict_or_insufficiency'] = False
        return _finalize(record)

    quantities = evidence.get('quantities') or []
    relations = evidence.get('relations') or []
    conflicts = evidence.get('conflicts') or []
    goal = evidence.get('goal') or {}

    # J6: explicit conflicts or missing goal specification.
    if conflicts:
        for conflict in conflicts:
            add_need('resolve_conflict:' + str(conflict.get('id'))
                     + ':' + str(conflict.get('reason')))
            add_issue('evidence_conflict:' + str(conflict.get('id')))
        record['status'] = CONFLICT
        predicates['J6_conflict_or_insufficiency'] = False
        return _finalize(record)

    target = goal.get('target')
    if not target:
        add_need('goal_specification')
        add_issue('missing_goal_specification')
        predicates['J6_conflict_or_insufficiency'] = False
        record['status'] = INSUFFICIENT_EVIDENCE
        return _finalize(record)

    active_relations = [rel for rel in relations
                        if rel.get('status') not in ('withdrawn', 'missing')]
    produced = {rel.get('result') for rel in active_relations}
    quantity_ids = {q.get('id') for q in quantities}
    if target not in produced and target not in quantity_ids:
        add_need(f'relation_support_for_goal_target:{target}')
        add_issue(f'goal_target_unproduced:{target}')
        predicates['J2_operation_support'] = False
        predicates['J4_goal_correspondence'] = False
        predicates['J6_conflict_or_insufficiency'] = False
        record['status'] = INSUFFICIENT_EVIDENCE
        return _finalize(record)

    # Parse candidate (J7 formula/grammar precondition, not sufficient).
    try:
        program = q151.parse_slot_program(tokens)
    except Exception as exc:
        add_issue(f'program_parse_failure:{type(exc).__name__}: {exc}')
        record['status'] = UNJUSTIFIED
        return _finalize(record)

    # J1: every referenced slot maps to an asserted quantity observation.
    slots = q151.collect_slots(program)
    j1 = True
    for index in sorted(set(slots)):
        if index < 0 or index >= len(quantities):
            j1 = False
            add_issue(f'slot_out_of_range:{index}')
            add_need(f'quantity_evidence_for_slot:q{index}')
            continue
        quantity = quantities[index]
        qid = quantity.get('id', f'q{index}')
        if (quantity.get('status') in ('missing', 'withdrawn')
                or quantity.get('value') is None):
            j1 = False
            add_issue(f'quantity_missing:{qid}')
            add_need(f'missing_quantity_observation:{qid}')
    predicates['J1_quantity_grounding'] = j1

    if not j1:
        record['status'] = (INSUFFICIENT_EVIDENCE if needs else UNJUSTIFIED)
        predicates['J6_conflict_or_insufficiency'] = not bool(needs)
        return _finalize(record)

    # J5: distractors may be unused; non-distractor quantities must not be
    # silently ignored, and distractors cannot be used in the justified chain.
    j5 = True
    referenced = set(slots)
    for index in sorted(referenced):
        quantity = quantities[index]
        if quantity.get('is_distractor'):
            j5 = False
            add_issue(f'distractor_quantity_used:{quantity.get("id")}')
    for index, quantity in enumerate(quantities):
        if (index not in referenced and not quantity.get('is_distractor')
                and quantity.get('status') not in ('missing', 'withdrawn')):
            j5 = False
            add_issue(f'non_distractor_quantity_unused:{quantity.get("id")}')
    predicates['J5_distractor_handling'] = j5

    relation_kinds = {rel.get('kind') for rel in active_relations}
    j2 = True
    j3 = True
    match_failed = [False]

    def match(node, path):
        nonlocal j2, j3
        if isinstance(node, int) and not isinstance(node, bool):
            quantity = quantities[node]
            link_map.append(dict(
                path=path, kind='quantity', evidence=quantity.get('id'),
                role=quantity.get('role'), value=quantity.get('value')))
            return dict(ok=True, result=quantity.get('id'),
                        role=quantity.get('role'))
        if not isinstance(node, dict) or 'op' not in node:
            j2 = False
            add_issue(f'malformed_program_node:{path}')
            return dict(ok=False)
        op = node['op']
        if op not in relation_kinds:
            j2 = False
            add_issue(f'unsupported_operation:{op}')
            match_failed[0] = True
            return dict(ok=False)
        if op in OPS:
            left = match(node['a'], f'{path}.a')
            right = match(node['b'], f'{path}.b')
            if not (left.get('ok') and right.get('ok')):
                return dict(ok=False)
            child_results = [left['result'], right['result']]
            candidates = [rel for rel in active_relations
                          if rel.get('kind') == op]
            exact = [rel for rel in candidates
                     if rel.get('args') == child_results]
            if not exact:
                j3 = False
                add_issue(
                    f'no_relation_matches:{op}:args={child_results}:'
                    f'available={[rel.get("args") for rel in candidates]}')
                match_failed[0] = True
                return dict(ok=False)
            rel = exact[0]
            link_map.append(dict(
                path=path, kind='relation', evidence=rel.get('id'), op=op,
                args=rel.get('args'), result=rel.get('result'),
                semantic=rel.get('semantic')))
            return dict(ok=True, result=rel.get('result'),
                        role=rel.get('semantic'))
        if op == 'frac_of':
            value = match(node['value'], f'{path}.value')
            p = match(node['p'], f'{path}.p')
            q = match(node['q'], f'{path}.q')
            if not (value.get('ok') and p.get('ok') and q.get('ok')):
                return dict(ok=False)
            child_results = [value['result'], p['result'], q['result']]
            candidates = [rel for rel in active_relations
                          if rel.get('kind') == 'frac_of']
            exact = [rel for rel in candidates
                     if rel.get('args') == child_results]
            if not exact:
                j3 = False
                add_issue(
                    'no_relation_matches:frac_of:'
                    f'args={child_results}:available='
                    f'{[rel.get("args") for rel in candidates]}')
                match_failed[0] = True
                return dict(ok=False)
            rel = exact[0]
            link_map.append(dict(
                path=path, kind='relation', evidence=rel.get('id'),
                op='frac_of', args=rel.get('args'),
                result=rel.get('result'), semantic=rel.get('semantic')))
            return dict(ok=True, result=rel.get('result'),
                        role=rel.get('semantic'))
        j2 = False
        add_issue(f'unsupported_operation:{op}')
        return dict(ok=False)

    root = match(program, 'root')
    predicates['J2_operation_support'] = j2
    predicates['J3_role_entity_binding'] = j3
    j4 = bool(root.get('ok') and root.get('result') == target)
    if not j4:
        if root.get('ok'):
            add_issue(f'goal_mismatch:computed={root.get("result")}:'
                      f'goal={target}')
        else:
            add_issue('goal_not_matched_due_to_failed_chain')
    predicates['J4_goal_correspondence'] = j4

    all_justified_checks = j1 and j2 and j3 and j4 and j5
    if all_justified_checks and not needs:
        signature = q151.slot_program_signature(program)
        quantities_values = [q.get('value') for q in quantities]
        structural = slot_runtime.verify_slot_program(
            quantities_values, program, {signature})
        if not structural['ok']:
            add_issue('structural_check_failed:'
                      + ';'.join(structural['issues']))
            record['status'] = UNJUSTIFIED
        else:
            try:
                bound = q151.bind_slot_program(program, quantities_values)
                execution = slot_runtime.execute_bound_stepwise(bound)
            except Exception as exc:
                execution = dict(
                    ok=False, issues=[f'{type(exc).__name__}: {exc}'],
                    trace=[])
            record['execution_trace'] = execution.get('trace', [])
            if execution.get('ok'):
                predicates['J7_structural_execution_necessary'] = True
                record['status'] = JUSTIFIED
                record['answer'] = execution.get('answer')
            else:
                predicates['J7_structural_execution_necessary'] = False
                add_issue('execution_failed:'
                          + ';'.join(execution.get('issues') or []))
                record['status'] = EXECUTION_FAILED
    else:
        predicates['J7_structural_execution_necessary'] = False
        if needs:
            predicates['J6_conflict_or_insufficiency'] = False
            record['status'] = INSUFFICIENT_EVIDENCE
        else:
            record['status'] = UNJUSTIFIED

    # Keep J6 accurate: no conflict and no evidence gap for justified/plain
    # unjustified structural rejections.
    predicates['J6_conflict_or_insufficiency'] = bool(
        record['status'] in (JUSTIFIED, UNJUSTIFIED, EXECUTION_FAILED))
    return _finalize(record)


def selfcheck():
    base_evidence = dict(
        quantities=[
            dict(id='q0', value=10, role='initial_quantity',
                 is_distractor=False, status='asserted'),
            dict(id='q1', value=4, role='added_change',
                 is_distractor=False, status='asserted'),
        ],
        relations=[
            dict(id='r0', kind='add', args=['q0', 'q1'], result='v0',
                 semantic='combine_initial_and_change', status='asserted'),
        ],
        goal=dict(id='g0', target='v0', asked='total_now'),
        conflicts=[],
    )
    good = justify(base_evidence, ['add', 'q0', 'q1'])
    wrong_op = justify(base_evidence, ['sub', 'q0', 'q1'])
    wrong_args = justify(base_evidence, ['add', 'q0', 'q0'])
    missing_qty_ev = deepcopy(base_evidence)
    missing_qty_ev['quantities'][1]['status'] = 'missing'
    missing_qty_ev['quantities'][1]['value'] = None
    missing_qty = justify(missing_qty_ev, ['add', 'q0', 'q1'])
    conflict_ev = deepcopy(base_evidence)
    conflict_ev['conflicts'] = [dict(
        id='c0', reason='conflicting_quantity_observations',
        quantity_ids=['q0', 'q1'])]
    conflict = justify(conflict_ev, ['add', 'q0', 'q1'])
    missing_rel_ev = deepcopy(base_evidence)
    missing_rel_ev['relations'] = []
    missing_rel = justify(missing_rel_ev, ['add', 'q0', 'q1'])
    missing_goal_ev = deepcopy(base_evidence)
    missing_goal_ev['goal']['target'] = None
    missing_goal = justify(missing_goal_ev, ['add', 'q0', 'q1'])
    distractor_ev = deepcopy(base_evidence)
    distractor_ev['quantities'].append(dict(
        id='q2', value=7, role='distractor', is_distractor=True,
        status='asserted'))
    distractor_use = justify(distractor_ev, ['add', 'q0', 'q2'])
    wrong_goal = justify(dict(
        quantities=[
            dict(id='q0', value=2, role='a', is_distractor=False,
                 status='asserted'),
            dict(id='q1', value=3, role='b', is_distractor=False,
                 status='asserted'),
            dict(id='q2', value=1, role='c', is_distractor=False,
                 status='asserted'),
        ],
        relations=[
            dict(id='r0', kind='mul', args=['q0', 'q1'], result='v0',
                 status='asserted'),
            dict(id='r1', kind='sub', args=['v0', 'q2'], result='v1',
                 status='asserted'),
        ],
        goal=dict(id='g0', target='v1'),
        conflicts=[]), ['mul', 'q0', 'q1'])
    checks = dict(
        justified_ok=bool(good['status'] == JUSTIFIED
                          and good['answer'] == 14
                          and good['predicates']['J1_quantity_grounding']
                          and good['predicates']['J2_operation_support']
                          and good['predicates']['J3_role_entity_binding']
                          and good['predicates']['J4_goal_correspondence']
                          and good['predicates']['J5_distractor_handling']
                          and good['predicates']['J7_structural_execution_necessary']
                          and not good['evidence_need']),
        wrong_operation_rejected=bool(
            wrong_op['status'] == UNJUSTIFIED
            and wrong_op['answer'] is None),
        wrong_arguments_rejected=bool(
            wrong_args['status'] == UNJUSTIFIED
            and wrong_args['answer'] is None),
        missing_quantity_insufficient=bool(
            missing_qty['status'] == INSUFFICIENT_EVIDENCE
            and missing_qty['evidence_need']
            and 'missing_quantity_observation:q1'
            in missing_qty['evidence_need']
            and missing_qty['answer'] is None),
        conflict_abstains=bool(
            conflict['status'] == CONFLICT
            and conflict['evidence_need'] and conflict['answer'] is None),
        missing_relation_insufficient=bool(
            missing_rel['status'] == INSUFFICIENT_EVIDENCE
            and missing_rel['evidence_need']
            and missing_rel['answer'] is None),
        missing_goal_insufficient=bool(
            missing_goal['status'] == INSUFFICIENT_EVIDENCE
            and missing_goal['evidence_need']
            and missing_goal['answer'] is None),
        distractor_use_rejected=bool(
            distractor_use['status'] == UNJUSTIFIED
            and any('distractor_quantity_used' in issue
                    for issue in distractor_use['issues'])
            and distractor_use['answer'] is None),
        wrong_goal_rejected=bool(
            wrong_goal['status'] == UNJUSTIFIED
            and wrong_goal['answer'] is None),
        trace_hash_present=bool(
            good['record_sha256'] and good['provenance']['uses_gold_labels']
            is False),
    )
    return dict(checks=checks, all_ok=all(checks.values()))
