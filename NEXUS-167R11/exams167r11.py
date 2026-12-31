"""NEXUS-167R11 Tier-1 semantic-vocabulary expansion suite (24 -> 100).

Variant 2: uses only the existing licensed ASDiv/MAWPS train word-type chain
(180 learned R6 word concepts) + a transparent public semantic curriculum
(no WordNet/Wiktionary/external dictionary/network). Legacy 24 R9 lexicon
mappings are preserved exactly; 76 new concepts from the same learned
vocabulary receive new opaque typed semantic atoms (entity/object/property/
quantity/action) via public teaching. Fresh exams use new ref-id prefixes
(t1p*/t1b*) and independent seed; gold stays sealed; no raw third-party
question text; no grammar discovery claim.
"""

import json
import random


LETTERS = 'abcdefghijklmnopqrstuvwxyz'
ALPHABET_INDEX = {letter: index for index, letter in enumerate(LETTERS)}

TIER1_FLOORS = dict(
    T1_structure_control=0.95,
    T1_recall=0.99,
    T1_unseen_abstention=0.95,
    T1_composition=0.95,
    T1_bindings=0.90,
    T1_claims_true=0.90,
    T1_claims_false=0.90,
    T1_reasoning_unique=0.90,
    T1_reasoning_abstention=0.90,
    gain_vs_baseline=0.50,
)
MAX_FALSE_ACCEPT = 0.05
LEGACY_CONCEPT_COUNT = 24
TIER1_CONCEPT_COUNT = 100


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
    counters = {}
    for raw in items:
        item_prefix = raw.get('id_prefix', prefix)
        index = counters.get(item_prefix, 0)
        counters[item_prefix] = index + 1
        item_id = f'{item_prefix}-{index:04d}'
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


def _new_atom_specs():
    specs = []
    for index in range(8, 20):
        specs.append((f'ent{index}', 'entity'))
    for index in range(8, 20):
        specs.append((f'obj{index}', 'object'))
    for index in range(20):
        specs.append((f'prop{index}', 'property'))
    for index in range(4, 16):
        specs.append((f'qty{index}', 'quantity'))
    for index in range(4, 24):
        specs.append((f'act{index}', 'action'))
    return specs


