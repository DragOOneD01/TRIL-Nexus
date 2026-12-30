"""NEXUS-145B category-discovery loop harness (no supplied role).

Reuses:
- frozen direct-frozen model select_objective + native VM via callback;
- NEXUS-145A inventory design; NEXUS-140/139 lexical binding/memory assets;
- NEXUS-128/126 frozen HRL Frontier LocalRelationalSelector;
- NEXUS-021R1 frozen HRL contract planner (graph + composer paths);
- NEXUS-143/141 journal/query schemas as read-only helpers in run.py.

Category hypotheses considered: attribute, item, action, relation,
unknown_concept.  Relation/unknown have no executable verifier in the current
direct-frozen path and remain unsupported/no-commit.  Category candidate
retrieval and verification are external harness capability code (transparent);
HRL planner schedules operations and HRL Frontier selects full-goal hypotheses.
"""

import json
from pathlib import Path

import nexus021r1 as hrl
from corpus136 import ACTION_BY_WORD, ATTRIBUTES, OBJECTS
from model136 import tokenize
from induce141 import replace_surface

CATEGORIES = ('attribute', 'item', 'action', 'relation', 'unknown_concept')
ATTRIBUTE_SURFACES = tuple(sorted(row[1] for row in ATTRIBUTES))
ITEM_SURFACES = tuple(sorted(row[1] for row in OBJECTS))
ACTION_SURFACES = tuple(sorted(
    word for word, concept in ACTION_BY_WORD.items()
    if concept in ('act:add', 'act:sub')))

LOOP_CATALOG = (
    ('generate_category_hypotheses', ('surface', 'observations'), 'categories'),
    ('retrieve_knowledge', ('categories', 'observations'), 'retrieved'),
    ('formulate_verify', ('retrieved', 'observations', 'surface'), 'verified'),
    ('select_reconcile',
     ('verified', 'observations', 'previous', 'surface'), 'result'),
)


def generate_category_hypotheses(surface, observations):
    return dict(
        surface=surface,
        categories=list(CATEGORIES),
        notes={
            'attribute': 'represented in direct-frozen model; verifier available',
            'item': 'represented in direct-frozen model; verifier available',
            'action': 'represented in direct-frozen model; verifier available',
            'relation': 'not represented in direct-frozen path; no native verifier',
            'unknown_concept': 'residual category; no verifier',
        })


def retrieve_category_knowledge(categories, observations):
    retrieved = {}
    category_names = categories.get('categories') if isinstance(categories, dict) else list(categories)
    for category in category_names:
        if category == 'attribute':
            values = {
                fact.get('attribute')
                for observation in observations
                for fact in observation.get('world', [])
                if fact.get('op') == 'init' and fact.get('attribute')
                and fact.get('attribute') in ATTRIBUTE_SURFACES
            }
            retrieved[category] = sorted(values)
        elif category == 'item':
            values = {
                fact.get('item')
                for observation in observations
                for fact in observation.get('world', [])
                if fact.get('op') == 'init' and fact.get('item')
                and fact.get('item') in ITEM_SURFACES
            }
            retrieved[category] = sorted(values)
        elif category == 'action':
            retrieved[category] = list(ACTION_SURFACES)
        else:
            retrieved[category] = []
    return retrieved


def _candidate_structure_and_native(category, target, observation, model, core,
                                    select_objective, native_evaluate):
    text = observation['utterance']
    world = observation['world']
    observed = observation['observed']
    tokens = tokenize(text)
    surface = observation.get('_surface')
    expanded = replace_surface(text, surface, target)
    objective, chosen, _all = select_objective(model, None, expanded, 'frozen')
    structure_ok = False
    if category == 'attribute':
        structure_ok = bool(
            objective is not None
            and objective.get('op') in ('current', 'initial')
            and objective.get('attribute') == target
            and objective.get('item') in ITEM_SURFACES
            and objective.get('item') in tokens)
    elif category == 'item':
        structure_ok = bool(
            objective is not None
            and objective.get('op') in ('current', 'initial')
            and objective.get('item') == target
            and objective.get('attribute') in ATTRIBUTE_SURFACES
            and objective.get('attribute') in tokens)
    elif category == 'action':
        structure_ok = bool(
            objective is not None
            and objective.get('op') in ('add', 'sub'))
    native = (native_evaluate(core, dict(world=world), objective)
              if structure_ok else
              dict(executed=False, answer=None, status=None, issue=None))
    matches = bool(
        structure_ok and native['executed']
        and native['answer'] == observed)
    return dict(
        expanded_text=expanded, objective=objective,
        structure_ok=structure_ok,
        native_status=native['status'],
        native_executed=native['executed'],
        native_answer=native['answer'],
        observed=observed,
        matches=matches)


