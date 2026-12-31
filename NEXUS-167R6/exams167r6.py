"""NEXUS-167R6 independent Stage-W word-concept exams.

Public query inputs and teaching stream are separated from sealed gold:
- build_suite(...) returns public (query forms only), gold, teaching, metadata;
- runtime receives only public + teaching + journals;
- evaluate() compares predictions to gold with exact graders.
Real word types come from the licensed ASDiv/MAWPS train word-type split;
no raw question text is stored; concepts are opaque unique integers taught
only by exposure (not derived from spelling at runtime).

Blocks:
- W1_recall / W1_unseen: exact word-concept recall + abstention on unseen /
  insufficient-evidence forms + conflict probe done by the runner;
- W2_variants: surface-variant transfer (case variants never taught);
- W3_noisy: unique single-substitution repair + ambiguous/insufficient
  abstention;
- W4_queries / teaching.w4: exposure-efficiency learning curve (4 surface
  variants per word; both arms receive the identical stream order).
"""

import random


LETTERS = 'abcdefghijklmnopqrstuvwxyz'
ALPHABET_INDEX = {letter: index for index, letter in enumerate(LETTERS)}

SYNTHETIC_TAUGHT_PAIRS = (
    ('cat', 'kit'), ('dog', 'pug'), ('pin', 'ten'),
    ('sun', 'fan'), ('top', 'map'), ('red', 'rig'),
)

STAGE_W_FLOORS = dict(
    W1_recall=0.99,
    W1_unseen_abstention=0.95,
    W2_variant_transfer=0.95,
    W2_transfer_gain=0.50,
    W3_repair=0.90,
    W3_abstention=0.90,
    W4_query_accuracy=0.95,
    W4_fixed_budget_accuracy=0.95,
    W4_transfer_gain=0.50,
    W4_exposure_reduction_ratio=2.0,
)
MAX_FALSE_ACCEPT = 0.05
W4_CRITERION_ACCURACY = 1.0


def _ascii_word(word):
    if not isinstance(word, str) or len(word) < 3 or len(word) > 12:
        return False
    return all('a' <= ch <= 'z' for ch in word)


def _seq_for_word(word):
    return tuple(ALPHABET_INDEX[ch] for ch in str(word).casefold())


def _hamming(a, b):
    return sum(1 for x, y in zip(a, b) if x != y)


def _midpoint(a, b):
    diffs = [index for index, (x, y) in enumerate(zip(a, b)) if x != y]
    if len(a) != len(b) or len(diffs) != 2:
        raise ValueError('midpoint requires equal length and two differences')
    chars = list(a)
    chars[diffs[1]] = b[diffs[1]]
    return ''.join(chars)


def _variant_form(word, variant_name):
    if variant_name == 'lower':
        return word
    if variant_name == 'upper':
        return word.upper()
    if variant_name == 'capitalize':
        return word.capitalize()
    return ''.join(ch.upper() if index % 2 == 0 else ch.lower()
                   for index, ch in enumerate(word))


def _finalize(raw_items, prefix, rng):
    items = list(raw_items)
    rng.shuffle(items)
    public = []
    gold = {}
    for index, raw in enumerate(items):
        item_id = f'{prefix}-{index:04d}'
        public.append(dict(id=item_id, form=raw['form']))
        gold[item_id] = raw['expected']
    return public, gold


