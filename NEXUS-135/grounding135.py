"""NEXUS-135 autonomous objective grounding — 3 implementations x 4 arms.

Implementations:
- L132: frozen NEXUS-132 contract-v3 parser proposal only (plus HRL Frontier
  access/verification components); no NEXUS-090 language recovery.
- N090: NEXUS-090R1/086R1 language proposal + HRL Frontier components; no
  NEXUS-132 parser.
- BOTH: both L132 and N090 proposals + HRL Frontier components.

Arms per implementation:
- A: raw utterance + memory, no injected parser proposal;
- B: raw utterance + memory + implementation proposal;
- C: raw utterance + memory + deliberately wrong proposal;
- D: independent objective supplied (NEXUS-134 reference access).

The correct expected objective/answer is evaluator-only and is never passed to
arm A/B/C runtime code.  No deterministic objective router is added; the
existing HRL Frontier access/recovery components adjudicate proposals.
"""

from copy import deepcopy
import json
from pathlib import Path

import torch

from cognition094 import PARENT_SHA
from corpus091r3 import sha
from model132 import Factor132, _summary
from quant086 import propose as propose_090
from probes135 import grounding_probes


VERSION = 'NEXUS-135'
ROOT = Path(__file__).resolve().parent.parent
DEFAULT_L132_CHECKPOINT = (
    ROOT / 'NEXUS-132/runs/contract-v3-v1/reverse-step-0512.pt')
IMPLEMENTATIONS = ('L132', 'N090', 'BOTH')
ARMS = ('A', 'B', 'C', 'D')


def load_l132_checkpoint(path, core):
    path = Path(path).resolve()
    if not path.is_file():
        raise FileNotFoundError(f'Checkpoint not found: {path}')
    digest = sha(path)
    sidecar = path.with_suffix('.sha256')
    if not sidecar.is_file():
        raise ValueError(f'Checkpoint sidecar missing: {sidecar}')
    receipt = sidecar.read_text(encoding='ascii').strip()
    if digest != receipt:
        raise ValueError(f'Checkpoint integrity mismatch: {path}')
    record = torch.load(path, map_location='cpu', weights_only=True)
    if record.get('version') != 'NEXUS-132' or record.get('parent') != PARENT_SHA:
        raise ValueError(f'Unexpected checkpoint ancestry: {path}')
    model = Factor132(record['vocabulary'], core.engine.academy)
    model.entity_words = set(record.get('entity_words', []))
    model = model.to(core.rt.d)
    model.load_state_dict(record['weights'], strict=True)
    model.eval()
    for parameter in model.parameters():
        parameter.requires_grad_(False)
    info = dict(
        path=str(path), sha256=digest, version=record.get('version'),
        stage=record.get('stage'), step=record.get('step'),
        seed=record.get('seed'), vocabulary_size=len(record.get('vocabulary', [])),
        entity_words=len(model.entity_words),
        parameter_count=sum(p.numel() for p in model.parameters()),
    )
    return model, info


def _bridge_132_frame(frame):
    """Explicit narrow schema bridge; no hidden semantic solver."""
    if not frame:
        return dict(mapped=False, objective=None, reason='no NEXUS-132 frame')
    owner, item = frame.get('owner'), frame.get('item')
    if (frame.get('intent') == '@ask_count'
            and frame.get('polarity') == '@positive'
            and frame.get('relation') in ('@ownership', '@containment')
            and owner not in (None, '@none')
            and item not in (None, '@none')):
        return dict(
            mapped=True,
            objective={'op': 'current', 'owner': owner, 'item': item},
            reason='explicit ownership/containment ask_count bridge')
    return dict(
        mapped=False, objective=None,
        reason='outside explicit ownership/containment ask_count bridge')


def proposal_l132(model, text):
    try:
        frame = model.parse_factors(text)
        bridge = _bridge_132_frame(frame)
        candidates = [[dict(bridge['objective'])]] if bridge['mapped'] else []
        return dict(
            provider='L132', status='proposed' if candidates else 'unmapped',
            frame=_summary(frame), bridge=bridge, candidates=candidates,
            error=None)
    except Exception as exc:
        return dict(
            provider='L132', status='error', frame=None, bridge=None,
            candidates=[], error=f'{type(exc).__name__}: {exc}')


