"""NEXUS-143 role-aware progressive semantic differentiation.

Extends NEXUS-142 action-effect evidence to attribute and item surfaces:
- attribute evidence substitutes candidate attributes in an observed query
  against a multi-color world and matches the independently observed answer;
- item evidence substitutes candidate items in an observed query against a
  multi-item world and matches the independently observed answer;
- action evidence reuses NEXUS-141-style substitution/observed final quantity.

Native semantics make attributes and items individually distinguishable, so
progressive cumulative evidence can resolve a unique surface.  Action surfaces
`gets`/`receives` (and `loses`/`eats`) share identical native quantity effects,
so quantity evidence cannot distinguish lexical synonyms; that ceiling is
reported explicitly.

Hypothesis enumeration/update is external capability code; the frozen model
parses substituted utterances and the native VM executes/verifies.  No claim
of native HRL hypothesis generation is made.
"""

import json
from pathlib import Path

from corpus136 import OBJECTS, ATTRIBUTES
from induce141 import KNOWN_ACTION_SURFACES, replace_surface


ATTRIBUTE_SURFACES = tuple(sorted(row[1] for row in ATTRIBUTES))
ITEM_SURFACES = tuple(sorted(row[1] for row in OBJECTS))
ACTION_SURFACES = tuple(sorted(KNOWN_ACTION_SURFACES))


def hypothesis_space(role):
    if role == 'attribute':
        return ATTRIBUTE_SURFACES
    if role == 'item':
        return ITEM_SURFACES
    if role == 'action':
        return ACTION_SURFACES
    raise ValueError(f'Unknown role: {role}')


def evaluate_candidate(role, surface, target, observation, model, core,
                       select_objective, native_evaluate):
    if role in ('attribute', 'item'):
        expanded = replace_surface(
            observation['query_text'], surface, target)
        objective, chosen, _all = select_objective(
            model, None, expanded, 'frozen')
        structure_ok = bool(
            objective is not None
            and objective.get('op') in ('current', 'initial'))
        if role == 'attribute':
            structure_ok = bool(
                structure_ok and objective.get('attribute') == target
                and objective.get('item') in ITEM_SURFACES)
        else:
            structure_ok = bool(
                structure_ok and objective.get('item') == target
                and objective.get('attribute') in ATTRIBUTE_SURFACES)
        native = (native_evaluate(
            core, dict(world=observation['world']), objective)
            if structure_ok else
            dict(executed=False, answer=None, status=None, issue=None))
        matches = bool(
            structure_ok and native['executed']
            and native['answer'] == observation['observed_answer'])
        return dict(
            observation_id=observation.get('id'),
            expanded_text=expanded, objective=objective,
            structure_ok=structure_ok,
            native_status=native['status'],
            native_executed=native['executed'],
            native_answer=native['answer'],
            observed_answer=observation['observed_answer'],
            matches=matches)
    if role == 'action':
        expanded = replace_surface(
            observation['action_text'], surface, target)
        objective, chosen, _all = select_objective(
            model, None, expanded, 'frozen')
        action_like = bool(
            objective is not None
            and objective.get('op') in ('add', 'sub'))
        native = (native_evaluate(
            core, dict(world=observation['initial_world']), objective)
            if action_like else
            dict(executed=False, answer=None, status=None, issue=None))
        matches = bool(
            action_like and native['executed']
            and native['answer'] == observation['observed_final'])
        return dict(
            observation_id=observation.get('id'),
            expanded_text=expanded, objective=objective,
            structure_ok=action_like,
            native_status=native['status'],
            native_executed=native['executed'],
            native_answer=native['answer'],
            observed_final=observation['observed_final'],
            matches=matches)
    raise ValueError(f'Unknown role: {role}')


