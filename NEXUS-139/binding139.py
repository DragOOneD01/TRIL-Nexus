"""NEXUS-139 Step B/C bounded contextual lexical binding and persistent journal.

This is a new candidate mechanism, not a phrase-to-answer lookup:
- an OOV surface appearing in a definition context and query is considered;
- known vocabulary tokens (or already-acquired library aliases) in the
  definition are candidate concept words;
- each candidate is substituted into the calibration query, parsed by the
  frozen direct-frozen NEXUS-136R4 model and verified by native HRL/Frontier;
- a unique natively executable candidate is persisted in an isolated journal;
- Step C allows definitions to refer to already acquired surfaces so the
  library can be reused transitively and compositionally;
- only lexical aliases (surface -> known concept word) plus provenance and
  calibration trace are stored; no held-out answers are stored.
"""

import json
from pathlib import Path

from model136 import tokenize


STOPWORDS = frozenset((
    'means', 'mean', 'is', 'are', 'the', 'a', 'an', 'called', 'like',
    'color', 'colour', 'word', 'named', 'this', 'that', 'of', 'to', 'for',
))
MAX_ALIAS_DEPTH = 8


def _target_of(value):
    if isinstance(value, dict):
        value = value.get('target')
    return value if isinstance(value, str) else None


def resolve_alias(token, bindings, max_depth=MAX_ALIAS_DEPTH):
    current = token
    seen = set()
    for _ in range(max_depth):
        if current in seen or current not in bindings:
            break
        seen.add(current)
        target = _target_of(bindings[current])
        if not target or target == current:
            break
        current = target
    return current


def load_bindings(path):
    path = Path(path)
    if not path.is_file():
        return {}
    payload = json.loads(path.read_text(encoding='utf-8'))
    return dict(payload.get('bindings') or {})


def save_bindings(path, bindings):
    path = Path(path)
    with path.open('x', encoding='utf-8') as stream:
        json.dump(dict(version='NEXUS-139', bindings=bindings), stream,
                  indent=2, ensure_ascii=True, sort_keys=True)
        stream.write('\n')


def expand_text(text, bindings):
    tokens = tokenize(text)
    return ' '.join(resolve_alias(token, bindings) for token in tokens)


def _known(token, model, library):
    return token in model.ids or (library is not None and token in library)


def _unknown_surfaces(definition, query, model, library=None):
    tokens = set(tokenize(definition)) | set(tokenize(query))
    return sorted(token for token in tokens
                  if token not in STOPWORDS and not _known(token, model, library))


def _candidate_targets(definition, model, excluded, library=None):
    targets = set()
    for token in tokenize(definition):
        if token in excluded or token in STOPWORDS:
            continue
        if token in model.ids:
            targets.add(token)
        elif library is not None and token in library:
            target = resolve_alias(token, library)
            if target in model.ids:
                targets.add(target)
    return sorted(targets)


def acquire_binding(definition, calibration, model, core, select_objective,
                    native_evaluate, library=None):
    query = calibration['text']
    world = calibration['world']
    unknown = _unknown_surfaces(definition, query, model, library)
    if len(unknown) != 1:
        return dict(status='unresolved', reason='expected one OOV surface',
                    unknown_surfaces=unknown, candidates=[],
                    library_used=bool(library))
    surface = unknown[0]
    candidates = _candidate_targets(definition, model, {surface}, library)
    attempts = []
    active = dict(library or {})
    for target in candidates:
        expanded_tokens = []
        for token in tokenize(query):
            if token == surface:
                expanded_tokens.append(target)
            else:
                expanded_tokens.append(resolve_alias(token, active))
        expanded = ' '.join(expanded_tokens)
        objective, chosen, _all = select_objective(
            model, None, expanded, 'frozen')
        native = (native_evaluate(core, dict(world=world), objective)
                  if objective is not None else
                  dict(executed=False, answer=None, status=None, issue=None))
        attempts.append(dict(
            target=target, expanded_text=expanded, objective=objective,
            native_executed=native['executed'], native_answer=native['answer'],
            native_status=native['status']))
    valid = [item for item in attempts
             if item['native_executed'] and item['objective'] is not None]
    if len(valid) != 1:
        return dict(status='ambiguous' if valid else 'unresolved',
                    surface=surface, candidates=attempts,
                    library_used=bool(library))
    selected = valid[0]
    return dict(
        status='bound', surface=surface, target=selected['target'],
        provenance=definition, library_used=bool(library),
        calibration=dict(
            text=query,
            expanded_text=selected['expanded_text'],
            objective=selected['objective'],
            native_answer=selected['native_answer']),
        candidates=attempts)
