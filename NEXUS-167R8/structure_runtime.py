"""NEXUS-167R8 Stage-C explicit composed-structure runtime.

Controlled hierarchical composition over the frozen Stage-P phrase-concept
runtime (which chains to frozen Stage-W word memory and Stage-L letter
associations):
- with_stage_p: resolves phrase leaves through the frozen Stage-P runtime,
  composes ordered hierarchical groups, binds elements across phrases via
  explicit bind nodes (reference to a leaf word position), discriminates
  order/hierarchy, reconstructs partial structures from candidates and
  verifies/selectively repairs structure components (leaf words or binds).
- without_stage_p: same StructureConceptRuntime algorithm with raw structure
  salted-SHA-256 memory only (learns only taught whole structures exactly; no
  phrase resolution, no composition, no refs/partial/repair).

Explicit structural schema (separate from runtime inference; no grammar or
semantic parser, no Stage C semantic layer):
- phrase leaf: {"kind": "phrase", "ref_id": id, "tokens": [word, ...]}
- ordered hierarchy: {"kind": "group", "children": [node, ...]} (>=2 children)
- cross-phrase bind: {"kind": "bind", "bind_id": id, "ref_id": leaf_id,
  "word_index": 1-based position}
- partial placeholder: {"kind": "missing_phrase"} (reconstruction only)

No neural encoder, external adapter, LLM or raw question text; runtime sees
only public inputs/journals; gold stays in the evaluator; no Stage C
semantics claim (future separate layer).
"""

import hashlib
import json
from pathlib import Path


JOURNAL_VERSION = 'NEXUS-167R8'
LARGE_DISTANCE = 10 ** 6


def _canonical(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':'),
                      ensure_ascii=True)


