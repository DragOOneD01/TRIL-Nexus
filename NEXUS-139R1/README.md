# NEXUS-139R1 owner run guide

**Fix for NEXUS-139 cold-reload `sha()` path-type error.**

Same Steps A, B, C on direct-frozen NEXUS-136R4 (read-only), reusing
NEXUS-139 modules read-only. The failed NEXUS-139 run remains preserved.

## Run

From `F:\Project Wall-E\components\TRIL-Nexus` (single line, fresh output folder):

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-139R1\run.py --device cuda --out .\NEXUS-139R1\runs\steps-abc-v1
```

If the folder exists, use a fresh name such as `steps-abc-v2`. Output is the
same set as NEXUS-139 (`INVENTORY_STEP_A.md`, `stepb-*`, `stepc-*`,
`library-bindings.json`, `cold-reload/`, `REPORT.md`, `summary.json`,
`diagnostics.jsonl`, `manifest.json`, `native-access.json`, `results.zip`).
`promotion` remains `NONE`.