def build_suite(word_items, legacy_lexicon_entries, seed=168110,
                compact=False):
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
    if len(vocab) < 105:
        raise ValueError('R11 requires at least 105 learned word concepts')
    vocab_by_length = {}
    for word in vocab:
        vocab_by_length.setdefault(len(word), []).append(word)

    legacy_entries = {}
    legacy_evidence = {}
    for item in legacy_lexicon_entries:
        concept = int(item['concept'])
        if concept not in form_of:
            continue
        legacy_entries[concept] = dict(
            atom=str(item['atom']), type=str(item['type']))
        legacy_evidence[concept] = str(item.get('evidence') or '')
    if len(legacy_entries) != LEGACY_CONCEPT_COUNT:
        raise ValueError('R11 requires exactly 24 legacy R9 lexicon entries')
    lexicon_oracle = dict(legacy_entries)
    evidence_map = dict(legacy_evidence)
    legacy_concepts = sorted(legacy_entries)
    new_pool = [c for c in sorted(form_of) if c not in lexicon_oracle]
    new_specs = _new_atom_specs()
    if len(new_pool) < len(new_specs):
        raise ValueError('not enough ungrounded concepts for Tier-1')
    new_concepts = new_pool[:len(new_specs)]
    for index, (concept, (atom, atom_type)) in enumerate(
            zip(new_concepts, new_specs)):
        if any(atom == entry['atom']
               for entry in lexicon_oracle.values()):
            raise ValueError('new atom collides with legacy atom')
        lexicon_oracle[concept] = dict(atom=atom, type=atom_type)
        evidence_map[concept] = f'tier1-obs-{index:03d}'
    if len(lexicon_oracle) != TIER1_CONCEPT_COUNT:
        raise ValueError('Tier-1 grounded count must be 100')
    grounded_concepts = sorted(lexicon_oracle)
    grounded_words = [form_of[c] for c in grounded_concepts]
    ungrounded_pool = [c for c in sorted(form_of)
                       if c not in lexicon_oracle]
    ungrounded_words = [form_of[c] for c in ungrounded_pool]
    atoms_of_type = {}
    for concept in grounded_concepts:
        entry = lexicon_oracle[concept]
        atoms_of_type.setdefault(entry['type'], []).append(
            form_of[concept])
    types_cycle = sorted(atoms_of_type)

    if compact:
        counts = dict(recall=10, unseen_words=3, unseen_synth=2,
                      unseen_nonletter=2, comp=10, bind=8,
                      claims_true=4, claims_false=4, rec_unique=2,
                      rep_unique=1, ambiguous=2, nomatch=2, struct=4)
    else:
        counts = dict(recall=100, unseen_words=10, unseen_synth=5,
                      unseen_nonletter=5, comp=60, bind=40,
                      claims_true=25, claims_false=25, rec_unique=8,
                      rep_unique=4, ambiguous=9, nomatch=9, struct=20)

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
                {'kind': 'phrase', 'ref_id': f't1p{index}',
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
                    'kind': 'bind', 'bind_id': f't1b{bind_index}',
                    'ref_id': target_leaf['ref_id'],
                    'word_index': word_index})
            return node
        raise RuntimeError('unable to sample structure')

    def replace_word(node, ref_id, position, new_word):
        cloned = _deep_copy(node)
        leaf = find_leaf(cloned, ref_id)
        leaf['tokens'][position] = new_word
        return cloned

    def random_word_of_type(atom_type):
        return rng.choice(atoms_of_type[atom_type])

    # Academy teaching stream: legacy refresh + tier1 extension.
    new_order = list(new_concepts)
    rng.shuffle(new_order)
    teaching_main = []
    step = 0
    for concept in legacy_concepts:
        entry = lexicon_oracle[concept]
        teaching_main.append(dict(
            step=step, concept=int(concept), atom=entry['atom'],
            type=entry['type'], evidence=evidence_map[concept],
            stage='legacy_refresh'))
        step += 1
    for concept in new_order:
        entry = lexicon_oracle[concept]
        teaching_main.append(dict(
            step=step, concept=int(concept), atom=entry['atom'],
            type=entry['type'], evidence=evidence_map[concept],
            stage='tier1_extension'))
        step += 1
    lexicon_entries = [
        dict(concept=int(concept),
             atom=lexicon_oracle[concept]['atom'],
             type=lexicon_oracle[concept]['type'],
             evidence=evidence_map[concept])
        for concept in grounded_concepts]

    # T1 structure control.
    t1_struct_raw = []
    for index in range(counts['struct']):
        node = make_structure()
        t1_struct_raw.append(dict(
            structure=node,
            expected=dict(status='ok',
                          structure=oracle_r8_resolved(node))))
    t1_struct_public, t1_struct_gold = _finalize(
        t1_struct_raw, 't1-struct', rng, key_fields=('structure',))

    # T1 recall.
    recall_concepts = grounded_concepts
    if compact and counts['recall'] < len(recall_concepts):
        recall_concepts = rng.sample(grounded_concepts, counts['recall'])
    elif not compact and counts['recall'] < len(recall_concepts):
        recall_concepts = rng.sample(grounded_concepts, counts['recall'])
    t1_recall_raw = []
    for concept in recall_concepts:
        entry = lexicon_oracle[concept]
        t1_recall_raw.append(dict(
            word=form_of[concept],
            expected=dict(status='ok', atom=entry['atom'],
                          type=entry['type'])))
    t1_recall_public, t1_recall_gold = _finalize(
        t1_recall_raw, 't1-recall', rng, key_fields=('word',))

    # T1 unseen / ungrounded.
    t1_unseen_raw = []
    sampled_unseen = rng.sample(
        ungrounded_words, min(counts['unseen_words'],
                              len(ungrounded_words)))
    for word in sampled_unseen:
        t1_unseen_raw.append(dict(
            word=word, expected=dict(status='no_commitment')))
    for _ in range(counts['unseen_synth']):
        t1_unseen_raw.append(dict(
            word=random_unknown_word(),
            expected=dict(status='no_commitment')))
    nonletter = ['@t1', '123t1', 'no-word4', '!!', '#t1']
    for word in nonletter[:counts['unseen_nonletter']]:
        t1_unseen_raw.append(dict(
            word=word, expected=dict(status='no_commitment')))
    t1_unseen_public, t1_unseen_gold = _finalize(
        t1_unseen_raw, 't1-unseen', rng, key_fields=('word',))

    # T1 composition / bindings.
    t1_comp_raw = []
    for index in range(counts['comp']):
        node = make_structure(bind_count=0)
        t1_comp_raw.append(dict(
            structure=node,
            expected=dict(status='ok',
                          semantic=oracle_semantic(node))))
    t1_comp_public, t1_comp_gold = _finalize(
        t1_comp_raw, 't1-comp', rng, key_fields=('structure',))
    t1_bind_raw = []
    for index in range(counts['bind']):
        node = make_structure(bind_count=1 + (index % 2))
        t1_bind_raw.append(dict(
            structure=node,
            expected=dict(status='ok',
                          semantic=oracle_semantic(node))))
    t1_bind_public, t1_bind_gold = _finalize(
        t1_bind_raw, 't1-bind', rng, key_fields=('structure',))

    # T1 claims true/false.
    t1_claim_raw = []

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

    for index in range(counts['claims_true']):
        node = make_structure()
        t1_claim_raw.append(dict(
            id_prefix='t1-claim-true', structure=node,
            claim=make_claim(node, True),
            expected=dict(status='ok', verified=True)))
    for index in range(counts['claims_false']):
        node = make_structure()
        t1_claim_raw.append(dict(
            id_prefix='t1-claim-false', structure=node,
            claim=make_claim(node, False),
            expected=dict(status='ok', verified=False)))
    t1_claim_public, t1_claim_gold = _finalize(
        t1_claim_raw, 't1-claim', rng,
        key_fields=('structure', 'claim'))

    # T1 semantically constrained reasoning (reconstruct / repair).
    t1_reason_raw = []

    def make_base():
        return make_structure(bind_count=0)

    for index in range(counts['rec_unique']):
        base = make_base()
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
        t1_reason_raw.append(dict(
            id_prefix='t1-reason-rec-unique', kind='reconstruct',
            partial=partial, candidates=candidates,
            requirement=requirement,
            expected=dict(status='ok',
                          semantic=oracle_semantic(base))))
    for index in range(counts['rep_unique']):
        base = make_base()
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
        t1_reason_raw.append(dict(
            id_prefix='t1-reason-rep-unique', kind='repair',
            observed=observed, candidates=candidates,
            requirement=requirement,
            expected=dict(status='ok', verification='repaired',
                          semantic=oracle_semantic(cand_target))))
    for index in range(counts['ambiguous']):
        base = make_base()
        leaf = rng.choice(collect_leaves(base))
        position = rng.randrange(len(leaf['tokens']))
        if index % 2 == 0:
            shared_type = rng.choice(types_cycle)
            word_a, word_b = rng.sample(atoms_of_type[shared_type], 2)
            partial = replace_word(base, leaf['ref_id'], position, None)
            cand_a = replace_word(
                base, leaf['ref_id'], position, word_a)
            cand_b = replace_word(
                base, leaf['ref_id'], position, word_b)
            requirement = dict(kind='word_type', leaf_ref=leaf['ref_id'],
                               word_index=position + 1,
                               type=shared_type)
            t1_reason_raw.append(dict(
                id_prefix='t1-reason-ambiguous', kind='reconstruct',
                partial=partial, candidates=[cand_a, cand_b],
                requirement=requirement,
                expected=dict(status='no_commitment')))
        else:
            observed_word = leaf['tokens'][position]
            shared_type = rng.choice(types_cycle)
            options = [
                word for word in atoms_of_type[shared_type]
                if concept_of_token(word)
                != concept_of_token(observed_word)]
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
            t1_reason_raw.append(dict(
                id_prefix='t1-reason-ambiguous', kind='repair',
                observed=observed, candidates=[cand_a, cand_b],
                requirement=requirement,
                expected=dict(status='no_commitment')))
    for index in range(counts['nomatch']):
        base = make_base()
        leaf = rng.choice(collect_leaves(base))
        position = rng.randrange(len(leaf['tokens']))
        cand_a_word = random_word_of_type('entity')
        cand_b_word = random_word_of_type('entity')
        while concept_of_token(cand_b_word) == concept_of_token(cand_a_word):
            cand_b_word = random_word_of_type('entity')
        cand_a = replace_word(
            base, leaf['ref_id'], position, cand_a_word)
        cand_b = replace_word(
            base, leaf['ref_id'], position, cand_b_word)
        requirement = dict(kind='word_type', leaf_ref=leaf['ref_id'],
                           word_index=position + 1, type='action')
        if index % 2 == 0:
            partial = replace_word(base, leaf['ref_id'], position, None)
            t1_reason_raw.append(dict(
                id_prefix='t1-reason-nomatch', kind='reconstruct',
                partial=partial, candidates=[cand_a, cand_b],
                requirement=requirement,
                expected=dict(status='no_commitment')))
        else:
            observed_word = leaf['tokens'][position]
            observed = replace_word(
                base, leaf['ref_id'], position, observed_word)
            t1_reason_raw.append(dict(
                id_prefix='t1-reason-nomatch', kind='repair',
                observed=observed, candidates=[cand_a, cand_b],
                requirement=requirement,
                expected=dict(status='no_commitment')))
    t1_reason_public, t1_reason_gold = _finalize(
        t1_reason_raw, 't1-reason', rng)

    public = dict(
        T1_structure_control=t1_struct_public,
        T1_recall=t1_recall_public,
        T1_unseen=t1_unseen_public,
        T1_composition=t1_comp_public,
        T1_bindings=t1_bind_public,
        T1_claims=t1_claim_public,
        T1_reasoning=t1_reason_public)
    gold = dict(
        T1_structure_control=t1_struct_gold,
        T1_recall=t1_recall_gold,
        T1_unseen=t1_unseen_gold,
        T1_composition=t1_comp_gold,
        T1_bindings=t1_bind_gold,
        T1_claims=t1_claim_gold,
        T1_reasoning=t1_reason_gold)
    teaching = dict(main=teaching_main)
    metadata = dict(
        seed=seed,
        tier='R11_Tier1_100_concepts',
        vocabulary_words=len(vocab),
        grounded_concepts=len(grounded_concepts),
        legacy_concepts=len(legacy_concepts),
        new_concepts=len(new_concepts),
        ungrounded_words_remaining=len(ungrounded_pool),
        semantic_types=sorted(atoms_of_type),
        type_counts={atom_type: len(words)
                     for atom_type, words in sorted(atoms_of_type.items())},
        legacy_concepts_preserved=True,
        lexicon_entries=len(lexicon_entries),
        teaching_items=len(teaching_main),
        T1_structure_control=len(t1_struct_public),
        T1_recall=len(t1_recall_public),
        T1_unseen=len(t1_unseen_public),
        T1_composition=len(t1_comp_public),
        T1_bindings=len(t1_bind_public),
        T1_claims=len(t1_claim_public),
        T1_reasoning=len(t1_reason_public),
        diagnostic_items=sum(len(block) for block in public.values()),
        source_policy=('existing licensed ASDiv/MAWPS train word-type '
                       'chain + transparent public semantic curriculum; '
                       'no external dictionaries/network'),
        no_raw_question_text_stored=True)
    return dict(public=public, gold=gold, teaching=teaching,
                lexicon_entries=lexicon_entries,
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
    t_struct = _accuracy(predictions.get('T1_structure_control', {}),
                         gold['T1_structure_control'])
    t_recall = _accuracy(predictions.get('T1_recall', {}),
                         gold['T1_recall'])
    t_unseen = _accuracy(predictions.get('T1_unseen', {}),
                         gold['T1_unseen'])
    t_unseen_fa = _false_accept_rate(
        predictions.get('T1_unseen', {}), gold['T1_unseen'])
    t_comp = _accuracy(predictions.get('T1_composition', {}),
                       gold['T1_composition'])
    t_bind = _accuracy(predictions.get('T1_bindings', {}),
                       gold['T1_bindings'])
    claim_pred = predictions.get('T1_claims', {})
    claim_gold = gold['T1_claims']
    claim_true = _accuracy(
        claim_pred, _subset(claim_gold, 't1-claim-true'))
    claim_false = _accuracy(
        claim_pred, _subset(claim_gold, 't1-claim-false'))
    reason_pred = predictions.get('T1_reasoning', {})
    reason_gold = gold['T1_reasoning']
    rec_unique = _accuracy(
        reason_pred, _subset(reason_gold, 't1-reason-rec-unique'))
    rep_unique = _accuracy(
        reason_pred, _subset(reason_gold, 't1-reason-rep-unique'))
    reason_neg = {key: value for key, value in reason_gold.items()
                  if value.get('status') == 'no_commitment'}
    reason_abstain = _accuracy(reason_pred, reason_neg)
    reason_fa = _false_accept_rate(reason_pred, reason_gold)
    unique_combined = {}
    unique_combined.update(_subset(reason_gold,
                                   't1-reason-rec-unique'))
    unique_combined.update(_subset(reason_gold,
                                   't1-reason-rep-unique'))
    reason_unique = _accuracy(reason_pred, unique_combined)
    return dict(
        T1=dict(
            structure_control=t_struct,
            recall_exact=t_recall,
            unseen_abstention=t_unseen,
            composition_exact=t_comp,
            bindings_exact=t_bind,
            claims_true=claim_true,
            claims_false=claim_false,
            reasoning_rec_unique=rec_unique,
            reasoning_rep_unique=rep_unique,
            reasoning_unique=reason_unique,
            reasoning_abstention=reason_abstain,
            false_accept_rate=max(t_unseen_fa, reason_fa)),
        false_accept_rates=dict(unseen=t_unseen_fa,
                                reasoning=reason_fa),
        approved_floors=TIER1_FLOORS,
        max_false_accept=MAX_FALSE_ACCEPT)


def selfcheck():
    word_items = [
        dict(form=f'w{chr(97 + index // 26)}{chr(97 + index % 26)}x',
             concept=index)
        for index in range(120)]
    legacy_entries = []
    specs = ([('ent', 'entity')] * 8 + [('obj', 'object')] * 8
             + [('qty', 'quantity')] * 4 + [('act', 'action')] * 4)
    counters = {}
    for index, (prefix, atom_type) in enumerate(specs):
        number = counters.get(prefix, 0)
        counters[prefix] = number + 1
        legacy_entries.append(dict(
            concept=index, atom=f'{prefix}{number}',
            type=atom_type, evidence=f'legacy-obs-{index}'))
    suite = build_suite(word_items, legacy_entries, seed=123,
                        compact=True)
    public_text = str(suite['public'])
    legacy_preserved = bool(
        len(suite['lexicon_entries']) == 100
        and all(
            any(entry['concept'] == legacy['concept']
                and entry['atom'] == legacy['atom']
                and entry['type'] == legacy['type']
                for entry in suite['lexicon_entries'])
            for legacy in legacy_entries))
    checks = dict(
        no_gold_in_public=bool(
            'expected' not in public_text and 'gold' not in public_text),
        no_concept_in_public=bool('concept' not in public_text),
        lexicon_100=bool(len(suite['lexicon_entries']) == 100),
        teaching_100=bool(len(suite['teaching']['main']) == 100),
        legacy_preserved=legacy_preserved,
        has_struct=bool(suite['public']['T1_structure_control']),
        has_recall=bool(suite['public']['T1_recall']),
        has_unseen=bool(suite['public']['T1_unseen']),
        has_comp=bool(suite['public']['T1_composition']
                      and suite['public']['T1_bindings']),
        has_claims=bool(suite['public']['T1_claims']),
        has_reasoning=bool(suite['public']['T1_reasoning']),
        gold_blocks=bool(set(suite['gold']) == {
            'T1_structure_control', 'T1_recall', 'T1_unseen',
            'T1_composition', 'T1_bindings', 'T1_claims',
            'T1_reasoning'}),
    )
    return dict(checks=checks, all_ok=all(checks.values()))
