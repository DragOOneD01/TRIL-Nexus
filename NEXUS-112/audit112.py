"""NEXUS-112 evaluation-only capability, contract and limitation audit."""

import torch
from torch.nn import functional as F

from corpus091r3 import write
from model110 import FACTORS, ROLES, realize_semantic, semantic_key
from model111 import parse_metrics
from model111r1 import beam_realize, evaluate_beam
import probes112


def _summary(prediction):
    if not prediction:
        return None
    keys = ('intent', 'relation', 'structure', 'polarity', 'owner', 'item', 'quantity')
    return {key: prediction.get(key) for key in keys}


def parse_with_confidence(model, text):
    model.eval()
    with torch.no_grad():
        words, memory, pad, pooled, ptr = model.parse_parts(text)
        reps, _ = model.factor_representation(memory, pad)
        output = dict(text=text)
        confidences = []
        for index, (key, labels) in enumerate(FACTORS):
            logits = model.heads[index](reps[index])
            probabilities = F.softmax(logits, dim=-1)
            output[key] = labels[int(logits.argmax())]
            confidences.append(float(probabilities.max()))
        for role_index, role in enumerate(ROLES):
            position = int(ptr[role_index].argmax())
            output[role] = '@none' if position == len(words) else words[position]
        output['min_confidence'] = min(confidences)
        output['mean_confidence'] = sum(confidences) / len(confidences)
        return output


def _verified_realization(active, parser, row, width):
    greedy_tokens = realize_semantic(active, row)
    greedy_text = ' '.join(greedy_tokens)
    greedy_pred = parser.parse_factors(greedy_text) if greedy_text else None
    greedy_ok = bool(greedy_pred) and semantic_key(greedy_pred) == semantic_key(row)
    evaluated = []
    for candidate in beam_realize(active, row, width=width):
        text = candidate['text']
        pred = parser.parse_factors(text) if text else None
        exact = bool(pred) and semantic_key(pred) == semantic_key(row)
        evaluated.append(dict(text=text, tokens=candidate['tokens'],
                              score=candidate['score'], exact=exact,
                              predicted=_summary(pred)))
    chosen = next((item for item in evaluated if item['exact']), None)
    if chosen is None and evaluated:
        chosen = evaluated[0]
    return dict(greedy_text=greedy_text, greedy_exact=greedy_ok,
                chosen=chosen, candidate_count=len(evaluated))


def evaluate_contract(active, parser, pairs, width):
    records = []
    agree = 0
    agree_total = 0
    for pair in pairs:
        left = pair['left']
        right = pair['right']
        left_teacher = parser.parse_factors(left['text'])
        right_teacher = parser.parse_factors(right['text'])
        left_active = active.parse_factors(left['text'])
        right_active = active.parse_factors(right['text'])
        left_exact_t = semantic_key(left_teacher) == semantic_key(left)
        right_exact_t = semantic_key(right_teacher) == semantic_key(right)
        left_exact_a = semantic_key(left_active) == semantic_key(left)
        right_exact_a = semantic_key(right_active) == semantic_key(right)
        observed_distinct = semantic_key(left_teacher) != semantic_key(right_teacher)
        agreement_left = semantic_key(left_teacher) == semantic_key(left_active)
        agreement_right = semantic_key(right_teacher) == semantic_key(right_active)
        agree += int(agreement_left) + int(agreement_right)
        agree_total += 2
        realization = _verified_realization(active, parser, left, width)
        chosen = realization['chosen']
        chosen_tokens = chosen['tokens'] if chosen else []
        fidelity_token = pair.get('left_fidelity_token')
        fidelity_preserved = (fidelity_token in chosen_tokens) if fidelity_token else None
        records.append(dict(
            label=pair['label'],
            contrast=pair['contrast'],
            expected_schema_distinct=pair['expected_schema_distinct'],
            observed_schema_distinct=observed_distinct,
            schema_distinction_correct=(observed_distinct == pair['expected_schema_distinct']),
            left_text=left['text'],
            right_text=right['text'],
            left_parse_exact_teacher=left_exact_t,
            right_parse_exact_teacher=right_exact_t,
            left_parse_exact_active=left_exact_a,
            right_parse_exact_active=right_exact_a,
            left_prediction_teacher=_summary(left_teacher),
            right_prediction_teacher=_summary(right_teacher),
            fidelity_token=fidelity_token,
            fidelity_preserved=fidelity_preserved,
            greedy_text=realization['greedy_text'],
            greedy_exact=realization['greedy_exact'],
            chosen_text=(chosen['text'] if chosen else None),
            chosen_exact=(chosen['exact'] if chosen else False),
            candidate_count=realization['candidate_count']))
    fidelity_rows = [record for record in records if record['fidelity_token'] is not None]
    return dict(
        total_pairs=len(records),
        expected_schema_distinct_true=sum(1 for r in records if r['expected_schema_distinct']),
        schema_distinction_correct=sum(1 for r in records if r['schema_distinction_correct']),
        left_parse_exact_teacher=sum(1 for r in records if r['left_parse_exact_teacher']),
        right_parse_exact_teacher=sum(1 for r in records if r['right_parse_exact_teacher']),
        left_parse_exact_active=sum(1 for r in records if r['left_parse_exact_active']),
        right_parse_exact_active=sum(1 for r in records if r['right_parse_exact_active']),
        teacher_active_agreement=agree,
        teacher_active_total=agree_total,
        fidelity_total=len(fidelity_rows),
        fidelity_preserved=sum(1 for r in fidelity_rows if r['fidelity_preserved']),
        records=records)


