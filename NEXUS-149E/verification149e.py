"""NEXUS-149E runtime semantic verification for known-vocabulary cases.

Transparent checks applied AFTER program generation/parsing, BEFORE accepting
an executable answer. If a check fails the candidate answer is discarded and
an active abstention diagnosis is produced. Never reads evaluator gold labels
and never generates an answer.
"""

from collections import Counter
import re

TOKEN_RE = re.compile(r'[a-z0-9]+')
SCHEMA_VERSION = '149e.v1'


def tokenize(text):
    return TOKEN_RE.findall(str(text).casefold())


def numeric_tokens(question):
    return [int(token) for token in tokenize(question) if token.isdigit()]


def program_signature(program):
    if isinstance(program, int) and not isinstance(program, bool):
        return ('num',)
    if not isinstance(program, dict) or 'op' not in program:
        raise ValueError('malformed program node')
    op = program['op']
    if op in ('add', 'sub', 'mul', 'div'):
        return (op, program_signature(program['a']),
                program_signature(program['b']))
    if op == 'frac_of':
        return ('frac_of', program_signature(program['value']),
                program_signature(program['p']),
                program_signature(program['q']))
    raise ValueError(f'unsupported program op {op}')


def signature_name(signature):
    if signature == ('num',):
        return 'num'
    return signature[0] + '(' + ','.join(
        signature_name(child) for child in signature[1:]) + ')'


def covered_signatures(rows):
    return {program_signature(row['program']) for row in rows}


def _all_leaves(program):
    if isinstance(program, int) and not isinstance(program, bool):
        return [program]
    op = program['op']
    if op in ('add', 'sub', 'mul', 'div'):
        return _all_leaves(program['a']) + _all_leaves(program['b'])
    if op == 'frac_of':
        return (_all_leaves(program['value'])
                + _all_leaves(program['p'])
                + _all_leaves(program['q']))
    raise ValueError(f'unsupported program op {op}')


def semantic_quantities(program):
    """Numeric leaves consumed as question quantities.

    Fraction curriculum alias: sub(whole, frac_of(whole, p, q)) repeats the
    same whole quantity; the alias is counted once so the multiset matches the
    question's numeric tokens. All other leaves are counted individually.
    """
    if isinstance(program, int) and not isinstance(program, bool):
        return [program]
    op = program['op']
    if op == 'sub':
        left, right = program['a'], program['b']
        if (isinstance(left, int) and isinstance(right, dict)
                and right.get('op') == 'frac_of'
                and isinstance(right.get('value'), int)
                and left == right['value']):
            return ([left] + _all_leaves(right['p'])
                    + _all_leaves(right['q']))
    return _all_leaves(program)


def _check_invariants(program, issues):
    if isinstance(program, int) and not isinstance(program, bool):
        return
    op = program['op']
    if op == 'sub':
        left, right = program['a'], program['b']
        if isinstance(right, dict) and right.get('op') == 'frac_of':
            if not (isinstance(left, int)
                    and isinstance(right.get('value'), int)
                    and left == right['value']):
                issues.append('fraction_whole_mismatch')
    if op == 'frac_of':
        p, q = program['p'], program['q']
        if not (isinstance(p, int) and isinstance(q, int)
                and 0 < p < q):
            issues.append('fraction_ratio_out_of_range')
        _check_invariants(program['value'], issues)
        _check_invariants(program['p'], issues)
        _check_invariants(program['q'], issues)
        return
    if op in ('add', 'sub', 'mul', 'div'):
        _check_invariants(program['a'], issues)
        _check_invariants(program['b'], issues)


def detect_conflict(question):
    """Explicit fail-closed guard for repeated 'X has N item' with unequal N."""
    tokens = tokenize(question)
    values = {}
    for index in range(len(tokens) - 3):
        if tokens[index + 1] != 'has':
            continue
        number = tokens[index + 2]
        if not number.isdigit():
            continue
        subject = tokens[index]
        item = tokens[index + 3]
        values.setdefault((subject, item), set()).add(int(number))
    issues = []
    for (subject, item), seen in sorted(values.items()):
        if len(seen) > 1:
            joined = '!='.join(str(value) for value in sorted(seen))
            issues.append(
                f'conflicting_stated_quantities:{subject}:{item}:{joined}')
    return issues


def verify_program(question, program, covered):
    issues = []
    signature = program_signature(program)
    name = signature_name(signature)
    if signature not in covered:
        issues.append(f'uncovered_program_structure:{name}')
    question_numbers = numeric_tokens(question)
    program_quantities = semantic_quantities(program)
    if Counter(question_numbers) != Counter(program_quantities):
        issues.append(
            'quantity_coverage_mismatch:'
            f'question={sorted(question_numbers)}:'
            f'program={sorted(program_quantities)}')
    _check_invariants(program, issues)
    deduped = []
    for issue in issues:
        if issue not in deduped:
            deduped.append(issue)
    return dict(
        ok=not deduped,
        issues=deduped,
        signature_name=name,
        signature_covered=bool(signature in covered),
        question_numbers=sorted(question_numbers),
        program_quantities=sorted(program_quantities),
    )


