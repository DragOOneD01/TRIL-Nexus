"""NEXUS-158A read-only distribution audit: our synthetic curriculum vs real
ASDiv/MAWPS teacher-language corpus vs observed SVAMP diagnostic.

Audits lexical coverage/OOV, lengths, quantity counts, operation/signature
coverage and distinctive real-language words. No training or inference; SVAMP
is analysis/regression only, never a training source.
"""

from collections import Counter
import re
import statistics

import quantities151 as q151

WORD_RE = re.compile(r'[a-z]+')


def words_of(text):
    return WORD_RE.findall(str(text).casefold())


def _basic_stats(values):
    values = sorted(float(v) for v in values)
    if not values:
        return dict(count=0, mean=None, median=None, p90=None, max=None)
    index = min(len(values) - 1, int(0.9 * (len(values) - 1)))
    return dict(
        count=len(values),
        mean=sum(values) / len(values),
        median=statistics.median(values),
        p90=values[index], max=values[-1])


def _corpus_stats(questions):
    docs = [words_of(question) for question in questions]
    token_counts = Counter()
    doc_freq = Counter()
    for doc in docs:
        token_counts.update(doc)
        doc_freq.update(set(doc))
    lengths = [len(doc) for doc in docs]
    quantities = [len(q151.extract_quantities(question))
                  for question in questions]
    return (dict(
        questions=len(questions),
        unique_questions=len(set(questions)),
        unique_word_types=len(token_counts),
        total_word_tokens=sum(token_counts.values()),
        mean_word_length=_basic_stats(lengths)['mean'],
        median_word_length=_basic_stats(lengths)['median'],
        p90_word_length=_basic_stats(lengths)['p90'],
        max_word_length=_basic_stats(lengths)['max'],
        quantity_count_distribution=dict(Counter(quantities)),
        mean_quantities=(sum(quantities) / len(quantities)
                         if quantities else None),
        top_document_frequency_words=doc_freq.most_common(30)),
        token_counts, doc_freq)


def build_audit(real_rows, train_questions, sealed_questions, svamp_items,
                synthetic_questions, synthetic_ops, covered_151_signatures):
    real_all_questions = [row['question'] for row in real_rows]
    train_q = [row['question'] for row in real_rows
               if row.get('question_sha256') in
               {r.get('question_sha256') for r in train_questions}] \
        if isinstance(train_questions, list) and train_questions and \
        isinstance(train_questions[0], dict) else list(train_questions)
    sealed_q = [row['question'] for row in sealed_questions] \
        if sealed_questions and isinstance(sealed_questions[0], dict) \
        else list(sealed_questions)
    svamp_questions = []
    svamp_types = Counter()
    for item in svamp_items:
        full = (str(item.get('Body', '')) + ' ' +
                str(item.get('Question', ''))).strip()
        svamp_questions.append(full)
        svamp_types[str(item.get('Type', 'unknown'))] += 1
    train_vocab = set()
    for question in train_q:
        train_vocab.update(words_of(question))

    def oov_stats(questions):
        tokens = []
        for question in questions:
            tokens.extend(words_of(question))
        if not tokens:
            return dict(tokens=0, oov_tokens=0, oov_rate=None,
                        unique_types=0, oov_types=0, oov_type_rate=None,
                        top_oov_words=[])
        oov_counter = Counter(token for token in tokens
                              if token not in train_vocab)
        types = set(tokens)
        oov_types = kinds_oov = {t for t in types if t not in train_vocab}
        return dict(
            tokens=len(tokens), oov_tokens=sum(oov_counter.values()),
            oov_rate=sum(oov_counter.values()) / len(tokens),
            unique_types=len(types), oov_types=len(oov_types),
            oov_type_rate=(len(oov_types) / len(types) if types else None),
            top_oov_words=oov_counter.most_common(30))

    real_stats, real_counts, real_df = _corpus_stats(real_all_questions)
    synthetic_stats, synth_counts, synth_df = _corpus_stats(
        synthetic_questions)
    svamp_stats, svamp_counts, _svamp_df = _corpus_stats(svamp_questions)
    train_stats, _train_counts, _train_df = _corpus_stats(train_q)
    sealed_stats, _sealed_counts, _sealed_df = _corpus_stats(sealed_q)

    distinctive = []
    all_real_types = set(real_counts) | set(svamp_counts)
    for word in all_real_types:
        s_count = svamp_counts.get(word, 0)
        if s_count < 2:
            continue
        r_count = real_counts.get(word, 0)
        n_count = synth_counts.get(word, 0)
        score = (s_count / max(1, len(svamp_questions))) - \
                (n_count / max(1, len(synthetic_questions)))
        if score > 0:
            distinctive.append(dict(
                word=word, svamp_count=s_count, real_count=r_count,
                synthetic_count=n_count, score=score))
    distinctive.sort(key=lambda row: (-row['score'], row['word']))

    real_sigs = Counter(q151.slot_signature_name(
        q151.slot_program_signature(row['slot_program']))
        for row in real_rows if row.get('slot_program') is not None)
    covered = set(covered_151_signatures or [])
    covered_real_rows = sum(
        count for name, count in real_sigs.items() if name in covered)
    audit = dict(
        schema_version='158a.distribution_audit.v1',
        scopes=dict(
            synthetic='NEXUS-151 nlsynth questions (our curriculum language)',
            real_teacher='ASDiv/MAWPS train.csv valid rows',
            real_train=train_stats,
            real_sealed=sealed_stats,
            svamp_observed='SVAMP observed diagnostic only; not training'),
        corpus_stats=dict(
            synthetic=synthetic_stats, real_all=real_stats, real_train=train_stats,
            real_sealed=sealed_stats, svamp_observed=svamp_stats),
        oov_vs_real_train_vocab=dict(
            synthetic=oov_stats(synthetic_questions),
            real_all=oov_stats(real_all_questions),
            sealed=oov_stats(sealed_q),
            svamp_observed=oov_stats(svamp_questions)),
        real_operation_distribution=dict(Counter(
            row.get('root_op') or 'unknown' for row in real_rows)),
        synthetic_operation_distribution=dict(Counter(
            synthetic_ops or [])),
        svamp_type_distribution=dict(svamp_types),
        signature_coverage=dict(
            real_unique_signatures=len(real_sigs),
            covered_151_signatures=len(covered),
            covered_real_rows=covered_real_rows,
            real_rows=len(real_rows),
            covered_real_row_rate=(covered_real_rows / len(real_rows)
                                   if real_rows else None),
            real_signatures=sorted(real_sigs)),
        distinctive_svamp_vs_synthetic_words=distinctive[:40])
    return audit


def selfcheck():
    real = [dict(question='Milo has 5 apples and gets 3 more apples. '
                          'How many apples now?', question_sha256='r1',
                 slot_program=dict(op='add', a=0, b=1), root_op='add')]
    synth = ['Tom has 2 pens and gets 4 more. How many pens?']
    svamp = [dict(Body='Nora has 7 books.', Question='She gets 2 more. How '
                  'many books?', Type='Addition')]
    audit = build_audit(
        real, real, real, svamp, synth, ['add'], ['add(q,q)'])
    checks = dict(
        audit_counts=bool(audit['corpus_stats']['real_all']['questions'] == 1
                          and audit['corpus_stats']['svamp_observed'][
                              'questions'] == 1),
        oov_reported=bool('oov_rate' in audit['oov_vs_real_train_vocab'][
            'svamp_observed']),
        signature_coverage_reported=bool(
            audit['signature_coverage']['real_unique_signatures'] == 1),
    )
    return dict(checks=checks, all_ok=all(checks.values()))
