# NEXUS-143 owner run guide

**Progressive semantic differentiation across attribute, item and action roles.**

## What it tests

- `zorb` (unknown attribute):
  - no evidence -> all 4 colors underdetermined;
  - obs0 (blue=5, green=5, answer 5) -> partial `{blue,green}`;
  - obs1 (blue=6, green=2, answer 6) -> resolved unique `{blue}`;
  - obs2 contradictory (blue=2, green=7, answer 7) -> `inconsistent`,
    provisional commitment retracted.
- `quill` (unknown item):
  - no evidence -> all 6 items underdetermined;
  - obs0 -> partial `{boxes,cups}`;
  - obs1/obs2 -> resolved unique `{cups}`, remains retained.
- `blims` (unknown action):
  - no evidence -> all 4 actions underdetermined;
  - obs0/obs1 increase -> `effect_resolved add {gets,receives}`;
  - obs2 contradictory decrease -> `inconsistent` + retracted; demonstrates
    that quantity evidence cannot distinguish `gets` vs `receives` (same
    native effect).
- Held-out queries:
  - stage-1 partial sets (`zorb`, `quill`) have divergent answers -> no
    commitment / no forced answer;
  - stage-2 resolved unique sets answer both queries correctly;
  - final journal refuses `zorb` after contradiction and answers `quill`;
  - cold reload uses final journal only.
- Recency-only controls: using only the last contradictory observation flips
  `zorb` to `green` and `blims` to `sub`; cumulative evidence refuses.

No training, no LLM, no internet, no checkpoint changes. `promotion = NONE`.

## Run

From `F:\Project Wall-E\components\TRIL-Nexus` (single line, fresh output):

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-143\run.py --device cuda --out .\NEXUS-143\runs\roles-v1
```

If the folder exists, use a fresh name such as `roles-v2`.

Outputs: `INVENTORY_STEP_A.md`, `inventory.json`, `stages.json`,
`induced-journal.json`, `query-results.json`, `cold-reload/summary.json`,
`summary.json`, `REPORT.md`, `diagnostics.jsonl`, `manifest.json`,
`native-access.json`, `results.zip`.
