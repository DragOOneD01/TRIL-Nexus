# NEXUS-100R1 owner run guide

NEXUS-100R1 is the same factorized top-k parser experiment as NEXUS-100, with
one training bug fixed: `make_model()` returns `(model, templates)` and the
non-resume branch in `fit()` now unpacks it correctly. NEXUS-100's failed run
is preserved read-only under `NEXUS-100/runs/factorial-topk-v1`.

## Run

From `F:\Project Wall-E\components\TRIL-Nexus`:

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-100R1\run.py --mode all --device cuda --updates 4096 --seed 100031 --top-k 8 --out .\NEXUS-100R1\runs\factorial-topk-v1
```

If the folder exists, use a fresh name such as `factorial-topk-v2`.

## Inspect

- `NEXUS-100R1\runs\factorial-topk-v1\prepared\seal.json`
- `NEXUS-100R1\runs\factorial-topk-v1\baseline.json`
- `NEXUS-100R1\runs\factorial-topk-v1\diagnostics.jsonl`
- `NEXUS-100R1\runs\factorial-topk-v1\training.json`
- `NEXUS-100R1\runs\factorial-topk-v1\summary.json`
- `NEXUS-100R1\runs\factorial-topk-v1\cold-exam\summary.json`

Watch `oracle_at_4/8/12`, `conflict_abstentions`, committed/grounded rates and
semantic false positives. Promotion remains `NONE`.
