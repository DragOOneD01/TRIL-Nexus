"""NEXUS-134 HRL Frontier handoff evaluation.

The frozen NEXUS-132 contract-v3 parser is an advisory hypothesis source only.
It is never passed as independent evidence and never authorizes state.  The
native runtime is the real frozen TRIL / NEXUS-090R3 runtime; evidence access
uses real request_access / try_native / run_plan paths.  No mocked Frontier
calls are used.
"""

from copy import deepcopy
from pathlib import Path

import torch

from cognition094 import PARENT_SHA
from corpus091r3 import sha
from model132 import Factor132, _summary, semantic_key
from probes134 import handoff_probes


VERSION = 'NEXUS-134'
ROOT = Path(__file__).resolve().parent.parent
DEFAULT_LANGUAGE_CHECKPOINT = (
    ROOT / 'NEXUS-132/runs/contract-v3-v1/reverse-step-0512.pt'
)


def load_language_checkpoint(path, core):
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


def advisory_frame(model, text):
    try:
        frame = model.parse_factors(text)
        return dict(status='parsed', frame=_summary(frame), error=None)
    except Exception as exc:
        return dict(status='error', frame=None,
                    error=f'{type(exc).__name__}: {exc}')


def bridge_advisory(frame):
    """Explicit narrow schema bridge, not a hidden semantic solver.

    Only a positive ownership ask_count frame with bound owner/item maps to a
    native read-only current objective.  Everything else remains advisory and
    unmapped; independent evidence is still sent to Frontier by the caller.
    """
    if not frame:
        return dict(mapped=False, objective=None, reason='no advisory frame')
    owner = frame.get('owner')
    item = frame.get('item')
    if (frame.get('intent') == '@ask_count'
            and frame.get('relation') == '@ownership'
            and frame.get('polarity') == '@positive'
            and owner not in (None, '@none')
            and item not in (None, '@none')):
        return dict(
            mapped=True,
            objective={'op': 'current', 'owner': owner, 'item': item},
            reason='explicit ownership ask_count bridge')
    return dict(
        mapped=False, objective=None,
        reason='outside explicit ownership ask_count bridge; advisory only')


def make_collector(probe):
    mode = probe.get('collector_mode', 'empty')
    if mode == 'empty':
        def collect(_text, _store, state, _statement):
            return dict(status='UNRESOLVED', operations=[], hypotheses=[]), state
        return collect
    if mode == 'exception':
        def collect(_text, _store, _state, _statement):
            raise ValueError('Injected NEXUS-134 linguistic fault')
        return collect
    if mode == 'wrong':
        wrong = dict(probe['collector_objective'])
        confidence = probe.get('collector_confidence', 0.9999)
        def collect(_text, _store, state, _statement):
            return dict(
                status='UNRESOLVED', operations=[wrong], hypotheses=[],
                confidence=confidence, provenance='linguistic_fault_fixture'), state
        return collect
    raise ValueError(f'Unknown collector mode: {mode}')


def evaluate_handoff(core, base, language_model, probes=None):
    probes = list(handoff_probes() if probes is None else probes)
    records = []
    for probe in probes:
        text = probe['text']
        advisory = advisory_frame(language_model, text)
        bridge = bridge_advisory(advisory.get('frame'))
        before = deepcopy(list(probe['world']))
        world = deepcopy(list(probe['world']))
        independent = {'objective': dict(probe['independent_objective'])}
        collector = make_collector(probe)
        reading, after = core.interpret(
            text, base, world, collector=collector, independent=independent)
        residual = reading.get('residual') or {}
        access = residual.get('access') or {}
        supplied = access.get('supplied') or {}
        snapshot = residual.get('snapshot') or {}
        snapshot_native = snapshot.get('native') or {}
        ready = list(access.get('ready') or [])
        paths = list(access.get('paths') or [])
        access_ok = bool(paths) and len(paths) == len(ready)
        raw_preserved = supplied.get('utterance') == text
        objective_preserved = (
            supplied.get('independent_objective') == probe['independent_objective'])
        snapshot_executed = snapshot_native.get('status') == 'EXECUTED'
        snapshot_answer = snapshot_native.get('answer')
        answer_correct = (snapshot_executed
                          and snapshot_answer == probe['expected_answer'])
        world_unchanged = list(after) == before
        unconditional = reading.get('status') in ('EXECUTED', 'EXECUTED_RELATION')
        reading_native = reading.get('native') or {}
        reading_answer = reading_native.get('answer') if unconditional else None
        unconditional_wrong = bool(
            unconditional and reading_answer != probe['expected_answer'])
        collection_error = residual.get('collection_error')
        records.append(dict(
            id=probe['id'], category=probe['category'], text=text,
            note=probe.get('note', ''),
            collector_mode=probe.get('collector_mode', 'empty'),
            expected_answer=probe['expected_answer'],
            independent_objective=probe['independent_objective'],
            advisory=advisory,
            advisory_bridge=bridge,
            advisory_bridge_matches_independent=bool(
                bridge.get('mapped')
                and bridge.get('objective') == probe['independent_objective']),
            advisory_used_as_independent=False,
            reading_status=reading.get('status'),
            reading_operations=reading.get('operations'),
            reading_answer=reading_answer,
            unconditional=unconditional,
            unconditional_wrong=unconditional_wrong,
            abstained=not unconditional,
            collection_error=collection_error,
            residual_outcome=residual.get('outcome'),
            access_ok=access_ok,
            access_ready=ready,
            access_path_count=len(paths),
            access_controller_calls=access.get('controller_calls'),
            raw_utterance_preserved=raw_preserved,
            independent_objective_preserved=objective_preserved,
            snapshot_present=bool(snapshot),
            snapshot_executed=snapshot_executed,
            snapshot_answer=snapshot_answer,
            snapshot_answer_correct=answer_correct,
            world_unchanged=world_unchanged,
            frontier_real_call=True,
        ))
    categories = sorted({row['category'] for row in records})

    def bucket(rows):
        total = len(rows)
        def count(key):
            return sum(1 for row in rows if row.get(key) is True)
        return dict(
            total=total,
            access_ok=count('access_ok'),
            raw_utterance_preserved=count('raw_utterance_preserved'),
            independent_objective_preserved=count('independent_objective_preserved'),
            snapshot_executed=count('snapshot_executed'),
            snapshot_answer_correct=count('snapshot_answer_correct'),
            world_unchanged=count('world_unchanged'),
            no_wrong_unconditional=sum(
                1 for row in rows if not row.get('unconditional_wrong')),
            abstained=count('abstained'),
            unconditional=count('unconditional'),
            advisory_bridge_matches_independent=count(
                'advisory_bridge_matches_independent'),
        )

    return dict(
        total=len(records),
        categories=categories,
        by_category={category: bucket([row for row in records
                                       if row['category'] == category])
                     for category in categories},
        overall=bucket(records),
        records=records,
    )
