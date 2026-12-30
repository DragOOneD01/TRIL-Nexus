"""NEXUS-144B bounded autonomous-hypothesis loop harness.

Reuses:
- frozen NEXUS-136R4 direct-frozen model (`select_objective`, `analyse_text`);
- NEXUS-143 native candidate evaluation (`evaluate_candidate`);
- NEXUS-128/126 frozen HRL Frontier candidate-local selection
  (`LocalRelationalSelector` / `FrozenFrontierEngine`);
- NEXUS-021R1 frozen HRL contract planner (`graph` + composer paths) to schedule
  retrieve -> propose -> native verify -> HRL select/reconcile;
- NEXUS-140 binding acquisition and NEXUS-139 alias expansion/journal for
  persistent lexical memory.

The capability implementations below remain external Python harness code
(transparent; no claim of native hypothesis generation).  Hypothesis
candidates for evidence streams are retrieved from public observation worlds
(attribute/item values present in observed inventory facts), not from a fixed
role enumeration.  HRL Frontier does reachability selection; native VM verifies.
"""

import json
from pathlib import Path

import nexus021r1 as hrl
from binding139 import expand_text
from binding140 import acquire_binding
from induce143 import evaluate_candidate


LOOP_CATALOG = (
    ('retrieve_candidates', ('stream', 'observations'), 'candidates'),
    ('propose_hypotheses', ('candidates',), 'hypotheses'),
    ('verify_native', ('hypotheses', 'observations', 'stream'), 'verified'),
    ('select_reconcile',
     ('verified', 'previous', 'stream', 'observations'), 'result'),
)


def retrieve_candidates(stream, observations):
    role = stream.get('role')
    candidates = set()
    for observation in observations:
        for fact in observation.get('world', []):
            if fact.get('op') != 'init':
                continue
            if role == 'attribute' and fact.get('attribute'):
                candidates.add(fact['attribute'])
            elif role == 'item' and fact.get('item'):
                candidates.add(fact['item'])
    return sorted(candidates)


def verify_candidates(stream, observations, candidates, model, core,
                      select_objective, native_evaluate):
    role = stream['role']
    surface = stream['surface']
    goal_ids = [observation['id'] for observation in observations]
    records = []
    for index, target in enumerate(candidates):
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
        goals = list(goal_ids)
        relations = []
        if len(anchors) > 1:
            for left in anchors:
                for right in anchors:
                    if left != right:
                        relations.append((left, right))
        relations = sorted(set(relations))
        records.append(dict(
            candidate_index=index,
            candidate_ast=target,
            target=target,
            all_match=bool(attempts) and all(a['matches'] for a in attempts),
            anchors=anchors,
            goals=goals,
            relations=relations,
            attempts=attempts))
    return records


def select_reconcile(stream, observations, records, relational, case_id,
                     previous=None):
    role = stream['role']
    surface = stream['surface']
    observation_ids = [observation['id'] for observation in observations]
    candidate_infos = [
        dict(
            candidate_index=record['candidate_index'],
            ast=record['candidate_ast'],
            anchors=record['anchors'],
            goals=record['goals'],
            relations=record['relations'])
        for record in records
    ]
    if candidate_infos:
        hrl_result = relational.select(
            candidate_infos, case_id, permutation_seed=0)
        reachable_counts = list(hrl_result['reachable_counts'])
        goal_count = len(observation_ids)
        full_indices = [index for index, count in enumerate(reachable_counts)
                        if count == goal_count]
        calls_delta = sum(int(run.get('calls_delta', 0))
                          for run in hrl_result['runs'])
    else:
        hrl_result = dict(
            status='NO_CANDIDATES', selected_index=None,
            reachable_counts=[], tie=False, runs=[])
        reachable_counts = []
        goal_count = len(observation_ids)
        full_indices = []
        calls_delta = 0
    compatible_surfaces = sorted(
        records[index]['target'] for index in full_indices)
    if compatible_surfaces:
        if role == 'action':
            effects = sorted({
                attempt['objective']['op']
                for index in full_indices
                for attempt in records[index]['attempts']
                if attempt['objective'] is not None
                and attempt['objective'].get('op') in ('add', 'sub')
            })
            compatible_effects = effects
            status = 'effect_resolved' if len(effects) == 1 else 'ambiguous_effect'
            resolved = bool(len(effects) == 1)
            effect_resolved = resolved
        else:
            compatible_effects = []
            status = 'resolved_unique' if len(compatible_surfaces) == 1 else 'partial'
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
    candidate_summary = []
    for record, run in zip(records, hrl_result.get('runs', [])):
        candidate_summary.append(dict(
            target=record['target'],
            all_match=record['all_match'],
            anchors=list(record['anchors']),
            goals=list(record['goals']),
            reachable_goals=run.get('reachable_goals', 0),
            bfs_witness_goals=run.get('bfs_witness_goals', 0),
            bfs_matches_hrl=run.get('bfs_matches_hrl', False),
            calls_delta=run.get('calls_delta', 0),
            distances=run.get('distances', []),
            attempts=record['attempts']))
    return dict(
        word=surface, role=role, status=status,
        compatible_surfaces=compatible_surfaces,
        compatible_effects=compatible_effects,
        unique_surface=len(compatible_surfaces) == 1,
        resolved=resolved, committed=committed, provisional=provisional,
        effect_resolved=effect_resolved,
        full_verb_meaning_claimed=False,
        hypothesis_space=list(records[index]['target']
                              for index in range(len(records))),
        observation_ids=observation_ids,
        observation_count=len(observations),
        candidates=candidate_summary,
        previous_status=previous.get('status') if previous else None,
        retracted=retracted, changed=changed,
        hrl_selection=dict(
            status=hrl_result['status'],
            selected_index=hrl_result['selected_index'],
            reachable_counts=reachable_counts,
            tie=hrl_result['tie'],
            calls_delta=calls_delta,
            goal_count=goal_count,
            full_goal_candidates=compatible_surfaces,
            bfs_witness_counts=hrl_result.get('bfs_witness_counts', []),
            readout_policy=(
                'HRL predicted reachable goals; candidates reaching all '
                'goals retained non-exclusively; ties retained; no Python '
                'fallback')))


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


