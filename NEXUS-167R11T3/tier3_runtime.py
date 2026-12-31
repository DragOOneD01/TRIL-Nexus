"""NEXUS-167R11T3 Tier-3 semantic-lexicon journal + exam runtime wrapper.

Expands the R11 Tier-2 semantic lexicon from 500 to 1000 grounded concepts
over an expanded licensed train word-type vocabulary (1200 learned word
concepts: legacy Tier-2 600 preserved + 600 new real train word types).
Legacy Tier-2 500 mappings preserved exactly; 500 new concepts receive new
opaque typed atoms (extensions + new types process/attribute/modifier/frame)
via public curriculum. No external dictionaries/network; conflict fail-
closed, retraction/restore, cold reload; no plaintext words; no training/
gold access.
"""

import json
from pathlib import Path


JOURNAL_VERSION = 'NEXUS-167R11T3'


class Tier3SemanticLexicon:
    def __init__(self):
        self.entries = {}
        self.conflicts = []
        self.retractions = []
        self.acquisition_events = 0

    def acquire(self, concept, atom, atom_type, evidence=None):
        if isinstance(concept, bool) or not isinstance(concept, int) \
                or concept < 0:
            return dict(status='invalid_concept')
        if not isinstance(atom, str) or not atom:
            return dict(status='invalid_atom')
        if not isinstance(atom_type, str) or not atom_type:
            return dict(status='invalid_type')
        record = dict(atom=atom, type=atom_type,
                      evidence=str(evidence or ''))
        concept = int(concept)
        self.acquisition_events += 1
        existing = self.entries.get(concept)
        if existing is not None:
            if existing['atom'] != record['atom'] \
                    or existing['type'] != record['type']:
                self.conflicts.append(dict(
                    concept=concept, existing=dict(existing),
                    proposed=dict(record)))
                return dict(status='conflict',
                            existing_target=dict(existing),
                            proposed_target=dict(record))
            return dict(status='consistent',
                        target=dict(existing))
        self.entries[concept] = record
        return dict(status='bound', target=dict(record))

    def resolve(self, concept):
        if isinstance(concept, bool) or not isinstance(concept, int):
            return dict(status='no_commitment', reason='invalid_concept')
        entry = self.entries.get(int(concept))
        if entry is None:
            return dict(status='no_commitment', reason='lexicon_absent')
        return dict(status='ok', atom=entry['atom'],
                    type=entry['type'], evidence=entry['evidence'])

    def retract(self, concept):
        if isinstance(concept, bool) or not isinstance(concept, int):
            return dict(status='no_commitment', reason='invalid_concept')
        concept = int(concept)
        if concept not in self.entries:
            return dict(status='no_commitment', reason='lexicon_absent')
        removed = self.entries.pop(concept)
        self.retractions.append(dict(
            concept=concept, removed=dict(removed)))
        return dict(status='retracted', removed=dict(removed))

    def journal(self):
        entries = [
            dict(concept=int(concept), **dict(record))
            for concept, record in sorted(self.entries.items())]
        return dict(
            version=JOURNAL_VERSION,
            entries=entries,
            entry_count=len(entries),
            acquisition_events=int(self.acquisition_events),
            conflicts=list(self.conflicts),
            retractions=list(self.retractions))

    def save(self, path):
        path = Path(path)
        with path.open('x', encoding='utf-8', newline='\n') as stream:
            json.dump(self.journal(), stream, indent=2, ensure_ascii=True,
                      sort_keys=True)
            stream.write('\n')

    @classmethod
    def load(cls, path):
        payload = json.loads(Path(path).read_text(encoding='utf-8'))
        if payload.get('version') != JOURNAL_VERSION:
            raise ValueError('Tier-3 lexicon journal version mismatch')
        lexicon = cls()
        lexicon.acquisition_events = int(
            payload.get('acquisition_events') or 0)
        lexicon.conflicts = list(payload.get('conflicts') or [])
        lexicon.retractions = list(payload.get('retractions') or [])
        for item in payload.get('entries') or []:
            concept = int(item['concept'])
            record = dict(atom=str(item['atom']),
                          type=str(item['type']),
                          evidence=str(item.get('evidence') or ''))
            if concept in lexicon.entries \
                    and lexicon.entries[concept] != record:
                raise ValueError(
                    'conflicting duplicate in Tier-3 lexicon journal')
            lexicon.entries[concept] = record
        return lexicon


