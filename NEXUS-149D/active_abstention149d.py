"""NEXUS-149D active/passive abstention diagnosis schema.

Derives abstention taxonomy ONLY from observable runtime failure cues
(unseen vocabulary, missing quantities, parse/execution issues, explicit
epistemic flags). Never reads evaluator gold labels and never produces an
answer. Multiple missing-competency candidates are preserved; the Academy
objective is an advisory target derived from those candidates.
"""

SCHEMA_VERSION = '149d.v1'


def _provenance(cases):
    return dict(
        schema_version=SCHEMA_VERSION,
        uses_gold_labels=False,
        cue_sources=cases,
        derivation='transparent_schema_from_runtime_failure_cues',
        candidate_policy='multiple_candidates_preserved_no_answer_generation',
    )


def diagnose(case):
    """Return active/passive abstention classification for one runtime case."""
    status = case.get('status')
    detail = str(case.get('detail') or '')
    oov = list(case.get('oov_tokens') or [])
    question = case.get('question')
    executed = bool(case.get('executed'))

    if status == 'verified_answer' and executed:
        return dict(
            schema_version=SCHEMA_VERSION,
            abstention_kind='none',
            failure_cues=[],
            missing_competencies=[],
            evidence_need=[],
            academy_target=None,
            provenance=_provenance(['native_execution_succeeded']),
        )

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

    if question is not None and not str(question).strip():
        add('empty_question', ['input_evidence'], 'non_empty_question',
            'input_validation')
    if detail == 'missing_input':
        add('missing_input', ['input_evidence'], 'non_empty_question',
            'input_validation')
    if case.get('epistemic_flag') == 'contradiction':
        add('contradictory_premises', ['evidence_conflict'],
            'resolve_conflicting_quantities', 'epistemic_probe_flag')
    if detail == 'missing_quantities':
        add('missing_quantities', ['input_evidence', 'semantic_binding'],
            'explicit_quantities', 'input_validation')
    if oov or 'unseen_vocabulary' in detail:
        add(f'unseen_vocabulary:{len(oov)}',
            ['lexical_grounding', 'math_language_interface'],
            'independent_examples_for_unseen_terms', 'vocabulary_coverage')
    if 'unresolved_argument_binding' in detail:
        add('argument_binding_failure', ['semantic_binding'],
            'parallel_examples_with_explicit_role_binding', 'native_binding')
    if status == 'parse_failure' or any(
            marker in detail for marker in (
                'trailing program tokens', 'incomplete program',
                'unexpected program token', 'incomplete_target')):
        add('unparseable_program',
            ['program_structure', 'math_language_interface'],
            'valid_program_examples_for_question_family', 'program_parse')
    if 'division_by_zero' in detail:
        add('execution_issue:division_by_zero',
            ['arithmetic_constraints', 'operation_semantics'],
            'worked_examples_with_valid_divisors', 'native_execution')
    elif 'unsupported operation' in detail:
        add('execution_issue:unsupported_operation',
            ['operation_set_gap'],
            'independent_operation_examples', 'native_execution')
    elif (status == 'abstained' and detail and not cues
          and not detail.startswith('unseen_vocabulary')
          and detail != 'missing_quantities'):
        issue = detail.split(':')[-1].strip() or 'execution_issue'
        add(f'execution_issue:{issue}', ['arithmetic_operation'],
            'worked_examples_for_execution_issue', 'native_execution')

    if not cues:
        return dict(
            schema_version=SCHEMA_VERSION,
            abstention_kind='passive',
            failure_cues=['unclassified_abstention'],
            missing_competencies=['unknown_gap'],
            evidence_need=['diagnostic_clarification'],
            academy_target=None,
            provenance=_provenance(['no_identifiable_failure_cue']),
        )

    return dict(
        schema_version=SCHEMA_VERSION,
        abstention_kind='active',
        failure_cues=cues,
        missing_competencies=candidates,
        evidence_need=needs,
        academy_target=candidates[0] if candidates else None,
        provenance=_provenance(sources),
    )


def formulate_objective(diagnosis):
    """Turn an active diagnosis into an Academy objective proposal."""
    if diagnosis.get('abstention_kind') != 'active':
        return dict(
            formulated=False,
            reason='abstention_not_active',
            provenance=dict(schema_version=SCHEMA_VERSION,
                            uses_gold_labels=False),
        )
    target = diagnosis.get('academy_target')
    return dict(
        formulated=bool(target),
        objective_id=f"academy:{target}",
        target_competency=target,
        candidate_competencies=list(
            diagnosis.get('missing_competencies') or []),
        evidence_need=list(diagnosis.get('evidence_need') or []),
        provenance=dict(
            schema_version=SCHEMA_VERSION,
            uses_gold_labels=False,
            source_cues=list(diagnosis.get('failure_cues') or []),
            advisory_only=True,
        ),
    )


def selfcheck():
    oov = diagnose(dict(
        status='abstained', detail='unseen_vocabulary:2 tokens',
        oov_tokens=['both', 'among'], question='Aster has both 5 and 7.',
        executed=False))
    parsed = diagnose(dict(
        status='parse_failure',
        detail='ValueError: trailing program tokens',
        oov_tokens=[], question='Aster has 3 pencils.', executed=False))
    passive = diagnose(dict(
        status='abstained', detail=None, oov_tokens=[],
        question='Aster has 3 pencils.', executed=False))
    missing = diagnose(dict(
        status='abstained', detail='missing_quantities', oov_tokens=[],
        question='Aster has pencils.', executed=False))
    solved = diagnose(dict(
        status='verified_answer', detail=None, oov_tokens=[],
        question='Aster has 3 pencils.', executed=True))
    empty = diagnose(dict(
        status='abstained', detail='missing_input', oov_tokens=[],
        question='', executed=False))
    checks = dict(
        oov_active=bool(oov['abstention_kind'] == 'active'
                        and 'lexical_grounding' in oov['missing_competencies']
                        and oov['provenance']['uses_gold_labels'] is False),
        parse_active=bool(parsed['abstention_kind'] == 'active'
                          and 'math_language_interface'
                          in parsed['missing_competencies']),
        unclassified_passive=bool(
            passive['abstention_kind'] == 'passive'
            and passive['missing_competencies'] == ['unknown_gap']),
        missing_quantities_active=bool(
            missing['abstention_kind'] == 'active'
            and 'input_evidence' in missing['missing_competencies']),
        verified_none=bool(solved['abstention_kind'] == 'none'),
        empty_active=bool(empty['abstention_kind'] == 'active'
                          and 'input_evidence' in empty['missing_competencies']),
        objective_from_active=bool(
            formulate_objective(oov)['formulated'] is True
            and formulate_objective(oov)['target_competency']
            == 'lexical_grounding'),
        objective_not_from_passive=bool(
            formulate_objective(passive)['formulated'] is False),
    )
    return dict(checks=checks, all_ok=all(checks.values()))
