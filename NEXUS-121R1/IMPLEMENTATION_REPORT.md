# NEXUS-121R1 implementation report

## Status

**IMPLEMENTED_NOT_RUN.** The coding agent prepared source, abstraction library,
persistence checks, documentation and owner command only; no execution or
training was performed by the coding agent.

## Files

| File | Responsibility |
|---|---|
| `synth121r1.py` | shared-subexpression extraction, expansion/compression, native abstraction execution, library save/load with hash checks |
| `run.py` | five acquisition-order arms, per-arm library reset/growth, persistence checks, report/archive |
| `AGENTS.md`, `README.md`, `DESIGN.md` | scope, run command and design |

## Reuse

- `NEXUS-120/tasks120.py` frozen 8-task oracle with visible/holdout separation.
- `NEXUS-120/synth120.py` typed grammar, native VM execution, candidate search
  and `base_memory`/`evaluate_holdout`/`solve_task`.
- `nexus015g.py` native formal VM/Selector read-only.
- `NEXUS-121` order definitions, seeds and frozen baselines are not modified;
  this version defines the same orders locally and reuses only the frozen
  NEXUS-120 primitives directly.

## What is new

- Abstractions are shared base subexpressions appearing in at least two
  distinct solved tasks, not whole solved task roots stored unconditionally.
- `abs_NN(a)` is applied only to `a` and can be composed with `S`/`add` in later
  tasks.
- Each solved solution is expanded to base AST for abstraction mining and also
  compressed with the current library for inspection.
- Persistence checks compare definition hashes, pre/post-reload abstraction
  outputs, and solved/raw/compressed expression results on visible and holdout
  examples.

## Expected comparisons

- `simple_to_complex` should accumulate shared abstractions early and reuse
  them in later tasks.
- `complex_to_simple` may fail early before supporting abstractions exist.
- Random orders test whether prerequisite availability, not merely simple vs
  complex labels, drives later synthesis.

Bounded synthetic diagnostic only; promotion remains `NONE`.
