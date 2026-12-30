# NEXUS-126R1 implementation report

## Status

**IMPLEMENTED_NOT_RUN.** The coding agent prepared the audit controls,
historical read-only evaluation and owner command only; no execution or
training was performed by the coding agent.

## Files

| File | Responsibility |
|---|---|
| `audit126r1.py` | HRL direct-graph evaluation, deterministic-edge witness, permutation/duplicate/removal/multi-hop/contradiction probes |
| `run.py` | seed/evidence reuse, actual graph audit, controls, historical NEXUS-125 fresh-transfer evaluation, report/archive |
| `AGENTS.md`, `README.md`, `DESIGN.md` | scope, run command and design |

## Constraints

- no training, no checkpoint modification, no structural-estimator change;
- deterministic direct-edge witness is audit-only, never production fallback;
- NEXUS-126 artifacts unchanged (including its documented small report-key bug);
- NEXUS-125 selections are re-evaluated read-only, ranking not recomputed;
- frozen HRL Frontier R7/R006 remains the audited mechanism; promotion `NONE`.
