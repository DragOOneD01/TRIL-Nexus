# NEXUS-125 implementation report

## Status

**IMPLEMENTED_NOT_RUN.** The coding agent prepared source, HRL Frontier
adapter, task oracle, documentation and owner command only; no execution or
training was performed by the coding agent.

## Files

| File | Responsibility |
|---|---|
| `tasks125.py` | frozen seed tasks, selection targets and independent transfer tasks |
| `frontier125.py` | frozen HRL Frontier wrapper and utility-contract graph selection |
| `run.py` | seed/candidate reuse, utility profiles, HRL selection, commit/abstain, ablation, transfer suite, report/archive |
| `AGENTS.md`, `README.md`, `DESIGN.md` | scope, run command and design |

## Reuse

- `NEXUS-124/run.py` and `NEXUS-124/tasks124.py` read-only seed acquisition,
  candidate pool, candidate testing and persistence helpers.
- `NEXUS-120/synth120.py` read-only whole-root library/search primitives.
- `nexus039_frontier_core.py` read-only frozen HRL Frontier wrapper
  (`FrozenFrontierEngine`, R7/R006 checkpoints).
- `nexus015g.py` native formal VM.

## What is new

- optional frozen HRL Frontier device/checkpoint/seed configuration;
- decision-time utility profiles with explicit observable fields;
- contract graph encoding utility ranks and frozen HRL Frontier distance
  selection with no Python fallback;
- three strategic-multiplicity cases plus single-candidate control and
  no-hypothesis abstention;
- independent transfer suite hidden from selection;
- detailed HRL graph/distances, utility profile, ablation, cost and persistence
  reporting.

No new parameters, no weight updates, no parallel cognitive engine, no HRL
replacement; promotion remains `NONE`.
