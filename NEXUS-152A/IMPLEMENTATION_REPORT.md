# NEXUS-152A implementation report

## Status

**IMPLEMENTED_NOT_RUN.** Static read-only inventory/design; no training,
inference, network, GSM8K access, weight/threshold/core modifications.

## Files

- `inventory152a.py` — read-only AST/text/hash scanner for candidate TRIL
  interfaces and NEXUS-151 runtime competence markers; checks design docs and
  prior 151A audit linkage; writes fresh `summary.json`,
  `interface-inventory.json`, `REPORT.md` under `NEXUS-152A/runs`.
- `SEMANTIC_GROUNDING_DESIGN.md` — evidence graph schema, J1–J8 semantic
  justification predicates, three separated layers (proposal / justification /
  execution), audit-before-reuse map, René external-track limits.
- `EVAL_PROTOCOL.md` — fresh unobserved independent eval requirements,
  contrast set of structurally valid/executable but semantically unjustified
  candidates, evidence-gap probes, metrics and preregistered gates, exposed-50
  regression-only rule.
- `RENE_REVIEW.md` — read-only summary of René Phase 6–9 findings/limits and
  what TRIL can use or offer.
- `AGENTS.md`, `README.md`, `IMPLEMENTATION_REPORT.md`.

## Guardrails

No model changes, no threshold tuning, no hidden solver, no external LLM,
no GSM8K training/test access; previous versions/runs immutable;
`promotion = NONE`; NEXUS-152B pilot requires separate approval.

## Owner command

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-152A\inventory152a.py --out .\NEXUS-152A\runs\inventory-v1
```
