# NEXUS-128 owner run guide

**Candidate-local relational B-goal utility** with frozen **HRL Frontier**.

## Why

NEXUS-127 introduced real multi-hop HRL reachability, but common C anchors let
smaller candidates reach larger candidates' anchors and dominate selection.
NEXUS-128 removes cross-candidate domination:

- C anchors (compressed behaviors) are candidate-local starting nodes;
- B goals (newly accessible behaviors) are candidate-owned targets;
- relations between behaviors are actual one-step public-probe operations;
- HRL predicts multi-hop reachability from candidate to its own B goals;
- candidate with the most HRL-reachable own B goals wins.

## Fresh transfer

`tasks128.py`: `nine_x_plus_two`, `five_x_plus_four`, `six_x_plus_four` —
fresh, not used in NEXUS-124..127 and hidden from selection.

## Run

From `F:\Project Wall-E\components\TRIL-Nexus`:

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-128\run.py --device cuda --out .\NEXUS-128\runs\local-relational-v1
```

If the output folder exists, use a fresh name such as `local-relational-v2`.
HRL checkpoints default to `runs/`; `--hrl-seed` defaults to `128001`.

Outputs include `summary.json`, `results.json`, `REPORT.md`,
`diagnostics.jsonl`, `manifest.json`, `seed/library.json`,
`cases/<case>/R/library.json` and `results.zip`. Promotion remains `NONE`.
