"""NEXUS-157A fixed hybrid synthesis: native evidence-graph synthesis, strict
gap guard, corrected cvc5 variable constants, optional Stitch discovery.

Fixes over 156A:
- any remaining evidence_need (e.g. missing quantity even if unreferenced)
  blocks certification and returns active INSUFFICIENT_EVIDENCE/CONFLICT;
- cvc5 uses mkConst constants for free slot variables instead of mkVar
  (previous 156A failed with 'term ... with free variables');
- same explicit native backtracking, 152B J1-J8 justification and native
  execution; cvc5/Stitch remain explicit attributed tools when available.
"""

from copy import deepcopy
import json

import quantities151 as q151
import grounding152b as grounding

OPS = ('add', 'sub', 'mul', 'div')
ARITY = {'add': 2, 'sub': 2, 'mul': 2, 'div': 2, 'frac_of': 3}


def external_status():
    status = {}
    try:
        import cvc5
        status['cvc5'] = dict(
            available=True,
            version=str(getattr(cvc5, '__version__', 'unknown')))
    except Exception as exc:
        status['cvc5'] = dict(
            available=False, error=f'{type(exc).__name__}: {exc}')
    try:
        import stitch_core
        status['stitch'] = dict(
            available=True,
            version=str(getattr(stitch_core, '__version__', 'unknown')))
    except Exception as exc:
        status['stitch'] = dict(
            available=False, error=f'{type(exc).__name__}: {exc}')
    return status


def _active_relations(evidence):
    return [rel for rel in (evidence.get('relations') or [])
            if rel.get('status') not in ('withdrawn', 'missing')]


def synthesize_native(evidence):
    """Build a slot program from public evidence; fail closed on any gap."""
    needs = []
    issues = []

    def add_need(need):
        if need not in needs:
            needs.append(need)

    def add_issue(issue):
        if issue not in issues:
            issues.append(issue)

    if not isinstance(evidence, dict):
        return dict(
            status=grounding.INSUFFICIENT_EVIDENCE, tokens=[], program=None,
            answer=None, evidence_need=['public_evidence_graph'],
            issues=['missing_evidence_graph'], steps=0, justification=None)

    conflicts = evidence.get('conflicts') or []
    if conflicts:
        for conflict in conflicts:
            add_need('resolve_conflict:' + str(conflict.get('id'))
                     + ':' + str(conflict.get('reason')))
            add_issue('evidence_conflict:' + str(conflict.get('id')))
        return dict(
            status=grounding.CONFLICT, tokens=[], program=None, answer=None,
            evidence_need=needs, issues=issues, steps=0, justification=None)

    goal = evidence.get('goal') or {}
    target = goal.get('target')
    if not target:
        return dict(
            status=grounding.INSUFFICIENT_EVIDENCE, tokens=[], program=None,
            answer=None, evidence_need=['goal_specification'],
            issues=['missing_goal_specification'], steps=0,
            justification=None)

    quantities = evidence.get('quantities') or []
    quantity_map = {}
    for index, quantity in enumerate(quantities):
        qid = quantity.get('id', f'q{index}')
        quantity_map[qid] = index
        if (quantity.get('status') in ('missing', 'withdrawn')
                or quantity.get('value') is None):
            add_need(f'missing_quantity_observation:{qid}')
            add_issue(f'quantity_missing:{qid}')
    relations = _active_relations(evidence)
    by_result = {}
    for relation in relations:
        by_result.setdefault(relation.get('result'), []).append(relation)
    produced = {rel.get('result') for rel in relations}
    if target not in quantity_map and target not in produced:
        add_need(f'relation_support_for_goal_target:{target}')
        add_issue(f'goal_target_unproduced:{target}')
    # Strict 157A guard: any already-known missing evidence blocks acceptance
    # even if the missing quantity is unreferenced by the current chain.
    if needs:
        return dict(
            status=grounding.INSUFFICIENT_EVIDENCE, tokens=[], program=None,
            answer=None, evidence_need=needs, issues=issues, steps=0,
            justification=None)

    steps = [0]

    def build(ref, stack):
        steps[0] += 1
        if ref in quantity_map:
            index = quantity_map[ref]
            quantity = quantities[index]
            if (quantity.get('status') in ('missing', 'withdrawn')
                    or quantity.get('value') is None):
                add_need(f'missing_quantity_observation:{ref}')
                return None
            return index
        if ref in stack:
            add_issue(f'relation_cycle:{ref}')
            return None
        for relation in by_result.get(ref, []):
            kind = relation.get('kind')
            args = list(relation.get('args') or [])
            if kind not in ARITY or len(args) != ARITY[kind]:
                continue
            children = []
            ok = True
            for arg in args:
                child = build(arg, stack | {ref})
                if child is None:
                    ok = False
                    break
                children.append(child)
            if not ok:
                continue
            if kind in OPS:
                return dict(op=kind, a=children[0], b=children[1])
            if kind == 'frac_of':
                return dict(op='frac_of', value=children[0],
                            p=children[1], q=children[2])
        return None

    program = build(target, set())
    if program is None:
        if not needs:
            add_need(f'evidence_graph_incomplete_for_target:{target}')
        add_issue('native_synthesis_failed')
        return dict(
            status=grounding.INSUFFICIENT_EVIDENCE, tokens=[], program=None,
            answer=None, evidence_need=needs, issues=issues, steps=steps[0],
            justification=None)
    if needs:
        return dict(
            status=grounding.INSUFFICIENT_EVIDENCE, tokens=[], program=None,
            answer=None, evidence_need=needs, issues=issues, steps=steps[0],
            justification=None)
    tokens = q151.slot_program_tokens(program)
    record = grounding.justify(evidence, tokens)
    combined_needs = list(record.get('evidence_need') or []) + list(needs)
    if record['status'] == grounding.JUSTIFIED and combined_needs:
        return dict(
            status=grounding.INSUFFICIENT_EVIDENCE, tokens=[], program=None,
            answer=None, evidence_need=combined_needs,
            issues=list(record.get('issues') or []) + issues,
            steps=steps[0], justification=record)
    return dict(
        status=record['status'], tokens=tokens, program=program,
        answer=record.get('answer'),
        evidence_need=combined_needs,
        issues=list(record.get('issues') or []) + issues,
        steps=steps[0], justification=record)


