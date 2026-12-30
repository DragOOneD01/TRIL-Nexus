# NEXUS-149D implementation report

## Status

**IMPLEMENTED_NOT_RUN.** No training/inference/network executed by coding agent.

## What this version adds

- `active_abstention149d.py` — active/passive abstention schema derived only
  from observable runtime failure cues; multiple missing-competency candidates;
  advisory Academy objective; selfcheck included. Never reads gold labels.
- `paraphrase149d.py` — independent general division-sharing paraphrase
  curriculum (new wording not in base 149B/149C vocabulary): Academy train 120,
  Academy dev 28, fresh transfer probe 24; probe excluded from Academy
  train/dev; deterministic unique hashes; not derived from GSM8K.
- `math_model149d.py` — loads frozen 149CR3 parent checkpoint read-only,
  verifies hash, extends vocabulary preserving old rows/parameters, copies all
  non-vocab parameters, trains new isolated checkpoint with base replay and dev
  early stop; fail-closed runtime route (empty question, unseen vocabulary,
  missing quantities → abstain before generation; parse/execution issues →
  abstain) + active diagnosis; evaluation helpers.
- `run.py` — owner runner: parent hash fail-closed, curriculum manifests/
  evaluator gold separated, before transfer/base exam, objective formulation,
  Academy training, after transfer/base exam, frozen 148B GSM8K diagnostic,
  must-abstain discipline probes, historical core/sidecar/access/retention
  gates, report/archive, training curve CSV+SVG.
- `AGENTS.md`, `README.md`, `IMPLEMENTATION_REPORT.md`.

## Guardrails

No GSM8K training/fitting; no benchmark-specific rules/parser/lookup/hidden
solver; official GSM8K test untouched; no external LLM; historical artifacts
read-only; new checkpoint isolated; `promotion = NONE`; honest reporting of
active/passive abstentions, wrong answers and regressions.

## Owner command

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-149D\run.py --device cuda --out .\NEXUS-149D\runs\academy-loop-v1
```
