"""Explore semantic candidates through the existing Frontier inventory runtime."""

import grammar085 as g
import nexus021r1
from native086 import Runtime as ParentRuntime
from quant086 import QUESTIONS, Unresolved, plan_for

from alignment086r2 import MAX_TURN_PATHS, proposed_turn


def plan_issue(exc, operations):
    detail = str(exc)
    if detail.startswith('The transfer needs'):
        transfers = [op for op in operations if op['op']=='move']
        if any(op['owner']==op['recipient'] for op in transfers):
            return dict(kind='unresolved_argument_binding',role='recipient',
                        detail='The giver and recipient are the same in this interpretation. Who received the transfer?')
    if detail.startswith(('The starting quantity for ', 'I lack a starting inventory',
                          'The transfer needs a distinct recipient and a known starting inventory')):
        kind = 'missing_world_knowledge'
    else:
        kind = 'unresolved_argument_binding'
    return dict(kind=kind, detail=detail)


def clarification(issues):
    issue = next((item for item in issues if item.get('reason')=='unsupported_polarity'),
                 issues[0] if issues else {})
    kind, detail = issue.get('kind'), issue.get('detail')
    if kind == 'missing_session_context':
        return 'Who does that reference mean in this conversation?'
    if kind == 'missing_world_knowledge':
        return (detail or 'That specific inventory is missing.') + ' Can you supply that fact?'
    if kind == 'unknown_linguistic_expression':
        if issue.get('reason') == 'unsupported_polarity':
            return 'I cannot verify the polarity of that statement. Can you restate what happened?'
        tokens = ' '.join(issue.get('tokens', []))
        return (f'What does "{tokens}" mean for this request?' if tokens else
                'Which action or point in time do you mean?')
    if kind == 'native_uncertainty':
        return (detail or 'The native verification did not resolve this request.') + (
            ' Can you clarify the operation or intended result?')
    if detail and detail.endswith('?'):
        return detail
    if detail:
        return detail
    role = issue.get('role')
    return f'Which {role} did you mean?' if role else 'Which people, objects or time did you mean?'


