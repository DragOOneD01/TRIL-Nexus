"""NEXUS-167R5 independent orthographic exams L1-L4 (Stage L only).

Public exam inputs are separated from sealed expected answers:
- build_suite(...) returns (public, gold, memory_teach, curriculum, metadata);
- runtime predict() receives only public/memory_teach/curriculum;
- evaluate() compares predictions to gold with exact graders.
No raw third-party question text is stored; real word types are converted to
letter sequences; all forms are single characters.
"""

import hashlib
import random

from letter_runtime import LETTERS, CONCEPT_INDEX

APPROVED_FLOORS = dict(
    L1_identity=0.95,
    L1_discrimination=0.95,
    L2_binding=0.90,
    L2_order=0.90,
    L3_compose=0.90,
    L3_order=0.90,
    L4_recall=0.90,
    L4_reconstruct=0.90,
    L4_repair=0.90,
    L4_abstention=0.90,
)
MAX_FALSE_ACCEPT = 0.05


def oracle_concept(form):
    if not isinstance(form, str) or len(form) != 1 or not form.isalpha():
        return None
    letter = form.casefold()
    return CONCEPT_INDEX.get(letter)


def forms_for_concepts(concepts, salt=''):
    forms = []
    for index, concept in enumerate(concepts):
        letter = LETTERS[concept]
        digest = hashlib.sha256(
            f'{salt}:{index}:{concept}'.encode('utf-8')).hexdigest()
        forms.append(letter.upper() if int(digest[:2], 16) % 3 == 0 else letter)
    return forms


def word_forms(word, salt):
    concepts = [CONCEPT_INDEX[ch] for ch in word.casefold()
                if ch in CONCEPT_INDEX]
    return forms_for_concepts(concepts, salt=salt)


def build_curriculum():
    items = []
    for concept, letter in enumerate(LETTERS):
        items.append(dict(form=letter, concept=concept))
        items.append(dict(form=letter.upper(), concept=concept))
    return items


def _synthetic_sequence(rng, min_len=3, max_len=8):
    length = rng.randint(min_len, max_len)
    return [LETTERS[rng.randrange(len(LETTERS))] for _ in range(length)]


