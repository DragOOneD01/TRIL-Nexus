"""NEXUS-121R1 abstraction-library synthesis helpers.

Reuses the frozen NEXUS-120 native-VM search/evaluation primitives, but
replaces root-solution library entries with actual shared subprogram
abstractions:

- solved expressions are expanded back to base (S/add/var/num) ASTs;
- all subexpressions containing `a` with size >= 2 are collected across
  distinct solved tasks;
- subexpressions that occur in at least two distinct tasks are added as
  named re-usable abstractions `abs_01`, `abs_02`, ...;
- later synthesis can call those abstractions on `a` and compose their
  outputs with S/add;
- abstractions and compressed forms are persisted in an arm-local library.

No Python semantic oracle is used for candidate acceptance; candidate execution
uses the native nexus015g VM/Selector through NEXUS-120 primitives.
"""

import hashlib
import json
from pathlib import Path

import nexus015g as G
from synth120 import (
    MAX_SIZE, NODE_BUDGET, _definition, _jsonable, _tupleize,
    base_memory, evaluate_holdout, solve_task,
)


ABSTRACTION_SAMPLE_INPUTS = (0, 1, 2, 3)
ABSTRACTION_MIN_SUPPORT = 2
VM_LIMIT = 200000
VM_SECONDS = 3


def expr_size(expr):
    if not isinstance(expr, tuple):
        return 1
    kind = expr[0]
    if kind in ('var', 'num'):
        return 1
    if kind == 'call':
        return 1 + sum(expr_size(arg) for arg in expr[2])
    if kind == 'match':
        size = 1 + sum(expr_size(value) for value in expr[1])
        return size + sum(expr_size(body) for _patterns, body in expr[2])
    return 1


def contains_var(expr, name='a'):
    if not isinstance(expr, tuple):
        return False
    if expr[0] == 'var':
        return expr[1] == name
    if expr[0] == 'call':
        return any(contains_var(arg, name) for arg in expr[2])
    if expr[0] == 'match':
        return (any(contains_var(value, name) for value in expr[1])
                or any(contains_var(body, name) for _patterns, body in expr[2]))
    return False


def _call_names(expr):
    if not isinstance(expr, tuple):
        return set()
    if expr[0] == 'call':
        return {expr[1]} | set().union(*(_call_names(arg) for arg in expr[2]))
    if expr[0] == 'match':
        names = set().union(*(_call_names(value) for value in expr[1]))
        names |= set().union(*(_call_names(body) for _patterns, body in expr[2]))
        return names
    return set()


def evaluate_abstraction(name, x, mem, selector,
                         limit=VM_LIMIT, seconds=VM_SECONDS):
    """Execute one named abstraction on a literal input via the native VM."""
    try:
        result, _steps = G.VM(mem, selector, limit, seconds).run(
            ('call', name, [('num', int(x))]))
    except G.Blocked:
        return None
    return result if type(result) is int else None


def _subexpressions(expr):
    yield expr
    if not isinstance(expr, tuple):
        return
    if expr[0] == 'call':
        for arg in expr[2]:
            yield from _subexpressions(arg)
    elif expr[0] == 'match':
        for value in expr[1]:
            yield from _subexpressions(value)
        for _patterns, body in expr[2]:
            yield from _subexpressions(body)


def substitute(expr, name, replacement):
    if not isinstance(expr, tuple):
        return expr
    if expr == ('var', name):
        return replacement
    if expr[0] == 'call':
        return ('call', expr[1], [substitute(arg, name, replacement)
                                  for arg in expr[2]])
    if expr[0] == 'match':
        return (
            'match',
            [substitute(value, name, replacement) for value in expr[1]],
            [(patterns, substitute(body, name, replacement))
             for patterns, body in expr[2]],
        )
    return expr


