# NEXUS-129 implementation report

## Status

**IMPLEMENTED_NOT_RUN.** The coding agent prepared fresh probes, mask
ablations, evaluation runner, documentation and owner command only; no
execution or training was performed by the coding agent.

## Files

| File | Responsibility |
|---|---|
| `probes129.py` | fresh in-contract probes and contrastive pairs |
| `masks129.py` | extended variants and causal mask ablations over NEXUS-118 helpers |
| `run.py` | independent frozen checkpoint evaluation, pair/results aggregation, report/archive |
| `AGENTS.md`, `README.md`, `DESIGN.md` | scope, command and design |

## Reuse

- `NEXUS-118/dynamic118.py` read-only mask/encoder helpers.
- `NEXUS-118R1/run.py` read-only checkpoint path/loader pattern.
- `NEXUS-113/corpus113.py` contract templates/row builder read-only.
- `NEXUS-115`/`NEXUS-116R1` frozen checkpoints and integrity sidecars.

## Not included by design

- pair_invariance repair/ablation;
- out-of-contract semantics (category, tense, multi-relation, ambiguity);
- HRL integration or deferred interpretation recovery;
- training or promotion.

Promotion remains `NONE`.
