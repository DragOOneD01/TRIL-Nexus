# NEXUS-126 implementation report

## Status

**IMPLEMENTED_NOT_RUN.** The coding agent prepared source, structural evidence
module, HRL Frontier reachability adapter, fresh transfer suite,
documentation and owner command only; no execution or training was performed
by the coding agent.

## Files

| File | Responsibility |
|---|---|
| `tasks126.py` | fresh independent transfer tasks |
| `structural126.py` | bounded public-probe behavior enumeration, B/C evidence |
| `frontier126.py` | HRL Frontier reachability batches over candidate→evidence graphs, no Python ranking/fallback |
| `run.py` | seed/candidate reuse, structural evidence cache, arms B/C/D, HRL selection, commit/abstain, ablation, fresh transfer, report/archive |
| `AGENTS.md`, `README.md`, `DESIGN.md` | scope, command and design |

## Reuse

- `NEXUS-124/run.py`, `NEXUS-124/tasks124.py` read-only seed/candidate/evidence
  and persistence helpers.
- `NEXUS-125/tasks125.py` read-only selection cases/seed tasks.
- `NEXUS-120/synth120.py` and `nexus015g.py` native VM/search primitives.
- `nexus039_frontier_core.py` frozen HRL Frontier wrapper.

## What is new compared with NEXUS-125

- no Python utility key, no candidate sort, no path-length rank encoding;
- structural evidence B/C/D computed from bounded public probe behavior space;
- HRL Frontier predicts reachability for every candidate/evidence pair;
- maximum HRL reachable evidence count selects; ties/no reach → no commit;
- fresh transfer suite, never visible to selection;
- structural enumeration cost reported separately and included in audit trail.

No new parameters, no weight updates, no external LLM; promotion remains
`NONE`.
