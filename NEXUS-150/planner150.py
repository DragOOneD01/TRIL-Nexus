"""NEXUS-150 stepwise working-memory planner + rollback/recovery verifier.

Executes prefix arithmetic programs step by step with explicit intermediate
working memory and trace, checks each step (division-by-zero, unsupported
operation), rolls back state on a failed step, cross-checks the stepwise
result against the native extended arithmetic extension, and can try ranked
alternative candidate programs (recovery) when verification/execution fails.
Never reads evaluator gold labels and never invents missing quantities.
"""

from fractions import Fraction

import math_model149c as base_model
import math_runtime149b as math_rt
import verification149f as verify

SCHEMA_VERSION = '150.v1'


class PlannerStepError(Exception):
    pass


def _format(value):
    if not isinstance(value, Fraction):
        value = Fraction(value)
    if value.denominator == 1:
        return int(value.numerator)
    return f'{value.numerator}/{value.denominator}'


def execute_stepwise(program):
    memory = {}
    trace = []
    counter = [0]

    def next_step():
        counter[0] += 1
        return counter[0]

    def eval_node(node):
        if isinstance(node, int) and not isinstance(node, bool):
            value = Fraction(node)
            memory[next_step()] = value
            trace.append(dict(step=counter[0], op='const', value=str(value),
                              status='ok'))
            return value
        if not isinstance(node, dict) or 'op' not in node:
            raise PlannerStepError('malformed_planner_node')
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
                        raise PlannerStepError('division_by_zero')
                    result = left / right
            elif op == 'frac_of':
                value = eval_node(node['value'])
                p = eval_node(node['p'])
                q = eval_node(node['q'])
                if q == 0:
                    raise PlannerStepError('division_by_zero')
                result = value * p / q
            else:
                raise PlannerStepError(f'unsupported_operation:{op}')
            step_id = next_step()
            memory[step_id] = result
            trace.append(dict(step=step_id, op=op,
                              inputs=[str(node.get('a', '')), str(node.get('b', ''))]
                              if op in ('add', 'sub', 'mul', 'div')
                              else ['frac_of'],
                              output=str(result), status='ok'))
            return result
        except PlannerStepError as exc:
            memory.clear()
            memory.update(snapshot)
            del trace[trace_len:]
            step_id = next_step()
            trace.append(dict(step=step_id, op=op, status='failed',
                              issue=str(exc), rolled_back=True))
            raise

    try:
        value = eval_node(program)
    except PlannerStepError as exc:
        return dict(ok=False, answer=None, trace=trace, steps=len(trace),
                    issues=[str(exc)],
                    rolled_back=any(step.get('rolled_back') for step in trace),
                    memory={})
    answer = _format(value)
    native = math_rt.execute(program)
    if not native['executed']:
        return dict(ok=False, answer=None, trace=trace, steps=len(trace),
                    issues=[f'native_execution_failed:{native["issue"]}'],
                    rolled_back=True, memory={})
    if str(native['answer']) != str(answer):
        return dict(ok=False, answer=None, trace=trace, steps=len(trace),
                    issues=['native_planner_disagreement'],
                    rolled_back=True, memory={})
    return dict(ok=True, answer=answer, trace=trace, steps=len(trace),
                issues=[], rolled_back=False,
                memory={str(k): str(v) for k, v in memory.items()})


def evaluate_candidate(question, tokens, confidence, covered):
    result = dict(
        ok=False, stage='parse', issues=[], tokens=list(tokens),
        confidence=confidence, verification=None,
        candidate_answer=None, answer=None, trace=[], steps=0,
        rolled_back=False)
    try:
        program = base_model.parse_program(tokens)
    except Exception as exc:
        result['issues'] = [f'parse_failure:{type(exc).__name__}: {exc}']
        return result
    execution = execute_stepwise(program)
    result['trace'] = execution['trace']
    result['steps'] = execution['steps']
    result['rolled_back'] = execution['rolled_back']
    if not execution['ok']:
        result['stage'] = 'planner_execution'
        result['issues'] = execution['issues']
        return result
    result['candidate_answer'] = execution['answer']
    verification = verify.verify_program(question, program, covered)
    verification['stage'] = 'post_generation_verification'
    result['verification'] = verification
    if not verification['ok']:
        result['stage'] = 'verification'
        result['issues'] = list(verification['issues'])
        return result
    result.update(ok=True, stage='accepted', answer=execution['answer'])
    result['issues'] = []
    return result


