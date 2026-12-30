# NEXUS-145B-R1 owner run guide

**Fix for NEXUS-145B expected-status field mismatch (no runtime logic change).**

R0 already demonstrated category discovery (`vora` attribute, `shen` item,
`frin` action, `flarg`/`beside` category_unknown) with all category, effects,
surfaces, commit/retraction, query, cold-reload and integrity gates passing;
only stage `status` comparison failed because `expected_status` was
`category_resolved` while actual `status` is the surface-resolution status
(`partial`/`resolved_unique`/`effect_resolved`) and category identity is
checked via `category_status`/`category`.

## Run

From `F:\Project Wall-E\components\TRIL-Nexus` (single line, fresh output):

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-145B-R1\run.py --device cuda --out .\NEXUS-145B-R1\runs\category-v1
```

If the folder exists, use a fresh name such as `category-v2`. Outputs same as
NEXUS-145B. `promotion = NONE`.
