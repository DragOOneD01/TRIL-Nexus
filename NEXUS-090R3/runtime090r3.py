"""Compositional lexical evidence with transactional Frontier verification."""

import re
from copy import deepcopy

from access090r1 import Runtime as Access
from dialogue087 import Conversation, digest
from grammar085 import encode
from lexical090r3 import ROLES, WORD, difference, scoped, two_edits
from quant086 import QUESTIONS
from runtime090r2 import Dialogue as PreviousDialogue, Runtime as PreviousRuntime, previous_completion
from surface090r3 import project


def witnessed(result):
    """Unedited evidence from supported historical bindings, including partial turns."""
    for segment in result.get('residual', {}).get('proposals', []):
        certain = {encode(c['operation']): c['operation'] for c in segment.get('suggestions', [])
                   if c.get('supported') and c.get('source') != 'neural_revision'}
        if len(certain) == 1:
            yield next(iter(certain.values()))


def projection(attempt):
    plan, native = attempt['plan'], attempt['native']
    targets = plan['query']['targets']
    horizon = plan['query']['after']
    return dict(groups=[plan['groups'][i] for i in targets],
                initial=[native['snapshots'][0][i] for i in targets],
                requested=[native['snapshots'][horizon][i] for i in targets], answer=native['answer'])


def nearby(word, target):
    return (word == target or bool(difference(word, target)) or
            two_edits(word, target) or two_edits(target, word))


