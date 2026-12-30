# NEXUS-139 owner run guide

**Steps A, B, C on direct-frozen NEXUS-136R4 (read-only).**

## What runs in order

1. **Step A — component inventory**: hashes/interface checks for existing
   native components, all 16 checkpoint sidecars, and a competency map. Writes
   `INVENTORY_STEP_A.md` and `inventory.json`. No inference/training/network.
2. **Step B — in-context lexical binding**: six explicit definition episodes
   (e.g. `cobalt means blue.`), each with a calibration query + world verified
   natively by HRL/Frontier. Successful aliases are persisted in an isolated
   `stepb-bindings.json`; 12 held-out reuse queries are evaluated with no
   bindings (baseline), with bindings, and after a fresh-process cold reload.
3. **Step C — bounded library reuse**: five chain definitions referring to
   Step B acquired surfaces (e.g. `azure means cobalt.` -> `blue`,
   `presents means gains.` -> `gets`), with a no-library baseline; plus eight
   held-out compositional queries combining multiple acquired surfaces. Saved
   to `library-bindings.json` and re-evaluated after cold reload.

The model, checkpoint and historical core are read-only. No training, no
external LLM, no internet. Expected objectives/answers are evaluator-only and
never stored in the journals. `promotion` remains `NONE`.

## Run

From `F:\Project Wall-E\components\TRIL-Nexus` (single line):

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-139\run.py --device cuda --out .\NEXUS-139\runs\steps-abc-v1
```

If the output folder exists, use a fresh name such as `steps-abc-v2`.

## Main outputs

- `INVENTORY_STEP_A.md`, `inventory.json`
- `stepb-acquisition.json`, `stepb-bindings.json`, `stepb-results.json`
- `stepc-acquisition.json`, `library-bindings.json`, `stepc-results.json`
- `cold-reload/summary.json`, `cold-reload/reload-results.json`
- `summary.json`, `REPORT.md`, `diagnostics.jsonl`, `manifest.json`,
  `native-access.json`, `results.zip`