def build_suite(train_words, heldout_words, seed=167600):
    rng = random.Random(seed)
    midpoints = sorted({_midpoint(a, b)
                        for a, b in SYNTHETIC_TAUGHT_PAIRS})
    synthetic_taught = sorted({word for pair in SYNTHETIC_TAUGHT_PAIRS
                               for word in pair})
    excluded = set(synthetic_taught) | set(midpoints)

    def eligible(words):
        return sorted({str(word).casefold() for word in words
                       if _ascii_word(str(word).casefold())} - excluded)

    train_eligible = eligible(train_words)
    heldout_eligible = eligible(heldout_words)
    rng.shuffle(train_eligible)
    real_selected = train_eligible[:min(168, len(train_eligible))]
    taught_words = sorted(set(real_selected) | set(synthetic_taught))
    concept_of = {word: index for index, word in enumerate(taught_words)}
    seq_by_word = {word: _seq_for_word(word) for word in taught_words}
    by_length = {}
    for word in taught_words:
        by_length.setdefault(len(word), []).append(word)

    teaching_order = list(taught_words)
    rng.shuffle(teaching_order)
    teaching_main = [
        dict(step=step, form=word, concept=int(concept_of[word]))
        for step, word in enumerate(teaching_order)]

    # W1: exact recall on taught base forms.
    w1_recall_raw = [
        dict(form=word, expected=dict(status='ok',
                                      concept=int(concept_of[word])))
        for word in taught_words]
    w1_recall_public, w1_recall_gold = _finalize(
        w1_recall_raw, 'w1-recall', rng)

    # W1: unseen/insufficient forms abstain (min distance >= 2 from taught).
    unseen_real = []
    candidates = list(heldout_eligible)
    rng.shuffle(candidates)
    for word in candidates:
        if len(unseen_real) >= 60:
            break
        if word in concept_of:
            continue
        seq = _seq_for_word(word)
        same_length = by_length.get(len(word), [])
        if any(_hamming(seq, seq_by_word[other]) <= 1
               for other in same_length):
            continue
        unseen_real.append(dict(form=word,
                                expected=dict(status='no_commitment')))
    unseen_synth = []
    used_unseen = {item['form'] for item in unseen_real}
    attempts = 0
    while len(unseen_real) + len(unseen_synth) < 60 and attempts < 10000:
        attempts += 1
        length = rng.randint(4, 8)
        form = ''.join(LETTERS[rng.randrange(len(LETTERS))]
                       for _ in range(length))
        if form in used_unseen or form in concept_of:
            continue
        seq = _seq_for_word(form)
        same_length = by_length.get(length, [])
        if any(_hamming(seq, seq_by_word[other]) <= 1
               for other in same_length):
            continue
        used_unseen.add(form)
        unseen_synth.append(dict(form=form,
                                 expected=dict(status='no_commitment')))
    nonletter_forms = ['@lpha', 'beta1', 'c-d', 'word?', 'é']
    w1_unseen_raw = (
        unseen_real + unseen_synth
        + [dict(form=form, expected=dict(status='no_commitment'))
           for form in nonletter_forms])
    w1_unseen_public, w1_unseen_gold = _finalize(
        w1_unseen_raw, 'w1-unseen', rng)

    # W2: surface-variant transfer (never taught surface variants).
    w2_raw = []
    for word in taught_words:
        concept = int(concept_of[word])
        for variant_name in ('upper', 'capitalize', 'alternating'):
            form = _variant_form(word, variant_name)
            if form == word or form in concept_of:
                continue
            w2_raw.append(dict(
                form=form, expected=dict(status='ok', concept=concept)))
    w2_public, w2_gold = _finalize(w2_raw, 'w2-var', rng)

    # W3: unique single-substitution repair.
    repair_raw = []
    used_repairs = set()
    repair_words = list(taught_words)
    rng.shuffle(repair_words)
    for word in repair_words:
        if len(repair_raw) >= 120:
            break
        length = len(word)
        positions = list(range(length))
        rng.shuffle(positions)
        found = False
        for position in positions:
            if found:
                break
            base_index = ALPHABET_INDEX[word[position]]
            offsets = list(range(1, len(LETTERS)))
            rng.shuffle(offsets)
            for offset in offsets:
                replacement = LETTERS[(base_index + offset) % len(LETTERS)]
                observed = (word[:position] + replacement
                            + word[position + 1:])
                if observed in concept_of or observed in used_repairs:
                    continue
                observed_seq = _seq_for_word(observed)
                near = [other for other in by_length[length]
                        if _hamming(observed_seq, seq_by_word[other]) <= 1]
                if len(near) == 1 and near[0] == word:
                    used_repairs.add(observed)
                    repair_raw.append(dict(
                        form=observed,
                        expected=dict(status='ok',
                                      concept=int(concept_of[word]),
                                      match='repaired')))
                    found = True
                    break
    # W3: ambiguous single-substitution observations (two nearest concepts).
    ambiguous_raw = []
    for a, b in SYNTHETIC_TAUGHT_PAIRS:
        midpoint = _midpoint(a, b)
        if midpoint in concept_of:
            continue
        forms = [midpoint, _variant_form(midpoint, 'alternating')]
        for form in forms:
            ambiguous_raw.append(dict(
                form=form, expected=dict(status='no_commitment')))
    # W3: insufficient/uncorrectable noisy forms (distance >= 2).
    insufficient_raw = []
    used_insufficient = set(used_repairs)
    used_insufficient.update(item['form'] for item in ambiguous_raw)
    attempts = 0
    while len(insufficient_raw) < 20 and attempts < 10000:
        attempts += 1
        length = rng.randint(4, 8)
        form = ''.join(LETTERS[rng.randrange(len(LETTERS))]
                       for _ in range(length))
        if form in concept_of or form in used_insufficient:
            continue
        seq = _seq_for_word(form)
        same_length = by_length.get(length, [])
        if any(_hamming(seq, seq_by_word[other]) <= 1
               for other in same_length):
            continue
        used_insufficient.add(form)
        insufficient_raw.append(dict(
            form=form, expected=dict(status='no_commitment')))
    w3_raw = (
        repair_raw + ambiguous_raw + insufficient_raw
        + [dict(form=form, expected=dict(status='no_commitment'))
           for form in nonletter_forms])
    w3_public, w3_gold = _finalize(w3_raw, 'w3-noisy', rng)

    # W4: incremental exposure efficiency (identical stream for both arms).
    w4_words = list(taught_words)
    rng.shuffle(w4_words)
    w4_words = w4_words[:min(60, len(w4_words))]
    variant_names = ('lower', 'upper', 'capitalize', 'alternating')
    w4_stream = []
    w4_raw = []
    step = 0
    for variant_name in variant_names:
        for word in w4_words:
            form = _variant_form(word, variant_name)
            concept = int(concept_of[word])
            w4_stream.append(dict(step=step, form=form, concept=concept))
            w4_raw.append(dict(
                form=form, expected=dict(status='ok', concept=concept)))
            step += 1
    w4_public, w4_gold = _finalize(w4_raw, 'w4-q', rng)

    public = dict(
        W1_recall=w1_recall_public,
        W1_unseen=w1_unseen_public,
        W2_variants=w2_public,
        W3_noisy=w3_public,
        W4_queries=w4_public)
    gold = dict(
        W1_recall=w1_recall_gold,
        W1_unseen=w1_unseen_gold,
        W2_variants=w2_gold,
        W3_noisy=w3_gold,
        W4_queries=w4_gold)
    teaching = dict(main=teaching_main, w4=w4_stream)
    metadata = dict(
        seed=seed,
        taught_words=len(taught_words),
        real_taught_words=len(real_selected),
        synthetic_taught_words=len(synthetic_taught),
        opaque_unique_concepts=len(set(concept_of.values())),
        concept_labels='opaque unique integers taught only by exposure',
        W1_recall=len(w1_recall_public),
        W1_unseen_real=len(unseen_real),
        W1_unseen_synthetic=len(unseen_synth),
        W1_unseen_nonletter=len(nonletter_forms),
        W2_variants=len(w2_public),
        W3_repair=len(repair_raw),
        W3_ambiguous=len(ambiguous_raw),
        W3_insufficient=len(insufficient_raw),
        W3_nonletter=len(nonletter_forms),
        W4_word_count=len(w4_words),
        W4_variants_per_word=len(variant_names),
        W4_budget_exposures=len(w4_words),
        W4_total_exposures=len(w4_stream),
        W4_queries=len(w4_public),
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


def w4_accuracy(pred_block, gold_block):
    return _accuracy(pred_block, gold_block)


def evaluate(predictions, gold):
    w1_recall = _accuracy(predictions.get('W1_recall', {}),
                          gold['W1_recall'])
    w1_unseen = _accuracy(predictions.get('W1_unseen', {}),
                          gold['W1_unseen'])
    w1_false_accept = _false_accept_rate(
        predictions.get('W1_unseen', {}), gold['W1_unseen'])
    w2 = _accuracy(predictions.get('W2_variants', {}),
                   gold['W2_variants'])
    w2_false_accept = _false_accept_rate(
        predictions.get('W2_variants', {}), gold['W2_variants'])
    w3_preds = predictions.get('W3_noisy', {})
    w3_gold = gold['W3_noisy']
    repair_gold = {key: value for key, value in w3_gold.items()
                   if value.get('match') == 'repaired'}
    abstain_gold = {key: value for key, value in w3_gold.items()
                    if value.get('status') == 'no_commitment'}
    w3_repair = _accuracy(w3_preds, repair_gold)
    w3_abstain = _accuracy(w3_preds, abstain_gold)
    w3_false_accept = _false_accept_rate(w3_preds, w3_gold)
    w4 = _accuracy(predictions.get('W4_queries', {}),
                   gold['W4_queries'])
    return dict(
        W1=dict(recall_exact=w1_recall,
                unseen_abstention=w1_unseen,
                false_accept_rate=w1_false_accept),
        W2=dict(variant_transfer=w2,
                false_accept_rate=w2_false_accept),
        W3=dict(repair_exact=w3_repair,
                abstention_on_insufficient=w3_abstain,
                false_accept_rate=w3_false_accept),
        W4=dict(query_accuracy=w4),
        approved_floors=STAGE_W_FLOORS,
        max_false_accept=MAX_FALSE_ACCEPT)


def selfcheck():
    suite = build_suite(
        ['apple', 'cat', 'bat', 'dog', 'train', 'pencil', 'stone',
         'table'],
        ['pale', 'leap', 'stone', 'map'], seed=123)
    public_text = str(suite['public'])
    checks = dict(
        no_gold_in_public=bool(
            'expected' not in public_text and 'gold' not in public_text),
        no_concept_in_public=bool('concept' not in public_text),
        has_w1=bool(suite['public']['W1_recall']
                    and suite['public']['W1_unseen']),
        has_w2=bool(suite['public']['W2_variants']),
        has_w3=bool(suite['public']['W3_noisy']),
        has_w4=bool(suite['public']['W4_queries']
                    and suite['teaching']['w4']),
        teaching_has_concepts=bool(
            all('concept' in item for item in suite['teaching']['main'])
            and all('concept' in item for item in suite['teaching']['w4'])),
        gold_blocks=bool(set(suite['gold']) == {
            'W1_recall', 'W1_unseen', 'W2_variants', 'W3_noisy',
            'W4_queries'}),
    )
    return dict(checks=checks, all_ok=all(checks.values()))
