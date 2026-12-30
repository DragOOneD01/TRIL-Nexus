"""NEXUS-146R2 live first-contact session (bounded interactive harness).

The owner types directly at the prompt. The same frozen direct-frozen model,
native VM, NEXUS-145B category/hypothesis loop and frozen HRL Frontier selection
are used as in the experiment arms; no training, no external LLM, no internet,
no answer lookup.
Commands: /help, /examples, /state, /reset, /quit.

Bounded grammar (language146r2.py):
- teaching evidence: inventory + question + answer, or initial inventory +
  action word + final sentence, e.g.
  "Aster owns four blue apples, four green apples and one red apple.
   How many glim apples does Aster have? The total is four."
  "Aster started with six red apples. Aster nax two red apples.
   Afterwards Aster has eight red apples."
- inventory statements are remembered as conversation world context:
  "Aster has four blue apples and two green apples."
- direct questions: "How many blue apples does Aster have?" (known words,
  answered from remembered world facts or facts given in the same line), or
  after acquisition: "How many glim apples does Aster have?" /
  "Aster has three red apples. Aster nax two red apples.
   How many red apples does Aster have left?"
- anything outside the bounded grammar fails closed with a note; no fabrication.
"""

import argparse
import importlib.util
import json
import os
from pathlib import Path
import sys
import time
import traceback


HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))
if str(ROOT) not in sys.path:
    sys.path.insert(1, str(ROOT))

_spec = importlib.util.spec_from_file_location('_nexus146r2_run', HERE / 'run.py')
_rn = importlib.util.module_from_spec(_spec)
sys.modules[_spec.name] = _rn
_spec.loader.exec_module(_rn)
_runner = _rn._runner

import language146r2 as lang
from corpus091r3 import sha, write
from harness145b import run_hrl_loop_stage, make_category_entry
from induce141 import replace_surface
from study091r4 import setup


VERSION = 'NEXUS-146R2'
DEFAULT_FIT = _runner.DEFAULT_FIT


HELP = """Comenzi:
  /help      afiseaza acest ajutor
  /examples  exemple de linii de invatare si intrebari
  /state     lumea memorata, ultimul owner, jurnalul dobandit, ultimele rezultate
  /reset     goleste starea conversatiei (jurnal, observatii, memorie)
  /quit      inchide sesiunea si scrie raportul

Gramatica limitata (engleza):
  - invatare atribut/item: inventar + intrebare + raspuns
  - invatare actiune: inventar initial + actiune cu cuvant nou + propozitie finala
  - memorie inventar: "Aster has four blue apples and two green apples."
  - intrebare directa: "How many blue apples does Aster have?"
  - intrebare dupa invatare: "How many glim apples does Aster have?"
  - orice iese din gramatica este refuzat onest (fail-closed)."""


EXAMPLES = """Exemple (puteti inventa si alte cuvinte/numere):

# atribut (invatare pe doua observatii consistente):
Aster owns four blue apples, four green apples and one red apple. How many glim apples does Aster have? The total is four.
Aster holds seven blue apples, one green apple and two red apples. How many glim apples does Aster have? That gives seven.
How many glim apples does Aster have?

# item:
Aster has three blue boxes, three blue cups and one blue apple. How many blue tora does Aster have? The answer is three.
Aster holds one blue box, eight blue cups and two blue apples. How many blue tora does Aster have? The total is eight.
How many blue tora does Aster have?

# actiune:
Aster started with six red apples. Aster nax two red apples. Afterwards Aster has eight red apples.
Aster started with five red apples. Aster nax two red apples. Now Aster has seven red apples.
Aster has three red apples. Aster nax two red apples. How many red apples does Aster have left?

# conversatie cu pronume si memorie:
Aster has four blue apples and two green apples.
How many blue apples does Aster have?"""


