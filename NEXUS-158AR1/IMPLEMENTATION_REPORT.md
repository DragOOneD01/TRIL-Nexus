# NEXUS-158AR1 implementation report

## Status

**IMPLEMENTED_NOT_RUN.** No training/inference executed by coding agent.

## Bug fixed

NEXUS-158A failed at startup before training:
`RuntimeError: calibration selfcheck failed ... 'fallback_abstains_all': False`
because the selfcheck fallback fixture was `rows[:1]` (correct row at
confidence 0.9) plus one wrong row; at `min_precision=0.99`, threshold 0.9 gave
1 correct / 0 wrong = precision 1.0, so a feasible threshold existed and the
fallback branch was not exercised. R1 copies all 158A files into
`NEXUS-158AR1`, changes the fallback fixture to two wrong rows only, updates
version/folder provenance assertions to `NEXUS-158AR1`, and requires a fresh
output folder. Calibration/run logic unchanged; failed 158A run preserved.

## Files

- `audit158a.py`: read-only distribution audit synthetic 151 vs real
  ASDiv/MAWPS vs observed SVAMP; selfcheck.
- `calibration158a.py`: dev-only precision-target threshold calibration
  (default min_precision=0.85, maximize accepted correct, fallback abstain-all).
- `run.py`: fresh salt NEXUS-158A split; train-only tokenizer min_freq=1;
  classical recipe direct slot model; pre-René 151 runtime; full training logs
  in report/summary; sealed/exposed-50/SVAMP evaluation; integrity gates.
- `AGENTS.md`, `README.md`, `IMPLEMENTATION_REPORT.md`.

## Limits

SVAMP audit/regression only; no SVAMP/GSM8K training; official test sealed;
new salted split internal held-out; license ack required; `promotion = NONE`.

## Owner command

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-158AR1\run.py --device cuda --license-ack --out .\NEXUS-158AR1\runs\real-teacher-v1
```
