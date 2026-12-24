"""Open referents over the verified NEXUS-090 inventory route."""

from copy import deepcopy

from access090r1 import Runtime as Access
from evidence090r4 import DEFINITION, replay, source_map, supports
from grammar085 import encode
from lexical090r3 import ROLES, WORD, scoped
from quant086 import QUESTIONS
from runtime090r2 import previous_completion
from runtime090r3 import Runtime as Parent
from surface090r3 import project


class Runtime(Parent):
    variant = 'R4'
    memory_context = None

    def compose_candidates(self, records, store, state, initial, review):
        if self.variant == 'R4':
            self.observed_records = records
        return super().compose_candidates(records, store, state, initial, review)

    def read_occurrences(self, text, store, state, statement, origins):
        self.observed_records = []
        result, after = Access.interpret(self, text, store, deepcopy(list(state)), statement)
        return result, after, replay(self, text, self.observed_records, store, state, origins)

    def adjudicate_r4(self, hint, result, after, state, unchanged, structural):
        operations = result.get('operations', [])
        goals = [op for op in operations if op['op'] in QUESTIONS]
        native = result.get('native', {})
        residual = result.get('residual', {})
        if (result['status'] != 'EXECUTED' or not operations or len(goals) > 1
                or type(native.get('answer')) is not int or residual.get('outcome') not in ('preserved', 'verified')):
            return dict(reason='verified_complete_native_candidate_required')
        mutations = [op for op in operations if op['op'] not in QUESTIONS]
        if list(after) != [*state, *mutations]:
            return dict(reason='candidate_world_delta_mismatch')
        goal = goals[0] if goals else None
        if hint.get('context') and goal != hint['context']['goal']:
            return dict(reason='previous_objective_mismatch')
        scope, _ = scoped(state)
        facts = []
        for op in mutations:
            if op['op'] != 'init' or op['item'] in scope or 'item' in self.residual_lexicon.get(op['item'], ()):
                continue
            frames = [w for w in structural if w['operation'] == op
                      and {'item', 'owner', 'quantity'} <= w['bindings'].keys()
                      and w['bindings']['item']['raw_span']]
            if not frames:
                return dict(reason='novel_referent_requires_structural_witness', declaration=op)
            facts.append(dict(identity=op['item'], owner=op['owner'], fact=op, binding=frames[0],
                              referential_status='literal_session_identity', meaning='unverified',
                              provenance='user_assertion', independent_world_verification=False))
        proof = []
        for edit in hint['edits']:
            target = edit['replacement']
            if (target in {str(op.get(role, '')).casefold() for op in operations for role in (*ROLES, 'quantity')}
                    or any(w['bindings'].get(role, {}).get('raw_span') == edit['span']
                           for w in unchanged for role in ROLES)):
                return dict(reason='protected_binding', occurrence=edit)
            matches = [(op, role) for op in operations for role in ('item', 'attribute') if op.get(role) == target]
            for op, role in matches:
                scoped_evidence = [row for row in scope.get(target, ()) if row['owner'] == op['owner']
                                   and row['item'] == op['item'] and row['role'] == role
                                   and (not op.get('attribute') or row['attribute'] == op['attribute'])]
                if role == 'item' and 'item' not in self.residual_lexicon.get(target, ()):
                    return dict(reason='opaque_identity_requires_literal_reference', occurrence=edit,
                                conditional=bool(scoped_evidence and not mutations))
                witnesses = [w for w in unchanged if supports(w, op, role, edit['span'], hint['raw'])]
                if not (scoped_evidence or witnesses):
                    return dict(reason='missing_independent_occurrence_evidence', occurrence=edit,
                                rejected_binding=op)
                proof.append(dict(occurrence=edit, role=role, owner=op['owner'],
                                  session=scoped_evidence, unchanged_witnesses=witnesses))
            if not matches:
                if not (edit['anchor'] and edit['prior_occurrence'] and edit['kind'] != 'internal_digit'):
                    return dict(reason='unverified_lexical_anchor', occurrence=edit)
                proof.append(dict(occurrence=edit, role='frame_anchor', evidence='verified_prior_question'))
        return dict(reason='native_transaction_verified', mode='complete', committed=mutations,
                    objective=goal, new_referents=facts, occurrence_evidence=proof)

    def preserve_premises(self, hypothesis, reading, witnesses, state, statement):
        segments = reading.get('residual', {}).get('proposals', [])
        if (not statement or reading.get('residual', {}).get('polarity')
                or not witnesses or len(segments) != len(witnesses)):
            return None
        operations = [w['operation'] for w in witnesses]
        goals = [op for op in operations if op['op'] in QUESTIONS]
        facts = [op for op in operations if op['op'] == 'init']
        if len(goals) != 1 or not facts or len(facts) + 1 != len(operations):
            return None
        goal = goals[0]
        if any(f['owner'] == goal['owner'] and f['item'] == goal['item'] for f in facts):
            return None
        checked = self.try_native(operations, deepcopy(list(state)), statement)
        if checked.get('issue', {}).get('kind') != 'missing_world_knowledge':
            return None
        trial = self.try_native(facts, deepcopy(list(state)), statement)
        frontier = self.explore([trial])
        if trial.get('native', {}).get('status') != 'EXECUTED':
            return None
        result = dict(status='EXECUTED', operations=facts, native=trial['native'], plan=trial['plan'],
                      residual=dict(outcome='verified'), pending_goal=goal)
        proof = self.adjudicate_r4(hypothesis, result, trial['revised'], state, witnesses, witnesses)
        if not proof.get('mode'):
            return None
        proof.update(frontier=frontier, pending_goal=goal, mode='verified_premises_only')
        return result, trial['revised'], dict(hypothesis, transaction=proof, native=trial['native'])

    def acquire_turn(self, text, store, state, statement):
        origins = list(range(len(text)))
        original, revised, literal = self.read_occurrences(text, store, state, statement, origins)
        trace = dict(original_text=text, original_status=original['status'], prior_objective=self.prior,
                     occurrence_witnesses=list(literal), attempts=[], selected=None)
        identity = dict(raw=text, text=text, edits=[], surface=[], context=None)
        if original['status'] == 'EXECUTED_RELATION':
            return dict(original, lexical=trace), revised
        if original['status'] == 'EXECUTED':
            new = [op for op in original['operations'] if op['op'] == 'init'
                   and not any(existing['item'] == op['item'] for existing in state)
                   and 'item' not in self.residual_lexicon.get(op['item'], ())]
            if not new:
                return dict(original, lexical=trace), revised
            proof = self.adjudicate_r4(identity, original, revised, state, literal, literal)
            if proof.get('mode'):
                trace.update(selected=dict(identity, native=original['native'], transaction=proof),
                             commitment=proof['committed'])
                return dict(original, lexical=trace), revised
            return dict(status='UNRESOLVED', operations=[], lexical=trace, reason=proof['reason']), state
        normalized, mapping = project(text, store)
        original_witnesses = list(literal)
        candidates = {}
        if mapping:
            candidates[normalized] = self.read_occurrences(normalized, store, state, statement,
                                                           source_map(text, mapping))
            literal.extend(candidates[normalized][2])
            trace['occurrence_witnesses'] = literal
        lexical, receipt = self.lexical.propose(text, store, state, self.prior, [w['operation'] for w in literal],
            {tuple(edit['span']) for edit in mapping if edit['kind'] == 'first_person_agreement'})
        trace.update(receipt)
        verified = {}
        opaque_options = {}
        for hint in [dict(text=text, edits=[]), *lexical]:
            completion = previous_completion(hint['text'], self.prior)
            inputs = [(hint['text'], None)]
            if completion:
                inputs.append((completion['text'], completion))
            for surface, context in inputs:
                projected, surface_edits = project(surface, store)
                if projected == text and not hint['edits'] and not context:
                    continue
                if projected not in candidates:
                    offsets = source_map(text, hint['edits'])
                    if context:
                        prefix = hint['text'][:hint['text'].rfind('?')].rstrip()
                        offsets = [*offsets[:len(prefix)], *([None] * len(context['inherited'])),
                                   *offsets[hint['text'].rfind('?'):]]
                    transforms = source_map(surface, surface_edits)
                    candidates[projected] = self.read_occurrences(projected, store, state, statement,
                        [offsets[i] if i is not None else None for i in transforms])
                result, after, structural = candidates[projected]
                proposal = dict(hint, raw=text, text=projected, context=context, surface=surface_edits)
                proof = self.adjudicate_r4(proposal, result, after, state, literal, structural)
                trial = dict(proposal, operations=result.get('operations', []), status=result['status'],
                             native=result.get('native'), verification=proof['reason'], transaction=proof)
                trace['attempts'].append(trial)
                if proof.get('mode'):
                    key = encode([result['operations'], result['native']['answer'], after])
                    verified.setdefault(key, (trial, result, after))
                elif proof.get('conditional'):
                    key = (encode(result['operations']), result['native']['answer'])
                    opaque_options.setdefault(key, result)
        if not verified:
            candidate, witnesses = (original, original_witnesses) if not mapping else (
                candidates[normalized][0], candidates[normalized][2])
            premise = self.preserve_premises(dict(identity, text=normalized, surface=mapping), candidate,
                                             witnesses, state, statement)
            if premise:
                accepted, world, picked = premise
                trace.update(selected=picked, decision='verified_premises_only',
                             commitment=picked['transaction']['committed'])
                return dict(accepted, lexical=trace), world
            # Use an independently witnessed normalized objective for an appropriate clarification.
            if mapping and original.get('type') not in ('conditional', 'competing', 'temporal_options', 'conditional_mutation'):
                normalized_result = candidates[normalized][0]
                if normalized_result['status'] != 'EXECUTED' and any(w['operation']['op'] in QUESTIONS for w in literal):
                    original = normalized_result
            return dict(original, lexical=trace), state
        native_keys = {(encode(result['operations']), result['native']['answer']) for _, result, _ in verified.values()}
        competing = [op for op in original.get('attempts', []) if op.get('operations')
                     and all(x['op'] in QUESTIONS for x in op['operations'])
                     and type((op.get('native') or {}).get('answer')) is int
                     and (encode(op['operations']), op['native']['answer']) not in native_keys]
        competing.extend(result for key, result in opaque_options.items() if key not in native_keys
                         and not any(op['operations'] == result['operations'] and
                                     op['native']['answer'] == result['native']['answer'] for op in competing))
        choices = list(verified.values())
        if len(choices) == 1 and not competing and not trace['search_truncated']:
            trial, accepted, world = choices[0]
            trace.update(selected=trial, decision='verified', commitment=trial['transaction']['committed'])
            return dict(accepted, lexical=trace), world
        options = [accepted for _, accepted, _ in choices] + competing
        if (2 <= len(options) <= 4 and not trace['search_truncated']
                and all(all(x['op'] in QUESTIONS for x in option['operations']) for option in options)):
            different = len({option['native']['answer'] for option in options}) > 1
            return dict(status='UNRESOLVED', type='competing' if different else 'conditional',
                        operations=[], attempts=options, lexical=trace), state
        return dict(original, lexical=trace, reason='Which wording or inventory did you intend?'), state

    def interpret(self, text, store, state=(), statement=False, *, independent=None, collector=None):
        if self.variant != 'R4' or collector is not None or independent is not None:
            return super().interpret(text, store, state, statement, independent=independent, collector=collector)
        result, after = self.acquire_turn(text, store, state, statement)
        context = self.memory_context or {}
        result['acquisition'] = dict(retrieved=context.get('retrieved', []))
        definition = DEFINITION.fullmatch(text)
        if result['status'] != 'EXECUTED' and definition:
            term, description = definition.groups()
            term = term.casefold()
            records = [r for r in context.get('retrieved', []) if r['symbol'] == term and r.get('facts')]
            if records and description.strip().rstrip('.'):
                result['acquisition']['definition'] = dict(symbol=term, text=description.strip().rstrip('.'),
                    provenance='user_definition', independent_world_verification=False, establishes_equivalence=False)
                return result, state
        if result['status'] != 'EXECUTED':
            return result, after
        goals = [op for op in result['operations'] if op['op'] in QUESTIONS]
        if goals:
            goal = goals[0]
            conflicts = [claim for row in context.get('retrieved', []) if row['symbol'] == goal['item']
                         for claim in row['unresolved'] if claim.get('conflict')
                         and claim['operation']['owner'] == goal['owner']
                         and ('attribute' not in goal or goal['attribute'] == claim['operation'].get('attribute'))]
            if conflicts:
                result['acquisition']['conflicts'] = conflicts
                readonly = all(op['op'] in QUESTIONS for op in result['operations'])
                options = [dict(operations=result['operations'], native=result['native'], plan=result['plan'])] if readonly else []
                return dict(result, status='UNRESOLVED', type='conditional' if options else 'uncertain_inventory',
                            attempts=options, extension={},
                            reason='Which of the conflicting inventory assertions should I use?'), state
        elif list(after) != list(state) and not result.get('pending_goal'):
            for pending in context.get('pending', []):
                goal = pending['goal']
                if not goal:
                    continue
                if not any(op['owner'] == goal['owner'] and op['item'] == goal['item']
                           and ('attribute' not in goal or goal['attribute'] == op.get('attribute'))
                           for op in result['operations']):
                    continue
                checked, unchanged = Access.interpret(self, pending['text'], store, deepcopy(list(after)), statement)
                if checked['status'] == 'EXECUTED' and checked.get('operations') == [goal] and list(unchanged) == list(after):
                    result = dict(result, operations=[*result['operations'], goal], plan=checked['plan'],
                                  native=checked['native'])
                    result['acquisition']['resumed_objective'] = pending
                    result['acquisition']['resumed_frontier'] = checked.get('residual', {}).get('hrl_calls')
                break
        return result, after
