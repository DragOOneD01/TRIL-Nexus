"""NEXUS-167R12 bounded discovery runtime: generator / selector / verifier.

Controlled R12 pilot following NEXUS-168-AUDIT design:
- DECLARED PRIMITIVE BASIS: observable before/after inventory delta fields
  lose/increase/object/quantity. These are extracted from public states, not
  from lexical tokens; no target grammar or construction schema is stored.
- GENERATOR: generic positional alignment enumeration over the declared delta
  primitives (injective role-position assignments consistent with public
  experiences). It never contains lexemes or a target construction table.
- VERIFIER: independently replays each generated hypothesis against public
  before/after states; accepted only if it reproduces every observation.
- SELECTOR: candidate-local evidence reachability (128R1/128/126 pattern).
  The owner entry passes the frozen HRL Frontier selector; a compatibility
  selector is retained only for self-checks.
- ACQUISITION: unknown surface token -> no_commitment + evidence_need; a
  public before/after observation can acquire a new surface schema using the
  already-discovered role structure; conflict fails closed; retraction removes
  commitment; restored journal is cold-reloadable. No external LLM/network/
  training/external solver.
"""

import itertools
import json
from pathlib import Path


ROLES = ('lose', 'gain', 'object', 'quantity')
JOURNAL_VERSION = 'NEXUS-167R12'
EVIDENCE_NEED = ['before_after_inventories']


def extract_delta(before, after):
    """Extract declared observable delta primitives from public inventories."""
    if not isinstance(before, dict) or not isinstance(after, dict):
        return None
    entities = sorted(set(before) | set(after))
    decreases = []
    increases = []
    for entity in entities:
        before_row = before.get(entity) or {}
        after_row = after.get(entity) or {}
        if not isinstance(before_row, dict) or not isinstance(after_row, dict):
            return None
        for obj in sorted(set(before_row) | set(after_row)):
            b = before_row.get(obj, 0)
            a = after_row.get(obj, 0)
            if isinstance(b, bool) or isinstance(a, bool):
                return None
            if not isinstance(b, int) or not isinstance(a, int):
                return None
            diff = a - b
            if diff < 0:
                decreases.append((entity, obj, -diff))
            elif diff > 0:
                increases.append((entity, obj, diff))
    if len(decreases) != 1 or len(increases) != 1:
        return None
    le, lo, lq = decreases[0]
    ge, go, gq = increases[0]
    if le == ge or lo != go or lq != gq or lq <= 0:
        return None
    return dict(lose=le, gain=ge, object=lo, quantity=str(lq))


def apply_hypothesis(hypothesis, tokens):
    """Apply a positional hypothesis to tokens; only role positions are read."""
    if not isinstance(tokens, list):
        return dict(status='no_commitment', reason='invalid_tokens')
    if len(tokens) != int(hypothesis.get('length', -1)):
        return dict(status='no_commitment', reason='length_mismatch')
    for position, token in sorted(
            (int(pos), value)
            for pos, value in (hypothesis.get('open_tokens') or {}).items()):
        if position < 0 or position >= len(tokens) \
                or tokens[position] != token:
            return dict(status='no_commitment',
                        reason='unknown_surface_token',
                        evidence_need=list(EVIDENCE_NEED))
    roles = tuple(hypothesis.get('roles') or ROLES)
    role_positions = hypothesis.get('role_positions') or {}
    event = {}
    for role in roles:
        if role not in role_positions:
            return dict(status='no_commitment', reason='invalid_hypothesis')
        position = int(role_positions[role])
        if position < 0 or position >= len(tokens):
            return dict(status='no_commitment', reason='invalid_hypothesis')
        event[role] = tokens[position]
    return dict(status='ok', event=event)


