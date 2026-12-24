# NEXUS-102R1 owner run guide

NEXUS-102R1 fixes the argument check in `NEXUS-102/run.py`: `--mode all`
prepares the splits automatically under `--out`, so `--prepared` is not needed.
Everything else is the same learned candidate reranker over the frozen
NEXUS-100R1 top-k parser.

## Run

From `F:\Project Wall-E\components\TRIL-Nexus`:

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-102R1\run.py --mode all --device cuda --seed 102031 --base-fit .\NEXUS-100R1\runs\factorial-topk-v1 --out .\NEXUS-102R1\runs\rerank-v1
```

If the folder exists, use a fresh name such as `rerank-v2`.

## Inspect

- `NEXUS-102R1\runs\rerank-v1\calibration-0001.json`
- `NEXUS-102R1\runs\rerank-v1\diagnostics.jsonl`
- `NEXUS-102R1\runs\rerank-v1\training.json`
- `NEXUS-102R1\runs\rerank-v1\summary.json`
- `NEXUS-102R1\runs\rerank-v1\cold-exam\summary.json`

Compare committed/grounded, semantic false positives, ambiguous false
positives, realization and retention with NEXUS-100R1. Promotion remains `NONE`.
