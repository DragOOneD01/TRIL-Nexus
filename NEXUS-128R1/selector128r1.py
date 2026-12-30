"""NEXUS-128R1 alternative solution: candidate-local HRL Frontier selection
for progressive evidence hypotheses.

Revision of NEXUS-128 (not a natural-language version).  It keeps the
NEXUS-128 candidate-local relational architecture:
- frozen `FrozenFrontierEngine` (R7/R006) predicts reachability from each
  candidate hypothesis to its own evidence goals through candidate-local
  anchors and public behavior-consistency relations;
- no Python utility ranking, no path-length answer encoding and no Python
  fallback choice.

Mapping to structured acquisition evidence:
- candidate hypothesis = role surface (action/attribute/item);
- candidate's anchors = public observations its native behavior reproduces;
- candidate's goals = all public observation IDs in the stage;
- candidate-local relations = public behavior-consistency links among the
  observations reproduced by that same native candidate behavior;
- HRL predicted reachable-goal count per candidate determines the compatible
  set: candidates reaching all goals are retained non-exclusively (revision
  readout for non-mutually-exclusive hypotheses); no candidate reaching all
  goals -> `inconsistent`/no commitment.  A tie among full-goal candidates is
  retained as a compatible set, not broken by a Python selector.

Hypothesis enumeration/native behavior trials remain external harness code
(exactly as NEXUS-128 harness computed structural evidence); HRL Frontier does
the selection reachability, and native VM verifies observations.
"""

from induce143 import evaluate_candidate, hypothesis_space


def evaluate_hrl_stage(stream, observations, model, core, select_objective,
                       native_evaluate, relational, case_id, previous=None):
    role = stream.get('role', 'action')
    surface = stream['surface']
    space = hypothesis_space(role)
    observation_ids = [observation.get('id')
                       for observation in observations]
    previous_status = previous.get('status') if previous else None
    if not observations:
        return dict(
            word=surface, role=role, status='underdetermined',
            compatible_surfaces=sorted(space), compatible_effects=[],
            unique_surface=False, resolved=False, committed=False,
            provisional=False, effect_resolved=False,
            full_verb_meaning_claimed=False,
            hypothesis_space=list(space), observation_ids=observation_ids,
            observation_count=0, candidates=[],
            previous_status=previous_status, retracted=False, changed=False,
            hrl_selection=dict(
                status='UNDERDETERMINED_NO_GRAPH', selected_index=None,
                reachable_counts=[], tie=False, calls_delta=0,
                goal_count=0, readout_policy=(
                    'no observations; no Frontier graph built')) )
    candidate_records = []
    candidate_infos = []
    for index, target in enumerate(space):
        attempts = [
            evaluate_candidate(
                role, surface, target, observation, model, core,
                select_objective, native_evaluate)
            for observation in observations
        ]
        matched_ids = [
            observation['id']
            for observation, attempt in zip(observations, attempts)
            if attempt['matches']
        ]
        anchors = sorted(matched_ids)
        goals = list(observation_ids)
        relations = []
        if len(anchors) > 1:
            for left in anchors:
                for right in anchors:
                    if left != right:
                        relations.append((left, right))
        relations = sorted(set(relations))
        if role == 'action':
            effects = sorted({
                attempt['objective']['op']
                for attempt in attempts
                if attempt['objective'] is not None
                and attempt['objective'].get('op') in ('add', 'sub')
            })
        else:
            effects = []
        all_match = bool(attempts) and all(
            attempt['matches'] for attempt in attempts)
        candidate_infos.append(dict(
            candidate_index=index, ast=target,
            anchors=anchors, goals=goals, relations=relations))
        candidate_records.append(dict(
            candidate_index=index, target=target,
            all_match=all_match, anchors=anchors, goals=goals,
            effects=effects, attempts=attempts))
    hrl = relational.select(candidate_infos, case_id, permutation_seed=0)
    reachable_counts = list(hrl['reachable_counts'])
    goal_count = len(observation_ids)
    full_indices = [index for index, count in enumerate(reachable_counts)
                    if count == goal_count]
    compatible_surfaces = sorted(
        candidate_records[index]['target'] for index in full_indices)
    if compatible_surfaces:
        if role == 'action':
            compatible_effects = sorted({
                effect for index in full_indices
                for effect in candidate_records[index]['effects']})
            status = ('effect_resolved' if len(compatible_effects) == 1
                      else 'ambiguous_effect')
            resolved = bool(len(compatible_effects) == 1)
            effect_resolved = resolved
        else:
            compatible_effects = []
            status = ('resolved_unique' if len(compatible_surfaces) == 1
                      else 'partial')
            resolved = len(compatible_surfaces) == 1
            effect_resolved = False
    else:
        compatible_effects = []
        status = 'inconsistent'
        resolved = False
        effect_resolved = False
    committed = resolved
    provisional = bool(compatible_surfaces)
    retracted = bool(
        previous and previous.get('committed') and not committed)
    changed = bool(
        previous is not None and (
            previous.get('compatible_surfaces') != compatible_surfaces
            or previous.get('status') != status))
    calls_delta = sum(int(run.get('calls_delta', 0)) for run in hrl['runs'])
    candidate_summary = []
    for record, run in zip(candidate_records, hrl['runs']):
        candidate_summary.append(dict(
            candidate_index=record['candidate_index'],
            target=record['target'],
            all_match=record['all_match'],
            anchors=list(record['anchors']),
            goals=list(record['goals']),
            effects=list(record['effects']),
            reachable_goals=run['reachable_goals'],
            bfs_witness_goals=run['bfs_witness_goals'],
            bfs_matches_hrl=run['bfs_matches_hrl'],
            calls_delta=run['calls_delta'],
            distances=run['distances'],
            attempts=record['attempts']))
    return dict(
        word=surface, role=role, status=status,
        compatible_surfaces=compatible_surfaces,
        compatible_effects=compatible_effects,
        unique_surface=len(compatible_surfaces) == 1,
        resolved=resolved, committed=committed, provisional=provisional,
        effect_resolved=effect_resolved,
        full_verb_meaning_claimed=False,
        hypothesis_space=list(space), observation_ids=observation_ids,
        observation_count=len(observations),
        candidates=candidate_summary,
        previous_status=previous_status, retracted=retracted,
        changed=changed,
        hrl_selection=dict(
            status=hrl['status'],
            selected_index=hrl['selected_index'],
            reachable_counts=reachable_counts,
            tie=hrl['tie'],
            calls_delta=calls_delta,
            goal_count=goal_count,
            full_goal_candidates=[candidate_records[i]['target']
                                  for i in full_indices],
            bfs_witness_counts=hrl['bfs_witness_counts'],
            readout_policy=(
                'HRL reachability counts; candidates reaching all goals '
                'retained non-exclusively; ties retained; no Python fallback'),
        ))
