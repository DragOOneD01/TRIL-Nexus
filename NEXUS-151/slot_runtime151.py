"""NEXUS-151 slot-program verification, exact execution and planner recovery.

Verifies slot references/structure/fraction invariants, binds extracted
quantities to a literal program, executes stepwise with working-memory trace
and rollback, cross-checks the native arithmetic extension, and attempts
ranked alternative candidates (beam recovery). Never uses evaluator gold and
never invents quantities.
"""

from fractions import Fraction

import math_runtime149b as math_rt
import quantities151 as q151

SCHEMA_VERSION = '151.v1'


def _format(value):
    if not isinstance(value, Fraction):
        value = Fraction(value)
    if value.denominator == 1:
        return int(value.numerator)
    return f'{value.numerator}/{value.denominator}'


def _numeric_value(node):
    if isinstance(node, (int, Fraction)) and not isinstance(node, bool):
        return Fraction(node)
    if not isinstance(node, dict) or 'op' not in node:
        raise ValueError('malformed_expression')
    op = node['op']
    if op in ('add', 'sub', 'mul', 'div'):
        left = _numeric_value(node['a'])
        right = _numeric_value(node['b'])
        if op == 'add':
            return left + right
        if op == 'sub':
            return left - right
        if op == 'mul':
            return left * right
        if right == 0:
            raise ValueError('division_by_zero')
        return left / right
    if op == 'frac_of':
        value = _numeric_value(node['value'])
        p = _numeric_value(node['p'])
        q = _numeric_value(node['q'])
        if q == 0:
            raise ValueError('division_by_zero')
        return value * p / q
    raise ValueError(f'unsupported operation {op}')


def _check_fraction_invariants(bound_program, issues):
    if isinstance(bound_program, (int, Fraction)) and not isinstance(
            bound_program, bool):
        return
    op = bound_program['op']
    if op == 'sub':
        right = bound_program['b']
        if isinstance(right, dict) and right.get('op') == 'frac_of':
            try:
                left_value = _numeric_value(bound_program['a'])
                whole_value = _numeric_value(right['value'])
                if left_value != whole_value:
                    issues.append('fraction_whole_mismatch')
            except Exception:
                issues.append('fraction_whole_unverifiable')
    if op == 'frac_of':
        try:
            p_value = _numeric_value(bound_program['p'])
            q_value = _numeric_value(bound_program['q'])
            if not (0 < p_value < q_value):
                issues.append('fraction_ratio_out_of_range')
        except Exception:
            issues.append('fraction_ratio_unverifiable')
        _check_fraction_invariants(bound_program['value'], issues)
        _check_fraction_invariants(bound_program['p'], issues)
        _check_fraction_invariants(bound_program['q'], issues)
        return
    if op in ('add', 'sub', 'mul', 'div'):
        _check_fraction_invariants(bound_program['a'], issues)
        _check_fraction_invariants(bound_program['b'], issues)


def verify_slot_program(quantities, slot_program, covered):
    issues = []
    signature = q151.slot_program_signature(slot_program)
    name = q151.slot_signature_name(signature)
    if signature not in covered:
        issues.append(f'uncovered_program_structure:{name}')
    slots = q151.collect_slots(slot_program)
    invalid = sorted({slot for slot in slots
                      if slot < 0 or slot >= len(quantities)})
    for slot in invalid:
        issues.append(f'slot_out_of_range:{slot}')
    if len(set(slots)) < 2:
        issues.append('insufficient_distinct_quantities')
    bound = None
    if not invalid and slots:
        try:
            bound = q151.bind_slot_program(slot_program, quantities)
            _check_fraction_invariants(bound, issues)
        except Exception as exc:
            issues.append(f'binding_failed:{type(exc).__name__}: {exc}')
    deduped = []
    for issue in issues:
        if issue not in deduped:
            deduped.append(issue)
    used_indices = sorted({slot for slot in slots
                           if 0 <= slot < len(quantities)})
    return dict(
        ok=not deduped,
        issues=deduped,
        signature_name=name,
        signature_covered=bool(signature in covered),
        referenced_slots=sorted(set(slots)),
        used_quantities=[str(quantities[i]) for i in used_indices],
        unused_quantities=[str(value) for index, value in enumerate(quantities)
                           if index not in set(used_indices)],
        question_quantities=[str(value) for value in quantities],
    )


