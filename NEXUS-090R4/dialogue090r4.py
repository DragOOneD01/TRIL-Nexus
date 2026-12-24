"""Scoped associative records for claims, glosses and pending inventory objectives."""

import json

from dialogue087 import Conversation, digest
from grammar085 import encode
from lexical090r3 import WORD
from quant086 import QUESTIONS
from runtime090r2 import previous_completion
from runtime090r3 import Dialogue as Parent
from surface090r3 import project


class Dialogue(Parent):
    def put(self, expression, value):
        key = self.store.engine.scope_key(self.scope, expression)
        old = self.journal.latest.get(expression)
        self.journal.append(self.memory.Record(expression, 1 if old is None else old.revision + 1,
            key, (('acquisition', encode(value)),), (('scope', self.scope), ('expression', expression))))

    def read(self, record, field='acquisition'):
        if (record.key != self.store.engine.scope_key(self.scope, record.id)
                or dict(record.graph).get('scope') != self.scope):
            raise ValueError('Scoped acquisition journal mismatch')
        return json.loads(dict(record.typed)[field])

    def retrieve(self, text):
        pool = [row for row in self.journal.active() if row.id.startswith('referent:')]
        exact = self.memory.Index(pool) if len(pool) > 1 else None
        terms = {match.group().casefold() for match in WORD.finditer(text)}
        found = []
        for symbol in sorted(terms):
            expression = 'referent:' + symbol
            key = self.store.engine.scope_key(self.scope, expression)
            row = exact.exact_get(key) if exact is not None else (pool[0] if pool and pool[0].key == key else None)
            if row:
                record = self.read(row)
                if row.id != expression or record['symbol'] != symbol:
                    raise ValueError('Associative retrieval changed a referent identity')
                if any(claim['operation'] not in self.world for claim in record['facts']):
                    raise ValueError('Acquired facts differ from the sealed dialogue state')
                found.append(dict(record, record_id=row.id, revision=row.revision, match='literal_scoped_identity'))
        return found

    def pending_objectives(self):
        candidates = [self.read(row) for row in self.journal.active() if row.id.startswith('objective:')]
        return sorted((row for row in candidates if not row.get('resolved')),
                      key=lambda x: -x['turn'])[:16]

    def speak(self, text):
        pending = self.pending_objectives()
        prior = self.journal.latest.get('lexical-objective')
        prior = self.read(prior, 'objective') if prior else None
        # A pending match outranks the last success. If the previous success would
        # supply the same omitted scope, keep the newer pending objective in play.
        spoken = {m.group().casefold() for m in WORD.finditer(text)}
        compatible = next((p for p in pending if p['goal'] and (
            previous_completion(text, p) or p['goal']['item'] in spoken)), None)
        self.runtime.prior = compatible or prior
        self.runtime.memory_context = dict(retrieved=self.retrieve(text), pending=pending)
        self.before = list(self.world)
        try:
            return Conversation.speak(self, text)
        finally:
            self.before = None
            self.runtime.prior = None
            self.runtime.memory_context = None

    def referent(self, symbol):
        previous = self.journal.latest.get('referent:' + symbol)
        if previous:
            return self.read(previous)
        return dict(symbol=symbol, lexical_meaning='unverified', facts=[], definitions=[], unresolved=[])

    def checkpoint(self, event):
        result = event.get('interpretation', {})
        acquisition = result.get('acquisition', {})
        evidence = result.get('lexical', {})
        selected = evidence.get('selected') or {}
        proof = selected.get('transaction', {})
        event['acquisition'] = dict(acquisition, committed=[], withheld=[], objectives=[])
        note = event['acquisition']
        pending_changes = {}
        delta = event['verified_world'][len(self.before):]
        for op in delta:
            symbol = op['item']
            referent = pending_changes.setdefault(symbol, self.referent(symbol))
            receipt = next((f for f in proof.get('new_referents', []) if f['fact'] == op), None)
            claim = dict(operation=op, provenance='user_assertion', independent_world_verification=False,
                         source=event['input'], turn=self.turn,
                         witness=receipt['binding'] if receipt else None)
            referent['facts'].append(claim)
            if op['op'] == 'amend':
                referent['unresolved'] = [c for c in referent['unresolved'] if not (
                    c['operation']['owner'] == op['owner'] and c['operation'].get('attribute') == op.get('attribute'))]
            note['committed'].append(dict(symbol=symbol, **claim))
        if result.get('status') != 'EXECUTED':
            found = set()
            for witness in evidence.get('occurrence_witnesses', []):
                op = witness['operation']
                if (op['op'] != 'init' or not witness['bindings'].get('item', {}).get('raw_span')
                        or encode(op) in found or op in self.world):
                    continue
                found.add(encode(op))
                symbol = op['item']
                record = pending_changes.setdefault(symbol, self.referent(symbol))
                conflict = any(f['op'] in ('init', 'amend') and f['owner'] == op['owner'] and f['item'] == symbol
                               and f.get('attribute') == op.get('attribute') and f['quantity'] != op['quantity']
                               for f in self.world)
                claim = dict(operation=op, source=event['input'], turn=self.turn, witness=witness,
                             provenance='uncommitted_user_assertion', conflict=conflict)
                record['unresolved'].append(claim)
                note['withheld'].append(claim)
        if acquisition.get('definition'):
            definition = dict(acquisition['definition'], turn=self.turn, source=event['input'])
            term = definition['symbol']
            record = pending_changes.setdefault(term, self.referent(term))
            record['definitions'].append(definition)
            descriptions = {entry['text'].casefold() for entry in record['definitions']}
            record['lexical_meaning'] = 'user_supplied' if len(descriptions) == 1 else 'conflicting_user_definitions'
            event.update(type='definition_recorded', response=f"I recorded your description of {term}.")
        for symbol, record in pending_changes.items():
            self.put('referent:' + symbol, record)
        accepted = event.get('resumption', result).get('operations', [])
        executed = event['type'] in ('verified', 'resumed', 'acquired')
        goals = {encode(op): op for op in accepted if op['op'] in QUESTIONS} if executed else {}
        if not executed:
            goals.update((encode(w['operation']), w['operation']) for w in evidence.get('occurrence_witnesses', [])
                         if w['operation']['op'] in QUESTIONS)
        if result.get('pending_goal'):
            pending_goal = result['pending_goal']
            goals[encode(pending_goal)] = pending_goal
            executed = False
            event['response'] += f" I still need the inventory for {pending_goal['item']} to answer the question."
        for key, goal in goals.items():
            expression = 'objective:' + key
            prior = self.journal.latest.get(expression)
            if executed and not prior:
                continue
            if executed:
                record = dict(self.read(prior), resolved=True, resolved_turn=self.turn)
            else:
                canonical, _ = project(event['input'], self.store)
                chunks = [s.strip() for s in canonical.split('?')[:-1] if s.strip()]
                if len(chunks) != 1 or len(goals) != 1:
                    continue
                question = chunks[0].rsplit('.', 1)[-1].strip() + '?'
                record = dict(goal=goal, text=question, turn=self.turn, scope=self.scope,
                              source=event['input'], world_fingerprint=digest(self.world), resolved=False)
            self.put(expression, record)
            note['objectives'].append(record)
        if not executed and '?' in event['input'] and not note['objectives']:
            expression = f"objective:unbound:{self.turn}"
            record = dict(goal=None, text=event['input'], turn=self.turn, scope=self.scope,
                          source=event['input'], world_fingerprint=digest(self.world), resolved=False,
                          alternatives=result.get('attempts', []))
            self.put(expression, record)
            note['objectives'].append(record)
        resumed = acquisition.get('resumed_objective')
        if resumed:
            event['response'] += f" I used the pending question from turn {resumed['turn']}."
            # The resumed question is its own source clause, even though this input was a statement.
            key = self.store.engine.scope_key(self.scope, 'lexical-objective')
            previous = self.journal.latest.get('lexical-objective')
            objective = dict(resumed, turn=self.turn, plan=result['plan'], world_fingerprint=digest(self.world))
            self.journal.append(self.memory.Record('lexical-objective', 1 if previous is None else previous.revision + 1,
                key, (('objective', encode(objective)),), (('scope', self.scope),)))
        super().checkpoint(event)
