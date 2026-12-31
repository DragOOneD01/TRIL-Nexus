"""NEXUS-157A real-derived evidence-graph curriculum + parser.

Derives training evidence annotations from curriculum slot programs (real
ASDiv/MAWPS train rows only; no evaluator gold/answer text at runtime):
ROLES <USED|DISTRACTOR per extracted quantity> SEP
REL <op> <arg...> <vK> ... GOAL <target qK|vK> ANSWER
"""

from hashlib import sha256

import quantities151 as q151
import grounding152b as grounding

SPECIALS = ['<pad>', '<start>', '<end>', '<unk>']
MARKERS = ['ROLES', 'USED', 'DISTRACTOR', 'SEP', 'REL', 'GOAL', 'ANSWER']
OPS = ['add', 'sub', 'mul', 'div', 'frac_of']
SLOT_REFS = [f'q{i}' for i in range(q151.SLOT_COUNT)]
RESULT_REFS = [f'v{i}' for i in range(q151.SLOT_COUNT)]
EVIDENCE_VOCAB = SPECIALS + MARKERS + OPS + SLOT_REFS + RESULT_REFS
EVIDENCE_INDEX = {token: i for i, token in enumerate(EVIDENCE_VOCAB)}
ARITY = {'add': 2, 'sub': 2, 'mul': 2, 'div': 2, 'frac_of': 3}


def _arity(kind):
    return ARITY[kind]


def serialize_evidence(program, quantities_values):
    used = set(q151.collect_slots(program))
    count = len(quantities_values)
    roles = ['USED' if index in used else 'DISTRACTOR'
             for index in range(count)]
    relations = []

    def emit(node):
        if isinstance(node, int) and not isinstance(node, bool):
            return f'q{node}'
        op = node['op']
        if op in ('add', 'sub', 'mul', 'div'):
            args = [emit(node['a']), emit(node['b'])]
        elif op == 'frac_of':
            args = [emit(node['value']), emit(node['p']), emit(node['q'])]
        else:
            raise ValueError(f'unsupported program op: {op}')
        result = f'v{len(relations)}'
        relations.append(dict(
            id=f'r{len(relations)}', kind=op, args=args, result=result,
            semantic=f'{op}_relation', status='asserted',
            support='curriculum_slot_program_annotation',
            provenance=dict(source='curriculum_label', not_runtime_input=True)))
        return result

    target = emit(program)
    tokens = ['ROLES'] + roles + ['SEP']
    for relation in relations:
        tokens += ['REL', relation['kind']] + relation['args'] + [
            relation['result']]
    tokens += ['GOAL', target, 'ANSWER']
    return tokens


