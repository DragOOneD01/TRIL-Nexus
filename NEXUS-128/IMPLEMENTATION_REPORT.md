# NEXUS-128 implementation report

## Status

**IMPLEMENTED_NOT_RUN.** The coding agent prepared source, fresh transfer
suite, documentation and owner command only; no execution or training was
performed by the coding agent.

## Files

| File | Responsibility |
|---|---|
| `tasks128.py` | fresh independent transfer tasks |
| `relational128.py` | candidate-local C-anchor → own B-goal graphs, HRL evaluation, BFS audit witness |
| `run.py` | seed/structural reuse, local selection, retry/ablation/fresh transfer, report/archive |
| `AGENTS.md`, `README.md`, `DESIGN.md` | scope, command and design |

## Reuse

- `NEXUS-124/run.py` seed/candidate/persistence primitives read-only.
- `NEXUS-125/tasks125.py` selection cases/seed tasks read-only.
- `NEXUS-126/structural126.py`, `NEXUS-126/frontier126.py` unchanged
  estimator/frozen HRL wrapper.
- `NEXUS-127/relational127.py` public behavior leaf/relation helper.
- `nexus039_frontier_core.py` frozen R7/R006 wrapper.

## What is new

- candidate-local anchor→goal graphs remove common-anchor upward domination;
- HRL multi-hop reachability counts own B goals;
- direct-edge/BFS audit-only witnesses;
- fresh transfer suite not used in prior versions.

No new parameters, no weight updates, no external LLM; promotion `NONE`.