def build_suite(train_words, heldout_words, seed=167500):
    rng = random.Random(seed)
    public = {}
    gold = {}

    # L1 identity / discrimination / unknown fail-closed.
    forms = [letter for letter in LETTERS] + [letter.upper() for letter in LETTERS]
    l1_identity, l1_discrimination, l1_unknown = [], [], []
    l1_gold = {}
    for index, form in enumerate(forms):
        item_id = f'l1-identity-{index:03d}'
        l1_identity.append(dict(id=item_id, form=form))
        l1_gold[item_id] = dict(status='ok', concept=oracle_concept(form))
    for index in range(400):
        form_a = forms[rng.randrange(len(forms))]
        form_b = forms[rng.randrange(len(forms))]
        if index % 5 == 0:
            letter = LETTERS[rng.randrange(len(LETTERS))]
            form_a, form_b = letter, letter.upper()
        item_id = f'l1-discrim-{index:03d}'
        l1_discrimination.append(dict(id=item_id, form_a=form_a, form_b=form_b))
        l1_gold[item_id] = dict(
            status='ok', same=(oracle_concept(form_a) == oracle_concept(form_b)))
    unknown_forms = ['@', '1', 'ä', 'ß', '?']
    for index, form in enumerate(unknown_forms):
        item_id = f'l1-unknown-{index:02d}'
        l1_unknown.append(dict(id=item_id, form=form))
        l1_gold[item_id] = dict(status='no_commitment')
    public['L1_identity'] = l1_identity
    public['L1_discrimination'] = l1_discrimination
    public['L1_unknown'] = l1_unknown
    gold['L1'] = l1_gold

    # L2 position/order binding on synthetic + held-out real word sequences.
    synthetic_l2 = [''.join(_synthetic_sequence(rng))
                    for _ in range(80)]
    real_l2 = [word for word in sorted(heldout_words)
               if all(ch in CONCEPT_INDEX for ch in word.casefold())][:120]
    l2_sequences = [(word, 'synthetic') for word in synthetic_l2] + [
        (word, 'real_heldout') for word in real_l2]
    l2_public, l2_gold = [], {}
    for index, (word, stratum) in enumerate(l2_sequences):
        concepts = [CONCEPT_INDEX[ch] for ch in word]
        forms_seq = word_forms(word, salt=f'l2-{index}')
        if index % 2 == 0:
            if index % 11 == 0:
                query_form = '@'
                expected = dict(status='no_commitment')
            elif concepts and index % 7 == 0:
                chosen = LETTERS[(concepts[0] + 1) % len(LETTERS)]
                query_form = chosen.upper() if index % 3 == 0 else chosen
                expected = dict(status='ok', positions=[])
            else:
                target = rng.choice(concepts)
                query_form = (LETTERS[target].upper()
                              if rng.random() < 0.5 else LETTERS[target])
                expected = dict(
                    status='ok',
                    positions=[pos + 1 for pos, value in enumerate(concepts)
                               if value == target])
            item_id = f'l2-pos-{index:03d}'
            l2_public.append(dict(
                id=item_id, type='positions_of', sequence=forms_seq,
                query_form=query_form, stratum=stratum))
            l2_gold[item_id] = expected
        else:
            if index % 13 == 0:
                position = len(concepts) + 2
                expected = dict(status='no_commitment')
            else:
                position = rng.randint(1, len(concepts))
                expected = dict(status='ok', concept=concepts[position - 1])
            item_id = f'l2-at-{index:03d}'
            l2_public.append(dict(
                id=item_id, type='letter_at', sequence=forms_seq,
                position=position, stratum=stratum))
            l2_gold[item_id] = expected
    public['L2_binding'] = l2_public
    gold['L2'] = l2_gold

    # L3 composition/order discrimination (incl. CAT/ACT/TAC/ATC + novel).
    synthetic_l3 = [''.join(_synthetic_sequence(rng, 3, 6))
                    for _ in range(40)]
    real_l3 = [word for word in sorted(heldout_words)
               if all(ch in CONCEPT_INDEX for ch in word.casefold())][:40]
    l3_sequences = [('cat', 'synthetic')]
    for suffix in ('act', 'tac', 'atc'):
        l3_sequences.append((suffix, 'synthetic'))
    l3_sequences += [(word, 'synthetic') for word in synthetic_l3]
    l3_sequences += [(word, 'real_heldout') for word in real_l3]
    operations = ('copy', 'reverse', 'rotate_left', 'rotate_right', 'permute')
    l3_public, l3_gold = [], {}
    for index, (word, stratum) in enumerate(l3_sequences):
        concepts = [CONCEPT_INDEX[ch] for ch in word]
        forms_seq = word_forms(word, salt=f'l3-{index}')
        operation = operations[index % len(operations)]
        parameter = None
        if operation == 'rotate_left':
            parameter = 1 % max(1, len(concepts))
        elif operation == 'rotate_right':
            parameter = 1 % max(1, len(concepts))
        elif operation == 'permute':
            parameter = list(range(len(concepts)))
            rng.shuffle(parameter)
        if operation == 'copy':
            expected_seq = list(concepts)
        elif operation == 'reverse':
            expected_seq = list(reversed(concepts))
        elif operation == 'rotate_left':
            shift = parameter % len(concepts)
            expected_seq = concepts[shift:] + concepts[:shift]
        elif operation == 'rotate_right':
            shift = parameter % len(concepts)
            expected_seq = (concepts[-shift:] + concepts[:-shift]
                            if shift else list(concepts))
        else:
            expected_seq = [concepts[pos] for pos in parameter]
        item_id = f'l3-compose-{index:03d}'
        l3_public.append(dict(
            id=item_id, type='compose', sequence=forms_seq,
            operation=operation, parameter=parameter, stratum=stratum))
        l3_gold[item_id] = dict(status='ok', sequence=expected_seq)
    order_base = ['cat', 'act', 'tac', 'atc', 'apple', 'pale', 'leap']
    for index in range(160):
        base = order_base[index % len(order_base)]
        concepts = [CONCEPT_INDEX[ch] for ch in base]
        other = list(concepts)
        if index % 2 == 1 and len(other) > 1:
            swap = rng.sample(range(len(other)), 2)
            other[swap[0]], other[swap[1]] = other[swap[1]], other[swap[0]]
        a_forms = word_forms(base, salt=f'l3-a-{index}')
        b_forms = forms_for_concepts(other, salt=f'l3-b-{index}')
        item_id = f'l3-order-{index:03d}'
        l3_public.append(dict(
            id=item_id, type='order_discrimination', a=a_forms, b=b_forms))
        l3_gold[item_id] = dict(
            status='ok', same_order=(concepts == other))
    public['L3_composition'] = l3_public
    gold['L3'] = l3_gold

    # L4 memory/reconstruction/verify-repair.
    sorted_train = [word for word in sorted(set(train_words))
                    if all(ch in CONCEPT_INDEX for ch in word.casefold())]
    sampled_real = rng.sample(sorted_train, min(180, len(sorted_train)))
    synthetic_mem = [''.join(_synthetic_sequence(rng, 3, 6))
                     for _ in range(20)]
    taught_words = []
    seen_words = set()
    for word in sampled_real + synthetic_mem:
        if word not in seen_words:
            seen_words.add(word)
            taught_words.append(word)
    memory_teach = []
    taught_records = []
    for index, word in enumerate(taught_words):
        seq_id = f'mem-{index:04d}'
        forms_seq = word_forms(word, salt=f'l4-{index}')
        concepts = [CONCEPT_INDEX[ch] for ch in word]
        memory_teach.append(dict(seq_id=seq_id, forms=forms_seq))
        taught_records.append(dict(
            seq_id=seq_id, forms=forms_seq, concepts=concepts, word=word))
    l4_public = dict(recall=[], reconstruct=[], verify_repair=[])
    l4_gold = dict(recall={}, reconstruct={}, verify_repair={})
    for record in taught_records:
        l4_public['recall'].append(dict(id=f'l4-recall-{record["seq_id"]}',
                                        seq_id=record['seq_id']))
        l4_gold['recall'][f'l4-recall-{record["seq_id"]}'] = dict(
            status='ok', sequence=record['concepts'])

    # Evidence-sufficient reconstruction: unique cases from taught records.
    unique_count = 0
    for record in taught_records:
        if unique_count >= 80 or len(record['concepts']) < 2:
            continue
        missing = [rng.randrange(len(record['concepts']))]
        if len(record['concepts']) >= 4 and unique_count % 3 == 0:
            second = rng.randrange(len(record['concepts']))
            if second not in missing:
                missing.append(second)
        partial_concepts = list(record['concepts'])
        for pos in missing:
            partial_concepts[pos] = None
        partial_forms = [
            None if value is None else forms_for_concepts(
                [value], salt=f'l4-p-{unique_count}-{pos}')[0]
            for pos, value in enumerate(partial_concepts)]
        length = len(record['concepts'])
        distractors = []
        candidates_pool = [r for r in taught_records
                           if r['seq_id'] != record['seq_id']
                           and len(r['concepts']) == length]
        rng.shuffle(candidates_pool)
        for other in candidates_pool:
            if all(partial_concepts[pos] is None
                   or other['concepts'][pos] != partial_concepts[pos]
                   for pos in range(length)):
                distractors.append(other)
                if len(distractors) >= 3:
                    break
        if len(distractors) < 1:
            continue
        candidates = [record] + distractors
        candidate_forms = [c['forms'] for c in candidates]
        item_id = f'l4-reconstruct-unique-{unique_count:03d}'
        l4_public['reconstruct'].append(dict(
            id=item_id, partial=partial_forms,
            candidates=candidate_forms, stratum='unique'))
        l4_gold['reconstruct'][item_id] = dict(
            status='ok', sequence=record['concepts'])
        unique_count += 1

    # Ambiguous reconstruction (known positions shared by two candidates).
    for index in range(30):
        length = 3 if index % 2 == 0 else 4
        base_concepts = [rng.randrange(len(LETTERS)) for _ in range(length)]
        missing_positions = [1] if length == 3 else [1, 2]
        partial_concepts = [
            None if pos in missing_positions else base_concepts[pos]
            for pos in range(length)]
        left_concepts = list(base_concepts)
        right_concepts = list(base_concepts)
        alter = missing_positions[0]
        right_concepts[alter] = (
            right_concepts[alter] + 1 + rng.randrange(len(LETTERS) - 1)
        ) % len(LETTERS)
        partial_forms = [
            None if value is None else forms_for_concepts(
                [value], salt=f'l4-amb-p-{index}-{pos}')[0]
            for pos, value in enumerate(partial_concepts)]
        cand_forms = [
            forms_for_concepts(left_concepts, salt=f'l4-amb-l-{index}'),
            forms_for_concepts(right_concepts, salt=f'l4-amb-r-{index}')]
        item_id = f'l4-reconstruct-ambiguous-{index:03d}'
        l4_public['reconstruct'].append(dict(
            id=item_id, partial=partial_forms, candidates=cand_forms,
            stratum='ambiguous'))
        l4_gold['reconstruct'][item_id] = dict(status='no_commitment')

    # No matching candidate.
    for index in range(10):
        item_id = f'l4-reconstruct-nomatch-{index:03d}'
        l4_public['reconstruct'].append(dict(
            id=item_id, partial=['a', None, 't'],
            candidates=[['b', 'b', 'b'], ['c', 'c', 'c']],
            stratum='no_match'))
        l4_gold['reconstruct'][item_id] = dict(status='no_commitment')

    # Verify/repair.
    repair_records = [record for record in taught_records
                      if len(record['concepts']) >= 2][:min(120, len(taught_records))]
    clean_count = repair_count = 0
    for index, record in enumerate(repair_records):
        length = len(record['concepts'])
        candidates_pool = [r for r in taught_records
                           if r['seq_id'] != record['seq_id']
                           and len(r['concepts']) == length]
        rng.shuffle(candidates_pool)
        distractors = candidates_pool[:3]
        candidates = [record] + distractors
        candidate_forms = [c['forms'] for c in candidates]
        if clean_count < 40 and index % 3 == 0:
            item_id = f'l4-verify-clean-{clean_count:03d}'
            l4_public['verify_repair'].append(dict(
                id=item_id, observed=record['forms'],
                candidates=candidate_forms, stratum='valid'))
            l4_gold['verify_repair'][item_id] = dict(
                status='ok', verification='valid',
                sequence=record['concepts'])
            clean_count += 1
        elif repair_count < 80:
            position = rng.randrange(length)
            corrupt_concepts = list(record['concepts'])
            corrupt_concepts[position] = (
                corrupt_concepts[position] + 1
                + rng.randrange(len(LETTERS) - 1)) % len(LETTERS)
            observed_forms = forms_for_concepts(
                corrupt_concepts, salt=f'l4-corrupt-{repair_count}')
            distances = []
            for candidate in candidates:
                distance = sum(1 for a, b in zip(corrupt_concepts,
                                                 candidate['concepts'])
                               if a != b)
                distances.append(distance)
            if distances[0] != 1 or any(distance <= 1 for distance in distances[1:]):
                # fill deterministic distance>=2 synthetic distractors
                candidate_forms = [record['forms']]
                for offset in range(3):
                    synthetic = list(corrupt_concepts)
                    for pos in range(min(2, length)):
                        synthetic[pos] = (
                            corrupt_concepts[pos] + 1 + offset + pos) % len(LETTERS)
                    if synthetic == record['concepts']:
                        synthetic[0] = (synthetic[0] + 1) % len(LETTERS)
                    candidate_forms.append(forms_for_concepts(
                        synthetic, salt=f'l4-dist-{repair_count}-{offset}'))
                distances = []
                for candidate_form in candidate_forms:
                    candidate_concepts = [
                        CONCEPT_INDEX[ch] for ch in
                        [f.casefold() for f in candidate_form]]
                    distances.append(sum(
                        1 for a, b in zip(corrupt_concepts, candidate_concepts)
                        if a != b))
            if distances[0] != 1 or any(distance <= 1 for distance in distances[1:]):
                continue
            item_id = f'l4-verify-repair-{repair_count:03d}'
            l4_public['verify_repair'].append(dict(
                id=item_id, observed=observed_forms,
                candidates=candidate_forms, stratum='repaired'))
            l4_gold['verify_repair'][item_id] = dict(
                status='ok', verification='repaired',
                sequence=record['concepts'])
            repair_count += 1

    # Ambiguous repair: two candidates at distance 1.
    for index in range(20):
        observed = word_forms('bat', salt=f'l4-ambobs-{index}')
        cand_a = word_forms('cat', salt=f'l4-amba-{index}')
        cand_b = word_forms('hat', salt=f'l4-ambb-{index}')
        item_id = f'l4-verify-ambiguous-{index:03d}'
        l4_public['verify_repair'].append(dict(
            id=item_id, observed=observed, candidates=[cand_a, cand_b],
            stratum='ambiguous'))
        l4_gold['verify_repair'][item_id] = dict(status='no_commitment')

    # Uncorrectable repair: distance >= 2 from all candidates.
    for index in range(10):
        observed = word_forms('xyz', salt=f'l4-badobs-{index}')
        cand_a = word_forms('cat', salt=f'l4-bada-{index}')
        cand_b = word_forms('dog', salt=f'l4-badb-{index}')
        item_id = f'l4-verify-uncorrectable-{index:03d}'
        l4_public['verify_repair'].append(dict(
            id=item_id, observed=observed, candidates=[cand_a, cand_b],
            stratum='insufficient'))
        l4_gold['verify_repair'][item_id] = dict(status='no_commitment')

    public['L4_memory'] = l4_public
    gold['L4'] = l4_gold
    metadata = dict(
        seed=seed,
        taught_records=len(taught_records),
        real_taught_words=len(sampled_real),
        synthetic_taught_sequences=len(synthetic_mem),
        L2_synthetic=len(synthetic_l2), L2_real_heldout=len(real_l2),
        L3_synthetic=len(synthetic_l3) + 4, L3_real_heldout=len(real_l3),
        L4_recall=len(l4_public['recall']),
        L4_reconstruct_unique=unique_count,
        L4_reconstruct_ambiguous=30, L4_reconstruct_no_match=10,
        L4_verify_clean=clean_count, L4_verify_repaired=repair_count,
        L4_verify_ambiguous=20, L4_verify_uncorrectable=10,
        no_raw_question_text_stored=True)
    return dict(public=public, gold=gold, memory_teach=memory_teach,
                curriculum=build_curriculum(), metadata=metadata)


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


