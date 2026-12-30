# NEXUS-142R1 owner run guide

**Fix for NEXUS-142 `emit()` stage keyword collision + duplicate zip warning.**

Same progressive evidence / attribution experiment, reusing NEXUS-142 modules
read-only. Failed NEXUS-142 run preserved.

## Run

From `F:\Project Wall-E\components\TRIL-Nexus` (single line, fresh output):

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-142R1\run.py --device cuda --out .\NEXUS-142R1\runs\progressive-v1
```

If the folder exists, use a fresh name such as `progressive-v2`. Outputs:
`INVENTORY_STEP_A.md`, `inventory.json`, `stages.json`, `induced-journal.json`,
`query-results.json`, `cold-reload/summary.json`, `summary.json`, `REPORT.md`,
`diagnostics.jsonl`, `manifest.json`, `native-access.json`, `results.zip`.
`promotion` remains `NONE`.
