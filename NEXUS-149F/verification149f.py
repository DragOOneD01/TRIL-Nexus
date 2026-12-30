"""NEXUS-149F runtime verification extended for number words and lexical forms.

Transparent post-generation checks + pre-generation conflict guard for the
char-level lexical-generalization increment. Extends 149E verification with
number-word quantity extraction (zero..twenty) and both-style conflicts.
Never reads evaluator gold labels and never generates an answer.
"""

from collections import Counter
import re

TOKEN_RE = re.compile(r'[a-z0-9]+')
SCHEMA_VERSION = '149f.v1'

NUMBER_WORDS = {
    'zero': 0, 'one': 1, 'two': 2, 'three': 3, 'four': 4, 'five': 5,
    'six': 6, 'seven': 7, 'eight': 8, 'nine': 9, 'ten': 10,
    'eleven': 11, 'twelve': 12, 'thirteen': 13, 'fourteen': 14,
    'fifteen': 15, 'sixteen': 16, 'seventeen': 17, 'eighteen': 18,
    'nineteen': 19, 'twenty': 20,
}


def tokenize(text):
    return TOKEN_RE.findall(str(text).casefold())


def value_of_token(token):
    if token.isdigit():
        return int(token)
    return NUMBER_WORDS.get(token)


def numeric_tokens(question):
    values = []
    for token in tokenize(question):
        value = value_of_token(token)
        if value is not None:
            values.append(value)
    return values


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
    """Fail-closed explicit conflict guard, digit or number-word forms."""
    tokens = tokenize(question)
    values = {}
    conflicts = []

    def record(subject, item, value):
        values.setdefault((subject, item), set()).add(int(value))

    index = 0
    while index < len(tokens) - 2:
        if tokens[index + 1] != 'has':
            index += 1
            continue
        subject = tokens[index]
        if (index + 5 < len(tokens) and tokens[index + 2] == 'both'
                and tokens[index + 4] == 'and'):
            first = value_of_token(tokens[index + 3])
            second = value_of_token(tokens[index + 5])
            item = tokens[index + 6] if index + 6 < len(tokens) else None
            if first is not None and second is not None and item:
                if first != second:
                    conflicts.append(
                        f'conflicting_stated_quantities:{subject}:{item}:'
                        f'{min(first, second)}!={max(first, second)}')
                record(subject, item, first)
                record(subject, item, second)
                index += 1
                continue
        number = value_of_token(tokens[index + 2])
        if number is not None and index + 3 < len(tokens):
            item = tokens[index + 3]
            if item.isalpha() and item not in NUMBER_WORDS:
                record(subject, item, number)
        index += 1

    for (subject, item), seen in sorted(values.items()):
        if len(seen) > 1:
            joined = '!='.join(str(value) for value in sorted(seen))
            issue = (f'conflicting_stated_quantities:{subject}:{item}:{joined}')
            if issue not in conflicts:
                conflicts.append(issue)
    return conflicts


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


def diagnose_low_confidence(confidence, threshold):
    cue = (f'low_program_confidence:{float(confidence):.6f}'
           f'<{float(threshold):.6f}')
    return dict(
        schema_version=SCHEMA_VERSION,
        abstention_kind='active',
        failure_cues=[cue],
        missing_competencies=['semantic_verification',
                              'calibrated_confidence'],
        evidence_need=['calibrated_examples_or_higher_confidence_support'],
        academy_target='semantic_verification',
        provenance=dict(
            schema_version=SCHEMA_VERSION,
            uses_gold_labels=False,
            cue_sources=['calibrated_program_confidence_threshold'],
            derivation='transparent_runtime_confidence_gate',
            candidate_policy='fail_closed_no_answer_generation',
        ),
    )


def selfcheck():
    add_program = dict(op='add', a=5, b=3)
    comp_program = dict(
        op='add', a=dict(op='mul', a=2, b=3),
        b=dict(op='mul', a=4, b=5))
    frac_program = dict(
        op='sub', a=12,
        b=dict(op='frac_of', value=12, p=1, q=2))
    covered = {
        program_signature(add_program),
        program_signature(frac_program),
    }
    checks = dict(
        number_words_parsed=bool(
            numeric_tokens(
                'Milo starts with five marbles. Later, Milo receives '
                'three additional marbles.') == [5, 3]),
        mixed_number_words_ok=bool(
            verify_program(
                'Milo starts with five marbles. Later, Milo receives '
                'three additional marbles.', add_program, covered)['ok']),
        unseen_composition_rejected=bool(
            'uncovered_program_structure'
            in ';'.join(verify_program(
                'Milo has 2 crates with 3 marbles. '
                'Nora has 4 crates with 5 marbles. '
                'How many marbles in total does Milo and Nora have?',
                comp_program, covered)['issues'])),
        fraction_alias_ok=bool(
            verify_program(
                'Milo has 12 marbles and donates 1/2 of the collection.',
                frac_program, covered)['ok']),
        quantity_mismatch_rejected=bool(
            'quantity_coverage_mismatch'
            in ';'.join(verify_program(
                'Milo has 5 marbles. How many marbles does Milo have left?',
                dict(op='sub', a=5, b=5), covered)['issues'])),
        conflict_digits=bool(detect_conflict(
            'Aster has 5 pencils. Aster has 7 pencils. '
            'How many pencils does Aster have?')),
        conflict_number_words=bool(detect_conflict(
            'Milo has five marbles. Milo has seven marbles. '
            'How many marbles does Milo have?')),
        conflict_both_form=bool(detect_conflict(
            'Aster has both 5 and 7 pencils. '
            'How many pencils does Aster have?')),
        conflict_clean=bool(detect_conflict(
            'Milo starts with five marbles. Later, Milo receives '
            'three additional marbles.') == []),
        low_confidence_diagnosis=bool(
            diagnose_low_confidence(0.2, 0.8)['abstention_kind'] == 'active'),
    )
    return dict(checks=checks, all_ok=all(checks.values()))
