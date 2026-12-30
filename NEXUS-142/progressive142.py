"""NEXUS-142 progressive evidence differentiation and attribution harness.

Extends NEXUS-141 from single-shot induction to staged cumulative evidence:
- stage 0 (optional): no observations -> all known action hypotheses remain;
- later stages add observations cumulatively;
- compatible hypotheses are retained if they reproduce every observed final
  quantity natively;
- a later contradicting observation can retract a previous provisional
  commitment (`retracted=True`) without forcing a new one.

Attribution control:
- `external` arm runs probe -> reconcile -> finalize directly in Python
  (`controller_calls = 0`), with native model/VM calls for candidate verification;
- `hrl_planned` arm runs the same three capability implementations, but the
  frozen native HRL contract planner (`nexus021r1.graph` +
  `core.engine.core.composer.paths`) selects the next operation and records
  real controller calls.

In BOTH arms hypothesis enumeration and hypothesis-set update logic live in
external Python capability code.  The HRL planner schedules operations; it is
NOT claimed to generate hypotheses.  This distinction is recorded explicitly
in the result/report.
"""

import json
from pathlib import Path

import nexus021r1 as hrl
from induce141 import (
    KNOWN_ACTION_SURFACES, evaluate_candidate, journal_entry,
)


CATALOG = (
    ('probe_candidates',
     ('surface', 'observations', 'hypothesis_space'), 'probes'),
    ('reconcile_hypotheses',
     ('probes', 'previous', 'surface', 'observations',
      'hypothesis_space'), 'hypotheses'),
    ('finalize_stage', ('hypotheses',), 'result'),
)


def probe_candidates(surface, observations, model, core, select_objective,
                     native_evaluate, hypothesis_space=None):
    space = tuple(hypothesis_space or KNOWN_ACTION_SURFACES)
    probes = []
    for target in space:
        attempts = [
            evaluate_candidate(
                model, core, observation, surface, target,
                select_objective, native_evaluate)
            for observation in observations
        ]
        probes.append(dict(target=target, attempts=attempts))
    return probes


def reconcile_probes(surface, observations, probes, previous=None,
                     hypothesis_space=None):
    space = list(hypothesis_space or KNOWN_ACTION_SURFACES)
    observation_ids = [observation.get('id')
                       for observation in observations]
    previous_status = previous.get('status') if previous else None
    if not observations:
        result = dict(
            word=surface, status='underdetermined',
            compatible_surfaces=sorted(space),
            compatible_effects=[], unique_surface=False,
            effect_resolved=False, full_verb_meaning_claimed=False,
            hypothesis_space=space, observation_ids=observation_ids,
            observation_count=0, candidates=[],
            previous_status=previous_status, retracted=False, changed=False)
        return result
    records = []
    for probe in probes:
        attempts = probe['attempts']
        all_match = bool(attempts) and all(
            attempt['matches'] for attempt in attempts)
        effects = sorted({
            attempt['objective']['op']
            for attempt in attempts
            if attempt['objective'] is not None
            and attempt['objective'].get('op') in ('add', 'sub')
        })
        records.append(dict(
            target=probe['target'], all_match=all_match,
            effects=effects, attempts=attempts))
    compatible = [record for record in records if record['all_match']]
    compatible_surfaces = sorted(record['target'] for record in compatible)
    compatible_effects = sorted({
        effect for record in compatible for effect in record['effects']})
    if compatible_surfaces:
        status = ('effect_resolved' if len(compatible_effects) == 1
                  else 'ambiguous_effect')
    else:
        status = 'inconsistent'
    effect_resolved = bool(
        compatible_surfaces and len(compatible_effects) == 1)
    retracted = bool(
        previous and previous.get('effect_resolved') and not effect_resolved)
    changed = bool(
        previous is not None and (
            previous.get('compatible_surfaces') != compatible_surfaces
            or previous.get('status') != status))
    return dict(
        word=surface, status=status,
        compatible_surfaces=compatible_surfaces,
        compatible_effects=compatible_effects,
        unique_surface=len(compatible_surfaces) == 1,
        effect_resolved=effect_resolved,
        full_verb_meaning_claimed=False,
        hypothesis_space=space, observation_ids=observation_ids,
        observation_count=len(observations), candidates=records,
        previous_status=previous_status, retracted=retracted,
        changed=changed)