def evaluate_unseen_predicates(active, parser, probes):
    records = []
    teacher_exact = 0
    active_exact = 0
    for probe in probes:
        teacher_pred = parser.parse_factors(probe['text'])
        active_pred = active.parse_factors(probe['text'])
        te = semantic_key(teacher_pred) == semantic_key(probe['gold'])
        ae = semantic_key(active_pred) == semantic_key(probe['gold'])
        teacher_exact += int(te)
        active_exact += int(ae)
        records.append(dict(
            text=probe['text'], gold=_summary(probe['gold']),
            teacher_prediction=_summary(teacher_pred),
            active_prediction=_summary(active_pred),
            teacher_exact=te, active_exact=ae))
    return dict(total=len(probes), teacher_exact=teacher_exact,
                active_exact=active_exact, records=records)


def evaluate_out_of_contract(parser, probes):
    records = []
    for probe in probes:
        prediction = parse_with_confidence(parser, probe['text'])
        records.append(dict(
            text=probe['text'], reason=probe['reason'],
            abstained=False,
            forced_prediction=_summary(prediction),
            min_confidence=prediction['min_confidence'],
            mean_confidence=prediction['mean_confidence']))
    return dict(
        total=len(probes), abstentions=0, refused=0,
        forced_predictions=len(probes),
        mean_min_confidence=sum(r['min_confidence'] for r in records) / max(1, len(records)),
        max_min_confidence=max((r['min_confidence'] for r in records), default=None),
        records=records)


def evaluate_multi_frame(active, parser, probes):
    records = []
    clause_total = 0
    clause_teacher = 0
    clause_active = 0
    for probe in probes:
        whole_teacher = parser.parse_factors(probe['text'])
        whole_active = active.parse_factors(probe['text'])
        clauses = []
        for gold in probe['clauses']:
            teacher_pred = parser.parse_factors(gold['text'])
            active_pred = active.parse_factors(gold['text'])
            te = semantic_key(teacher_pred) == semantic_key(gold)
            ae = semantic_key(active_pred) == semantic_key(gold)
            clause_total += 1
            clause_teacher += int(te)
            clause_active += int(ae)
            clauses.append(dict(
                text=gold['text'], gold=_summary(gold),
                teacher_exact=te, active_exact=ae,
                teacher_prediction=_summary(teacher_pred)))
        records.append(dict(
            text=probe['text'], expected_frames=len(probe['clauses']),
            max_frames_returned=1,
            single_frame_teacher_prediction=_summary(whole_teacher),
            single_frame_active_prediction=_summary(whole_active),
            clauses=clauses))
    return dict(
        total=len(probes),
        expected_frames=sum(probe['clauses'].__len__() for probe in probes),
        max_frames_returned=1,
        joint_multi_frame_capable=False,
        joint_multi_frame_exact=0,
        clause_total=clause_total,
        clause_parse_exact_teacher=clause_teacher,
        clause_parse_exact_active=clause_active,
        records=records)


def evaluate_context(active, parser, probes):
    records = []
    follow_t = follow_a = concat_t = concat_a = 0
    for probe in probes:
        expected = probe['expected']
        follow_text = probe['followup']
        concat_text = probe['context'] + ' ' + probe['followup']
        ft = parser.parse_factors(follow_text)
        fa = active.parse_factors(follow_text)
        ct = parser.parse_factors(concat_text)
        ca = active.parse_factors(concat_text)
        fte = semantic_key(ft) == semantic_key(expected)
        fae = semantic_key(fa) == semantic_key(expected)
        cte = semantic_key(ct) == semantic_key(expected)
        cae = semantic_key(ca) == semantic_key(expected)
        follow_t += int(fte)
        follow_a += int(fae)
        concat_t += int(cte)
        concat_a += int(cae)
        records.append(dict(
            context=probe['context'], followup=follow_text,
            expected=_summary(expected),
            followup_teacher_exact=fte, followup_active_exact=fae,
            concatenated_teacher_exact=cte, concatenated_active_exact=cae,
            followup_teacher_prediction=_summary(ft),
            concatenated_teacher_prediction=_summary(ct)))
    return dict(
        total=len(probes), context_interface_available=False,
        followup_parse_exact_teacher=follow_t, followup_parse_exact_active=follow_a,
        concatenated_parse_exact_teacher=concat_t,
        concatenated_parse_exact_active=concat_a,
        records=records)


