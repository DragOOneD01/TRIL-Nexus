"""Adapters from learned occurrence bindings to the frozen native contracts."""

import hashlib
import importlib.util
import json
from pathlib import Path
import sys

import torch


ROOT = Path(__file__).resolve().parents[1]
E = ROOT / 'NEXUS-083R2-E'
FIT_SHA = 'b7c170327e19af44e356b8fc37c08b3b535d5fbe515cd10c555859e552f92d7d'
sys.path[1:1] = [str(E), str(ROOT)]
import alignment
import native_bridge
import nexus021r1


def module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    instance = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(instance)
    return instance


def aliases(tokens, candidate):
    indices = [*candidate['query'][:2], *(p for edge in candidate['edges'] for p in edge)]
    return alignment.alias_map(tokens, indices)


class Native:
    def __init__(self, device):
        torch.set_num_threads(2)
        self.parent = module('nexus085_parent', ROOT / 'NEXUS-078/native.py')
        self.capture = module('nexus085_capture', ROOT / 'NEXUS-083R2-D/runtime_inputs/observations.py')
        self.engine = self.parent.Engine(device)
        self.rt = self.engine.rt
        self.bank = {}
        self.repairs = {}
        self.dispatch = {}

    def observe(self, rows):
        return [record for start in range(0, len(rows), 8) for record in
                self.capture.extract(self.engine.academy, [row['text'] for row in rows[start:start+8]])]

    @staticmethod
    def context(record, start, end):
        return record['contextual'][start:end].mean(0).tolist()

    @staticmethod
    def similarity(record, start, end, op):
        value = record['contextual'][start:end].mean(0)
        cues = torch.tensor(op['context_cues'], dtype=value.dtype)
        return float(torch.nn.functional.cosine_similarity(cues, value.unsqueeze(0)).max())

    def agenda(self, training):
        if training not in self.dispatch:
            names = ('straight', 'reverse') if training else ('bind',)
            catalog = [(name, ('input',), 'candidate') for name in names]
            catalog.append(('frontier', ('candidate',), 'observation'))
            ready, ids, goal, edges, size = nexus021r1.graph(
                catalog, {'input': True}, set(), 'observation', 85023)
            predictions, calls = self.engine.core.composer.paths(
                edges, [ids[row[0]] for row in ready], goal, size, '085-grounding-agenda')
            ordered = sorted((p['distance'], names.index(row[0]))
                             for row, p in zip(ready, predictions, strict=True)
                             if 0 < p['distance'] < self.rt.r9.r7.UNREACH)
            self.dispatch[training] = dict(order=[i for _, i in ordered], native_distances=predictions,
                                           controller_calls=calls)
        return self.dispatch[training]

    def slots(self, pairs):
        missing = [pair for pair in pairs if pair not in self.bank]
        self.bank.update(native_bridge.native_bank(self.rt, missing))
        return torch.stack([self.bank[pair] for pair in pairs])

    def native_repair(self, pairs, start, distance):
        """Verify a positive native execution against typed, externally supplied premises."""
        key = (tuple(pairs), start, distance)
        if key not in self.repairs:
            r, rt = self.rt.r9, self.rt
            typed = tuple(('R', a, b) for a, b in pairs)
            job = r.Input('085-verified-occurrences', typed, tuple(pairs), start,
                          (('R', 'forward'),) * distance, start, 'mixed', r.N, 'base')
            models = rt.models
            initial, _ = r.initial(models['core'], [job], 'clean', rt.a.seed, rt.d, rt.a.batch)
            repaired = r.repair(models['core'], models['verifier'], [job], initial,
                                'top4', 2, rt.vth, rt.d, rt.a.batch)[0]
            path = [start, *(r.SYMBOLS[i] for i in repaired['trace'])]
            self.repairs[key] = dict(path=path, initial=initial[0], repair=repaired,
                                     valid=len(path) == distance + 1 and
                                     all(edge in pairs for edge in zip(path, path[1:])))
        return self.repairs[key]

    def execute(self, tokens, candidate, verify=True):
        scope = aliases(tokens, candidate)
        pairs = [alignment.translated_aliases(tokens, scope, edge) for edge in candidate['edges']]
        vectors = self.slots(pairs)
        binding = native_bridge.binding_evidence(self.rt, tokens, [(candidate, scope, 0.)])
        result, trace = native_bridge.execute(self.rt, tokens, candidate, scope, vectors)
        trace['binding_007'] = binding
        if verify and result['status'] == 'ANSWER':
            start, goal = trace['query']
            repaired = self.native_repair(pairs, start, result['distance'])
            trace['verification'] = repaired
            if not repaired['valid'] or repaired['path'][-1] != goal:
                trace['uncertified_native_outcome'] = result
                result = dict(status='UNRESOLVED', distance=None)
        return result, trace

    def corroborate(self, row, endpoint_names):
        """One witness, with the three unused 012R6 observation slots explicitly unobserved."""
        epi = self.parent.epistemic
        expected = row['witness']['distance']
        expected_code = 0 if expected is None else expected
        relation = row['kind'] == 'relation'
        scene, witness = row['witness']['edges'], row['witness']['query']
        names = sorted({n for pair in [*scene, witness, endpoint_names] for n in pair})
        position = names.index
        frame = [position(n) for n in endpoint_names]
        candidates = [frame, frame[::-1]]
        agenda = self.agenda(True)
        evidence, codes = {}, [epi.ABSTAIN, epi.ABSTAIN]
        for i in agenda['order']:
            oriented = candidates[i]
            edges = [oriented] if relation else [[position(a), position(b)] for a, b in scene]
            query = [position(n) for n in witness] if relation else oriented
            candidate = dict(edges=edges, query=[*query, 2], complete=True)
            result, trace = self.execute(names, candidate)
            if result['status'] != 'UNRESOLVED':
                codes[i] = result['distance'] or 0
            evidence[i] = dict(candidate=candidate, outcome=result, native=trace)
        public = dict(n=[.5]*3, b=[.5]*3, preds=[i & 1 for i in range(8)],
                      wp=[[codes[i & 1] for i in range(8)]] + [[epi.ABSTAIN]*8 for _ in range(3)],
                      cards=[dict(certified=True, accuracy=1.)] +
                            [dict(certified=False, accuracy=.5) for _ in range(3)])
        observed = {0: expected_code}
        compatible = epi.allowed(public, observed)
        weights = epi.neural(self.engine.verifier, public, observed, self.rt.d)
        winner = epi.consensus(public, compatible)
        declared = 0 if list(endpoint_names) == row['arguments'] else 1
        accepted = winner == declared and codes[declared] == expected_code
        return accepted, dict(agenda=agenda, variants=evidence, compatible=compatible, posterior=weights,
                              winner=winner, declared=declared, expected_witness=expected)

    def baseline_model(self):
        path = E / 'runs/study-v1/frozen_alignment.pt'
        receipt = json.loads(path.with_name('summary.json').read_bytes())
        if (receipt['status'] != 'FROZEN_STUDY_AFFINE_FIT' or receipt['parent_integrity'] != 'UNCHANGED'
                or receipt['artifact_sha256'] != FIT_SHA
                or hashlib.sha256(path.read_bytes()).hexdigest() != FIT_SHA):
            raise ValueError('Phase E frozen fit mismatch')
        return torch.load(path, map_location='cpu', weights_only=True)

    def baseline(self, record, model):
        tokens = record['tokens']
        projection = model['projections']['contextual']
        options = alignment.proposal(record, model['discovery']['contextual'], 'contextual')
        if not options:
            return dict(candidates=[], selected=None, native=None, trace=None)
        slots = []
        for option, scope, _ in options:
            feats = [alignment.slot_features(record, projection['channel'], edge,
                                             alignment.translated_aliases(tokens, scope, edge),
                                             projection['variant']) for edge in option['edges']]
            slots.append(alignment.apply(projection['fit'], torch.stack(feats)))
        evidence = native_bridge.binding_evidence(self.rt, tokens, options)
        support = native_bridge.slot_evidence(self.rt, tokens, options, slots)
        i = max(range(len(options)), key=lambda j: options[j][2] + .1*evidence[j] + .1*support[j])
        result, trace = native_bridge.execute(self.rt, tokens, options[i][0], options[i][1], slots[i])
        return dict(candidates=[o[0] for o in options], selected=i, native=result, trace=trace)
