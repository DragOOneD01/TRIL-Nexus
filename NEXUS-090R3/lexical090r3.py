"""Occurrence-preserving lexical evidence for the frozen cognitive runtime."""

from collections import defaultdict
from functools import lru_cache
import re

from address import AddressIndex
from nexus010 import Index, Journal, Record
from quant086 import frames


WORD = re.compile(r"[\w]+(?:['’][\w]+)*", re.UNICODE)
MIXED = re.compile(r"[a-z]+[0-9][a-z]+")
ROLES = frozenset(('owner', 'recipient', 'source', 'destination'))
KEYS = {letter: (column + offset, row)
        for row, (letters, offset) in enumerate((('qwertyuiop', 0), ('asdfghjkl', .25), ('zxcvbnm', .75)))
        for column, letter in enumerate(letters)}
MAX_EDITS = 3
MAX_HYPOTHESES = 7


def difference(raw, word):
    if MIXED.fullmatch(raw):
        return 'internal_digit' if re.sub(r'[0-9]', '', raw) == word else None
    if not raw.isascii() or not raw.isalpha() or raw == word or abs(len(raw) - len(word)) > 1:
        return None
    if len(raw) != len(word):
        longer, shorter = (raw, word) if len(raw) > len(word) else (word, raw)
        position = next((i for i, (a, b) in enumerate(zip(longer, shorter)) if a != b), len(shorter))
        if longer[:position] + longer[position + 1:] != shorter:
            return None
        if longer == word:
            return 'missing'
        if longer[position] in (longer[position - 1:position], longer[position + 1:position + 2]):
            return 'duplicated'
        return 'extra'
    positions = [i for i, (a, b) in enumerate(zip(raw, word)) if a != b]
    if len(positions) == 1:
        i = positions[0]
        x, y = KEYS[raw[i]]
        u, v = KEYS[word[i]]
        return 'keyboard' if abs(x - u) <= 1.25 and abs(y - v) <= 1 else 'substitution'
    if len(positions) == 2:
        i, j = positions
        if j == i + 1 and raw[i] == word[j] and raw[j] == word[i]:
            return 'transposition'
    return None


def two_edits(raw, word):
    """Bounded optimal string alignment for independently scoped vocabulary."""
    if not raw.isascii() or not raw.isalpha() or not 5 <= len(raw) <= 24:
        return False
    older = None
    previous = list(range(len(word) + 1))
    for i, a in enumerate(raw, 1):
        current = [i] + [3] * len(word)
        for j in range(max(1, i - 2), min(len(word), i + 2) + 1):
            b = word[j - 1]
            current[j] = min(current[j - 1] + 1, previous[j] + 1, previous[j - 1] + (a != b))
            if older is not None and j > 1 and a == word[j - 2] and raw[i - 2] == b:
                current[j] = min(current[j], older[j - 2] + 1)
        older, previous = previous, current
    return previous[-1] == 2


def scoped(state):
    evidence = defaultdict(list)
    identities = set()
    for operation in state:
        for role in ROLES:
            identities.update(WORD.findall(str(operation.get(role, '')).casefold()))
        if operation.get('op') != 'init':
            continue
        for role in ('item', 'attribute'):
            if operation.get(role):
                evidence[operation[role]].append(dict(role=role, owner=operation['owner'],
                                                       item=operation['item'],
                                                       attribute=operation.get('attribute')))
    return evidence, identities


def replace(text, edits):
    chunks = []
    end = 0
    for edit in edits:
        start, stop = edit['span']
        chunks.extend((text[end:start], edit['replacement']))
        end = stop
    return ''.join([*chunks, text[end:]])


