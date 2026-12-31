# NEXUS-152C implementation report

## Status

**IMPLEMENTED_NOT_RUN.** No training/inference/network/GSM8K access executed
by coding agent.

## Files

- `evidence_extractor152c.py` — evidence token vocabulary/linearization/parser,
  evidence graph reconstruction using transparent quantity extraction,
  normalized evidence comparison, isolated char-encoder/evidence-decoder
  training with dev early stop, raw-question extraction, selfcheck.
- `run.py` — owner runner: selfchecks; fresh curriculum generation (seeds
  152202 train 1400, 152203 dev 140, 152201 eval 64) disjoint from prior
  nlsynth/152B eval/gap; public question file vs evaluator gold separated;
  training/curve/checkpoint hash; extraction evaluation metrics; contrast
  candidate generation; oracle vs predicted-evidence justification evaluation;
  optional frozen 151 proposal arm filtered by predicted evidence; historical
  lineage/core/checkpoint/access/native retention gates; report/archive.
- `AGENTS.md`, `README.md`, `IMPLEMENTATION_REPORT.md`.

## Guardrails / limits

Independent training only; no GSM8K training/data; exposed 50 diagnostic
unused; official GSM8K test untouched; no external LLM/internet/hidden solver;
no weight/threshold/core changes to historical models; promotion NONE.
Raw-language missing/conflict evidence extraction and unseen sentence-pattern
generalization remain explicit limitations for future versions.

## Owner command

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-152C\run.py --device cuda --out .\NEXUS-152C\runs\raw-evidence-v1
```
