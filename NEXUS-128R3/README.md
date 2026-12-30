# NEXUS-128R3 owner run guide

**Fix for NEXUS-128R2 action journal entry (`effect_resolved` missing).**

R2 already showed all 20 progressive stages matching external baseline with
HRL Frontier selection (290 calls), all stage/integrity gates passing. Only
the action query check failed because `induce143.journal_entry` omits the
`effect_resolved` field expected by NEXUS-141 action query evaluation. R3 adds
that field from the HRL stage result.

## Run

From `F:\Project Wall-E\components\TRIL-Nexus` (single line, fresh output):

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-128R3\run.py --device cuda --out .\NEXUS-128R3\runs\hrl-selection-v1
```

If the folder exists, use a fresh name such as `hrl-selection-v2`. Outputs same
as NEXUS-128R2. `promotion = NONE`.
