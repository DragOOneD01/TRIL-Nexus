# NEXUS-121R2 implementation report

## Status

**IMPLEMENTED_NOT_RUN.** The coding agent prepared the fix, documentation and
owner command only; no execution or training was performed by the coding agent.

## Failure being fixed

NEXUS-121R1 failed at reload with:

```text
ValueError: Definition hash mismatch for persisted abstraction: abs_01
```

`learn_abstractions` hashed `repr(ast)` while call arguments were lists; JSON
reload via `_tupleize` normalized inner lists to tuples, so `repr` changed
despite identical AST semantics. The failed R1 run under
`NEXUS-121R1/runs/abstraction-v1` remains preserved and read-only.

## Fix

- New `synth121r2.py` defines `ast_to_plain` and `ast_hash`, hashing canonical
  JSON AST values with sorted keys; tuple/list differences disappear.
- New `learn_abstractions` records canonical hashes; new `save_library` writes
  version `NEXUS-121R2`; new `load_library` checks version, unique `abs_*`
  names, canonical hash, and rebuilds native VM memory.
- `run.py` reuses NEXUS-121R1 abstraction helpers (`expr_size`, `contains_var`,
  subexpression traversal, expand/compress/evaluate) and frozen NEXUS-120
  tasks/synthesis primitives read-only.
- Persistence checks now verify canonical hashes, pre/post-reload abstraction
  outputs on `0,1,2,3`, and solved/raw/compressed visible+holdout results.

## Files

| File | Responsibility |
|---|---|
| `synth121r2.py` | canonical AST hash, abstraction learning, versioned save/load |
| `run.py` | five order arms, per-arm library reset/growth, canonical persistence checks, report/archive |
| `AGENTS.md`, `README.md`, `DESIGN.md` | scope, run command, design |

## Expected comparisons

Same as NEXUS-121R1: `simple_to_complex` should accumulate shared abstractions
and reuse them; `complex_to_simple` may fail early before supporting
abstractions exist; random orders test prerequisite availability.

Bounded synthetic diagnostic only; promotion remains `NONE`.
