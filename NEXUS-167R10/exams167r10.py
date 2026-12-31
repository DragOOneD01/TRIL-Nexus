"""NEXUS-167R10 integrated L/W/P/C/S diagnostic suite (fresh items).

~100 new diagnostic items over the frozen NEXUS-167R9 runtime, with fresh
structure ref-id prefixes (rp/rb) and fresh unseen/ungrounded word samples
so nothing overlaps R9 public exam payloads. Diagnostic only: no promotion
threshold; failure taxonomy separates lexical unknown, known-word semantic
gap, semantic relation/claim misinterpretation, composition failure,
reasoning/verification failure and structural failure. Gold stays sealed.
"""

import json
import random


LETTERS = 'abcdefghijklmnopqrstuvwxyz'
ALPHABET_INDEX = {letter: index for index, letter in enumerate(LETTERS)}

FAILURE_ATTRIBUTION = {
    'unknown_word_overaccept': 'Stage W lexical knowledge (unknown word)',
    'unknown_word_failure': 'Stage W lexical knowledge (unknown word)',
    'known_word_semantic_gap_overaccept':
        'Stage S lexicon coverage (known word, ungrounded meaning)',
    'semantic_gap_failure':
        'Stage S lexicon coverage (known word, ungrounded meaning)',
    'semantic_relation_misinterpretation':
        'Stage S semantic claim/relation interpretation',
    'semantic_claim_abstention':
        'Stage S semantic claim/relation interpretation (abstention)',
    'semantic_claim_failure':
        'Stage S semantic claim/relation interpretation',
    'composition_abstention':
        'Stage P/C/S2 semantic composition (abstention)',
    'composition_wrong':
        'Stage P/C/S2 semantic composition (wrong composition)',
    'reasoning_verification_abstention':
        'Stage S4 semantic-constrained reasoning/verification (abstention)',
    'reasoning_verification_wrong':
        'Stage S4 semantic-constrained reasoning/verification (wrong)',
    'reasoning_overaccept':
        'Stage S4 semantic-constrained reasoning/verification (overaccept)',
    'reasoning_failure':
        'Stage S4 semantic-constrained reasoning/verification',
    'structural_abstention':
        'Stage L/W/P/C structural foundation (abstention)',
    'structural_wrong':
        'Stage L/W/P/C structural foundation (wrong)',
}


def _canonical(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':'),
                      ensure_ascii=True)


def _deep_copy(value):
    return json.loads(_canonical(value))


def _letter_seq(word):
    return tuple(ALPHABET_INDEX[ch] for ch in str(word).casefold())


def _hamming(a, b):
    return sum(1 for x, y in zip(a, b) if x != y)


def _case_word(word, pattern):
    if pattern == 'upper':
        return word.upper()
    if pattern == 'capitalize':
        return word.capitalize()
    if pattern == 'alternating':
        return ''.join(ch.upper() if index % 2 == 0 else ch.lower()
                       for index, ch in enumerate(word))
    return word


def _case_structure(node, pattern):
    kind = node.get('kind')
    if kind == 'phrase':
        return {'kind': 'phrase', 'ref_id': node['ref_id'],
                'tokens': [_case_word(token, pattern)
                           for token in node['tokens']]}
    if kind == 'group':
        return {'kind': 'group',
                'children': [_case_structure(child, pattern)
                             for child in node['children']]}
    return _deep_copy(node)


def _finalize(raw_items, prefix, rng, key_fields=None):
    items = list(raw_items)
    rng.shuffle(items)
    public = []
    gold = {}
    for index, raw in enumerate(items):
        item_id = f'{prefix}-{index:04d}'
        entry = {'id': item_id}
        fields = (key_fields if key_fields is not None else
                  [key for key in raw
                   if key not in ('expected', 'id_prefix')])
        for key in fields:
            if key in raw:
                entry[key] = raw[key]
        public.append(entry)
        gold[item_id] = raw['expected']
    return public, gold


