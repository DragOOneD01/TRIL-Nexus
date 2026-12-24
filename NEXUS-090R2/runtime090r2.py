"""Advisory lexical and dialogue evidence over NEXUS-090R1."""

import json

from access090r1 import Runtime as Parent
from dialogue087 import Conversation
from grammar085 import encode
from lexical090r2 import LexicalEvidence, ROLES, WORD, scoped
from quant086 import QUESTIONS


def previous_completion(text, prior):
    """Borrow only the omitted suffix of a single verified question."""
    if not prior:
        return None
    before = prior['text'].strip()
    query = text.strip()
    if not query.endswith('?') or not before.endswith('?'):
        return None
    stem = query[:-1].rstrip()
    if any(mark in stem or mark in before[:-1] for mark in '.!?;:'):
        return None
    old = list(WORD.finditer(before[:-1]))
    new = list(WORD.finditer(stem))
    if len(new) < 3 or len(new) >= len(old):
        return None
    end = old[len(new) - 1].end()
    if before[:end].casefold() != stem.casefold():
        return None
    explicit = {match.group().casefold() for match in new}
    goal = prior['goal']
    if goal['item'] not in explicit or (goal.get('attribute') and goal['attribute'] not in explicit):
        return None
    suffix = before[end:-1]
    return dict(text=text[:text.rfind('?')].rstrip() + suffix + text[text.rfind('?'):],
                source_turn=prior['turn'], source_span=[end, len(before) - 1],
                inherited=suffix, scope=prior['scope'], goal=goal)


def authority(hypothesis, result, state):
    ops = result.get('operations', [])
    receipt = result.get('residual', {})
    if (result['status'] != 'EXECUTED' or len(ops) != 1 or ops[0]['op'] not in QUESTIONS or
            type(result.get('native', {}).get('answer')) is not int or
            receipt.get('outcome') not in ('preserved', 'verified')):
        return False, 'native_read_only_verification_required'
    goal = ops[0]
    evidence, _ = scoped(state)
    if not any(row['owner'] == goal['owner'] and
               (not goal.get('attribute') or row['attribute'] == goal['attribute'])
               for row in evidence.get(goal['item'], ())):
        return False, 'missing_verified_inventory'
    context = hypothesis.get('context')
    if context and goal != context['goal']:
        return False, 'previous_objective_mismatch'
    for edit in hypothesis['edits']:
        word = edit['replacement']
        if word in {str(goal.get(role, '')).casefold() for role in (*ROLES, 'quantity')}:
            return False, 'protected_binding'
        if word in (goal['item'], goal.get('attribute')):
            if not any(row['owner'] == goal['owner'] and row['item'] == goal['item'] and
                       (not goal.get('attribute') or goal['attribute'] == row['attribute'])
                       for row in edit['scoped']):
                return False, 'missing_scoped_lexical_evidence'
        elif not (edit['anchor'] and edit['prior_occurrence'] and edit['kind'] != 'internal_digit'):
            return False, 'unverified_lexical_anchor'
    return True, 'native_verified_with_independent_session_evidence'