def _world_from_memory(world_by_owner, owner):
    facts = world_by_owner.get(owner) or {}
    return [dict(op='init', owner=owner, item=item, attribute=attribute,
                 quantity=int(quantity))
            for (item, attribute), quantity in sorted(facts.items())]


def _remember_world(world_by_owner, facts):
    for fact in facts or []:
        if fact.get('op') != 'init':
            continue
        owner = fact.get('owner')
        item = fact.get('item')
        attribute = fact.get('attribute')
        quantity = fact.get('quantity')
        if not (owner and item and attribute and quantity is not None):
            continue
        world_by_owner.setdefault(owner, {})[(item, attribute)] = int(quantity)


def _remember_action_result(world_by_owner, observation, action_text):
    tokens = lang._tokens(action_text)
    if len(tokens) >= 5 and observation.get('observed') is not None:
        owner = tokens[0]
        attribute = tokens[-2]
        item = tokens[-1]
        world_by_owner.setdefault(owner, {})[(item, attribute)] = int(
            observation['observed'])


def _question_owner(question):
    tokens = lang._tokens(question or '')
    for marker in ('does', 'did'):
        if marker in tokens:
            index = tokens.index(marker)
            if index + 1 < len(tokens):
                return tokens[index + 1]
    return None


def _outcome_summary(outcome):
    return dict(
        word=outcome.get('word'),
        category=outcome.get('category'),
        category_status=outcome.get('category_status'),
        status=outcome.get('status'),
        compatible_surfaces=list(outcome.get('compatible_surfaces') or []),
        compatible_effects=list(outcome.get('compatible_effects') or []),
        committed=bool(outcome.get('committed')),
        retracted=bool(outcome.get('retracted')),
        changed=bool(outcome.get('changed')),
        resolved=bool(outcome.get('resolved')),
        effect_resolved=bool(outcome.get('effect_resolved')),
        observation_count=outcome.get('observation_count'),
        hrl_status=(outcome.get('hrl_selection') or {}).get('status'),
    )


def _evaluate_surface_query(core, model, question, surface, entry, world,
                            select_objective, native_evaluate):
    role = entry.get('category') or entry.get('role')
    owner = _question_owner(question)
    targets = list(entry.get('compatible_surfaces') or [])
    hypothesis_answers = {}
    records = []
    for target in targets:
        expanded = replace_surface(question, surface, target)
        objective, chosen, _all = select_objective(
            model, None, expanded, 'frozen')
        structure_ok = bool(
            objective is not None
            and objective.get('op') in ('current', 'initial')
            and objective.get('owner') == owner)
        if role == 'attribute':
            structure_ok = bool(
                structure_ok and objective.get('attribute') == target
                and objective.get('item') is not None)
        elif role == 'item':
            structure_ok = bool(
                structure_ok and objective.get('item') == target
                and objective.get('attribute') is not None)
        native = (native_evaluate(core, dict(world=world), objective)
                  if structure_ok else
                  dict(executed=False, answer=None, status=None, issue=None))
        answer = native['answer'] if native['executed'] else None
        hypothesis_answers[target] = answer
        records.append(dict(
            target=target, expanded=expanded, objective=objective,
            structure_ok=structure_ok, native_executed=native['executed'],
            native_answer=answer))
    answers = list(hypothesis_answers.values())
    if (answers and all(answer is not None for answer in answers)
            and all(answer == answers[0] for answer in answers)):
        status = 'evaluated'
        consensus = answers[0]
    elif any(answer is None for answer in answers):
        status = 'unresolved'
        consensus = None
    else:
        status = 'hypothesis_divergence'
        consensus = None
    return dict(status=status, answer=consensus,
                hypothesis_answers=hypothesis_answers, records=records)


