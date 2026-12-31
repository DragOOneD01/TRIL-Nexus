# NEXUS-169-AUDIT implementation report

## Status

**IMPLEMENTED_NOT_RUN.** Read-only audit/design; no R169 implementation or
inference executed by coding agent.

## Purpose

Audit R12R1 saturation after `R12_BOUNDED_DISCOVERY_PASSED` and design a
harder independent R169 evaluation per the owner's direction: find harder
tests than R12 but continue the agreed plan. R12 was a valid controlled
protocol/retention pilot, but all 52 query items were 1.0 while hand-coded
schema and selection-only baselines were also 1.0 and remove-one experience
remained 1.0; that does not support a hard discovery claim. R169 should add
held-out compositional systematicity, ambiguity/context, multi-step and
counterfactual transfer, multiple unknown forms/noisy evidence, noise/
insufficiency, and a separate matched real-language Transformer comparison.

## Files (all new)

- `audit.py`: read-only verification of R12R1/R12-failed/Tier-4/Tier-3/
  audit168/164B/166B artifacts, 61 recorded parent hashes, saturation metrics,
  component inventory, local dataset presence/licensing hashes (no raw text
  copied), Transformer reference extraction; writes `summary.json`,
  `REPORT.md`, `DESIGN_R169_HARDER_EVAL.md`, `manifest.json`.
- `AGENTS.md`, `README.md`, `IMPLEMENTATION_REPORT.md`.

## Proposal summary (full text in DESIGN_R169_HARDER_EVAL.md)

- Harder synthetic categories with held-out splits and mandatory controls;
- separate matched real-language arm using existing ASDiv/MAWPS salted split,
  observed SVAMP and exposed-50; official GSM8K test sealed; no training on
  SVAMP/exposed-50;
- Transformer 164B/166B references read-only, compared only in their own
  matched arms with identical items/splits; no head-to-head claim before run;
- frozen baselines/ablations/cold reload/retention, per-category metrics,
  saturation stop criterion (if all categories saturate for baselines too,
  classify suite as too easy), sealed exam, `promotion=NONE`.

## Limits

Read-only audit/design only; no R169 implementation; no training/inference/
network/raw corpus text; proposal requires owner approval; promotion NONE.

## Owner command

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-169-AUDIT\audit.py --out .\NEXUS-169-AUDIT\runs\audit-v1
```