class Runtime(Parent):
    lexical_enabled = True
    prior = None

    def interpret(self, text, store, state=(), statement=False, *, independent=None, collector=None):
        original, revised = super().interpret(text, store, state, statement,
                                              independent=independent, collector=collector)
        if not self.lexical_enabled or collector is not None or independent is not None:
            return original, revised
        trace = dict(original_text=text, original_status=original['status'],
                     prior_objective=self.prior, attempts=[], selected=None)
        if original['status'] in ('EXECUTED', 'EXECUTED_RELATION'):
            return dict(original, lexical=trace), revised
        hypotheses, lexical = self.lexical.propose(text, store, state, self.prior)
        trace.update(lexical)
        pending = []
        for hypothesis in [dict(text=text, edits=[]), *hypotheses]:
            if hypothesis['edits']:
                pending.append(hypothesis)
            continuation = previous_completion(hypothesis['text'], self.prior)
            if continuation:
                pending.append(dict(hypothesis, text=continuation['text'], context=continuation))
        readings = {}
        for hypothesis in pending:
            result, after = super().interpret(hypothesis['text'], store, state, statement)
            verified, reason = authority(hypothesis, result, state)
            trial = dict(hypothesis, status=result['status'], operations=result.get('operations', []),
                         native=result.get('native'), verification=reason,
                         recovery=result.get('residual', {}).get('selection'))
            trace['attempts'].append(trial)
            if verified and list(after) == list(state):
                readings.setdefault(encode((result['operations'], result['native']['answer'])), []).append(
                    (trial, result))
        # A viable literal reading with unresolved scope remains in the comparison.
        original_options = [option for option in original.get('attempts', [])
                            if option.get('operations') and option.get('native', {}).get('answer') is not None
                            and all(op['op'] in QUESTIONS for op in option['operations'])]
        for option in original_options:
            key = encode((option['operations'], option['native']['answer']))
            readings.setdefault(key, []).append((None, option))
        if len(readings) > 1:
            trace['decision'] = 'competing_bindings'
            options = [group[0][1] for group in readings.values()]
            if len(options) <= 4 and not trace['search_truncated']:
                return dict(original, status='UNRESOLVED', type='competing', operations=[],
                            attempts=options, lexical=trace), state
        if not trace['search_truncated'] and len(readings) == 1:
            only = next(iter(readings.values()))
            if len({tuple((tuple(e['span']), e['replacement']) for e in trial['edits'])
                    for trial, _ in only if trial is not None}) == 1:
                trial, accepted = next((t, r) for t, r in only if t is not None)
                trace['selected'] = trial
                trace['decision'] = 'verified'
                return dict(accepted, lexical=trace), state
        if pending:
            trace.setdefault('decision', 'unresolved')
            spans = sorted({(edit['span'][0], edit['raw']) for row in hypotheses for edit in row['edits']})
            if spans and original.get('type') not in ('competing', 'conditional', 'temporal_options',
                                                      'conditional_mutation'):
                quoted = ', '.join(repr(word) for _, word in spans[:4])
                reasons = {trial['verification'] for trial in trace['attempts']}
                if 'missing_verified_inventory' in reasons or original.get('operations'):
                    trace['uncertainty'] = 'lexical_or_missing_world_evidence'
                else:
                    trace['uncertainty'] = 'lexical'
                    return dict(original, lexical=trace,
                                reason=f'What did you mean by {quoted} in this question?',
                                issues=[dict(kind='unknown_linguistic_expression'),
                                        *original.get('issues', [])]), state
            if not spans and any(trial.get('context') for trial in trace['attempts']):
                trace['uncertainty'] = 'missing_or_conflicting_session_context'
        return dict(original, lexical=trace), state


class Dialogue(Conversation):
    """Retain the last verified objective in the original 010 session journal."""

    def speak(self, text):
        saved = self.journal.latest.get('lexical-objective')
        self.runtime.prior = None
        if saved:
            key = self.store.engine.scope_key(self.scope, 'lexical-objective')
            if saved.key != key or saved.graph != (('scope', self.scope),):
                raise ValueError('Previous objective scope mismatch')
            self.runtime.prior = json.loads(dict(saved.typed)['objective'])
        try:
            return super().speak(text)
        finally:
            self.runtime.prior = None

    def checkpoint(self, event):
        result = event.get('interpretation', {})
        selected = result.get('lexical', {}).get('selected')
        if selected:
            if selected['edits']:
                labels = ', '.join(f"{e['raw']!r} as {e['replacement']!r}" for e in selected['edits'])
                event['response'] += f' I read {labels}.'
            if selected.get('context'):
                turn = selected['context']['source_turn']
                event['response'] += f' I used the verified question from turn {turn}.'
        operations = result.get('operations', [])
        if event['type'] == 'verified' and len(operations) == 1 and operations[0]['op'] in QUESTIONS:
            text = (selected['text'] if selected else event['input']).strip()
            if text.endswith('?') and not any(mark in text[:-1] for mark in '.!?;:'):
                objective = dict(text=text, goal=operations[0], turn=self.turn, scope=self.scope)
                key = self.store.engine.scope_key(self.scope, 'lexical-objective')
                previous = self.journal.latest.get('lexical-objective')
                revision = previous.revision + 1 if previous else 1
                self.journal.append(self.memory.Record('lexical-objective', revision, key,
                    (('objective', encode(objective)),), (('scope', self.scope),)))
        super().checkpoint(event)
