"""NEXUS-167R8 independent Stage-C composed-structure exams.

Controlled structural composition over the frozen Stage-P phrase-concept
vocabulary (150 taught phrases from NEXUS-167R7) and 180 learned word concepts
from NEXUS-167R6. Structure meaning is the resolved explicit tree:
- phrase leaf -> ["phrase", [word-concept IDs...]]
- ordered group -> ["group", [child structures...]]
- cross-phrase bind -> ["bind", word-concept ID from referenced leaf/position]
Partial reconstruction uses wildcard word slots (None) and missing_phrase
placeholders. No raw third-party question text is stored; no grammar/semantic
parser; no semantic layer claim (future separate stage).

Blocks (public inputs separated from sealed gold):
- C1_recall / C1_unseen: taught structures + unknown/invalid bind abstention;
- C2_composition / C2_variants: new structures from known phrases + case
  variants of taught structures;
- C3_order_hierarchy: order and hierarchy discrimination pairs;
- C4_binding: structures with cross-phrase element binding;
- C5_reconstruct: partial structure reconstruction (unique/ambiguous/no-match);
- C6_verify_repair: valid, word-typo repair, selective leaf repair, selective
  bind repair, ambiguous/uncorrectable/unknown abstention.
"""

import json
import random


LETTERS = 'abcdefghijklmnopqrstuvwxyz'
ALPHABET_INDEX = {letter: index for index, letter in enumerate(LETTERS)}
LARGE_DISTANCE = 10 ** 6

STAGE_C_FLOORS = dict(
    C1_recall=0.99,
    C1_unseen_abstention=0.95,
    C2_composition_with=0.95,
    C2_composition_gain_vs_without=0.50,
    C2_variants_with=0.95,
    C2_variants_gain_vs_without=0.50,
    C3_order_with=0.90,
    C3_order_gain_vs_without=0.50,
    C4_binding_with=0.95,
    C4_binding_gain_vs_without=0.50,
    C5_reconstruct_with=0.90,
    C5_abstention=0.90,
    C6_valid_with=0.90,
    C6_typo_repair_with=0.90,
    C6_leaf_repair_with=0.90,
    C6_bind_repair_with=0.90,
    C6_abstention=0.90,
)
MAX_FALSE_ACCEPT = 0.05


def _canonical(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':'),
                      ensure_ascii=True)


def _letter_seq(word):
    return tuple(ALPHABET_INDEX[ch] for ch in str(word).casefold())


def _hamming(a, b):
    return sum(1 for x, y in zip(a, b) if x != y)


def _deep_copy(value):
    return json.loads(_canonical(value))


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


def _finalize(raw_items, prefix, rng, key_fields=('structure',)):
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


