"""NEXUS-141 consequence-based action-semantics induction.

The new action word is never defined with `means`.  For each observation
episode an initial state and observed final quantity are treated as
independent evidence, while the action utterance stays advisory language
input.  Candidate hypotheses come from the frozen model's known transitive
action surface lexicon (`gets`, `receives`, `loses`, `eats`) — a small,
explicitly bounded hypothesis space.

For each candidate the action utterance is substituted, parsed by the frozen
direct-frozen model, and executed natively on the initial world.  A hypothesis
is compatible only when native execution reproduces every observed final
quantity.  Compatible hypotheses sharing one native effect (`add`/`sub`)
resolve the quantitative effect class; no claim is made about full lexical
synonymy or full verb meaning (e.g. receive vs buy vs find).  Held-out queries
are answered by consensus over compatible hypotheses through native execution.
"""

import json
from pathlib import Path

from model136 import tokenize
from corpus136 import ACTION_BY_WORD


KNOWN_ACTION_SURFACES = tuple(sorted(
    word for word, concept in ACTION_BY_WORD.items()
    if concept in ('act:add', 'act:sub')))


def replace_surface(text, surface, target):
    tokens = tokenize(text)
    return ' '.join(target if token == surface else token for token in tokens)


def evaluate_candidate(model, core, observation, surface, target,
                       select_objective, native_evaluate):
    expanded = replace_surface(observation['action_text'], surface, target)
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
        observation_id=observation.get('id'), expanded_text=expanded,
        objective=objective, native_status=native['status'],
        native_executed=native['executed'], native_answer=native['answer'],
        observed_final=observation['observed_final'], matches=matches)


def induce_action(episode, model, core, select_objective, native_evaluate,
                  hypothesis_space=None):
    space = tuple(hypothesis_space or KNOWN_ACTION_SURFACES)
    surface = episode['surface']
    records = []
    for target in space:
        attempts = [
            evaluate_candidate(
                model, core, observation, surface, target,
                select_objective, native_evaluate)
            for observation in episode['observations']
        ]
        all_match = bool(attempts) and all(
            attempt['matches'] for attempt in attempts)
        effects = sorted({
            attempt['objective']['op']
            for attempt in attempts
            if attempt['objective'] is not None
            and attempt['objective'].get('op') in ('add', 'sub')
        })
        records.append(dict(
            target=target, all_match=all_match, effects=effects,
            attempts=attempts))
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
    return dict(
        word=surface, status=status,
        compatible_surfaces=compatible_surfaces,
        compatible_effects=compatible_effects,
        unique_surface=len(compatible_surfaces) == 1,
        effect_resolved=effect_resolved,
        full_verb_meaning_claimed=False,
        hypothesis_space=list(space),
        observation_ids=[observation.get('id')
                         for observation in episode['observations']],
        candidates=records)


def journal_entry(induction):
    return dict(
        word=induction['word'],
        status=induction['status'],
        compatible_surfaces=list(induction['compatible_surfaces']),
        compatible_effects=list(induction['compatible_effects']),
        unique_surface=induction['unique_surface'],
        effect_resolved=induction['effect_resolved'],
        full_verb_meaning_claimed=False,
        hypothesis_space=list(induction['hypothesis_space']),
        observation_ids=list(induction['observation_ids']),
        provenance='observed consequences: initial state + action utterance + observed final quantity')


def save_journal(path, entries):
    path = Path(path)
    with path.open('x', encoding='utf-8') as stream:
        json.dump(dict(version='NEXUS-141', induced=entries), stream,
                  indent=2, ensure_ascii=True, sort_keys=True)
        stream.write('\n')


def load_journal(path):
    path = Path(path)
    if not path.is_file():
        return {}
    payload = json.loads(path.read_text(encoding='utf-8'))
    return dict(payload.get('induced') or {})


def _query_objective(model, probe, select_objective):
    objective, chosen, _all = select_objective(
        model, None, probe['query_text'], 'frozen')
    return objective


def _parse_action(model, probe, target, select_objective):
    expanded = replace_surface(
        probe['action_text'], probe['action_surface'], target)
    objective, chosen, _all = select_objective(
        model, None, expanded, 'frozen')
    return expanded, objective


def _execute_query(core, probe, action_objective, query_objective,
                   native_evaluate):
    if (action_objective is None
            or action_objective.get('op') not in ('add', 'sub')
            or query_objective is None):
        return dict(executed=False, answer=None, status=None, issue=None)
    world = list(probe['initial_world']) + [action_objective]
    return native_evaluate(core, dict(world=world), query_objective)