def _metric(preds, golds, expected_filter=None):
    items = [key for key in golds
             if expected_filter is None or expected_filter(golds[key])]
    if not items:
        return dict(total=0, correct=0, accuracy=None)
    correct = sum(1 for key in items if _matches(preds.get(key, {}),
                                                 golds[key]))
    return dict(total=len(items), correct=correct,
                accuracy=correct / len(items))


def _false_accept(preds, golds):
    negatives = [key for key, value in golds.items()
                 if value.get('status') == 'no_commitment']
    if not negatives:
        return 0.0
    false_accepts = sum(
        1 for key in negatives
        if preds.get(key, {}).get('status') == 'ok')
    return false_accepts / len(negatives)


def evaluate(predictions, gold):
    l1_pred = {**predictions.get('L1_identity', {}),
               **predictions.get('L1_discrimination', {}),
               **predictions.get('L1_unknown', {})}
    l1_gold = gold['L1']
    identity_ids = [key for key in l1_gold
                    if key.startswith('l1-identity')]
    discrim_ids = [key for key in l1_gold
                   if key.startswith('l1-discrim')]
    unknown_ids = [key for key in l1_gold
                   if key.startswith('l1-unknown')]

    def accuracy_ids(ids):
        correct = sum(1 for key in ids
                      if _matches(l1_pred.get(key, {}), l1_gold[key]))
        return dict(total=len(ids), correct=correct,
                    accuracy=correct / len(ids) if ids else None)

    l1_metrics = dict(
        identity_accuracy=accuracy_ids(identity_ids),
        discrimination_accuracy=accuracy_ids(discrim_ids),
        unknown_abstention_accuracy=accuracy_ids(unknown_ids),
        false_accept_rate=_false_accept(l1_pred, l1_gold))

    l2_pred = predictions.get('L2_binding', {})
    l2_gold = gold['L2']
    l2_metrics = dict(
        binding_exact=_metric(l2_pred, l2_gold),
        order_exact=_metric(
            {k: v for k, v in l2_pred.items() if k.startswith('l2-pos')},
            {k: v for k, v in l2_gold.items() if k.startswith('l2-pos')}),
        letter_at_accuracy=_metric(
            {k: v for k, v in l2_pred.items() if k.startswith('l2-at')},
            {k: v for k, v in l2_gold.items() if k.startswith('l2-at')}),
        abstention_on_ambiguity=_metric(
            l2_pred, l2_gold,
            lambda value: value.get('status') == 'no_commitment'),
        false_accept_rate=_false_accept(l2_pred, l2_gold))

    l3_pred = predictions.get('L3_composition', {})
    l3_gold = gold['L3']
    l3_metrics = dict(
        compose_exact=_metric(
            {k: v for k, v in l3_pred.items() if k.startswith('l3-compose')},
            {k: v for k, v in l3_gold.items() if k.startswith('l3-compose')}),
        order_discrimination_accuracy=_metric(
            {k: v for k, v in l3_pred.items() if k.startswith('l3-order')},
            {k: v for k, v in l3_gold.items() if k.startswith('l3-order')}),
        false_accept_rate=_false_accept(l3_pred, l3_gold))

    l4_pred = predictions.get('L4_memory', {})
    l4_gold = gold['L4']
    recall_gold = l4_gold['recall']
    reconstruct_gold = l4_gold['reconstruct']
    verify_gold = l4_gold['verify_repair']
    reconstruct_unique_ids = [
        key for key, value in reconstruct_gold.items()
        if value.get('status') == 'ok']
    verify_repaired_ids = [
        key for key, value in verify_gold.items()
        if value.get('verification') == 'repaired']
    verify_valid_ids = [
        key for key, value in verify_gold.items()
        if value.get('verification') == 'valid']
    insufficient_ids = (
        [key for key, value in reconstruct_gold.items()
         if value.get('status') == 'no_commitment']
        + [key for key, value in verify_gold.items()
           if value.get('status') == 'no_commitment'])
    def exact_subset(preds, golds, ids):
        correct = sum(1 for key in ids
                      if _matches(preds.get(key, {}), golds[key]))
        return dict(total=len(ids), correct=correct,
                    accuracy=correct / len(ids) if ids else None)
    all_l4_pred = {**l4_pred.get('recall', {}),
                   **l4_pred.get('reconstruct', {}),
                   **l4_pred.get('verify_repair', {})}
    all_l4_gold = {**recall_gold, **reconstruct_gold, **verify_gold}
    l4_metrics = dict(
        memory_recall_exact=exact_subset(
            l4_pred.get('recall', {}), recall_gold, list(recall_gold)),
        reconstruction_exact=exact_subset(
            l4_pred.get('reconstruct', {}), reconstruct_gold,
            reconstruct_unique_ids),
        verify_exact=exact_subset(
            l4_pred.get('verify_repair', {}), verify_gold,
            verify_valid_ids),
        repair_exact=exact_subset(
            l4_pred.get('verify_repair', {}), verify_gold,
            verify_repaired_ids),
        abstention_on_insufficient_evidence=exact_subset(
            all_l4_pred, all_l4_gold, insufficient_ids),
        false_accept_rate=_false_accept(all_l4_pred, all_l4_gold))

    def acc(metric):
        return metric.get('accuracy') if isinstance(metric, dict) else metric

    mastery = dict(
        L1_identity_passed=bool(
            acc(l1_metrics['identity_accuracy']) is not None
            and acc(l1_metrics['identity_accuracy']) >= APPROVED_FLOORS['L1_identity']),
        L1_discrimination_passed=bool(
            acc(l1_metrics['discrimination_accuracy']) is not None
            and acc(l1_metrics['discrimination_accuracy'])
            >= APPROVED_FLOORS['L1_discrimination']),
        L2_binding_passed=bool(
            acc(l2_metrics['binding_exact']) is not None
            and acc(l2_metrics['binding_exact']) >= APPROVED_FLOORS['L2_binding']),
        L2_order_passed=bool(
            acc(l2_metrics['order_exact']) is not None
            and acc(l2_metrics['order_exact']) >= APPROVED_FLOORS['L2_order']),
        L3_compose_passed=bool(
            acc(l3_metrics['compose_exact']) is not None
            and acc(l3_metrics['compose_exact']) >= APPROVED_FLOORS['L3_compose']),
        L3_order_passed=bool(
            acc(l3_metrics['order_discrimination_accuracy']) is not None
            and acc(l3_metrics['order_discrimination_accuracy'])
            >= APPROVED_FLOORS['L3_order']),
        L4_recall_passed=bool(
            acc(l4_metrics['memory_recall_exact']) is not None
            and acc(l4_metrics['memory_recall_exact'])
            >= APPROVED_FLOORS['L4_recall']),
        L4_reconstruct_passed=bool(
            acc(l4_metrics['reconstruction_exact']) is not None
            and acc(l4_metrics['reconstruction_exact'])
            >= APPROVED_FLOORS['L4_reconstruct']),
        L4_repair_passed=bool(
            acc(l4_metrics['repair_exact']) is not None
            and acc(l4_metrics['repair_exact']) >= APPROVED_FLOORS['L4_repair']),
        L4_abstention_passed=bool(
            acc(l4_metrics['abstention_on_insufficient_evidence']) is not None
            and acc(l4_metrics['abstention_on_insufficient_evidence'])
            >= APPROVED_FLOORS['L4_abstention']),
        false_accept_passed=bool(
            all(rate <= MAX_FALSE_ACCEPT for rate in (
                l1_metrics['false_accept_rate'],
                l2_metrics['false_accept_rate'],
                l3_metrics['false_accept_rate'],
                l4_metrics['false_accept_rate']))))
    return dict(
        L1=l1_metrics, L2=l2_metrics, L3=l3_metrics, L4=l4_metrics,
        mastery=mastery, all_mastery=all(mastery.values()),
        approved_floors=APPROVED_FLOORS,
        max_false_accept=MAX_FALSE_ACCEPT)


def selfcheck():
    suite = build_suite(
        ['apple', 'cat', 'bat', 'dog', 'train', 'pencil'],
        ['pale', 'leap', 'stone', 'table'], seed=123)
    public_text = str(suite['public'])
    checks = dict(
        no_expected_key_in_public=bool(
            'expected' not in public_text and 'gold' not in public_text),
        has_l1=bool(suite['public']['L1_identity']
                    and suite['public']['L1_discrimination']),
        has_l2=bool(suite['public']['L2_binding']),
        has_l3=bool(suite['public']['L3_composition']),
        has_l4=bool(suite['public']['L4_memory']['recall']
                   and suite['public']['L4_memory']['reconstruct']
                   and suite['public']['L4_memory']['verify_repair']),
        gold_blocks=bool(set(suite['gold']) == {'L1', 'L2', 'L3', 'L4'}),
        curriculum_forms=bool(len(suite['curriculum']) == 52),
    )
    return dict(checks=checks, all_ok=all(checks.values()))