class StructureConceptRuntime:
    def __init__(self, phrase_runtime=None):
        self.phrase_runtime = phrase_runtime
        self.has_phrase_runtime = phrase_runtime is not None
        self.structure_associations = {}
        self.conflicts = []
        self.teaching_events = 0

    @property
    def uses_stage_p(self):
        return self.has_phrase_runtime

    def _raw_structure_hash(self, node):
        return hashlib.sha256(
            _canonical(node).encode('utf-8')).hexdigest()

    def _resolve_phrase_tokens(self, tokens):
        if not self.has_phrase_runtime:
            return None
        if not isinstance(tokens, list) or not tokens:
            return None
        if any(not isinstance(token, str) for token in tokens):
            return None
        result = self.phrase_runtime.compose(tokens)
        if not isinstance(result, dict) or result.get('status') != 'ok':
            return None
        sequence = result.get('sequence')
        if not isinstance(sequence, list):
            return None
        return [int(value) for value in sequence]

    def _resolve_structure(self, node):
        leaves = {}

        def collect(current):
            if not isinstance(current, dict):
                return 'invalid_node'
            kind = current.get('kind')
            if kind == 'phrase':
                concept = self._resolve_phrase_tokens(
                    current.get('tokens'))
                if concept is None:
                    return 'phrase_unresolved'
                ref = current.get('ref_id')
                if ref is not None:
                    ref = str(ref)
                    if ref in leaves:
                        return 'duplicate_ref_id'
                    leaves[ref] = concept
                return None
            if kind == 'group':
                children = current.get('children')
                if not isinstance(children, list) or len(children) < 2:
                    return 'invalid_group'
                for child in children:
                    reason = collect(child)
                    if reason is not None:
                        return reason
                return None
            if kind == 'bind':
                return None
            if kind == 'missing_phrase':
                return 'missing_phrase_in_complete_structure'
            return 'unknown_kind'

        reason = collect(node)
        if reason is not None:
            return None, reason

        def build(current):
            kind = current.get('kind')
            if kind == 'phrase':
                concept = self._resolve_phrase_tokens(
                    current.get('tokens'))
                if concept is None:
                    return None, 'phrase_unresolved'
                return ['phrase', concept], None
            if kind == 'group':
                out = []
                for child in current.get('children') or []:
                    rep, child_reason = build(child)
                    if rep is None:
                        return None, child_reason
                    out.append(rep)
                return ['group', out], None
            if kind == 'bind':
                ref = current.get('ref_id')
                index = current.get('word_index')
                if ref is None or str(ref) not in leaves:
                    return None, 'unknown_ref'
                if not isinstance(index, int) or index < 1 \
                        or index > len(leaves[str(ref)]):
                    return None, 'word_index_out_of_range'
                return ['bind', leaves[str(ref)][index - 1]], None
            return None, 'unknown_kind'

        return build(node)

    def _resolve_meta(self, node):
        leaves = {}

        def collect(current):
            if not isinstance(current, dict):
                return 'invalid_node'
            kind = current.get('kind')
            if kind == 'phrase':
                concept = self._resolve_phrase_tokens(
                    current.get('tokens'))
                if concept is None:
                    return 'phrase_unresolved'
                ref = current.get('ref_id')
                if ref is None:
                    return 'missing_ref_id'
                ref = str(ref)
                if ref in leaves:
                    return 'duplicate_ref_id'
                leaves[ref] = concept
                return None
            if kind == 'group':
                children = current.get('children')
                if not isinstance(children, list) or len(children) < 2:
                    return 'invalid_group'
                for child in children:
                    reason = collect(child)
                    if reason is not None:
                        return reason
                return None
            if kind == 'bind':
                return None
            return 'unknown_kind'

        reason = collect(node)
        if reason is not None:
            return None, reason

        def build(current):
            kind = current.get('kind')
            if kind == 'phrase':
                concept = self._resolve_phrase_tokens(
                    current.get('tokens'))
                if concept is None:
                    return None, 'phrase_unresolved'
                return ('phrase', tuple(concept),
                        str(current.get('ref_id'))), None
            if kind == 'group':
                children_meta = []
                for child in current.get('children') or []:
                    meta, child_reason = build(child)
                    if meta is None:
                        return None, child_reason
                    children_meta.append(meta)
                return ('group', children_meta, None), None
            if kind == 'bind':
                ref = current.get('ref_id')
                index = current.get('word_index')
                bind_id = current.get('bind_id')
                if ref is None or str(ref) not in leaves:
                    return None, 'unknown_ref'
                if bind_id is None:
                    return None, 'missing_bind_id'
                if not isinstance(index, int) or index < 1 \
                        or index > len(leaves[str(ref)]):
                    return None, 'word_index_out_of_range'
                return ('bind', leaves[str(ref)][index - 1],
                        str(bind_id)), None
            return None, 'unknown_kind'

        return build(node)

    def _meta_rep(self, meta):
        kind = meta[0]
        if kind == 'phrase':
            return ['phrase', list(meta[1])]
        if kind == 'group':
            return ['group', [self._meta_rep(child) for child in meta[1]]]
        return ['bind', meta[1]]

    def _meta_distance(self, a, b):
        if a[0] != b[0]:
            return LARGE_DISTANCE, []
        if a[0] == 'phrase':
            if len(a[1]) != len(b[1]):
                return LARGE_DISTANCE + abs(len(a[1]) - len(b[1])), []
            mismatches = sum(1 for x, y in zip(a[1], b[1]) if x != y)
            if mismatches > 0:
                return mismatches, [a[2]]
            return 0, []
        if a[0] == 'bind':
            if a[1] == b[1]:
                return 0, []
            return 1, [a[2]]
        if len(a[1]) != len(b[1]):
            return LARGE_DISTANCE, []
        total = 0
        component_ids = []
        for child_a, child_b in zip(a[1], b[1]):
            distance, mismatches = self._meta_distance(child_a, child_b)
            if distance >= LARGE_DISTANCE:
                return distance, []
            total += distance
            for component_id in mismatches:
                if component_id not in component_ids:
                    component_ids.append(component_id)
        return total, component_ids

    def compose(self, node):
        if self.has_phrase_runtime:
            rep, reason = self._resolve_structure(node)
            if rep is None:
                return dict(status='no_commitment', reason=reason)
            return dict(status='ok', structure=rep)
        key = ('raw', self._raw_structure_hash(node))
        target = self.structure_associations.get(key)
        if target is None:
            return dict(status='no_commitment',
                        reason='raw_structure_unseen')
        return dict(status='ok', structure=json.loads(_canonical(target)))

    def learn_structure(self, node, structure_concept):
        try:
            target = json.loads(_canonical(structure_concept))
        except (TypeError, ValueError):
            return dict(status='invalid_concept')
        if self.has_phrase_runtime:
            rep, reason = self._resolve_structure(node)
            if rep is None:
                return dict(status='no_commitment', reason=reason)
            key = ('resolved', _canonical(rep))
        else:
            key = ('raw', self._raw_structure_hash(node))
        self.teaching_events += 1
        existing = self.structure_associations.get(key)
        if existing is not None \
                and _canonical(existing) != _canonical(target):
            self.conflicts.append(dict(
                structure_sha256=self._raw_structure_hash(node),
                existing_target=json.loads(_canonical(existing)),
                proposed_target=json.loads(_canonical(target))))
            return dict(status='conflict',
                        existing_target=json.loads(_canonical(existing)),
                        proposed_target=json.loads(_canonical(target)))
        if existing is not None:
            return dict(status='consistent',
                        target=json.loads(_canonical(target)))
        self.structure_associations[key] = target
        return dict(
            status='bound', target=json.loads(_canonical(target)),
            representation=('phrase_runtime_structure'
                            if self.has_phrase_runtime
                            else 'raw_structure_sha256'))

    def same_structure(self, node_a, node_b):
        a = self.compose(node_a)
        b = self.compose(node_b)
        if a.get('status') != 'ok' or b.get('status') != 'ok':
            return dict(status='no_commitment',
                        reason='structure_unresolved')
        return dict(status='ok', same_structure=(
            _canonical(a['structure']) == _canonical(b['structure'])))

    def _pattern_matches(self, pattern, rep):
        if pattern == ['missing_phrase']:
            return (isinstance(rep, list) and len(rep) >= 1
                    and rep[0] == 'phrase')
        if not isinstance(rep, list) or not rep:
            return False
        if pattern[0] == 'phrase':
            if rep[0] != 'phrase':
                return False
            pattern_seq = pattern[1]
            rep_seq = rep[1]
            if len(pattern_seq) != len(rep_seq):
                return False
            return all(p is None or p == r
                       for p, r in zip(pattern_seq, rep_seq))
        if pattern[0] == 'group':
            if rep[0] != 'group' or len(pattern[1]) != len(rep[1]):
                return False
            return all(self._pattern_matches(p, r)
                       for p, r in zip(pattern[1], rep[1]))
        if pattern[0] == 'bind':
            return rep[0] == 'bind' and pattern[1] == rep[1]
        return False

    def reconstruct(self, partial_node, candidates):
        if not self.has_phrase_runtime:
            return dict(status='no_commitment',
                        reason='raw_structure_no_partial')
        word_memory = getattr(self.phrase_runtime, 'word_memory', None)
        if word_memory is None:
            return dict(status='no_commitment',
                        reason='phrase_runtime_no_word_memory')
        leaves = {}

        def collect(current):
            if not isinstance(current, dict):
                return 'invalid_node'
            kind = current.get('kind')
            if kind == 'phrase':
                ref = current.get('ref_id')
                if ref is None:
                    return 'missing_ref_id'
                ref = str(ref)
                if ref in leaves:
                    return 'duplicate_ref_id'
                tokens = current.get('tokens')
                if not isinstance(tokens, list):
                    return 'invalid_tokens'
                concepts = []
                for token in tokens:
                    if token is None:
                        concepts.append(None)
                        continue
                    if not isinstance(token, str):
                        return 'invalid_token'
                    prediction = word_memory.predict(token)
                    if prediction.get('status') != 'ok':
                        return 'partial_word_unresolved'
                    concepts.append(int(prediction['concept']))
                leaves[ref] = concepts
                return None
            if kind == 'missing_phrase':
                return None
            if kind == 'group':
                children = current.get('children')
                if not isinstance(children, list) or len(children) < 2:
                    return 'invalid_group'
                for child in children:
                    reason = collect(child)
                    if reason is not None:
                        return reason
                return None
            if kind == 'bind':
                return None
            return 'unknown_kind'

        reason = collect(partial_node)
        if reason is not None:
            return dict(status='no_commitment', reason=reason)

        def build_pattern(current):
            kind = current.get('kind')
            if kind == 'phrase':
                seq = []
                for token in current.get('tokens') or []:
                    if token is None:
                        seq.append(None)
                    else:
                        prediction = word_memory.predict(str(token))
                        if prediction.get('status') != 'ok':
                            return None, 'partial_word_unresolved'
                        seq.append(int(prediction['concept']))
                return ['phrase', seq], None
            if kind == 'missing_phrase':
                return ['missing_phrase'], None
            if kind == 'group':
                out = []
                for child in current.get('children') or []:
                    rep, child_reason = build_pattern(child)
                    if rep is None:
                        return None, child_reason
                    out.append(rep)
                return ['group', out], None
            if kind == 'bind':
                ref = current.get('ref_id')
                index = current.get('word_index')
                if ref is None or str(ref) not in leaves:
                    return None, 'unknown_ref'
                if not isinstance(index, int) or index < 1 \
                        or index > len(leaves[str(ref)]):
                    return None, 'word_index_out_of_range'
                value = leaves[str(ref)][index - 1]
                if value is None:
                    return None, 'partial_bind_target_missing'
                return ['bind', value], None
            return None, 'unknown_kind'

        pattern, pattern_reason = build_pattern(partial_node)
        if pattern is None:
            return dict(status='no_commitment', reason=pattern_reason)
        resolved_candidates = []
        seen_keys = set()
        for candidate in candidates:
            composed = self.compose(candidate)
            if composed.get('status') != 'ok':
                return dict(status='no_commitment',
                            reason='unknown_candidate_structure')
            rep = composed['structure']
            if self._pattern_matches(pattern, rep):
                key = _canonical(rep)
                if key not in seen_keys:
                    seen_keys.add(key)
                    resolved_candidates.append(rep)
        if len(resolved_candidates) == 1:
            return dict(status='ok', structure=resolved_candidates[0])
        if len(resolved_candidates) > 1:
            return dict(status='no_commitment',
                        reason='ambiguous_candidates')
        return dict(status='no_commitment',
                    reason='no_matching_candidate')

    def verify_repair(self, observed_node, candidates):
        if not self.has_phrase_runtime:
            return dict(status='no_commitment',
                        reason='raw_structure_no_verify')
        observed_meta, reason = self._resolve_meta(observed_node)
        if observed_meta is None:
            return dict(status='no_commitment',
                        reason='observed_' + str(reason))
        resolved = []
        for candidate in candidates:
            meta, candidate_reason = self._resolve_meta(candidate)
            if meta is None:
                return dict(status='no_commitment',
                            reason='unknown_candidate_structure')
            resolved.append(meta)
        distances = []
        for meta in resolved:
            distance, mismatches = self._meta_distance(
                observed_meta, meta)
            if distance >= LARGE_DISTANCE:
                continue
            distances.append((distance, mismatches, meta))
        if not distances:
            return dict(status='no_commitment',
                        reason='no_same_shape_candidate')
        exact = []
        exact_keys = set()
        for distance, _, meta in distances:
            if distance == 0:
                rep = self._meta_rep(meta)
                key = _canonical(rep)
                if key not in exact_keys:
                    exact_keys.add(key)
                    exact.append(rep)
        if len(exact) == 1:
            return dict(status='ok', verification='valid',
                        structure=exact[0], repaired_component=None)
        if len(exact) > 1:
            return dict(status='no_commitment',
                        reason='ambiguous_exact_candidates')
        minimum = min(item[0] for item in distances)
        nearest = []
        nearest_keys = set()
        for distance, mismatches, meta in distances:
            if distance != minimum:
                continue
            rep = self._meta_rep(meta)
            key = _canonical(rep)
            if key in nearest_keys:
                continue
            nearest_keys.add(key)
            nearest.append(dict(structure=rep, mismatches=mismatches))
        if minimum == 1 and len(nearest) == 1:
            mismatches = nearest[0]['mismatches']
            repaired_component = (mismatches[0]
                                  if len(mismatches) == 1 else None)
            return dict(status='ok', verification='repaired',
                        structure=nearest[0]['structure'],
                        repaired_component=repaired_component)
        if len(nearest) > 1:
            return dict(status='no_commitment', reason='ambiguous_repair')
        return dict(status='no_commitment',
                    reason='insufficient_evidence')

    def predict(self, public):
        predictions = {}
        for block in ('C1_recall', 'C1_unseen', 'C2_composition',
                      'C2_variants', 'C4_binding'):
            predictions[block] = {
                item['id']: self.compose(item['structure'])
                for item in public.get(block, [])}
        predictions['C3_order_hierarchy'] = {
            item['id']: self.same_structure(
                item['structure_a'], item['structure_b'])
            for item in public.get('C3_order_hierarchy', [])}
        predictions['C5_reconstruct'] = {
            item['id']: self.reconstruct(
                item['partial'], item['candidates'])
            for item in public.get('C5_reconstruct', [])}
        predictions['C6_verify_repair'] = {
            item['id']: self.verify_repair(
                item['observed'], item['candidates'])
            for item in public.get('C6_verify_repair', [])}
        return predictions

    def journal(self):
        entries = []
        if self.has_phrase_runtime:
            for key, target in sorted(self.structure_associations.items()):
                entries.append(dict(
                    resolved_key=key[1],
                    structure_concept=target))
        else:
            for key, target in sorted(self.structure_associations.items()):
                entries.append(dict(
                    structure_sha256=key[1],
                    structure_concept=target))
        return dict(
            version=JOURNAL_VERSION,
            representation=('phrase_runtime_structure'
                            if self.has_phrase_runtime
                            else 'raw_structure_sha256'),
            entry_count=len(entries),
            teaching_events=int(self.teaching_events),
            entries=entries,
            conflicts=list(self.conflicts))

    def save(self, path):
        path = Path(path)
        with path.open('x', encoding='utf-8', newline='\n') as stream:
            json.dump(self.journal(), stream, indent=2, ensure_ascii=True,
                      sort_keys=True)
            stream.write('\n')

    @classmethod
    def load(cls, path, phrase_runtime=None):
        payload = json.loads(Path(path).read_text(encoding='utf-8'))
        has_phrase_runtime = phrase_runtime is not None
        expected = ('phrase_runtime_structure' if has_phrase_runtime
                    else 'raw_structure_sha256')
        if payload.get('representation') != expected:
            raise ValueError(
                'structure journal representation mismatch: '
                f"{payload.get('representation')!r} != {expected!r}")
        runtime = cls(phrase_runtime=phrase_runtime)
        runtime.teaching_events = int(
            payload.get('teaching_events') or 0)
        runtime.conflicts = list(payload.get('conflicts') or [])
        for item in payload.get('entries') or []:
            target = json.loads(_canonical(item['structure_concept']))
            if has_phrase_runtime:
                key = ('resolved', str(item['resolved_key']))
            else:
                key = ('raw', str(item['structure_sha256']))
            if key in runtime.structure_associations \
                    and _canonical(runtime.structure_associations[key]) \
                    != _canonical(target):
                raise ValueError(
                    'conflicting duplicate in structure journal')
            runtime.structure_associations[key] = target
        return runtime


