# NEXUS-149B implementation report

## Status

**IMPLEMENTED_NOT_RUN.** No model/training/network/benchmark data execution.

## Files

- `math_runtime149b.py` — extended versioned exact arithmetic extension with
  add/sub/mul/div/frac_of/multi-step and fail-closed selfchecks.
- `curriculum149b.py` — independent general math word-problem curriculum
  (add/sub/mul/div/fractions/units/multi-step), deterministic 140/42/70 splits,
  unique hashes, not derived from GSM8K.
- `run.py` — runs foundation selfchecks, persists curriculum (questions and
  evaluator targets separated), zero-shot probes frozen NEXUS-136R4 on
  curriculum exam, integrity/checkpoint gates, reports/archive.
- `AGENTS.md`, `README.md`, `IMPLEMENTATION_REPORT.md`.

## Guardrails

No training yet (149C); no GSM8K access/fitting; no external LLM; no hardcoded
benchmark answers; historical artifacts read-only; `promotion = NONE`.

## Owner command

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-149B\run.py --device cuda --out .\NEXUS-149B\runs\foundation-v1
```