class Runtime(PreviousRuntime):
    variant = 'R3'

    def adjudicate(self, hypothesis, result, after, store, state, literal, statement):
        operations = result.get('operations', [])
        goals = [op for op in operations if op['op'] in QUESTIONS]
        native = result.get('native', {})
        residual = result.get('residual', {})
        if (result['status'] != 'EXECUTED' or not operations or len(goals) > 1
                or type(native.get('answer')) is not int
                or residual.get('outcome') not in ('preserved', 'verified')):
            return None, dict(reason='verified_complete_native_candidate_required')
        mutations = [op for op in operations if op['op'] not in QUESTIONS]
        if list(after) != [*state, *mutations]:
            return None, dict(reason='candidate_world_delta_mismatch')
        goal = goals[0] if goals else None
        if hypothesis.get('context') and goal != hypothesis['context']['goal']:
            return None, dict(reason='previous_objective_mismatch')
        scope, _ = scoped(state)
        observed = {(op.get('owner'), role, op[role]) for op in literal
                    for role in ('item', 'attribute') if op.get(role)}
        raw_words = list(WORD.finditer(hypothesis['raw']))
        prior = {word.casefold() for word in WORD.findall(self.prior['text'])} if self.prior else set()
        for edit in hypothesis['edits']:
            target = edit['replacement']
            if target in {str(op.get(role, '')).casefold() for op in operations
                          for role in (*ROLES, 'quantity')}:
                return None, dict(reason='protected_binding', occurrence=edit)
            matches = [(op, role) for op in operations for role in ('item', 'attribute') if op.get(role) == target]
            untouched = any(m.group().casefold() == target and list(m.span()) != edit['span'] for m in raw_words)
            if matches:
                for op, role in matches:
                    same_scope = any(row['owner'] == op['owner'] and row['item'] == op['item']
                                     and row['role'] == role
                                     and (not op.get('attribute') or row['attribute'] == op['attribute'])
                                     for row in scope.get(target, ()))
                    # A second untouched occurrence must already have a historical typed witness.
                    witnessed_here = untouched and (op['owner'], role, target) in observed
                    acquired_attribute = role == 'attribute' and role in self.residual_lexicon.get(target, ())
                    if not (same_scope or witnessed_here or acquired_attribute and op['op'] == 'init'
                            and (op['owner'], 'item', op['item']) in observed):
                        return None, dict(reason='missing_independent_lexical_evidence', occurrence=edit)
            elif not (edit['anchor'] and target in prior and edit['kind'] != 'internal_digit'):
                return None, dict(reason='unverified_lexical_anchor', occurrence=edit)
        unknown = [op for op in mutations if (op['op'] == 'init'
                    and 'item' not in self.residual_lexicon.get(op['item'], ())
                    and not any(op['owner'] == e['owner'] for e in scope.get(op['item'], ()))
                    and (goal is None or goal.get('item') != op['item']))]
        if not unknown:
            return (result, list(after)), dict(reason='native_transaction_verified', mode='complete',
                                               committed=mutations, objective=goal)
        if goal is None:
            return None, dict(reason='unresolved_inventory_identity', unresolved=unknown)
        # A partial projection is available only for bounded, otherwise bound declarations.
        # Keep a declaration unresolved if its lexical identity may denote the objective's item.
        dependencies = []
        for op in unknown:
            word, target = op['item'], goal['item']
            overlap = op['owner'] == goal['owner'] and nearby(word, target)
            dependent = overlap or any(other != op and other['item'] == word for other in operations)
            dependencies.append(dict(declaration=op, possible_objective_alias=overlap,
                                     affects_supported_plan=dependent, objective=goal))
        proof = dict(reason='unresolved_objective_dependency', unresolved=unknown, dependencies=dependencies)
        if any(row['affects_supported_plan'] for row in dependencies):
            return None, proof
        supported = [op for op in operations if op not in unknown]
        trial = self.try_native(supported, deepcopy(list(state)), statement)
        frontier = self.explore([trial])
        proof['frontier'] = frontier
        if trial.get('native', {}).get('status') != 'EXECUTED':
            return None, proof
        proof['full_projection'] = projection(result)
        proof['supported_projection'] = projection(trial)
        if proof['full_projection'] != proof['supported_projection']:
            return None, proof
        proof.update(reason='native_objective_projection_verified', mode='partial',
                     committed=[op for op in supported if op['op'] not in QUESTIONS], objective=goal)
        return (dict(result, operations=supported, plan=trial['plan'], native=trial['native']),
                trial['revised']), proof

    def interpret(self, text, store, state=(), statement=False, *, independent=None, collector=None):
        if self.variant == 'R2':
            return super().interpret(text, store, state, statement, independent=independent, collector=collector)
        original, revised = Access.interpret(self, text, store, state, statement,
                                             independent=independent, collector=collector)
        if self.variant == 'R1' or collector is not None or independent is not None:
            return original, revised
        trace = dict(original_text=text, original_status=original['status'], prior_objective=self.prior,
                     attempts=[], selected=None)
        original_ops = original.get('operations', [])
        literal_goals = [op for op in original_ops if op['op'] in QUESTIONS]
        literal_transaction = original['status'] == 'EXECUTED' and any(
            op['op'] == 'init' and 'item' not in self.residual_lexicon.get(op['item'], ())
            and op['owner'] == goal['owner'] and op['item'] != goal['item'] and nearby(op['item'], goal['item'])
            for op in original_ops for goal in literal_goals)
        if literal_transaction:
            literal_hypothesis = dict(raw=text, text=text, edits=[], surface=[], context=None)
            authority, proof = self.adjudicate(literal_hypothesis, original, revised, store, state,
                                               list(witnessed(original)), statement)
            if proof.get('unresolved'):
                trial = dict(literal_hypothesis, native=original['native'], verification=proof['reason'],
                             transaction=proof, operations=original_ops)
                trace['attempts'].append(trial)
                if authority:
                    accepted, world = authority
                    trace.update(selected=trial, decision='verified', commitment=proof['committed'])
                    return dict(accepted, lexical=trace), world
                trace['decision'] = 'unresolved_objective_dependency'
                return dict(status='UNRESOLVED', lexical=trace, operations=[],
                            reason='Which inventory did you mean by the unresolved item in this question?'), state
        if original['status'] in ('EXECUTED', 'EXECUTED_RELATION'):
            return dict(original, lexical=trace), revised
        literal = list(witnessed(original))
        surface, mapping = project(text, store)
        evidence = {}
        if mapping:
            evidence[surface] = Access.interpret(self, surface, store, deepcopy(list(state)), statement)
            literal.extend(witnessed(evidence[surface][0]))
        lexical, receipt = self.lexical.propose(text, store, state, self.prior, literal,
            {tuple(edit['span']) for edit in mapping if edit['kind'] == 'first_person_agreement'})
        trace.update(receipt)
        verified = {}
        for hint in [dict(text=text, edits=[]), *lexical]:
            completion = previous_completion(hint['text'], self.prior)
            inputs = [(hint['text'], None)]
            if completion:
                inputs.append((completion['text'], completion))
            for candidate, context in inputs:
                projected, surface_edits = project(candidate, store)
                if projected == text and not hint['edits'] and not context:
                    continue
                hypothesis = dict(hint, raw=text, text=projected, context=context, surface=surface_edits)
                if projected not in evidence:
                    evidence[projected] = Access.interpret(self, projected, store, deepcopy(list(state)), statement)
                result, after = evidence[projected]
                authority, proof = self.adjudicate(hypothesis, result, after, store, state, literal, statement)
                trial = dict(hypothesis, operations=result.get('operations', []), status=result['status'],
                             native=result.get('native'), verification=proof['reason'], transaction=proof)
                trace['attempts'].append(trial)
                if authority:
                    accepted, world = authority
                    signature = encode([accepted['operations'], accepted['native']['answer'], world,
                                        proof.get('unresolved', [])])
                    verified.setdefault(signature, (trial, accepted, world))
        # No additional verified reading means the original conditional semantics stand.
        if not verified:
            return dict(original, lexical=trace), revised
        literal_options = [op for op in original.get('attempts', []) if op.get('operations')
                           and all(x['op'] in QUESTIONS for x in op['operations'])
                           and type((op.get('native') or {}).get('answer')) is int]
        choices = list(verified.values())
        native_keys = {(encode(accepted['operations']), accepted['native']['answer']) for _, accepted, _ in choices}
        competing = [option for option in literal_options
                     if (encode(option['operations']), option['native']['answer']) not in native_keys]
        if len(choices) == 1 and not competing and not trace['search_truncated']:
            trial, accepted, world = choices[0]
            trace.update(selected=trial, decision='verified', commitment=trial['transaction']['committed'])
            return dict(accepted, lexical=trace), world
        options = [accepted for _, accepted, _ in choices] + competing
        if (2 <= len(options) <= 4 and not trace['search_truncated']
                and all(all(x['op'] in QUESTIONS for x in option['operations']) for option in options)):
            different = len({option['native']['answer'] for option in options}) > 1
            trace['decision'] = 'different_answers' if different else 'equal_answers_distinct_scope'
            return dict(status='UNRESOLVED', type='competing' if different else 'conditional',
                        operations=[], attempts=options, lexical=trace), state
        trace['decision'] = 'unresolved_transaction'
        return dict(original, lexical=trace, reason='Which wording or inventory did you intend?'), state


