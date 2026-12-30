# NEXUS-127 implementation report

## Status

**IMPLEMENTED_NOT_RUN.** The coding agent prepared relational graph source,
fresh transfer suite, documentation and owner command only; no execution or
training was performed by the coding agent.

## Files

| File | Responsibility |
|---|---|
| `tasks127.py` | fresh independent transfer tasks |
| `relational127.py` | public behavior relation edges, HRL multi-hop graph evaluation, audit witnesses |
| `run.py` | seed/candidate reuse, C-anchor relational selection, retry/ablation/fresh transfer, report/archive |
| `AGENTS.md`, `README.md`, `DESIGN.md` | scope, command and design |

## Reuse

- `NEXUS-124/run.py` read-only seed/candidate/persistence primitives.
- `NEXUS-125/tasks125.py` read-only selection cases/seed tasks.
- `NEXUS-126/structural126.py` unchanged structural evidence estimator.
- `NEXUS-126/frontier126.py` frozen HRL Frontier wrapper/config.
- `nexus039_frontier_core.py` frozen R7/R006 checkpoints wrapper.

## What is new

- common C-anchor goal universe;
- actual public-probe one-step behavior relation edges;
- HRL multi-hop reachability selection not equivalent to direct edge counting;
- audit-only direct-edge and BFS witnesses;
- fresh transfer suite not used before;
- permutation stability check for multi-candidate graphs.

No new parameters, no weight updates, no external LLM; promotion `NONE`.
