# NEXUS-123 implementation report

## Status

**IMPLEMENTED_NOT_RUN.** The coding agent prepared source, deferred recovery
protocol, documentation and owner command only; no execution or training was
performed by the coding agent.

## Files

| File | Responsibility |
|---|---|
| `run.py` | two-phase initial acquisition + deferred recovery, per-arm library reset/growth, retry cost/trace, persistence, report/archive |
| `AGENTS.md`, `README.md`, `DESIGN.md` | scope, run command and design |

## Reuse

- `NEXUS-120/synth120.py`: typed grammar, native VM search/verification,
  whole-root `add_library_entry`, save/load and holdout evaluation — read-only.
- `NEXUS-122/tasks122.py`: frozen 16-task oracle with visible/holdout split —
  read-only.
- `NEXUS-122/run.py`: reference for the seven order definitions and seeds —
  read-only provenance, not modified.
- `nexus015g.py`: native formal VM and selector — read-only.

## What is new

- explicit pending list of failed tasks after phase 1;
- deterministic recovery sweeps after library changes, stopping at fixpoint or
  max sweep cap;
- separate initial/recovery/total node and time accounting;
- per-task attempt counts and recovery attempt trace;
- final solved/holdout, rebuilt library and persistence checks including entry
  sample outputs before/after reload.

No changes to NEXUS-122 or earlier versions; promotion remains `NONE`.