def _op_term(tm, kind, args):
    import cvc5
    K = cvc5.Kind
    if kind == 'add':
        return tm.mkTerm(K.ADD, args[0], args[1])
    if kind == 'sub':
        return tm.mkTerm(K.SUB, args[0], args[1])
    if kind == 'mul':
        return tm.mkTerm(K.MULT, args[0], args[1])
    if kind == 'div':
        return tm.mkTerm(K.DIVISION, args[0], args[1])
    if kind == 'frac_of':
        return tm.mkTerm(
            K.DIVISION, tm.mkTerm(K.MULT, args[0], args[1]), args[2])
    raise ValueError(f'unsupported cvc5 op: {kind}')


def cvc5_verify(evidence, program):
    """Formal equivalence check using bound constants (mkConst, not mkVar)."""
    try:
        import cvc5
    except Exception as exc:
        return dict(available=False, checked=False, equivalent=False,
                    reason=f'{type(exc).__name__}: {exc}')
    if program is None:
        return dict(available=True, checked=False, equivalent=False,
                    reason='no_program')
    try:
        tm = cvc5.TermManager()
        solver = cvc5.Solver(tm)
        solver.setLogic('ALL')
        solver.setOption('tlimit', '2000')
        int_sort = tm.getIntegerSort()
        quantities = evidence.get('quantities') or []
        qvars = {}
        for index, quantity in enumerate(quantities):
            qid = quantity.get('id', f'q{index}')
            qvars[qid] = tm.mkConst(int_sort, f'q{index}')
        slot_vars = [qvars[q.get('id', f'q{i}')]
                     for i, q in enumerate(quantities)]

        def term(node):
            if isinstance(node, int) and not isinstance(node, bool):
                if node < 0 or node >= len(slot_vars):
                    raise ValueError(f'slot_out_of_range:{node}')
                return slot_vars[node]
            if isinstance(node, dict) and 'op' in node:
                kind = node['op']
                if kind in OPS:
                    return _op_term(tm, kind, [
                        term(node['a']), term(node['b'])])
                if kind == 'frac_of':
                    return _op_term(tm, kind, [
                        term(node['value']), term(node['p']),
                        term(node['q'])])
            raise ValueError('malformed_program_node')

        active = _active_relations(evidence)
        by_result = {}
        for relation in active:
            by_result.setdefault(relation.get('result'), []).append(
                relation)

        def evidence_term(ref, stack):
            if ref in qvars:
                return qvars[ref]
            if ref in stack:
                raise ValueError(f'cycle:{ref}')
            rels = by_result.get(ref) or []
            if not rels:
                raise ValueError(f'unresolved_goal_ref:{ref}')
            relation = rels[0]
            kind = relation.get('kind')
            args = list(relation.get('args') or [])
            if kind not in ARITY or len(args) != ARITY[kind]:
                raise ValueError(f'bad_relation:{relation.get("id")}')
            child_terms = [evidence_term(arg, stack | {ref})
                           for arg in args]
            return _op_term(tm, kind, child_terms)

        target = (evidence.get('goal') or {}).get('target')
        candidate_term = term(program)
        goal_term = evidence_term(target, set())
        solver.assertFormula(
            tm.mkTerm(cvc5.Kind.NOT,
                      tm.mkTerm(cvc5.Kind.EQUAL, candidate_term, goal_term)))
        result = solver.checkSat()
        unsat = (result.isUnsat() if hasattr(result, 'isUnsat')
                 else str(result) == 'unsat')
        return dict(available=True, checked=True,
                    equivalent=bool(unsat), result=str(result))
    except Exception as exc:
        return dict(available=True, checked=False, equivalent=False,
                    reason=f'{type(exc).__name__}: {exc}')


