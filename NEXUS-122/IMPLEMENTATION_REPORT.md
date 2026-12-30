# NEXUS-122 implementation report

## Status

**IMPLEMENTED_NOT_RUN.** The coding agent prepared source, frozen task oracle,
whole-root library experiment, persistence checks, documentation and owner
command only; no execution or training was performed by the coding agent.

## Files

| File | Responsibility |
|---|---|
| `tasks122.py` | frozen 16-task affine oracle with visible/holdout separation |
| `run.py` | seven acquisition-order arms, per-arm whole-root library reset/growth, persistence checks, report/archive |
| `AGENTS.md`, `README.md`, `DESIGN.md` | scope, run command and design |

## Reuse

- `NEXUS-120/synth120.py`: typed grammar, native VM execution, candidate
  search, whole-root library `add_library_entry`, save/load and holdout
  evaluation — read-only.
- `nexus015g.py`: native formal VM and selector — read-only.
- NEXUS-121 order protocol/provenance hash recorded in the manifest; its files
  and the failed/alternative NEXUS-121R1/R2 branches remain untouched.

## What is new

- 16 affine tasks extending the 8-task NEXUS-120/121 suite: added `shift4`,
  `double_plus_five`, `five_x`, `quadruple_plus_one`, `quadruple_plus_two`,
  `six_x`, `eight_x`, `five_x_plus_one`.
- Five random permutations instead of three, all fixed seeds.
- Persistence checks include whole-root library entry outputs before/after
  reload as well as solved-task visible/holdout reproduction.
- Report lists learned whole-root procedures per arm and whether each entry
  reused earlier library procedures.

## Expected comparisons

- `simple_to_complex` should accumulate prerequisite procedures and solve all
  16 tasks with fewer search nodes than reversed order.
- `complex_to_simple` may fail on composite tasks before prerequisites exist.
- Random orders should vary with prerequisite availability, not merely with the
  simple/complex label.

Bounded synthetic diagnostic only; promotion remains `NONE`.
