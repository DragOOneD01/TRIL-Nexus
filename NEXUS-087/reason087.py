"""Native execution of supported readings, including read-only hypotheses."""

import grammar085 as g
from alignment086r2 import is_negative, proposed_turn
from quant086 import QUESTIONS,Unresolved,plan_for,propose
from runtime086r2 import Runtime as AlignmentRuntime,clarification,plan_issue
from native085 import ROOT, module


TEMPORAL = ('current','initial')


def answer(native):
    return native.get('answer') if native.get('status')=='EXECUTED' else None


def polarity(records):
    return any(is_negative(t.casefold()) for record in records for t in record['tokens'])


class Reasoner(AlignmentRuntime):
    def relational(self, text, store):
        try:
            row = dict(id='dialogue-route',text=text)
            records = self.native.observe([row])
            if polarity(records):
                return None
            if not hasattr(self,'legacy_console'):
                self.legacy_console = module('nexus087_legacy_console',ROOT/'NEXUS-085/run.py')
            prediction = self.legacy_console.predict([row],records,self.native,store)[0]
            if prediction['native'] and not prediction['retrieval']['unread']:
                return prediction
        except ValueError:
            return None
        return None

    def exact(self, records, store, state, statement):
        names = {p for op in state for p in (op['owner'],op.get('recipient')) if p}
        ops,candidates,errors = propose(records,store,names)
        if errors:
            return None,dict(operations=ops,candidates=candidates,issues=errors)
        result = dict(operations=ops,candidates=candidates,source='verified_R1_frame',
                      tokens=[r['tokens'] for r in records])
        try:
            plan,revised = plan_for(ops,state,statement=statement)
        except Unresolved as exc:
            issue = plan_issue(exc,ops)
            if not state and ops and all(op['op'] in QUESTIONS for op in ops):
                request = ops[0]
                issue = dict(kind='missing_world_knowledge',
                             detail=f"No verified inventory of {request['item']} for {request['owner']}.")
            return dict(result,status='UNRESOLVED',issues=[issue],reason=clarification([issue])),state
        if plan is None:
            return dict(result,status='UNRESOLVED',reason='No quantitative question was found.'),state
        native = self.run_plan(plan)
        return dict(result,status=native['status'],plan=plan,native=native),(
            revised if native['status']=='EXECUTED' else state)

    def try_native(self, ops, state, statement):
        if not ops:
            return dict(operations=[],reason='No complete typed operation to execute.')
        try:
            plan,revised = plan_for(ops,state,statement=statement)
        except Unresolved as exc:
            return dict(operations=ops,issue=plan_issue(exc,ops))
        if plan is None:
            return dict(operations=ops,issue=dict(kind='missing_session_context',detail='No question objective was bound.'))
        return dict(operations=ops,plan=plan,revised=revised)

    def explore(self, attempts):
        plan_attempts = [x for x in attempts if 'plan' in x]
        if not plan_attempts:
            return {}
        agenda = self.agenda(len(plan_attempts))
        # A failed exploration agenda does not suppress independently executable native plans.
        order = [*agenda['order'],*(i for i in range(len(plan_attempts)) if i not in agenda['order'])]
        for i in order:
            item = plan_attempts[i]
            item['native'] = self.run_plan(item['plan'])
        return dict(agenda=agenda,native_plan_dispatch=order,epistemic=self.investigate(plan_attempts))

    def grounded_extension(self, trace, records):
        """One observed lexical extension of a fully anchored, read-only objective."""
        if len(trace)!=1 or len(records)!=1:
            return None
        for candidate in trace[0]['candidates']:
            op = candidate['semantic']
            if (not op or op['op'] not in TEMPORAL or candidate['moved_components']
                    or not candidate['unresolved_constraints']):
                continue
            issues = candidate['unresolved_constraints']
            if any(issue.get('reason')!='unmatched_content' for issue in issues):
                continue
            gaps = [gap for gap in candidate['unmatched_token_spans'] if not gap['layout']]
            if len(gaps)!=1 or not 1<=len(gaps[0]['tokens'])<=3 or not all(t.isalpha() for t in gaps[0]['tokens']):
                continue
            tokens = records[0]['tokens']
            lo,hi = trace[0]['span']
            pattern = list(g.words(tokens[lo:hi]))
            binding = {}
            kind = dict(owner='$E',item='$I',attribute='$A')
            for role, argument in candidate['arguments'].items():
                span = argument['span']
                if span is None or span[1]-span[0]!=1 or role not in kind:
                    break
                position = span[0]-lo
                pattern[position] = kind[role]
                binding[role] = position
            else:
                # Any skipped layout remains in diagnostics, not in the learned lexical cue.
                remap = {i:j for j,i in enumerate(p for p,t in enumerate(pattern) if t!=',')}
                return dict(cue=[t for t in pattern if t!=','],binding={k:remap[i] for k,i in binding.items()},
                            operation=op,fragment=g.words(gaps[0]['tokens']),
                            context=self.native.context(records[0],lo,hi),constraint=gaps[0])
        return None

    def interpret(self, text, store, state=(), statement=False):
        try:
            records = self.language(text)
        except ValueError as exc:
            return dict(status='UNRESOLVED',type='unsupported',reason=str(exc)),state
        negative = polarity(records)
        exact, revised = self.exact(records,store,state,statement)
        if exact and not negative:
            return exact,revised
        alternatives,trace = proposed_turn(records,store,state)
        extension = None if negative else self.grounded_extension(trace,records)
        out = dict(status='UNRESOLVED',type='unsupported',alignment=trace,
                   tokens=[record['tokens'] for record in records],exact_diagnostic=revised if exact is None else exact)
        if extension:
            # The hypotheses are actual native temporal contracts, never learned from a word list.
            attempts = [self.try_native([dict(extension['operation'],op=op)],state,False) for op in TEMPORAL]
            out.update(cognitive=self.explore(attempts),extension=extension,
                       attempts=[{k:v for k,v in x.items() if k!='revised'} for x in attempts])
            if all(answer(x.get('native',{})) is not None for x in attempts):
                return dict(out,type='temporal_options',reason='An ungrounded modifier can change the time reference.'),state
        else:
            attempts = [dict(self.try_native(x['operations'],state,statement),constraints=x['constraints'])
                        for x in alternatives]
            out['cognitive'] = self.explore(attempts)
            out['attempts'] = [{k:v for k,v in x.items() if k!='revised'} for x in attempts]
            complete = [x for x in attempts if not x['constraints'] and 'plan' in x]
            # All surviving safe readings must agree before the host may make a verified commitment.
            if not negative and complete and len(complete)==len(attempts):
                lead = complete[0]
                if (all(answer(x.get('native',{})) is not None for x in complete)
                        and all(x['plan']==lead['plan'] and x['revised']==lead['revised'] for x in complete)):
                    return dict(out,status='EXECUTED',type='verified',operations=lead['operations'],
                                plan=lead['plan'],native=lead['native']),lead['revised']
                if all(answer(x.get('native',{})) is not None for x in complete) and all(
                    all(op['op'] in QUESTIONS for op in x['operations']) for x in complete
                ):
                    if len({answer(x['native']) for x in complete})==1:
                        return dict(out,type='conditional',reason='The supported readings agree on the quantity.'),state
                    return dict(out,type='competing',reason='Different verified bindings produce different quantities.'),state
            if not negative and any(answer(x.get('native',{})) is not None and
                                    all(op['op'] in QUESTIONS for op in x['operations']) for x in attempts):
                return dict(out,type='conditional',reason='The supported reading uses only the recorded inventory.'),state
            if not negative and any(answer(x.get('native',{})) is not None for x in attempts):
                return dict(out,type='conditional_mutation',
                            reason='A supported event can be evaluated without committing it.'),state
        issues = ([x for branch in alternatives for x in branch['constraints']] +
                  [x['issue'] for x in attempts if 'issue' in x])
        if negative:
            issues.insert(0,dict(kind='unknown_linguistic_expression',reason='unsupported_polarity'))
        if not issues:
            codes = [x.get('native',{}).get('reason') for x in attempts]
            issues = [dict(kind='native_uncertainty',detail=next((x for x in codes if x),'The scope could not be verified.'))]
        return dict(out,issues=issues,reason=clarification(issues)),state
