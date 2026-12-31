"""NEXUS-164A frozen-162A candidate enumerator + native typed binding helpers.

Extends 162A inference to top-k operation/pointer candidates without changing
weights: op top-k x left pointer top-k x right pointer top-k, mapped
transparently to quantity slots, checked by 151 slot verification and native
stepwise execution. Used by the 164A HRL integration arms.
"""

from fractions import Fraction

import torch
from torch.nn import functional as F

import quantities151 as q151
import slot_runtime151 as slot_runtime
import model162a as m162

OPS = m162.OPS


def _numeric_equal(answer, expected):
    if answer is None or expected is None:
        return False
    try:
        return Fraction(str(expected).strip().replace(',', '')) == Fraction(
            str(answer).strip())
    except Exception:
        return str(answer).strip() == str(expected).strip()


def propose_candidates(model, row, vocab_index, device, covered, top_k=3,
                       max_candidates=12, max_len=m162.MAX_LEN):
    question = row['question']
    quantities = q151.extract_quantities(question)
    if not quantities:
        return dict(ok=False, reason='missing_quantities', candidates=[])
    ids, numeric_mask, pos_to_slot, _length = m162.encode_question(
        question, vocab_index, max_len=max_len)
    if not pos_to_slot:
        return dict(ok=False, reason='no_quantity_tokens', candidates=[])
    ids_t = torch.tensor([ids], dtype=torch.long, device=device)
    numeric_t = torch.tensor([numeric_mask], dtype=torch.bool, device=device)
    valid_t = torch.ones_like(numeric_t)
    model.eval()
    with torch.no_grad():
        op_logits, left_logits, right_logits = model(
            ids_t, numeric_t, valid_t)
        op_probs = F.softmax(op_logits[0], dim=-1)
        left_probs = F.softmax(left_logits[0], dim=-1)
        right_probs = F.softmax(right_logits[0], dim=-1)
        op_top = torch.topk(op_probs, min(top_k, op_probs.numel()))
        left_top = torch.topk(left_probs, min(top_k, left_probs.numel()))
        right_top = torch.topk(right_probs, min(top_k, right_probs.numel()))
    op_list = [(int(i), float(p)) for i, p in zip(
        op_top.indices.tolist(), op_top.values.tolist())]
    left_list = [(int(i), float(p)) for i, p in zip(
        left_top.indices.tolist(), left_top.values.tolist())
        if int(i) in pos_to_slot and float(p) > 0.0]
    right_list = [(int(i), float(p)) for i, p in zip(
        right_top.indices.tolist(), right_top.values.tolist())
        if int(i) in pos_to_slot and float(p) > 0.0]
    pool = []
    seen = set()
    for op_idx, op_p in op_list:
        for left_pos, left_p in left_list:
            for right_pos, right_p in right_list:
                left_slot = pos_to_slot[left_pos]
                right_slot = pos_to_slot[right_pos]
                if left_slot == right_slot:
                    continue
                key = (op_idx, left_slot, right_slot)
                if key in seen:
                    continue
                seen.add(key)
                program = dict(op=OPS[op_idx], a=left_slot, b=right_slot)
                tokens = q151.slot_program_tokens(program)
                structural = slot_runtime.verify_slot_program(
                    quantities, program, covered)
                structural_ok = bool(structural.get('ok'))
                execution_ok = False
                answer = None
                execution_issues = []
                if structural_ok:
                    try:
                        bound = q151.bind_slot_program(program, quantities)
                        execution = slot_runtime.execute_bound_stepwise(bound)
                        execution_ok = bool(execution.get('ok'))
                        answer = execution.get('answer') if execution_ok else None
                        execution_issues = list(
                            execution.get('issues') or [])
                    except Exception as exc:
                        execution_issues = [f'{type(exc).__name__}: {exc}']
                confidence = (op_p + left_p + right_p) / 3.0
                pool.append(dict(
                    op=OPS[op_idx], op_index=op_idx, op_prob=op_p,
                    left_slot=left_slot, right_slot=right_slot,
                    left_token=left_pos, right_token=right_pos,
                    left_prob=left_p, right_prob=right_p,
                    confidence=confidence, program=program, tokens=tokens,
                    structural_ok=structural_ok,
                    structural_issues=list(structural.get('issues') or []),
                    execution_ok=execution_ok, answer=answer,
                    execution_issues=execution_issues,
                    exact_answer=_numeric_equal(
                        answer, row.get('expected_answer'))))
    pool.sort(key=lambda item: (-item['confidence'],
                                item['op_index'], item['left_slot'],
                                item['right_slot']))
    return dict(ok=True, reason=None, candidates=pool[:max_candidates],
                total_combinations=len(pool))


def typed_binding(candidates):
    valid = [item for item in candidates
             if item.get('structural_ok') and item['left_slot'] != item[
                 'right_slot']]
    return dict(
        selected=valid[0] if valid else None,
        valid=valid,
        rejected=len(candidates) - len(valid),
        reason=None if valid else 'no_typed_binding_candidate')


def verify_repair(candidates):
    valid = [item for item in candidates
             if item.get('structural_ok') and item.get('execution_ok')]
    selected = valid[0] if valid else None
    repaired = False
    if selected is not None and candidates:
        top = candidates[0]
        repaired = bool(top is not selected and not top.get('execution_ok'))
    return dict(
        selected=selected, valid=valid, repaired=repaired,
        reason=None if selected else 'no_executable_candidate')


def frontier_select(verified_candidates, margin=0.01):
    if not verified_candidates:
        return dict(selected=None, reason='no_verified_candidate',
                    ambiguity=False, margin=None)
    top = verified_candidates[0]
    second = verified_candidates[1] if len(verified_candidates) > 1 else None
    gap = (top['confidence'] - second['confidence']) if second else None
    ambiguous = bool(second is not None and gap < margin)
    if ambiguous:
        return dict(selected=None, reason='insufficient_evidence_candidate_tie',
                    ambiguity=True, margin=gap)
    return dict(selected=top, reason=None, ambiguity=False, margin=gap)


def selfcheck():
    cands = [
        dict(op='add', left_slot=0, right_slot=1, confidence=0.9,
             structural_ok=True, execution_ok=True, answer='14'),
        dict(op='sub', left_slot=0, right_slot=1, confidence=0.895,
             structural_ok=True, execution_ok=True, answer='6'),
    ]
    typed = typed_binding(cands)
    repair = verify_repair(cands)
    frontier = frontier_select([cands[0]])
    tied = frontier_select(cands)
    checks = dict(
        typed_selects=bool(typed['selected'] is cands[0]),
        repair_selects=bool(repair['selected'] is cands[0]),
        frontier_unique=bool(frontier['selected'] is cands[0]),
        frontier_tie_abstains=bool(tied['selected'] is None))
    return dict(checks=checks, all_ok=all(checks.values()))