def execute_bound_stepwise(bound_program):
    memory = {}
    trace = []
    counter = [0]

    def next_step():
        counter[0] += 1
        return counter[0]

    def eval_node(node):
        if isinstance(node, (int, Fraction)) and not isinstance(node, bool):
            value = Fraction(node)
            memory[next_step()] = value
            trace.append(dict(step=counter[0], op='const',
                              value=str(value), status='ok'))
            return value
        if not isinstance(node, dict) or 'op' not in node:
            raise ValueError('malformed_planner_node')
        op = node['op']
        snapshot = dict(memory)
        trace_len = len(trace)
        try:
            if op in ('add', 'sub', 'mul', 'div'):
                left = eval_node(node['a'])
                right = eval_node(node['b'])
                if op == 'add':
                    result = left + right
                elif op == 'sub':
                    result = left - right
                elif op == 'mul':
                    result = left * right
                else:
                    if right == 0:
                        raise ValueError('division_by_zero')
                    result = left / right
            elif op == 'frac_of':
                value = eval_node(node['value'])
                p = eval_node(node['p'])
                q = eval_node(node['q'])
                if q == 0:
                    raise ValueError('division_by_zero')
                result = value * p / q
            else:
                raise ValueError(f'unsupported_operation:{op}')
            step_id = next_step()
            memory[step_id] = result
            trace.append(dict(step=step_id, op=op, status='ok',
                              output=str(result)))
            return result
        except Exception as exc:
            memory.clear()
            memory.update(snapshot)
            del trace[trace_len:]
            step_id = next_step()
            trace.append(dict(step=step_id, op=op, status='failed',
                              issue=str(exc), rolled_back=True))
            raise

    try:
        value = eval_node(bound_program)
    except Exception as exc:
        return dict(
            ok=False, answer=None, trace=trace, steps=len(trace),
            issues=[str(exc)],
            rolled_back=any(step.get('rolled_back') for step in trace),
            memory={})
    answer = _format(value)
    native = math_rt.execute(bound_program)
    if not native['executed']:
        return dict(
            ok=False, answer=None, trace=trace, steps=len(trace),
            issues=[f'native_execution_failed:{native["issue"]}'],
            rolled_back=True, memory={})
    if str(native['answer']) != str(answer):
        return dict(
            ok=False, answer=None, trace=trace, steps=len(trace),
            issues=['native_planner_disagreement'],
            rolled_back=True, memory={})
    return dict(
        ok=True, answer=answer, trace=trace, steps=len(trace),
        issues=[], rolled_back=False,
        memory={str(k): str(v) for k, v in memory.items()})


def evaluate_slot_candidate(quantities, tokens, confidence, covered):
    result = dict(
        ok=False, stage='parse', issues=[], tokens=list(tokens),
        confidence=confidence, verification=None,
        candidate_answer=None, answer=None, trace=[], steps=0,
        rolled_back=False)
    try:
        slot_program = q151.parse_slot_program(tokens)
    except Exception as exc:
        result['issues'] = [f'parse_failure:{type(exc).__name__}: {exc}']
        return result
    verification = verify_slot_program(quantities, slot_program, covered)
    result['verification'] = verification
    if not verification['ok']:
        result['stage'] = 'verification'
        result['issues'] = list(verification['issues'])
        return result
    bound = q151.bind_slot_program(slot_program, quantities)
    execution = execute_bound_stepwise(bound)
    result['trace'] = execution['trace']
    result['steps'] = execution['steps']
    result['rolled_back'] = execution['rolled_back']
    if not execution['ok']:
        result['stage'] = 'planner_execution'
        result['issues'] = execution['issues']
        return result
    result['candidate_answer'] = execution['answer']
    result.update(ok=True, stage='accepted', answer=execution['answer'])
    result['issues'] = []
    return result


def recover_and_execute(quantities, candidates, covered):
    attempts = []
    first_candidate_answer = None
    first_verification = None
    for rank, candidate in enumerate(candidates):
        outcome = evaluate_slot_candidate(
            quantities, candidate['tokens'],
            candidate.get('confidence'), covered)
        attempts.append(dict(
            rank=rank, stage=outcome['stage'], ok=outcome['ok'],
            issues=list(outcome['issues']), steps=outcome['steps'],
            rolled_back=outcome['rolled_back'],
            confidence=outcome.get('confidence'),
            tokens=list(outcome.get('tokens') or [])))
        if (first_candidate_answer is None
                and outcome.get('candidate_answer') is not None):
            first_candidate_answer = outcome['candidate_answer']
        if first_verification is None and outcome.get('verification'):
            first_verification = outcome['verification']
        if outcome['ok']:
            return dict(
                ok=True, accepted=outcome, attempts=attempts,
                recovered=bool(rank > 0),
                first_candidate_answer=first_candidate_answer,
                first_verification=first_verification)
    return dict(
        ok=False, accepted=None, attempts=attempts, recovered=False,
        first_candidate_answer=first_candidate_answer,
        first_verification=first_verification,
        last_stage=attempts[-1]['stage'] if attempts else None,
        last_issues=attempts[-1]['issues'] if attempts else [])