def evaluate_baseline_probe(core, model, probe, select_objective,
                            native_evaluate):
    query_objective = _query_objective(model, probe, select_objective)
    expanded, action_objective = _parse_action(
        model, probe, probe['action_surface'], select_objective)
    native = _execute_query(
        core, probe, action_objective, query_objective, native_evaluate)
    action_exact = action_objective == probe['expected_action_objective']
    query_exact = query_objective == probe['expected_query_objective']
    answer_ok = bool(
        native['executed'] and native['answer'] == probe['expected_answer']
        and action_exact and query_exact)
    return dict(
        id=probe['id'], category=probe['category'], mode='baseline',
        status='evaluated' if query_objective is not None else 'unresolved',
        action_surface=probe['action_surface'],
        query_text=probe['query_text'],
        action_text=probe['action_text'], expanded_action=expanded,
        action_objective=action_objective,
        action_objective_exact=action_exact,
        query_objective=query_objective, query_objective_exact=query_exact,
        native_status=native['status'], native_executed=native['executed'],
        native_answer=native['answer'],
        hypothesis_answers={},
        consensus_answer=native['answer'],
        expected_answer=probe['expected_answer'],
        answer_correct=answer_ok)


def evaluate_induced_probe(core, model, probe, induced, select_objective,
                           native_evaluate):
    query_objective = _query_objective(model, probe, select_objective)
    hypothesis = induced.get(probe['action_surface'])
    query_exact = query_objective == probe['expected_query_objective']
    if (not hypothesis or not hypothesis.get('effect_resolved')
            or not hypothesis.get('compatible_surfaces')):
        return dict(
            id=probe['id'], category=probe['category'], mode='induced',
            status='no_commitment', action_surface=probe['action_surface'],
            query_text=probe['query_text'], action_text=probe['action_text'],
            expanded_action=None, action_objective=None,
            action_objective_exact=False,
            query_objective=query_objective,
            query_objective_exact=query_exact,
            native_status=None, native_executed=False, native_answer=None,
            hypothesis_answers={}, consensus_answer=None,
            expected_answer=probe['expected_answer'], answer_correct=False)
    surfaces = list(hypothesis['compatible_surfaces'])
    records = []
    hypothesis_answers = {}
    for target in surfaces:
        expanded, action_objective = _parse_action(
            model, probe, target, select_objective)
        action_exact = action_objective == probe['expected_action_objective']
        native = _execute_query(
            core, probe, action_objective, query_objective, native_evaluate)
        hypothesis_answers[target] = (
            native['answer'] if native['executed'] else None)
        records.append(dict(
            target=target, expanded_action=expanded,
            action_objective=action_objective,
            action_objective_exact=action_exact,
            native_status=native['status'], native_executed=native['executed'],
            native_answer=native['answer']))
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
    action_exact_all = bool(records) and all(
        record['action_objective_exact'] for record in records)
    executed_all = bool(records) and all(
        record['native_executed'] for record in records)
    answer_ok = bool(
        consensus is not None and consensus == probe['expected_answer']
        and action_exact_all and query_exact and executed_all)
    return dict(
        id=probe['id'], category=probe['category'], mode='induced',
        status=status, action_surface=probe['action_surface'],
        query_text=probe['query_text'], action_text=probe['action_text'],
        expanded_action=(records[0]['expanded_action'] if records else None),
        action_objective=(records[0]['action_objective']
                          if records else None),
        action_objective_exact=action_exact_all,
        query_objective=query_objective,
        query_objective_exact=query_exact,
        native_status=(records[0]['native_status'] if records else None),
        native_executed=executed_all,
        native_answer=consensus,
        hypothesis_answers=hypothesis_answers,
        hypothesis_records=records,
        consensus_answer=consensus,
        expected_answer=probe['expected_answer'],
        answer_correct=answer_ok)


def evaluate_query_probes(core, model, probes, induced, select_objective,
                          native_evaluate, mode):
    records = []
    counts = dict(total=0, objective_exact=0, action_objective_exact=0,
                  native_executed=0, answer_correct=0)
    categories = {}
    for probe in probes:
        if mode == 'baseline':
            record = evaluate_baseline_probe(
                core, model, probe, select_objective, native_evaluate)
        else:
            record = evaluate_induced_probe(
                core, model, probe, induced, select_objective,
                native_evaluate)
        records.append(record)
        category = probe['category']
        bucket = categories.setdefault(category, dict(
            total=0, objective_exact=0, action_objective_exact=0,
            native_executed=0, answer_correct=0))
        values = dict(
            objective_exact=int(record['query_objective_exact']),
            action_objective_exact=int(record['action_objective_exact']),
            native_executed=int(record['native_executed']),
            answer_correct=int(record['answer_correct']))
        bucket['total'] += 1
        counts['total'] += 1
        for key, value in values.items():
            bucket[key] += value
            counts[key] += value
    total = max(1, counts['total'])
    return dict(
        mode=mode,
        overall=dict(counts, **{
            'objective_exact_rate': counts['objective_exact'] / total,
            'action_objective_exact_rate':
                counts['action_objective_exact'] / total,
            'native_executed_rate': counts['native_executed'] / total,
            'answer_correct_rate': counts['answer_correct'] / total,
        }),
        by_category=categories,
        records=records)