def build_suite(word_items, lexicon_entries, seed=168100, compact=False):
    rng = random.Random(seed)
    concept_of = {}
    form_of = {}
    for item in word_items:
        form = str(item['form']).casefold()
        if not form or not all('a' <= ch <= 'z' for ch in form):
            continue
        concept = int(item['concept'])
        concept_of[form] = concept
        form_of[concept] = form
    vocab = sorted(concept_of)
    vocab_by_length = {}
    for word in vocab:
        vocab_by_length.setdefault(len(word), []).append(word)
    lexicon_oracle = {}
    for item in lexicon_entries:
        concept = int(item['concept'])
        if concept in form_of:
            lexicon_oracle[concept] = dict(
                atom=str(item['atom']), type=str(item['type']))
    if len(lexicon_oracle) < 20:
        raise ValueError('diagnostic requires frozen grounded lexicon')
    grounded_concepts = sorted(lexicon_oracle)
    grounded_words = [form_of[c] for c in grounded_concepts]
    atoms_of_type = {}
    for concept in grounded_concepts:
        entry = lexicon_oracle[concept]
        atoms_of_type.setdefault(entry['type'], []).append(form_of[concept])
    ungrounded_pool = [c for c in sorted(form_of)
                       if c not in lexicon_oracle]
    if len(ungrounded_pool) < 15:
        raise ValueError('diagnostic requires at least 15 ungrounded words')
    fresh_ungrounded = ungrounded_pool[10:25] if len(ungrounded_pool) >= 25 \
        else ungrounded_pool[-15:]
    ungrounded_words = [form_of[c] for c in fresh_ungrounded]
    types_cycle = ('entity', 'object', 'quantity', 'action')

    if compact:
        counts = dict(d1_unknown=4, d2_word=3, d2_struct=1,
                      d3_true=2, d3_false=2, d4_plain=2, d4_var=2,
                      d5_rec_unique=1, d5_rep_unique=1,
                      d5_ambiguous=1, d5_nomatch=1, d6=3)
    else:
        counts = dict(d1_unknown=15, d2_word=10, d2_struct=5,
                      d3_true=10, d3_false=10, d4_plain=12, d4_var=8,
                      d5_rec_unique=5, d5_rep_unique=5,
                      d5_ambiguous=5, d5_nomatch=5, d6=10)

    used_unknown = set()

    def random_unknown_word():
        for _ in range(10000):
            length = rng.randint(4, 8)
            word = ''.join(LETTERS[rng.randrange(len(LETTERS))]
                           for _ in range(length))
            if word in concept_of or word in used_unknown:
                continue
            seq = _letter_seq(word)
            if any(_hamming(seq, _letter_seq(other)) <= 1
                   for other in vocab_by_length.get(length, [])):
                continue
            used_unknown.add(word)
            return word
        raise RuntimeError('unable to sample unknown word')

    def concept_of_token(token):
        return concept_of[str(token).casefold()]

    def semantic_pair(token):
        entry = lexicon_oracle[concept_of_token(token)]
        return [entry['atom'], entry['type']]

    def collect_leaves(node):
        result = []

        def walk(current):
            kind = current.get('kind')
            if kind == 'phrase':
                result.append(current)
            elif kind == 'group':
                for child in current.get('children') or []:
                    walk(child)

        walk(node)
        return result

    def find_leaf(node, ref_id):
        for leaf in collect_leaves(node):
            if str(leaf.get('ref_id')) == str(ref_id):
                return leaf
        return None

    def leaf_tokens_map(node):
        return {str(leaf['ref_id']): list(leaf['tokens'])
                for leaf in collect_leaves(node)}

    def oracle_r8_resolved(node):
        leaves = leaf_tokens_map(node)

        def build(current):
            kind = current.get('kind')
            if kind == 'phrase':
                return ['phrase', [concept_of_token(token)
                                   for token in current['tokens']]]
            if kind == 'group':
                return ['group', [build(child)
                                  for child in current['children']]]
            if kind == 'bind':
                ref = str(current['ref_id'])
                index = int(current['word_index'])
                return ['bind', concept_of_token(
                    leaves[ref][index - 1])]
            raise ValueError(f'unsupported kind: {kind}')

        return build(node)

    def oracle_semantic(node):
        leaves = leaf_tokens_map(node)

        def build(current):
            kind = current.get('kind')
            if kind == 'phrase':
                return ['phrase', [semantic_pair(token)
                                   for token in current['tokens']]]
            if kind == 'group':
                return ['group', [build(child)
                                  for child in current['children']]]
            if kind == 'bind':
                ref = str(current['ref_id'])
                index = int(current['word_index'])
                return ['bind', semantic_pair(leaves[ref][index - 1])]
            raise ValueError(f'unsupported kind: {kind}')

        return build(node)

    def oracle_semantic_maps(node):
        leaves = {}
        binds = {}
        leaf_tokens = leaf_tokens_map(node)
        for leaf in collect_leaves(node):
            leaves[str(leaf['ref_id'])] = [
                semantic_pair(token) for token in leaf['tokens']]

        def walk(current):
            kind = current.get('kind')
            if kind == 'bind':
                ref = str(current['ref_id'])
                index = int(current['word_index'])
                binds[str(current['bind_id'])] = semantic_pair(
                    leaf_tokens[ref][index - 1])
            elif kind == 'group':
                for child in current['children']:
                    walk(child)

        walk(node)
        return leaves, binds

    def random_phrase():
        length = 2 if rng.random() < 0.55 else 3
        return list(rng.sample(grounded_words, length))

    def make_structure(bind_count=None, leaf_count=None):
        for _ in range(1000):
            n_leaves = leaf_count or (2 if rng.random() < 0.45 else 3)
            n_leaves = min(n_leaves, len(grounded_words))
            leaves = [
                {'kind': 'phrase', 'ref_id': f'rp{index}',
                 'tokens': random_phrase()}
                for index in range(n_leaves)]
            if n_leaves == 2:
                node = {'kind': 'group',
                        'children': [leaves[0], leaves[1]]}
            else:
                shape = rng.randrange(3)
                if shape == 0:
                    node = {'kind': 'group',
                            'children': [leaves[0], leaves[1], leaves[2]]}
                elif shape == 1:
                    node = {'kind': 'group', 'children': [
                        {'kind': 'group',
                         'children': [leaves[0], leaves[1]]}, leaves[2]]}
                else:
                    node = {'kind': 'group', 'children': [
                        leaves[0], {'kind': 'group',
                                    'children': [leaves[1], leaves[2]]}]}
            if bind_count is None:
                bind_count = 1 if rng.random() < 0.45 else 0
            for bind_index in range(bind_count):
                target_leaf = rng.choice(leaves)
                word_index = rng.randint(1, len(target_leaf['tokens']))
                node['children'].append({
                    'kind': 'bind', 'bind_id': f'rb{bind_index}',
                    'ref_id': target_leaf['ref_id'],
                    'word_index': word_index})
            return node
        raise RuntimeError('unable to sample structure')

    def replace_word(node, ref_id, position, new_word):
        cloned = _deep_copy(node)
        leaf = find_leaf(cloned, ref_id)
        leaf['tokens'][position] = new_word
        return cloned

    # D1 lexical unknown words.
    d1_raw = []
    synthetic_count = max(1, counts['d1_unknown'] - 5)
    for index in range(synthetic_count):
        d1_raw.append(dict(
            word=random_unknown_word(),
            expected=dict(status='no_commitment')))
    nonletter = ['@diag', '123diag', 'no-word2', '??', '#diag']
    for word in nonletter[:counts['d1_unknown'] - len(d1_raw)]:
        d1_raw.append(dict(
            word=word, expected=dict(status='no_commitment')))
    d1_public, d1_gold = _finalize(
        d1_raw, 'd1-unknown', rng, key_fields=('word',))

    # D2 known word but ungrounded semantic meaning.
    d2_raw = []
    for word in ungrounded_words[:counts['d2_word']]:
        d2_raw.append(dict(
            word=word, expected=dict(status='no_commitment')))
    made_struct = 0
    while made_struct < counts['d2_struct']:
        node = make_structure(bind_count=0)
        leaf = rng.choice(collect_leaves(node))
        position = rng.randrange(len(leaf['tokens']))
        replacement = rng.choice(ungrounded_words)
        structure = replace_word(
            node, leaf['ref_id'], position, replacement)
        d2_raw.append(dict(
            structure=structure,
            expected=dict(status='no_commitment')))
        made_struct += 1
    d2_public, d2_gold = _finalize(
        d2_raw, 'd2-gap', rng, key_fields=('word', 'structure'))

    # D3 semantic claim verification true/false.
    d3_raw = []

    def make_claim(node, veracity):
        leaves_sem, binds_sem = oracle_semantic_maps(node)
        use_bound = bool(binds_sem) and (rng.random() < 0.5)
        if use_bound:
            bind_id = rng.choice(sorted(binds_sem))
            pair = binds_sem[bind_id]
            if veracity:
                return dict(kind='bound', bind_id=bind_id,
                            atom=pair[0], type=pair[1])
            if rng.random() < 0.5:
                wrong_atoms = [
                    lexicon_oracle[c]['atom']
                    for c in grounded_concepts
                    if lexicon_oracle[c]['atom'] != pair[0]]
                return dict(kind='bound', bind_id=bind_id,
                            atom=rng.choice(wrong_atoms), type=pair[1])
            wrong_types = [t for t in types_cycle if t != pair[1]]
            return dict(kind='bound', bind_id=bind_id,
                        atom=pair[0], type=rng.choice(wrong_types))
        leaf_ref = rng.choice(sorted(leaves_sem))
        pairs = leaves_sem[leaf_ref]
        word_index = rng.randint(1, len(pairs))
        pair = pairs[word_index - 1]
        if veracity:
            return dict(kind='word_type', leaf_ref=leaf_ref,
                        word_index=word_index,
                        atom=pair[0], type=pair[1])
        if rng.random() < 0.5:
            wrong_atoms = [
                lexicon_oracle[c]['atom']
                for c in grounded_concepts
                if lexicon_oracle[c]['atom'] != pair[0]]
            return dict(kind='word_type', leaf_ref=leaf_ref,
                        word_index=word_index,
                        atom=rng.choice(wrong_atoms), type=pair[1])
        wrong_types = [t for t in types_cycle if t != pair[1]]
        return dict(kind='word_type', leaf_ref=leaf_ref,
                    word_index=word_index,
                    atom=pair[0], type=rng.choice(wrong_types))

    for index in range(counts['d3_true']):
        node = make_structure()
        d3_raw.append(dict(
            structure=node, claim=make_claim(node, True),
            expected=dict(status='ok', verified=True)))
    for index in range(counts['d3_false']):
        node = make_structure()
        d3_raw.append(dict(
            structure=node, claim=make_claim(node, False),
            expected=dict(status='ok', verified=False)))
    d3_public, d3_gold = _finalize(
        d3_raw, 'd3-claim', rng, key_fields=('structure', 'claim'))

    # D4 semantic composition (fresh structures/hierarchy/binds/variants).
    d4_raw = []
    for index in range(counts['d4_plain']):
        node = make_structure()
        d4_raw.append(dict(
            structure=node,
            expected=dict(status='ok',
                          semantic=oracle_semantic(node))))
    pattern_cycle = ('upper', 'capitalize', 'alternating')
    for index in range(counts['d4_var']):
        node = make_structure()
        variant = _case_structure(node, pattern_cycle[index % 3])
        if _canonical(variant) == _canonical(node):
            variant = _case_structure(node, 'upper')
        d4_raw.append(dict(
            structure=variant,
            expected=dict(status='ok',
                          semantic=oracle_semantic(node))))
    d4_public, d4_gold = _finalize(
        d4_raw, 'd4-comp', rng, key_fields=('structure',))

    # D5 semantic-constrained reconstruction/repair reasoning.
    d5_raw = []

    def make_s4_base():
        return make_structure(bind_count=0)

    for index in range(counts['d5_rec_unique']):
        base = make_s4_base()
        leaf = rng.choice(collect_leaves(base))
        position = rng.randrange(len(leaf['tokens']))
        target_word = leaf['tokens'][position]
        target_pair = semantic_pair(target_word)
        partial = replace_word(base, leaf['ref_id'], position, None)
        candidates = [base]
        for _ in range(2):
            other = rng.choice([
                word for word in grounded_words
                if concept_of_token(word) != concept_of_token(target_word)])
            candidates.append(replace_word(
                base, leaf['ref_id'], position, other))
        rng.shuffle(candidates)
        requirement = dict(kind='word_type', leaf_ref=leaf['ref_id'],
                           word_index=position + 1,
                           atom=target_pair[0], type=target_pair[1])
        d5_raw.append(dict(
            kind='reconstruct', partial=partial, candidates=candidates,
            requirement=requirement,
            expected=dict(status='ok',
                          semantic=oracle_semantic(base))))
    for index in range(counts['d5_rep_unique']):
        base = make_s4_base()
        leaf = rng.choice(collect_leaves(base))
        position = rng.randrange(len(leaf['tokens']))
        observed_word = leaf['tokens'][position]
        other_words = [
            word for word in grounded_words
            if concept_of_token(word) != concept_of_token(observed_word)]
        target_word, alt_word = rng.sample(other_words, 2)
        target_pair = semantic_pair(target_word)
        observed = replace_word(
            base, leaf['ref_id'], position, observed_word)
        cand_target = replace_word(
            base, leaf['ref_id'], position, target_word)
        cand_alt = replace_word(
            base, leaf['ref_id'], position, alt_word)
        candidates = [cand_target, cand_alt]
        rng.shuffle(candidates)
        requirement = dict(kind='word_type', leaf_ref=leaf['ref_id'],
                           word_index=position + 1,
                           atom=target_pair[0], type=target_pair[1])
        d5_raw.append(dict(
            kind='repair', observed=observed, candidates=candidates,
            requirement=requirement,
            expected=dict(status='ok', verification='repaired',
                          semantic=oracle_semantic(cand_target))))
    for index in range(counts['d5_ambiguous']):
        base = make_s4_base()
        leaf = rng.choice(collect_leaves(base))
        position = rng.randrange(len(leaf['tokens']))
        if index % 2 == 0:
            shared_type = rng.choice(types_cycle)
            options = atoms_of_type[shared_type]
            word_a, word_b = rng.sample(options, 2)
            partial = replace_word(base, leaf['ref_id'], position, None)
            cand_a = replace_word(
                base, leaf['ref_id'], position, word_a)
            cand_b = replace_word(
                base, leaf['ref_id'], position, word_b)
            requirement = dict(kind='word_type', leaf_ref=leaf['ref_id'],
                               word_index=position + 1,
                               type=shared_type)
            d5_raw.append(dict(
                kind='reconstruct', partial=partial,
                candidates=[cand_a, cand_b], requirement=requirement,
                expected=dict(status='no_commitment')))
        else:
            observed_word = leaf['tokens'][position]
            shared_type = rng.choice(types_cycle)
            options = [
                word for word in atoms_of_type[shared_type]
                if concept_of_token(word) != concept_of_token(observed_word)]
            if len(options) < 2:
                options = [word for word in grounded_words
                           if concept_of_token(word)
                           != concept_of_token(observed_word)]
            word_a, word_b = rng.sample(options, 2)
            observed = replace_word(
                base, leaf['ref_id'], position, observed_word)
            cand_a = replace_word(
                base, leaf['ref_id'], position, word_a)
            cand_b = replace_word(
                base, leaf['ref_id'], position, word_b)
            requirement = dict(kind='word_type', leaf_ref=leaf['ref_id'],
                               word_index=position + 1,
                               type=shared_type)
            d5_raw.append(dict(
                kind='repair', observed=observed,
                candidates=[cand_a, cand_b], requirement=requirement,
                expected=dict(status='no_commitment')))
    for index in range(counts['d5_nomatch']):
        base = make_s4_base()
        leaf = rng.choice(collect_leaves(base))
        position = rng.randrange(len(leaf['tokens']))
        cand_words = rng.sample(atoms_of_type['entity'], 2)
        cand_a = replace_word(
            base, leaf['ref_id'], position, cand_words[0])
        cand_b = replace_word(
            base, leaf['ref_id'], position, cand_words[1])
        requirement = dict(kind='word_type', leaf_ref=leaf['ref_id'],
                           word_index=position + 1, type='action')
        if index % 2 == 0:
            partial = replace_word(base, leaf['ref_id'], position, None)
            d5_raw.append(dict(
                kind='reconstruct', partial=partial,
                candidates=[cand_a, cand_b], requirement=requirement,
                expected=dict(status='no_commitment')))
        else:
            observed_word = leaf['tokens'][position]
            observed = replace_word(
                base, leaf['ref_id'], position, observed_word)
            d5_raw.append(dict(
                kind='repair', observed=observed,
                candidates=[cand_a, cand_b], requirement=requirement,
                expected=dict(status='no_commitment')))
    d5_public, d5_gold = _finalize(d5_raw, 'd5-reason', rng)

    # D6 structural control.
    d6_raw = []
    for index in range(counts['d6']):
        node = make_structure()
        d6_raw.append(dict(
            structure=node,
            expected=dict(status='ok',
                          structure=oracle_r8_resolved(node))))
    d6_public, d6_gold = _finalize(
        d6_raw, 'd6-struct', rng, key_fields=('structure',))

    public = dict(
        D1_lexical_unknown=d1_public,
        D2_semantic_gap=d2_public,
        D3_semantic_claims=d3_public,
        D4_semantic_composition=d4_public,
        D5_semantic_reasoning=d5_public,
        D6_structure_control=d6_public)
    gold = dict(
        D1_lexical_unknown=d1_gold,
        D2_semantic_gap=d2_gold,
        D3_semantic_claims=d3_gold,
        D4_semantic_composition=d4_gold,
        D5_semantic_reasoning=d5_gold,
        D6_structure_control=d6_gold)
    metadata = dict(
        seed=seed,
        diagnostic_items=sum(len(block) for block in public.values()),
        D1_lexical_unknown=len(d1_public),
        D2_semantic_gap=len(d2_public),
        D3_semantic_claims=len(d3_public),
        D4_semantic_composition=len(d4_public),
        D5_semantic_reasoning=len(d5_public),
        D6_structure_control=len(d6_public),
        grounded_concepts=len(grounded_concepts),
        fresh_ungrounded_words=len(ungrounded_words),
        no_promotion_threshold=True,
        diagnostic_only=True,
        failure_attribution=dict(FAILURE_ATTRIBUTION),
        no_raw_question_text_stored=True)
    return dict(public=public, gold=gold, metadata=metadata)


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