def run_audit(active, teacher, source_run, folder, args, emit):
    active.eval()
    teacher.eval()
    for parameter in teacher.parameters():
        parameter.requires_grad_(False)
    study_set = {tuple(item) for item in source_run['study_combos']}
    lexical = probes112.lexical_rows()
    retention = probes112.retention_rows()
    contract_pairs = probes112.contract_pairs()
    unseen = probes112.unseen_predicate_probes()
    outside = probes112.out_of_contract_probes()
    multi = probes112.multi_frame_probes()
    context = probes112.context_probes()
    write(folder / 'probes.json', dict(
        lexical=lexical, retention=retention, contract_pairs=contract_pairs,
        unseen_predicates=unseen, out_of_contract=outside,
        multi_frame=multi, context=context))

    lexical_result = evaluate_beam(active, teacher, lexical, study_set,
                                   width=args.beam)
    emit('AUDIT_SUITE', suite='lexical_unseen', cases=len(lexical),
         parse_active=lexical_result['parse_active']['parse_exact'],
         novel_parse_active=lexical_result['parse_active']['novel_parse_exact'],
         greedy=lexical_result['realization']['greedy']['rate'],
         beam_verified=lexical_result['realization']['beam_verified']['rate'],
         novel_beam_verified=lexical_result['realization']['beam_verified']['novel_rate'])
    retention_result = evaluate_beam(active, teacher, retention, study_set,
                                     width=args.beam)
    emit('AUDIT_SUITE', suite='retention_in_domain', cases=len(retention),
         parse_active=retention_result['parse_active']['parse_exact'],
         beam_verified=retention_result['realization']['beam_verified']['rate'])

    contract = evaluate_contract(active, teacher, contract_pairs, args.beam)
    emit('AUDIT_SUITE', suite='contract', pairs=contract['total_pairs'],
         schema_distinction_correct=contract['schema_distinction_correct'],
         fidelity_preserved=contract['fidelity_preserved'],
         fidelity_total=contract['fidelity_total'])

    predicate_result = evaluate_unseen_predicates(active, teacher, unseen)
    emit('AUDIT_SUITE', suite='unseen_predicates', cases=len(unseen),
         teacher_exact=predicate_result['teacher_exact'],
         active_exact=predicate_result['active_exact'])

    outside_result = evaluate_out_of_contract(teacher, outside)
    emit('AUDIT_SUITE', suite='out_of_contract', cases=len(outside),
         abstentions=outside_result['abstentions'],
         mean_min_confidence=outside_result['mean_min_confidence'])

    multi_result = evaluate_multi_frame(active, teacher, multi)
    emit('AUDIT_SUITE', suite='multi_frame', cases=len(multi),
         joint_exact=multi_result['joint_multi_frame_exact'],
         clause_teacher=multi_result['clause_parse_exact_teacher'],
         clause_total=multi_result['clause_total'])

    context_result = evaluate_context(active, teacher, context)
    emit('AUDIT_SUITE', suite='context', cases=len(context),
         followup_teacher=context_result['followup_parse_exact_teacher'],
         concatenated_teacher=context_result['concatenated_parse_exact_teacher'])

    return dict(
        status='EVALUATION_ONLY', promotion='NONE', teacher_calls=0,
        source_fit_dir=str(args.source_fit_dir),
        selection_parse=source_run.get('selection_parse'),
        selection_reverse=source_run.get('selection_reverse'),
        beam_width=args.beam,
        suites=dict(
            lexical_unseen=lexical_result,
            retention_in_domain=retention_result,
            contract=contract,
            unseen_predicates=predicate_result,
            out_of_contract=outside_result,
            multi_frame=multi_result,
            context=context_result),
        verification=dict(
            parser='frozen Stage-A NEXUS-111 parser (read-only)',
            verifier_is_learned=True,
            external_teacher_calls=0,
            human_audit='UNAVAILABLE',
            independence_note=('Roundtrip verification uses the frozen learned parser; '
                               'it is not independent human semantic/grammar certification.')),
        note=('Evaluation-only capability audit of the frozen NEXUS-111R1-recovered '
              'checkpoint. No training or parameter updates were performed.'))
