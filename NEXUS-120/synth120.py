"""NEXUS-120 bounded typed synthesis + procedure library learning.

The search enumerates a small typed expression grammar over the existing
native formal VM (`nexus015g`): the base primitive `S` (successor), an
addition prelude (`add`, defined as a native recursive AST), small integer
constants and the variable `a`. Candidates are executed and verified by the
native VM; no Python semantic oracle is used for candidate acceptance.

A `library` arm can reuse verified unary procedures learned from previous
tasks as library calls. The `no_library` arm searches from the base grammar
only. This is a bounded synthetic research experiment, not general program
synthesis.
"""

import hashlib
import json
from pathlib import Path
import time

import nexus015g as G


MAX_SIZE = 5
NODE_BUDGET = 150000
VM_LIMIT = 200000
VM_SECONDS = 3


def _definition(params, ast, origin, dependencies=()):
    return dict(
        params=list(params),
        ast=ast,
        dependencies=list(dependencies),
        source_sha256='NEXUS-120:+' + origin,
        definition_sha256=hashlib.sha256(repr(ast).encode()).hexdigest(),
    )


def base_memory():
    """Native VM memory containing only the supplied addition prelude."""
    add_ast = (
        'match',
        [('var', 'n')],
        [
            ([('num', 0)], ('var', 'm')),
            ([('succ', ('bind', 'k'))],
             ('call', 'S', [('call', 'add', [('var', 'k'), ('var', 'm')])])),
        ],
    )
    return {
        'add': _definition(['n', 'm'], add_ast, 'prelude'),
    }


def _call_names(expr):
    if not isinstance(expr, tuple):
        return set()
    if expr[0] == 'call':
        return {expr[1]} | set().union(*(_call_names(arg) for arg in expr[2]))
    if expr[0] == 'match':
        names = set().union(*(_call_names(v) for v in expr[1]))
        names |= set().union(*(_call_names(branch[1]) for branch in expr[2]))
        return names
    return set()


def _eval_expr(expr, x, mem, selector):
    """Execute one candidate via the native VM on a single input."""
    local_mem = dict(mem)
    local_mem['candidate'] = _definition(
        ['a'], expr, 'candidate', sorted(_call_names(expr) - {'S', 'add'}))
    try:
        value, _steps = G.VM(local_mem, selector, VM_LIMIT, VM_SECONDS).run(
            ('call', 'candidate', [('num', int(x))]))
    except G.Blocked:
        return None
    return value if type(value) is int else None


def _matches(expr, examples, mem, selector):
    for x, y in examples:
        value = _eval_expr(expr, x, mem, selector)
        if value is None or value != int(y):
            return False
    return True


def _expressions_by_size(library_names, max_size=MAX_SIZE):
    """Typed unary expression grammar over variable `a`.

    Library entries are admitted only as applications to the input variable
    `a` (a bounded library-use grammar); their outputs may be composed with
    S and add. This keeps search finite and reports the limitation honestly.
    """
    by_size = {
        1: [('var', 'a'), ('num', 0), ('num', 1), ('num', 2)],
    }
    for name in library_names:
        by_size[1].append(('call', name, [('var', 'a')]))
    for size in range(2, max_size + 1):
        current = []
        for child in by_size.get(size - 1, []):
            current.append(('call', 'S', [child]))
        for left_size in range(1, size - 1):
            right_size = size - 1 - left_size
            if left_size not in by_size or right_size not in by_size:
                continue
            for left in by_size[left_size]:
                for right in by_size[right_size]:
                    current.append(('call', 'add', [left, right]))
        by_size[size] = current
    return by_size


def solve_task(visible_examples, library_names, mem, selector,
               max_size=MAX_SIZE, node_budget=NODE_BUDGET):
    """Search base + library grammar; return first candidate matching visible examples."""
    start = time.perf_counter()
    nodes = 0
    by_size = _expressions_by_size(library_names, max_size)
    for size in range(1, max_size + 1):
        for expr in by_size.get(size, []):
            nodes += 1
            if nodes > node_budget:
                return dict(
                    found=False, reason='node_budget_exhausted', nodes=nodes,
                    ast=None, size=None, seconds=time.perf_counter() - start,
                    used_library=False)
            if _matches(expr, visible_examples, mem, selector):
                used_library = bool(_call_names(expr) & set(library_names))
                return dict(
                    found=True, reason='consistent_with_visible_examples',
                    nodes=nodes, ast=expr, size=size,
                    seconds=time.perf_counter() - start,
                    used_library=used_library)
    return dict(
        found=False, reason='no_expression_within_size_limit', nodes=nodes,
        ast=None, size=None, seconds=time.perf_counter() - start,
        used_library=False)


def evaluate_holdout(expr, holdout_examples, mem, selector):
    if expr is None:
        return dict(correct=0, total=len(holdout_examples), results=[])
    results = []
    correct = 0
    for x, expected in holdout_examples:
        value = _eval_expr(expr, x, mem, selector)
        ok = value is not None and value == int(expected)
        results.append(dict(x=x, expected=expected, got=value, correct=ok))
        correct += int(ok)
    return dict(correct=correct, total=len(holdout_examples), results=results)


def add_library_entry(library, mem, task_id, expr, used_library):
    name = f'learned_{task_id}'
    base_name = name
    suffix = 2
    while name in mem or name in library:
        name = f'{base_name}_{suffix}'
        suffix += 1
    deps = sorted(_call_names(expr) - {'S', 'add'})
    definition = _definition(
        ['a'], expr, f'learned:{task_id}',
        sorted(deps + ['add'] if 'add' in _call_names(expr) else deps))
    library[name] = dict(
        name=name,
        task_id=task_id,
        ast=expr,
        params=['a'],
        dependencies=definition['dependencies'],
        source_sha256=definition['source_sha256'],
        definition_sha256=definition['definition_sha256'],
        used_previous_library=bool(used_library),
    )
    mem[name] = definition
    return name


def _jsonable(value):
    if isinstance(value, tuple):
        return [_jsonable(item) for item in value]
    if isinstance(value, list):
        return [_jsonable(item) for item in value]
    if isinstance(value, dict):
        return {key: _jsonable(item) for key, item in value.items()}
    return value


def _tupleize(value):
    if isinstance(value, dict):
        return {key: _tupleize(item) for key, item in value.items()}
    if isinstance(value, list):
        return tuple(_tupleize(item) for item in value)
    return value


def save_library(path, library):
    payload = dict(version='NEXUS-120', entries=[
        _jsonable(entry) for entry in library.values()
    ])
    Path(path).write_text(json.dumps(payload, indent=2, ensure_ascii=False),
                          encoding='utf-8')


def load_library(path):
    payload = json.loads(Path(path).read_text(encoding='utf-8'))
    library = {}
    mem = base_memory()
    for raw in payload.get('entries', []):
        entry = _tupleize(raw)
        if not isinstance(entry, dict) or 'name' not in entry or 'ast' not in entry:
            raise ValueError('Malformed persisted library entry')
        name = entry['name']
        library[name] = entry
        mem[name] = _definition(
            entry.get('params', ['a']), entry['ast'],
            f"reloaded:{entry.get('task_id', 'unknown')}",
            entry.get('dependencies', []))
    return library, mem