def run_hrl_loop_stage(stream, observations, model, core, select_objective,
                       native_evaluate, relational, case_id, previous=None,
                       seed_base=144001, stage_index=0):
    composer = _get_composer(core)
    if composer is None:
        raise RuntimeError('Native HRL composer is unavailable on core')
    work = dict(stream=stream, observations=observations, previous=previous)
    failed = set()
    events = []
    controller_calls = 0

    def op_retrieve(current):
        return retrieve_candidates(current['stream'], current['observations'])

    def op_propose(current):
        return list(current['candidates'])

    def op_verify(current):
        return verify_candidates(
            current['stream'], current['observations'],
            current['hypotheses'], model, core, select_objective,
            native_evaluate)

    def op_select(current):
        return select_reconcile(
            current['stream'], current['observations'],
            current['verified'], relational, case_id,
            previous=current.get('previous'))

    operations = {
        'retrieve_candidates': op_retrieve,
        'propose_hypotheses': op_propose,
        'verify_native': op_verify,
        'select_reconcile': op_select,
    }
    for step in range(len(LOOP_CATALOG) + 3):
        if 'result' in work:
            break
        ready, ids, target, edges, size = hrl.graph(
            LOOP_CATALOG, work, failed, 'result',
            seed_base + stage_index * 1009 + step)
        if not ready:
            break
        predictions, calls = composer.paths(
            edges, [ids[row[0]] for row in ready], target, size,
            f'NEXUS-144B-{case_id}')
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
            if name == 'retrieve_candidates':
                event['candidate_count'] = len(work[out])
        except Exception as exc:
            failed.add(name)
            event['blocked'] = str(exc)
        events.append(event)
    if 'result' not in work:
        raise RuntimeError('HRL-planned 144B stage did not reach result')
    return dict(
        result=work['result'], events=events,
        controller_calls=controller_calls)


def acquire_memory_bindings(episodes, model, core, select_objective,
                            native_evaluate):
    bindings = {}
    outcomes = []
    for episode in episodes:
        outcome = acquire_binding(
            episode['definition'], episode['calibration'], model, core,
            select_objective, native_evaluate, library=bindings)
        entry = dict(episode=episode['id'],
                     definition=episode['definition'], **outcome)
        outcomes.append(entry)
        if outcome.get('status') == 'bound':
            bindings[outcome['surface']] = dict(
                target=outcome['target'],
                provenance=outcome['provenance'],
                calibration=outcome['calibration'],
                library_used=bool(outcome.get('library_used')))
    return bindings, outcomes


def save_memory_journal(path, bindings):
    with Path(path).open('x', encoding='utf-8') as stream:
        json.dump(dict(version='NEXUS-144B', bindings=bindings), stream,
                  indent=2, ensure_ascii=True, sort_keys=True)
        stream.write('\n')


def load_memory_journal(path):
    path = Path(path)
    if not path.is_file():
        return {}
    payload = json.loads(path.read_text(encoding='utf-8'))
    return dict(payload.get('bindings') or {})


def evaluate_memory_probes(core, model, probes, bindings, select_objective,
                           native_evaluate):
    records = []
    counts = dict(total=0, objective_exact=0, answer_correct=0)
    for probe in probes:
        expanded = expand_text(probe['text'], bindings)
        objective, chosen, _all = select_objective(
            model, None, expanded, 'frozen')
        native = (native_evaluate(
            core, dict(world=probe['world']), objective)
            if objective is not None else
            dict(executed=False, answer=None, status=None, issue=None))
        objective_exact = bool(
            objective == probe['expected_objective'])
        answer_ok = bool(
            objective_exact and native['executed']
            and native['answer'] == probe['expected_answer'])
        counts['total'] += 1
        counts['objective_exact'] += int(objective_exact)
        counts['answer_correct'] += int(answer_ok)
        records.append(dict(
            id=probe['id'], surface=probe['surface'],
            role=probe.get('role'), text=probe['text'],
            expanded_text=expanded, objective=objective,
            expected_objective=probe['expected_objective'],
            objective_exact=objective_exact,
            native_status=native['status'],
            native_executed=native['executed'],
            native_answer=native['answer'],
            expected_answer=probe['expected_answer'],
            answer_correct=answer_ok))
    total = max(1, counts['total'])
    return dict(
        overall=dict(counts, **{
            'objective_exact_rate': counts['objective_exact'] / total,
            'answer_correct_rate': counts['answer_correct'] / total,
        }),
        records=records)
