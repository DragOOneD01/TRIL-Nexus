# NEXUS-096R1 owner run guide

NEXUS-096R1 fixes one bug in NEXUS-096: `literals_present` was checking
`literal(word)` on every frame token, including fixed `@`-tags, so every
candidate was rejected and no reranker training groups were formed. The fix
checks that every *literal argument* appears in the source surface; fixed tags
are not required to be literals.

Everything else is unchanged: separated parse/formal-verification/realization
features, learned reranker trained on study candidates, development-only
zero-false-positive threshold, cold sealed exam, frozen base arm-C checkpoint.

## Run

From `F:\Project Wall-E\components\TRIL-Nexus`:

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-096R1\run.py --mode all --device cuda --base-fit .\NEXUS-095R1\runs\arm-comparison-v1\arm-C --out .\NEXUS-096R1\runs\rerank-v1
```

If the folder exists, use a fresh name such as `rerank-v2`.

## Inspect

- `NEXUS-096R1\runs\rerank-v1\diagnostics.jsonl`
- `NEXUS-096R1\runs\rerank-v1\baseline.json`
- `NEXUS-096R1\runs\rerank-v1\calibration-0001.json`
- `NEXUS-096R1\runs\rerank-v1\training.json`
- `NEXUS-096R1\runs\rerank-v1\summary.json`
- `NEXUS-096R1\runs\rerank-v1\cold-exam\summary.json`

Compare with `NEXUS-095R1/runs/arm-comparison-v1/arm-C/summary.json`.
Promotion remains `NONE`.