def selfcheck():
    class TinyWordMemory:
        forms = {'cat': 0, 'red': 1, 'top': 2, 'dog': 3, 'kit': 4}

        def predict(self, form):
            if form in self.forms:
                return dict(status='ok', concept=self.forms[form],
                            match='exact', distance=0)
            return dict(status='no_commitment', reason='unknown')

    class TinyPhraseRuntime:
        word_memory = TinyWordMemory()

        def compose(self, tokens):
            concepts = []
            for token in tokens:
                prediction = self.word_memory.predict(str(token))
                if prediction.get('status') != 'ok':
                    return dict(status='no_commitment',
                                reason='unknown_word')
                concepts.append(int(prediction['concept']))
            return dict(status='ok', sequence=concepts)

    phrase_runtime = TinyPhraseRuntime()
    runtime = StructureConceptRuntime(phrase_runtime=phrase_runtime)
    leaf_a = {'kind': 'phrase', 'ref_id': 'p0',
              'tokens': ['cat', 'red']}
    leaf_b = {'kind': 'phrase', 'ref_id': 'p1',
              'tokens': ['top', 'dog']}
    leaf_c = {'kind': 'phrase', 'ref_id': 'p2',
              'tokens': ['kit', 'cat']}
    bind = {'kind': 'bind', 'bind_id': 'b0',
            'ref_id': 'p0', 'word_index': 2}
    structure = {'kind': 'group', 'children': [leaf_a, leaf_b, bind]}
    composed = runtime.compose(structure)
    hierarchy_a = {'kind': 'group', 'children': [
        {'kind': 'group', 'children': [leaf_a, leaf_b]}, leaf_c]}
    hierarchy_b = {'kind': 'group', 'children': [
        leaf_a, {'kind': 'group', 'children': [leaf_b, leaf_c]}]}
    hierarchy_same = runtime.same_structure(hierarchy_a, hierarchy_b)
    partial = {'kind': 'phrase', 'ref_id': 'p0',
               'tokens': ['cat', None]}
    cand_good = {'kind': 'phrase', 'ref_id': 'p0',
                 'tokens': ['cat', 'red']}
    cand_bad = {'kind': 'phrase', 'ref_id': 'p0',
                'tokens': ['top', 'red']}
    reconstructed = runtime.reconstruct(partial, [cand_good, cand_bad])
    valid = runtime.verify_repair(
        cand_good, [cand_good, {'kind': 'phrase', 'ref_id': 'p0',
                                'tokens': ['top', 'dog']}])
    observed_bad = {'kind': 'phrase', 'ref_id': 'p0',
                    'tokens': ['cat', 'dog']}
    repaired = runtime.verify_repair(
        observed_bad, [cand_good, {'kind': 'phrase', 'ref_id': 'p0',
                                   'tokens': ['top', 'red']}])
    raw = StructureConceptRuntime(phrase_runtime=None)
    raw_bound = raw.learn_structure(
        structure, composed.get('structure'))
    raw_recall = raw.compose(structure)
    raw_unseen = raw.compose(hierarchy_a)
    raw_partial = raw.reconstruct(partial, [cand_good])
    checks = dict(
        compose_with_bind=bool(
            composed.get('status') == 'ok'
            and composed.get('structure') == [
                'group', [['phrase', [0, 1]], ['phrase', [2, 3]],
                          ['bind', 1]]]),
        hierarchy_discrimination=bool(
            hierarchy_same.get('status') == 'ok'
            and hierarchy_same.get('same_structure') is False),
        reconstruct_unique=bool(
            reconstructed.get('status') == 'ok'
            and reconstructed.get('structure')
            == ['phrase', [0, 1]]),
        verify_valid=bool(
            valid.get('status') == 'ok'
            and valid.get('verification') == 'valid'
            and valid.get('repaired_component') is None),
        verify_repaired_component=bool(
            repaired.get('status') == 'ok'
            and repaired.get('verification') == 'repaired'
            and repaired.get('structure') == ['phrase', [0, 1]]
            and repaired.get('repaired_component') == 'p0'),
        raw_bound=bool(raw_bound.get('status') == 'bound'
                       and raw_bound.get('representation')
                       == 'raw_structure_sha256'),
        raw_recall=bool(raw_recall.get('status') == 'ok'
                        and raw_recall.get('structure')
                        == composed.get('structure')),
        raw_unseen=bool(raw_unseen.get('status') == 'no_commitment'),
        raw_no_partial=bool(
            raw_partial.get('status') == 'no_commitment'
            and raw_partial.get('reason') == 'raw_structure_no_partial'),
        journal_no_plaintext_tokens=bool(
            'cat' not in str(runtime.journal())
            and 'cat' not in str(raw.journal())),
    )
    return dict(checks=checks, all_ok=all(checks.values()))
