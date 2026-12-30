# NEXUS-140 owner run guide

**Harder Steps A/B/C on direct-frozen NEXUS-136R4 (read-only).**

## What is new vs NEXUS-139R1

- Step B extraction is anchored to local `surface means target` entries, so
  unrelated distractor words in the definition context do not create false
  candidate targets; multiple definitions in one context are supported.
- Negative/fail-closed definitions are scored separately:
  - `slate means blue or red.` -> expected `ambiguous`;
  - `taupe means green and yellow.` -> expected `ambiguous`;
  - `cobalt means qwerty.` -> expected `unresolved`;
  - `zinc means zinc.` -> expected `unresolved`;
  - missing surface (`means blue.`) -> expected `unresolved`;
  - redefining bound `navy` to `red` -> expected `conflict`;
  - redefining bound `pouches` to `boxes` -> expected `conflict`.
- Step C scales the lexical library: 16 base + 16 chain aliases (up to depth 3)
  and 12 held-out compositions.

No training, no LLM, no internet, no checkpoint changes. `promotion` remains
`NONE`.

## Run

From `F:\Project Wall-E\components\TRIL-Nexus` (single line, fresh output):

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-140\run.py --device cuda --out .\NEXUS-140\runs\steps-abc-v1
```

If the folder exists, use a fresh name such as `steps-abc-v2`.

Main outputs: `INVENTORY_STEP_A.md`, `inventory.json`, `stepb-acquisition.json`,
`stepb-bindings.json`, `stepb-results.json`, `stepc-acquisition.json`,
`library-bindings.json`, `stepc-results.json`, `cold-reload/summary.json`,
`summary.json`, `REPORT.md`, `diagnostics.jsonl`, `manifest.json`,
`native-access.json`, `results.zip`.