def expand_expression(expr, library):
    """Expand all library calls in an expression back to raw base AST."""
    if not isinstance(expr, tuple):
        return expr
    if expr[0] == 'call':
        name = expr[1]
        args = [expand_expression(arg, library) for arg in expr[2]]
        if name in library:
            body = library[name]['ast']
            if len(args) != 1:
                raise ValueError(f'Unsupported library arity for {name}')
            return expand_expression(substitute(body, 'a', args[0]), library)
        return ('call', name, args)
    if expr[0] == 'match':
        return (
            'match',
            [expand_expression(value, library) for value in expr[1]],
            [(patterns, expand_expression(body, library))
             for patterns, body in expr[2]],
        )
    return expr


def learn_abstractions(library, mem, raw_solutions):
    """Add shared subexpressions (appearing in >=2 tasks) as abstractions."""
    occurrences = {}
    for task_id, raw_ast in raw_solutions.items():
        seen_here = set()
        for subexpr in _subexpressions(raw_ast):
            if expr_size(subexpr) < 2 or not contains_var(subexpr, 'a'):
                continue
            key = repr(subexpr)
            if key in seen_here:
                continue
            seen_here.add(key)
            bucket = occurrences.setdefault(key, dict(ast=subexpr, tasks=set()))
            bucket['tasks'].add(task_id)
    existing_bodies = {repr(entry['ast']) for entry in library.values()}
    added = []
    for key in sorted(occurrences,
                      key=lambda item: (expr_size(occurrences[item]['ast']), item)):
        bucket = occurrences[key]
        if len(bucket['tasks']) < ABSTRACTION_MIN_SUPPORT or key in existing_bodies:
            continue
        index = 1
        while f'abs_{index:02d}' in library or f'abs_{index:02d}' in mem:
            index += 1
        name = f'abs_{index:02d}'
        ast = bucket['ast']
        support = sorted(bucket['tasks'])
        deps = sorted(_call_names(ast) - {'S'})
        entry = dict(
            name=name,
            support_task_ids=support,
            ast=ast,
            params=['a'],
            dependencies=deps,
            source_sha256='NEXUS-121R1:abstraction',
            definition_sha256=hashlib.sha256(repr(ast).encode()).hexdigest(),
            kind='shared_subexpression',
        )
        library[name] = entry
        mem[name] = _definition(
            ['a'], ast, 'abstraction:' + ','.join(support), deps)
        existing_bodies.add(key)
        added.append(entry)
    return added


def compress_expression(expr, library):
    """Replace exact shared subexpressions with abstraction calls on `a`."""
    bodies = {repr(entry['ast']): name for name, entry in library.items()}
    def walk(node):
        key = repr(node)
        if key in bodies:
            name = bodies[key]
            return ('call', name, [('var', 'a')])
        if not isinstance(node, tuple):
            return node
        if node[0] == 'call':
            return ('call', node[1], [walk(arg) for arg in node[2]])
        if node[0] == 'match':
            return (
                'match',
                [walk(value) for value in node[1]],
                [(patterns, walk(body)) for patterns, body in node[2]],
            )
        return node
    return walk(expr)


def save_library(path, library):
    payload = dict(
        version='NEXUS-121R1',
        entries=[_jsonable(entry) for entry in library.values()],
    )
    Path(path).write_text(json.dumps(payload, indent=2, ensure_ascii=False),
                          encoding='utf-8')


def load_library(path):
    payload = json.loads(Path(path).read_text(encoding='utf-8'))
    library = {}
    mem = base_memory()
    for raw in payload.get('entries', []):
        entry = _tupleize(raw)
        if not isinstance(entry, dict) or 'name' not in entry or 'ast' not in entry:
            raise ValueError('Malformed persisted abstraction entry')
        name = entry['name']
        if name in library or name in mem:
            raise ValueError(f'Duplicate persisted abstraction name: {name}')
        actual_hash = hashlib.sha256(repr(entry['ast']).encode()).hexdigest()
        expected_hash = entry.get('definition_sha256')
        if expected_hash is not None and expected_hash != actual_hash:
            raise ValueError(f'Definition hash mismatch for persisted abstraction: {name}')
        entry['definition_sha256'] = actual_hash
        library[name] = entry
        mem[name] = _definition(
            entry.get('params', ['a']), entry['ast'],
            'reloaded:' + name, entry.get('dependencies', []))
    return library, mem
