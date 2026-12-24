"""Reversible surface projections of already acquired inventory frames."""

import re

from lexical090r3 import replace
from quant086 import Unresolved, candidate_memory, frames, token_value


TOKEN = re.compile(r"[A-Za-z0-9]+(?:['’][A-Za-z0-9]+)*|[^\s]", re.UNICODE)
AGREEMENT = {'has': 'have', 'does': 'do'}


def slots_match(pattern, tokens, store):
    if len(pattern) != len(tokens):
        return False
    try:
        for expected, token in zip(pattern, tokens):
            if expected.startswith('$'):
                token_value(token, expected, set(), store, role=1)
            elif expected != token.casefold():
                return False
    except Unresolved:
        return False
    return True


def project(text, store):
    """Keep punctuation and original span provenance for borrowed arguments."""
    licensed = [(pattern, value['binding_constraint']) for pattern, value in frames(store)
                if value['status'] == 'verified']
    tokens = list(TOKEN.finditer(text))
    edits, segment, inherited, connector = [], [], None, None
    for boundary in [*tokens, None]:
        marker = boundary.group() if boundary else ''
        joined = bool(marker) and bool(candidate_memory(store, 'separator', [marker.casefold()]))
        if boundary is not None and marker not in '.?!' and not joined:
            segment.append(boundary)
            continue
        words = [match.group() for match in segment]
        next_anchor = None
        exact = [(pattern, binding) for pattern, binding in licensed
                 if slots_match(pattern, words, store)]
        if not exact and 'I' in words:
            compatible = {}
            for pattern, binding in licensed:
                owner = binding['binding'].get('owner')
                if owner is None or owner >= len(words) or words[owner] != 'I' or len(words) != len(pattern):
                    continue
                diff = [i for i, (have, expected) in enumerate(zip(words, pattern))
                        if expected in AGREEMENT and have.casefold() == AGREEMENT[expected]]
                canonical = list(words)
                for i in diff:
                    canonical[i] = pattern[i]
                if diff and slots_match(pattern, canonical, store):
                    compatible.setdefault(tuple(canonical), []).append((pattern, binding, diff))
            if len(compatible) == 1:
                canonical, matches = next(iter(compatible.items()))
                for i in matches[0][2]:
                    edits.append(dict(span=list(segment[i].span()), raw=words[i], replacement=canonical[i],
                                      kind='first_person_agreement'))
                words = list(canonical)
                exact = [(pattern, binding) for pattern, binding, _ in matches]
        if not exact and inherited and connector and words:
            pattern, start, prefix, source = inherited
            if slots_match(pattern[start:], words, store):
                edits.append(dict(span=list(connector.span()), raw=connector.group(),
                                  replacement='. ' + ' '.join(prefix), kind='acquired_frame_ellipsis',
                                  source_span=source))
                next_anchor = inherited
        possibilities = {}
        for pattern, binding in exact:
            start = binding['binding'].get('quantity')
            owner = binding['binding'].get('owner')
            if (binding['operation'] == 'init' and start is not None and owner is not None and owner < start
                    and all(part in ('$N', '$I', '$A') for part in pattern[start:])):
                possibilities[pattern] = (pattern, start, words[:start],
                                          [segment[0].start(), segment[start - 1].end()])
        if len(possibilities) == 1:
            next_anchor = next(iter(possibilities.values()))
        inherited, connector = (next_anchor, boundary) if joined else (None, None)
        segment = []
    edits.sort(key=lambda edit: edit['span'][0])
    return replace(text, edits), edits
