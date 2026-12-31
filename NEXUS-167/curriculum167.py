"""NEXUS-167 staged real-language curriculum helpers.

Real ASDiv/MAWPS train rows only (no dev/sealed labels for training). Builds:
- word-type inventory split for Stage L (letters/orthography);
- silver evidence-concept vectors from curriculum equations/evidence tokens
  for Stage W (words -> ConceptMemory concepts);
- simple-phrase vs composed-phrase row subsets for Stages P and C based only
  on the train split relation count.
No raw question text is returned/stored in artifacts.
"""

from hashlib import sha256

import quantities151 as q151
import tokenizer155a as tokenizer

ARITY = {'add': 2, 'sub': 2, 'mul': 2, 'div': 2, 'frac_of': 3}

CONCEPT_LABELS = (
    'op_add', 'op_sub', 'op_mul', 'op_div', 'op_frac_of',
    'root_add', 'root_sub', 'root_mul', 'root_div',
    'role_all_used', 'role_has_distractor',
    'qty_1', 'qty_2', 'qty_3plus',
    'rel_1', 'rel_2', 'rel_3plus',
    'goal_quantity', 'goal_computed',
)
CONCEPT_INDEX = {label: index for index, label in enumerate(CONCEPT_LABELS)}


def parse_evidence_tokens(tokens):
    tokens = list(tokens)
    if not tokens or tokens[0] != 'ROLES':
        raise ValueError('evidence tokens must start with ROLES')
    position = 1
    roles = []
    while position < len(tokens) and tokens[position] != 'SEP':
        roles.append(tokens[position])
        position += 1
    if position >= len(tokens):
        raise ValueError('missing SEP in evidence tokens')
    position += 1
    relations = []
    while position < len(tokens) and tokens[position] == 'REL':
        op = tokens[position + 1]
        if op not in ARITY:
            raise ValueError(f'unknown relation op: {op}')
        arity = ARITY[op]
        args = tokens[position + 2:position + 2 + arity]
        result = tokens[position + 2 + arity]
        relations.append(dict(op=op, args=args, result=result))
        position += 3 + arity
    if position + 1 >= len(tokens) or tokens[position] != 'GOAL':
        raise ValueError('missing GOAL in evidence tokens')
    goal = tokens[position + 1]
    return dict(roles=roles, relations=relations, goal=goal)


def concept_set(row):
    parsed = parse_evidence_tokens(row['evidence_tokens'])
    labels = set()
    for relation in parsed['relations']:
        labels.add('op_' + relation['op'])
    root = row.get('root_op')
    if not root:
        program = row.get('slot_program')
        root = program.get('op') if isinstance(program, dict) else None
    if not root and parsed['relations']:
        root = parsed['relations'][-1]['op']
    if root in ('add', 'sub', 'mul', 'div'):
        labels.add('root_' + root)
    roles = parsed['roles']
    if roles and all(role == 'USED' for role in roles):
        labels.add('role_all_used')
    if any(role == 'DISTRACTOR' for role in roles):
        labels.add('role_has_distractor')
    quantities = row.get('quantities_values')
    if quantities is None:
        quantities = q151.extract_quantities(row['question'])
    count_q = len(quantities)
    if count_q == 1:
        labels.add('qty_1')
    elif count_q == 2:
        labels.add('qty_2')
    elif count_q >= 3:
        labels.add('qty_3plus')
    count_rel = len(parsed['relations'])
    if count_rel == 1:
        labels.add('rel_1')
    elif count_rel == 2:
        labels.add('rel_2')
    elif count_rel >= 3:
        labels.add('rel_3plus')
    if str(parsed['goal']).startswith('q'):
        labels.add('goal_quantity')
    else:
        labels.add('goal_computed')
    return labels


def concept_vector(row):
    labels = concept_set(row)
    return [1.0 if label in labels else 0.0 for label in CONCEPT_LABELS]


