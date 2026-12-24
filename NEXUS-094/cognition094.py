"""Ground NEXUS-094 communicative frames with reconsideration and calibration.

The translator proposes a revisable hypothesis.  Its own bidirectional NLL and
beam search supply a calibration signal selected on development.  A threshold
may decide whether to commit a hypothesis, but it never removes Frontier access,
the original utterance or independently supplied evidence.  All cognitive
runtime modules and historical journals remain frozen and read-only.
"""

import json
import math
from pathlib import Path

from corpus091r3 import load, sha
from language093 import flatten, literal, read_frames, tokens
from cognition093 import inventory, remember, retrieve, verify_records
from language094 import Translator094


ROOT = Path(__file__).resolve().parents[1]
OWNER = ROOT / 'NEXUS-093/runs/owner-run-v1'
PARENT = OWNER / 'step-2048.pt'
PARENT_SHA = '5af2dab7412c5fca57bb5368afa862c497f17c83666d44b513f612a051b77767'
PARENT_TRAINING = OWNER / 'training.json'
PARENT_SUMMARY = OWNER / 'summary.json'
PARENT_COLD = OWNER / 'cold-exam/summary.json'
PARENT_REPORT = OWNER / 'cold-exam/REPORT.md'
CALIBRATION_WIDTH = 3


def number(value):
    """Return a JSON-safe finite float or None."""
    if isinstance(value, bool) or value is None:
        return None
    if isinstance(value, (int, float)):
        return float(value) if math.isfinite(float(value)) else None
    return None


