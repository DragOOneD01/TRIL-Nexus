# NEXUS-153B implementation report

## Status

**IMPLEMENTED_NOT_RUN.** No training/inference/network run executed by coding
agent.

## Files

- `run.py` — owner runner for sealed SVAMP zero-shot baseline: checks 153A
  audit/hash/MIT LICENSE/zero exposed-50 overlap; freezes/loads 152C extractor
  and 151 slot model with hash checks; parses SVAMP.json 1000 items; runs raw
  question → predicted evidence → J1-J8 justified 151 beam candidate; reports
  correct/wrong/active abstentions/extraction validity/per-Type/raw-top; stores
  no raw third-party question text; historical lineage/core/checkpoint/access/
  native retention gates; report/archive.
- `AGENTS.md`, `README.md`, `IMPLEMENTATION_REPORT.md`.

## Guardrails / limits

No training/tuning on sealed eval; no GSM8K test access; exposed 50 diagnostic
not used for selection; no external LLM/hidden solver; no historical file
changed; `promotion = NONE`. Expected low/zero baseline is reported honestly;
real-language training (153B-1) requires separate owner approval and must not
train on SVAMP sealed eval or ASDiv/MAWPS inherited rows if SVAMP stays sealed.

## Owner command

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-153B\run.py --device cuda --out .\NEXUS-153B\runs\svamp-baseline-v1
```
