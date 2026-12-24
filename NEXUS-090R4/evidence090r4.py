"""Occurrence receipts from independent acquired-frame replay."""

import re

from grammar085 import encode
from native086 import BOUNDARY
from surface090r3 import TOKEN
from transforms088 import segment_alignments


def source_map(text, edits):
    """Map unchanged characters and reject evidence originating in an inserted span."""
    cursor = 0
    mapping = []
    for edit in edits:
        start, stop = edit['span']
        mapping.extend(range(cursor, start))
        mapping.extend([None] * len(edit['replacement']))
        cursor = stop
    return [*mapping, *range(cursor, len(text))]


def raw_span(mapping, start, stop):
    offsets = mapping[start:stop]
    if not offsets or offsets[0] is None or offsets != list(range(offsets[0], offsets[0] + len(offsets))):
        return None
    return [offsets[0], offsets[-1] + 1]


def replay(runtime, text, records, store, state, mapping):
    """Re-run verified frame matching. Source labels on deduplicated proposals are advisory."""
    regions = []
    start = 0
    for split in [*BOUNDARY.finditer(text), None]:
        stop = split.start() if split else len(text)
        if text[start:stop].strip():
            regions.append(list(TOKEN.finditer(text, start, stop)))
        if split:
            start = split.end()
    if len(regions) != len(records):
        return []
    traces = []
    for clause in segment_alignments(records, runtime.learned, store, state):
        index, (lo, hi) = clause['record'], clause['span']
        tokens = regions[index]
        if [m.group().casefold() for m in tokens] != [t.casefold() for t in records[index]['tokens']]:
            continue
        if not 0 <= lo < hi <= len(tokens):
            continue
        candidates = {encode(c['operation']): c for c in clause['candidates'] if not c.get('unmatched')}
        if len(candidates) != 1:
            continue
        candidate = next(iter(candidates.values()))
        operation = candidate['operation']
        bindings = {}
        for role, binding in candidate['arguments'].items():
            span = binding.get('span')
            if not span:
                bindings[role] = dict(value=binding['value'], raw_span=None, inherited=True)
                continue
            start, end = span
            if not lo <= start < end <= hi:
                continue
            bindings[role] = dict(value=binding['value'], tokens=[start, end],
                raw_span=raw_span(mapping, tokens[start].start(), tokens[end - 1].end()))
        traces.append(dict(operation=operation, bindings=bindings, record=index, tokens=[lo, hi],
                           raw_span=raw_span(mapping, tokens[lo].start(), tokens[hi - 1].end()),
                           source=candidate.get('source', '088'), support=candidate.get('provenance'),
                           program=candidate.get('program_key'), revision=candidate.get('revision')))
    return traces


def supports(witness, operation, role, edit_span, raw):
    other = witness['operation']
    location = witness['bindings'].get(role, {}).get('raw_span')
    if not location or not (location[1] <= edit_span[0] or location[0] >= edit_span[1]):
        return False
    value = operation.get(role)
    if not value or raw[location[0]:location[1]].casefold() != value:
        return False
    return (other.get('owner') == operation.get('owner') and other.get(role) == value
            and (role != 'attribute' or other.get('item') == operation.get('item')))


DEFINITION = re.compile(r"\s*([A-Za-z]+)\s+means\s+([^.!?\r\n]{1,240}?)\s*\.?\s*\Z", re.I)