def induce_stage(stream, observations, model, core, select_objective,
                 native_evaluate, previous=None):
    role = stream['role']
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
            previous_status=previous_status, retracted=False, changed=False)
    records = []
    for target in space:
        attempts = [
            evaluate_candidate(
                role, surface, target, observation, model, core,
                select_objective, native_evaluate)
            for observation in observations
        ]
        all_match = bool(attempts) and all(
            attempt['matches'] for attempt in attempts)
        if role == 'action':
            effects = sorted({
                attempt['objective']['op']
                for attempt in attempts
                if attempt['objective'] is not None
                and attempt['objective'].get('op') in ('add', 'sub')
            })
        else:
            effects = []
        records.append(dict(
            target=target, all_match=all_match, effects=effects,
            attempts=attempts))
    compatible = [record for record in records if record['all_match']]
    compatible_surfaces = sorted(record['target'] for record in compatible)
    if role == 'action':
        compatible_effects = sorted({
            effect for record in compatible for effect in record['effects']})
        if compatible_surfaces:
            status = ('effect_resolved' if len(compatible_effects) == 1
                      else 'ambiguous_effect')
        else:
            status = 'inconsistent'
        resolved = bool(
            compatible_surfaces and len(compatible_effects) == 1)
        effect_resolved = resolved
    else:
        compatible_effects = []
        if len(compatible_surfaces) == 1:
            status = 'resolved_unique'
        elif compatible_surfaces:
            status = 'partial'
        else:
            status = 'inconsistent'
        resolved = len(compatible_surfaces) == 1
        effect_resolved = False
    committed = resolved
    provisional = bool(compatible_surfaces)
    retracted = bool(
        previous and previous.get('committed') and not committed)
    changed = bool(
        previous is not None and (
            previous.get('compatible_surfaces') != compatible_surfaces
            or previous.get('status') != status))
    return dict(
        word=surface, role=role, status=status,
        compatible_surfaces=compatible_surfaces,
        compatible_effects=compatible_effects,
        unique_surface=len(compatible_surfaces) == 1,
        resolved=resolved, committed=committed, provisional=provisional,
        effect_resolved=effect_resolved,
        full_verb_meaning_claimed=False,
        hypothesis_space=list(space), observation_ids=observation_ids,
        observation_count=len(observations), candidates=records,
        previous_status=previous_status, retracted=retracted,
        changed=changed)


def journal_entry(result):
    return dict(
        word=result['word'],
        role=result['role'],
        status=result['status'],
        compatible_surfaces=list(result['compatible_surfaces']),
        compatible_effects=list(result['compatible_effects']),
        unique_surface=result['unique_surface'],
        resolved=result['resolved'],
        committed=result['committed'],
        full_verb_meaning_claimed=False,
        hypothesis_space=list(result['hypothesis_space']),
        observation_ids=list(result['observation_ids']),
        provenance=('observed evidence: query substitution + independent '
                    'world/observed answer (attribute/item) or initial state + '
                    'action utterance + observed final (action)'))


def save_journal(path, entries):
    path = Path(path)
    with path.open('x', encoding='utf-8') as stream:
        json.dump(dict(version='NEXUS-143', induced=entries), stream,
                  indent=2, ensure_ascii=True, sort_keys=True)
        stream.write('\n')


def load_journal(path):
    path = Path(path)
    if not path.is_file():
        return {}
    payload = json.loads(path.read_text(encoding='utf-8'))
    return dict(payload.get('induced') or {})