def concept_metrics(gold_vectors, probabilities, threshold=0.5):
    if len(gold_vectors) != len(probabilities):
        raise ValueError('gold/probability length mismatch')
    total = len(gold_vectors)
    tp = fp = fn = 0
    exact = 0
    per_label = []
    for label_index, label in enumerate(CONCEPT_LABELS):
        label_tp = label_fp = label_fn = label_true = 0
        for gold, probs in zip(gold_vectors, probabilities):
            g = bool(gold[label_index] >= 0.5)
            p = bool(float(probs[label_index]) >= threshold)
            label_true += int(g)
            if g and p:
                label_tp += 1
            elif p and not g:
                label_fp += 1
            elif g and not p:
                label_fn += 1
        tp += label_tp
        fp += label_fp
        fn += label_fn
        precision = (label_tp / (label_tp + label_fp)
                     if label_tp + label_fp else None)
        recall = (label_tp / (label_tp + label_fn)
                  if label_tp + label_fn else None)
        f1 = (2 * precision * recall / (precision + recall)
              if precision is not None and recall is not None
              and precision + recall > 0 else None)
        per_label.append(dict(
            label=label, support=label_true, tp=label_tp,
            fp=label_fp, fn=label_fn, precision=precision,
            recall=recall, f1=f1))
    for gold, probs in zip(gold_vectors, probabilities):
        predicted = [index for index, value in enumerate(probs)
                     if float(value) >= threshold]
        actual = [index for index, value in enumerate(gold)
                  if float(value) >= 0.5]
        exact += int(predicted == actual)
    micro_precision = tp / (tp + fp) if tp + fp else None
    micro_recall = tp / (tp + fn) if tp + fn else None
    micro_f1 = (2 * micro_precision * micro_recall
                / (micro_precision + micro_recall)
                if micro_precision is not None and micro_recall is not None
                and micro_precision + micro_recall > 0 else None)
    macro_values = [item['f1'] for item in per_label
                    if item['support'] > 0 and item['f1'] is not None]
    macro_f1 = sum(macro_values) / len(macro_values) if macro_values else None
    return dict(
        total=total, exact_set=exact,
        exact_set_rate=(exact / total if total else None),
        micro_tp=tp, micro_fp=fp, micro_fn=fn,
        micro_precision=micro_precision, micro_recall=micro_recall,
        micro_f1=micro_f1, macro_f1=macro_f1,
        per_label=per_label)


def relation_count(row):
    tokens = list(row['evidence_tokens'])
    return tokens.count('REL')


def choose_simple_threshold(train_rows):
    counts = [relation_count(row) for row in train_rows]
    if not counts:
        raise ValueError('empty train rows')
    single = sum(1 for count in counts if count <= 1)
    if single >= max(100, int(0.15 * len(counts))):
        return 1
    double = sum(1 for count in counts if count <= 2)
    if double >= max(100, int(0.15 * len(counts))):
        return 2
    return max(1, sorted(counts)[len(counts) // 2])


def stage_subsets(train_rows, dev_rows, sealed_rows):
    threshold = choose_simple_threshold(train_rows)

    def split(rows):
        simple = [row for row in rows if relation_count(row) <= threshold]
        composed = [row for row in rows if relation_count(row) > threshold]
        return simple, composed

    train_simple, train_composed = split(train_rows)
    dev_simple, dev_composed = split(dev_rows)
    sealed_simple, sealed_composed = split(sealed_rows)
    return dict(
        threshold=threshold,
        train=dict(simple=train_simple, composed=train_composed),
        dev=dict(simple=dev_simple, composed=dev_composed),
        sealed=dict(simple=sealed_simple, composed=sealed_composed),
        counts=dict(
            train_simple=len(train_simple),
            train_composed=len(train_composed),
            dev_simple=len(dev_simple),
            dev_composed=len(dev_composed),
            sealed_simple=len(sealed_simple),
            sealed_composed=len(sealed_composed),
            train_relation_histogram={
                str(k): sum(1 for row in train_rows
                            if relation_count(row) == k)
                for k in sorted(set(relation_count(row)
                                    for row in train_rows))}))


def word_type_split(train_raw_rows, heldout_ratio=0.10):
    words = set()
    for row in train_raw_rows:
        for key in tokenizer.token_keys(row['question']):
            if key.startswith('w:'):
                word = key[2:]
                if word and word.isalpha():
                    words.add(word)
    train_words, heldout_words = [], []
    for word in sorted(words):
        digest = sha256(word.encode('utf-8')).hexdigest()
        bucket = int(digest[:8], 16) / float(1 << 32)
        if bucket < heldout_ratio:
            heldout_words.append(word)
        else:
            train_words.append(word)
    if not train_words or not heldout_words:
        raise RuntimeError('word-type split produced empty partition')
    return dict(train=train_words, heldout=heldout_words,
                total_word_types=len(words))


def token_concept_table(rows):
    return [concept_vector(row) for row in rows]


def selfcheck():
    row = dict(
        evidence_tokens=['ROLES', 'USED', 'USED', 'SEP', 'REL', 'add',
                         'q0', 'q1', 'v0', 'GOAL', 'v0', 'ANSWER'],
        root_op='add', quantities_values=[5, 3])
    labels = concept_set(row)
    vector = concept_vector(row)
    metrics = concept_metrics([vector], [[1.0] * len(CONCEPT_LABELS)])
    checks = dict(
        parse_roundtrip=bool(len(parse_evidence_tokens(
            row['evidence_tokens'])['relations']) == 1),
        concept_labels=bool(
            {'op_add', 'root_add', 'role_all_used', 'qty_2',
             'rel_1', 'goal_computed'} <= labels),
        vector_length=bool(len(vector) == len(CONCEPT_LABELS)),
        metrics_exact=bool(metrics['exact_set'] == 1
                           and metrics['micro_f1'] == 1.0),
        simple_threshold=bool(choose_simple_threshold([row]) == 1),
    )
    return dict(checks=checks, all_ok=all(checks.values()))
