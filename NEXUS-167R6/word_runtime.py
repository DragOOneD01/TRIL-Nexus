"""NEXUS-167R6 Stage-W word-concept learner runtime.

Two arms share the same WordConceptMemory code and exposure stream:
- with_stage_l: uses the frozen Stage L LetterConceptSpace (learned
  form->letter-concept associations) and PositionBinder (ordered position
  binding) to represent word forms as letter-concept sequences; supports
  exact conceptual recall and unique single-substitution repair with explicit
  abstention on ambiguity/insufficient evidence;
- without_stage_l: same algorithm with raw-string identity only (salted
  SHA-256 keys; no letter concepts, no position binding, no orthographic
  repair), under equivalent exposures and evaluation.

No neural encoder, no external alias adapter, no LLM, no W/P/C. Runtime
methods receive only public teaching/query inputs; gold stays in the
evaluator. No raw word strings are stored in journals.
"""

import hashlib
import json
from pathlib import Path


JOURNAL_VERSION = 'NEXUS-167R6'


class WordConceptMemory:
    def __init__(self, letter_space=None, binder=None, allow_repair=True):
        self.letter_space = letter_space
        self.binder = binder
        self.allow_repair = bool(allow_repair)
        self.associations = {}
        self.conflicts = []
        self.teaching_events = 0

    @property
    def uses_stage_l(self):
        return self.letter_space is not None and self.binder is not None

    def _form_digest(self, form):
        return hashlib.sha256(str(form).encode('utf-8')).hexdigest()

    def _key(self, form):
        if self.uses_stage_l:
            sequence = self.binder.resolve_sequence(
                self.letter_space, list(str(form)))
            if sequence is None:
                return None
            return tuple(int(value) for value in sequence)
        return ('raw', self._form_digest(form))

    def learn(self, form, concept):
        if isinstance(concept, bool) or not isinstance(concept, int) \
                or concept < 0:
            return dict(status='invalid_concept')
        key = self._key(form)
        if key is None:
            return dict(status='no_commitment', reason='unknown_letter_form')
        self.teaching_events += 1
        existing = self.associations.get(key)
        if existing is not None and existing != concept:
            self.conflicts.append(dict(
                form_sha256=self._form_digest(form),
                existing_target=int(existing),
                proposed_target=int(concept)))
            return dict(status='conflict', existing_target=int(existing),
                        proposed_target=int(concept))
        if existing == concept:
            return dict(status='consistent', target=int(concept))
        self.associations[key] = concept
        if self.uses_stage_l:
            return dict(status='bound', target=int(concept),
                        representation='letter_concepts',
                        length=len(key))
        return dict(status='bound', target=int(concept),
                    representation='raw_string_sha256',
                    length=len(str(form)))

    def predict(self, form):
        key = self._key(form)
        if key is None:
            return dict(status='no_commitment', reason='unknown_letter_form')
        if not self.uses_stage_l:
            concept = self.associations.get(key)
            if concept is not None:
                return dict(status='ok', concept=int(concept), match='exact',
                            distance=0)
            return dict(status='no_commitment', reason='raw_form_unseen')
        concept = self.associations.get(key)
        if concept is not None:
            return dict(status='ok', concept=int(concept), match='exact',
                        distance=0)
        if not self.allow_repair:
            return dict(status='no_commitment', reason='repair_disabled')
        if not self.associations:
            return dict(status='no_commitment', reason='empty_memory')
        by_distance = {}
        for stored_key, stored_concept in self.associations.items():
            if len(stored_key) != len(key):
                continue
            distance = sum(1 for a, b in zip(key, stored_key) if a != b)
            by_distance.setdefault(distance, set()).add(int(stored_concept))
        if not by_distance:
            return dict(status='no_commitment', reason='no_same_length_entry')
        minimum = min(by_distance)
        concepts = by_distance[minimum]
        if minimum == 0:
            if len(concepts) == 1:
                return dict(status='ok', concept=next(iter(concepts)),
                            match='exact', distance=0)
            return dict(status='no_commitment', reason='conflicting_entry')
        if minimum == 1:
            if len(concepts) == 1:
                return dict(status='ok', concept=next(iter(concepts)),
                            match='repaired', distance=1)
            return dict(status='no_commitment',
                        reason='ambiguous_nearest_concept')
        return dict(status='no_commitment', reason='insufficient_evidence')

    def journal(self):
        entries = []
        if self.uses_stage_l:
            for key, concept in sorted(self.associations.items()):
                entries.append(dict(sequence=[int(x) for x in key],
                                    concept=int(concept)))
        else:
            for key, concept in sorted(self.associations.items()):
                entries.append(dict(form_sha256=key[1],
                                    concept=int(concept)))
        return dict(
            version=JOURNAL_VERSION,
            representation=('letter_concepts' if self.uses_stage_l
                            else 'raw_string_sha256'),
            allow_repair=bool(self.allow_repair),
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
    def load(cls, path, letter_space=None, binder=None, allow_repair=True):
        payload = json.loads(Path(path).read_text(encoding='utf-8'))
        uses_stage_l = letter_space is not None and binder is not None
        expected = ('letter_concepts' if uses_stage_l
                    else 'raw_string_sha256')
        if payload.get('representation') != expected:
            raise ValueError(
                'word journal representation mismatch: '
                f"{payload.get('representation')!r} != {expected!r}")
        memory = cls(letter_space=letter_space, binder=binder,
                     allow_repair=allow_repair)
        memory.teaching_events = int(payload.get('teaching_events') or 0)
        memory.conflicts = list(payload.get('conflicts') or [])
        for item in payload.get('entries') or []:
            concept = int(item['concept'])
            if uses_stage_l:
                key = tuple(int(x) for x in item['sequence'])
            else:
                key = ('raw', str(item['form_sha256']))
            if key in memory.associations \
                    and memory.associations[key] != concept:
                raise ValueError('conflicting duplicate in word journal')
            memory.associations[key] = concept
        return memory


class WordRuntime:
    BLOCKS = ('W1_recall', 'W1_unseen', 'W2_variants', 'W3_noisy')

    def __init__(self, memory, w4_memory=None):
        self.memory = memory
        self.w4_memory = w4_memory

    def predict(self, public):
        predictions = {}
        for block in self.BLOCKS:
            predictions[block] = {
                item['id']: self.memory.predict(item['form'])
                for item in public.get(block, [])}
        if self.w4_memory is not None and 'W4_queries' in public:
            predictions['W4_queries'] = {
                item['id']: self.w4_memory.predict(item['form'])
                for item in public['W4_queries']}
        return predictions


def selfcheck():
    class TinySpace:
        forms = {'a': 0, 'A': 0, 't': 19, 'T': 19,
                 'c': 2, 'C': 2, 'h': 7, 'H': 7,
                 'm': 12, 'M': 12}

        def resolve(self, form):
            return self.forms.get(form)

    class TinyBinder:
        def resolve_sequence(self, space, forms):
            values = []
            for form in forms:
                value = space.resolve(form)
                if value is None:
                    return None
                values.append(value)
            return values

    space = TinySpace()
    binder = TinyBinder()
    memory = WordConceptMemory(space, binder)
    bound = memory.learn('cat', 0)
    exact = memory.predict('CAT')
    repaired = memory.predict('hat')
    memory.learn('hat', 1)
    ambiguous = memory.predict('tat')
    conflict = memory.learn('cat', 7)
    after_conflict = memory.predict('cat')
    no_repair = WordConceptMemory(space, binder, allow_repair=False)
    no_repair.learn('cat', 0)
    no_repair_prediction = no_repair.predict('hat')
    raw = WordConceptMemory()
    raw_bound = raw.learn('cat', 0)
    raw_exact = raw.predict('cat')
    raw_case = raw.predict('Cat')
    raw_conflict = raw.learn('cat', 3)
    checks = dict(
        learned_bound=bool(bound.get('status') == 'bound'
                           and bound.get('representation') == 'letter_concepts'),
        letter_concept_case_exact=bool(
            exact.get('status') == 'ok' and exact.get('concept') == 0
            and exact.get('match') == 'exact'),
        letter_concept_repair=bool(
            repaired.get('status') == 'ok' and repaired.get('concept') == 0
            and repaired.get('match') == 'repaired'),
        ambiguous_abstains=bool(ambiguous.get('status') == 'no_commitment'
                                and ambiguous.get('reason')
                                == 'ambiguous_nearest_concept'),
        conflict_fail_closed=bool(
            conflict.get('status') == 'conflict'
            and after_conflict.get('status') == 'ok'
            and after_conflict.get('concept') == 0),
        no_repair_ablation=bool(
            no_repair_prediction.get('status') == 'no_commitment'
            and no_repair_prediction.get('reason') == 'repair_disabled'),
        raw_bound=bool(raw_bound.get('status') == 'bound'
                       and raw_bound.get('representation')
                       == 'raw_string_sha256'),
        raw_control_exact=bool(
            raw_exact.get('status') == 'ok' and raw_exact.get('concept') == 0),
        raw_control_no_case_transfer=bool(
            raw_case.get('status') == 'no_commitment'),
        raw_conflict_fail_closed=bool(
            raw_conflict.get('status') == 'conflict'),
        journal_has_no_plaintext_forms=bool(
            'cat' not in str(memory.journal())
            and 'cat' not in str(raw.journal())),
    )
    return dict(checks=checks, all_ok=all(checks.values()))