class HypothesisGenerator:
    """Generic alignment enumeration over declared observable delta primitives."""

    def __init__(self, roles=ROLES):
        self.roles = tuple(roles)

    def generate(self, experiences):
        by_length = {}
        deltas = {}
        for exp in experiences:
            delta = extract_delta(exp.get('before'), exp.get('after'))
            if delta is None:
                continue
            tokens = exp.get('tokens')
            if not isinstance(tokens, list) or not tokens:
                continue
            length = len(tokens)
            if length < len(self.roles):
                continue
            by_length.setdefault(length, []).append(exp)
            deltas[exp['id']] = delta
        proposals = []
        enumeration_count = 0
        for length, exps in sorted(by_length.items()):
            positions = list(range(length))
            for perm in itertools.permutations(positions, len(self.roles)):
                enumeration_count += 1
                role_positions = dict(zip(self.roles, perm))
                consistent = True
                for exp in exps:
                    delta = deltas[exp['id']]
                    tokens = exp['tokens']
                    if any(tokens[role_positions[role]] != delta[role]
                           for role in self.roles):
                        consistent = False
                        break
                if not consistent:
                    continue
                role_set = set(perm)
                open_positions = [p for p in positions
                                  if p not in role_set]
                skeleton = tuple(exps[0]['tokens'][p]
                                 for p in open_positions)
                if any(tuple(exp['tokens'][p] for p in open_positions)
                       != skeleton for exp in exps):
                    continue
                proposals.append(dict(
                    length=length,
                    roles=list(self.roles),
                    role_positions=role_positions,
                    open_positions=open_positions,
                    open_tokens={str(p): skeleton[i]
                                 for i, p in enumerate(open_positions)},
                    cover_ids=sorted(exp['id'] for exp in exps)))
        return dict(
            proposals=proposals,
            enumeration_count=enumeration_count,
            generator_kind='generic_delta_role_position_enumeration',
            roles=list(self.roles),
            lengths=sorted(by_length),
            valid_experiences=len(deltas))


class ObservableVerifier:
    """Public before/after state replay verifier; no evaluator gold."""

    def verify(self, hypothesis, experiences):
        anchors = []
        failures = []
        target_length = int(hypothesis['length'])
        roles = tuple(hypothesis.get('roles') or ROLES)
        for exp in experiences:
            if len(exp.get('tokens') or []) != target_length:
                continue
            delta = extract_delta(exp.get('before'), exp.get('after'))
            if delta is None:
                failures.append([exp.get('id'), 'no_delta'])
                continue
            expected = {role: delta[role] for role in roles
                        if role in delta}
            applied = apply_hypothesis(hypothesis, exp['tokens'])
            if applied.get('status') == 'ok' \
                    and applied.get('event') == expected:
                anchors.append(exp['id'])
            else:
                failures.append([exp.get('id'), 'mismatch'])
        return dict(
            status='verified' if not failures and anchors else 'inconsistent',
            anchors=sorted(anchors), failures=failures)


def compatibility_select(candidate_infos, goal_ids, case_id=None):
    """Python fallback only for self-checks; owner run uses frozen HRL."""
    goal_set = set(goal_ids)
    counts = [len(set(info.get('anchors') or []) & goal_set)
              for info in candidate_infos]
    return dict(
        status=('COMPATIBILITY_ONLY' if counts else 'NO_CANDIDATES'),
        selected_index=None,
        reachable_counts=counts,
        max_count=max(counts) if counts else 0,
        tie=False,
        calls_delta=0,
        runs=[dict(candidate_index=info.get('candidate_index'),
                   reachable_goals=counts[i],
                   calls_delta=0)
              for i, info in enumerate(candidate_infos)],
        goal_count=len(goal_ids),
        selector_policy='compatibility_only_selfcheck')