def diagnose_verification_failure(issues):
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

    for issue in issues:
        if issue.startswith('uncovered_program_structure'):
            add('uncovered_program_structure',
                ['compositional_planning', 'program_structure'],
                'independent_examples_for_unseen_program_structure',
                'program_structure_coverage')
        elif issue.startswith('quantity_coverage_mismatch'):
            add('quantity_coverage_mismatch',
                ['semantic_binding', 'argument_binding'],
                'explicit_quantity_binding', 'quantity_grounding_verification')
        elif issue.startswith('fraction_whole_mismatch'):
            add('fraction_whole_mismatch',
                ['semantic_verification', 'fraction_semantics'],
                'fraction_whole_examples', 'program_semantic_invariant')
        elif issue.startswith('fraction_ratio_out_of_range'):
            add('fraction_ratio_out_of_range', ['fraction_semantics'],
                'valid_proper_fraction_examples', 'program_semantic_invariant')
        elif issue.startswith('conflicting_stated_quantities'):
            add('conflicting_stated_quantities', ['evidence_conflict'],
                'resolve_conflicting_quantities', 'explicit_conflict_guard')
        else:
            add(issue.split(':')[0], ['semantic_verification'],
                'worked_examples_for_verification_issue', 'verification')
    return dict(
        schema_version=SCHEMA_VERSION,
        abstention_kind='active' if cues else 'passive',
        failure_cues=cues or ['unclassified_verification_failure'],
        missing_competencies=candidates or ['unknown_gap'],
        evidence_need=needs or ['diagnostic_clarification'],
        academy_target=(candidates[0] if candidates else None),
        verification_issues=list(issues),
        provenance=dict(
            schema_version=SCHEMA_VERSION,
            uses_gold_labels=False,
            cue_sources=sources,
            derivation='transparent_runtime_verification_failure',
            candidate_policy='multiple_candidates_preserved_no_answer_generation',
        ),
    )


def selfcheck():
    add_program = dict(op='add', a=3, b=4)
    mul_program = dict(op='mul', a=2, b=3)
    comp_program = dict(
        op='add', a=dict(op='mul', a=2, b=3),
        b=dict(op='mul', a=4, b=5))
    frac_program = dict(
        op='sub', a=12,
        b=dict(op='frac_of', value=12, p=1, q=2))
    bad_frac = dict(
        op='sub', a=12,
        b=dict(op='frac_of', value=10, p=1, q=2))
    bad_ratio = dict(
        op='sub', a=12,
        b=dict(op='frac_of', value=12, p=3, q=2))
    base_covered = {
        program_signature(add_program),
        program_signature(mul_program),
        program_signature(frac_program),
    }
    checks = dict(
        known_add_ok=bool(verify_program(
            'Aster has 3 pencils. Aster gets 4 more pencils.', add_program,
            base_covered)['ok']),
        unseen_composition_rejected=bool(
            'uncovered_program_structure'
            in ';'.join(verify_program(
                'Aster has 2 boxes with 3 apples in each box. '
                'Bella has 4 boxes with 5 apples in each box. '
                'How many apples in total does Aster and Bella have?',
                comp_program, base_covered)['issues'])),
        quantity_mismatch_rejected=bool(
            'quantity_coverage_mismatch'
            in ';'.join(verify_program(
                'Aster has 5 pencils. How many pencils does Aster have left?',
                dict(op='sub', a=5, b=5), base_covered)['issues'])),
        fraction_alias_ok=bool(verify_program(
            'Aster has 12 pencils and gives 1/2 of them away.',
            frac_program, base_covered)['ok']),
        fraction_whole_mismatch_rejected=bool(
            'fraction_whole_mismatch' in verify_program(
                'Aster has 12 pencils and gives 1/2 of 10.',
                bad_frac, base_covered)['issues']),
        fraction_ratio_rejected=bool(
            'fraction_ratio_out_of_range' in verify_program(
                'Aster has 12 pencils and gives 3/2 of them away.',
                bad_ratio, base_covered)['issues']),
        conflict_guard_detects=bool(
            detect_conflict(
                'Aster has 5 pencils. Aster has 7 pencils. '
                'How many pencils does Aster have?')),
        conflict_guard_clean_on_base=bool(
            detect_conflict(
                'Aster has 7 boxes. Each box contains 2 apples. '
                'How many apples does Aster have in total?') == []),
    )
    return dict(checks=checks, all_ok=all(checks.values()))
