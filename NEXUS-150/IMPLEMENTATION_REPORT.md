# NEXUS-150 implementation report

## Status

**IMPLEMENTED_NOT_RUN.** No training/inference/network executed by coding agent.

## What this version adds

- `chain150.py` — independent five-quantity, three-operation planning
  curriculum `sub(mul(add(a,b),c), add(d,e))`; 160 train / 28 dev / 24 fresh
  transfer probe / 12 exploratory unseen-wording stress; new owners/items,
  two train wording variants, 5 distinct quantities per row, disjoint from all
  prior curricula, no GSM8K data.
- `planner150.py` — stepwise working-memory executor with trace, per-step
  failure checks, rollback, native arithmetic cross-check, ranked candidate
  recovery, planner failure diagnosis, selfcheck (chain, div0 rollback,
  recovery, diagnosis).
- `charmodel150.py` — read-only load of frozen NEXUS-149FR1 char checkpoint;
  continuation training with replay into isolated checkpoint; beam candidate
  generation; fail-closed runtime guards → beam → verification → stepwise
  planner/recovery → calibrated confidence threshold; per-case planner trace
  and rollback/recovery observability.
- `run.py` — owner runner: selfchecks, parent hash fail-closed, curriculum
  manifests/gold separation, known-vocab/five-quantity/unseen-signature/
  verification-clean/conflict-clean gates, before chain probe + retention
  baselines, continuation training + curve, dev-only confidence calibration,
  after chain probe + retention + stress probe, frozen 148B GSM8K diagnostic,
  8 must-abstain discipline probes, historical core/sidecar/access/native
  retention gates, report/archive.
- `AGENTS.md`, `README.md`, `IMPLEMENTATION_REPORT.md`.

## Guardrails

No GSM8K training/fitting; no benchmark-specific rules/parser/lookup/hidden
solver; official GSM8K test untouched; no external LLM; historical artifacts
read-only; new isolated checkpoint; `promotion = NONE`; honest reporting of
planner recovery, stress-probe limits, retention, GSM8K abstention/wrong
answers and semantic verification limits.

## Owner command

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-150\run.py --device cuda --out .\NEXUS-150\runs\planning-v1
```