def finalize_stage(hypotheses):
    result = dict(hypotheses)
    result['committed'] = bool(result.get('effect_resolved'))
    result['retracted'] = bool(result.get('retracted'))
    return result


def run_external_stage(state, model, core, select_objective, native_evaluate):
    probes = probe_candidates(
        state['surface'], state['observations'], model, core,
        select_objective, native_evaluate, state['hypothesis_space'])
    hypotheses = reconcile_probes(
        state['surface'], state['observations'], probes,
        previous=state.get('previous'),
        hypothesis_space=state['hypothesis_space'])
    result = finalize_stage(hypotheses)
    return dict(
        result=result, mode='external',
        events=[dict(selected='probe_candidates'),
                dict(selected='reconcile_hypotheses'),
                dict(selected='finalize_stage')],
        controller_calls=0)


def _get_composer(core):
    for owner in (
        getattr(getattr(core, 'engine', None), 'core', None),
        getattr(core, 'engine', None),
        core,
    ):
        composer = getattr(owner, 'composer', None)
        if composer is not None:
            return composer
    return None


def run_hrl_planned_stage(state, model, core, select_objective,
                          native_evaluate, seed_base, stage_index):
    composer = _get_composer(core)
    if composer is None:
        raise RuntimeError('Native HRL composer is unavailable on core')
    work = dict(state)
    failed = set()
    events = []
    controller_calls = 0

    def op_probe(current):
        return probe_candidates(
            current['surface'], current['observations'], model, core,
            select_objective, native_evaluate,
            current['hypothesis_space'])

    def op_reconcile(current):
        return reconcile_probes(
            current['surface'], current['observations'],
            current['probes'], previous=current.get('previous'),
            hypothesis_space=current['hypothesis_space'])

    def op_finalize(current):
        return finalize_stage(current['hypotheses'])

    operations = {
        'probe_candidates': op_probe,
        'reconcile_hypotheses': op_reconcile,
        'finalize_stage': op_finalize,
    }
    for step in range(len(CATALOG) + 3):
        if 'result' in work:
            break
        ready, ids, target, edges, size = hrl.graph(
            CATALOG, work, failed, 'result',
            seed_base + stage_index * 1009 + step)
        if not ready:
            break
        predictions, calls = composer.paths(
            edges, [ids[row[0]] for row in ready], target, size,
            f'NEXUS-142-stage-{stage_index}')
        controller_calls += calls
        choices = [(prediction['distance'], index)
                   for index, prediction in enumerate(predictions)
                   if 0 < prediction['distance'] < 16]
        event = dict(
            cycle=step, ready=[row[0] for row in ready],
            predictions=predictions,
            planning_controller_calls=calls, graph=edges)
        if not choices:
            event['selected'] = None
            event['blocked'] = 'no supported HRL plan'
            events.append(event)
            break
        name, _, out = ready[min(choices)[1]]
        event['selected'] = name
        try:
            work[out] = operations[name](work)
            event['produced'] = out
        except Exception as exc:
            failed.add(name)
            event['blocked'] = str(exc)
        events.append(event)
    if 'result' not in work:
        raise RuntimeError('HRL-planned stage did not reach result')
    return dict(
        result=work['result'], mode='hrl_planned', events=events,
        controller_calls=controller_calls)


def journal_from_stage(result):
    return journal_entry(result)


def save_progressive_journal(path, entries):
    path = Path(path)
    with path.open('x', encoding='utf-8') as stream:
        json.dump(dict(version='NEXUS-142', induced=entries), stream,
                  indent=2, ensure_ascii=True, sort_keys=True)
        stream.write('\n')


def load_progressive_journal(path):
    path = Path(path)
    if not path.is_file():
        return {}
    payload = json.loads(path.read_text(encoding='utf-8'))
    return dict(payload.get('induced') or {})
