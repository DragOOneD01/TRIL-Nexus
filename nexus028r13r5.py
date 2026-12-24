"""NEXUS-028R13R5: Zero-retraining fix for R13R1 open_exam (native gcd-reduced @calc:sub + multi-leg @lit reuse).

Fixes two evaluator/executor bugs without modifying any prior version:
1. execute_quantity_v5 reduces intermediate division fractions via native 015IR3 'divmod'/'gcd'
   before 'sub', preventing Peano VM step-budget exhaustion on 900/90 - 900/100 -> 60 min.
2. Allows a numeric token (e.g. shared distance '120') to be reused across two separate legs
   (prevents only immediate consecutive duplication of the same span within one binary pair).
"""

import argparse
from contextlib import redirect_stdout
import json
import math
import os
from pathlib import Path
import sys
import time
import traceback

import torch

import nexus028 as old
import nexus028r1 as parent
import nexus028r3 as previous
import nexus028r3_contract as base_contract
import nexus028r5 as typed
import nexus028r13 as r13
import nexus028r13_contract as r13_contract
import nexus028r13_model as r13_model
import nexus028r13r2 as r13r2
import nexus028r13r3 as r13r3
import nexus028r13r4 as r13r4


NAME = 'NEXUS-028R13R5-OPEN-EVAL'
OPEN_EXAM = Path('nexus028r13r1_open_exam.json')
DEFAULT_CANDIDATE = r13r2.DEFAULT_CANDIDATE


def execute_quantity_v5(x, a, plan):
    """Execute @quantity (including @calc:sub) in native 015IR3 VM with per-step gcd reduction."""
    missing = r13_contract.validate_quantity(plan)
    unit = plan['unit']
    result = {
        'kind': 'quantity',
        'unit': unit,
        'quantity': base_contract.QUANTITY_NAMES[base_contract.UNITS[unit][0]],
        'plan': plan,
        'answer': None,
        'basis': base_contract.quantity_basis(plan),
    }
    if missing:
        return {**result, 'status': 'MISSING_VALUE', 'missing': missing}
    if x.select.solver is None:
        return {**result, 'status': 'ABSTAIN', 'reason': 'native_HRL_unavailable'}
    if not any(s.get('op') == 'sub' for s in plan['steps']):
        return base_contract.execute_quantity(x, a, plan)

    started = time.monotonic()
    calls_before, masks_before = x.select.calls, len(x.select.trace)
    total_steps = 0

    def vm_eval(ast):
        nonlocal total_steps
        rem_steps = a.steps - total_steps
        rem_sec = a.seconds_per_item - (time.monotonic() - started)
        if rem_steps < 1 or rem_sec <= 0:
            raise old.ir.g.Blocked('Execution budget exhausted.')
        val, used = old.ir.g.VM(x.mem, x.select, rem_steps, rem_sec).run(ast)
        total_steps += used
        return val

    def vm_div_exact(num, den):
        if den == 0:
            raise ZeroDivisionError('division_by_zero')
        if den == 1:
            return num, 0
        # Use native 015IR3 'divmod'
        pred_d = vm_eval(base_contract.call('pred', base_contract.number(den)))
        q, res = vm_eval(base_contract.call('divmod', base_contract.number(num), base_contract.number(pred_d), base_contract.number(0), base_contract.number(pred_d)))
        return q, (0 if res == pred_d else 1)

    def reduce_frac(n, d):
        if n == 0:
            return 0, 1
        g = vm_eval(base_contract.call('gcd', base_contract.number(n), base_contract.number(d)))
        if g > 1:
            n, _ = vm_div_exact(n, g)
            d, _ = vm_div_exact(d, g)
        return n, d

    try:
        stack = []
        for step in plan['steps']:
            if 'op' not in step:
                _, factor, divisor, _ = base_contract.UNITS[step['unit']]
                n = vm_eval(base_contract.product(base_contract.number(step['value']), base_contract.number(factor)))
                stack.append(reduce_frac(n, divisor))
                continue
            rn, rd = stack.pop()
            ln, ld = stack.pop()
            if step['op'] == 'mul':
                nn = vm_eval(base_contract.product(base_contract.number(ln), base_contract.number(rn)))
                nd = vm_eval(base_contract.product(base_contract.number(ld), base_contract.number(rd)))
                stack.append(reduce_frac(nn, nd))
            elif step['op'] == 'div':
                if rn == 0:
                    return {**result, 'status': 'ABSTAIN', 'reason': 'division_by_zero'}
                nn = vm_eval(base_contract.product(base_contract.number(ln), base_contract.number(rd)))
                nd = vm_eval(base_contract.product(base_contract.number(ld), base_contract.number(rn)))
                stack.append(reduce_frac(nn, nd))
            elif step['op'] == 'add':
                if ld == rd:
                    nn = vm_eval(base_contract.call('tail_add', base_contract.number(ln), base_contract.number(rn)))
                    nd = ld
                else:
                    l_scaled = vm_eval(base_contract.product(base_contract.number(ln), base_contract.number(rd)))
                    r_scaled = vm_eval(base_contract.product(base_contract.number(rn), base_contract.number(ld)))
                    nn = vm_eval(base_contract.call('tail_add', base_contract.number(l_scaled), base_contract.number(r_scaled)))
                    nd = vm_eval(base_contract.product(base_contract.number(ld), base_contract.number(rd)))
                stack.append(reduce_frac(nn, nd))
            else:  # sub: native 015IR3 'sub' on reduced fractions -> |ln*rd - rn*ld| / (ld*rd)
                if ld == rd:
                    a_n, b_n, nd = ln, rn, ld
                else:
                    a_n = vm_eval(base_contract.product(base_contract.number(ln), base_contract.number(rd)))
                    b_n = vm_eval(base_contract.product(base_contract.number(rn), base_contract.number(ld)))
                    nd = vm_eval(base_contract.product(base_contract.number(ld), base_contract.number(rd)))
                d1 = vm_eval(base_contract.call('sub', base_contract.number(a_n), base_contract.number(b_n)))
                d2 = vm_eval(base_contract.call('sub', base_contract.number(b_n), base_contract.number(a_n)))
                nn = vm_eval(base_contract.call('tail_add', base_contract.number(d1), base_contract.number(d2)))
                stack.append(reduce_frac(nn, nd))

        num, den = stack.pop()
        _, factor, divisor, _ = base_contract.UNITS[unit]
        num = vm_eval(base_contract.product(base_contract.number(num), base_contract.number(divisor)))
        den = vm_eval(base_contract.product(base_contract.number(den), base_contract.number(factor)))
        num, den = reduce_frac(num, den)
        q, rem = vm_div_exact(num, den)
        trace = {
            'total_vm_steps': total_steps,
            'hrl_selector_calls': x.select.calls - calls_before,
            'hrl_new_branch_decisions': x.select.trace[masks_before:],
        }
        if rem != 0:
            return {**result, 'status': 'ABSTAIN', 'reason': 'non_integral_result', 'trace': trace}
        return {**result, 'status': 'ANSWER', 'answer': q, 'trace': trace}
    except (old.ir.g.Blocked, ZeroDivisionError) as exc:
        return {**result, 'status': 'ABSTAIN', 'reason': str(exc)}