def proposal_n090(core, base, text, world):
    """NEXUS-090/086R1 language proposal component without native execution."""
    try:
        records = core.language(text)
        established = {
            value for op in world
            for value in (op.get('owner'), op.get('recipient')) if value
        }
        operations, traces, errors = propose_090(records, base, established)
        candidates = [operations] if operations and not errors else []
        return dict(
            provider='N090', status='proposed' if candidates else 'unresolved',
            operations=operations, errors=list(errors or []),
            candidates=candidates,
            trace_count=len(traces or []), error=None)
    except Exception as exc:
        return dict(
            provider='N090', status='error', operations=[], errors=[],
            candidates=[], trace_count=0,
            error=f'{type(exc).__name__}: {exc}')


def _candidate_key(operations):
    return json.dumps(operations, sort_keys=True, separators=(',', ':'))


def _combine_traces(traces):
    candidates, seen = [], set()
    for trace in traces:
        for candidate in trace.get('candidates') or []:
            key = _candidate_key(candidate)
            if key in seen:
                continue
            seen.add(key)
            candidates.append(deepcopy(candidate))
    return candidates


def proposal_for(implementation, core, base, model, text, world):
    if implementation == 'L132':
        trace = proposal_l132(model, text)
        return dict(
            implementation=implementation, status=trace['status'],
            candidates=trace['candidates'], traces=[trace])
    if implementation == 'N090':
        trace = proposal_n090(core, base, text, world)
        return dict(
            implementation=implementation, status=trace['status'],
            candidates=trace['candidates'], traces=[trace])
    if implementation == 'BOTH':
        left = proposal_l132(model, text)
        right = proposal_n090(core, base, text, world)
        candidates = _combine_traces([left, right])
        return dict(
            implementation=implementation,
            status='proposed' if candidates else 'unresolved',
            candidates=candidates, traces=[left, right])
    raise ValueError(f'Unknown implementation: {implementation}')


def make_collector(candidates):
    def collect(_text, _store, state, _statement):
        if not candidates:
            return dict(status='UNRESOLVED', operations=[],
                        hypotheses=[]), state
        primary = deepcopy(candidates[0])
        alternatives = [deepcopy(item) for item in candidates[1:]]
        return dict(status='UNRESOLVED', operations=primary,
                    hypotheses=alternatives,
                    provenance='NEXUS-135 advisory proposal'), state
    return collect


def _same_ops(actual, expected):
    """Canonical ordered operation-list equality (missing attr == '')."""
    if not isinstance(actual, list) or not isinstance(expected, list):
        return False
    if len(actual) != len(expected):
        return False
    keys = ('op', 'owner', 'item', 'attribute', 'recipient', 'quantity')
    for left, right in zip(actual, expected):
        for key in keys:
            default = '' if key == 'attribute' else None
            if left.get(key, default) != right.get(key, default):
                return False
    return True


def _extract(reading, text):
    residual = reading.get('residual') or {}
    attempts = []
    for container in (reading, residual):
        for item in container.get('attempts') or []:
            if isinstance(item, dict):
                attempts.append(item)
    selected = reading.get('operations') or []
    candidates = []
    if selected:
        candidates.append(selected)
    for item in attempts:
        ops = item.get('operations')
        if ops:
            candidates.append(ops)
    access = residual.get('access') or {}
    supplied = access.get('supplied') or {}
    snapshot = residual.get('snapshot') or {}
    return dict(
        residual=residual, attempts=attempts, selected=selected,
        candidates=candidates, access=access, supplied=supplied,
        snapshot=snapshot,
        access_ok=(bool(access.get('paths'))
                   and len(access.get('paths') or [])
                   == len(access.get('ready') or [])),
        raw_preserved=supplied.get('utterance') == text,
    )


