# NEXUS-121 implementation report

## Status

**IMPLEMENTED_NOT_RUN.** The coding agent prepared the order experiment and
owner command only; no execution or training was performed by the coding
agent.

## Files

| File | Responsibility |
|---|---|
| `run.py` | five acquisition-order arms, per-arm library reset/persistence, report/archive |
| `AGENTS.md`, `README.md`, `DESIGN.md` | scope, command, design |

## Reuse

- `NEXUS-120/tasks120.py` frozen 8-task oracle with visible/holdout separation.
- `NEXUS-120/synth120.py` typed grammar, native VM execution, candidate search,
  library add/save/load.
- `nexus015g.py` native formal VM/Selector read-only.

## Expected comparisons

- `simple_to_complex` should accumulate prerequisites (shift2, double, triple,
  etc.) and reuse them for later tasks.
- `complex_to_simple` may miss large tasks before their prerequisites are
  learned, showing order sensitivity.
- Multiple fixed random orders test whether a single permutation creates a
  misleading result; all permutations and orders are recorded in the manifest
  and report.

Synthetic diagnostic only; promotion remains `NONE`.