def verify_category_candidates(surface, retrieved, observations, model, core,
                               select_objective, native_evaluate):
    records = []
    unsupported = []
    index = 0
    for category, candidates in retrieved.items():
        if category in ('relation', 'unknown_concept'):
            unsupported.append(dict(
                category=category, candidates=[], represented=False,
                reason='no native verifier in current direct-frozen path'))
            continue
        for target in candidates:
            attempts = []
            for observation in observations:
                obs = dict(observation)
                obs['_surface'] = surface
                attempts.append(_candidate_structure_and_native(
                    category, target, obs, model, core,
                    select_objective, native_evaluate))
            matched_ids = [
                observation['id']
                for observation, attempt in zip(observations, attempts)
                if attempt['matches']
            ]
            anchors = sorted(matched_ids)
            goals = [observation['id'] for observation in observations]
            relations = []
            if len(anchors) > 1:
                for left in anchors:
                    for right in anchors:
                        if left != right:
                            relations.append((left, right))
            relations = sorted(set(relations))
            effects = []
            if category == 'action':
                effects = sorted({
                    attempt['objective']['op']
                    for attempt in attempts
                    if attempt['objective'] is not None
                    and attempt['objective'].get('op') in ('add', 'sub')
                })
            records.append(dict(
                candidate_index=index,
                candidate_ast=f'{category}:{target}',
                category=category, target=target,
                all_match=bool(attempts) and all(
                    attempt['matches'] for attempt in attempts),
                anchors=anchors, goals=goals, relations=relations,
                effects=effects, attempts=attempts))
            index += 1
    return dict(records=records, unsupported=unsupported)