def clean(value):
    """Remove non-finite floats before strict JSON persistence."""
    if isinstance(value, float):
        return value if math.isfinite(value) else None
    if isinstance(value, dict):
        return {str(key): clean(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [clean(item) for item in value]
    return value


class Contact094:
    """Communicative grounding over the frozen NEXUS-090R3 runtime."""

    def __init__(self, core, base, folder, records, model=None, route='integrated'):
        from runtime090r3 import Dialogue
        self.dialogue = Dialogue(core, base, folder)
        self.core = core
        self.model = model
        self.route = route
        self.records = list(records)
        for item in self.records:
            record_id = '094-competency:' + item['id']
            previous = self.dialogue.journal.latest.get(record_id)
            if previous is None or json.loads(dict(previous.typed)['094-competency']) != item:
                remember(self.dialogue, record_id, '094-competency', item)

    def grounded(self, frame, raw, seen):
        dialogue = self.dialogue
        tag, *args = frame
        if tag == '@contact':
            return [[tag, args[0]]], {'evidence': 'current communicative act'}
        if tag == '@claim':
            return [], {'reason': 'A user utterance cannot certify a competency'}
        subject, topic = args[:2]
        if tag in ('@ask', '@action') and subject == '@self' and topic in ('@skills', '@limits'):
            visible = {record['id'] for record in self.records}
            candidates = [record for record in retrieve(dialogue, '094-competency')
                          if record['group'] == topic]
            found, verification = verify_records(
                self.core, candidates, [record['id'] in visible for record in candidates])
            return ([['@claim', record['status'], record['id']] for record in found]
                    or [['@missing', subject, topic]],
                    {'evidence': found, 'verification': verification})
        if tag in ('@ask', '@action') and subject == '@self' and topic == '@identity':
            return [['@read', subject, topic, 'tril-nexus']], {
                'evidence': {'source': 'AGENTS.md project identity',
                             'sha256': sha(ROOT / 'AGENTS.md')}}
        propositions = list(retrieve(dialogue, '094-proposition'))
        if tag in ('@assert', '@correct'):
            value = args[2]
            if (subject == '@self' or not literal(topic)
                    or (subject not in ('@self', '@user') and subject not in seen)):
                return [['@clarify', subject, topic]], {'reason': 'Unwitnessed referent or reserved identity'}
            if value not in seen or topic not in seen:
                return [['@clarify', subject, topic]], {'reason': 'Missing independent token occurrences'}
            previous = [record for record in propositions
                        if (record['subject'], record['topic']) == (subject, topic)]
            current = previous[0] if previous else None
            if ((tag == '@correct' and not current)
                    or (tag == '@assert' and current and current['value'] != value)):
                return [['@clarify', subject, topic]], {
                    'reason': 'Unresolved revision or conflicting assertion', 'previous': current}
            data = dict(subject=subject, topic=topic, value=value, source='user_assertion',
                        utterance=raw, turn=dialogue.turn, reconsidered=current)
            remember(dialogue, '094-fact:' + subject + ':' + topic, '094-proposition', data)
            return [['@read', subject, topic, value]], {
                'evidence': data, 'previous': current,
                'verification': 'Scoped user evidence, not independent world certification'}
        if tag in ('@ask', '@action'):
            candidates = ([record for record in propositions if record['turn'] < dialogue.turn]
                          if topic == '@turn' else
                          [record for record in propositions
                           if (record['subject'], record['topic']) == (subject, topic)])
            if candidates:
                candidates = sorted(candidates, key=lambda record: record['turn'], reverse=True)[:6]
                found, verification = verify_records(
                    self.core, candidates, [True] + [False] * (len(candidates) - 1))
                if found:
                    record = found[0]
                    return [['@read', record['subject'], record['topic'], record['value']]], {
                        'evidence': record, 'verification': verification}
            return [['@missing', subject, topic]], {'reason': 'No active scoped evidence'}
        return [['@clarify', subject, topic]], {'reason': 'No verified request for this proposition'}

    def realization(self, frames):
        """Realize the complete response sequence and verify one greedy roundtrip."""
        if not frames or self.model is None:
            return None, False
        method = getattr(self.model, 'realize_sequence', None)
        if method is None:
            method = self.model.realize_frames
        text_out = method(frames)
        roundtrip = (self.model.hypotheses(text_out, speaker='tril')['frames']
                     if text_out else [])
        verified = bool(text_out) and roundtrip == [list(frame) for frame in frames]
        forward = reverse = support = None
        if text_out and hasattr(self.model, 'frame_nll') and hasattr(self.model, 'reverse_nll'):
            try:
                forward = self.model.frame_nll(text_out, frames, speaker='tril')
            except Exception:
                forward = float('inf')
            try:
                reverse = self.model.reverse_nll(frames, text_out, speaker='tril')
            except Exception:
                reverse = float('inf')
            if math.isfinite(forward) and math.isfinite(reverse):
                support = 0.5 * (forward + reverse)
        return dict(text=text_out, roundtrip=roundtrip, verified=verified,
                    forward_nll=number(forward), reverse_nll=number(reverse),
                    support=number(support)), verified

    def dimensions(self, frames, response, realized, diagnostic, supported, oracle):
        structure_valid = bool(frames) and read_frames(flatten(frames)) == [list(f) for f in frames]
        evidence_available = any(frame[0] not in ('@missing', '@clarify') for frame in response)
        native_status = None
        if diagnostic:
            native_status = (diagnostic.get('trial', {}).get('native') or {}).get('status')
        return dict(
            structure_valid=bool(structure_valid),
            intention_correspondence=('oracle_preflight' if oracle else
                                      ('calibrated_hypothesis' if frames else 'abstained_unverified')),
            evidence_available=bool(evidence_available),
            reasoning_correct=None,
            realization_fidelity=bool(realized),
            semantic_commit=bool(frames),
            supported=bool(supported),
            native_status=native_status,
            note=('Intention correspondence and reasoning correctness are not '
                  'certified at inference; the sealed examination grades them separately.'))

    def speak(self, text, oracle=None, independent=None):
        from evaluate091r4 import predicted_route
        dialogue = self.dialogue
        analysis = None
        selected = None
        if oracle is not None:
            raw = oracle
            raw_frames = [list(frame) for frame in (raw.get('frames') or [])]
            ops = list(raw.get('inventory') or [])
            valid = bool(raw_frames) and read_frames(flatten(raw_frames)) == raw_frames
            selected = dict(frames=raw_frames, structure_valid=valid, support=0.0,
                            forward_nll=0.0, reverse_nll=0.0, source='oracle_preflight')
            supported = bool(raw_frames and valid)
            commit_mode = 'oracle_preflight'
            frames = raw_frames if supported else []
        else:
            analysis = clean(self.model.analyze(text, speaker='user', width=CALIBRATION_WIDTH))
            raw = analysis['greedy']
            raw_frames = [list(frame) for frame in (raw.get('frames') or [])]
            ops = list(raw.get('inventory') or [])
            selected = analysis.get('selected')
            supported = bool(analysis.get('supported') and selected and selected.get('frames'))
            if supported:
                frames = [list(frame) for frame in selected['frames']]
                commit_mode = 'calibrated_selected'
            else:
                frames = []
                commit_mode = 'abstained'

        if oracle is None and not raw_frames and not ops and dialogue.world:
            from contact092 import memory_input
            contextual, turn = memory_input(dialogue, text, dialogue.world)
            if turn is not None:
                options = self.model.hypotheses(contextual)
                ops = options['inventory']
                raw = dict(raw, inventory=ops, contextual_inventory=options, source_turn=turn)
                raw_frames = list(raw.get('frames') or [])

        has_bindings = bool(frames or ops or raw_frames or (selected and selected.get('frames')))
        access = self.core.request_access(text, dialogue.world, has_bindings, independent or {})
        independent_evidence = self.core.snapshot(dialogue.world, independent) if independent else None
        historical = {}
        if not frames and self.route == 'integrated' and not ops:
            historical, _ = self.core.interpret(text, dialogue.store, dialogue.world, True)
        independently_grounded = (historical.get('status') == 'EXECUTED'
                                  and bool(historical.get('operations')))
        if not frames and self.route == 'integrated' and (
                ops or independently_grounded or self.core.relational(text, dialogue.store)):
            original = self.core.interpret
            route = []

            def advisory(query, store, state=(), statement=False, *, independent=None, collector=None):
                if independent is not None or collector is not None:
                    return original(query, store, state, statement,
                                    independent=independent, collector=collector)
                self.core.interpret = original
                try:
                    found, revised, taken = predicted_route(
                        self.core, query, store, state, statement, ops)
                    if revised != state and taken == 'frontier_reconsideration':
                        confirmed, verified_world = original(query, store, state, statement)
                        if confirmed['status'] != 'EXECUTED' or verified_world != revised:
                            found = dict(status='UNRESOLVED', issues=[], operations=[],
                                         reason='I could not independently verify the proposed change.',
                                         verification=found)
                            revised = state
                finally:
                    self.core.interpret = advisory
                route.append(taken)
                return found, revised

            self.core.interpret = advisory
            try:
                event = dialogue.speak(text)
            finally:
                self.core.interpret = original
            interpretation = event.get('interpretation', {})
            dimensions = dict(
                structure_valid=False,
                intention_correspondence=('oracle_preflight' if oracle else 'abstained_unverified'),
                evidence_available=bool(interpretation.get('operations') or event.get('type') == 'verified'),
                reasoning_correct=None,
                realization_fidelity=False,
                semantic_commit=False,
                supported=bool(supported),
                native_status=(interpretation.get('native') or {}).get('status'),
                historical_status=interpretation.get('status'),
                note='Historical integrated route used; no calibrated frame sequence was committed.')
            out = dict(
                event, hypotheses=raw, analysis=analysis, selected=selected,
                supported=bool(supported), commit_mode=commit_mode, committed_frames=[],
                raw_frames=raw_frames, route=(route[-1] if route else 'historical_dialogue'),
                route_trace=route or ['historical_dialogue'], access=access,
                independent=independent_evidence, historical=clean(historical),
                inventory_ops=ops, response_frames=[], realization=None, realized=False,
                dimensions=dimensions)
            return clean(out)

        before = list(dialogue.world)
        dialogue.turn += 1
        results = []
        response = []
        agenda = self.core.agenda(len(frames)) if frames else None
        if frames:
            order = agenda['order'] if agenda else []
            seen = set(tokens(text))
            for i, frame in enumerate(frames):
                if i not in order:
                    results.append({'index': i, 'reason': 'Frontier did not authorize this objective'})
                    continue
                grounded, proof = self.grounded(frame, text, seen)
                response.extend(grounded)
                results.append(dict(index=i, objective=frame, **proof))
        diagnostic = None
        if ops:
            trial = self.core.try_native(ops, dialogue.world, True)
            receipt = self.core.explore([trial]) if trial.get('plan') else None
            diagnostic = dict(trial=trial, frontier=receipt, conditionally_executed=True)
        elif not frames and independent and independent.get('objective'):
            objective = independent['objective']
            trial = self.core.try_native([objective], dialogue.world, False)
            receipt = self.core.explore([trial]) if trial.get('plan') else None
            diagnostic = dict(trial=trial, frontier=receipt, conditionally_executed=False,
                              source='independent_objective')
        realization, realized = self.realization(response)
        if realized:
            reply = realization['text']
        elif response:
            reply = 'I found relevant evidence, but could not express it reliably.'
        elif diagnostic and (diagnostic['trial'].get('native') or {}).get('status') == 'EXECUTED':
            check_ops = ops or ([independent['objective']] if independent
                                and independent.get('objective') else [])
            if any(op['op'] in ('initial', 'current') for op in check_ops):
                from dialogue087 import answer_reply
                reply = 'Under that interpretation: ' + answer_reply(diagnostic['trial'])
            else:
                reply = 'The proposed change is executable. It awaits verification.'
        elif commit_mode == 'abstained':
            reply = 'I could not verify an interpretation of that request. Could you clarify?'
        else:
            reply = 'I could not ground this request. Could you clarify?'
        dimensions = self.dimensions(frames, response, realized, diagnostic, supported, oracle)
        event = dict(
            input=text, speaker='user', type='communication', turn=dialogue.turn,
            route='frontier_communication', route_trace=['frontier_communication'],
            hypotheses=raw, analysis=analysis, selected=selected, supported=bool(supported),
            commit_mode=commit_mode, committed_frames=frames, raw_frames=raw_frames,
            access=access, agenda=agenda, evidence=results, independent=independent_evidence,
            historical=clean(historical), inventory_diagnostic=diagnostic, inventory_ops=ops,
            response_frames=response, realization=realization, realized=bool(realized),
            response=reply, verified_world=dialogue.world,
            world_unchanged=before == dialogue.world, dimensions=dimensions)
        event = clean(event)
        remember(dialogue, '094-turn:' + str(dialogue.turn), '094-turn', event)
        dialogue.checkpoint(event)
        return event
