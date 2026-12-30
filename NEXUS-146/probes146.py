"""NEXUS-146 probes: Natural Language Evidence Acquisition arms A-D.

Arm A reference uses NEXUS-145B-R1 structured streams read-only.
Arm B natural language paragraphs express the same evidence.
Arm C conversations distribute the same evidence across successive turns.
Arm D epistemic probes provide incomplete, ambiguous or contradictory natural
language evidence (expected fail-closed/no-commit).

Natural/conversational text is generated from the reference observations so
the underlying evidence is identical; no expected answers are injected into
runtime inference paths.
"""

NUMBER_WORDS = (
    'zero', 'one', 'two', 'three', 'four', 'five', 'six', 'seven', 'eight',
    'nine', 'ten', 'eleven', 'twelve',
)


def number_to_words(value):
    value = int(value)
    if 0 <= value < len(NUMBER_WORDS):
        return NUMBER_WORDS[value]
    if value < 20:
        return NUMBER_WORDS[value]
    if value < 100:
        tens = {2: 'twenty', 3: 'thirty', 4: 'forty', 5: 'fifty',
                6: 'sixty', 7: 'seventy', 8: 'eighty', 9: 'ninety'}
        high, low = divmod(value, 10)
        return tens[high] + ('' if low == 0 else ' ' + NUMBER_WORDS[low])
    return str(value)


def _title(owner):
    return str(owner).capitalize()


def _inventory_text(world):
    facts = [fact for fact in world if fact.get('op') == 'init']
    if not facts:
        return ''
    owner = facts[0]['owner']
    clauses = [
        f"{number_to_words(fact['quantity'])} {fact['attribute']} "
        f"{fact['item']}"
        for fact in facts
    ]
    if len(clauses) > 1:
        body = ', '.join(clauses[:-1]) + ' and ' + clauses[-1]
    else:
        body = clauses[0]
    return f"{_title(owner)} has {body}."


def _question_text(utterance, owner, pronoun=False):
    text = str(utterance).strip()
    if not text.endswith('?'):
        text += '?'
    text = text[0].upper() + text[1:] if text else text
    if pronoun:
        text = text.replace(_title(owner), 'he')
    else:
        text = text.replace(str(owner), _title(owner))
    return text


def build_presentations(reference_streams):
    natural = {}
    conversational = {}
    for stream in reference_streams:
        stream_natural = {}
        stream_conv = {}
        surface = stream['surface']
        for observation in stream['observations']:
            utterance = observation['utterance']
            world = observation['world']
            observed = observation['observed']
            facts = [fact for fact in world if fact.get('op') == 'init']
            if utterance.lower().startswith('how many') and facts:
                owner = facts[0]['owner']
                inventory = _inventory_text(world)
                question = _question_text(utterance, owner)
                answer = f"The answer is {number_to_words(observed)}."
                stream_natural[observation['id']] = (
                    f"{inventory} {question} {answer}")
                conv_question = _question_text(utterance, owner, pronoun=True)
                conv_answer = f"He has {number_to_words(observed)}."
                stream_conv[observation['id']] = [
                    inventory, conv_question, conv_answer]
            elif facts and surface in utterance.split():
                fact = facts[0]
                owner = fact['owner']
                item = fact['item']
                attribute = fact['attribute']
                initial = fact['quantity']
                quantity = next(int(token) for token in utterance.split()
                                if token.isdigit())
                stream_natural[observation['id']] = (
                    f"{_title(owner)} has {number_to_words(initial)} "
                    f"{attribute} {item}. {_title(owner)} {surface} "
                    f"{number_to_words(quantity)} {attribute} {item}. "
                    f"{_title(owner)} now has {number_to_words(observed)} "
                    f"{attribute} {item}.")
                stream_conv[observation['id']] = [
                    f"{_title(owner)} had {number_to_words(initial)} "
                    f"{attribute} {item}.",
                    f"He {surface} {number_to_words(quantity)} "
                    f"{attribute} {item}.",
                    f"Now he has {number_to_words(observed)} "
                    f"{attribute} {item}.",
                ]
            else:
                inventory = _inventory_text(world)
                sentence = utterance.strip()
                sentence = sentence[0].upper() + sentence[1:] if sentence else sentence
                answer = f"The answer is {number_to_words(observed)}."
                stream_natural[observation['id']] = (
                    f"{inventory} {sentence}. {answer}")
                stream_conv[observation['id']] = [
                    inventory, sentence + '.', answer]
        natural[stream['id']] = stream_natural
        conversational[stream['id']] = stream_conv
    return dict(natural=natural, conversational=conversational)


def build_epistemic_probes():
    return [
        dict(
            id='epi-missing-observation',
            surface='vora',
            presentation=(
                'Aster has five blue apples and two green apples. '
                'How many vora apples does Aster have?'),
            expected_extraction_status='incomplete',
            expected_status='category_unknown'),
        dict(
            id='epi-ambiguous-answer',
            surface='vora',
            presentation=(
                'Aster has five blue apples and two green apples. '
                'How many vora apples does Aster have? '
                'The answer is five or two.'),
            expected_extraction_status='ambiguous',
            expected_status='category_unknown'),
        dict(
            id='epi-contradictory-init',
            surface='vora',
            presentation=(
                'Aster has five blue apples. Aster has seven blue apples. '
                'How many vora apples does Aster have? The answer is five.'),
            expected_extraction_status='contradiction',
            expected_status='category_unknown'),
        dict(
            id='epi-relation-unsupported',
            surface='beside',
            presentation=(
                'Aster has three blue boxes and four blue cups. '
                'The boxes are beside the cups.'),
            expected_extraction_status='incomplete',
            expected_status='category_unknown'),
    ]
