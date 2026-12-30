# NEXUS-131 implementation report

## Status

**IMPLEMENTED_NOT_RUN.** The coding agent prepared probes, component
diagnostic runner, documentation and owner command only; no execution or
training was performed by the coding agent.

## Files

| File | Responsibility |
|---|---|
| `probes131.py` | fresh in-contract probes and contrastive pairs |
| `run.py` | frozen checkpoint loading, parser/reverse/roundtrip diagnostics, error attribution, report/archive |
| `AGENTS.md`, `README.md`, `DESIGN.md` | scope, command and design |

## Reuse

- NEXUS-118 `dynamic118.py` parser variants read-only.
- NEXUS-116R1 `realizer116.py` greedy/beam composed realization read-only.
- NEXUS-115 `model115.py`, NEXUS-114 `epistemic114.py` mismatch, NEXUS-113
  `corpus113.py` contract templates read-only.

## Guardrails

- no training, no checkpoint modification;
- no loss/gradient evidence;
- gold scoring-only;
- no HRL substitution for language components;
- promotion `NONE`.
