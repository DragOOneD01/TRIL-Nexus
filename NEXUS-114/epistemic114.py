"""NEXUS-114 layered epistemic-status adapter and evaluator.

The translator remains advisory.  It emits hypotheses; HRL/Frontier evidence
is queried through the existing native core; the realizer emits its own
faithfulness/verification status.  No binary abstain/commit head is trained.
"""

from collections import Counter

import torch
from torch.nn import functional as F

from corpus091r3 import write
from model110 import ROLES, realize_semantic
from model111r1 import beam_realize
from model113 import (CONSTRAINT_ATTRIBUTES, FACTORS113, constraint_values,
                      semantic_key, tokenize)
import probes114


FRAME_MISMATCH_MAX = 1
VERIFICATION_GAP_MAX = 1.0


def _summary(prediction):
    if not prediction:
        return None
    out = {key: prediction.get(key) for key in
           ('intent', 'relation', 'structure', 'polarity', 'owner', 'item', 'quantity')}
    out['constraints'] = constraint_values(prediction)
    out['min_confidence'] = prediction.get('min_confidence')
    out['mean_confidence'] = prediction.get('mean_confidence')
    return out


def parse_with_confidence(model, text):
    model.eval()
    with torch.no_grad():
        words, memory, pad, pooled, ptr = model.parse_parts(text)
        reps, _ = model.factor_representation(memory, pad)
        output = dict(text=text)
        confidences = []
        for index, (key, labels) in enumerate(FACTORS113):
            logits = model.heads[index](reps[index])
            probabilities = F.softmax(logits, dim=-1)
            output[key] = labels[int(logits.argmax())]
            confidences.append(float(probabilities.max()))
        for role_index, role in enumerate(ROLES):
            position = int(ptr[role_index].argmax())
            output[role] = '@none' if position == len(words) else words[position]
        constraint_reps, _, constraint_ptr = model.constraint_representation(memory, pad)
        presence_logits = [
            head(constraint_reps[index])
            for index, head in enumerate(model.constraint_presence_heads)
        ]
        constraints = {}
        for index, attr in enumerate(CONSTRAINT_ATTRIBUTES):
            probabilities = F.softmax(presence_logits[index], dim=-1)
            present = int(presence_logits[index].argmax()) == 1
            confidences.append(float(probabilities.max()))
            if present:
                position = int(constraint_ptr[index].argmax())
                constraints[attr] = words[position] if position < len(words) else None
            else:
                constraints[attr] = None
        output['constraints'] = constraints
        output['min_confidence'] = min(confidences)
        output['mean_confidence'] = sum(confidences) / len(confidences)
        return output


def parse_hypotheses(active, teacher, text):
    active_pred = parse_with_confidence(active, text)
    teacher_pred = parse_with_confidence(teacher, text)
    agree = semantic_key(active_pred) == semantic_key(teacher_pred)
    return dict(
        agree=agree,
        active=_summary(active_pred),
        teacher=_summary(teacher_pred),
        active_raw=active_pred,
        teacher_raw=teacher_pred)


def _frame_counter(text, semantic_row):
    tokens = tokenize(text)
    values = set()
    for role in ROLES:
        value = semantic_row.get(role)
        if value and value != '@none':
            values.update(tokenize(value))
    for value in constraint_values(semantic_row).values():
        if value is not None:
            values.update(tokenize(value))
    return Counter(token for token in tokens if token not in values)


def frame_mismatch(original_text, generated_text, semantic_row):
    original = _frame_counter(original_text, semantic_row)
    generated = _frame_counter(generated_text, semantic_row)
    return (sum((original - generated).values())
            + sum((generated - original).values()))


def language_support(active, teacher, text):
    hypotheses = parse_hypotheses(active, teacher, text)
    active_pred = hypotheses['active_raw']
    greedy_tokens = realize_semantic(active, active_pred)
    greedy_text = ' '.join(greedy_tokens)
    mismatch = frame_mismatch(text, greedy_text, active_pred) if greedy_text else 999
    if not hypotheses['agree']:
        status = 'multiple_hypotheses'
    elif mismatch > FRAME_MISMATCH_MAX:
        status = 'unparsed'
    else:
        status = 'interpreted'
    return dict(
        status=status,
        hypotheses=hypotheses,
        active_prediction=hypotheses['active'],
        teacher_prediction=hypotheses['teacher'],
        roundtrip_text=greedy_text,
        frame_mismatch=mismatch)


