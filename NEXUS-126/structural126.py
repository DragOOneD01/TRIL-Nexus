"""NEXUS-126 bounded structural evidence for library extensions.

Computes observable structural evidence on public probe inputs only:
- Behaviors accessible from current library L vs L + {h} within a bounded
  expression grammar;
- Newly accessible behavior signatures (B evidence);
- Behaviors whose minimal expression size strictly decreases (C evidence).

Evidence is computed with native VM execution. It is evidence, not a Python
utility ranking; the HRL Frontier adapter decides reachability over evidence.
"""

import time

import nexus015g as G
from synth120 import _call_names, _definition, _expressions_by_size


PROBE_INPUTS = (0, 1, 2, 3, 4)
SPACE_MAX_SIZE = 4
VM_LIMIT = 200000
VM_SECONDS = 3
EXTRA_NAME = '__structural_h__'


def evaluate_expression_steps(expr, x, mem, selector):
    local_mem = dict(mem)
    local_mem['__candidate__'] = _definition(
        ['a'], expr, 'NEXUS-126:probe',
        sorted(_call_names(expr) - {'S', 'add'}))
    try:
        value, steps = G.VM(local_mem, selector, VM_LIMIT, VM_SECONDS).run(
            ('call', '__candidate__', [('num', int(x))]))
    except G.Blocked:
        return None, None
    if type(value) is not int:
        return None, None
    return value, int(steps)


def enumerate_behaviors(library, mem, extra_ast=None, max_size=SPACE_MAX_SIZE):
    work_mem = dict(mem)
    names = sorted(library)
    if extra_ast is not None:
        work_mem[EXTRA_NAME] = _definition(
            ['a'], extra_ast, 'NEXUS-126:structural-h',
            sorted(_call_names(extra_ast) - {'S', 'add'}))
        names = names + [EXTRA_NAME]
    by_size = _expressions_by_size(names, max_size)
    selector = G.Selector()
    behaviors = {}
    stats = dict(
        expressions=0,
        probe_evaluations=0,
        vm_steps=0,
        seconds=0.0,
        max_size=max_size,
    )
    started = time.perf_counter()
    for size in range(1, max_size + 1):
        for expr in by_size.get(size, []):
            stats['expressions'] += 1
            values = []
            ok = True
            for x in PROBE_INPUTS:
                value, steps = evaluate_expression_steps(expr, x, work_mem, selector)
                stats['probe_evaluations'] += 1
                if value is None:
                    ok = False
                    break
                if steps is not None:
                    stats['vm_steps'] += steps
                values.append(value)
            if not ok:
                continue
            signature = tuple(values)
            if signature not in behaviors:
                behaviors[signature] = size
    stats['seconds'] = time.perf_counter() - started
    return behaviors, stats


def structural_evidence(candidate_ast, seed_library, seed_mem, base_behaviors):
    extended, stats = enumerate_behaviors(
        seed_library, seed_mem, extra_ast=candidate_ast)
    base_keys = set(base_behaviors)
    ext_keys = set(extended)
    added = sorted((b for b in ext_keys - base_keys), key=repr)
    shrunk = sorted(
        (b for b in ext_keys & base_keys
         if extended[b] < base_behaviors[b]), key=repr)
    shortening = sum(
        int(base_behaviors[b] - extended[b]) for b in shrunk)
    return dict(
        added=added,
        shrunk=shrunk,
        added_count=len(added),
        shrunk_count=len(shrunk),
        shortening_gain=shortening,
        stats=stats,
    )
