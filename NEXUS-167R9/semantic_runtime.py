"""NEXUS-167R9 Stage-S bounded semantic layer over frozen Stage-C structures.

Separate semantic lexicon journal (concept -> typed semantic atom + public
provenance) with conflict fail-closed, consistency, retraction and cold
reload. Semantic composition maps frozen R8 structure trees (phrase leaves,
ordered groups, cross-phrase binds) to typed semantic trees using learned
associations; no spelling lookup, no external LLM, no grammar discovery
claim. Claims/requirements are verified against composed semantics with
explicit abstention; a structure-only baseline (lexicon=None) has no semantic
layer. Journals store concept IDs/atoms/types, never plaintext words.
"""

import json
from pathlib import Path


JOURNAL_VERSION = 'NEXUS-167R9'


def _canonical(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':'),
                      ensure_ascii=True)


class SemanticLexicon:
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
                    concept=concept,
                    existing=dict(existing),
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
            raise ValueError('semantic lexicon journal version mismatch')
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
                    'conflicting duplicate in semantic lexicon journal')
            lexicon.entries[concept] = record
        return lexicon


class SemanticRuntime:
    def __init__(self, structure_runtime, lexicon=None,
                 bind_semantics=True):
        self.structure_runtime = structure_runtime
        self.lexicon = lexicon
        self.bind_semantics = bool(bind_semantics)

    @property
    def enabled(self):
        return self.lexicon is not None

    def _word_memory(self):
        phrase_runtime = getattr(self.structure_runtime,
                                 'phrase_runtime', None)
        return getattr(phrase_runtime, 'word_memory', None)

    def resolve_word_semantics(self, word_form):
        if not self.enabled:
            return dict(status='no_commitment',
                        reason='no_semantic_layer')
        word_memory = self._word_memory()
        if word_memory is None:
            return dict(status='no_commitment',
                        reason='no_frozen_word_memory')
        prediction = word_memory.predict(str(word_form))
        if prediction.get('status') != 'ok':
            return dict(status='no_commitment',
                        reason='word_unresolved')
        concept = int(prediction['concept'])
        resolved = self.lexicon.resolve(concept)
        if resolved.get('status') != 'ok':
            return dict(status='no_commitment',
                        reason=resolved.get('reason', 'lexicon_absent'))
        return dict(status='ok', concept=concept,
                    atom=resolved['atom'], type=resolved['type'])

    def _semanticize_meta(self, meta):
        leaves = {}
        leaves_order = []
        binds = {}
        binds_order = []

        def walk(current):
            if current[0] == 'phrase':
                concepts = current[1]
                ref_id = current[2]
                pairs = []
                for concept in concepts:
                    resolved = self.lexicon.resolve(int(concept))
                    if resolved.get('status') != 'ok':
                        return None, 'unknown_word_semantics'
                    pairs.append([resolved['atom'], resolved['type']])
                if ref_id in leaves:
                    return None, 'duplicate_semantic_ref'
                leaves[ref_id] = pairs
                leaves_order.append(ref_id)
                return ['phrase', pairs], None
            if current[0] == 'group':
                out = []
                for child in current[1]:
                    rep, reason = walk(child)
                    if rep is None:
                        return None, reason
                    out.append(rep)
                return ['group', out], None
            if current[0] == 'bind':
                concept = int(current[1])
                bind_id = current[2]
                if not self.bind_semantics:
                    rep = ['bind', ['concept', concept]]
                    binds[bind_id] = None
                else:
                    resolved = self.lexicon.resolve(concept)
                    if resolved.get('status') != 'ok':
                        return None, 'unknown_word_semantics'
                    pair = [resolved['atom'], resolved['type']]
                    binds[bind_id] = pair
                    rep = ['bind', pair]
                binds_order.append(bind_id)
                return rep, None
            return None, 'unknown_meta_kind'

        rep, reason = walk(meta)
        if rep is None:
            return None, None, None, reason
        return rep, leaves, binds, None

    def compose_semantic(self, node):
        if not self.enabled:
            return dict(status='no_commitment',
                        reason='no_semantic_layer')
        meta, reason = self.structure_runtime._resolve_meta(node)
        if meta is None:
            return dict(status='no_commitment',
                        reason='structure_' + str(reason))
        rep, leaves, binds, semantic_reason = self._semanticize_meta(meta)
        if rep is None:
            return dict(status='no_commitment',
                        reason=semantic_reason)
        return dict(status='ok', semantic=rep)

    def _claim_result(self, claim, leaves, binds):
        if not isinstance(claim, dict):
            return dict(status='no_commitment', reason='invalid_claim')
        kind = claim.get('kind')
        if kind == 'word_type':
            leaf_ref = claim.get('leaf_ref')
            word_index = claim.get('word_index')
            if leaf_ref is None or str(leaf_ref) not in leaves:
                return dict(status='no_commitment',
                            reason='invalid_claim')
            pairs = leaves[str(leaf_ref)]
            if not isinstance(word_index, int) or word_index < 1 \
                    or word_index > len(pairs):
                return dict(status='no_commitment',
                            reason='invalid_claim')
            pair = pairs[word_index - 1]
            fields = [key for key in ('atom', 'type') if key in claim]
            if not fields:
                return dict(status='no_commitment',
                            reason='invalid_claim')
            atom, atom_type = pair[0], pair[1]
            verified = True
            if 'atom' in claim and claim['atom'] != atom:
                verified = False
            if 'type' in claim and claim['type'] != atom_type:
                verified = False
            return dict(status='ok', verified=bool(verified))
        if kind == 'bound':
            bind_id = claim.get('bind_id')
            if bind_id is None or str(bind_id) not in binds:
                return dict(status='no_commitment',
                            reason='invalid_claim')
            pair = binds[str(bind_id)]
            if pair is None:
                return dict(status='no_commitment',
                            reason='bind_semantics_disabled')
            fields = [key for key in ('atom', 'type') if key in claim]
            if not fields:
                return dict(status='no_commitment',
                            reason='invalid_claim')
            atom, atom_type = pair[0], pair[1]
            verified = True
            if 'atom' in claim and claim['atom'] != atom:
                verified = False
            if 'type' in claim and claim['type'] != atom_type:
                verified = False
            return dict(status='ok', verified=bool(verified))
        return dict(status='no_commitment', reason='invalid_claim')

    def verify_claim(self, structure_node, claim):
        if not self.enabled:
            return dict(status='no_commitment',
                        reason='no_semantic_layer')
        meta, reason = self.structure_runtime._resolve_meta(
            structure_node)
        if meta is None:
            return dict(status='no_commitment',
                        reason='structure_' + str(reason))
        rep, leaves, binds, semantic_reason = self._semanticize_meta(meta)
        if rep is None:
            return dict(status='no_commitment',
                        reason=semantic_reason)
        return self._claim_result(claim, leaves, binds)

    def _requirement_holds(self, requirement, leaves, binds):
        result = self._claim_result(requirement, leaves, binds)
        return bool(result.get('status') == 'ok'
                    and result.get('verified') is True)

    def reconstruct_semantic(self, partial_node, candidates, requirement):
        if not self.enabled:
            return dict(status='no_commitment',
                        reason='no_semantic_layer')
        resolved = []
        seen = set()
        for candidate in candidates:
            structural = self.structure_runtime.reconstruct(
                partial_node, [candidate])
            if structural.get('status') != 'ok':
                continue
            meta, reason = self.structure_runtime._resolve_meta(candidate)
            if meta is None:
                continue
            rep, leaves, binds, semantic_reason = self._semanticize_meta(
                meta)
            if rep is None:
                continue
            if not self._requirement_holds(requirement, leaves, binds):
                continue
            key = _canonical(rep)
            if key not in seen:
                seen.add(key)
                resolved.append(rep)
        if len(resolved) == 1:
            return dict(status='ok', semantic=resolved[0])
        if len(resolved) > 1:
            return dict(status='no_commitment',
                        reason='ambiguous_semantic_candidates')
        return dict(status='no_commitment',
                    reason='no_matching_semantic_candidate')

    def repair_semantic(self, observed_node, candidates, requirement):
        if not self.enabled:
            return dict(status='no_commitment',
                        reason='no_semantic_layer')
        resolved = []
        seen = set()
        for candidate in candidates:
            structural = self.structure_runtime.verify_repair(
                observed_node, [candidate])
            if structural.get('status') != 'ok':
                continue
            verification = structural.get('verification')
            meta, reason = self.structure_runtime._resolve_meta(candidate)
            if meta is None:
                continue
            rep, leaves, binds, semantic_reason = self._semanticize_meta(
                meta)
            if rep is None:
                continue
            if not self._requirement_holds(requirement, leaves, binds):
                continue
            key = _canonical(rep)
            if key not in seen:
                seen.add(key)
                resolved.append(dict(semantic=rep,
                                     verification=verification))
        if len(resolved) == 1:
            return dict(status='ok',
                        verification=resolved[0]['verification'],
                        semantic=resolved[0]['semantic'])
        if len(resolved) > 1:
            return dict(status='no_commitment',
                        reason='ambiguous_semantic_candidates')
        return dict(status='no_commitment',
                    reason='no_matching_semantic_candidate')

    def predict(self, public):
        predictions = {}
        predictions['S0_structure_control'] = {
            item['id']: self.structure_runtime.compose(item['structure'])
            for item in public.get('S0_structure_control', [])}
        predictions['S1_recall'] = {
            item['id']: self.resolve_word_semantics(item['word'])
            for item in public.get('S1_recall', [])}
        predictions['S1_unseen'] = {
            item['id']: self.resolve_word_semantics(item['word'])
            for item in public.get('S1_unseen', [])}
        for block in ('S2_composition', 'S2_bindings', 'S2_variants'):
            predictions[block] = {
                item['id']: self.compose_semantic(item['structure'])
                for item in public.get(block, [])}
        predictions['S3_verify_claims'] = {
            item['id']: self.verify_claim(item['structure'], item['claim'])
            for item in public.get('S3_verify_claims', [])}
        predictions['S4_reconstruct'] = {
            item['id']: self.reconstruct_semantic(
                item['partial'], item['candidates'], item['requirement'])
            for item in public.get('S4_reconstruct', [])}
        predictions['S4_repair'] = {
            item['id']: self.repair_semantic(
                item['observed'], item['candidates'], item['requirement'])
            for item in public.get('S4_repair', [])}
        return predictions


