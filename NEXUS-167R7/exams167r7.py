"""NEXUS-167R7 independent Stage-P phrase-concept exams.

Controlled phrase-composition pilot over the frozen Stage-W word-concept
vocabulary (180 learned words/concepts from NEXUS-167R6). Phrase forms are
synthetic token sequences over learned word types (no raw third-party
question text is stored). A phrase concept is the ordered tuple of the
learned word-concept IDs (composition, not a hand-coded grammar/semantic
parse).

Blocks (public inputs separated from sealed gold):
- P1_recall / P1_unseen: taught phrase recall + unknown-word abstention;
- P2_composition / P2_variants: novel word combinations and case-variant
  phrases (never taught as phrases);
- P3_order: phrase order discrimination (same words different order vs
  same order via case variants);
- P4_reconstruct: partial phrase reconstruction with candidate phrases;
  unique vs ambiguous/no-match abstention;
- P5_verify_repair: phrase verification, word-level typo (frozen word
  repair), phrase-level whole-word repair, ambiguous/uncorrectable/unknown
  abstention.
"""

import random


LETTERS = 'abcdefghijklmnopqrstuvwxyz'
ALPHABET_INDEX = {letter: index for index, letter in enumerate(LETTERS)}

STAGE_P_FLOORS = dict(
    P1_recall=0.99,
    P1_unseen_abstention=0.95,
    P2_composition_with=0.95,
    P2_transfer_gain_vs_without=0.50,
    P2_variants_with=0.95,
    P2_variants_gain_vs_without=0.50,
    P3_order_with=0.90,
    P3_order_gain_vs_without=0.50,
    P4_reconstruct_with=0.90,
    P4_abstention=0.90,
    P5_valid_with=0.90,
    P5_typo_repair_with=0.90,
    P5_repair_with=0.90,
    P5_abstention=0.90,
)
MAX_FALSE_ACCEPT = 0.05


def _ascii_word(word):
    return (isinstance(word, str) and 3 <= len(word) <= 12
            and all('a' <= ch <= 'z' for ch in word))


def _letter_seq(word):
    return tuple(ALPHABET_INDEX[ch] for ch in str(word).casefold())


def _hamming(a, b):
    return sum(1 for x, y in zip(a, b) if x != y)


def _case_variant(tokens, pattern):
    result = []
    for token in tokens:
        if pattern == 'upper':
            result.append(token.upper())
        elif pattern == 'capitalize':
            result.append(token.capitalize())
        elif pattern == 'alternating':
            result.append(''.join(
                ch.upper() if index % 2 == 0 else ch.lower()
                for index, ch in enumerate(token)))
        else:
            result.append(token)
    return tuple(result)


def _finalize(raw_items, prefix, rng, key_fields=('tokens',)):
    items = list(raw_items)
    rng.shuffle(items)
    public = []
    gold = {}
    counters = {}
    for raw in items:
        item_prefix = raw.get('id_prefix', prefix)
        index = counters.get(item_prefix, 0)
        counters[item_prefix] = index + 1
        item_id = f'{item_prefix}-{index:04d}'
        entry = {'id': item_id}
        for key in key_fields:
            entry[key] = raw[key]
        public.append(entry)
        gold[item_id] = raw['expected']
    return public, gold