class DiscoveryRuntime:
    def __init__(self, roles=ROLES):
        self.roles = tuple(roles)
        self.schemas = {}
        self.acquisitions = []
        self.conflicts = []
        self.retractions = []
        self.discovery_history = []
        self.last_discovery = None

    @staticmethod
    def _schema_key(length, open_tokens):
        return (int(length),
                tuple(sorted((int(k), str(v))
                             for k, v in open_tokens.items())))

    def _candidate_infos(self, candidates, experiences):
        infos = []
        for index, candidate in enumerate(candidates):
            hypothesis = candidate['hypothesis']
            length = int(hypothesis['length'])
            goals = [exp['id'] for exp in experiences
                     if len(exp.get('tokens') or []) == length]
            anchors = sorted(candidate['verification'].get('anchors') or [])
            relations = []
            for left in anchors:
                for right in anchors:
                    if left != right:
                        relations.append((left, right))
            infos.append(dict(
                candidate_index=index,
                ast=dict(hypothesis.get('role_positions') or {}),
                anchors=anchors,
                goals=goals,
                relations=sorted(set(relations))))
        return infos

    def _select_and_commit(self, candidates, experiences, selector,
                           selector_name, case_id):
        by_length = {}
        for candidate in candidates:
            by_length.setdefault(
                int(candidate['hypothesis']['length']), []).append(candidate)
        selections = {}
        selected_count = 0
        for length, length_candidates in sorted(by_length.items()):
            goals = [exp['id'] for exp in experiences
                     if len(exp.get('tokens') or []) == length]
            candidate_infos = self._candidate_infos(
                length_candidates, experiences)
            if selector is None:
                selection = compatibility_select(
                    candidate_infos, goals, case_id=f'{case_id}:L{length}')
            else:
                selection = selector(
                    candidate_infos, goals, f'{case_id}:L{length}')
            reachable = [int(value) for value in
                         (selection.get('reachable_counts') or [])]
            if len(reachable) != len(length_candidates):
                raise RuntimeError('selector reachable_counts length mismatch')
            goal_count = len(goals)
            full_indices = [index for index, count in
                            enumerate(reachable) if count == goal_count]
            if len(full_indices) == 1:
                status = 'selected_unique'
                chosen_index = full_indices[0]
            elif len(full_indices) > 1:
                status = 'compatible_set'
                chosen_index = None
            else:
                status = 'inconsistent'
                chosen_index = None
            selections[str(length)] = dict(
                status=status,
                selector_status=selection.get('status'),
                proposals_count=len(length_candidates),
                goal_count=goal_count,
                compatible_count=len(full_indices),
                reachable_counts=reachable,
                selector_policy=selection.get('selector_policy', selector_name),
                bfs_witness_counts=selection.get('bfs_witness_counts'),
                calls_delta=selection.get('calls_delta'))
            if status != 'selected_unique':
                continue
            chosen = length_candidates[chosen_index]
            hypothesis = chosen['hypothesis']
            key = self._schema_key(
                hypothesis['length'], hypothesis['open_tokens'])
            existing = self.schemas.get(key)
            if existing is not None and (
                    existing.get('role_positions') !=
                    hypothesis['role_positions']
                    or list(existing.get('roles') or ROLES) !=
                    list(hypothesis.get('roles') or ROLES)):
                self.conflicts.append(dict(
                    key=str(key), reason='conflicting_schema'))
            else:
                self.schemas[key] = dict(
                    length=int(hypothesis['length']),
                    roles=list(hypothesis.get('roles') or ROLES),
                    role_positions=dict(hypothesis['role_positions']),
                    open_positions=[int(p)
                                    for p in hypothesis['open_positions']],
                    open_tokens={str(p): str(v)
                                 for p, v in hypothesis['open_tokens'].items()},
                    evidence_ids=list(
                        chosen['verification'].get('anchors') or []),
                    source='discovered')
                selected_count += 1
        return dict(selections=selections, selected_count=selected_count)

    def discover(self, experiences, selector=None,
                 selector_name='compatibility_only', case_id='r12'):
        generator = HypothesisGenerator(self.roles)
        generated = generator.generate(experiences)
        proposals = generated['proposals']
        verifier = ObservableVerifier()
        candidates = [
            dict(candidate_index=index,
                 hypothesis=hypothesis,
                 verification=verifier.verify(hypothesis, experiences))
            for index, hypothesis in enumerate(proposals)]
        selection_report = self._select_and_commit(
            candidates, experiences, selector, selector_name, case_id)
        report = dict(
            phase='discover',
            case_id=case_id,
            generator_kind=generated['generator_kind'],
            generator_roles=list(self.roles),
            generator_enumeration_count=int(
                generated['enumeration_count']),
            generator_proposals=len(proposals),
            generator_valid_experiences=int(
                generated['valid_experiences']),
            generator_lengths=list(generated['lengths']),
            verifier_verified_candidates=sum(
                1 for candidate in candidates
                if candidate['verification']['status'] == 'verified'),
            verifier_inconsistent_candidates=sum(
                1 for candidate in candidates
                if candidate['verification']['status'] != 'verified'),
            verifier_anchor_total=sum(
                len(candidate['verification'].get('anchors') or [])
                for candidate in candidates),
            selector_kind=selector_name,
            selector_selections=selection_report['selections'],
            selected_schemas=int(selection_report['selected_count']),
            committed_schema_count=len(self.schemas))
        self.last_discovery = report
        self.discovery_history.append(report)
        return report

    def discover_fixed(self, candidate_specs, experiences, selector=None,
                       selector_name='compatibility_only',
                       case_id='r12_fixed'):
        """Selection-only baseline: fixed candidate maps, no generator."""
        by_length = {}
        for specs in candidate_specs:
            by_length.setdefault(int(specs['length']), []).append(specs)
        proposals = []
        for length, specs in sorted(by_length.items()):
            exps = [exp for exp in experiences
                    if len(exp.get('tokens') or []) == length]
            if not exps:
                continue
            first_tokens = exps[0]['tokens']
            for spec in specs:
                roles = list(spec.get('roles') or self.roles)
                if set(roles) != set(self.roles):
                    continue
                role_positions = {str(role): int(pos)
                                  for role, pos in
                                  (spec.get('role_positions') or {}).items()}
                if set(role_positions) != set(roles):
                    continue
                used = set(role_positions.values())
                open_positions = [p for p in range(length)
                                  if p not in used]
                proposals.append(dict(
                    length=length,
                    roles=roles,
                    role_positions=role_positions,
                    open_positions=open_positions,
                    open_tokens={str(p): str(first_tokens[p])
                                 for p in open_positions},
                    cover_ids=sorted(exp['id'] for exp in exps)))
        verifier = ObservableVerifier()
        candidates = [
            dict(candidate_index=index,
                 hypothesis=hypothesis,
                 verification=verifier.verify(hypothesis, experiences))
            for index, hypothesis in enumerate(proposals)]
        selection_report = self._select_and_commit(
            candidates, experiences, selector, selector_name, case_id)
        report = dict(
            phase='selection_only_fixed_candidates',
            case_id=case_id,
            generator_kind='fixed_candidate_list_baseline_only',
            generator_enumeration_count=0,
            fixed_candidate_count=len(candidate_specs),
            generator_proposals=len(proposals),
            generator_valid_experiences=sum(
                1 for exp in experiences
                if extract_delta(exp.get('before'),
                                 exp.get('after')) is not None),
            generator_lengths=sorted(by_length),
            verifier_verified_candidates=sum(
                1 for candidate in candidates
                if candidate['verification']['status'] == 'verified'),
            verifier_inconsistent_candidates=sum(
                1 for candidate in candidates
                if candidate['verification']['status'] != 'verified'),
            selector_kind=selector_name,
            selector_selections=selection_report['selections'],
            selected_schemas=int(selection_report['selected_count']),
            committed_schema_count=len(self.schemas))
        self.last_discovery = report
        self.discovery_history.append(report)
        return report

    def _find_schema(self, tokens):
        if not isinstance(tokens, list):
            return []
        matches = []
        for schema in self.schemas.values():
            if schema['length'] != len(tokens):
                continue
            if all(tokens[int(pos)] == value
                   for pos, value in schema['open_tokens'].items()):
                matches.append(schema)
        return matches

    def predict_sentence(self, tokens):
        matches = self._find_schema(tokens)
        if len(matches) == 1:
            return apply_hypothesis(matches[0], tokens)
        if len(matches) > 1:
            return dict(status='no_commitment', reason='ambiguous_schema',
                        evidence_need=list(EVIDENCE_NEED))
        same_length = [schema for schema in self.schemas.values()
                       if schema['length'] == len(tokens or [])]
        if same_length:
            return dict(status='no_commitment',
                        reason='unknown_surface_token',
                        evidence_need=list(EVIDENCE_NEED))
        return dict(status='no_commitment', reason='no_schema',
                    evidence_need=['discovery_experiences'])

    def equivalent(self, tokens_a, tokens_b):
        a = self.predict_sentence(tokens_a)
        b = self.predict_sentence(tokens_b)
        if a.get('status') != 'ok' or b.get('status') != 'ok':
            return dict(status='no_commitment',
                        reason='unresolved_paraphrase',
                        evidence_need=list(EVIDENCE_NEED))
        return dict(status='ok',
                    equivalent=bool(a['event'] == b['event']))

    def observe_acquire(self, tokens, before, after):
        delta = extract_delta(before, after)
        if delta is None:
            return dict(status='no_commitment',
                        reason='insufficient_or_ambiguous_observation',
                        evidence_need=['consistent_before_after_inventories'])
        if not isinstance(tokens, list) or not tokens:
            return dict(status='no_commitment', reason='invalid_tokens')
        length = len(tokens)
        direct = self._find_schema(tokens)
        if direct:
            signatures = set()
            for schema in direct:
                roles = tuple(schema.get('roles') or ROLES)
                expected = {role: delta[role] for role in roles
                            if role in delta}
                applied = apply_hypothesis(schema, tokens)
                if applied.get('status') == 'ok' \
                        and applied.get('event') == expected:
                    signatures.add(json.dumps(
                        [list(roles), schema['role_positions']],
                        sort_keys=True))
            if len(signatures) == 1:
                return dict(
                    status='consistent',
                    schema_key=str(self._schema_key(
                        direct[0]['length'], direct[0]['open_tokens'])))
            if len(signatures) > 1:
                return dict(status='no_commitment',
                            reason='ambiguous_existing_schema')
            conflict_key = self._schema_key(
                direct[0]['length'], direct[0]['open_tokens'])
            self.conflicts.append(dict(
                key=str(conflict_key),
                reason='observation_conflict'))
            return dict(status='conflict', reason='observation_conflict',
                        existing_role_positions=dict(
                            direct[0]['role_positions']))

        templates = []
        for schema in self.schemas.values():
            if schema['length'] != length:
                continue
            roles = list(schema.get('roles') or ROLES)
            role_positions = {str(role): int(pos)
                              for role, pos in
                              schema['role_positions'].items()}
            used = set(role_positions.values())
            open_positions = [p for p in range(length) if p not in used]
            candidate = dict(
                length=length,
                roles=roles,
                role_positions=role_positions,
                open_positions=open_positions,
                open_tokens={str(p): str(tokens[p])
                             for p in open_positions})
            expected = {role: delta[role] for role in roles
                        if role in delta}
            applied = apply_hypothesis(candidate, tokens)
            if applied.get('status') == 'ok' \
                    and applied.get('event') == expected:
                templates.append(candidate)
        unique = []
        seen = set()
        for candidate in templates:
            signature = json.dumps(
                [candidate['roles'], candidate['role_positions']],
                sort_keys=True)
            if signature not in seen:
                seen.add(signature)
                unique.append(candidate)
        if len(unique) > 1:
            return dict(status='no_commitment',
                        reason='ambiguous_role_template')
        if not unique:
            return dict(status='no_commitment',
                        reason='observation_incompatible_with_discovered_roles',
                        evidence_need=list(EVIDENCE_NEED))
        chosen = unique[0]
        key = self._schema_key(length, chosen['open_tokens'])
        existing = self.schemas.get(key)
        if existing is not None:
            return dict(status='conflict', reason='schema_key_conflict')
        roles = tuple(chosen['roles'])
        event = {role: delta[role] for role in roles if role in delta}
        self.schemas[key] = dict(
            length=int(length),
            roles=list(roles),
            role_positions=dict(chosen['role_positions']),
            open_positions=[int(p) for p in chosen['open_positions']],
            open_tokens={str(p): str(v)
                         for p, v in chosen['open_tokens'].items()},
            evidence_ids=['acquired_observation'],
            source='acquired_from_observation')
        self.acquisitions.append(dict(
            tokens=list(tokens), delta=dict(delta),
            schema_key=str(key), roles=list(roles),
            role_positions=dict(chosen['role_positions'])))
        return dict(status='acquired', schema_key=str(key),
                    event=event)

    def retract(self, tokens):
        matches = self._find_schema(tokens)
        if len(matches) != 1:
            return dict(
                status='no_commitment',
                reason=('no_matching_schema' if not matches
                        else 'ambiguous_schema'))
        schema = matches[0]
        key = self._schema_key(schema['length'], schema['open_tokens'])
        del self.schemas[key]
        self.retractions.append(dict(
            tokens=list(tokens), schema_key=str(key),
            roles=list(schema.get('roles') or ROLES),
            role_positions=dict(schema['role_positions']),
            reason='evidence_retraction'))
        return dict(status='retracted', schema_key=str(key))

    def journal(self):
        schemas = []
        for key, schema in sorted(self.schemas.items()):
            schemas.append(dict(
                length=int(schema['length']),
                roles=list(schema.get('roles') or ROLES),
                role_positions={str(role): int(pos)
                                for role, pos in
                                schema['role_positions'].items()},
                open_positions=[int(p)
                                for p in schema['open_positions']],
                open_tokens={str(p): str(v)
                             for p, v in schema['open_tokens'].items()},
                evidence_ids=list(schema['evidence_ids']),
                source=schema['source']))
        return dict(
            version=JOURNAL_VERSION,
            roles=list(self.roles),
            schemas=schemas,
            acquisitions=list(self.acquisitions),
            conflicts=list(self.conflicts),
            retractions=list(self.retractions),
            discovery_history=list(self.discovery_history),
            last_discovery=dict(self.last_discovery or {}))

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
            raise ValueError('R12 hypothesis journal version mismatch')
        roles = tuple(payload.get('roles') or ROLES)
        runtime = cls(roles=roles)
        for item in payload.get('schemas') or []:
            schema = dict(
                length=int(item['length']),
                roles=list(item.get('roles') or roles),
                role_positions={str(role): int(pos) for role, pos in
                                (item.get('role_positions') or {}).items()},
                open_positions=[int(p)
                                for p in (item.get('open_positions') or [])],
                open_tokens={str(p): str(v) for p, v in
                             (item.get('open_tokens') or {}).items()},
                evidence_ids=list(item.get('evidence_ids') or []),
                source=str(item.get('source') or 'loaded'))
            key = cls._schema_key(schema['length'], schema['open_tokens'])
            runtime.schemas[key] = schema
        runtime.acquisitions = list(payload.get('acquisitions') or [])
        runtime.conflicts = list(payload.get('conflicts') or [])
        runtime.retractions = list(payload.get('retractions') or [])
        runtime.discovery_history = list(
            payload.get('discovery_history') or [])
        runtime.last_discovery = payload.get('last_discovery')
        return runtime