class Runtime(ParentRuntime):
    def __init__(self, device):
        super().__init__(device)
        self.agendas = {}

    def agenda(self, count):
        if count not in self.agendas:
            names = [f'candidate_{i}' for i in range(count)]
            catalog = [(name, ('input',), 'typed_binding') for name in names]
            catalog.append(('verification', ('typed_binding',), 'result'))
            ready,ids,target,edges,size = nexus021r1.graph(
                catalog, {'input':True}, set(), 'result', 86201+count)
            scores,calls = self.engine.core.composer.paths(edges, [ids[r[0]] for r in ready],
                                                           target,size,'086r2-semantic-alignment')
            ordered = sorted((p['distance'],names.index(r[0])) for r,p in zip(ready,scores,strict=True)
                             if 0 < p['distance'] < self.rt.r9.r7.UNREACH)
            self.agendas[count] = dict(order=[i for _,i in ordered], paths=scores, controller_calls=calls)
        return self.agendas[count]

    def investigate(self, attempts):
        # A checked underflow on a typed plan is a contradiction. Missing facts or
        # inconclusive model output do not falsify a candidate.
        epi = self.native.parent.epistemic
        codes = []
        for entry in attempts:
            native = entry.get('native', {})
            if native.get('status')=='EXECUTED':
                code = 1
            elif native.get('reason')=='inventory underflow':
                code = 0
            else:
                code = epi.ABSTAIN
            codes.append(code)
        indices = [i % len(attempts) for i in range(8)]
        public = dict(n=[.5]*3,b=[.5]*3,preds=indices,
                      wp=[[codes[i] for i in indices]]+[[epi.ABSTAIN]*8 for _ in range(3)],
                      cards=[dict(certified=True,accuracy=1.)]+[dict(certified=False,accuracy=.5) for _ in range(3)])
        compatible = epi.allowed(public,{0:1})
        return dict(compatible=sorted({indices[i] for i in compatible}), codes=codes,
                    advisory_posterior=epi.neural(self.engine.verifier,public,{0:1},self.rt.d))

    def interpret(self, text, store, state=(), statement=False):
        try:
            records = self.language(text)
            alternatives, trace = proposed_turn(records,store,state)
        except ValueError as exc:
            issue = dict(kind='unknown_linguistic_expression',detail=str(exc))
            return dict(status='UNRESOLVED',reason=str(exc),issues=[issue],candidates=[]),state
        attempts, seen = [], set()
        for alternative in alternatives:
            ops, issues = alternative['operations'],alternative['constraints']
            key = g.encode([ops,issues])
            if key in seen:
                continue
            seen.add(key)
            attempt = dict(operations=ops,constraints=issues,score=alternative['score'])
            attempts.append(attempt)
            if not ops:
                continue
            if not state and all(op['op'] in QUESTIONS for op in ops):
                requested = ops[0]
                description = ' '.join(filter(None,(requested.get('attribute'),requested['item'])))
                attempt['planning_issue'] = dict(
                    kind='missing_world_knowledge',
                    detail=f"I have no verified inventory of {description} for {requested['owner']}.")
                continue
            try:
                plan,revised = plan_for(ops,state,statement=statement)
            except Unresolved as exc:
                attempt['planning_issue'] = plan_issue(exc,ops)
                continue
            if plan is not None:
                attempt.update(plan=plan,revised=revised)
        out = dict(status='UNRESOLVED',candidates=trace, tokens=[r['tokens'] for r in records])
        executable = [attempt for attempt in attempts if 'plan' in attempt][:MAX_TURN_PATHS]
        lexical_fast = (len(executable)==1 and len(attempts)==1 and not executable[0]['constraints'] and
                        all(any(h['fast_path'] and not h['unresolved_constraints'] for h in c['candidates'])
                            for c in trace))
        evidence = None
        if executable:
            agenda = dict(order=[0], source='original_021R1_plan_dispatch') if lexical_fast else self.agenda(len(executable))
            out['frontier_agenda'] = agenda
            for i in agenda['order']:
                entry = executable[i]
                entry['native'] = self.run_plan(entry['plan'])
            if not lexical_fast:
                evidence = self.investigate(executable)
                out['verification_evidence'] = evidence
        out['exploration'] = [{k:v for k,v in entry.items() if k!='revised'} for entry in attempts]
        if len(attempts)==1 and len(executable)==1 and not executable[0]['constraints']:
            entry = executable[0]
            if entry.get('native',{}).get('status')=='UNRESOLVED':
                out.update(plan=entry['plan'],native=entry['native'],operations=entry['operations'])

        rejected = {id(executable[i]) for i,code in enumerate(evidence['codes']) if code==0} if evidence else set()
        viable = [attempt for attempt in attempts if id(attempt) not in rejected]
        verified = [entry for entry in viable if not entry['constraints'] and
                    entry.get('native',{}).get('status')=='EXECUTED']
        if verified and len(viable)==len(verified):
            winner = verified[0]
            if all(entry['plan']==winner['plan'] and entry['revised']==winner['revised'] for entry in verified):
                return dict(out,status='EXECUTED',operations=winner['operations'],plan=winner['plan'],
                            native=winner['native'],selected=attempts.index(winner)),winner['revised']
            # A common number under distinct verified analyses is safe for a read-only turn;
            # leave the identity and interpretation unresolved in the diagnostic record.
            if (all(entry['revised']==list(state) for entry in verified)
                    and len({entry['native']['answer'] for entry in verified})==1):
                return dict(out,status='EXECUTED',operations=[],native=winner['native'],answer_consensus=True),state
        issues = [issue for entry in viable for issue in entry['constraints']]
        if not issues:
            issues = [entry['planning_issue'] for entry in viable if 'planning_issue' in entry]
        if not issues:
            reason = next((entry['native'].get('reason') for entry in attempts if entry.get('native',{}).get('reason')),None)
            if reason:
                issues = [dict(kind='native_uncertainty',detail=reason)]
            elif len(viable)>1:
                issues = [dict(kind='unresolved_argument_binding',reason='competing_interpretations')]
            elif any(entry['operations'] and not any(op['op'] in QUESTIONS for op in entry['operations'])
                     for entry in attempts) and not statement:
                issues = [dict(kind='unknown_linguistic_expression',detail='No quantitative question was found.')]
            else:
                issues = [dict(kind='native_uncertainty')]
        return dict(out,reason=clarification(issues),issues=issues),state