def realization_audit(active, parser, gold, width=16, max_len=32):
    original = gold['text']
    greedy_tokens = realize_semantic(active, gold)
    greedy_text = ' '.join(greedy_tokens)
    greedy_pred = parser.parse_factors(greedy_text) if greedy_text else None
    greedy_exact = (bool(greedy_pred) and
                    semantic_key(greedy_pred) == semantic_key(gold))
    greedy_mismatch = (frame_mismatch(original, greedy_text, gold)
                       if greedy_text else 999)
    greedy_faithful = (greedy_exact and
                       greedy_mismatch <= FRAME_MISMATCH_MAX)
    candidates = []
    for candidate in beam_realize(active, gold, width=width, max_len=max_len):
        text = candidate['text']
        pred = parser.parse_factors(text) if text else None
        exact = bool(pred) and semantic_key(pred) == semantic_key(gold)
        mismatch = frame_mismatch(original, text, gold) if text else 999
        candidates.append(dict(
            text=text, tokens=candidate['tokens'], score=candidate['score'],
            exact=exact, frame_mismatch=mismatch,
            faithful=(exact and mismatch <= FRAME_MISMATCH_MAX),
            predicted=_summary(pred)))
    top_reverse = candidates[0] if candidates else None
    verified = next((item for item in candidates if item['exact']), None)
    faithful_candidate = next((item for item in candidates if item['faithful']), None)
    gap = None
    conflict = False
    if top_reverse is not None and verified is not None:
        gap = float(top_reverse['score'] - verified['score'])
        conflict = (verified['text'] != top_reverse['text']
                    and gap > VERIFICATION_GAP_MAX)
    if conflict:
        status = 'verification_conflict'
    elif faithful_candidate is not None:
        status = 'faithful'
    elif verified is not None:
        status = 'parser_exact_but_unfaithful'
    else:
        status = 'realizer_failed'
    selected = (faithful_candidate if status == 'faithful'
                else verified if verified is not None else top_reverse)
    return dict(
        status=status,
        greedy=dict(text=greedy_text, exact=greedy_exact,
                    frame_mismatch=greedy_mismatch, faithful=greedy_faithful),
        top_reverse=top_reverse,
        verified=verified,
        faithful_candidate=faithful_candidate,
        selected=selected,
        verification_gap=gap,
        conflict=conflict,
        candidate_count=len(candidates))


def evidence_bridge(core, hypothesis, world):
    if not (hypothesis.get('intent') == '@ask_count'
            and hypothesis.get('relation') == '@possession'
            and hypothesis.get('structure') == '@how_many_do'
            and hypothesis.get('polarity') == '@positive'):
        return dict(mapped=False, evidence_status='not_applicable',
                    reason='native evidence bridge only maps positive ask_count possession')
    owner = hypothesis.get('owner')
    item = hypothesis.get('item')
    if not owner or owner == '@none' or not item or item == '@none':
        return dict(mapped=False, evidence_status='not_applicable',
                    reason='owner/item not bound')
    objective = {'op': 'current', 'owner': owner, 'item': item}
    before = [dict(op) for op in world]
    try:
        trial = core.try_native([objective], [dict(op) for op in world], False)
        if 'plan' not in trial:
            issue = trial.get('issue') or {}
            status = ('insufficient' if issue.get('kind') == 'missing_world_knowledge'
                      else 'unresolved')
            return dict(mapped=True, objective=objective, evidence_status=status,
                        native_status=None, answer=None, issue=issue,
                        frontier=False,
                        world_unchanged=before == [dict(op) for op in world])
        core.explore([trial])
        native = trial.get('native', {})
        status = 'sufficient' if native.get('status') == 'EXECUTED' else 'insufficient'
        return dict(
            mapped=True, objective=objective, evidence_status=status,
            native_status=native.get('status'), answer=native.get('answer'),
            issue=trial.get('issue'), frontier=True,
            world_unchanged=before == [dict(op) for op in world])
    except Exception as exc:
        return dict(mapped=True, objective=objective, evidence_status='error',
                    error=type(exc).__name__ + ': ' + str(exc),
                    world_unchanged=before == [dict(op) for op in world])


