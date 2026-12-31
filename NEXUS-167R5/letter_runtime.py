"""NEXUS-167R5 explicit LetterConcept runtime (Stage L only).

No external alias adapter, no neural encoder, no LLM. The runtime owns:
- LetterConceptSpace: 26 explicit orthogonal letter prototypes + associative
  form->concept journal with conflict/consistent/unknown fail-closed handling;
- PositionBinder: typed position<->letter-concept binding;
- OrderComposer: copy/reverse/rotate/permute/order-discrimination;
- OrthographicMemory: teach/recall/cold-reload journal + evidence-sufficient
  reconstruction and verify/repair with explicit no-commitment on ambiguity.

Runtime receives only public exam inputs; expected answers/grader live in
exams167r5.py and are never passed to runtime methods.
"""

import hashlib
import json
from pathlib import Path

LETTERS = 'abcdefghijklmnopqrstuvwxyz'
CONCEPT_INDEX = {letter: index for index, letter in enumerate(LETTERS)}
CONCEPT_SYMBOL = {index: letter for letter, index in CONCEPT_INDEX.items()}


class LetterConceptSpace:
    def __init__(self):
        self.prototypes = [
            tuple(1.0 if i == j else 0.0 for j in range(len(LETTERS)))
            for i in range(len(LETTERS))]
        self.forms = {}
        self.conflicts = []
        self.acquisition_log = []

    def concept_vector(self, concept):
        return self.prototypes[concept]

    def acquire(self, form, concept):
        if not isinstance(form, str) or len(form) != 1:
            return dict(status='invalid_form')
        if not isinstance(concept, int) or not 0 <= concept < len(LETTERS):
            return dict(status='invalid_concept')
        existing = self.forms.get(form)
        if existing is not None and existing != concept:
            self.conflicts.append(dict(
                form_sha256=hashlib.sha256(form.encode('utf-8')).hexdigest(),
                existing=existing, proposed=concept))
            result = dict(status='conflict', existing_target=existing,
                          proposed_target=concept)
        elif existing == concept:
            result = dict(status='consistent', target=concept)
        else:
            self.forms[form] = concept
            result = dict(status='bound', target=concept)
        self.acquisition_log.append(dict(form_sha256=hashlib.sha256(
            form.encode('utf-8')).hexdigest(), status=result['status']))
        return result

    def resolve(self, form):
        return self.forms.get(form)

    def journal(self):
        return dict(
            version='NEXUS-167R5',
            concepts=list(LETTERS),
            prototypes=[list(row) for row in self.prototypes],
            forms=dict(self.forms),
            conflicts=list(self.conflicts),
            acquisition_count=len(self.acquisition_log))

    def save(self, path):
        path = Path(path)
        with path.open('x', encoding='utf-8', newline='\n') as stream:
            json.dump(self.journal(), stream, indent=2, ensure_ascii=True,
                      sort_keys=True)
            stream.write('\n')

    @classmethod
    def load(cls, path):
        payload = json.loads(Path(path).read_text(encoding='utf-8'))
        space = cls()
        space.forms = {str(k): int(v) for k, v in
                       (payload.get('forms') or {}).items()}
        space.conflicts = list(payload.get('conflicts') or [])
        space.prototypes = [tuple(float(x) for x in row)
                            for row in payload.get('prototypes') or
                            space.prototypes]
        return space


class PositionBinder:
    def resolve_sequence(self, space, forms):
        concepts = []
        for form in forms:
            concept = space.resolve(form)
            if concept is None:
                return None
            concepts.append(concept)
        return concepts

    def positions_of(self, space, forms, query_form):
        concepts = self.resolve_sequence(space, forms)
        query = space.resolve(query_form)
        if concepts is None or query is None:
            return dict(status='no_commitment', reason='unknown_form')
        positions = [index + 1 for index, concept in enumerate(concepts)
                     if concept == query]
        return dict(status='ok', positions=positions)

    def letter_at(self, space, forms, position):
        concepts = self.resolve_sequence(space, forms)
        if concepts is None:
            return dict(status='no_commitment', reason='unknown_form')
        if not isinstance(position, int) or position < 1 or position > len(concepts):
            return dict(status='no_commitment', reason='position_out_of_range')
        return dict(status='ok', concept=concepts[position - 1])


