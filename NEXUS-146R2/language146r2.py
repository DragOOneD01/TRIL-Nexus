"""NEXUS-146R2 bounded transparent language-to-evidence parser.

Extension of NEXUS-146 language146.py (read-only) with a bounded paraphrase
interface for the R2 generalization stage and the live first-contact session.
It is an explicit documented interface schema, not a learned model, not an
answer lookup, and never reads evaluator expected labels.

Supported bounded grammar (extensions marked NEW):
- inventory: "<Owner> has/had/have/owns/holds/keeps <number> [<color>] <item>, ..."
  NEW: 'started with', optional 'got', singular item words normalized to the
  corpus plural (one blue apple -> apples).
- action: "<Owner|pronoun> <surface> <number> [<color>] <item>."
- final: "<Owner|pronoun> now/afterwards/finally <has> <number> [<color>] <item>."
  NEW leading cues 'In the end' / 'At the end' / 'Now' / 'Afterwards' /
  'Finally' / 'Then'.
- question: "How many <...> does/do/did <owner> have [left|initially]?"
  NEW pronoun resolution (they/she/he) and do -> does, did -> have initially /
  start with canonicalization to the frozen model's trained templates.
- answer: "The answer is <number>.", NEW "The total is <number>.", "The result
  is <number>.", "That gives <number>.", "This gives <number>." and short
  "<Owner|pronoun> has <number>." after a question.
- conversational pronouns resolved across turns and, in live mode, across calls
  via the optional mutable `context` dict.
- On incomplete, ambiguous or contradictory evidence it fails closed.
"""

import re

from corpus136 import ATTRIBUTES, OBJECTS

ITEM_WORDS = frozenset(row[1] for row in OBJECTS)
COLOR_WORDS = frozenset(row[1] for row in ATTRIBUTES)
SINGULAR_ITEMS = {
    'apple': 'apples', 'pear': 'pears', 'box': 'boxes',
    'bag': 'bags', 'pen': 'pens', 'cup': 'cups',
}
UNITS = {
    'zero': 0, 'one': 1, 'two': 2, 'three': 3, 'four': 4, 'five': 5,
    'six': 6, 'seven': 7, 'eight': 8, 'nine': 9, 'ten': 10,
    'eleven': 11, 'twelve': 12, 'thirteen': 13, 'fourteen': 14,
    'fifteen': 15, 'sixteen': 16, 'seventeen': 17, 'eighteen': 18,
    'nineteen': 19,
}
TENS = {
    'twenty': 20, 'thirty': 30, 'forty': 40, 'fifty': 50,
    'sixty': 60, 'seventy': 70, 'eighty': 80, 'ninety': 90,
}
NUMBER_WORDS = frozenset(UNITS) | frozenset(TENS)
PRONOUNS = frozenset((
    'he', 'she', 'they', 'him', 'her', 'them', 'his', 'their', 'it'))
VERBS = frozenset(('has', 'had', 'have', 'owns', 'holds', 'keeps'))
FINAL_WORDS = frozenset(('now', 'afterwards', 'finally', 'then'))
LEADING_CUES = (
    ('in', 'the', 'end'), ('at', 'the', 'end'), ('in', 'total'),
    ('now',), ('afterwards',), ('finally',), ('then',),
    ('so',), ('therefore',),
)
ANSWER_PATTERNS = (
    ('the', 'answer', 'is'), ('the', 'total', 'is'),
    ('the', 'result', 'is'), ('that', 'gives'), ('this', 'gives'),
)
TOKEN_RE = re.compile(r"[a-z0-9]+")
SENTENCE_RE = re.compile(r"[^.!?]+[.!?]?")