def build_suite(word_items, seed=167700, compact=False):
    rng = random.Random(seed)
    concept_of = {}
    for item in word_items:
        form = str(item['form']).casefold()
        if not _ascii_word(form):
            continue
        concept_of[form] = int(item['concept'])
    vocab = sorted(concept_of)
    if len(vocab) < 12:
        raise ValueError('Stage-P suite requires at least 12 learned words')
    vocab_set = set(vocab)
    vocab_by_length = {}
    for word in vocab:
        vocab_by_length.setdefault(len(word), []).append(word)

    if compact:
        counts = dict(taught=25, unseen=8, composition=25, variants=10,
                      order=20, p4_unique=8, p4_ambiguous=5,
                      p4_nomatch=4, p5_valid=6, p5_typo=6, p5_repair=6,
                      p5_ambiguous=4, p5_uncorrectable=3, p5_unknown=3)
    else:
        counts = dict(taught=150, unseen=25, composition=150, variants=100,
                      order=120, p4_unique=80, p4_ambiguous=30,
                      p4_nomatch=15, p5_valid=40, p5_typo=40, p5_repair=40,
                      p5_ambiguous=25, p5_uncorrectable=15, p5_unknown=15)

    used_phrases = set()
    used_unknown = set()

    def phrase_sequence(tokens):
        return tuple(concept_of[token] for token in tokens)

    def random_phrase(used, length=None):
        if length is None:
            length = 2 if rng.random() < 0.5 else 3
        for _ in range(5000):
            tokens = tuple(rng.sample(vocab, length))
            if tokens not in used:
                used.add(tokens)
                return tokens
        raise RuntimeError('unable to sample unique phrase')

    def random_unknown_word(used):
        for _ in range(10000):
            length = rng.randint(4, 8)
            word = ''.join(LETTERS[rng.randrange(len(LETTERS))]
                           for _ in range(length))
            if word in vocab_set or word in used:
                continue
            seq = _letter_seq(word)
            if any(_hamming(seq, _letter_seq(other)) <= 1
                   for other in vocab_by_length.get(length, [])):
                continue
            used.add(word)
            return word
        raise RuntimeError('unable to sample unknown word')

    def unknown_phrase(used, length=None):
        if length is None:
            length = 2 if rng.random() < 0.5 else 3
        for _ in range(5000):
            unknown = random_unknown_word(used_unknown)
            others = rng.sample(vocab, length - 1)
            tokens = list(others)
            position = rng.randrange(length)
            tokens.insert(position, unknown)
            tokens = tuple(tokens)
            if tokens not in used:
                used.add(tokens)
                return tokens
        raise RuntimeError('unable to sample unknown phrase')

    def unique_typo_word(word, used):
        length = len(word)
        positions = list(range(length))
        rng.shuffle(positions)
        for position in positions:
            base = ALPHABET_INDEX[word[position]]
            offsets = list(range(1, len(LETTERS)))
            rng.shuffle(offsets)
            for offset in offsets:
                replacement = LETTERS[(base + offset) % len(LETTERS)]
                corrupted = (word[:position] + replacement
                             + word[position + 1:])
                if corrupted in vocab_set or corrupted in used:
                    continue
                seq = _letter_seq(corrupted)
                near = [other for other in vocab_by_length[length]
                        if _hamming(seq, _letter_seq(other)) <= 1]
                if len(near) == 1 and near[0] == word:
                    used.add(corrupted)
                    return corrupted
        return None

    # Taught phrases and teaching stream (identical for both arms).
    taught = []
    taught_set = set()
    while len(taught) < counts['taught']:
        tokens = random_phrase(used_phrases,
                               length=2 if len(taught) % 2 == 0 else 3)
        taught.append(tokens)
        taught_set.add(tokens)
    teaching_order = list(taught)
    rng.shuffle(teaching_order)
    teaching_main = [
        dict(step=step, tokens=list(tokens),
             phrase_concept=list(phrase_sequence(tokens)))
        for step, tokens in enumerate(teaching_order)]

    # P1 recall.
    p1_recall_raw = [
        dict(tokens=list(tokens),
             expected=dict(status='ok',
                           sequence=list(phrase_sequence(tokens))))
        for tokens in taught]
    p1_recall_public, p1_recall_gold = _finalize(
        p1_recall_raw, 'p1-recall', rng)
    # P1 unseen: phrases with unknown words / non-letter tokens.
    p1_unseen_raw = []
    for index in range(counts['unseen']):
        tokens = unknown_phrase(used_phrases)
        p1_unseen_raw.append(dict(
            tokens=list(tokens), expected=dict(status='no_commitment')))
    nonletter_tokens = ['@unk', '1234', 'no-word', 'éé', 'x?y']
    for index in range(5):
        other = rng.sample(vocab, 1 if index % 2 == 0 else 2)
        tokens = (nonletter_tokens[index % len(nonletter_tokens)], *other)
        p1_unseen_raw.append(dict(
            tokens=list(tokens), expected=dict(status='no_commitment')))
    p1_unseen_public, p1_unseen_gold = _finalize(
        p1_unseen_raw, 'p1-unseen', rng)

    # P2 composition: novel clean combinations of learned words.
    p2_comp_raw = []
    for index in range(counts['composition']):
        tokens = random_phrase(used_phrases,
                               length=2 if index % 2 == 0 else 3)
        p2_comp_raw.append(dict(
            tokens=list(tokens),
            expected=dict(status='ok',
                          sequence=list(phrase_sequence(tokens)))))
    p2_comp_public, p2_comp_gold = _finalize(
        p2_comp_raw, 'p2-comp', rng)
    # P2 variants: taught phrases with never-taught case variants.
    p2_var_raw = []
    variant_pool = list(taught)
    rng.shuffle(variant_pool)
    for index, tokens in enumerate(variant_pool[:counts['variants']]):
        pattern = ('upper', 'capitalize', 'alternating')[index % 3]
        variant = _case_variant(tokens, pattern)
        if variant == tokens:
            continue
        p2_var_raw.append(dict(
            tokens=list(variant),
            expected=dict(status='ok',
                          sequence=list(phrase_sequence(tokens)))))
    p2_var_public, p2_var_gold = _finalize(p2_var_raw, 'p2-var', rng)

    # P3 order discrimination on novel phrase pairs.
    p3_raw = []
    for index in range(counts['order']):
        tokens_a = random_phrase(used_phrases,
                                 length=2 if index % 2 == 0 else 3)
        if index % 2 == 0:
            pattern = ('upper', 'capitalize',
                       'alternating')[(index // 2) % 3]
            tokens_b = _case_variant(tokens_a, pattern)
            if tokens_b == tokens_a:
                tokens_b = _case_variant(tokens_a, 'upper')
            same_order = True
        else:
            tokens_b = tuple(reversed(tokens_a))
            if tokens_b == tokens_a:
                continue
            same_order = False
        p3_raw.append(dict(tokens_a=list(tokens_a),
                           tokens_b=list(tokens_b),
                           expected=dict(status='ok',
                                         same_order=same_order)))
    p3_public, p3_gold = _finalize(
        p3_raw, 'p3-order', rng, key_fields=('tokens_a', 'tokens_b'))

    # P4 partial phrase reconstruction.
    p4_raw = []
    for index in range(counts['p4_unique']):
        tokens = random_phrase(used_phrases,
                               length=2 if index % 2 == 0 else 3)
        length = len(tokens)
        mask_position = rng.randrange(length)
        partial = list(tokens)
        partial[mask_position] = None
        partial_concepts = {pos: concept_of[token]
                            for pos, token in enumerate(partial)
                            if token is not None}
        correct_seq = phrase_sequence(tokens)
        candidates = [list(tokens)]
        used_sequences = {correct_seq}
        attempts = 0
        while len(candidates) < 4 and attempts < 2000:
            attempts += 1
            other = tuple(rng.sample(vocab, length))
            other_seq = phrase_sequence(other)
            if other_seq in used_sequences:
                continue
            if all(other_seq[pos] == known
                   for pos, known in partial_concepts.items()):
                continue
            used_sequences.add(other_seq)
            candidates.append(list(other))
        if len(candidates) < 2:
            continue
        rng.shuffle(candidates)
        p4_raw.append(dict(id_prefix='p4-unique', partial=partial,
                           candidates=candidates,
                           expected=dict(status='ok',
                                         sequence=list(correct_seq))))
    for index in range(counts['p4_ambiguous']):
        tokens = random_phrase(used_phrases, length=2)
        mask_position = rng.randrange(2)
        partial = list(tokens)
        partial[mask_position] = None
        alternative = list(tokens)
        replacement = rng.choice(
            [word for word in vocab if word != tokens[mask_position]])
        alternative[mask_position] = replacement
        p4_raw.append(dict(
            id_prefix='p4-ambiguous', partial=partial,
            candidates=[list(tokens), alternative],
            expected=dict(status='no_commitment')))
    for index in range(counts['p4_nomatch']):
        tokens = random_phrase(used_phrases,
                               length=2 if index % 2 == 0 else 3)
        length = len(tokens)
        mask_position = rng.randrange(length)
        partial = list(tokens)
        partial[mask_position] = None
        partial_concepts = {pos: concept_of[token]
                            for pos, token in enumerate(partial)
                            if token is not None}
        candidates = []
        attempts = 0
        while len(candidates) < 2 and attempts < 2000:
            attempts += 1
            other = tuple(rng.sample(vocab, length))
            other_seq = phrase_sequence(other)
            if any(other_seq[pos] == known
                   for pos, known in partial_concepts.items()):
                continue
            candidates.append(list(other))
        if len(candidates) < 2:
            continue
        p4_raw.append(dict(id_prefix='p4-nomatch', partial=partial,
                           candidates=candidates,
                           expected=dict(status='no_commitment')))
    p4_public, p4_gold = _finalize(
        p4_raw, 'p4', rng, key_fields=('partial', 'candidates'))

    # P5 verify/repair.
    p5_raw = []

    def candidate_set(observed_seq, correct_tokens, correct_seq,
                      min_distractor_distance=None, count=3):
        length = len(correct_tokens)
        candidates = [list(correct_tokens)]
        sequences = {correct_seq, observed_seq}
        attempts = 0
        while len(candidates) < count + 1 and attempts < 3000:
            attempts += 1
            other = tuple(rng.sample(vocab, length))
            other_seq = phrase_sequence(other)
            if other_seq in sequences:
                continue
            if min_distractor_distance is not None:
                distance = _hamming(observed_seq, other_seq)
                if distance < min_distractor_distance:
                    continue
            sequences.add(other_seq)
            candidates.append(list(other))
        return candidates if len(candidates) == count + 1 else None

    for index in range(counts['p5_valid']):
        tokens = random_phrase(used_phrases,
                               length=2 if index % 2 == 0 else 3)
        correct_seq = phrase_sequence(tokens)
        candidates = candidate_set(correct_seq, tokens, correct_seq)
        if candidates is None:
            continue
        p5_raw.append(dict(
            id_prefix='p5-valid', observed=list(tokens),
            candidates=candidates,
            expected=dict(status='ok', verification='valid',
                          sequence=list(correct_seq))))
    typo_used = set()
    typo_made = 0
    attempts = 0
    while typo_made < counts['p5_typo'] and attempts < 500:
        attempts += 1
        tokens = random_phrase(set(used_phrases),
                               length=2 if typo_made % 2 == 0 else 3)
        position = rng.randrange(len(tokens))
        corrupted = unique_typo_word(tokens[position], typo_used)
        if corrupted is None:
            continue
        observed = list(tokens)
        observed[position] = corrupted
        correct_seq = phrase_sequence(tokens)
        candidates = candidate_set(correct_seq, tokens, correct_seq)
        if candidates is None:
            continue
        p5_raw.append(dict(
            id_prefix='p5-typo', observed=observed,
            candidates=candidates,
            expected=dict(status='ok', verification='valid',
                          sequence=list(correct_seq))))
        typo_made += 1
    repair_made = 0
    attempts = 0
    while repair_made < counts['p5_repair'] and attempts < 500:
        attempts += 1
        tokens = random_phrase(set(used_phrases),
                               length=2 if repair_made % 2 == 0 else 3)
        position = rng.randrange(len(tokens))
        replacement = rng.choice(
            [word for word in vocab if word != tokens[position]])
        observed = list(tokens)
        observed[position] = replacement
        observed_seq = phrase_sequence(observed)
        correct_seq = phrase_sequence(tokens)
        if observed_seq == correct_seq:
            continue
        candidates = candidate_set(
            observed_seq, tokens, correct_seq,
            min_distractor_distance=2)
        if candidates is None:
            continue
        p5_raw.append(dict(
            id_prefix='p5-repair', observed=observed,
            candidates=candidates,
            expected=dict(status='ok', verification='repaired',
                          sequence=list(correct_seq))))
        repair_made += 1
    for index in range(counts['p5_ambiguous']):
        tokens = random_phrase(used_phrases, length=2)
        position = rng.randrange(2)
        options = [word for word in vocab if word != tokens[position]]
        first, second = rng.sample(options, 2)
        candidate_a = list(tokens)
        candidate_b = list(tokens)
        candidate_a[position] = first
        candidate_b[position] = second
        p5_raw.append(dict(
            id_prefix='p5-ambiguous', observed=list(tokens),
            candidates=[candidate_a, candidate_b],
            expected=dict(status='no_commitment')))
    for index in range(counts['p5_uncorrectable']):
        observed = random_phrase(used_phrases, length=2)
        observed_seq = phrase_sequence(observed)
        candidates = []
        candidate_sequences = set()
        attempts = 0
        while len(candidates) < 2 and attempts < 2000:
            attempts += 1
            other = tuple(rng.sample(vocab, 2))
            other_seq = phrase_sequence(other)
            if _hamming(observed_seq, other_seq) < 2:
                continue
            if other_seq in candidate_sequences:
                continue
            candidate_sequences.add(other_seq)
            candidates.append(list(other))
        if len(candidates) < 2:
            continue
        p5_raw.append(dict(
            id_prefix='p5-uncorrectable', observed=list(observed),
            candidates=candidates,
            expected=dict(status='no_commitment')))
    for index in range(counts['p5_unknown']):
        observed = unknown_phrase(used_phrases)
        candidate = random_phrase(used_phrases, length=len(observed))
        p5_raw.append(dict(
            id_prefix='p5-unknown', observed=list(observed),
            candidates=[list(candidate)],
            expected=dict(status='no_commitment')))
    p5_public, p5_gold = _finalize(
        p5_raw, 'p5', rng, key_fields=('observed', 'candidates'))

    public = dict(
        P1_recall=p1_recall_public,
        P1_unseen=p1_unseen_public,
        P2_composition=p2_comp_public,
        P2_variants=p2_var_public,
        P3_order=p3_public,
        P4_reconstruct=p4_public,
        P5_verify_repair=p5_public)
    gold = dict(
        P1_recall=p1_recall_gold,
        P1_unseen=p1_unseen_gold,
        P2_composition=p2_comp_gold,
        P2_variants=p2_var_gold,
        P3_order=p3_gold,
        P4_reconstruct=p4_gold,
        P5_verify_repair=p5_gold)
    teaching = dict(main=teaching_main)
    metadata = dict(
        seed=seed,
        vocabulary_words=len(vocab),
        taught_phrases=len(taught),
        P1_recall=len(p1_recall_public),
        P1_unseen=len(p1_unseen_public),
        P2_composition=len(p2_comp_public),
        P2_variants=len(p2_var_public),
        P3_order=len(p3_public),
        P4_reconstruct=len(p4_public),
        P4_unique=sum(1 for key, value in p4_gold.items()
                      if value.get('status') == 'ok'),
        P5_verify_repair=len(p5_public),
        P5_valid=sum(1 for key in p5_gold if key.startswith('p5-valid')),
        P5_typo=sum(1 for key in p5_gold if key.startswith('p5-typo')),
        P5_repaired=sum(1 for key in p5_gold
                        if key.startswith('p5-repair')),
        P5_ambiguous=sum(1 for key in p5_gold
                         if key.startswith('p5-ambiguous')),
        P5_uncorrectable=sum(1 for key in p5_gold
                             if key.startswith('p5-uncorrectable')),
        P5_unknown=sum(1 for key in p5_gold
                       if key.startswith('p5-unknown')),
        phrase_meaning='ordered tuple of learned word-concept IDs',
        no_raw_question_text_stored=True)
    return dict(public=public, gold=gold, teaching=teaching,
                metadata=metadata)


def _matches(prediction, expected):
    if expected.get('status') == 'no_commitment':
        return prediction.get('status') == 'no_commitment'
    if prediction.get('status') != 'ok':
        return False
    for key, value in expected.items():
        if key == 'status':
            continue
        if prediction.get(key) != value:
            return False
    return True


def _accuracy(preds, golds):
    total = len(golds)
    if total == 0:
        return dict(total=0, correct=0, accuracy=None)
    correct = sum(1 for key in golds
                  if _matches(preds.get(key, {}), golds[key]))
    return dict(total=total, correct=correct, accuracy=correct / total)


def _false_accept_rate(preds, golds):
    negatives = [key for key, value in golds.items()
                 if value.get('status') == 'no_commitment']
    if not negatives:
        return 0.0
    false_accepts = sum(
        1 for key in negatives
        if preds.get(key, {}).get('status') == 'ok')
    return false_accepts / len(negatives)


def _subset(golds, prefix):
    return {key: value for key, value in golds.items()
            if key.startswith(prefix)}


def evaluate(predictions, gold):
    p1_recall = _accuracy(predictions.get('P1_recall', {}),
                          gold['P1_recall'])
    p1_unseen = _accuracy(predictions.get('P1_unseen', {}),
                          gold['P1_unseen'])
    p1_false_accept = _false_accept_rate(
        predictions.get('P1_unseen', {}), gold['P1_unseen'])
    p2_comp = _accuracy(predictions.get('P2_composition', {}),
                        gold['P2_composition'])
    p2_var = _accuracy(predictions.get('P2_variants', {}),
                       gold['P2_variants'])
    p2_false_accept = _false_accept_rate(
        predictions.get('P2_composition', {}), gold['P2_composition'])
    p3 = _accuracy(predictions.get('P3_order', {}), gold['P3_order'])
    p3_false_accept = _false_accept_rate(
        predictions.get('P3_order', {}), gold['P3_order'])
    p4_pred = predictions.get('P4_reconstruct', {})
    p4_gold = gold['P4_reconstruct']
    p4_unique_gold = {key: value for key, value in p4_gold.items()
                      if value.get('status') == 'ok'}
    p4_negative_gold = {key: value for key, value in p4_gold.items()
                        if value.get('status') == 'no_commitment'}
    p4_unique = _accuracy(p4_pred, p4_unique_gold)
    p4_abstain = _accuracy(p4_pred, p4_negative_gold)
    p4_false_accept = _false_accept_rate(p4_pred, p4_gold)
    p5_pred = predictions.get('P5_verify_repair', {})
    p5_gold = gold['P5_verify_repair']
    p5_valid = _accuracy(p5_pred, _subset(p5_gold, 'p5-valid'))
    p5_typo = _accuracy(p5_pred, _subset(p5_gold, 'p5-typo'))
    p5_repair = _accuracy(p5_pred, _subset(p5_gold, 'p5-repair'))
    p5_negative_gold = {key: value for key, value in p5_gold.items()
                        if value.get('status') == 'no_commitment'}
    p5_abstain = _accuracy(p5_pred, p5_negative_gold)
    p5_false_accept = _false_accept_rate(p5_pred, p5_gold)
    return dict(
        P1=dict(recall_exact=p1_recall,
                unseen_abstention=p1_unseen,
                false_accept_rate=p1_false_accept),
        P2=dict(composition_exact=p2_comp,
                variants_exact=p2_var,
                false_accept_rate=p2_false_accept),
        P3=dict(order_discrimination=p3,
                false_accept_rate=p3_false_accept),
        P4=dict(unique_reconstruction=p4_unique,
                abstention_on_ambiguity=p4_abstain,
                false_accept_rate=p4_false_accept),
        P5=dict(valid_exact=p5_valid,
                typo_repair_exact=p5_typo,
                repair_exact=p5_repair,
                abstention_on_insufficient=p5_abstain,
                false_accept_rate=p5_false_accept),
        approved_floors=STAGE_P_FLOORS,
        max_false_accept=MAX_FALSE_ACCEPT)


def selfcheck():
    word_items = [
        dict(form=f'w{chr(97 + index // 26)}{chr(97 + index % 26)}x',
             concept=index)
        for index in range(30)]
    suite = build_suite(word_items, seed=123, compact=True)
    public_text = str(suite['public'])
    checks = dict(
        no_gold_in_public=bool(
            'expected' not in public_text and 'gold' not in public_text),
        no_concept_in_public=bool(
            'phrase_concept' not in public_text
            and 'concept' not in public_text),
        has_p1=bool(suite['public']['P1_recall']
                    and suite['public']['P1_unseen']),
        has_p2=bool(suite['public']['P2_composition']
                    and suite['public']['P2_variants']),
        has_p3=bool(suite['public']['P3_order']),
        has_p4=bool(suite['public']['P4_reconstruct']),
        has_p5=bool(suite['public']['P5_verify_repair']),
        teaching_has_concepts=bool(
            all('phrase_concept' in item
                for item in suite['teaching']['main'])),
        gold_blocks=bool(set(suite['gold']) == {
            'P1_recall', 'P1_unseen', 'P2_composition', 'P2_variants',
            'P3_order', 'P4_reconstruct', 'P5_verify_repair'}),
    )
    return dict(checks=checks, all_ok=all(checks.values()))