def evaluate(predictions, gold):
    taxonomy = {}

    def add_failure(category):
        taxonomy[category] = taxonomy.get(category, 0) + 1

    blocks = {}
    totals = dict(total=0, correct=0, correct_abstentions=0,
                  overaccepts=0, missed_positives=0, wrong_ok=0)
    for block in ('D1_lexical_unknown', 'D2_semantic_gap',
                  'D3_semantic_claims', 'D4_semantic_composition',
                  'D5_semantic_reasoning', 'D6_structure_control'):
        pred_block = predictions.get(block, {})
        gold_block = gold[block]
        stats = dict(total=len(gold_block), correct=0,
                     correct_abstentions=0, overaccepts=0,
                     missed_positives=0, wrong_ok=0, negatives=0)
        for item_id, expected in gold_block.items():
            prediction = pred_block.get(item_id, {})
            matches = _matches(prediction, expected)
            is_negative = expected.get('status') == 'no_commitment'
            if is_negative:
                stats['negatives'] += 1
            if matches:
                stats['correct'] += 1
                if is_negative:
                    stats['correct_abstentions'] += 1
                continue
            pred_status = prediction.get('status')
            if is_negative and pred_status == 'ok':
                stats['overaccepts'] += 1
            if not is_negative and pred_status == 'no_commitment':
                stats['missed_positives'] += 1
            if not is_negative and pred_status == 'ok':
                stats['wrong_ok'] += 1
            if block == 'D1_lexical_unknown':
                if pred_status == 'ok':
                    add_failure('unknown_word_overaccept')
                else:
                    add_failure('unknown_word_failure')
            elif block == 'D2_semantic_gap':
                if pred_status == 'ok':
                    add_failure('known_word_semantic_gap_overaccept')
                else:
                    add_failure('semantic_gap_failure')
            elif block == 'D3_semantic_claims':
                if pred_status != 'ok':
                    if pred_status == 'no_commitment':
                        add_failure('semantic_claim_abstention')
                    else:
                        add_failure('semantic_claim_failure')
                else:
                    add_failure('semantic_relation_misinterpretation')
            elif block == 'D4_semantic_composition':
                if pred_status != 'ok':
                    add_failure('composition_abstention')
                else:
                    add_failure('composition_wrong')
            elif block == 'D5_semantic_reasoning':
                if not is_negative and pred_status == 'no_commitment':
                    add_failure('reasoning_verification_abstention')
                elif not is_negative and pred_status == 'ok':
                    add_failure('reasoning_verification_wrong')
                elif is_negative and pred_status == 'ok':
                    add_failure('reasoning_overaccept')
                else:
                    add_failure('reasoning_failure')
            elif block == 'D6_structure_control':
                if pred_status == 'no_commitment':
                    add_failure('structural_abstention')
                else:
                    add_failure('structural_wrong')
        stats['accuracy'] = (stats['correct'] / stats['total']
                             if stats['total'] else None)
        stats['false_accept_rate'] = (
            stats['overaccepts'] / stats['negatives']
            if stats['negatives'] else 0.0)
        blocks[block] = stats
        for key in ('total', 'correct', 'correct_abstentions',
                    'overaccepts', 'missed_positives', 'wrong_ok'):
            totals[key] += stats[key]
    totals['accuracy'] = (totals['correct'] / totals['total']
                          if totals['total'] else None)
    attribution = {category: FAILURE_ATTRIBUTION.get(category, 'unknown')
                   for category in sorted(taxonomy)}
    return dict(
        blocks=blocks,
        totals=totals,
        failure_taxonomy=dict(sorted(taxonomy.items())),
        failure_attribution=attribution,
        no_promotion_threshold=True,
        diagnostic_only=True)


