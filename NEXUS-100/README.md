# NEXUS-100 owner run guide

NEXUS-100 addresses the observation that interpretation was limited to one
argmax (arm-C) or a width-3 beam (NEXUS-099). It trains a factorized parser
whose forward decision is split into:

- canonical frame skeleton (tags + `@topic` + `@slot` placeholders);
- a separate topic head over `@identity`, `@skills`, `@limits`, `@turn`;
- pointer slots for literal arguments.

It keeps the ranked top-k candidates (`--top-k`, default 8, allowed 4/8/12/16),
calibrates a conflict-aware commit threshold on development, and reports
`oracle_at_k` coverage separately from committed accuracy. If more than one
distinct candidate passes the calibrated support threshold, the turn abstains
instead of committing one; the full candidate set stays in the analysis trace.

## Run

From `F:\Project Wall-E\components\TRIL-Nexus`:

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-100\run.py --mode all --device cuda --updates 4096 --seed 100031 --top-k 8 --out .\NEXUS-100\runs\factorial-topk-v1
```

If the folder exists, use a fresh name such as `factorial-topk-v2`.

## Inspect

- `NEXUS-100\runs\factorial-topk-v1\prepared\seal.json`
- `NEXUS-100\runs\factorial-topk-v1\baseline.json`
- `NEXUS-100\runs\factorial-topk-v1\diagnostics.jsonl`
- `NEXUS-100\runs\factorial-topk-v1\training.json`
- `NEXUS-100\runs\factorial-topk-v1\summary.json`
- `NEXUS-100\runs\factorial-topk-v1\cold-exam\summary.json`

Compare with NEXUS-095R1 arm-C, NEXUS-096R1 and NEXUS-099. Raw greedy is the
top-1 factorized candidate; `oracle_at_k` shows whether the correct reading is
in the top-k set; committed accuracy and false positives show the calibrated
conflict-aware policy. Promotion remains `NONE`.
