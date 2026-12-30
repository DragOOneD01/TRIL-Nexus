# NEXUS-142R2 implementation report

## Status

**IMPLEMENTED_NOT_RUN.** Probe fix prepared; coding agent executed nothing.

## Findings from NEXUS-142R1

- Integrity/attribution gates passed: all 16 checkpoints, core, access 11/11,
  retention, external vs HRL-planned arms identical, HRL controller calls 72,
  external calls 0, recency-only control flipped as expected, final maves
  refused, final vorns 3/3 correct, cold reload matched.
- Stage expectations failed only because `maves-obs-1` observed final was 10
  instead of correct 9 (initial 7 + qty 2 = 9). Hence stage-2 inconsistent,
  stage-3 retracted False, provisional maves query no_commitment.

## Files in `NEXUS-142R2`

- `probes142.py` — same throughout with `maves-obs-1` observed final corrected
  to 9.
- `run.py` — fresh runner (VERSION NEXUS-142R2) reusing NEXUS-142 modules and
  R1 diagnostics/archive fixes.
- `AGENTS.md`, `README.md`, `DESIGN.md`, `IMPLEMENTATION_REPORT.md`.

## Owner command

From `F:\Project Wall-E\components\TRIL-Nexus` (fresh output):

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-142R2\run.py --device cuda --out .\NEXUS-142R2\runs\progressive-v1
```
