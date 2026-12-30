# NEXUS-142R1 implementation report

## Status

**IMPLEMENTED_NOT_RUN.** Fix prepared; coding agent executed nothing.

## Errors fixed

1. `NEXUS-142/run.py` stage diagnostic:
   `emit('STAGE', stage=stage['id'], ...)` -> `TypeError: emit() got multiple
   values for argument 'stage'`.
   Fixed in NEXUS-142R1 by passing `stage_id=stage['id']`.
2. Archive duplicate member warning:
   `source/NEXUS-142/reused/model136.py` repeated for NEXUS-136R4 and
   NEXUS-136R3. Fixed by writing reused files with relative paths.

## Files

- `NEXUS-142R1/run.py` — fresh runner reusing NEXUS-142 modules read-only;
  `VERSION = 'NEXUS-142R1'`.
- `NEXUS-142R1/AGENTS.md`, `README.md`, `DESIGN.md`,
  `IMPLEMENTATION_REPORT.md`.

## Guardrails unchanged

Direct-frozen NEXUS-136R4 step-2048 read-only; no training; no external LLM;
no internet; all 16 checkpoint sidecars, `core.unchanged()`, NEXUS-090R1
access (11) and native retention checked; attribution audit explicit; expected
answers evaluator-only; `promotion = NONE`.

## Owner command

From `F:\Project Wall-E\components\TRIL-Nexus` (fresh output):

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-142R1\run.py --device cuda --out .\NEXUS-142R1\runs\progressive-v1
```
