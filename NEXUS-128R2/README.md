# NEXUS-128R2 owner run guide

**Fix for NEXUS-128R1 HRL_CONFIG emit error; same revision-of-128 selection
experiment.**

## Run

From `F:\Project Wall-E\components\TRIL-Nexus` (single line, fresh output):

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-128R2\run.py --device cuda --out .\NEXUS-128R2\runs\hrl-selection-v1
```

If the folder exists, use a fresh name such as `hrl-selection-v2`. Outputs:
`INVENTORY_STEP_A.md`, `inventory.json`, `stages.json`, `induced-journal.json`,
`query-results.json`, `summary.json`, `REPORT.md`, `diagnostics.jsonl`,
`manifest.json`, `native-access.json`, `results.zip`. `promotion = NONE`.