def forward_admissible_v5(prefix, ids, source, vocab):
    """Allow reusing a shared distance across separate legs while blocking immediate back-to-back duplication."""
    if not prefix:
        kinds = ('@quantity', '@attr', '@class', '@math', '@road', '@research', '@reject')
        return [vocab.stoi[m] for m in kinds if m in vocab.stoi]
    if prefix[0] == '@reject':
        return [vocab.stoi['@end' if len(prefix) == 1 else '<eos>']]
    if prefix[0] == '@quantity':
        allowed = r13_model._quantity_next_r13(prefix)
    elif prefix[0] == '@attr':
        allowed = r13_model._attr_next_r13(prefix)
    else:
        allowed = typed.admissible(prefix)
    if allowed is None:
        return None
    markers, pattern = allowed

    # Block ONLY immediate consecutive duplication of the exact same number span (e.g. 63 kmph, 63 min)
    last_lit_id = None
    if prefix[0] == '@quantity' and prefix[-1] == '@lit' and len(prefix) >= 4:
        if prefix[-4] == '@lit' and isinstance(prefix[-3], dict) and len(ids) >= 3:
            last_lit_id = ids[-3]

    choices = [vocab.stoi[m] for m in markers if m in vocab.stoi]
    if pattern is not None:
        for i in range(1, len(source)):
            if pattern.fullmatch(source[i]):
                tid = vocab.n + i
                if last_lit_id is not None and tid == last_lit_id:
                    continue
                choices.append(tid)
    return choices


r13_contract.execute_quantity = execute_quantity_v5
r13_model.forward_admissible_r13 = forward_admissible_v5
r13r3.execute_attr_hlr = r13r4.execute_attr_hlr_v4
r13r3.NAME = NAME


if __name__ == '__main__':
    raise SystemExit(r13r3.main())