def _evaluate_action_query(core, model, question, action_text, surface, entry,
                           initial_world, select_objective, native_evaluate):
    targets = list(entry.get('compatible_surfaces') or [])
    query_objective, _chosen, _all = select_objective(
        model, None, question, 'frozen')
    hypothesis_answers = {}
    records = []
    for target in targets:
        expanded = replace_surface(action_text, surface, target)
        action_objective, _c, _a = select_objective(
            model, None, expanded, 'frozen')
        action_ok = bool(
            action_objective is not None
            and action_objective.get('op') in ('add', 'sub'))
        if action_ok and query_objective is not None:
            world = list(initial_world) + [action_objective]
            native = native_evaluate(core, dict(world=world), query_objective)
            answer = native['answer'] if native['executed'] else None
            native_executed = native['executed']
        else:
            answer = None
            native_executed = False
        hypothesis_answers[target] = answer
        records.append(dict(
            target=target, expanded_action=expanded,
            action_objective=action_objective,
            action_objective_ok=action_ok,
            native_executed=native_executed, native_answer=answer))
    answers = list(hypothesis_answers.values())
    if (answers and all(answer is not None for answer in answers)
            and all(answer == answers[0] for answer in answers)):
        status = 'evaluated'
        consensus = answers[0]
    elif any(answer is None for answer in answers):
        status = 'unresolved'
        consensus = None
    else:
        status = 'hypothesis_divergence'
        consensus = None
    return dict(status=status, answer=consensus,
                query_objective=query_objective,
                hypothesis_answers=hypothesis_answers, records=records)


def _state_text(state):
    lines = []
    world = state['world_by_owner']
    if world:
        lines.append('Lume memorata:')
        for owner in sorted(world):
            facts = '; '.join(
                f"{qty} {attr} {item}"
                for (item, attr), qty in sorted(world[owner].items()))
            lines.append(f"  {owner}: {facts}")
    else:
        lines.append('Lume memorata: (goala)')
    lines.append(f"Ultimul owner: {state['context'].get('last_owner')}")
    journal = state['journal']
    if journal:
        lines.append('Jurnal dobandit:')
        for word in sorted(journal):
            entry = journal[word]
            lines.append(
                f"  {word}: category={entry.get('category')} "
                f"status={entry.get('status')} "
                f"surfaces={entry.get('compatible_surfaces')} "
                f"effects={entry.get('compatible_effects')} "
                f"committed={entry.get('committed')}")
    else:
        lines.append('Jurnal dobandit: (gol)')
    obs = state['observations']
    if obs:
        lines.append('Observatii pe suprafata: ' + ', '.join(
            f"{word}={len(rows)}" for word, rows in sorted(obs.items())))
    last = state['last_results']
    if last:
        lines.append('Ultimul rezultat pe suprafata:')
        for word in sorted(last):
            summary = _outcome_summary(last[word])
            lines.append(
                f"  {word}: {summary['category']} / {summary['status']} / "
                f"surfaces={summary['compatible_surfaces']} "
                f"committed={summary['committed']} "
                f"retracted={summary['retracted']}")
    return '\n'.join(lines)


