"""NEXUS-146 bounded transparent language-to-evidence parser.

This is an explicit, documented language-evidence interface adapter (not a new
learned model and not an answer lookup). It extracts structured observation
facts (initial world, question/action utterance, observed answer/final) from
bounded natural-language evidence used in the comparative arms. It never reads
evaluator expected categories/answers and fails closed on incomplete, ambiguous
or contradictory evidence.

Supported evidence grammar (bounded):
- inventory: "<Owner> has/had/owns <number> [<color>] <item>[, ...]"
- action: "<Owner|pronoun> <surface> <number> [<color>] <item>."
- final: "<Owner|pronoun> now has <number> [<color>] <item>."
- question: "How many <surface/color/...> ... ?"
- answer: "The answer is <number>." or "<Pronoun/Owner> has <number>."
- conversational pronouns he/she/they resolve to the last owner in context.
"""

import re

from corpus136 import ATTRIBUTES, OBJECTS

ITEM_WORDS = frozenset(row[1] for row in OBJECTS)
COLOR_WORDS = frozenset(row[1] for row in ATTRIBUTES)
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
PRONOUNS = frozenset((
    'he', 'she', 'they', 'him', 'her', 'them', 'his', 'their', 'it'))
VERBS = frozenset(('has', 'had', 'have', 'owns'))
TOKEN_RE = re.compile(r"[a-z0-9]+")
SENTENCE_RE = re.compile(r"[^.!?]+[.!?]?")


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


def _resolve_owner(token, last_owner):
    token = token.casefold()
    if token in PRONOUNS:
        return last_owner
    if token in VERBS or token in COLOR_WORDS or token in ITEM_WORDS:
        return None
    if token.startswith('the'):
        return None
    return token


def parse_evidence(presentation, surface, observation_id=None):
    """Parse natural text or conversational turns into a structured observation."""
    surface = surface.casefold()
    sentences = _sentences(presentation)
    facts = []
    fact_index = {}
    contradiction = False
    ambiguous_answer = False
    question = None
    action = None
    observed = None
    last_owner = None
    recognized = []
    notes = []

    for sentence in sentences:
        raw_tokens = _tokens(sentence)
        if not raw_tokens:
            continue
        tokens = list(raw_tokens)
        is_question = sentence.strip().endswith('?')

        # Question: "how many ..."
        if is_question and len(tokens) >= 2 and tokens[0] == 'how' and tokens[1] == 'many':
            resolved = []
            for token in tokens:
                if token in PRONOUNS and last_owner:
                    resolved.append(last_owner)
                else:
                    resolved.append(token)
            question = ' '.join(resolved) + '?'
            recognized.append(dict(kind='question', text=question))
            continue

        # Answer: "the answer is ..."
        if len(tokens) >= 3 and tokens[0] == 'the' and tokens[1] == 'answer' and tokens[2] == 'is':
            rest = tokens[3:]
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
            recognized.append(dict(kind='answer', numbers=numbers,
                                   text=sentence.strip()))
            continue

        # Locate a verb has/had/have/owns
        verb_index = next(
            (i for i, token in enumerate(tokens) if token in VERBS), None)
        if verb_index is not None and verb_index >= 1:
            subject = tokens[0]
            if subject == 'now' and verb_index >= 2:
                subject = tokens[1]
            owner = _resolve_owner(subject, last_owner) if subject in PRONOUNS else subject
            if subject in PRONOUNS and last_owner is None:
                owner = None
            if owner:
                last_owner = owner
            before_verb = tokens[:verb_index]
            after_verb = tokens[verb_index + 1:]
            is_final = 'now' in before_verb
            if is_final:
                value, _ = _parse_number(after_verb, 0)
                if value is not None:
                    observed = value
                    recognized.append(dict(kind='final', owner=owner,
                                           observed=value, text=sentence.strip()))
                else:
                    notes.append('final quantity not parsed')
                continue
            # Inventory / short answer sentence
            if (len(after_verb) == 1 and _parse_number(after_verb, 0)[0] is not None
                    and question is not None):
                observed = _parse_number(after_verb, 0)[0]
                recognized.append(dict(kind='answer', owner=owner,
                                       observed=observed, text=sentence.strip()))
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
                if cursor < len(after_verb) and after_verb[cursor] in COLOR_WORDS:
                    attribute = after_verb[cursor]
                    cursor += 1
                item = None
                if cursor < len(after_verb) and after_verb[cursor] in ITEM_WORDS:
                    item = after_verb[cursor]
                    cursor += 1
                if owner and attribute and item:
                    key = (owner, item, attribute)
                    if key in fact_index:
                        if fact_index[key]['quantity'] != value:
                            contradiction = True
                            notes.append(f'contradictory quantity for {key}')
                    else:
                        fact = dict(op='init', owner=owner, item=item,
                                    attribute=attribute, quantity=value)
                        fact_index[key] = fact
                        facts.append(fact)
                    parsed_any = True
                else:
                    notes.append('inventory phrase incomplete')
            if parsed_any:
                recognized.append(dict(kind='inventory', owner=owner,
                                       count=len(facts), text=sentence.strip()))
            continue

        # Action sentence containing the unknown surface and a quantity
        if surface in tokens:
            position = tokens.index(surface)
            if position >= 1:
                subject = tokens[0]
                owner = _resolve_owner(subject, last_owner) if subject in PRONOUNS else subject
                if owner:
                    last_owner = owner
                quantity, cursor = _parse_number(tokens, position + 1)
                if quantity is not None:
                    attribute = None
                    if cursor < len(tokens) and tokens[cursor] in COLOR_WORDS:
                        attribute = tokens[cursor]
                        cursor += 1
                    item = None
                    if cursor < len(tokens) and tokens[cursor] in ITEM_WORDS:
                        item = tokens[cursor]
                    if owner and attribute and item:
                        action = (f"{owner} {surface} {quantity} "
                                  f"{attribute} {item}.")
                        recognized.append(dict(kind='action', owner=owner,
                                               quantity=quantity,
                                               text=action))
                        continue
            notes.append('action sentence not parsed')
            continue

        # Unrecognized sentence (e.g. relation wording) is preserved as note only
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