# Known words used only by live surface detection; not used for parsing state.
LIVE_KNOWN = (
    frozenset(COLOR_WORDS) | frozenset(ITEM_WORDS)
    | frozenset(SINGULAR_ITEMS) | frozenset(VERBS)
    | frozenset(PRONOUNS) | NUMBER_WORDS
    | frozenset((
        'how', 'many', 'does', 'do', 'did', 'have', 'has', 'got', 'left',
        'initially', 'start', 'started', 'with', 'the', 'a', 'an', 'are',
        'is', 'was', 'were', 'and', 'or', 'to', 'of', 'in', 'on', 'at',
        'for', 'from', 'by', 'so', 'therefore', 'total', 'answer',
        'result', 'gives', 'this', 'that', 'now', 'afterwards', 'finally',
        'then', 'end',
    ))
)


def _tokens(text):
    return TOKEN_RE.findall(str(text).casefold())


def _parse_number(tokens, start=0):
    if start >= len(tokens):
        return None, start
    token = tokens[start]
    if token.isdigit():
        return int(token), start + 1
    if token in TENS:
        if start + 1 < len(tokens) and tokens[start + 1] in UNITS:
            return TENS[token] + UNITS[tokens[start + 1]], start + 2
        return TENS[token], start + 1
    if token in UNITS:
        return UNITS[token], start + 1
    return None, start


def _sentences(value):
    if isinstance(value, (list, tuple)):
        chunks = []
        for turn in value:
            chunks.extend(_sentences(turn))
        return chunks
    pieces = []
    for raw in SENTENCE_RE.findall(str(value)):
        raw = raw.strip()
        if raw:
            pieces.append(raw)
    return pieces


def _canonical_item(token):
    if token in ITEM_WORDS:
        return token
    return SINGULAR_ITEMS.get(token)


def _strip_leading_cues(tokens):
    cues = []
    work = list(tokens)
    changed = True
    while changed and work:
        changed = False
        for cue in LEADING_CUES:
            size = len(cue)
            if tuple(work[:size]) == cue:
                cues.append(' '.join(cue))
                work = work[size:]
                changed = True
                break
    return work, cues


def _owner_from_subject(subject, last_owner):
    if subject is None:
        return None
    if subject in PRONOUNS:
        return last_owner
    if (subject in VERBS or subject in COLOR_WORDS
            or subject in ITEM_WORDS or subject in SINGULAR_ITEMS):
        return None
    if subject in ('the', 'a', 'an', 'there', 'it', 'and', 'or'):
        return None
    return subject


def _canonical_question(tokens, last_owner):
    resolved = []
    for token in tokens:
        if token in PRONOUNS and last_owner:
            resolved.append(last_owner)
        else:
            resolved.append(token)
    tokens = resolved
    if len(tokens) < 3 or tokens[0] != 'how' or tokens[1] != 'many':
        return None, tokens
    body = tokens[2:]
    pivot = None
    for marker in ('does', 'do', 'did', 'has', 'have'):
        if marker in body:
            index = body.index(marker)
            if pivot is None or index < pivot[0]:
                pivot = (index, marker)
    if pivot is None:
        return None, tokens
    index, marker = pivot
    middle = body[:index]
    rest = body[index + 1:]
    if not rest:
        return None, tokens
    owner = rest[0]
    trailing = rest[1:]
    if marker == 'did':
        if 'start' in trailing:
            text = ('how many ' + ' '.join(middle) + ' did ' + owner
                    + ' start with?')
        elif 'initially' in trailing:
            text = ('how many ' + ' '.join(middle) + ' did ' + owner
                    + ' have initially?')
        else:
            text = ('how many ' + ' '.join(middle) + ' did ' + owner
                    + ' have?')
        return text, tokens
    has_left = 'left' in trailing
    text = ('how many ' + ' '.join(middle) + ' does ' + owner + ' have'
            + (' left' if has_left else '') + '?')
    return text, tokens


