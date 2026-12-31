"""NEXUS-167R9 independent Stage-S bounded semantic-layer exams.

Controlled transparent semantic curriculum over 24 selected learned word
concepts from NEXUS-167R6: each grounded concept is assigned an opaque typed
semantic atom via a public teaching stream (entity/object/quantity/action
types). Semantic composition maps frozen R8 structure trees (phrase leaves,
ordered groups, cross-phrase binds) to typed semantic trees.

Blocks (public inputs separated from sealed gold):
- S0_structure_control: frozen R8 structural composition control (both arms);
- S1_recall / S1_unseen: word-form -> concept -> learned semantic atom/type
  recall + ungrounded/unknown abstention;
- S2_composition / S2_bindings / S2_variants: semantic composition over new
  structures, cross-phrase binds and case variants;
- S3_verify_claims: semantic claim verification true/false/unresolved;
- S4_reconstruct / S4_repair: semantically constrained unique reconstruction
  and selective repair vs ambiguous/no-match abstention (structurally
  ambiguous by construction: semantic requirement disambiguates).
No raw third-party question text; no grammar discovery claim; no semantic
authority veto; gold stays sealed.
"""

import json
import random


LETTERS = 'abcdefghijklmnopqrstuvwxyz'
ALPHABET_INDEX = {letter: index for index, letter in enumerate(LETTERS)}

STAGE_S_FLOORS = dict(
    S0_structure_control_with=0.95,
    S1_recall_with=0.95,
    S1_unseen_abstention=0.95,
    S2_composition_with=0.95,
    S2_bindings_with=0.90,
    S2_variants_with=0.90,
    S3_true_with=0.90,
    S3_false_rejection_with=0.90,
    S3_unresolved_abstention=0.90,
    S4_reconstruct_unique_with=0.90,
    S4_reconstruct_abstention=0.90,
    S4_repair_unique_with=0.90,
    S4_repair_abstention=0.90,
    S1_gain_vs_structure_only=0.50,
    S2_gain_vs_structure_only=0.50,
    S3_gain_vs_structure_only=0.50,
    S4_gain_vs_structure_only=0.50,
)
MAX_FALSE_ACCEPT = 0.05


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