def program_to_sexpr(program):
    if isinstance(program, int) and not isinstance(program, bool):
        return f'q{program}'
    op = program['op']
    symbols = {'add': '+', 'sub': '-', 'mul': '*', 'div': '/'}
    if op in symbols:
        return (f"({symbols[op]} {program_to_sexpr(program['a'])} "
                f"{program_to_sexpr(program['b'])})")
    if op == 'frac_of':
        value = program_to_sexpr(program['value'])
        p = program_to_sexpr(program['p'])
        q = program_to_sexpr(program['q'])
        return f'(/ (* {value} {p}) {q})'
    raise ValueError(f'unsupported op: {op}')


def stitch_discover(programs, iterations=4, max_arity=3):
    try:
        import stitch_core
    except Exception as exc:
        return dict(available=False, error=f'{type(exc).__name__}: {exc}',
                    corpus_size=0, abstractions=[])
    corpus = ['(lam (x ' + program_to_sexpr(program) + '))'
              for program in programs if program is not None]
    if len(corpus) < 2:
        return dict(available=True, error=None, corpus_size=len(corpus),
                    abstractions=[], note='corpus_too_small')
    try:
        result = stitch_core.compress(
            corpus, iterations=iterations, max_arity=max_arity, threads=1,
            silent=True, rewrite_check=True)
        abstractions = [str(item) for item in
                        (getattr(result, 'abstractions', None) or [])]
        return dict(
            available=True, error=None, corpus_size=len(corpus),
            abstractions=abstractions,
            abstraction_count=len(abstractions),
            rewrite_check=True,
            provenance='external stitch_core explicit tool; library corpus '
                       'separate from eval; not a hidden runtime solver')
    except Exception as exc:
        return dict(available=True,
                    error=f'{type(exc).__name__}: {exc}',
                    corpus_size=len(corpus), abstractions=[])


def selfcheck():
    evidence = dict(
        case_id='selfcheck',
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
        conflicts=[])
    result = synthesize_native(evidence)
    conflict_evidence = deepcopy(evidence)
    conflict_evidence['conflicts'] = [dict(id='c0', reason='conflict')]
    conflict = synthesize_native(conflict_evidence)
    missing = synthesize_native(dict(
        quantities=[], relations=[], goal={}, conflicts=[]))
    gap = synthesize_native(dict(
        quantities=[
            dict(id='q0', value=10, status='asserted'),
            dict(id='q1', value=4, status='asserted'),
            dict(id='q2', value=7, status='missing'),
        ],
        relations=[dict(id='r0', kind='add', args=['q0', 'q1'],
                        result='v0', status='asserted')],
        goal=dict(id='g0', target='v0', asked='total_now'), conflicts=[]))
    checks = dict(
        native_synthesizes_add=bool(
            result['status'] == grounding.JUSTIFIED
            and result['tokens'] == ['add', 'q0', 'q1']
            and str(result['answer']) == '14'),
        conflict_abstains=bool(
            conflict['status'] == grounding.CONFLICT
            and conflict['evidence_need']),
        missing_goal_abstains=bool(
            missing['status'] == grounding.INSUFFICIENT_EVIDENCE
            and 'goal_specification' in missing['evidence_need']),
        unreferenced_missing_quantity_blocks=bool(
            gap['status'] == grounding.INSUFFICIENT_EVIDENCE
            and any('missing_quantity_observation:q2' == need
                    for need in gap['evidence_need'])
            and gap['answer'] is None),
        sexpr_roundtrip=bool(
            program_to_sexpr(result['program']) == '(+ q0 q1)'),
    )
    return dict(checks=checks, all_ok=all(checks.values()))