def _evaluate_induced_query(core, model, probe, entry, select_objective,
                            native_evaluate):
    expected = probe['expected_objective']
    role = probe['role']
    surface = probe['surface']
    if not entry or not entry.get('compatible_surfaces'):
        return dict(
            id=probe['id'], category=probe['category'], mode='induced',
            status='no_commitment', role=role, surface=surface,
            query_text=probe['query_text'], expanded_query=None,
            hypothesis_answers={}, hypothesis_records=[],
            consensus_answer=None,
            expected_answer=probe['expected_answer'],
            objective_exact=False, answer_correct=False)
    surfaces = list(entry['compatible_surfaces'])
    hypothesis_answers = {}
    records = []
    for target in surfaces:
        expanded = replace_surface(probe['query_text'], surface, target)
        objective, chosen, _all = select_objective(
            model, None, expanded, 'frozen')
        structure_ok = bool(
            objective is not None
            and objective.get('op') == expected['op']
            and objective.get('owner') == expected['owner'])
        if role == 'attribute':
            structure_ok = bool(
                structure_ok and objective.get('attribute') == target
                and objective.get('item') == expected['item'])
        else:
            structure_ok = bool(
                structure_ok and objective.get('item') == target
                and objective.get('attribute') == expected['attribute'])
        native = (native_evaluate(
            core, dict(world=probe['world']), objective)
            if structure_ok else
            dict(executed=False, answer=None, status=None, issue=None))
        answer = native['answer'] if native['executed'] else None
        hypothesis_answers[target] = answer
        records.append(dict(
            target=target, expanded_text=expanded, objective=objective,
            structure_ok=structure_ok, native_status=native['status'],
            native_executed=native['executed'], native_answer=answer))
    answers = list(hypothesis_answers.values())
    if (answers and all(answer is not None for answer in answers)
            and all(answer == answers[0] for answer in answers)):
        consensus = answers[0]
        status = 'evaluated'
    elif any(answer is None for answer in answers):
        consensus = None
        status = 'unresolved'
    else:
        consensus = None
        status = 'hypothesis_divergence'
    structural_all = bool(records) and all(
        record['structure_ok'] for record in records)
    executed_all = bool(records) and all(
        record['native_executed'] for record in records)
    objective_exact = bool(len(surfaces) == 1 and structural_all)
    answer_ok = bool(
        consensus is not None and consensus == probe['expected_answer']
        and structural_all and executed_all)
    return dict(
        id=probe['id'], category=probe['category'], mode='induced',
        status=status, role=role, surface=surface,
        query_text=probe['query_text'],
        expanded_query=(records[0]['expanded_text'] if records else None),
        hypothesis_answers=hypothesis_answers,
        hypothesis_records=records,
        consensus_answer=consensus,
        expected_answer=probe['expected_answer'],
        objective_exact=objective_exact, answer_correct=answer_ok)


def evaluate_query_probes(core, model, probes, hypotheses, select_objective,
                          native_evaluate, mode):
    records = []
    counts = dict(total=0, objective_exact=0, answer_correct=0,
                  no_commitment=0)
    for probe in probes:
        if mode == 'baseline':
            expanded = probe['query_text']
            objective, chosen, _all = select_objective(
                model, None, expanded, 'frozen')
            native = (native_evaluate(
                core, dict(world=probe['world']), objective)
                if objective is not None else
                dict(executed=False, answer=None, status=None, issue=None))
            consensus = native['answer'] if native['executed'] else None
            objective_exact = bool(
                objective == probe['expected_objective'])
            answer_ok = bool(
                objective_exact and native['executed']
                and native['answer'] == probe['expected_answer'])
            record = dict(
                id=probe['id'], category=probe['category'], mode='baseline',
                status=('evaluated' if objective is not None
                        else 'unresolved'),
                role=probe['role'], surface=probe['surface'],
                query_text=probe['query_text'], expanded_query=expanded,
                hypothesis_answers={}, hypothesis_records=[],
                consensus_answer=consensus,
                expected_answer=probe['expected_answer'],
                objective_exact=objective_exact, answer_correct=answer_ok)
        else:
            entry = hypotheses.get(probe['surface'])
            record = _evaluate_induced_query(
                core, model, probe, entry, select_objective, native_evaluate)
        records.append(record)
        counts['total'] += 1
        counts['objective_exact'] += int(record['objective_exact'])
        counts['answer_correct'] += int(record['answer_correct'])
        counts['no_commitment'] += int(
            record['consensus_answer'] is None)
    total = max(1, counts['total'])
    return dict(
        mode=mode,
        overall=dict(counts, **{
            'objective_exact_rate': counts['objective_exact'] / total,
            'answer_correct_rate': counts['answer_correct'] / total,
        }),
        records=records)