class Dialogue(PreviousDialogue):
    def checkpoint(self, event):
        result = event.get('interpretation', {})
        selected = result.get('lexical', {}).get('selected')
        if selected:
            if selected['edits']:
                edits = ', '.join(f"{e['raw']!r} as {e['replacement']!r}" for e in selected['edits'])
                event['response'] += f' I read {edits}.'
            if selected.get('context'):
                turn = selected['context']['source_turn']
                event['response'] += f' I used the verified question from turn {turn}.'
            unresolved = selected['transaction'].get('unresolved')
            if unresolved:
                phrases = ', '.join(repr(op['item']) for op in unresolved)
                event['response'] += f' The requested count is verified. What did you mean by {phrases}? I left that inventory unresolved.'
                identity = f'unresolved-inventory:{self.turn}'
                self.journal.append(self.memory.Record(identity, 1, self.store.engine.scope_key(self.scope, identity),
                    (('unresolved', encode(dict(operations=unresolved, original=event['input'],
                                                proof=selected['transaction'], turn=self.turn))),),
                    (('scope', self.scope),)))
        goals = [op for op in result.get('operations', []) if op['op'] in QUESTIONS]
        if event['type'] == 'verified' and len(goals) == 1:
            if goals[0]['owner'] == 'i':
                if event['response'].startswith('I has '):
                    event['response'] = 'You have ' + event['response'][6:]
                elif event['response'].startswith('I started with '):
                    event['response'] = 'You started with ' + event['response'][15:]
            surface = selected['text'] if selected else event['input']
            # Use the verified goal's own clause. Punctuation offsets remain local to the source turn.
            matches = list(re.finditer(r'[^.?!;]+\?', surface))
            if len(matches) == 1:
                question = matches[0]
                key = self.store.engine.scope_key(self.scope, 'lexical-objective')
                previous = self.journal.latest.get('lexical-objective')
                revision = previous.revision + 1 if previous else 1
                objective = dict(text=question.group().strip(), goal=goals[0], turn=self.turn, scope=self.scope,
                                 source_surface=surface, source_span=list(question.span()),
                                 original_text=event['input'], plan=result['plan'],
                                 world_fingerprint=digest(event['verified_world']))
                self.journal.append(self.memory.Record('lexical-objective', revision, key,
                    (('objective', encode(objective)),), (('scope', self.scope),)))
        Conversation.checkpoint(self, event)