class OrderComposer:
    def compose(self, space, forms, operation, parameter=None):
        concepts = PositionBinder().resolve_sequence(space, forms)
        if concepts is None:
            return dict(status='no_commitment', reason='unknown_form')
        if operation == 'copy':
            result = list(concepts)
        elif operation == 'reverse':
            result = list(reversed(concepts))
        elif operation in ('rotate_left', 'rotate_right'):
            if not isinstance(parameter, int) or len(concepts) == 0:
                return dict(status='no_commitment', reason='invalid_rotation')
            shift = parameter % len(concepts)
            result = (concepts[shift:] + concepts[:shift]
                      if operation == 'rotate_left'
                      else concepts[-shift:] + concepts[:-shift]
                      if shift else list(concepts))
        elif operation == 'permute':
            if (not isinstance(parameter, list)
                    or sorted(parameter) != list(range(len(concepts)))):
                return dict(status='no_commitment', reason='invalid_permutation')
            result = [concepts[index] for index in parameter]
        else:
            return dict(status='no_commitment', reason='unknown_operation')
        return dict(status='ok', sequence=result)

    def same_order(self, space, forms_a, forms_b):
        a = PositionBinder().resolve_sequence(space, forms_a)
        b = PositionBinder().resolve_sequence(space, forms_b)
        if a is None or b is None:
            return dict(status='no_commitment', reason='unknown_form')
        return dict(status='ok', same_order=(a == b))


class OrthographicMemory:
    def __init__(self):
        self.records = {}

    def teach(self, seq_id, space, forms):
        concepts = PositionBinder().resolve_sequence(space, forms)
        if concepts is None:
            return dict(status='no_commitment', reason='unknown_form')
        self.records[str(seq_id)] = tuple(concepts)
        return dict(status='ok', sequence=list(concepts))

    def recall(self, seq_id):
        value = self.records.get(str(seq_id))
        if value is None:
            return dict(status='no_commitment', reason='memory_absent')
        return dict(status='ok', sequence=list(value))

    def reconstruct(self, space, partial, candidates):
        binder = PositionBinder()
        observed = []
        for item in partial:
            if item is None:
                observed.append(None)
            else:
                concept = space.resolve(item)
                if concept is None:
                    return dict(status='no_commitment', reason='unknown_form')
                observed.append(concept)
        resolved_candidates = []
        for candidate in candidates:
            concepts = binder.resolve_sequence(space, candidate)
            if concepts is None:
                return dict(status='no_commitment', reason='unknown_candidate_form')
            resolved_candidates.append(concepts)
        matches = []
        for concepts in resolved_candidates:
            if len(concepts) != len(observed):
                continue
            if all(known is None or concepts[index] == known
                   for index, known in enumerate(observed)):
                matches.append(concepts)
        unique = []
        for match in matches:
            if match not in unique:
                unique.append(match)
        if len(unique) == 1:
            return dict(status='ok', sequence=list(unique[0]))
        if len(unique) > 1:
            return dict(status='no_commitment', reason='ambiguous_candidates')
        return dict(status='no_commitment', reason='no_matching_candidate')

    def verify_repair(self, space, observed_forms, candidates):
        binder = PositionBinder()
        observed = binder.resolve_sequence(space, observed_forms)
        if observed is None:
            return dict(status='no_commitment', reason='unknown_form')
        resolved = []
        for candidate in candidates:
            concepts = binder.resolve_sequence(space, candidate)
            if concepts is None:
                return dict(status='no_commitment', reason='unknown_candidate_form')
            resolved.append(concepts)
        distances = []
        for concepts in resolved:
            if len(concepts) != len(observed):
                continue
            distance = sum(1 for a, b in zip(observed, concepts) if a != b)
            distances.append((distance, concepts))
        if not distances:
            return dict(status='no_commitment', reason='no_matching_candidate')
        exact = [concepts for distance, concepts in distances if distance == 0]
        unique_exact = []
        for item in exact:
            if item not in unique_exact:
                unique_exact.append(item)
        if len(unique_exact) == 1:
            return dict(status='ok', verification='valid',
                        sequence=list(unique_exact[0]))
        if len(unique_exact) > 1:
            return dict(status='no_commitment', reason='ambiguous_exact_candidates')
        minimum = min(distance for distance, _ in distances)
        nearest = []
        for distance, concepts in distances:
            if distance == minimum and concepts not in nearest:
                nearest.append(concepts)
        if minimum == 1 and len(nearest) == 1:
            return dict(status='ok', verification='repaired',
                        sequence=list(nearest[0]))
        if len(nearest) > 1:
            return dict(status='no_commitment', reason='ambiguous_repair')
        return dict(status='no_commitment', reason='insufficient_evidence')

    def journal(self):
        return dict(
            version='NEXUS-167R5',
            records={key: list(value) for key, value in self.records.items()})

    def save(self, path):
        path = Path(path)
        with path.open('x', encoding='utf-8', newline='\n') as stream:
            json.dump(self.journal(), stream, indent=2, ensure_ascii=True,
                      sort_keys=True)
            stream.write('\n')

    @classmethod
    def load(cls, path):
        payload = json.loads(Path(path).read_text(encoding='utf-8'))
        memory = cls()
        memory.records = {str(k): tuple(int(x) for x in v)
                          for k, v in (payload.get('records') or {}).items()}
        return memory


