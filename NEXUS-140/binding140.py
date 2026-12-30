"""NEXUS-140 bounded context-anchored lexical binding.

Advances NEXUS-139 binding with:
- syntax-anchored extraction of `<surface> means <target>` entries, robust to
  unrelated distractor words in the definition context;
- multiple definition entries per context (the entry whose surface appears in
  the calibration query is selected);
- fail-closed ambiguity: explicit `or` / `and` alternate targets are not
  resolved by guessing;
- conflict detection: redefining an already bound surface to a different
  target returns `conflict` and never overwrites the existing alias;
- transitive alias resolution through an isolated lexical library.

This remains bounded lexical alias learning with explicit definitions and
native calibration verification; no held-out answers are stored.
"""

from model136 import tokenize
from binding139 import (
    STOPWORDS, expand_text, load_bindings, resolve_alias, save_bindings,
)


def _definition_entries(definition):
    """Extract local `<surface> means/mean <target>[or/and <target>]` entries."""
    tokens = tokenize(definition)
    entries = []
    for index, token in enumerate(tokens):
        if token not in ('means', 'mean'):
            continue
        if index == 0 or index + 1 >= len(tokens):
            continue
        surface = tokens[index - 1]
        raw_targets = [tokens[index + 1]]
        cursor = index + 2
        while cursor + 1 < len(tokens) and tokens[cursor] in ('or', 'and'):
            raw_targets.append(tokens[cursor + 1])
            cursor += 2
        entries.append(dict(
            surface=surface, raw_targets=raw_targets, position=index))
    return entries


def _resolve_candidates(raw_targets, model, library):
    targets = set()
    unknown = []
    for raw in raw_targets:
        if raw in model.ids:
            targets.add(raw)
        elif library is not None and raw in library:
            resolved = resolve_alias(raw, library)
            if resolved in model.ids:
                targets.add(resolved)
            else:
                unknown.append(raw)
        else:
            unknown.append(raw)
    return sorted(targets), sorted(set(unknown))


def acquire_binding(definition, calibration, model, core, select_objective,
                    native_evaluate, library=None):
    query = calibration['text']
    world = calibration['world']
    query_tokens = tokenize(query)
    entries = [
        entry for entry in _definition_entries(definition)
        if entry['surface'] not in STOPWORDS
        and entry['surface'] not in model.ids
    ]
    matching = [entry for entry in entries if entry['surface'] in query_tokens]
    if len(matching) != 1:
        return dict(
            status='unresolved' if not matching else 'ambiguous',
            reason='expected one definition entry matching query',
            surface=None, candidates=[], library_used=bool(library),
            entries=entries)
    entry = matching[0]
    surface = entry['surface']
    candidates, unknown_targets = _resolve_candidates(
        entry['raw_targets'], model, library)
    if not candidates:
        return dict(
            status='unresolved', reason='no known or acquirable target',
            surface=surface, candidates=[], unknown_targets=unknown_targets,
            raw_targets=entry['raw_targets'], library_used=bool(library),
            entries=entries)
    if len(candidates) > 1:
        return dict(
            status='ambiguous', reason='multiple target candidates in definition',
            surface=surface, candidate_targets=candidates,
            unknown_targets=unknown_targets, candidates=[],
            library_used=bool(library), entries=entries)
    target = candidates[0]
    existing_target = None
    if library is not None and surface in library:
        existing_target = resolve_alias(surface, library)
        if existing_target != target:
            return dict(
                status='conflict', reason='existing binding differs',
                surface=surface, existing_target=existing_target,
                proposed_target=target, candidate_targets=candidates,
                candidates=[], library_used=True, entries=entries)
    active = dict(library or {})
    expanded_tokens = []
    for token in tokenize(query):
        if token == surface:
            expanded_tokens.append(target)
        else:
            expanded_tokens.append(resolve_alias(token, active))
    expanded = ' '.join(expanded_tokens)
    objective, chosen, _all = select_objective(model, None, expanded, 'frozen')
    native = (native_evaluate(core, dict(world=world), objective)
              if objective is not None else
              dict(executed=False, answer=None, status=None, issue=None))
    attempt = dict(
        target=target, expanded_text=expanded, objective=objective,
        native_executed=native['executed'], native_answer=native['answer'],
        native_status=native['status'])
    if not (attempt['native_executed'] and attempt['objective'] is not None):
        return dict(
            status='unresolved', reason='calibration did not execute natively',
            surface=surface, candidate_targets=candidates,
            candidates=[attempt], library_used=bool(library), entries=entries)
    if existing_target is not None:
        return dict(
            status='consistent', surface=surface, target=target,
            existing_target=existing_target, provenance=definition,
            library_used=bool(library),
            calibration=dict(
                text=query, expanded_text=expanded,
                objective=attempt['objective'],
                native_answer=attempt['native_answer']),
            candidates=[attempt])
    return dict(
        status='bound', surface=surface, target=target,
        provenance=definition, library_used=bool(library),
        calibration=dict(
            text=query, expanded_text=expanded,
            objective=attempt['objective'],
            native_answer=attempt['native_answer']),
        candidates=[attempt])