def build_suite(word_items, phrase_items, seed=167800, compact=False):
    rng = random.Random(seed)
    concept_of = {}
    for item in word_items:
        form = str(item['form']).casefold()
        if not form or not all('a' <= ch <= 'z' for ch in form):
            continue
        concept_of[form] = int(item['concept'])
    vocab = sorted(concept_of)
    if len(vocab) < 12:
        raise ValueError('Stage-C suite requires at least 12 learned words')
    vocab_by_length = {}
    for word in vocab:
        vocab_by_length.setdefault(len(word), []).append(word)
    phrase_pool = []
    seen_phrases = set()
    for item in phrase_items:
        tokens = list(item.get('tokens') or [])
        if not tokens or any(str(token).casefold() not in concept_of
                             for token in tokens):
            continue
        tokens = [str(token).casefold() for token in tokens]
        key = tuple(tokens)
        if key in seen_phrases:
            continue
        seen_phrases.add(key)
        phrase_pool.append(tokens)
    if len(phrase_pool) < 8:
        raise ValueError('Stage-C suite requires at least 8 known phrases')

    if compact:
        counts = dict(taught=15, unseen_unknown=4, unseen_bind=3,
                      composition=15, variants=10, order=12, binding=10,
                      c5_unique_word=4, c5_unique_phrase=3,
                      c5_ambiguous_word=3, c5_ambiguous_phrase=2,
                      c5_nomatch=3, c6_valid=5, c6_typo=5,
                      c6_leaf_repair=5, c6_bind_repair=4, c6_ambiguous=4,
                      c6_uncorrectable=3, c6_unknown=3)
    else:
        counts = dict(taught=120, unseen_unknown=20, unseen_bind=10,
                      composition=120, variants=80, order=100, binding=80,
                      c5_unique_word=40, c5_unique_phrase=20,
                      c5_ambiguous_word=15, c5_ambiguous_phrase=10,
                      c5_nomatch=15, c6_valid=30, c6_typo=30,
                      c6_leaf_repair=30, c6_bind_repair=25, c6_ambiguous=20,
                      c6_uncorrectable=12, c6_unknown=12)

    used_unknown = set()
    typo_used = set()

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

    def unique_typo_word(word):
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
                if corrupted in concept_of or corrupted in typo_used:
                    continue
                seq = _letter_seq(corrupted)
                near = [other for other in vocab_by_length[length]
                        if _hamming(seq, _letter_seq(other)) <= 1]
                if len(near) == 1 and near[0] == word:
                    typo_used.add(corrupted)
                    return corrupted
        return None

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

    def find_binds(node):
        result = []

        def walk(current):
            kind = current.get('kind')
            if kind == 'bind':
                result.append(current)
            elif kind == 'group':
                for child in current.get('children') or []:
                    walk(child)

        walk(node)
        return result

    def leaf_tokens_map(node):
        return {str(leaf['ref_id']): list(leaf['tokens'])
                for leaf in collect_leaves(node)}

    def oracle_meta(node):
        leaves = leaf_tokens_map(node)

        def build(current):
            kind = current.get('kind')
            if kind == 'phrase':
                return ('phrase',
                        tuple(concept_of[token]
                              for token in current['tokens']),
                        str(current['ref_id']))
            if kind == 'group':
                return ('group',
                        [build(child)
                         for child in current['children']], None)
            if kind == 'bind':
                ref = str(current['ref_id'])
                index = int(current['word_index'])
                return ('bind', concept_of[leaves[ref][index - 1]],
                        str(current['bind_id']))
            raise ValueError(f"unsupported node kind: {kind}")

        return build(node)

    def meta_rep(meta):
        if meta[0] == 'phrase':
            return ['phrase', list(meta[1])]
        if meta[0] == 'group':
            return ['group', [meta_rep(child) for child in meta[1]]]
        return ['bind', meta[1]]

    def meta_distance(a, b):
        if a[0] != b[0]:
            return LARGE_DISTANCE, []
        if a[0] == 'phrase':
            if len(a[1]) != len(b[1]):
                return LARGE_DISTANCE + abs(len(a[1]) - len(b[1])), []
            mismatches = sum(1 for x, y in zip(a[1], b[1]) if x != y)
            return (mismatches, [a[2]]) if mismatches > 0 else (0, [])
        if a[0] == 'bind':
            return (0, []) if a[1] == b[1] else (1, [a[2]])
        if len(a[1]) != len(b[1]):
            return LARGE_DISTANCE, []
        total = 0
        component_ids = []
        for child_a, child_b in zip(a[1], b[1]):
            distance, mismatches = meta_distance(child_a, child_b)
            if distance >= LARGE_DISTANCE:
                return distance, []
            total += distance
            for component_id in mismatches:
                if component_id not in component_ids:
                    component_ids.append(component_id)
        return total, component_ids

    def oracle_resolved(node):
        return meta_rep(oracle_meta(node))

    def make_structure(exclude_keys=None, bind_count=None,
                       leaf_count=None):
        exclude_keys = exclude_keys or set()
        for _ in range(1000):
            n_leaves = leaf_count or (2 if rng.random() < 0.45 else 3)
            n_leaves = min(n_leaves, len(phrase_pool))
            phrases = rng.sample(phrase_pool, n_leaves)
            leaves = [
                {'kind': 'phrase', 'ref_id': f'p{index}',
                 'tokens': list(tokens)}
                for index, tokens in enumerate(phrases)]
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
                bind_node = {
                    'kind': 'bind', 'bind_id': f'b{bind_index}',
                    'ref_id': target_leaf['ref_id'],
                    'word_index': word_index}
                node['children'].append(bind_node)
            key = _canonical(node)
            if key in exclude_keys:
                continue
            return node, key
        raise RuntimeError('unable to sample structure')

    def replace_word(node, ref_id, position, new_word):
        cloned = _deep_copy(node)
        leaf = find_leaf(cloned, ref_id)
        if leaf is None:
            raise ValueError(f'leaf not found: {ref_id}')
        leaf['tokens'][position] = new_word
        return cloned

    def replace_leaf_with_placeholder(node, ref_id):
        cloned = _deep_copy(node)

        def walk(current):
            if current.get('kind') == 'phrase' \
                    and str(current.get('ref_id')) == str(ref_id):
                return {'kind': 'missing_phrase'}
            if current.get('kind') == 'group':
                return {'kind': 'group',
                        'children': [walk(child)
                                     for child in current['children']]}
            return current

        return walk(cloned)

    def word_positions(node):
        positions = []
        for leaf in collect_leaves(node):
            for index in range(len(leaf['tokens'])):
                positions.append((str(leaf['ref_id']), index,
                                  leaf['tokens'][index]))
        return positions

    def replace_at_position(node, ref_id, position, new_word):
        return replace_word(node, ref_id, position, new_word)

    def change_bind(node, bind_node, ref_id, word_index):
        cloned = _deep_copy(node)
        for current in find_binds(cloned):
            if current.get('bind_id') == bind_node.get('bind_id'):
                current['ref_id'] = ref_id
                current['word_index'] = word_index
                break
        return cloned

    def random_word_other_than(word):
        candidates = [candidate for candidate in vocab
                      if concept_of[candidate] != concept_of[word]]
        return rng.choice(candidates)

    def random_perturb(node, n_words):
        mutated = _deep_copy(node)
        positions = word_positions(mutated)
        if len(positions) < n_words:
            n_words = len(positions)
        chosen = rng.sample(range(len(positions)), n_words)
        for index in chosen:
            ref_id, position, word = positions[index]
            replacement = random_word_other_than(word)
            leaf = find_leaf(mutated, ref_id)
            leaf['tokens'][position] = replacement
        return mutated

    def distractors_for(observed_node, target_node, count=3,
                        min_observed_distance=None):
        observed_meta = (oracle_meta(observed_node)
                         if min_observed_distance is not None else None)
        target_key = _canonical(oracle_resolved(target_node))
        results = []
        keys = {target_key}
        attempts = 0
        while len(results) < count and attempts < 5000:
            attempts += 1
            n_words = 1 if attempts % 3 == 0 else 2
            candidate = random_perturb(
                target_node, min(n_words, 3))
            key = _canonical(oracle_resolved(candidate))
            if key in keys:
                continue
            if min_observed_distance is not None:
                distance, _ = meta_distance(
                    observed_meta, oracle_meta(candidate))
                if distance < min_observed_distance:
                    continue
            keys.add(key)
            results.append(candidate)
        return results

    # Taught structures.
    taught_structures = []
    taught_keys = set()
    while len(taught_structures) < counts['taught']:
        node, key = make_structure(exclude_keys=taught_keys)
        taught_keys.add(key)
        taught_structures.append(node)
    teaching_order = list(taught_structures)
    rng.shuffle(teaching_order)
    teaching_main = [
        dict(step=step, structure=_deep_copy(node),
             structure_concept=oracle_resolved(node))
        for step, node in enumerate(teaching_order)]

    # C1 recall.
    c1_recall_raw = [
        dict(structure=_deep_copy(node),
             expected=dict(status='ok',
                           structure=oracle_resolved(node)))
        for node in taught_structures]
    c1_recall_public, c1_recall_gold = _finalize(
        c1_recall_raw, 'c1-recall', rng)
    # C1 unseen: unknown words in leaves + invalid binds.
    c1_unseen_raw = []
    for index in range(counts['unseen_unknown']):
        node, _ = make_structure(exclude_keys=taught_keys)
        leaves = collect_leaves(node)
        leaf = rng.choice(leaves)
        position = rng.randrange(len(leaf['tokens']))
        unknown = random_unknown_word()
        observed = replace_word(
            node, leaf['ref_id'], position, unknown)
        c1_unseen_raw.append(dict(
            structure=observed, expected=dict(status='no_commitment')))
    for index in range(counts['unseen_bind']):
        node, _ = make_structure(
            exclude_keys=taught_keys, bind_count=0)
        leaves = collect_leaves(node)
        if index % 2 == 0:
            bind_node = {'kind': 'bind', 'bind_id': 'b0',
                         'ref_id': 'missing_ref', 'word_index': 1}
        else:
            leaf = rng.choice(leaves)
            bind_node = {'kind': 'bind', 'bind_id': 'b0',
                         'ref_id': leaf['ref_id'],
                         'word_index': len(leaf['tokens']) + 2}
        observed = _deep_copy(node)
        observed['children'].append(bind_node)
        c1_unseen_raw.append(dict(
            structure=observed, expected=dict(status='no_commitment')))
    c1_unseen_public, c1_unseen_gold = _finalize(
        c1_unseen_raw, 'c1-unseen', rng)

    # C2 composition: new structures from known phrases.
    c2_comp_raw = []
    for index in range(counts['composition']):
        node, _ = make_structure(exclude_keys=taught_keys)
        c2_comp_raw.append(dict(
            structure=node,
            expected=dict(status='ok',
                          structure=oracle_resolved(node))))
    c2_comp_public, c2_comp_gold = _finalize(
        c2_comp_raw, 'c2-comp', rng)
    # C2 variants: taught structures with case-varied leaves.
    c2_var_raw = []
    variant_pool = list(taught_structures)
    rng.shuffle(variant_pool)
    pattern_cycle = ('upper', 'capitalize', 'alternating')
    for index, node in enumerate(variant_pool[:counts['variants']]):
        variant = _case_structure(node, pattern_cycle[index % 3])
        if _canonical(variant) == _canonical(node):
            continue
        c2_var_raw.append(dict(
            structure=variant,
            expected=dict(status='ok',
                          structure=oracle_resolved(node))))
    c2_var_public, c2_var_gold = _finalize(
        c2_var_raw, 'c2-var', rng)

    # C3 order/hierarchy discrimination pairs.
    c3_raw = []
    per_kind = max(1, counts['order'] // 4)
    for index in range(per_kind):
        # hierarchy difference: ((A,B),C) vs (A,(B,C))
        if len(phrase_pool) >= 3:
            phrases = rng.sample(phrase_pool, 3)
            leaves = [
                {'kind': 'phrase', 'ref_id': f'p{i}', 'tokens': list(tok)}
                for i, tok in enumerate(phrases)]
            node_a = {'kind': 'group', 'children': [
                {'kind': 'group',
                 'children': [leaves[0], leaves[1]]}, leaves[2]]}
            node_b = {'kind': 'group', 'children': [
                leaves[0], {'kind': 'group',
                            'children': [leaves[1], leaves[2]]}]}
            if _canonical(node_a) in taught_keys \
                    or _canonical(node_b) in taught_keys:
                continue
            c3_raw.append(dict(structure_a=node_a, structure_b=node_b,
                               expected=dict(status='ok',
                                             same_structure=False)))
    for index in range(per_kind):
        # order difference: same leaves reversed order
        phrases = rng.sample(phrase_pool, 2)
        leaves = [
            {'kind': 'phrase', 'ref_id': f'p{i}', 'tokens': list(tok)}
            for i, tok in enumerate(phrases)]
        node_a = {'kind': 'group', 'children': [leaves[0], leaves[1]]}
        node_b = {'kind': 'group', 'children': [leaves[1], leaves[0]]}
        if _canonical(node_a) in taught_keys \
                or _canonical(node_b) in taught_keys:
            continue
        c3_raw.append(dict(structure_a=node_a, structure_b=node_b,
                           expected=dict(status='ok',
                                         same_structure=False)))
    for index in range(per_kind):
        # same structure via case variants
        node_a, _ = make_structure(exclude_keys=taught_keys)
        variant = _case_structure(
            node_a, pattern_cycle[index % 3])
        if _canonical(variant) == _canonical(node_a):
            variant = _case_structure(node_a, 'upper')
        c3_raw.append(dict(structure_a=node_a, structure_b=variant,
                           expected=dict(status='ok',
                                         same_structure=True)))
    for index in range(per_kind):
        # bind difference: same leaves, different referenced element
        node_a, _ = make_structure(
            exclude_keys=taught_keys, bind_count=1)
        binds = find_binds(node_a)
        if not binds:
            continue
        bind_node = binds[0]
        leaves = leaf_tokens_map(node_a)
        current_ref = str(bind_node['ref_id'])
        current_index = int(bind_node['word_index']) - 1
        current_concept = concept_of[
            leaves[current_ref][current_index]]
        alternate = None
        for ref_id, tokens in leaves.items():
            for word_index, token in enumerate(tokens):
                if concept_of[token] != current_concept:
                    alternate = (ref_id, word_index + 1)
                    break
            if alternate is not None:
                break
        if alternate is None:
            continue
        node_b = change_bind(node_a, bind_node,
                             alternate[0], alternate[1])
        if _canonical(node_b) in taught_keys:
            continue
        c3_raw.append(dict(structure_a=node_a, structure_b=node_b,
                           expected=dict(status='ok',
                                         same_structure=False)))
    c3_public, c3_gold = _finalize(
        c3_raw, 'c3-order', rng,
        key_fields=('structure_a', 'structure_b'))

    # C4 binding: new structures with cross-phrase binds.
    c4_raw = []
    for index in range(counts['binding']):
        node, _ = make_structure(
            exclude_keys=taught_keys, bind_count=1 + (index % 2))
        c4_raw.append(dict(
            structure=node,
            expected=dict(status='ok',
                          structure=oracle_resolved(node))))
    c4_public, c4_gold = _finalize(c4_raw, 'c4-bind', rng)

    # C5 partial reconstruction (structures without binds for clean matching).
    c5_raw = []

    def make_c5_target():
        node, _ = make_structure(
            exclude_keys=taught_keys, bind_count=0)
        return node

    def c5_known_positions(partial):
        positions = []
        partial_leaves = {}

        def walk(current):
            kind = current.get('kind')
            if kind == 'phrase':
                partial_leaves[str(current['ref_id'])] = current['tokens']
            elif kind == 'group':
                for child in current.get('children') or []:
                    walk(child)

        walk(partial)
        for ref_id, tokens in partial_leaves.items():
            for position, token in enumerate(tokens):
                if token is not None:
                    positions.append((ref_id, position))
        return positions

    def c5_incompatible_distractors(target, partial, count=3):
        known_positions = c5_known_positions(partial)
        results = []
        keys = {_canonical(oracle_resolved(target))}
        attempts = 0
        while len(results) < count and attempts < 5000 \
                and known_positions:
            attempts += 1
            ref_id, position = rng.choice(known_positions)
            leaf = find_leaf(target, ref_id)
            original = leaf['tokens'][position]
            replacement = random_word_other_than(original)
            candidate = replace_word(
                target, ref_id, position, replacement)
            key = _canonical(oracle_resolved(candidate))
            if key in keys:
                continue
            keys.add(key)
            results.append(candidate)
        return results

    for index in range(counts['c5_unique_word']):
        target = make_c5_target()
        leaves = collect_leaves(target)
        leaf = rng.choice(leaves)
        position = rng.randrange(len(leaf['tokens']))
        partial = replace_word(target, leaf['ref_id'], position, None)
        candidates = [target] + c5_incompatible_distractors(
            target, partial, count=3)
        if len(candidates) < 2:
            continue
        rng.shuffle(candidates)
        c5_raw.append(dict(
            id_prefix='c5-unique', partial=partial,
            candidates=candidates,
            expected=dict(status='ok',
                          structure=oracle_resolved(target))))
    for index in range(counts['c5_unique_phrase']):
        target = make_c5_target()
        leaves = collect_leaves(target)
        if len(leaves) < 2:
            continue
        leaf = rng.choice(leaves)
        partial = replace_leaf_with_placeholder(target, leaf['ref_id'])
        candidates = [target] + c5_incompatible_distractors(
            target, partial, count=3)
        if len(candidates) < 2:
            continue
        rng.shuffle(candidates)
        c5_raw.append(dict(
            id_prefix='c5-unique', partial=partial,
            candidates=candidates,
            expected=dict(status='ok',
                          structure=oracle_resolved(target))))
    for index in range(counts['c5_ambiguous_word']):
        target_a = make_c5_target()
        leaf = rng.choice(collect_leaves(target_a))
        position = rng.randrange(len(leaf['tokens']))
        original_word = leaf['tokens'][position]
        alternative_word = random_word_other_than(original_word)
        target_b = replace_word(
            target_a, leaf['ref_id'], position, alternative_word)
        partial = replace_word(
            target_a, leaf['ref_id'], position, None)
        c5_raw.append(dict(
            id_prefix='c5-ambiguous', partial=partial,
            candidates=[target_a, target_b],
            expected=dict(status='no_commitment')))
    for index in range(counts['c5_ambiguous_phrase']):
        target_a = make_c5_target()
        leaves = collect_leaves(target_a)
        if len(leaves) < 2:
            continue
        leaf = rng.choice(leaves)
        partial = replace_leaf_with_placeholder(
            target_a, leaf['ref_id'])
        alternative_phrase = rng.choice(
            [tokens for tokens in phrase_pool
             if tuple(tokens) != tuple(leaf['tokens'])])
        target_b = _deep_copy(target_a)
        leaf_b = find_leaf(target_b, leaf['ref_id'])
        leaf_b['tokens'] = list(alternative_phrase)
        c5_raw.append(dict(
            id_prefix='c5-ambiguous', partial=partial,
            candidates=[target_a, target_b],
            expected=dict(status='no_commitment')))
    for index in range(counts['c5_nomatch']):
        target = make_c5_target()
        leaf = rng.choice(collect_leaves(target))
        position = rng.randrange(len(leaf['tokens']))
        partial = replace_word(target, leaf['ref_id'], position, None)
        suspects = c5_incompatible_distractors(
            target, partial, count=2)
        if len(suspects) < 2:
            continue
        c5_raw.append(dict(
            id_prefix='c5-nomatch', partial=partial,
            candidates=suspects,
            expected=dict(status='no_commitment')))
    c5_public, c5_gold = _finalize(
        c5_raw, 'c5', rng,
        key_fields=('partial', 'candidates'))

    # C6 verify / selective component repair.
    c6_raw = []

    def make_known_target(bind_count=None):
        node, _ = make_structure(
            exclude_keys=taught_keys, bind_count=bind_count)
        return node

    for index in range(counts['c6_valid']):
        target = make_known_target()
        observed = target
        if index % 2 == 1:
            observed = _case_structure(
                target, pattern_cycle[index % 3])
        distractors = distractors_for(observed, target, count=3)
        if len(distractors) < 2:
            continue
        candidates = [target] + distractors
        rng.shuffle(candidates)
        c6_raw.append(dict(
            id_prefix='c6-valid', observed=_deep_copy(observed),
            candidates=candidates,
            expected=dict(status='ok', verification='valid',
                          structure=oracle_resolved(target),
                          repaired_component=None)))
    typo_made = 0
    attempts = 0
    while typo_made < counts['c6_typo'] and attempts < 600:
        attempts += 1
        target = make_known_target()
        leaves = collect_leaves(target)
        leaf = rng.choice(leaves)
        position = rng.randrange(len(leaf['tokens']))
        corrupted = unique_typo_word(leaf['tokens'][position])
        if corrupted is None:
            continue
        observed = replace_word(
            target, leaf['ref_id'], position, corrupted)
        distractors = distractors_for(target, target, count=3)
        if len(distractors) < 2:
            continue
        candidates = [target] + distractors
        rng.shuffle(candidates)
        c6_raw.append(dict(
            id_prefix='c6-typo', observed=observed,
            candidates=candidates,
            expected=dict(status='ok', verification='valid',
                          structure=oracle_resolved(target),
                          repaired_component=None)))
        typo_made += 1
    leaf_made = 0
    attempts = 0
    while leaf_made < counts['c6_leaf_repair'] and attempts < 600:
        attempts += 1
        target = make_known_target(bind_count=0)
        leaf = rng.choice(collect_leaves(target))
        position = rng.randrange(len(leaf['tokens']))
        original_word = leaf['tokens'][position]
        replacement_word = random_word_other_than(original_word)
        observed = replace_word(
            target, leaf['ref_id'], position, replacement_word)
        if _canonical(oracle_resolved(observed)) \
                == _canonical(oracle_resolved(target)):
            continue
        distractors = distractors_for(
            observed, target, count=3, min_observed_distance=2)
        if len(distractors) < 2:
            continue
        candidates = [target] + distractors
        rng.shuffle(candidates)
        c6_raw.append(dict(
            id_prefix='c6-leaf-repair', observed=observed,
            candidates=candidates,
            expected=dict(status='ok', verification='repaired',
                          structure=oracle_resolved(target),
                          repaired_component=str(leaf['ref_id']))))
        leaf_made += 1
    bind_made = 0
    attempts = 0
    while bind_made < counts['c6_bind_repair'] and attempts < 600:
        attempts += 1
        target = make_known_target(bind_count=1)
        binds = find_binds(target)
        if not binds:
            continue
        bind_node = binds[0]
        leaves = leaf_tokens_map(target)
        current_ref = str(bind_node['ref_id'])
        current_index = int(bind_node['word_index']) - 1
        current_concept = concept_of[leaves[current_ref][current_index]]
        alternate = None
        for ref_id, tokens in leaves.items():
            for word_index, token in enumerate(tokens):
                if concept_of[token] != current_concept:
                    alternate = (ref_id, word_index + 1)
                    break
            if alternate is not None:
                break
        if alternate is None:
            continue
        observed = change_bind(
            target, bind_node, alternate[0], alternate[1])
        if _canonical(oracle_resolved(observed)) \
                == _canonical(oracle_resolved(target)):
            continue
        distractors = distractors_for(
            observed, target, count=3, min_observed_distance=2)
        if len(distractors) < 2:
            continue
        candidates = [target] + distractors
        rng.shuffle(candidates)
        c6_raw.append(dict(
            id_prefix='c6-bind-repair', observed=observed,
            candidates=candidates,
            expected=dict(status='ok', verification='repaired',
                          structure=oracle_resolved(target),
                          repaired_component=str(
                              bind_node['bind_id']))))
        bind_made += 1
    for index in range(counts['c6_ambiguous']):
        target = make_known_target(bind_count=0)
        leaf = rng.choice(collect_leaves(target))
        position = rng.randrange(len(leaf['tokens']))
        original = leaf['tokens'][position]
        options = [word for word in vocab
                   if concept_of[word] != concept_of[original]]
        first, second, third = rng.sample(options, 3)
        observed = replace_word(
            target, leaf['ref_id'], position, first)
        cand_a = replace_word(
            target, leaf['ref_id'], position, second)
        cand_b = replace_word(
            target, leaf['ref_id'], position, third)
        c6_raw.append(dict(
            id_prefix='c6-ambiguous', observed=observed,
            candidates=[cand_a, cand_b],
            expected=dict(status='no_commitment')))
    for index in range(counts['c6_uncorrectable']):
        observed = make_known_target(bind_count=0)
        distractors = distractors_for(
            observed, observed, count=2, min_observed_distance=2)
        if len(distractors) < 2:
            continue
        c6_raw.append(dict(
            id_prefix='c6-uncorrectable', observed=observed,
            candidates=distractors,
            expected=dict(status='no_commitment')))
    for index in range(counts['c6_unknown']):
        target = make_known_target(bind_count=0)
        leaf = rng.choice(collect_leaves(target))
        position = rng.randrange(len(leaf['tokens']))
        unknown = random_unknown_word()
        observed = replace_word(
            target, leaf['ref_id'], position, unknown)
        c6_raw.append(dict(
            id_prefix='c6-unknown', observed=observed,
            candidates=[target],
            expected=dict(status='no_commitment')))
    c6_public, c6_gold = _finalize(
        c6_raw, 'c6', rng,
        key_fields=('observed', 'candidates'))

    public = dict(
        C1_recall=c1_recall_public,
        C1_unseen=c1_unseen_public,
        C2_composition=c2_comp_public,
        C2_variants=c2_var_public,
        C3_order_hierarchy=c3_public,
        C4_binding=c4_public,
        C5_reconstruct=c5_public,
        C6_verify_repair=c6_public)
    gold = dict(
        C1_recall=c1_recall_gold,
        C1_unseen=c1_unseen_gold,
        C2_composition=c2_comp_gold,
        C2_variants=c2_var_gold,
        C3_order_hierarchy=c3_gold,
        C4_binding=c4_gold,
        C5_reconstruct=c5_gold,
        C6_verify_repair=c6_gold)
    teaching = dict(main=teaching_main)
    metadata = dict(
        seed=seed,
        vocabulary_words=len(vocab),
        known_phrases=len(phrase_pool),
        taught_structures=len(taught_structures),
        C1_recall=len(c1_recall_public),
        C1_unseen=len(c1_unseen_public),
        C2_composition=len(c2_comp_public),
        C2_variants=len(c2_var_public),
        C3_order_hierarchy=len(c3_public),
        C4_binding=len(c4_public),
        C5_reconstruct=len(c5_public),
        C5_unique=sum(1 for value in c5_gold.values()
                      if value.get('status') == 'ok'),
        C6_verify_repair=len(c6_public),
        C6_valid=sum(1 for key in c6_gold if key.startswith('c6-valid')),
        C6_typo=sum(1 for key in c6_gold if key.startswith('c6-typo')),
        C6_leaf_repair=sum(1 for key in c6_gold
                           if key.startswith('c6-leaf-repair')),
        C6_bind_repair=sum(1 for key in c6_gold
                           if key.startswith('c6-bind-repair')),
        C6_ambiguous=sum(1 for key in c6_gold
                         if key.startswith('c6-ambiguous')),
        C6_uncorrectable=sum(1 for key in c6_gold
                             if key.startswith('c6-uncorrectable')),
        C6_unknown=sum(1 for key in c6_gold
                       if key.startswith('c6-unknown')),
        structure_meaning='resolved ordered hierarchy of phrase concepts '
                          'with cross-phrase binds',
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
    c1_recall = _accuracy(predictions.get('C1_recall', {}),
                          gold['C1_recall'])
    c1_unseen = _accuracy(predictions.get('C1_unseen', {}),
                          gold['C1_unseen'])
    c1_fa = _false_accept_rate(
        predictions.get('C1_unseen', {}), gold['C1_unseen'])
    c2_comp = _accuracy(predictions.get('C2_composition', {}),
                        gold['C2_composition'])
    c2_var = _accuracy(predictions.get('C2_variants', {}),
                       gold['C2_variants'])
    c2_fa = _false_accept_rate(
        predictions.get('C2_composition', {}), gold['C2_composition'])
    c3 = _accuracy(predictions.get('C3_order_hierarchy', {}),
                   gold['C3_order_hierarchy'])
    c3_fa = _false_accept_rate(
        predictions.get('C3_order_hierarchy', {}),
        gold['C3_order_hierarchy'])
    c4 = _accuracy(predictions.get('C4_binding', {}),
                   gold['C4_binding'])
    c4_fa = _false_accept_rate(
        predictions.get('C4_binding', {}), gold['C4_binding'])
    c5_pred = predictions.get('C5_reconstruct', {})
    c5_gold = gold['C5_reconstruct']
    c5_unique_gold = {key: value for key, value in c5_gold.items()
                      if value.get('status') == 'ok'}
    c5_negative_gold = {key: value for key, value in c5_gold.items()
                        if value.get('status') == 'no_commitment'}
    c5_unique = _accuracy(c5_pred, c5_unique_gold)
    c5_abstain = _accuracy(c5_pred, c5_negative_gold)
    c5_fa = _false_accept_rate(c5_pred, c5_gold)
    c6_pred = predictions.get('C6_verify_repair', {})
    c6_gold = gold['C6_verify_repair']
    c6_valid = _accuracy(c6_pred, _subset(c6_gold, 'c6-valid'))
    c6_typo = _accuracy(c6_pred, _subset(c6_gold, 'c6-typo'))
    c6_leaf = _accuracy(c6_pred, _subset(c6_gold, 'c6-leaf-repair'))
    c6_bind = _accuracy(c6_pred, _subset(c6_gold, 'c6-bind-repair'))
    c6_negative_gold = {key: value for key, value in c6_gold.items()
                        if value.get('status') == 'no_commitment'}
    c6_abstain = _accuracy(c6_pred, c6_negative_gold)
    c6_fa = _false_accept_rate(c6_pred, c6_gold)
    return dict(
        C1=dict(recall_exact=c1_recall,
                unseen_abstention=c1_unseen,
                false_accept_rate=c1_fa),
        C2=dict(composition_exact=c2_comp,
                variants_exact=c2_var,
                false_accept_rate=c2_fa),
        C3=dict(order_hierarchy_accuracy=c3,
                false_accept_rate=c3_fa),
        C4=dict(binding_exact=c4,
                false_accept_rate=c4_fa),
        C5=dict(unique_reconstruction=c5_unique,
                abstention_on_ambiguity=c5_abstain,
                false_accept_rate=c5_fa),
        C6=dict(valid_exact=c6_valid,
                typo_repair_exact=c6_typo,
                leaf_repair_exact=c6_leaf,
                bind_repair_exact=c6_bind,
                abstention_on_insufficient=c6_abstain,
                false_accept_rate=c6_fa),
        approved_floors=STAGE_C_FLOORS,
        max_false_accept=MAX_FALSE_ACCEPT)


def selfcheck():
    word_items = [
        dict(form=f'w{chr(97 + index // 26)}{chr(97 + index % 26)}x',
             concept=index)
        for index in range(30)]
    words = [item['form'] for item in word_items]
    phrase_items = []
    phrase_seed = random.Random(7)
    seen = set()
    while len(phrase_items) < 24:
        length = 2 if len(phrase_items) % 2 == 0 else 3
        tokens = tuple(phrase_seed.sample(words, length))
        if tokens in seen:
            continue
        seen.add(tokens)
        phrase_items.append(dict(tokens=list(tokens)))
    suite = build_suite(word_items, phrase_items, seed=123, compact=True)
    public_text = str(suite['public'])
    checks = dict(
        no_gold_in_public=bool(
            'expected' not in public_text and 'gold' not in public_text),
        no_concept_in_public=bool(
            'structure_concept' not in public_text
            and 'concept' not in public_text),
        has_c1=bool(suite['public']['C1_recall']
                    and suite['public']['C1_unseen']),
        has_c2=bool(suite['public']['C2_composition']
                    and suite['public']['C2_variants']),
        has_c3=bool(suite['public']['C3_order_hierarchy']),
        has_c4=bool(suite['public']['C4_binding']),
        has_c5=bool(suite['public']['C5_reconstruct']),
        has_c6=bool(suite['public']['C6_verify_repair']),
        teaching_has_concepts=bool(
            all('structure_concept' in item
                for item in suite['teaching']['main'])),
        gold_blocks=bool(set(suite['gold']) == {
            'C1_recall', 'C1_unseen', 'C2_composition', 'C2_variants',
            'C3_order_hierarchy', 'C4_binding', 'C5_reconstruct',
            'C6_verify_repair'}),
    )
    return dict(checks=checks, all_ok=all(checks.values()))
