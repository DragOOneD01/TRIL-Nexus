# NEXUS-102R2 owner run guide

NEXUS-102R2 fixes the device mismatch in NEXUS-102R1 calibration: the learned
reranker was on CPU while candidate features were on CUDA. `score_rows` now
moves reranker/mean/std to the base model device. Everything else is the same
learned candidate reranker over the frozen NEXUS-100R1 top-k parser.

## Run

From `F:\Project Wall-E\components\TRIL-Nexus`:

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-102R2\run.py --mode all --device cuda --seed 102031 --base-fit .\NEXUS-100R1\runs\factorial-topk-v1 --out .\NEXUS-102R2\runs\rerank-v1
```

If the folder exists, use a fresh name such as `rerank-v2`.

## Inspect

- `NEXUS-102R2\runs\rerank-v1\calibration-0001.json`
- `NEXUS-102R2\runs\rerank-v1\diagnostics.jsonl`
- `NEXUS-102R2\runs\rerank-v1\training.json`
- `NEXUS-102R2\runs\rerank-v1\summary.json`
- `NEXUS-102R2\runs\rerank-v1\cold-exam\summary.json`

Compare committed/grounded, semantic false positives, ambiguous false
positives, realization and retention with NEXUS-100R1. Promotion remains `NONE`.