def parse_evidence(presentation, surface, observation_id=None, context=None):
    """Parse bounded natural text / turns into a structured observation."""
    surface = str(surface or '').casefold()
    sentences = _sentences(presentation)
    facts = []
    fact_index = {}
    contradiction = False
    ambiguous_answer = False
    question = None
    action = None
    observed = None
    last_owner = context.get('last_owner') if context else None
    recognized = []
    notes = []

    for sentence in sentences:
        raw_tokens = _tokens(sentence)
        if not raw_tokens:
            continue
        is_question = sentence.strip().endswith('?')

        if is_question:
            work, _cues = _strip_leading_cues(list(raw_tokens))
            if len(work) >= 2 and work[0] == 'how' and work[1] == 'many':
                canonical, _resolved = _canonical_question(work, last_owner)
                if canonical:
                    question = canonical
                    recognized.append(dict(kind='question', text=canonical))
                    continue
            notes.append(f'unsupported question form: {sentence.strip()}')
            continue

        work, cues = _strip_leading_cues(list(raw_tokens))

        # Answer cues: the answer is / the total is / that gives / ...
        matched_answer = False
        for pattern in ANSWER_PATTERNS:
            size = len(pattern)
            if len(work) >= size and tuple(work[:size]) == pattern:
                rest = work[size:]
                numbers = []
                cursor = 0
                while cursor < len(rest):
                    value, nxt = _parse_number(rest, cursor)
                    if value is not None:
                        numbers.append(value)
                        cursor = nxt
                    else:
                        cursor += 1
                if 'or' in rest and len(set(numbers)) > 1:
                    ambiguous_answer = True
                    notes.append('ambiguous answer alternatives')
                elif numbers:
                    observed = numbers[0]
                else:
                    notes.append('answer number not parsed')
                recognized.append(dict(
                    kind='answer', numbers=numbers, text=sentence.strip()))
                matched_answer = True
                break
        if matched_answer:
            continue

        # Verb phrase: has/had/have/owns/holds/keeps or 'started with'.
        verb_index = None
        started = False
        for index, token in enumerate(work):
            if token in VERBS:
                verb_index = index
                break
            if (token == 'started' and index + 1 < len(work)
                    and work[index + 1] == 'with'):
                verb_index = index
                started = True
                break

        if verb_index is not None and verb_index >= 1:
            subject = work[0]
            owner = _owner_from_subject(subject, last_owner)
            if subject in PRONOUNS and last_owner is None:
                owner = None
                notes.append('unresolved pronoun owner')
            if owner:
                last_owner = owner
            before_verb = work[:verb_index]
            is_final = bool(cues) or any(token in FINAL_WORDS
                                         for token in before_verb)
            after_verb = work[verb_index + 1:]
            if started and after_verb and after_verb[0] == 'with':
                after_verb = after_verb[1:]
            if after_verb and after_verb[0] == 'got':
                after_verb = after_verb[1:]
            if is_final:
                value, _nxt = _parse_number(after_verb, 0)
                if value is not None:
                    observed = value
                    recognized.append(dict(
                        kind='final', owner=owner, observed=value,
                        text=sentence.strip()))
                else:
                    notes.append('final quantity not parsed')
                continue
            if (question is not None and len(after_verb) == 1
                    and _parse_number(after_verb, 0)[0] is not None):
                observed = _parse_number(after_verb, 0)[0]
                recognized.append(dict(
                    kind='answer', owner=owner, observed=observed,
                    text=sentence.strip()))
                continue
            cursor = 0
            parsed_any = False
            while cursor < len(after_verb):
                token = after_verb[cursor]
                if token in ('and', 'or'):
                    cursor += 1
                    continue
                value, nxt = _parse_number(after_verb, cursor)
                if value is None:
                    cursor += 1
                    continue
                cursor = nxt
                attribute = None
                if (cursor < len(after_verb)
                        and after_verb[cursor] in COLOR_WORDS):
                    attribute = after_verb[cursor]
                    cursor += 1
                item = None
                if cursor < len(after_verb):
                    item = _canonical_item(after_verb[cursor])
                    if item is not None:
                        cursor += 1
                if owner and attribute and item:
                    key = (owner, item, attribute)
                    if key in fact_index:
                        if fact_index[key]['quantity'] != value:
                            contradiction = True
                            notes.append(
                                f'contradictory quantity for {key}')
                    else:
                        fact = dict(
                            op='init', owner=owner, item=item,
                            attribute=attribute, quantity=value)
                        fact_index[key] = fact
                        facts.append(fact)
                    parsed_any = True
                else:
                    notes.append('inventory phrase incomplete')
            if parsed_any:
                recognized.append(dict(
                    kind='inventory', owner=owner, count=len(facts),
                    text=sentence.strip()))
            continue

        # Action sentence containing the surface word and a quantity.
        if surface and surface in work:
            position = work.index(surface)
            if position >= 1:
                subject = work[0]
                owner = _owner_from_subject(subject, last_owner)
                if subject in PRONOUNS and last_owner is None:
                    owner = None
                    notes.append('unresolved pronoun owner')
                if owner:
                    last_owner = owner
                quantity, cursor = _parse_number(work, position + 1)
                if quantity is not None:
                    attribute = None
                    if (cursor < len(work)
                            and work[cursor] in COLOR_WORDS):
                        attribute = work[cursor]
                        cursor += 1
                    item = None
                    if cursor < len(work):
                        item = _canonical_item(work[cursor])
                        if item is not None:
                            cursor += 1
                    if owner and attribute and item:
                        action = (f'{owner} {surface} {quantity} '
                                  f'{attribute} {item}.')
                        recognized.append(dict(
                            kind='action', owner=owner, quantity=quantity,
                            text=action))
                        continue
            notes.append('action sentence not parsed')
            continue

        notes.append(f'unrecognized sentence: {sentence.strip()}')

    if contradiction:
        status = 'contradiction'
    elif ambiguous_answer:
        status = 'ambiguous'
    elif question and facts and observed is not None:
        status = 'complete'
    elif action and facts and observed is not None:
        status = 'complete'
    else:
        status = 'incomplete'

    observation = None
    if status == 'complete':
        observation = dict(
            id=observation_id,
            utterance=question if question else action,
            world=list(facts),
            observed=int(observed))
    if context is not None:
        context['last_owner'] = last_owner
    return dict(
        status=status,
        observation=observation,
        question=question,
        action=action,
        observed=observed,
        world=list(facts),
        last_owner=last_owner,
        recognized=recognized,
        notes=notes,
    )