def recover_and_execute(question, candidates, covered):
    attempts = []
    first_candidate_answer = None
    first_verification = None
    for rank, candidate in enumerate(candidates):
        outcome = evaluate_candidate(
            question, candidate['tokens'], candidate.get('confidence'),
            covered)
        compact = dict(
            rank=rank, stage=outcome['stage'], ok=outcome['ok'],
            issues=list(outcome['issues']), steps=outcome['steps'],
            rolled_back=outcome['rolled_back'],
            confidence=outcome.get('confidence'),
            tokens=list(outcome.get('tokens') or []))
        attempts.append(compact)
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


def diagnose_planner_failure(issues):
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
        if issue.startswith('parse_failure'):
            add('unparseable_program',
                ['program_structure', 'math_language_interface'],
                'valid_program_examples_for_question_family', 'program_parse')
        elif 'division_by_zero' in issue:
            add('planner_step_failure:division_by_zero',
                ['arithmetic_constraints', 'error_recovery'],
                'worked_examples_with_valid_divisor', 'planner_step')
        elif 'native_planner_disagreement' in issue:
            add('native_planner_disagreement',
                ['planning_verification', 'arithmetic_operation'],
                'worked_examples_for_verified_execution', 'planner_verify')
        elif issue.startswith('unsupported_operation'):
            add('unsupported_operation', ['operation_set_gap'],
                'independent_operation_examples', 'planner_step')
        else:
            add(issue.split(':')[0], ['planning_verification', 'error_recovery'],
                'worked_examples_for_planner_recovery', 'planner_recovery')
    return dict(
        schema_version=SCHEMA_VERSION,
        abstention_kind='active',
        failure_cues=cues,
        missing_competencies=candidates,
        evidence_need=needs,
        academy_target=candidates[0] if candidates else None,
        planner_issues=list(issues or []),
        provenance=dict(
            schema_version=SCHEMA_VERSION,
            uses_gold_labels=False,
            cue_sources=sources,
            derivation='transparent_planner_recovery_failure',
            candidate_policy='fail_closed_no_answer_generation',
        ),
    )


def selfcheck():
    chain = dict(
        op='sub', a=dict(op='mul', a=dict(op='add', a=2, b=3), b=4),
        b=dict(op='add', a=5, b=6))
    covered = {verify.program_signature(chain)}
    good = execute_stepwise(chain)
    bad = execute_stepwise(dict(op='div', a=3, b=0))
    question = ('Tessa starts with 2 beads and receives 3 more beads. '
                'Each of the 4 trays gets that combined amount. Separately '
                'Tessa has 5 beads and adds 6 more beads.')
    recovery = recover_and_execute(
        question,
        [dict(tokens=['div', '3', '0'], confidence=0.99),
         dict(tokens=['sub', 'mul', 'add', '2', '3', '4', 'add', '5', '6'],
              confidence=0.95)],
        covered)
    checks = dict(
        chain_stepwise_ok=bool(good['ok'] and good['answer'] == 9
                               and good['steps'] >= 9 and not good['rolled_back']),
        native_agreement=bool(good['ok'] and good['answer'] == 9),
        division_by_zero_fails_closed=bool(
            not bad['ok'] and 'division_by_zero' in bad['issues']
            and bad['rolled_back']),
        recovery_after_failed_candidate=bool(
            recovery['ok'] and recovery['recovered']
            and recovery['accepted']['answer'] == 9
            and recovery['attempts'][0]['stage'] == 'planner_execution'
            and recovery['attempts'][1]['ok']),
        planner_failure_diagnosis=bool(
            diagnose_planner_failure(['division_by_zero'])['abstention_kind']
            == 'active'),
    )
    return dict(checks=checks, all_ok=all(checks.values()))
