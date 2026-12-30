"""NEXUS-121R2 abstraction-library synthesis helpers.

NEXUS-121R1 failed its persistence check because definition hashes were built
from ``repr(ast)`` while JSON reload normalizes inner argument lists to tuples.
This version keeps the same abstraction-learning behavior but hashes a
canonical JSON form of the AST that is invariant across the tuple/list
representation change.

All execution and candidate acceptance remain in the native nexus015g VM.
No neural weights, no external LLM, no hidden Python answer oracle.
"""

import hashlib
import json
from pathlib import Path

from synth120 import _definition, _jsonable, _tupleize, base_memory
from synth121r1 import (
    ABSTRACTION_MIN_SUPPORT, ABSTRACTION_SAMPLE_INPUTS,
    _call_names, _subexpressions, compress_expression, contains_var,
    evaluate_abstraction, expand_expression, expr_size,
)


VERSION = 'NEXUS-121R2'
VM_LIMIT = 200000
VM_SECONDS = 3


def ast_to_plain(value):
    """Convert an AST to plain JSON values (tuples and lists both become lists)."""
    if isinstance(value, (tuple, list)):
        return [ast_to_plain(item) for item in value]
    if isinstance(value, dict):
        return {str(key): ast_to_plain(item) for key, item in value.items()}
    return value


def ast_hash(ast):
    """Stable SHA-256 over canonical AST structure, independent of tuple/list."""
    payload = json.dumps(
        ast_to_plain(ast), ensure_ascii=False, sort_keys=True,
        separators=(',', ':'))
    return hashlib.sha256(payload.encode('utf-8')).hexdigest()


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
    existing_bodies = {ast_hash(entry['ast']) for entry in library.values()}
    added = []
    for key in sorted(occurrences,
                      key=lambda item: (expr_size(occurrences[item]['ast']), item)):
        bucket = occurrences[key]
        ast = bucket['ast']
        digest = ast_hash(ast)
        if len(bucket['tasks']) < ABSTRACTION_MIN_SUPPORT or digest in existing_bodies:
            continue
        index = 1
        while f'abs_{index:02d}' in library or f'abs_{index:02d}' in mem:
            index += 1
        name = f'abs_{index:02d}'
        support = sorted(bucket['tasks'])
        deps = sorted(_call_names(ast) - {'S'})
        entry = dict(
            name=name,
            support_task_ids=support,
            ast=ast,
            params=['a'],
            dependencies=deps,
            source_sha256='NEXUS-121R2:abstraction',
            definition_sha256=digest,
            kind='shared_subexpression',
        )
        library[name] = entry
        mem[name] = _definition(
            ['a'], ast, 'abstraction:' + ','.join(support), deps)
        existing_bodies.add(digest)
        added.append(entry)
    return added


def save_library(path, library):
    payload = dict(
        version=VERSION,
        entries=[_jsonable(entry) for entry in library.values()],
    )
    Path(path).write_text(json.dumps(payload, indent=2, ensure_ascii=False),
                          encoding='utf-8')


def load_library(path):
    payload = json.loads(Path(path).read_text(encoding='utf-8'))
    if payload.get('version') != VERSION:
        raise ValueError('Unsupported persisted library version')
    library = {}
    mem = base_memory()
    for raw in payload.get('entries', []):
        entry = _tupleize(raw)
        if not isinstance(entry, dict) or 'name' not in entry or 'ast' not in entry:
            raise ValueError('Malformed persisted abstraction entry')
        name = entry['name']
        if not isinstance(name, str) or not name.startswith('abs_'):
            raise ValueError(f'Invalid persisted abstraction name: {name!r}')
        if name in library or name in mem:
            raise ValueError(f'Duplicate persisted abstraction name: {name}')
        actual_hash = ast_hash(entry['ast'])
        expected_hash = entry.get('definition_sha256')
        if expected_hash != actual_hash:
            raise ValueError(f'Definition hash mismatch for persisted abstraction: {name}')
        entry['definition_sha256'] = actual_hash
        library[name] = entry
        mem[name] = _definition(
            entry.get('params', ['a']), entry['ast'],
            'reloaded:' + name, entry.get('dependencies', []))
    return library, mem