def diagnose_slot_failure(issues):
    cues, candidates, needs, sources = [], [], [], []

    def add(cue, cands, need, source):
        if cue not in cues:
            cues.append(cue)
        for candidate in cands:
            if candidate not in candidates:
                candidates.append(candidate)
        if need not in needs:
            needs.append(need)
        if source not in sources:
            sources.append(source)

    for issue in issues or ['recovery_exhausted']:
        if issue.startswith('uncovered_program_structure'):
            add('uncovered_program_structure',
                ['compositional_planning', 'program_structure'],
                'independent_examples_for_unseen_program_structure',
                'program_structure_coverage')
        elif issue.startswith('slot_out_of_range'):
            add('slot_out_of_range', ['semantic_binding', 'argument_binding'],
                'explicit_quantity_binding', 'slot_binding_verification')
        elif issue.startswith('insufficient_distinct_quantities'):
            add('insufficient_distinct_quantities',
                ['semantic_binding', 'input_evidence'],
                'explicit_quantity_binding', 'slot_binding_verification')
        elif issue.startswith('fraction_whole'):
            add('fraction_whole_mismatch',
                ['semantic_verification', 'fraction_semantics'],
                'fraction_whole_examples', 'program_semantic_invariant')
        elif issue.startswith('fraction_ratio'):
            add('fraction_ratio_out_of_range', ['fraction_semantics'],
                'valid_proper_fraction_examples', 'program_semantic_invariant')
        elif issue.startswith('parse_failure'):
            add('unparseable_program',
                ['program_structure', 'math_language_interface'],
                'valid_program_examples_for_question_family', 'program_parse')
        elif 'division_by_zero' in issue:
            add('planner_step_failure:division_by_zero',
                ['arithmetic_constraints', 'error_recovery'],
                'worked_examples_with_valid_divisor', 'planner_step')
        else:
            add(issue.split(':')[0], ['semantic_verification'],
                'worked_examples_for_verification_issue', 'verification')
    return dict(
        schema_version=SCHEMA_VERSION,
        abstention_kind='active' if cues else 'passive',
        failure_cues=cues or ['unclassified_slot_failure'],
        missing_competencies=candidates or ['unknown_gap'],
        evidence_need=needs or ['diagnostic_clarification'],
        academy_target=candidates[0] if candidates else None,
        slot_issues=list(issues or []),
        provenance=dict(
            schema_version=SCHEMA_VERSION,
            uses_gold_labels=False,
            cue_sources=sources,
            derivation='transparent_slot_verification_or_planner_failure',
            candidate_policy='fail_closed_no_answer_generation',
        ),
    )


def selfcheck():
    quantities = q151.extract_quantities('Milo has 5 pencils and 3 more.')
    slot = q151.literal_to_slot_program(dict(op='add', a=5, b=3), quantities)
    tokens = q151.slot_program_tokens(slot)
    covered = {q151.slot_program_signature(slot)}
    good = evaluate_slot_candidate(quantities, tokens, 0.99, covered)
    out_of_range = verify_slot_program(
        [5, 3], dict(op='add', a=0, b=2), covered)
    insufficient = verify_slot_program(
        [5], dict(op='add', a=0, b=0), covered)
    bad = execute_bound_stepwise(dict(op='div', a=3, b=0))
    recovery = recover_and_execute(
        quantities,
        [dict(tokens=['add', 'q0', 'q9'], confidence=0.99),
         dict(tokens=['add', 'q0', 'q1'], confidence=0.95)],
        covered)
    checks = dict(
        slot_verification_and_execution=bool(
            good['ok'] and good['answer'] == 8
            and good['verification']['referenced_slots'] == [0, 1]),
        slot_out_of_range_rejected=bool(
            not out_of_range['ok']
            and any(issue.startswith('slot_out_of_range')
                    for issue in out_of_range['issues'])),
        insufficient_distinct_rejected=bool(
            not insufficient['ok']
            and 'insufficient_distinct_quantities'
            in insufficient['issues']),
        division_by_zero_rollback=bool(
            not bad['ok'] and bad['rolled_back']
            and 'division_by_zero' in bad['issues']),
        recovery_after_verification_failure=bool(
            recovery['ok'] and recovery['recovered']
            and recovery['accepted']['answer'] == 8
            and recovery['attempts'][0]['stage'] == 'verification'),
        diagnosis_active=bool(
            diagnose_slot_failure(['slot_out_of_range:2'])['abstention_kind']
            == 'active'),
    )
    return dict(checks=checks, all_ok=all(checks.values()))