def selfcheck():
    lexicon = SemanticLexicon()
    bound = lexicon.acquire(0, 'ent0', 'entity', 'obs-0')
    consistent = lexicon.acquire(0, 'ent0', 'entity', 'obs-0')
    conflict = lexicon.acquire(0, 'obj0', 'object', 'obs-x')
    resolved = lexicon.resolve(0)
    retracted = lexicon.retract(0)
    after_retract = lexicon.resolve(0)
    restored = lexicon.acquire(0, 'ent0', 'entity', 'obs-0')
    lexicon.acquire(1, 'obj0', 'object', 'obs-1')

    class TinyStructureRuntime:
        def _resolve_meta(self, node):
            if node.get('kind') == 'phrase':
                return ('phrase', tuple(node['concepts']),
                        node['ref_id']), None
            if node.get('kind') == 'bind':
                return ('bind', int(node['concept']),
                        node['bind_id']), None
            if node.get('kind') == 'group':
                children = []
                for child in node['children']:
                    meta, reason = self._resolve_meta(child)
                    if meta is None:
                        return None, reason
                    children.append(meta)
                return ('group', children, None), None
            return None, 'unknown_kind'

        def compose(self, node):
            return dict(status='ok', structure=['phrase', [0, 1]])

    runtime = SemanticRuntime(TinyStructureRuntime(), lexicon)
    meta = ('group', [
        ('phrase', (0, 1), 'p0'),
        ('bind', 1, 'b0')], None)
    rep, leaves, binds, reason = runtime._semanticize_meta(meta)
    claim_true = runtime._claim_result(
        dict(kind='word_type', leaf_ref='p0', word_index=1,
             atom='ent0', type='entity'), leaves, binds)
    claim_false = runtime._claim_result(
        dict(kind='bound', bind_id='b0', atom='ent0', type='entity'),
        leaves, binds)
    disabled = SemanticRuntime(TinyStructureRuntime(), lexicon=None)
    disabled_result = disabled.compose_semantic(
        {'kind': 'phrase', 'ref_id': 'p0', 'concepts': [0, 1]})
    checks = dict(
        lexicon_bound=bool(bound.get('status') == 'bound'),
        lexicon_consistent=bool(consistent.get('status') == 'consistent'),
        lexicon_conflict_fail_closed=bool(
            conflict.get('status') == 'conflict'
            and resolved.get('status') == 'ok'
            and resolved.get('atom') == 'ent0'),
        lexicon_retract=bool(
            retracted.get('status') == 'retracted'
            and after_retract.get('status') == 'no_commitment'),
        lexicon_restore=bool(
            restored.get('status') == 'bound'
            and lexicon.resolve(0).get('atom') == 'ent0'),
        semanticize_ok=bool(
            rep == ['group', [
                ['phrase', [['ent0', 'entity'],
                            ['obj0', 'object']]],
                ['bind', ['obj0', 'object']]]]),
        claim_true=bool(claim_true.get('status') == 'ok'
                        and claim_true.get('verified') is True),
        claim_false=bool(claim_false.get('status') == 'ok'
                         and claim_false.get('verified') is False),
        disabled_abstains=bool(
            disabled_result.get('status') == 'no_commitment'
            and disabled_result.get('reason') == 'no_semantic_layer'),
        journal_no_plaintext_words=bool(
            'ent0' in str(lexicon.journal())
            and 'word' not in str(lexicon.journal()).lower()),
    )
    return dict(checks=checks, all_ok=all(checks.values()))