class Tier3ExamRuntime:
    def __init__(self, semantic_runtime):
        self.semantic_runtime = semantic_runtime
        self.structure_runtime = semantic_runtime.structure_runtime

    def predict(self, public):
        predictions = {}
        predictions['T3_structure_control'] = {
            item['id']: self.structure_runtime.compose(item['structure'])
            for item in public.get('T3_structure_control', [])}
        predictions['T3_recall'] = {
            item['id']: self.semantic_runtime.resolve_word_semantics(
                item['word'])
            for item in public.get('T3_recall', [])}
        predictions['T3_unseen'] = {
            item['id']: self.semantic_runtime.resolve_word_semantics(
                item['word'])
            for item in public.get('T3_unseen', [])}
        for block in ('T3_composition', 'T3_bindings'):
            predictions[block] = {
                item['id']: self.semantic_runtime.compose_semantic(
                    item['structure'])
                for item in public.get(block, [])}
        predictions['T3_claims'] = {
            item['id']: self.semantic_runtime.verify_claim(
                item['structure'], item['claim'])
            for item in public.get('T3_claims', [])}
        reasoning = {}
        for item in public.get('T3_reasoning', []):
            if item.get('kind') == 'reconstruct':
                reasoning[item['id']] = (
                    self.semantic_runtime.reconstruct_semantic(
                        item['partial'], item['candidates'],
                        item['requirement']))
            else:
                reasoning[item['id']] = (
                    self.semantic_runtime.repair_semantic(
                        item['observed'], item['candidates'],
                        item['requirement']))
        predictions['T3_reasoning'] = reasoning
        return predictions


def selfcheck():
    lexicon = Tier3SemanticLexicon()
    bound = lexicon.acquire(0, 'ent0', 'entity', 'obs-0')
    consistent = lexicon.acquire(0, 'ent0', 'entity', 'obs-0')
    conflict = lexicon.acquire(0, 'obj0', 'object', 'obs-x')
    resolved = lexicon.resolve(0)
    retracted = lexicon.retract(0)
    after_retract = lexicon.resolve(0)
    restored = lexicon.acquire(0, 'ent0', 'entity', 'obs-0')

    class FakeStructureRuntime:
        def compose(self, node):
            return dict(status='ok', structure=['phrase', [0]])

    class FakeSemanticRuntime:
        structure_runtime = FakeStructureRuntime()

        def resolve_word_semantics(self, word):
            return dict(status='no_commitment')

        def compose_semantic(self, structure):
            return dict(status='ok', semantic=['phrase', [['ent0',
                                                            'entity']]])

        def verify_claim(self, structure, claim):
            return dict(status='ok', verified=True)

        def reconstruct_semantic(self, partial, candidates, requirement):
            return dict(status='ok',
                        semantic=['phrase', [['ent0', 'entity']]])

        def repair_semantic(self, observed, candidates, requirement):
            return dict(status='ok', verification='repaired',
                        semantic=['phrase', [['ent0', 'entity']]])

    runtime = Tier3ExamRuntime(FakeSemanticRuntime())
    node = {'kind': 'phrase', 'ref_id': 't3p0', 'tokens': ['wax']}
    requirement = dict(kind='word_type', leaf_ref='t3p0',
                       word_index=1, atom='ent0', type='entity')
    predictions = runtime.predict(dict(
        T3_structure_control=[dict(id='s', structure=node)],
        T3_recall=[dict(id='r', word='wax')],
        T3_unseen=[dict(id='u', word='nope')],
        T3_composition=[dict(id='c', structure=node)],
        T3_bindings=[dict(id='b', structure=node)],
        T3_claims=[dict(id='cl', structure=node, claim=requirement)],
        T3_reasoning=[
            dict(id='rr', kind='reconstruct', partial=node,
                 candidates=[node], requirement=requirement),
            dict(id='rp', kind='repair', observed=node,
                 candidates=[node], requirement=requirement)]))
    checks = dict(
        lexicon_bound=bool(bound.get('status') == 'bound'),
        lexicon_consistent=bool(consistent.get('status') == 'consistent'),
        lexicon_conflict_fail_closed=bool(
            conflict.get('status') == 'conflict'
            and resolved.get('status') == 'ok'
            and resolved.get('atom') == 'ent0'),
        lexicon_retract_restore=bool(
            retracted.get('status') == 'retracted'
            and after_retract.get('status') == 'no_commitment'
            and restored.get('status') == 'bound'
            and lexicon.resolve(0).get('atom') == 'ent0'),
        t3_structure=bool(
            predictions['T3_structure_control']['s']['status'] == 'ok'),
        t3_recall=bool(
            predictions['T3_recall']['r']['status'] == 'no_commitment'),
        t3_unseen=bool(
            predictions['T3_unseen']['u']['status'] == 'no_commitment'),
        t3_compose=bool(
            predictions['T3_composition']['c']['status'] == 'ok'
            and predictions['T3_bindings']['b']['status'] == 'ok'),
        t3_claim=bool(
            predictions['T3_claims']['cl'].get('verified') is True),
        t3_reasoning=bool(
            predictions['T3_reasoning']['rr']['status'] == 'ok'
            and predictions['T3_reasoning']['rp'].get(
                'verification') == 'repaired'),
        journal_no_plaintext_words=bool(
            'ent0' in str(lexicon.journal())
            and 'word' not in str(lexicon.journal()).lower()),
    )
    return dict(checks=checks, all_ok=all(checks.values()))
