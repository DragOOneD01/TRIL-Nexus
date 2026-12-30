# NEXUS-142R2 owner run guide

**Probe-data fix for NEXUS-142R1 (`maves-obs-1` observed final 9, not 10).**

The R1 run itself completed with integrity/attribution gates passing, but
`maves-stage-2` was unexpectedly `inconsistent` because 7 + 2 was recorded as
10. R2 corrects only that observation; the cumulative stage-2 should now
confirm `add({gets,receives})` and stage-3 should retract it (`retracted=True`).

## Run

From `F:\Project Wall-E\components\TRIL-Nexus` (single line, fresh output):

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-142R2\run.py --device cuda --out .\NEXUS-142R2\runs\progressive-v1
```

If the folder exists, use a fresh name such as `progressive-v2`. Outputs same
as NEXUS-142R1. `promotion` remains `NONE`.