def select_reconcile_categories(surface, observations, verified, relational,
                                case_id, previous=None):
    records = verified['records']
    unsupported = verified.get('unsupported', [])
    observation_ids = [observation['id'] for observation in observations]
    if records:
        candidate_infos = [
            dict(candidate_index=record['candidate_index'],
                 ast=record['candidate_ast'],
                 anchors=record['anchors'],
                 goals=record['goals'],
                 relations=record['relations'])
            for record in records
        ]
        hrl_result = relational.select(
            candidate_infos, case_id, permutation_seed=0)
        reachable_counts = list(hrl_result['reachable_counts'])
        goal_count = len(observation_ids)
        full_indices = [index for index, count in enumerate(reachable_counts)
                        if count == goal_count]
        calls_delta = sum(int(run.get('calls_delta', 0))
                          for run in hrl_result['runs'])
    else:
        hrl_result = dict(status='NO_CANDIDATES', selected_index=None,
                          reachable_counts=[], tie=False, runs=[])
        reachable_counts = []
        goal_count = len(observation_ids)
        full_indices = []
        calls_delta = 0
    full_records = [records[index] for index in full_indices]
    full_categories = sorted({record['category'] for record in full_records})
    compatible_surfaces = []
    compatible_effects = []
    if len(full_categories) == 1:
        category = full_categories[0]
        compatible_surfaces = sorted(
            record['target'] for record in full_records)
        if category == 'action':
            compatible_effects = sorted({
                effect for record in full_records
                for effect in record['effects']})
            status = ('effect_resolved' if len(compatible_effects) == 1
                      else 'ambiguous_effect')
            resolved = bool(len(compatible_effects) == 1)
            effect_resolved = resolved
        else:
            status = ('resolved_unique' if len(compatible_surfaces) == 1
                      else 'partial')
            resolved = len(compatible_surfaces) == 1
            effect_resolved = False
        category_status = 'category_resolved'
        resolved_category = category
    elif len(full_categories) > 1:
        status = 'category_ambiguous'
        category_status = 'category_ambiguous'
        resolved_category = None
        resolved = False
        effect_resolved = False
    else:
        status = 'category_unknown'
        category_status = 'category_unknown'
        resolved_category = None
        resolved = False
        effect_resolved = False
    committed = resolved
    provisional = bool(full_categories)
    retracted = bool(
        previous and previous.get('committed') and not committed)
    changed = bool(
        previous is not None and (
            previous.get('category') != resolved_category
            or previous.get('compatible_surfaces') != compatible_surfaces
            or previous.get('status') != status))
    candidate_summary = []
    for record, run in zip(records, hrl_result.get('runs', [])):
        candidate_summary.append(dict(
            category=record['category'], target=record['target'],
            all_match=record['all_match'],
            anchors=list(record['anchors']), goals=list(record['goals']),
            effects=list(record['effects']),
            reachable_goals=run.get('reachable_goals', 0),
            bfs_witness_goals=run.get('bfs_witness_goals', 0),
            bfs_matches_hrl=run.get('bfs_matches_hrl', False),
            calls_delta=run.get('calls_delta', 0),
            distances=run.get('distances', []),
            attempts=record['attempts']))
    return dict(
        word=surface, role=resolved_category, category=resolved_category,
        category_status=category_status, status=status,
        compatible_surfaces=compatible_surfaces,
        compatible_effects=compatible_effects,
        unique_surface=len(compatible_surfaces) == 1,
        resolved=resolved, committed=committed, provisional=provisional,
        effect_resolved=effect_resolved,
        full_verb_meaning_claimed=False,
        hypothesis_space=[f"{record['category']}:{record['target']}"
                          for record in records],
        category_candidates={
            category: sorted(record['target'] for record in records
                             if record['category'] == category)
            for category in CATEGORIES},
        unsupported_categories=unsupported,
        observation_ids=observation_ids,
        observation_count=len(observations),
        candidates=candidate_summary,
        previous_status=previous.get('status') if previous else None,
        previous_category=previous.get('category') if previous else None,
        retracted=retracted, changed=changed,
        hrl_selection=dict(
            status=hrl_result['status'],
            selected_index=hrl_result['selected_index'],
            reachable_counts=reachable_counts,
            tie=hrl_result['tie'],
            calls_delta=calls_delta,
            goal_count=goal_count,
            full_goal_candidates=[f"{record['category']}:{record['target']}"
                                  for record in full_records],
            full_goal_categories=full_categories,
            bfs_witness_counts=hrl_result.get('bfs_witness_counts', []),
            readout_policy=(
                'HRL predicted reachable goals; full-goal candidates grouped '
                'by category; exactly one category -> category_resolved; '
                'multiple categories -> category_ambiguous; none -> '
                'category_unknown; ties retained; no Python fallback')))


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
                       seed_base=145001, stage_index=0):
    composer = _get_composer(core)
    if composer is None:
        raise RuntimeError('Native HRL composer is unavailable on core')
    work = dict(surface=stream['surface'], observations=observations,
                previous=previous)
    failed = set()
    events = []
    controller_calls = 0

    def op_generate(current):
        return generate_category_hypotheses(
            current['surface'], current['observations'])

    def op_retrieve(current):
        return retrieve_category_knowledge(
            current['categories'], current['observations'])

    def op_verify(current):
        return verify_category_candidates(
            current['surface'], current['retrieved'],
            current['observations'], model, core, select_objective,
            native_evaluate)

    def op_select(current):
        return select_reconcile_categories(
            current['surface'], current['observations'],
            current['verified'], relational, case_id,
            previous=current.get('previous'))

    operations = {
        'generate_category_hypotheses': op_generate,
        'retrieve_knowledge': op_retrieve,
        'formulate_verify': op_verify,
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
            f'NEXUS-145B-{case_id}')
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
        raise RuntimeError('HRL-planned 145B stage did not reach result')
    return dict(result=work['result'], events=events,
                controller_calls=controller_calls)


def make_category_entry(result):
    return dict(
        word=result['word'],
        role=result.get('category'),
        category=result.get('category'),
        category_status=result.get('category_status'),
        status=result['status'],
        compatible_surfaces=list(result['compatible_surfaces']),
        compatible_effects=list(result['compatible_effects']),
        unique_surface=result['unique_surface'],
        resolved=result['resolved'],
        committed=result['committed'],
        effect_resolved=bool(result.get('effect_resolved')),
        full_verb_meaning_claimed=False,
        hypothesis_space=list(result.get('hypothesis_space') or []),
        observation_ids=list(result.get('observation_ids') or []),
        provenance=('category hypotheses from public observation evidence + '
                    'frozen model/VM verification + HRL Frontier selection'))


def save_category_journal(path, entries):
    with Path(path).open('x', encoding='utf-8') as stream:
        json.dump(dict(version='NEXUS-145B', induced=entries), stream,
                  indent=2, ensure_ascii=True, sort_keys=True)
        stream.write('\n')


def load_category_journal(path):
    path = Path(path)
    if not path.is_file():
        return {}
    payload = json.loads(path.read_text(encoding='utf-8'))
    return dict(payload.get('induced') or {})