def detect_surfaces(text):
    """Detect bounded new-word candidates in a live input line.

    Heuristics only for the transparent live interface, not used by the
    experiment arms (which pass the surface explicitly):
    - unknown token inside a 'how many <...>' question span;
    - unknown token immediately followed by number + color + item (action).
    """
    found = []
    for sentence in _sentences(text):
        tokens = _tokens(sentence)
        if 'how' in tokens and 'many' in tokens:
            start = tokens.index('many') + 1
            end = len(tokens)
            for marker in ('does', 'do', 'did', 'has', 'have'):
                if marker in tokens[start:]:
                    end = min(end, tokens.index(marker, start))
            for token in tokens[start:end]:
                if token in LIVE_KNOWN or token.isdigit():
                    continue
                if token in SINGULAR_ITEMS:
                    continue
                found.append(token)
        work, _cues = _strip_leading_cues(tokens)
        for index in range(1, len(work) - 3):
            token = work[index]
            if token in LIVE_KNOWN or token.isdigit():
                continue
            value, nxt = _parse_number(work, index + 1)
            if value is None or nxt >= len(work):
                continue
            if work[nxt] not in COLOR_WORDS:
                continue
            if nxt + 1 >= len(work):
                continue
            if _canonical_item(work[nxt + 1]) is None:
                continue
            found.append(token)
    unique = []
    for token in found:
        if token not in unique:
            unique.append(token)
    return unique