def build_suite(word_items, seed=167900, compact=False):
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
    if len(vocab) < 30:
        raise ValueError('Stage-S suite requires at least 30 learned words')
    vocab_by_length = {}
    for word in vocab:
        vocab_by_length.setdefault(len(word), []).append(word)

    atom_specs = []
    for index in range(8):
        atom_specs.append((f'ent{index}', 'entity'))
    for index in range(8):
        atom_specs.append((f'obj{index}', 'object'))
    for index in range(4):
        atom_specs.append((f'qty{index}', 'quantity'))
    for index in range(4):
        atom_specs.append((f'act{index}', 'action'))
    concepts_sorted = sorted(concept_of.values())
    grounded_concepts = concepts_sorted[:24]
    lexicon_oracle = {
        concept: dict(atom=atom, type=atom_type)
        for concept, (atom, atom_type) in zip(grounded_concepts,
                                              atom_specs)}
    ungrounded_concepts = concepts_sorted[24:34]
    grounded_words = [form_of[c] for c in grounded_concepts]
    ungrounded_words = [form_of[c] for c in ungrounded_concepts]
    atoms_of_type = {}
    for concept in grounded_concepts:
        entry = lexicon_oracle[concept]
        atoms_of_type.setdefault(entry['type'], []).append(
            form_of[concept])
    types_cycle = ('entity', 'object', 'quantity', 'action')

    if compact:
        counts = dict(s0=10, s1_unseen=8, s2_comp=15, s2_bind=15,
                      s2_var=10, s3_true=6, s3_false=6, s3_unresolved=4,
                      s4_rec_unique=5, s4_rec_amb=4, s4_rec_nomatch=3,
                      s4_rep_unique=5, s4_rep_amb=4, s4_rep_nomatch=3)
    else:
        counts = dict(s0=60, s1_unseen=20, s2_comp=60, s2_bind=60,
                      s2_var=50, s3_true=30, s3_false=30, s3_unresolved=20,
                      s4_rec_unique=25, s4_rec_amb=20, s4_rec_nomatch=15,
                      s4_rep_unique=20, s4_rep_amb=15, s4_rep_nomatch=10)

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
                token = leaves[ref][index - 1]
                return ['bind', concept_of_token(token)]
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
                token = leaves[ref][index - 1]
                return ['bind', semantic_pair(token)]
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

    def make_structure(exclude_keys=None, bind_count=None,
                       leaf_count=None):
        exclude_keys = exclude_keys or set()
        for _ in range(1000):
            n_leaves = leaf_count or (2 if rng.random() < 0.45 else 3)
            n_leaves = min(n_leaves, len(grounded_words))
            leaves = [
                {'kind': 'phrase', 'ref_id': f'p{index}',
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
                    'kind': 'bind', 'bind_id': f'b{bind_index}',
                    'ref_id': target_leaf['ref_id'],
                    'word_index': word_index})
            key = _canonical(node)
            if key in exclude_keys:
                continue
            return node, key
        raise RuntimeError('unable to sample structure')

    def replace_word(node, ref_id, position, new_word):
        cloned = _deep_copy(node)
        leaf = find_leaf(cloned, ref_id)
        leaf['tokens'][position] = new_word
        return cloned

    def random_word_from_type(atom_type, exclude=None):
        candidates = [word for word in atoms_of_type.get(atom_type, [])
                      if exclude is None
                      or concept_of_token(word)
                      != concept_of_token(exclude)]
        return rng.choice(candidates)

    # Semantic teaching stream (identical for both arms).
    teaching_order = list(grounded_concepts)
    rng.shuffle(teaching_order)
    teaching_main = [
        dict(step=step, concept=int(concept),
             atom=lexicon_oracle[concept]['atom'],
             type=lexicon_oracle[concept]['type'],
             evidence=f'sem-obs-{step:03d}')
        for step, concept in enumerate(teaching_order)]

    # S0 structural control (frozen R8 semantics).
    s0_raw = []
    for index in range(counts['s0']):
        node, _ = make_structure()
        s0_raw.append(dict(
            structure=node,
            expected=dict(status='ok',
                          structure=oracle_r8_resolved(node))))
    s0_public, s0_gold = _finalize(s0_raw, 's0-struct', rng)

    # S1 lexicon recall + unseen.
    s1_recall_raw = []
    for concept in grounded_concepts:
        entry = lexicon_oracle[concept]
        s1_recall_raw.append(dict(
            word=form_of[concept],
            expected=dict(status='ok', atom=entry['atom'],
                          type=entry['type'])))
    s1_recall_public, s1_recall_gold = _finalize(
        s1_recall_raw, 's1-recall', rng, key_fields=('word',))
    s1_unseen_raw = []
    unseen_known_count = max(1, len(ungrounded_words))
    for word in ungrounded_words:
        s1_unseen_raw.append(dict(
            word=word, expected=dict(status='no_commitment')))
    synthetic_needed = max(0, counts['s1_unseen'] - len(ungrounded_words))
    made = 0
    while made < synthetic_needed:
        if made < max(1, synthetic_needed // 2):
            word = random_unknown_word()
        else:
            word = ['@unk', '1234', 'no-word', 'éé'][made % 4]
        s1_unseen_raw.append(dict(
            word=word, expected=dict(status='no_commitment')))
        made += 1
    s1_unseen_public, s1_unseen_gold = _finalize(
        s1_unseen_raw, 's1-unseen', rng, key_fields=('word',))

    # S2 semantic composition (no binds / binds / case variants).
    s2_comp_raw = []
    for index in range(counts['s2_comp']):
        node, _ = make_structure(bind_count=0)
        s2_comp_raw.append(dict(
            structure=node,
            expected=dict(status='ok',
                          semantic=oracle_semantic(node))))
    s2_comp_public, s2_comp_gold = _finalize(
        s2_comp_raw, 's2-comp', rng)
    s2_bind_raw = []
    for index in range(counts['s2_bind']):
        node, _ = make_structure(bind_count=1 + (index % 2))
        s2_bind_raw.append(dict(
            structure=node,
            expected=dict(status='ok',
                          semantic=oracle_semantic(node))))
    s2_bind_public, s2_bind_gold = _finalize(
        s2_bind_raw, 's2-bind', rng)
    s2_var_raw = []
    pattern_cycle = ('upper', 'capitalize', 'alternating')
    for index in range(counts['s2_var']):
        node, _ = make_structure()
        variant = _case_structure(node, pattern_cycle[index % 3])
        if _canonical(variant) == _canonical(node):
            variant = _case_structure(node, 'upper')
        s2_var_raw.append(dict(
            structure=variant,
            expected=dict(status='ok',
                          semantic=oracle_semantic(node))))
    s2_var_public, s2_var_gold = _finalize(
        s2_var_raw, 's2-var', rng)

    # S3 semantic claim verification.
    s3_raw = []

    def make_claim_for(structure, veracity):
        leaves_sem, binds_sem = oracle_semantic_maps(structure)
        use_bound = bool(binds_sem) and (rng.random() < 0.5)
        if use_bound:
            bind_id = rng.choice(sorted(binds_sem))
            pair = binds_sem[bind_id]
            if veracity == 'true':
                return dict(kind='bound', bind_id=bind_id,
                            atom=pair[0], type=pair[1])
            if rng.random() < 0.5:
                wrong_atoms = [
                    lexicon_oracle[concept]['atom']
                    for concept in grounded_concepts
                    if lexicon_oracle[concept]['atom'] != pair[0]]
                return dict(kind='bound', bind_id=bind_id,
                            atom=rng.choice(wrong_atoms), type=pair[1])
            wrong_types = [t for t in types_cycle if t != pair[1]]
            return dict(kind='bound', bind_id=bind_id,
                        atom=pair[0], type=rng.choice(wrong_types))
        leaf_ref = rng.choice(sorted(leaves_sem))
        pairs = leaves_sem[leaf_ref]
        word_index = rng.randint(1, len(pairs))
        pair = pairs[word_index - 1]
        if veracity == 'true':
            return dict(kind='word_type', leaf_ref=leaf_ref,
                        word_index=word_index,
                        atom=pair[0], type=pair[1])
        if rng.random() < 0.5:
            wrong_atoms = [
                lexicon_oracle[concept]['atom']
                for concept in grounded_concepts
                if lexicon_oracle[concept]['atom'] != pair[0]]
            return dict(kind='word_type', leaf_ref=leaf_ref,
                        word_index=word_index,
                        atom=rng.choice(wrong_atoms), type=pair[1])
        wrong_types = [t for t in types_cycle if t != pair[1]]
        return dict(kind='word_type', leaf_ref=leaf_ref,
                    word_index=word_index,
                    atom=pair[0], type=rng.choice(wrong_types))

    for index in range(counts['s3_true']):
        node, _ = make_structure()
        claim = make_claim_for(node, 'true')
        s3_raw.append(dict(
            id_prefix='s3-true', structure=node, claim=claim,
            expected=dict(status='ok', verified=True)))
    for index in range(counts['s3_false']):
        node, _ = make_structure()
        claim = make_claim_for(node, 'false')
        s3_raw.append(dict(
            id_prefix='s3-false', structure=node, claim=claim,
            expected=dict(status='ok', verified=False)))
    for index in range(counts['s3_unresolved']):
        node, _ = make_structure(bind_count=0)
        leaf = rng.choice(collect_leaves(node))
        position = rng.randrange(len(leaf['tokens']))
        if index % 2 == 0 and ungrounded_words:
            replacement = rng.choice(ungrounded_words)
        else:
            replacement = random_unknown_word()
        unresolved = replace_word(
            node, leaf['ref_id'], position, replacement)
        claim = dict(kind='word_type', leaf_ref=leaf['ref_id'],
                     word_index=position + 1,
                     atom='ent0', type='entity')
        s3_raw.append(dict(
            id_prefix='s3-unresolved', structure=unresolved,
            claim=claim, expected=dict(status='no_commitment')))
    s3_public, s3_gold = _finalize(
        s3_raw, 's3-claim', rng, key_fields=('structure', 'claim'))

    # S4 semantically constrained reconstruction / selective repair.
    def make_s4_base():
        node, _ = make_structure(bind_count=0)
        return node

    s4_rec_raw = []
    for index in range(counts['s4_rec_unique']):
        base = make_s4_base()
        leaf = rng.choice(collect_leaves(base))
        position = rng.randrange(len(leaf['tokens']))
        target_word = leaf['tokens'][position]
        target_pair = semantic_pair(target_word)
        partial = replace_word(base, leaf['ref_id'], position, None)
        candidates = [base]
        for _ in range(2):
            other_word = rng.choice([
                word for word in grounded_words
                if concept_of_token(word) != concept_of_token(target_word)])
            candidates.append(replace_word(
                base, leaf['ref_id'], position, other_word))
        rng.shuffle(candidates)
        requirement = dict(kind='word_type', leaf_ref=leaf['ref_id'],
                           word_index=position + 1,
                           atom=target_pair[0], type=target_pair[1])
        s4_rec_raw.append(dict(
            id_prefix='s4-reconstruct-unique', partial=partial,
            candidates=candidates, requirement=requirement,
            expected=dict(status='ok',
                          semantic=oracle_semantic(base))))
    for index in range(counts['s4_rec_amb']):
        base = make_s4_base()
        leaf = rng.choice(collect_leaves(base))
        position = rng.randrange(len(leaf['tokens']))
        shared_type = rng.choice(types_cycle)
        same_type_words = atoms_of_type.get(shared_type, grounded_words)
        if len(same_type_words) < 2:
            same_type_words = grounded_words
        word_a, word_b = rng.sample(same_type_words, 2)
        partial = replace_word(base, leaf['ref_id'], position, None)
        cand_a = replace_word(base, leaf['ref_id'], position, word_a)
        cand_b = replace_word(base, leaf['ref_id'], position, word_b)
        requirement = dict(kind='word_type', leaf_ref=leaf['ref_id'],
                           word_index=position + 1, type=shared_type)
        s4_rec_raw.append(dict(
            id_prefix='s4-reconstruct-ambiguous', partial=partial,
            candidates=[cand_a, cand_b], requirement=requirement,
            expected=dict(status='no_commitment')))
    for index in range(counts['s4_rec_nomatch']):
        base = make_s4_base()
        leaf = rng.choice(collect_leaves(base))
        position = rng.randrange(len(leaf['tokens']))
        partial = replace_word(base, leaf['ref_id'], position, None)
        cand_type = rng.choice(('entity', 'object'))
        cand_words = rng.sample(atoms_of_type[cand_type], 2)
        cand_a = replace_word(
            base, leaf['ref_id'], position, cand_words[0])
        cand_b = replace_word(
            base, leaf['ref_id'], position, cand_words[1])
        requirement = dict(kind='word_type', leaf_ref=leaf['ref_id'],
                           word_index=position + 1, type='action')
        s4_rec_raw.append(dict(
            id_prefix='s4-reconstruct-nomatch', partial=partial,
            candidates=[cand_a, cand_b], requirement=requirement,
            expected=dict(status='no_commitment')))
    s4_rec_public, s4_rec_gold = _finalize(
        s4_rec_raw, 's4-rec', rng,
        key_fields=('partial', 'candidates', 'requirement'))

    s4_rep_raw = []
    for index in range(counts['s4_rep_unique']):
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
        s4_rep_raw.append(dict(
            id_prefix='s4-repair-unique', observed=observed,
            candidates=candidates, requirement=requirement,
            expected=dict(status='ok', verification='repaired',
                          semantic=oracle_semantic(cand_target))))
    for index in range(counts['s4_rep_amb']):
        base = make_s4_base()
        leaf = rng.choice(collect_leaves(base))
        position = rng.randrange(len(leaf['tokens']))
        observed_word = leaf['tokens'][position]
        shared_type = rng.choice(types_cycle)
        options = [
            word for word in atoms_of_type.get(shared_type, grounded_words)
            if concept_of_token(word) != concept_of_token(observed_word)]
        if len(options) < 2:
            options = [
                word for word in grounded_words
                if concept_of_token(word) != concept_of_token(observed_word)]
        word_a, word_b = rng.sample(options, 2)
        observed = replace_word(
            base, leaf['ref_id'], position, observed_word)
        cand_a = replace_word(base, leaf['ref_id'], position, word_a)
        cand_b = replace_word(base, leaf['ref_id'], position, word_b)
        requirement = dict(kind='word_type', leaf_ref=leaf['ref_id'],
                           word_index=position + 1, type=shared_type)
        s4_rep_raw.append(dict(
            id_prefix='s4-repair-ambiguous', observed=observed,
            candidates=[cand_a, cand_b], requirement=requirement,
            expected=dict(status='no_commitment')))
    for index in range(counts['s4_rep_nomatch']):
        base = make_s4_base()
        leaf = rng.choice(collect_leaves(base))
        position = rng.randrange(len(leaf['tokens']))
        observed_word = leaf['tokens'][position]
        observed = replace_word(
            base, leaf['ref_id'], position, observed_word)
        cand_words = rng.sample(atoms_of_type['entity'], 2)
        cand_a = replace_word(
            base, leaf['ref_id'], position, cand_words[0])
        cand_b = replace_word(
            base, leaf['ref_id'], position, cand_words[1])
        requirement = dict(kind='word_type', leaf_ref=leaf['ref_id'],
                           word_index=position + 1, type='action')
        s4_rep_raw.append(dict(
            id_prefix='s4-repair-nomatch', observed=observed,
            candidates=[cand_a, cand_b], requirement=requirement,
            expected=dict(status='no_commitment')))
    s4_rep_public, s4_rep_gold = _finalize(
        s4_rep_raw, 's4-rep', rng,
        key_fields=('observed', 'candidates', 'requirement'))

    public = dict(
        S0_structure_control=s0_public,
        S1_recall=s1_recall_public,
        S1_unseen=s1_unseen_public,
        S2_composition=s2_comp_public,
        S2_bindings=s2_bind_public,
        S2_variants=s2_var_public,
        S3_verify_claims=s3_public,
        S4_reconstruct=s4_rec_public,
        S4_repair=s4_rep_public)
    gold = dict(
        S0_structure_control=s0_gold,
        S1_recall=s1_recall_gold,
        S1_unseen=s1_unseen_gold,
        S2_composition=s2_comp_gold,
        S2_bindings=s2_bind_gold,
        S2_variants=s2_var_gold,
        S3_verify_claims=s3_gold,
        S4_reconstruct=s4_rec_gold,
        S4_repair=s4_rep_gold)
    teaching = dict(
        main=teaching_main,
        grounded_concepts=[int(c) for c in grounded_concepts],
        lexicon_oracle=[
            dict(concept=int(c), atom=lexicon_oracle[c]['atom'],
                 type=lexicon_oracle[c]['type'])
            for c in grounded_concepts])
    metadata = dict(
        seed=seed,
        vocabulary_words=len(vocab),
        grounded_concepts=len(grounded_concepts),
        semantic_types=sorted(atoms_of_type),
        ungrounded_concepts=len(ungrounded_concepts),
        S0_structure_control=len(s0_public),
        S1_recall=len(s1_recall_public),
        S1_unseen=len(s1_unseen_public),
        S2_composition=len(s2_comp_public),
        S2_bindings=len(s2_bind_public),
        S2_variants=len(s2_var_public),
        S3_verify_claims=len(s3_public),
        S3_true=sum(1 for key in s3_gold if key.startswith('s3-true')),
        S3_false=sum(1 for key in s3_gold if key.startswith('s3-false')),
        S3_unresolved=sum(1 for key in s3_gold
                          if key.startswith('s3-unresolved')),
        S4_reconstruct=len(s4_rec_public),
        S4_reconstruct_unique=sum(1 for key in s4_rec_gold
                                  if key.startswith(
                                      's4-reconstruct-unique')),
        S4_reconstruct_ambiguous=sum(1 for key in s4_rec_gold
                                     if key.startswith(
                                         's4-reconstruct-ambiguous')),
        S4_reconstruct_nomatch=sum(1 for key in s4_rec_gold
                                   if key.startswith(
                                       's4-reconstruct-nomatch')),
        S4_repair=len(s4_rep_public),
        S4_repair_unique=sum(1 for key in s4_rep_gold
                             if key.startswith('s4-repair-unique')),
        S4_repair_ambiguous=sum(1 for key in s4_rep_gold
                                if key.startswith('s4-repair-ambiguous')),
        S4_repair_nomatch=sum(1 for key in s4_rep_gold
                              if key.startswith('s4-repair-nomatch')),
        semantic_atoms='opaque typed atoms taught by public curriculum',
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
    s0 = _accuracy(predictions.get('S0_structure_control', {}),
                   gold['S0_structure_control'])
    s1_recall = _accuracy(predictions.get('S1_recall', {}),
                          gold['S1_recall'])
    s1_unseen = _accuracy(predictions.get('S1_unseen', {}),
                          gold['S1_unseen'])
    s1_fa = _false_accept_rate(
        predictions.get('S1_unseen', {}), gold['S1_unseen'])
    s2_comp = _accuracy(predictions.get('S2_composition', {}),
                        gold['S2_composition'])
    s2_bind = _accuracy(predictions.get('S2_bindings', {}),
                        gold['S2_bindings'])
    s2_var = _accuracy(predictions.get('S2_variants', {}),
                       gold['S2_variants'])
    s3_pred = predictions.get('S3_verify_claims', {})
    s3_gold = gold['S3_verify_claims']
    s3_true = _accuracy(s3_pred, _subset(s3_gold, 's3-true'))
    s3_false = _accuracy(s3_pred, _subset(s3_gold, 's3-false'))
    s3_unresolved = _accuracy(
        s3_pred, _subset(s3_gold, 's3-unresolved'))
    s3_fa = _false_accept_rate(s3_pred, s3_gold)
    s4_rec_pred = predictions.get('S4_reconstruct', {})
    s4_rec_gold = gold['S4_reconstruct']
    s4_rec_unique = _accuracy(
        s4_rec_pred, _subset(s4_rec_gold, 's4-reconstruct-unique'))
    s4_rec_neg = {key: value for key, value in s4_rec_gold.items()
                  if value.get('status') == 'no_commitment'}
    s4_rec_abs = _accuracy(s4_rec_pred, s4_rec_neg)
    s4_rec_fa = _false_accept_rate(s4_rec_pred, s4_rec_gold)
    s4_rep_pred = predictions.get('S4_repair', {})
    s4_rep_gold = gold['S4_repair']
    s4_rep_unique = _accuracy(
        s4_rep_pred, _subset(s4_rep_gold, 's4-repair-unique'))
    s4_rep_neg = {key: value for key, value in s4_rep_gold.items()
                  if value.get('status') == 'no_commitment'}
    s4_rep_abs = _accuracy(s4_rep_pred, s4_rep_neg)
    s4_rep_fa = _false_accept_rate(s4_rep_pred, s4_rep_gold)
    return dict(
        S0=dict(structure_control=s0),
        S1=dict(recall_exact=s1_recall,
                unseen_abstention=s1_unseen,
                false_accept_rate=s1_fa),
        S2=dict(composition_exact=s2_comp,
                bindings_exact=s2_bind,
                variants_exact=s2_var,
                false_accept_rate=0.0),
        S3=dict(true_accept_exact=s3_true,
                false_rejection_exact=s3_false,
                unresolved_abstention=s3_unresolved,
                false_accept_rate=s3_fa),
        S4=dict(reconstruct_unique=s4_rec_unique,
                reconstruct_abstention=s4_rec_abs,
                repair_unique=s4_rep_unique,
                repair_abstention=s4_rep_abs,
                false_accept_rate=0.0),
        S4_reconstruct_false_accept_rate=s4_rec_fa,
        S4_repair_false_accept_rate=s4_rep_fa,
        approved_floors=STAGE_S_FLOORS,
        max_false_accept=MAX_FALSE_ACCEPT)


def selfcheck():
    word_items = [
        dict(form=f'w{chr(97 + index // 26)}{chr(97 + index % 26)}x',
             concept=index)
        for index in range(40)]
    suite = build_suite(word_items, seed=123, compact=True)
    public_text = str(suite['public'])
    checks = dict(
        no_gold_in_public=bool(
            'expected' not in public_text and 'gold' not in public_text),
        no_concept_in_public=bool('concept' not in public_text),
        has_s0=bool(suite['public']['S0_structure_control']),
        has_s1=bool(suite['public']['S1_recall']
                    and suite['public']['S1_unseen']),
        has_s2=bool(suite['public']['S2_composition']
                    and suite['public']['S2_bindings']
                    and suite['public']['S2_variants']),
        has_s3=bool(suite['public']['S3_verify_claims']),
        has_s4=bool(suite['public']['S4_reconstruct']
                    and suite['public']['S4_repair']),
        teaching_has_semantics=bool(
            all(all(key in item for key in
                    ('concept', 'atom', 'type', 'evidence'))
                for item in suite['teaching']['main'])),
        gold_blocks=bool(set(suite['gold']) == {
            'S0_structure_control', 'S1_recall', 'S1_unseen',
            'S2_composition', 'S2_bindings', 'S2_variants',
            'S3_verify_claims', 'S4_reconstruct', 'S4_repair'}),
    )
    return dict(checks=checks, all_ok=all(checks.values()))