def _write_report(out, state, meta):
    counts = {}
    for turn in state['turns']:
        counts[turn.get('action')] = counts.get(turn.get('action'), 0) + 1
    integrity = meta.get('integrity_end') or {}
    provenance_ok = bool(
        meta.get('inventory_ok') and integrity.get('checkpoint_unchanged')
        and integrity.get('historical_unchanged')
        and integrity.get('sidecars_unchanged')
        and meta.get('integrity_start'))
    lines = [
        '# NEXUS-146R2 — Live first-contact session', '',
        'Exploratory bounded interactive session; not a sealed exam.',
        f"capability_result — `NOT_RUN` (interactive session; no sealed exam)",
        f"provenance_status — `{'VERIFIED' if provenance_ok else 'UNKNOWN'}`",
        'promotion — `NONE`', '',
        '## Session', '',
        f"- Output folder: `{out}`",
        f"- Turns: `{len(state['turns'])}`",
        f"- Actions: `{json.dumps(counts, ensure_ascii=True, sort_keys=True)}`",
        f"- Checkpoint: `{(meta.get('checkpoint') or {}).get('path')}`; "
        f"integrity start `{meta.get('integrity_start')}`; "
        f"unchanged end `{integrity.get('checkpoint_unchanged')}`",
        f"- Historical core unchanged end: `{integrity.get('historical_unchanged')}`",
        f"- All 16 checkpoint sidecars unchanged end: `{integrity.get('sidecars_unchanged')}`",
        f"- Inventory/interface markers OK: `{meta.get('inventory_ok')}`",
        '', '## Acquired journal at end', '']
    journal = state['journal']
    if journal:
        lines += ['| Word | Category | Status | Surfaces | Effects | Committed |',
                  '|---|---|---|---|---|---:|']
        for word in sorted(journal):
            entry = journal[word]
            lines.append(
                f"| `{word}` | `{entry.get('category')}` | "
                f"`{entry.get('status')}` | "
                f"`{entry.get('compatible_surfaces')}` | "
                f"`{entry.get('compatible_effects')}` | "
                f"{entry.get('committed')} |")
    else:
        lines.append('(no committed surface at end)')
    lines += ['', '## Turn log', '']
    if state['turns']:
        lines += ['| # | Input | Action | Result |',
                  '|---:|---|---|---|']
        for turn in state['turns']:
            text = str(turn.get('input', '')).replace('|', '\\|')
            result = str(turn.get('display', '')).replace('|', '\\|')
            lines.append(
                f"| {turn.get('turn')} | {text} | "
                f"`{turn.get('action')}` | {result} |")
    else:
        lines.append('(no turns)')
    lines += [
        '', '## Scope and limits', '',
        '- Live bounded interface using language146r2.py (transparent schema; no new neural model, no LLM, no internet, no answer lookup).',
        '- Same frozen direct-frozen model/checkpoint, native VM, NEXUS-145B category/hypothesis loop and frozen HRL Frontier selection as the arms; no training.',
        '- Evidence remains controlled grammar; unconstrained natural language is not understood and is refused fail-closed with notes.',
        '- Relation category remains unsupported; capability/hypothesis code remains external harness; no native core hypothesis-generation claim; human semantic audit pending; promotion `NONE`.',
        '']
    with (out / 'LIVE_REPORT.md').open('x', encoding='utf-8') as stream:
        stream.write('\n'.join(lines) + '\n')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--device', choices=('cuda', 'cpu'), default='cuda')
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--fit-dir', type=Path, default=DEFAULT_FIT)
    parser.add_argument('--checkpoints', type=Path, default=None)
    parser.add_argument('--hrl-seed', type=int, default=146001)
    args = parser.parse_args()
    out = args.out.resolve()
    if HERE / 'runs' not in out.parents:
        parser.error('--out must be a child of NEXUS-146R2/runs')
    args.fit_dir = args.fit_dir.resolve()
    out.mkdir(parents=True, exist_ok=False)
    start = time.monotonic()

    inventory = _runner.build_inventory(ROOT, args.fit_dir)
    inventory_ok = bool(
        inventory.get('all_components_present')
        and inventory.get('all_markers_ok')
        and inventory.get('all_checkpoints_unchanged'))
    release, core, base, lexical, family, head = setup(args.device)
    model, info = _runner._load_direct_frozen(core, args.fit_dir)
    selector = _runner.FrontierEvidenceSelector(
        device=args.device, checkpoints=args.checkpoints, seed=args.hrl_seed)
    relational = _runner.LocalRelationalSelector(selector)
    select_objective = _runner.select_objective
    native_evaluate = _runner._native_evaluate
    config = selector.config()
    integrity_start = bool(
        sha(Path(info['path'])) == info['sha256'] and core.unchanged())

    state = dict(
        journal={}, observations={}, last_results={}, world_by_owner={},
        context={'last_owner': None}, turns=[])

    print(f'{VERSION} — first contact live (frozen direct-frozen checkpoint)')
    print(f"checkpoint: {info['path']} | step {info['step']} | "
          f"integrity {info['integrity']}")
    print(f"HRL Frontier frozen={config.get('frozen')} "
          f"new_parameters={config.get('new_parameters')} "
          f"weight_updates={config.get('weight_updates')}")
    print('Scrieti /help pentru ajutor, /examples pentru exemple, /quit pentru iesire.')
    print('')

    transcript_path = out / 'transcript.jsonl'

    def log_turn(record):
        state['turns'].append(record)
        with transcript_path.open('a', encoding='utf-8') as stream:
            stream.write(json.dumps(record, ensure_ascii=False,
                                    default=str) + '\n')

    def handle_line(line):
        turn_id = len(state['turns']) + 1
        surfaces = lang.detect_surfaces(line)
        parse_surface = surfaces[0] if surfaces else ''
        parsed = lang.parse_evidence(
            line, parse_surface, observation_id=None, context=state['context'])

        # Complete extraction, or completion from remembered world context.
        observation = parsed.get('observation')
        extraction_note = None
        if (observation is None and parsed.get('status') == 'incomplete'
                and parsed.get('observed') is not None
                and not parsed.get('world')):
            ref = parsed.get('question') or parsed.get('action')
            if ref:
                owner = (_question_owner(ref) if parsed.get('question')
                         else lang._tokens(ref)[0])
                mem_world = _world_from_memory(
                    state['world_by_owner'], owner)
                if mem_world:
                    observation = dict(
                        id=None, utterance=ref, world=mem_world,
                        observed=int(parsed['observed']))
                    extraction_note = 'observation completed from remembered world facts'

        if observation is not None:
            if len(surfaces) != 1:
                if not surfaces:
                    reason = 'could not identify a surface word in the evidence line'
                else:
                    reason = f'multiple candidate surface words: {surfaces}'
                display = f'refused evidence: {reason}'
                print(f'[refused] {display}')
                return dict(turn=turn_id, input=line, action='evidence_refused',
                            detected_surfaces=surfaces,
                            parse_status=parsed.get('status'),
                            parse_notes=parsed.get('notes', []),
                            display=display)
            surface = surfaces[0]
            obs = dict(observation)
            obs_list = state['observations'].setdefault(surface, [])
            obs['id'] = f'live-{surface}-{len(obs_list)}'
            obs_list.append(obs)
            previous = state['last_results'].get(surface)
            planned = run_hrl_loop_stage(
                dict(id=surface, surface=surface), obs_list, model, core,
                select_objective, native_evaluate, relational,
                case_id=f'live-{surface}-{len(obs_list)}',
                previous=previous, seed_base=146001,
                stage_index=len(obs_list) - 1)
            outcome = planned['result']
            state['last_results'][surface] = outcome
            if outcome.get('committed'):
                state['journal'][surface] = make_category_entry(outcome)
            else:
                state['journal'].pop(surface, None)
            _remember_world(state['world_by_owner'], obs['world'])
            if parsed.get('action'):
                _remember_action_result(
                    state['world_by_owner'], obs, parsed['action'])
            summary = _outcome_summary(outcome)
            print(f"[evidence] word='{surface}' observation={obs['id']} "
                  f"(utterance='{obs['utterance']}', world={obs['world']}, "
                  f"observed={obs['observed']})")
            if extraction_note:
                print(f"[note] {extraction_note}")
            if parsed.get('notes'):
                print(f"[note] extractor: {'; '.join(parsed['notes'])}")
            print(f"[cognition] category={summary['category']} "
                  f"status={summary['status']} "
                  f"category_status={summary['category_status']} "
                  f"surfaces={summary['compatible_surfaces']} "
                  f"effects={summary['compatible_effects']} "
                  f"committed={summary['committed']} "
                  f"retracted={summary['retracted']} "
                  f"changed={summary['changed']} "
                  f"observations={summary['observation_count']} "
                  f"hrl={summary['hrl_status']}")
            display = (
                f"category={summary['category']} status={summary['status']} "
                f"surfaces={summary['compatible_surfaces']} "
                f"effects={summary['compatible_effects']} "
                f"committed={summary['committed']} "
                f"retracted={summary['retracted']}")
            return dict(turn=turn_id, input=line, action='evidence_learning',
                        detected_surfaces=surfaces,
                        surface=surface,
                        parse_status=parsed.get('status'),
                        parse_notes=parsed.get('notes', []),
                        extraction_note=extraction_note,
                        observation=obs,
                        outcome=summary,
                        display=display)

        if parsed.get('status') in ('contradiction', 'ambiguous'):
            notes = parsed.get('notes', [])
            display = (f"refused {parsed['status']} evidence: "
                       f"{'; '.join(notes)}")
            print(f'[refused] {display}')
            return dict(turn=turn_id, input=line, action='evidence_refused',
                        detected_surfaces=surfaces,
                        parse_status=parsed.get('status'),
                        parse_notes=notes, display=display)

        # A question without an embedded answer: live query / direct QA.
        if '?' in line and parsed.get('question'):
            question = parsed['question']
            owner = _question_owner(question)
            facts_line = parsed.get('world') or []
            if facts_line:
                _remember_world(state['world_by_owner'], facts_line)
            if facts_line:
                if owner:
                    world = [fact for fact in facts_line
                             if fact.get('owner') == owner] or facts_line
                else:
                    world = facts_line
            else:
                world = (_world_from_memory(state['world_by_owner'], owner)
                         if owner else [])
            if not world:
                display = (f"no world facts for owner '{owner}'; provide an "
                           f"inventory statement first")
                print(f'[query refused] {display}')
                return dict(turn=turn_id, input=line,
                            action='query_refused', detected_surfaces=surfaces,
                            question=question, parse_status=parsed.get('status'),
                            parse_notes=parsed.get('notes', []),
                            display=display)
            if len(surfaces) > 1:
                display = f'multiple candidate words in question: {surfaces}'
                print(f'[query refused] {display}')
                return dict(turn=turn_id, input=line,
                            action='query_refused', detected_surfaces=surfaces,
                            question=question, display=display)
            ask_surface = surfaces[0] if surfaces else None
            if ask_surface:
                entry = state['journal'].get(ask_surface)
                if (not entry or not entry.get('committed')
                        or not entry.get('compatible_surfaces')):
                    last = state['last_results'].get(ask_surface)
                    prior = (_outcome_summary(last) if last else None)
                    display = (
                        f"no commitment for '{ask_surface}' "
                        f"(unknown/partial/retracted; no forced category)")
                    print(f'[query refused] {display}')
                    if prior:
                        print(f"[query] prior={prior}")
                    return dict(
                        turn=turn_id, input=line, action='query_refused',
                        detected_surfaces=surfaces, question=question,
                        surface=ask_surface, refusal_status='no_commitment',
                        prior=prior, display=display)
                role = entry.get('category') or entry.get('role')
                if role in ('attribute', 'item'):
                    evaluation = _evaluate_surface_query(
                        core, model, question, ask_surface, entry, world,
                        select_objective, native_evaluate)
                    if evaluation['status'] == 'evaluated':
                        display = (
                            f"answer={evaluation['answer']} "
                            f"(surface='{ask_surface}', role={role}, "
                            f"hypotheses={evaluation['hypothesis_answers']})")
                        print(f'[query answered] {display}')
                        action_name = 'query_answered'
                    else:
                        display = (
                            f"query {evaluation['status']}; no answer "
                            f"(surface='{ask_surface}', role={role}, "
                            f"hypotheses={evaluation['hypothesis_answers']})")
                        print(f'[query refused] {display}')
                        action_name = 'query_refused'
                    return dict(
                        turn=turn_id, input=line, action=action_name,
                        detected_surfaces=surfaces, question=question,
                        surface=ask_surface, role=role,
                        evaluation=evaluation, display=display)
                if role == 'action':
                    if not parsed.get('action'):
                        display = (
                            f"action surface '{ask_surface}' acquired, but an "
                            f"action query needs an action sentence and a "
                            f"result question")
                        print(f'[query refused] {display}')
                        return dict(
                            turn=turn_id, input=line, action='query_refused',
                            detected_surfaces=surfaces, question=question,
                            surface=ask_surface, role=role, display=display)
                    evaluation = _evaluate_action_query(
                        core, model, question, parsed['action'], ask_surface,
                        entry, world, select_objective, native_evaluate)
                    if evaluation['status'] == 'evaluated':
                        display = (
                            f"answer={evaluation['answer']} "
                            f"(action='{parsed['action']}', surface='{ask_surface}', "
                            f"hypotheses={evaluation['hypothesis_answers']})")
                        print(f'[query answered] {display}')
                        action_name = 'query_answered'
                    else:
                        display = (
                            f"query {evaluation['status']}; no answer "
                            f"(action='{parsed['action']}', surface='{ask_surface}', "
                            f"hypotheses={evaluation['hypothesis_answers']})")
                        print(f'[query refused] {display}')
                        action_name = 'query_refused'
                    return dict(
                        turn=turn_id, input=line, action=action_name,
                        detected_surfaces=surfaces, question=question,
                        surface=ask_surface, role=role,
                        evaluation=evaluation, display=display)
                display = f"unsupported acquired role '{role}' for '{ask_surface}'"
                print(f'[query refused] {display}')
                return dict(turn=turn_id, input=line, action='query_refused',
                            detected_surfaces=surfaces, question=question,
                            surface=ask_surface, role=role, display=display)

            # Known-word direct question using frozen model + native VM.
            objective, _chosen, _all = select_objective(
                model, None, question, 'frozen')
            if objective is None:
                display = f"question could not be grounded by frozen model: '{question}'"
                print(f'[query refused] {display}')
                return dict(turn=turn_id, input=line, action='query_refused',
                            detected_surfaces=surfaces, question=question,
                            display=display)
            native = native_evaluate(core, dict(world=world), objective)
            if native['executed']:
                display = (f"answer={native['answer']} "
                           f"(question='{question}', objective={objective}, "
                           f"world_facts={len(world)})")
                print(f'[query answered] {display}')
                action_name = 'query_answered'
            else:
                display = (f"native execution failed: status={native.get('status')} "
                           f"issue={native.get('issue')}")
                print(f'[query refused] {display}')
                action_name = 'query_refused'
            return dict(turn=turn_id, input=line, action=action_name,
                        detected_surfaces=surfaces, question=question,
                        objective=objective, native=native, display=display)

        # Inventory-only statement: remember as conversation world context.
        if (parsed.get('status') == 'incomplete' and parsed.get('world')
                and not parsed.get('question') and not parsed.get('action')
                and parsed.get('observed') is None
                and any(row.get('kind') == 'inventory'
                        for row in parsed.get('recognized', []))):
            _remember_world(state['world_by_owner'], parsed['world'])
            facts = parsed['world']
            display = (f"remembered {len(facts)} inventory facts for "
                       f"{sorted({fact['owner'] for fact in facts})}")
            print(f'[memory] {display}')
            if parsed.get('notes'):
                print(f"[note] extractor: {'; '.join(parsed['notes'])}")
            return dict(turn=turn_id, input=line, action='inventory_memory',
                        detected_surfaces=surfaces,
                        parse_status=parsed.get('status'),
                        parse_notes=parsed.get('notes', []),
                        facts=facts, display=display)

        # Anything else fails closed honestly.
        notes = parsed.get('notes', [])
        reason = 'not understood / incomplete (fail-closed)'
        if parsed.get('question') is None and '?' in line:
            reason = 'unsupported question form (fail-closed)'
        display = reason + (f": {'; '.join(notes)}" if notes else '')
        print(f'[refused] {display}')
        return dict(turn=turn_id, input=line, action='refused',
                    detected_surfaces=surfaces,
                    parse_status=parsed.get('status'),
                    parse_notes=notes,
                    recognized_kinds=[row.get('kind')
                                      for row in parsed.get('recognized', [])],
                    display=display)

    while True:
        try:
            line = input('you> ')
        except EOFError:
            print('')
            break
        except KeyboardInterrupt:
            print('')
            break
        line = line.strip()
        if not line:
            continue
        if line.startswith('/'):
            command = line.split()[0].lower()
            if command in ('/quit', '/exit'):
                break
            if command == '/help':
                print(HELP)
                print('')
                continue
            if command == '/examples':
                print(EXAMPLES)
                print('')
                continue
            if command == '/state':
                print(_state_text(state))
                print('')
                continue
            if command == '/reset':
                state['journal'] = {}
                state['observations'] = {}
                state['last_results'] = {}
                state['world_by_owner'] = {}
                state['context'] = {'last_owner': None}
                print('[reset] conversatie golita; transcript-ul ramane in folder')
                print('')
                continue
            print(f'Comanda necunoscuta: {command}. Incercati /help.')
            print('')
            continue
        try:
            record = handle_line(line)
        except Exception:
            detail = traceback.format_exc()
            print(f'[error] {detail}')
            record = dict(turn=len(state['turns']) + 1, input=line,
                          action='error', display=detail.splitlines()[-1],
                          error=detail)
        log_turn(record)
        print('')

    checkpoints = _runner._checkpoints_integrity(args.fit_dir)
    sidecars_unchanged = all(item['unchanged']
                             for item in checkpoints.values())
    checkpoint_unchanged = bool(
        sha(Path(info['path'])) == info['sha256'])
    historical_unchanged = bool(core.unchanged())
    integrity_end = dict(
        checkpoint_unchanged=checkpoint_unchanged,
        historical_unchanged=historical_unchanged,
        sidecars_unchanged=sidecars_unchanged)
    provenance_ok = bool(
        inventory_ok and integrity_start
        and checkpoint_unchanged and historical_unchanged
        and sidecars_unchanged)
    summary = dict(
        version=VERSION,
        status='LIVE_SESSION',
        capability_result='NOT_RUN',
        provenance_status='VERIFIED' if provenance_ok else 'UNKNOWN',
        promotion='NONE',
        note=('Exploratory bounded live first-contact session; not a sealed '
              'exam; no training; no LLM; no internet.'),
        checkpoint=info,
        hrl_config=config,
        inventory_ok=inventory_ok,
        integrity_start=integrity_start,
        integrity_end=integrity_end,
        transcript=str(transcript_path),
        turns=state['turns'],
        journal=state['journal'],
        observations={word: len(rows)
                      for word, rows in state['observations'].items()},
        world_by_owner={
            owner: {f'{item}:{attribute}': quantity
                    for (item, attribute), quantity in facts.items()}
            for owner, facts in state['world_by_owner'].items()},
        seconds=time.monotonic() - start,
    )
    write(out / 'journal.json',
          dict(version=VERSION, induced=state['journal']))
    write(out / 'summary.json', summary)
    _write_report(out, state, dict(
        checkpoint=info, inventory_ok=inventory_ok,
        integrity_start=integrity_start, integrity_end=integrity_end))
    print(f'Sesiune salvata in: {out}')
    print(f"provenance_status={'VERIFIED' if provenance_ok else 'UNKNOWN'} | "
          f"capability_result=NOT_RUN | promotion=NONE")
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
