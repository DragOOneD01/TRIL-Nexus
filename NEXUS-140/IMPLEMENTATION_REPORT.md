# NEXUS-140 implementation report

## Status

**IMPLEMENTED_NOT_RUN.** Coding agent prepared source/docs only; no training,
inference, cold reload, native gate or evaluation was executed.

## Files in `NEXUS-140`

- `probes140.py` — 16 base episodes (8 noisy, 8 multi-definition), 7
  fail-closed negative episodes, 16 chain episodes, 12 composition probes.
- `binding140.py` — `means`-anchored definition extraction, multi-definition
  selection, fail-closed alternatives, conflict detection, transitive alias
  resolution; reuses `NEXUS-139/binding139.py` read-only.
- `inventory140.py` — Step A wrapper over `NEXUS-139/inventory139.py`.
- `run.py` — Steps A/B/C + cold reload + checkpoint/access/retention gates.
- `AGENTS.md`, `README.md`, `DESIGN.md`, `IMPLEMENTATION_REPORT.md`.

## Guardrails

- Direct-frozen NEXUS-136R4 step-2048 checkpoint used read-only; no training.
- All 16 NEXUS-136R4 checkpoint sidecars checked; historical core
  `core.unchanged()`, NEXUS-090R1 11 access regressions and native retention
  checked read-only.
- No external LLM, no internet; expected objectives/answers evaluator-only and
  never stored in lexical journals.
- Negative definitions checked separately: no binding created, expected status
  matched, library unchanged.
- `promotion` remains `NONE`.

## Owner command

From `F:\Project Wall-E\components\TRIL-Nexus` (fresh output):

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-140\run.py --device cuda --out .\NEXUS-140\runs\steps-abc-v1
```