class LetterRuntime:
    def __init__(self, space, binder, composer, memory):
        self.space = space
        self.binder = binder
        self.composer = composer
        self.memory = memory

    def predict(self, public):
        predictions = {}
        for item in public.get('L1_identity', []):
            concept = self.space.resolve(item['form'])
            predictions[item['id']] = (
                dict(status='ok', concept=concept) if concept is not None
                else dict(status='no_commitment'))
        for item in public.get('L1_unknown', []):
            concept = self.space.resolve(item['form'])
            predictions[item['id']] = (
                dict(status='ok', concept=concept) if concept is not None
                else dict(status='no_commitment'))
        for item in public.get('L1_discrimination', []):
            a = self.space.resolve(item['form_a'])
            b = self.space.resolve(item['form_b'])
            predictions[item['id']] = (
                dict(status='ok', same=(a == b))
                if a is not None and b is not None
                else dict(status='no_commitment'))
        l2 = {}
        for item in public.get('L2_binding', []):
            if item['type'] == 'positions_of':
                l2[item['id']] = self.binder.positions_of(
                    self.space, item['sequence'], item['query_form'])
            else:
                l2[item['id']] = self.binder.letter_at(
                    self.space, item['sequence'], item['position'])
        predictions['L2_binding'] = l2
        l3 = {}
        for item in public.get('L3_composition', []):
            if item['type'] == 'compose':
                l3[item['id']] = self.composer.compose(
                    self.space, item['sequence'], item['operation'],
                    item.get('parameter'))
            else:
                l3[item['id']] = self.composer.same_order(
                    self.space, item['a'], item['b'])
        predictions['L3_composition'] = l3
        l4 = {'recall': {}, 'reconstruct': {}, 'verify_repair': {}}
        for item in public.get('L4_memory', {}).get('recall', []):
            l4['recall'][item['id']] = self.memory.recall(item['seq_id'])
        for item in public.get('L4_memory', {}).get('reconstruct', []):
            l4['reconstruct'][item['id']] = self.memory.reconstruct(
                self.space, item['partial'], item['candidates'])
        for item in public.get('L4_memory', {}).get('verify_repair', []):
            l4['verify_repair'][item['id']] = self.memory.verify_repair(
                self.space, item['observed'], item['candidates'])
        predictions['L4_memory'] = l4
        return predictions


def selfcheck():
    space = LetterConceptSpace()
    space.acquire('a', 0)
    space.acquire('A', 0)
    conflict = space.acquire('a', 1)
    space.acquire('t', 19)
    binder = PositionBinder()
    composer = OrderComposer()
    memory = OrthographicMemory()
    runtime = LetterRuntime(space, binder, composer, memory)
    taught = memory.teach('m1', space, ['a', 't'])
    predictions = runtime.predict(dict(
        L1_identity=[dict(id='i1', form='A')],
        L1_discrimination=[dict(id='d1', form_a='a', form_b='A')],
        L2_binding=[dict(id='b1', type='positions_of',
                         sequence=['a', 't'], query_form='t')],
        L3_composition=[dict(id='c1', type='compose',
                             sequence=['a', 't'], operation='reverse')],
        L4_memory=dict(
            recall=[dict(id='r1', seq_id='m1')],
            reconstruct=[dict(id='q1', partial=['a', None],
                              candidates=[['a', 't'], ['a', 'g']])],
            verify_repair=[dict(id='v1', observed=['a', 't'],
                                candidates=[['a', 't'], ['a', 'g']])])))
    checks = dict(
        association_resolved=bool(predictions['i1'] ==
                                  dict(status='ok', concept=0)),
        discrimination_case=bool(predictions['d1'] ==
                                 dict(status='ok', same=True)),
        conflict_fail_closed=bool(conflict.get('status') == 'conflict'
                                  and space.resolve('a') == 0),
        position_binding=bool(predictions['b1'] ==
                              dict(status='ok', positions=[2])),
        composition=bool(predictions['c1'] ==
                         dict(status='ok', sequence=[19, 0])),
        memory_recall=bool(predictions['L4_memory']['recall']['r1']
                           ['status'] == 'ok'),
        reconstruction=bool(
            predictions['L4_memory']['reconstruct']['q1']
            == dict(status='ok', sequence=[0, 19])),
        verify=bool(predictions['L4_memory']['verify_repair']['v1']
                    == dict(status='ok', verification='valid',
                            sequence=[0, 19])),
        taught=bool(taught.get('status') == 'ok'),
    )
    return dict(checks=checks, all_ok=all(checks.values()))