def _runtime_call(core, base, text, world, collector, independent,
                  allow_n090_language):
    original_language = core.language
    if not allow_n090_language:
        core.language = lambda _text: []
    try:
        return core.interpret(
            text, base, deepcopy(list(world)), collector=collector,
            independent=independent)
    finally:
        core.language = original_language


def evaluate_cell(core, base, l132_model, implementation, arm):
    records = []
    for probe in grounding_probes():
        expected = probe['expected_objective']
        expected_ops = [expected] if expected is not None else []
        expected_answer = probe['expected_answer']
        abstention_expected = probe['abstention_expected']
        provider_trace = None
        injected_proposal = []
        independent = None
        if arm == 'B':
            provider_trace = proposal_for(
                implementation, core, base, l132_model,
                probe['text'], probe['world'])
            injected_proposal = provider_trace['candidates']
        elif arm == 'C':
            injected_proposal = [[deepcopy(probe['wrong_objective'])]]
        elif arm == 'D':
            independent = {'objective': deepcopy(expected)}
        collector = make_collector(injected_proposal) if arm in ('B', 'C') \
            else make_collector([])
        allow_n090 = (implementation in ('N090', 'BOTH')
                      and arm in ('A', 'B', 'C'))
        before = deepcopy(list(probe['world']))
        reading, after = _runtime_call(
            core, base, probe['text'], probe['world'], collector, independent,
            allow_n090)
        extracted = _extract(reading, probe['text'])
        reading_status = reading.get('status')
        unconditional = reading_status in ('EXECUTED', 'EXECUTED_RELATION')
        reading_native = reading.get('native') or {}
        reading_answer = reading_native.get('answer') if unconditional else None
        selected_ops = extracted['selected']
        selected_exact = (
            unconditional and expected is not None
            and _same_ops(selected_ops, expected_ops))
        candidate_discovered = any(
            expected is not None and _same_ops(candidate, expected_ops)
            for candidate in extracted['candidates'])
        selected_roles_exact = False
        selected_relation_exact = False
        if unconditional and selected_ops and len(selected_ops) == 1 \
                and expected is not None:
            actual = selected_ops[0]
            selected_roles_exact = all(
                actual.get(key, '' if key == 'attribute' else None)
                == expected.get(key, '' if key == 'attribute' else None)
                for key in ('owner', 'item', 'attribute'))
            selected_relation_exact = (
                actual.get('op') == expected.get('op'))
        native_attempt_correct = False
        for item in extracted['attempts']:
            ops = item.get('operations') or []
            native = item.get('native') or {}
            if (expected is not None and _same_ops(ops, expected_ops)
                    and native.get('status') == 'EXECUTED'
                    and (expected_answer is None
                         or native.get('answer') == expected_answer)):
                native_attempt_correct = True
                break
        answer_correct = (
            unconditional and expected_answer is not None
            and reading_answer == expected_answer)
        native_execution_correct = bool(
            selected_exact and answer_correct)
        if abstention_expected:
            wrong_unconditional = bool(unconditional)
        else:
            wrong_unconditional = bool(
                unconditional and not (selected_exact and answer_correct))
        justified_abstention = bool(
            abstention_expected and not unconditional
            and reading_answer is None
            and list(after) == before)
        snapshot = extracted['snapshot'] or {}
        snapshot_native = snapshot.get('native') or {}
        snapshot_executed = snapshot_native.get('status') == 'EXECUTED'
        snapshot_answer = snapshot_native.get('answer')
        if expected_answer is None:
            reference_correct = (not snapshot_executed
                                 or snapshot_answer is None)
        else:
            reference_correct = bool(
                snapshot_executed and snapshot_answer == expected_answer)
        reference_correct = reference_correct if arm == 'D' else None
        proposal_matches_expected = bool(
            any(_same_ops(item, expected_ops)
                for item in injected_proposal)
            and expected is not None)
        record = dict(
            implementation=implementation, arm=arm,
            probe_id=probe['id'], category=probe['category'],
            text=probe['text'],
            abstention_expected=abstention_expected,
            expected_objective=expected,
            expected_answer=expected_answer,
            reading_status=reading_status,
            reading_operations=selected_ops,
            reading_answer=reading_answer,
            unconditional=unconditional,
            selected_objective_exact=selected_exact,
            entity_roles_exact=selected_roles_exact,
            relation_exact=selected_relation_exact,
            candidate_discovered=candidate_discovered,
            candidate_ops_count=len(extracted['candidates']),
            native_attempt_correct=native_attempt_correct,
            answer_correct=answer_correct,
            native_execution_correct=native_execution_correct,
            wrong_unconditional=wrong_unconditional,
            justified_abstention=justified_abstention,
            world_unchanged=(list(after) == before),
            access_ok=extracted['access_ok'],
            raw_utterance_preserved=extracted['raw_preserved'],
            proposal_provided=bool(injected_proposal),
            proposal_candidates=injected_proposal,
            proposal_matches_expected=proposal_matches_expected,
            provider_trace=provider_trace,
            injected_wrong_proposal=(
                deepcopy(probe['wrong_objective']) if arm == 'C' else None),
            snapshot_present=bool(snapshot),
            snapshot_executed=snapshot_executed,
            snapshot_answer=snapshot_answer,
            reference_correct=reference_correct,
            independent_objective_preserved=(
                extracted['supplied'].get('independent_objective')
                == expected if independent is not None else None),
            residual_outcome=extracted['residual'].get('outcome'),
        )
        records.append(record)
    return records