class LexicalEvidence:
    def __init__(self, engine, lexicon):
        self.address = AddressIndex(engine, Journal())
        self.lexicon = lexicon

    @lru_cache(maxsize=256)
    def cue(self, raw):
        cues, tokens = self.address.encode(raw)
        return tuple(cues[0]) if len(tokens) == 1 else None

    @lru_cache(maxsize=24)
    def contextual(self, text):
        try:
            return self.address.encode(text)
        except ValueError:
            return [], []

    def associative(self, text, occurrence, token_index, candidates):
        raw = occurrence['raw']
        query = None
        source = None
        if raw.isalpha():
            states, tokens = self.contextual(text)
            if [m.group().casefold() for m in WORD.finditer(text)] == [t.casefold() for t in tokens]:
                query = states[token_index]
                source = 'utterance_occurrence'
            else:
                query = self.cue(raw)
                source = 'isolated_occurrence'
        if query is None:
            return {}
        records = []
        encountered = set()
        for candidate in candidates:
            cue = self.cue(candidate)
            if cue is not None and cue not in encountered:
                records.append(Record(candidate, 1, cue, (), (('source', 'Academy/079'),)))
                encountered.add(cue)
        if len(records) < 2:
            return {}
        i, score, margin = Index(records).rank([query])[0]
        return dict(preferred=records[i].id, score=score, margin=margin, compared=len(records),
                    cue_source=source)

    def propose(self, text, store, state, prior, current=(), normalized_spans=()):
        evidence, identities = scoped(state)
        anchors = {word for pattern, _ in frames(store) for word in pattern
                   if word.isascii() and word.isalpha()}
        lexical = {word for word, roles in self.lexicon.items()
                   if word.isascii() and word.isalpha() and roles & {'item', 'attribute'}}
        observed = {op[role] for op in current for role in ('item', 'attribute')
                    if op.get(role) and op[role].isascii() and op[role].isalpha()}
        vocabulary = anchors | lexical | observed | {word for word in evidence if word.isascii() and word.isalpha()}
        if prior:
            provenance = {word.casefold() for word in WORD.findall(prior['text'])}
        else:
            provenance = set()
        protected = identities | {word for word, roles in self.lexicon.items() if roles & (ROLES | {'quantity'})}
        buckets = defaultdict(list)
        for word in sorted(vocabulary - protected):
            buckets[len(word)].append(word)
        occurrences = []
        beams = [([], 0.)]
        truncated = False
        unexplained = []
        for token_index, match in enumerate(WORD.finditer(text)):
            raw = match.group()
            folded = raw.casefold()
            occurrence = dict(raw=raw, span=list(match.span()), options=[])
            occurrences.append(occurrence)
            if (match.span() in normalized_spans or folded in anchors or folded in lexical
                    or folded in evidence or folded in protected or raw != folded
                    or not (raw.isascii() and raw.isalpha() or MIXED.fullmatch(raw))):
                continue
            matches = [(word, difference(raw, word))
                       for size in range(len(raw) - 1, len(raw) + 2) for word in buckets[size]]
            possible = [(word, edit) for word, edit in matches if edit]
            if not possible:
                supported = (set(evidence) | lexical | observed) & vocabulary - protected
                possible = [(word, 'two_edits') for word in sorted(supported)
                            if abs(len(raw) - len(word)) <= 2 and two_edits(raw, word)]
            possible.sort(key=lambda pair: (pair[0] not in evidence, pair[0] not in provenance, pair))
            if len(possible) > 4:
                truncated = True
            possible = possible[:4]
            if not possible:
                unexplained.append(dict(raw=raw, span=list(match.span())))
                continue
            receipt = (self.associative(text, occurrence, token_index, [word for word, _ in possible])
                       if len(possible) > 1 else {})
            for word, kind in possible:
                score = 1 + 2 * bool(evidence.get(word)) + (word in provenance) + .1 * (kind != 'substitution')
                if receipt.get('preferred') == word and receipt['margin'] > 0:
                    score += .05 * receipt['margin']
                occurrence['options'].append(dict(raw=raw, span=list(match.span()), replacement=word,
                    kind=kind, anchor=word in anchors, prior_occurrence=word in provenance,
                    scoped=evidence.get(word, []), academy_079_010=receipt, score=score))
            variants = [(edits, score) for edits, score in beams]
            variants.extend(([*edits, edit], score + edit['score'])
                            for edits, score in beams for edit in occurrence['options']
                            if sum(2 if e['kind'] == 'two_edits' else 1 for e in [*edits, edit]) <= MAX_EDITS)
            if len(variants) < len(beams) * (1 + len(occurrence['options'])):
                truncated = True
            variants.sort(key=lambda pair: -pair[1])
            if len(variants) > MAX_HYPOTHESES + 1:
                truncated = True
            beams = [pair for pair in variants if pair[0]][:MAX_HYPOTHESES] + [([], 0.)]
        hypotheses = [dict(text=replace(text, edits), edits=edits) for edits, _ in beams if edits]
        return hypotheses, dict(occurrences=occurrences, search_truncated=truncated,
                                unexplained_occurrences=unexplained)