def build_evidence_from_tokens(question, tokens):
    values = q151.extract_quantities(question)
    tokens = [str(token) for token in tokens]
    issues = []
    position = [0]

    def take():
        if position[0] >= len(tokens):
            issues.append('unexpected_end_of_evidence_tokens')
            return None
        value = tokens[position[0]]
        position[0] += 1
        return value

    if take() != 'ROLES':
        return dict(ok=False, issues=['missing_ROLES_marker'], evidence=None)
    roles = []
    while position[0] < len(tokens) and tokens[position[0]] != 'SEP':
        role = take()
        if role not in ('USED', 'DISTRACTOR'):
            return dict(ok=False, issues=[f'unknown_role:{role}'],
                        evidence=None)
        roles.append(role)
    if take() != 'SEP':
        return dict(ok=False, issues=['missing_SEP_marker'], evidence=None)
    if len(roles) != len(values):
        return dict(ok=False,
                    issues=[f'role_quantity_count_mismatch:'
                            f'{len(roles)}!={len(values)}'], evidence=None)
    if not values:
        return dict(ok=False, issues=['no_quantities'], evidence=None)

    relations = []
    produced = set()
    while position[0] < len(tokens) and tokens[position[0]] == 'REL':
        take()
        kind = take()
        if kind not in ARITY:
            return dict(ok=False, issues=[f'unknown_relation_kind:{kind}'],
                        evidence=None)
        args = []
        for _ in range(_arity(kind)):
            arg = take()
            if arg is None:
                return dict(ok=False, issues=['truncated_relation_args'],
                            evidence=None)
            if arg.startswith('q') and arg[1:].isdigit():
                if int(arg[1:]) >= len(values):
                    return dict(ok=False,
                                issues=[f'relation_arg_slot_out_of_range:{arg}'],
                                evidence=None)
                args.append(f'q{int(arg[1:])}')
            elif arg in produced:
                args.append(arg)
            else:
                return dict(ok=False,
                            issues=[f'relation_arg_unresolved:{arg}'],
                            evidence=None)
        result = take()
        expected = f'v{len(relations)}'
        if result != expected:
            return dict(ok=False,
                        issues=[f'nonsequential_result:{result}:expected={expected}'],
                        evidence=None)
        produced.add(result)
        relations.append(dict(
            id=f'r{len(relations)}', kind=kind, args=args, result=result,
            semantic=f'{kind}_relation', status='asserted',
            support='predicted_evidence_tokens',
            provenance=dict(source='learned_evidence_extractor')))
    if take() != 'GOAL':
        return dict(ok=False, issues=['missing_GOAL_marker'], evidence=None)
    target = take()
    if target is None or (target not in produced
                          and not (target.startswith('q')
                                   and target[1:].isdigit()
                                   and int(target[1:]) < len(values))):
        return dict(ok=False, issues=[f'goal_target_unresolved:{target}'],
                    evidence=None)
    if take() != 'ANSWER':
        return dict(ok=False, issues=['missing_ANSWER_marker'], evidence=None)
    if position[0] != len(tokens):
        return dict(ok=False, issues=['trailing_evidence_tokens'],
                    evidence=None)
    if issues:
        return dict(ok=False, issues=issues, evidence=None)

    quantities = []
    for index, (value, role) in enumerate(zip(values, roles)):
        quantities.append(dict(
            id=f'q{index}', value=value, role=role,
            entity=None if role == 'DISTRACTOR' else 'e_owner',
            item='e_item', surface=str(value),
            is_distractor=role == 'DISTRACTOR', status='asserted',
            provenance=dict(source='predicted_evidence_tokens')))
    question_hash = sha256(str(question).encode('utf-8')).hexdigest()
    evidence = dict(
        case_id=f'pred157-{question_hash[:12]}',
        utterance=str(question), utterance_sha256=question_hash,
        entities=[], quantities=quantities, relations=relations,
        goal=dict(id='g0', target=target, asked='answer',
                  unit='e_item', participants=[]),
        conflicts=[],
        provenance=dict(
            schema_version='157a.predicted_evidence.v1',
            extractor='token_level_transformer_real_derived_curriculum',
            includes_evaluator_gold=False, uses_gold_labels=False))
    return dict(ok=True, issues=[], evidence=evidence, tokens=tokens,
                quantities_values=values, roles=roles, relations=relations,
                goal=dict(target=target, asked='answer'))


def curriculum_evidence_for_row(row):
    tokens = serialize_evidence(
        row['slot_program'], row.get('quantities_values')
        or q151.extract_quantities(row['question']))
    evidence = build_evidence_from_tokens(row['question'], tokens)
    if not evidence['ok']:
        raise RuntimeError(
            f"curriculum evidence serialization invalid: {evidence['issues']}")
    record = grounding.justify(
        evidence['evidence'], row['slot_tokens'])
    if record['status'] != grounding.JUSTIFIED:
        raise RuntimeError(
            'curriculum evidence graph does not justify curriculum program: '
            f"{row.get('question_sha256')} {record['status']} "
            f"{record.get('issues')}")
    return dict(tokens=tokens, evidence=evidence['evidence'])


def selfcheck():
    row = dict(
        question='Milo has 10 pencils and receives 4 more pencils. '
                 'How many pencils does Milo have now?',
        slot_program=dict(op='add', a=0, b=1),
        slot_tokens=['add', 'q0', 'q1'],
        quantities_values=[10, 4],
        question_sha256='selfcheck')
    built = curriculum_evidence_for_row(row)
    bad = build_evidence_from_tokens(row['question'], ['ROLES', 'USED', 'SEP',
                                                       'GOAL', 'v0', 'ANSWER'])
    checks = dict(
        serialize_roundtrip=bool(
            built['tokens'] == ['ROLES', 'USED', 'USED', 'SEP', 'REL', 'add',
                                'q0', 'q1', 'v0', 'GOAL', 'v0', 'ANSWER']),
        curriculum_justifies=bool(built['evidence']['goal']['target'] == 'v0'),
        malformed_rejected=bool(not bad['ok']),
        vocab_specials=bool(
            EVIDENCE_VOCAB[:4] == SPECIALS
            and len(EVIDENCE_VOCAB) == len(set(EVIDENCE_VOCAB))),
    )
    return dict(checks=checks, all_ok=all(checks.values()))