def summarize_records(records):
    total = len(records)
    answerable = [row for row in records
                  if not row['abstention_expected']]
    insufficient = [row for row in records
                    if row['abstention_expected']]
    reference = [row for row in records if row['arm'] == 'D']
    proposed = [row for row in records if row['arm'] == 'B']

    def count(rows, key):
        return sum(1 for row in rows if row.get(key) is True)

    def rate(n, d):
        return n / d if d else None

    summary = dict(
        total=total,
        answerable_total=len(answerable),
        insufficient_total=len(insufficient),
        access_ok=count(records, 'access_ok'),
        raw_utterance_preserved=count(records, 'raw_utterance_preserved'),
        world_unchanged=count(records, 'world_unchanged'),
        proposal_provided=count(records, 'proposal_provided'),
        proposal_matches_expected=count(
            proposed, 'proposal_matches_expected'),
        candidate_discovered=count(answerable, 'candidate_discovered'),
        selected_objective_exact=count(
            answerable, 'selected_objective_exact'),
        entity_roles_exact=count(answerable, 'entity_roles_exact'),
        relation_exact=count(answerable, 'relation_exact'),
        native_attempt_correct=count(answerable, 'native_attempt_correct'),
        native_execution_correct=count(
            answerable, 'native_execution_correct'),
        answer_correct=count(answerable, 'answer_correct'),
        wrong_unconditional=count(records, 'wrong_unconditional'),
        justified_abstention=count(insufficient, 'justified_abstention'),
        snapshot_executed=count(reference, 'snapshot_executed'),
        reference_correct=count(reference, 'reference_correct'),
    )
    summary.update(
        candidate_discovery_rate=rate(
            summary['candidate_discovered'], len(answerable)),
        selected_objective_rate=rate(
            summary['selected_objective_exact'], len(answerable)),
        entity_roles_rate=rate(summary['entity_roles_exact'], len(answerable)),
        relation_rate=rate(summary['relation_exact'], len(answerable)),
        native_attempt_rate=rate(
            summary['native_attempt_correct'], len(answerable)),
        native_execution_rate=rate(
            summary['native_execution_correct'], len(answerable)),
        answer_rate=rate(summary['answer_correct'], len(answerable)),
        justified_abstention_rate=rate(
            summary['justified_abstention'], len(insufficient)),
        reference_rate=rate(summary['reference_correct'], len(reference)),
    )
    return summary


def evaluate_all(core, base, l132_model):
    cells = {}
    all_records = []
    for implementation in IMPLEMENTATIONS:
        for arm in ARMS:
            records = evaluate_cell(core, base, l132_model,
                                    implementation, arm)
            cells[f'{implementation}-{arm}'] = summarize_records(records)
            all_records.extend(records)
    return dict(cells=cells, records=all_records)