def selfcheck():
    word_items = [
        dict(form=f'w{chr(97 + index // 26)}{chr(97 + index % 26)}x',
             concept=index)
        for index in range(50)]
    lexicon_entries = []
    atom_specs = ([('ent', 'entity')] * 8 + [('obj', 'object')] * 8
                  + [('qty', 'quantity')] * 4 + [('act', 'action')] * 4)
    for index, (prefix, atom_type) in enumerate(atom_specs):
        lexicon_entries.append(dict(
            concept=index, atom=f'{prefix}{index}',
            type=atom_type, evidence=f'obs-{index}'))
    suite = build_suite(word_items, lexicon_entries, seed=123,
                        compact=True)
    public_text = str(suite['public'])
    checks = dict(
        no_gold_in_public=bool(
            'expected' not in public_text and 'gold' not in public_text),
        no_concept_in_public=bool('concept' not in public_text),
        has_d1=bool(suite['public']['D1_lexical_unknown']),
        has_d2=bool(suite['public']['D2_semantic_gap']),
        has_d3=bool(suite['public']['D3_semantic_claims']),
        has_d4=bool(suite['public']['D4_semantic_composition']),
        has_d5=bool(suite['public']['D5_semantic_reasoning']),
        has_d6=bool(suite['public']['D6_structure_control']),
        gold_blocks=bool(set(suite['gold']) == {
            'D1_lexical_unknown', 'D2_semantic_gap',
            'D3_semantic_claims', 'D4_semantic_composition',
            'D5_semantic_reasoning', 'D6_structure_control'}),
    )
    return dict(checks=checks, all_ok=all(checks.values()))
