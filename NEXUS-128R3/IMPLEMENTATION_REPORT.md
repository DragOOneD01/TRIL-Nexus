# NEXUS-128R3 implementation report

## Status

**IMPLEMENTED_NOT_RUN.** Schema fix prepared; coding agent executed nothing.

## Findings from NEXUS-128R2

- All 20 stages matched external baseline on status/effects/surfaces/commit/
  retraction.
- Frozen HRL Frontier invoked: 290 calls; frozen True, 0 new parameters/weight
  updates.
- All integrity/access/retention gates passed.
- Attribute/item query check passed (zorb refused, quill correct).
- Action query check failed because final action journal entries lacked
  `effect_resolved` required by NEXUS-141 query evaluation.

## Files in `NEXUS-128R3`

- `run.py` — fresh runner (VERSION NEXUS-128R3) with `make_journal_entry`
  adding `effect_resolved`; reuses NEXUS-128R1 selector/inventory and all
  earlier modules read-only.
- `inventory128r3.py` — Step A wrapper with updated revision boundary.
- `AGENTS.md`, `README.md`, `DESIGN.md`, `IMPLEMENTATION_REPORT.md`.

## Owner command

From `F:\Project Wall-E\components\TRIL-Nexus` (fresh output):

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-128R3\run.py --device cuda --out .\NEXUS-128R3\runs\hrl-selection-v1
```