def selfcheck():
    primary = [
        dict(id='e1', tokens=['nora', 'gave', 'milo', '5', 'apples'],
             before={'nora': {'apples': 8}, 'milo': {'apples': 2}},
             after={'nora': {'apples': 3}, 'milo': {'apples': 7}}),
        dict(id='e2', tokens=['lena', 'gave', 'otto', '3', 'books'],
             before={'lena': {'books': 4}, 'otto': {'books': 1}},
             after={'lena': {'books': 1}, 'otto': {'books': 4}}),
    ]
    paraphrase = [
        dict(id='p1', tokens=['milo', 'received', '5', 'apples', 'from',
                              'nora'],
             before={'nora': {'apples': 8}, 'milo': {'apples': 2}},
             after={'nora': {'apples': 3}, 'milo': {'apples': 7}}),
        dict(id='p2', tokens=['otto', 'received', '3', 'books', 'from',
                              'lena'],
             before={'lena': {'books': 4}, 'otto': {'books': 1}},
             after={'lena': {'books': 1}, 'otto': {'books': 4}}),
    ]
    runtime = DiscoveryRuntime()
    report = runtime.discover(primary, case_id='selfcheck_primary')
    para_report = runtime.discover(
        paraphrase, case_id='selfcheck_paraphrase')
    pred = runtime.predict_sentence(
        ['pia', 'gave', 'taro', '2', 'shells'])
    para = runtime.predict_sentence(
        ['taro', 'received', '2', 'shells', 'from', 'pia'])
    equiv_pos = runtime.equivalent(
        ['pia', 'gave', 'taro', '2', 'shells'],
        ['taro', 'received', '2', 'shells', 'from', 'pia'])
    equiv_neg = runtime.equivalent(
        ['pia', 'gave', 'taro', '2', 'shells'],
        ['taro', 'received', '3', 'shells', 'from', 'pia'])
    unknown = runtime.predict_sentence(
        ['pia', 'daxed', 'taro', '2', 'shells'])
    acquired = runtime.observe_acquire(
        ['pia', 'daxed', 'taro', '2', 'shells'],
        {'pia': {'shells': 5}, 'taro': {'shells': 1}},
        {'pia': {'shells': 3}, 'taro': {'shells': 3}})
    reuse = runtime.predict_sentence(
        ['nina', 'daxed', 'ben', '4', 'candies'])
    conflict = runtime.observe_acquire(
        ['pia', 'daxed', 'taro', '2', 'shells'],
        {'pia': {'shells': 8}, 'taro': {'shells': 1},
         'zoe': {'shells': 0}},
        {'pia': {'shells': 6}, 'taro': {'shells': 1},
         'zoe': {'shells': 2}})
    after_conflict = runtime.predict_sentence(
        ['pia', 'daxed', 'taro', '2', 'shells'])
    retracted = runtime.retract(
        ['pia', 'daxed', 'taro', '2', 'shells'])
    after_retract = runtime.predict_sentence(
        ['pia', 'daxed', 'taro', '2', 'shells'])
    restored = runtime.observe_acquire(
        ['pia', 'daxed', 'taro', '2', 'shells'],
        {'pia': {'shells': 5}, 'taro': {'shells': 1}},
        {'pia': {'shells': 3}, 'taro': {'shells': 3}})
    after_restore = runtime.predict_sentence(
        ['pia', 'daxed', 'taro', '2', 'shells'])
    insufficient = runtime.observe_acquire(
        ['pia', 'daxed', 'taro', '2', 'shells'],
        {'pia': {'shells': 5}}, {'pia': {'shells': 5}})
    checks = dict(
        generator_enumeration=bool(report['generator_enumeration_count'] > 0
                                   and report['generator_proposals'] >= 1),
        selector_selected_primary=bool(report['selected_schemas'] == 1),
        selector_selected_paraphrase=bool(
            para_report['selected_schemas'] == 1),
        verifier_consistency=bool(
            report['verifier_verified_candidates'] >= 1
            and report['verifier_inconsistent_candidates'] >= 0),
        heldout_event=bool(
            pred.get('status') == 'ok'
            and pred.get('event') == dict(
                lose='pia', gain='taro', object='shells', quantity='2')),
        paraphrase_event=bool(
            para.get('status') == 'ok'
            and para.get('event') == dict(
                lose='pia', gain='taro', object='shells', quantity='2')),
        paraphrase_equivalence=bool(
            equiv_pos.get('status') == 'ok'
            and equiv_pos.get('equivalent') is True
            and equiv_neg.get('status') == 'ok'
            and equiv_neg.get('equivalent') is False),
        unknown_evidence_need=bool(
            unknown.get('status') == 'no_commitment'
            and unknown.get('reason') == 'unknown_surface_token'
            and unknown.get('evidence_need')),
        acquisition=bool(acquired.get('status') == 'acquired'),
        reuse_after_acquisition=bool(
            reuse.get('status') == 'ok'
            and reuse.get('event') == dict(
                lose='nina', gain='ben', object='candies', quantity='4')),
        conflict_fail_closed=bool(
            conflict.get('status') == 'conflict'
            and after_conflict.get('status') == 'ok'
            and after_conflict.get('event') == dict(
                lose='pia', gain='taro', object='shells', quantity='2')),
        retraction=bool(
            retracted.get('status') == 'retracted'
            and after_retract.get('status') == 'no_commitment'
            and after_retract.get('evidence_need')),
        restore=bool(
            restored.get('status') == 'acquired'
            and after_restore.get('status') == 'ok'
            and after_restore.get('event') == dict(
                lose='pia', gain='taro', object='shells', quantity='2')),
        insufficient_fail_closed=bool(
            insufficient.get('status') == 'no_commitment'),
    )
    return dict(checks=checks, all_ok=all(checks.values()))