def run_audit(active, teacher, adversarial_active, core, folder, args, emit):
    active.eval()
    teacher.eval()
    adversarial_active.eval()
    for parameter in teacher.parameters():
        parameter.requires_grad_(False)
    write(folder / 'probes.json', dict(
        unparsed=probes114.unparsed_probes(),
        evidence=probes114.evidence_probes(),
        ambiguity=probes114.ambiguity_probes(),
        realizer_failure=probes114.realizer_failure_probes(),
        verifier_conflict=probes114.verifier_conflict_probes()))

    unparsed_results = []
    for probe in probes114.unparsed_probes():
        support = language_support(active, teacher, probe['text'])
        unparsed_results.append(dict(
            id=probe['id'], text=probe['text'], reason=probe['reason'],
            expected_status='unparsed', **support))
    unparsed_flagged = sum(1 for item in unparsed_results
                           if item['status'] in ('unparsed', 'multiple_hypotheses'))
    emit('EPISTEMIC_SUITE', suite='unparsed', cases=len(unparsed_results),
         flagged=unparsed_flagged,
         statuses={name: sum(1 for item in unparsed_results if item['status'] == name)
                   for name in ('unparsed', 'multiple_hypotheses', 'interpreted')})

    evidence_results = []
    for probe in probes114.evidence_probes():
        hypotheses = parse_hypotheses(active, teacher, probe['text'])
        support = language_support(active, teacher, probe['text'])
        active_pred = hypotheses['active_raw']
        translator_exact = semantic_key(active_pred) == semantic_key(probe['gold'])
        evidence = evidence_bridge(core, active_pred, probe['world'])
        if support['status'] != 'interpreted' or not translator_exact:
            layer = 'translator_unresolved'
        elif evidence.get('evidence_status') == 'sufficient':
            layer = 'executable'
        elif evidence.get('evidence_status') == 'insufficient':
            layer = 'evidence_insufficient'
        else:
            layer = 'evidence_unresolved'
        answer_ok = True
        if probe.get('expected_answer') is not None:
            answer_ok = evidence.get('answer') == probe['expected_answer']
        evidence_results.append(dict(
            id=probe['id'], text=probe['text'], gold=probe['gold'],
            world=probe['world'], expected_layer=probe['expected_layer'],
            translator_support=support, translator_exact=translator_exact,
            evidence=evidence, layered_status=layer,
            matched=(layer == probe['expected_layer'] and answer_ok)))
    emit('EPISTEMIC_SUITE', suite='evidence', cases=len(evidence_results),
         matched=sum(1 for item in evidence_results if item['matched']),
         native_frontier_calls=sum(1 for item in evidence_results
                                   if item['evidence'].get('frontier')))

    ambiguity_results = []
    for probe in probes114.ambiguity_probes():
        support = language_support(active, teacher, probe['text'])
        ambiguity_results.append(dict(
            id=probe['id'], text=probe['text'], gold=probe['gold'],
            expected_layer='multiple_hypotheses', **support))
    emit('EPISTEMIC_SUITE', suite='ambiguity', cases=len(ambiguity_results),
         multiple=sum(1 for item in ambiguity_results
                      if item['status'] == 'multiple_hypotheses'))

    realizer_results = []
    for probe in probes114.realizer_failure_probes():
        gold = probe['gold']
        active_pred = active.parse_factors(gold['text'])
        active_exact = semantic_key(active_pred) == semantic_key(gold)
        audit = realization_audit(active, active, gold, width=args.beam)
        realizer_results.append(dict(
            id=probe['id'], text=gold['text'], gold=gold,
            active_parse_exact=active_exact,
            active_prediction=_summary(active_pred),
            realization=audit,
            expected_layer='realizer_failed',
            matched=(active_exact and audit['status'] in
                     ('realizer_failed', 'parser_exact_but_unfaithful',
                      'verification_conflict'))))
    emit('EPISTEMIC_SUITE', suite='realizer_failure', cases=len(realizer_results),
         active_exact=sum(1 for item in realizer_results if item['active_parse_exact']),
         failed=sum(1 for item in realizer_results
                    if item['realization']['status'] == 'realizer_failed'),
         flagged=sum(1 for item in realizer_results if item['matched']))

    verifier_results = []
    for probe in probes114.verifier_conflict_probes():
        gold = probe['gold']
        audit = realization_audit(adversarial_active, adversarial_active, gold,
                                  width=args.beam)
        verifier_results.append(dict(
            id=probe['id'], text=gold['text'], gold=gold,
            realization=audit,
            expected_layer='verification_conflict_or_unfaithful',
            flagged=(audit['status'] in
                     ('verification_conflict', 'parser_exact_but_unfaithful'))))
    emit('EPISTEMIC_SUITE', suite='verifier_conflict', cases=len(verifier_results),
         flagged=sum(1 for item in verifier_results if item['flagged']),
         conflicts=sum(1 for item in verifier_results
                       if item['realization']['status'] == 'verification_conflict'))

    return dict(
        status='EVALUATION_ONLY', promotion='NONE', teacher_calls=0,
        beam_width=args.beam,
        policy=dict(frame_mismatch_max=FRAME_MISMATCH_MAX,
                    verification_gap_max=VERIFICATION_GAP_MAX,
                    note='Thresholds are explicit interface safety policies, not learned semantic answers.'),
        suites=dict(
            unparsed=dict(total=len(unparsed_results),
                          flagged_unresolved=unparsed_flagged,
                          results=unparsed_results),
            evidence=dict(total=len(evidence_results),
                          matched=sum(1 for item in evidence_results if item['matched']),
                          results=evidence_results),
            ambiguity=dict(total=len(ambiguity_results),
                           multiple=sum(1 for item in ambiguity_results
                                        if item['status'] == 'multiple_hypotheses'),
                           results=ambiguity_results),
            realizer_failure=dict(total=len(realizer_results),
                                  active_exact=sum(1 for item in realizer_results
                                                   if item['active_parse_exact']),
                                  realizer_failed=sum(1 for item in realizer_results
                                                      if item['realization']['status'] == 'realizer_failed'),
                                  flagged=sum(1 for item in realizer_results if item['matched']),
                                  results=realizer_results),
            verifier_conflict=dict(total=len(verifier_results),
                                   flagged=sum(1 for item in verifier_results if item['flagged']),
                                   conflicts=sum(1 for item in verifier_results
                                                 if item['realization']['status'] == 'verification_conflict'),
                                   results=verifier_results)),
        verification=dict(
            human_audit='UNAVAILABLE',
            parser_verifier='learned frozen parsers; not an independent human oracle',
            evidence_port='existing frozen TRIL native core try_native/explore; caller world preserved',
            independence_note=('Re-parsing is necessary but not sufficient; frame fidelity and '
                               'reverse-score gap downgrade parser-only verification exploits.')))
