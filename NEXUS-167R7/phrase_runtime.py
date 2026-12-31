"""NEXUS-167R7 Stage-P explicit phrase-concept runtime.

Controlled phrase-composition learner over the frozen Stage-W word-concept
memory (NEXUS-167R6):
- with_stage_w: resolves each phrase word through the frozen Stage-W
  WordConceptMemory (which itself uses the frozen Stage-L learned letter-form
  associations and word repair); phrase concept = ordered tuple of word
  concepts; supports composition of unseen word combinations, order
  discrimination, partial reconstruction and phrase verify/repair/abstention.
- without_stage_w: same PhraseConceptRuntime algorithm with raw phrase-string
  salted-SHA-256 memory only (no word concepts, no composition, no partial or
  repair reasoning); learns only taught phrase forms exactly.

No neural encoder, external adapter, LLM, hand-coded grammar or syntactic
parser; no Stage C. Runtime receives only public phrase inputs/teaching and
journals; phrase gold stays in the evaluator. No raw question text is stored
(phrase forms are synthetic token sequences over the learned word vocabulary).
"""

import hashlib
import json
from pathlib import Path


JOURNAL_VERSION = 'NEXUS-167R7'


class PhraseConceptRuntime:
    def __init__(self, word_memory=None):
        self.word_memory = word_memory
        self.has_word_memory = word_memory is not None
        self.phrase_associations = {}
        self.conflicts = []
        self.teaching_events = 0

    @property
    def uses_stage_w(self):
        return self.has_word_memory

    def _raw_phrase_hash(self, tokens):
        payload = json.dumps([str(token) for token in tokens],
                             ensure_ascii=True, separators=(',', ':'))
        return hashlib.sha256(payload.encode('utf-8')).hexdigest()

    def _word_concepts(self, tokens):
        if self.word_memory is None:
            return None
        concepts = []
        for token in tokens:
            prediction = self.word_memory.predict(str(token))
            if prediction.get('status') != 'ok':
                return None
            concepts.append(int(prediction['concept']))
        return concepts

    def _phrase_key(self, tokens):
        if self.has_word_memory:
            concepts = self._word_concepts(tokens)
            if concepts is None:
                return None
            return ('wc', tuple(concepts))
        return ('raw', self._raw_phrase_hash(tokens))

    def learn_phrase(self, tokens, phrase_concept):
        tokens = list(tokens)
        if not tokens:
            return dict(status='no_commitment', reason='empty_phrase')
        if not isinstance(phrase_concept, (list, tuple)):
            return dict(status='invalid_concept')
        try:
            target = tuple(int(value) for value in phrase_concept)
        except (TypeError, ValueError):
            return dict(status='invalid_concept')
        if any(value < 0 for value in target):
            return dict(status='invalid_concept')
        key = self._phrase_key(tokens)
        if key is None:
            return dict(status='no_commitment',
                        reason='unknown_or_ambiguous_word')
        self.teaching_events += 1
        existing = self.phrase_associations.get(key)
        if existing is not None and existing != target:
            self.conflicts.append(dict(
                phrase_sha256=self._raw_phrase_hash(tokens),
                existing_target=list(existing),
                proposed_target=list(target)))
            return dict(status='conflict',
                        existing_target=list(existing),
                        proposed_target=list(target))
        if existing == target:
            return dict(status='consistent', target=list(target))
        self.phrase_associations[key] = target
        return dict(
            status='bound', target=list(target),
            representation=('word_concepts'
                            if self.has_word_memory
                            else 'raw_phrase_sha256'),
            length=len(tokens))

    def compose(self, tokens):
        tokens = list(tokens)
        if not tokens:
            return dict(status='no_commitment', reason='empty_phrase')
        if self.has_word_memory:
            concepts = self._word_concepts(tokens)
            if concepts is None:
                return dict(status='no_commitment',
                            reason='unknown_or_ambiguous_word')
            return dict(status='ok', sequence=concepts)
        key = self._phrase_key(tokens)
        target = self.phrase_associations.get(key)
        if target is None:
            return dict(status='no_commitment', reason='raw_phrase_unseen')
        return dict(status='ok', sequence=list(target))

    def same_order(self, tokens_a, tokens_b):
        a = self.compose(tokens_a)
        b = self.compose(tokens_b)
        if a.get('status') != 'ok' or b.get('status') != 'ok':
            return dict(status='no_commitment', reason='phrase_unresolved')
        return dict(status='ok',
                    same_order=(a['sequence'] == b['sequence']))

    def reconstruct(self, partial_tokens, candidates):
        if not self.has_word_memory:
            return dict(status='no_commitment',
                        reason='raw_phrase_no_partial')
        observed = []
        for token in partial_tokens:
            if token is None:
                observed.append(None)
                continue
            prediction = self.word_memory.predict(str(token))
            if prediction.get('status') != 'ok':
                return dict(status='no_commitment',
                            reason='unknown_partial_word')
            observed.append(int(prediction['concept']))
        resolved = []
        for candidate in candidates:
            composed = self.compose(candidate)
            if composed.get('status') != 'ok':
                return dict(status='no_commitment',
                            reason='unknown_candidate_word')
            resolved.append(list(composed['sequence']))
        matches = []
        for sequence in resolved:
            if len(sequence) != len(observed):
                continue
            if all(known is None or sequence[index] == known
                   for index, known in enumerate(observed)):
                if sequence not in matches:
                    matches.append(sequence)
        if len(matches) == 1:
            return dict(status='ok', sequence=list(matches[0]))
        if len(matches) > 1:
            return dict(status='no_commitment',
                        reason='ambiguous_candidates')
        return dict(status='no_commitment',
                    reason='no_matching_candidate')

    def verify_repair(self, observed_tokens, candidates):
        observed = self.compose(observed_tokens)
        if observed.get('status') != 'ok':
            return dict(status='no_commitment',
                        reason='observed_unresolved')
        observed_sequence = list(observed['sequence'])
        resolved = []
        for candidate in candidates:
            composed = self.compose(candidate)
            if composed.get('status') != 'ok':
                return dict(status='no_commitment',
                            reason='unknown_candidate_word')
            resolved.append(list(composed['sequence']))
        distances = []
        for sequence in resolved:
            if len(sequence) != len(observed_sequence):
                continue
            distance = sum(1 for a, b in zip(observed_sequence, sequence)
                           if a != b)
            distances.append((distance, sequence))
        if not distances:
            return dict(status='no_commitment',
                        reason='no_same_length_candidate')
        exact = [sequence for distance, sequence in distances
                 if distance == 0]
        unique_exact = []
        for sequence in exact:
            if sequence not in unique_exact:
                unique_exact.append(sequence)
        if len(unique_exact) == 1:
            return dict(status='ok', verification='valid',
                        sequence=list(unique_exact[0]))
        if len(unique_exact) > 1:
            return dict(status='no_commitment',
                        reason='ambiguous_exact_candidates')
        minimum = min(distance for distance, _ in distances)
        nearest = []
        for distance, sequence in distances:
            if distance == minimum and sequence not in nearest:
                nearest.append(sequence)
        if minimum == 1 and len(nearest) == 1:
            return dict(status='ok', verification='repaired',
                        sequence=list(nearest[0]))
        if len(nearest) > 1:
            return dict(status='no_commitment', reason='ambiguous_repair')
        return dict(status='no_commitment',
                    reason='insufficient_evidence')

    def predict(self, public):
        predictions = {}
        for block in ('P1_recall', 'P1_unseen',
                      'P2_composition', 'P2_variants'):
            predictions[block] = {
                item['id']: self.compose(item['tokens'])
                for item in public.get(block, [])}
        predictions['P3_order'] = {
            item['id']: self.same_order(item['tokens_a'], item['tokens_b'])
            for item in public.get('P3_order', [])}
        predictions['P4_reconstruct'] = {
            item['id']: self.reconstruct(
                item['partial'], item['candidates'])
            for item in public.get('P4_reconstruct', [])}
        predictions['P5_verify_repair'] = {
            item['id']: self.verify_repair(
                item['observed'], item['candidates'])
            for item in public.get('P5_verify_repair', [])}
        return predictions

    def journal(self):
        entries = []
        if self.has_word_memory:
            for key, target in sorted(self.phrase_associations.items()):
                entries.append(dict(
                    word_concepts=[int(x) for x in key[1]],
                    phrase_concept=[int(x) for x in target]))
        else:
            for key, target in sorted(self.phrase_associations.items()):
                entries.append(dict(
                    phrase_sha256=key[1],
                    phrase_concept=[int(x) for x in target]))
        return dict(
            version=JOURNAL_VERSION,
            representation=('word_concepts_phrase'
                            if self.has_word_memory
                            else 'raw_phrase_sha256'),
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
    def load(cls, path, word_memory=None):
        payload = json.loads(Path(path).read_text(encoding='utf-8'))
        has_word_memory = word_memory is not None
        expected = ('word_concepts_phrase' if has_word_memory
                    else 'raw_phrase_sha256')
        if payload.get('representation') != expected:
            raise ValueError(
                'phrase journal representation mismatch: '
                f"{payload.get('representation')!r} != {expected!r}")
        runtime = cls(word_memory=word_memory)
        runtime.teaching_events = int(
            payload.get('teaching_events') or 0)
        runtime.conflicts = list(payload.get('conflicts') or [])
        for item in payload.get('entries') or []:
            target = tuple(int(x) for x in item['phrase_concept'])
            if has_word_memory:
                key = ('wc', tuple(int(x)
                                   for x in item['word_concepts']))
            else:
                key = ('raw', str(item['phrase_sha256']))
            if key in runtime.phrase_associations \
                    and runtime.phrase_associations[key] != target:
                raise ValueError('conflicting duplicate in phrase journal')
            runtime.phrase_associations[key] = target
        return runtime


def selfcheck():
    class TinyWordMemory:
        forms = {'cat': 0, 'red': 1, 'top': 2}

        def predict(self, form):
            if form in self.forms:
                return dict(status='ok', concept=self.forms[form],
                            match='exact', distance=0)
            return dict(status='no_commitment', reason='unknown')

    word_memory = TinyWordMemory()
    runtime = PhraseConceptRuntime(word_memory=word_memory)
    composed = runtime.compose(['cat', 'red'])
    order_same = runtime.same_order(['cat', 'red'], ['cat', 'red'])
    order_diff = runtime.same_order(['cat', 'red'], ['red', 'cat'])
    reconstructed = runtime.reconstruct(
        ['cat', None], [['cat', 'red'], ['top', 'red']])
    ambiguous = runtime.reconstruct(
        [None, 'red'], [['cat', 'red'], ['top', 'red']])
    valid = runtime.verify_repair(
        ['cat', 'red'], [['cat', 'red'], ['top', 'red']])
    repaired = runtime.verify_repair(
        ['cat', 'top'], [['cat', 'red'], ['top', 'red']])
    ambiguous_repair = runtime.verify_repair(
        ['red', 'red'], [['cat', 'red'], ['top', 'red']])
    raw = PhraseConceptRuntime(word_memory=None)
    raw_bound = raw.learn_phrase(['cat', 'red'], [0, 1])
    raw_exact = raw.compose(['cat', 'red'])
    raw_unseen = raw.compose(['red', 'cat'])
    raw_conflict = raw.learn_phrase(['cat', 'red'], [1, 0])
    raw_reconstruct = raw.reconstruct(['cat', None], [['cat', 'red']])
    checks = dict(
        compose_ok=bool(composed.get('status') == 'ok'
                        and composed.get('sequence') == [0, 1]),
        same_order_true=bool(order_same.get('status') == 'ok'
                             and order_same.get('same_order') is True),
        same_order_false=bool(order_diff.get('status') == 'ok'
                              and order_diff.get('same_order') is False),
        reconstruct_unique=bool(
            reconstructed.get('status') == 'ok'
            and reconstructed.get('sequence') == [0, 1]),
        reconstruct_ambiguous=bool(
            ambiguous.get('status') == 'no_commitment'
            and ambiguous.get('reason') == 'ambiguous_candidates'),
        verify_valid=bool(
            valid.get('status') == 'ok'
            and valid.get('verification') == 'valid'
            and valid.get('sequence') == [0, 1]),
        verify_repaired=bool(
            repaired.get('status') == 'ok'
            and repaired.get('verification') == 'repaired'
            and repaired.get('sequence') == [0, 1]),
        verify_ambiguous=bool(
            ambiguous_repair.get('status') == 'no_commitment'
            and ambiguous_repair.get('reason') == 'ambiguous_repair'),
        raw_bound=bool(raw_bound.get('status') == 'bound'
                       and raw_bound.get('representation')
                       == 'raw_phrase_sha256'),
        raw_exact=bool(raw_exact.get('status') == 'ok'
                       and raw_exact.get('sequence') == [0, 1]),
        raw_unseen=bool(raw_unseen.get('status') == 'no_commitment'),
        raw_conflict=bool(raw_conflict.get('status') == 'conflict'),
        raw_no_partial=bool(
            raw_reconstruct.get('status') == 'no_commitment'
            and raw_reconstruct.get('reason') == 'raw_phrase_no_partial'),
        journal_no_plaintext_tokens=bool(
            'cat' not in str(runtime.journal())
            and 'cat' not in str(raw.journal())),
    )
    return dict(checks=checks, all_ok=all(checks.values()))
