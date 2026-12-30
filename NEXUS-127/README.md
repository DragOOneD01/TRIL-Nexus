# NEXUS-127 owner run guide

**Relational Compression Utility** with frozen **HRL Frontier** multi-hop
reachability.

## What changed

NEXUS-126 used direct candidate→evidence edges; NEXUS-126R1 showed HRL was
observationally equivalent to counting those edges. NEXUS-127 builds a common
C-evidence goal universe and **actual one-step behavior relations**:

- candidate → own C anchors (direct);
- behavior → behavior via `S`, doubling, or `add` with public leaves (`a`,
  constants `0..2`, seed library entries), computed on public probes `0..4`.

Frozen HRL Frontier predicts reachability from every candidate to every common
goal, including multi-hop paths. The candidate with the most HRL-reachable
common goals is selected; no Python ranking/path encoding and no fallback.

Direct-edge and BFS witnesses are recorded only for audit comparison.

## Fresh transfer

`tasks127.py`: `nine_x_plus_one`, `ten_x_plus_two`, `six_x_plus_three` — fresh,
not used in NEXUS-124/125/126, never passed to graph construction or HRL.

## Run

From `F:\Project Wall-E\components\TRIL-Nexus`:

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-127\run.py --device cuda --out .\NEXUS-127\runs\relational-v1
```

If the output folder exists, use a fresh name such as `relational-v2`. HRL
checkpoints default to `runs/`; `--hrl-seed` defaults to `127001`.

Outputs include `summary.json`, `results.json`, `REPORT.md`,
`diagnostics.jsonl`, `manifest.json`, `seed/library.json`,
`cases/<case>/R/library.json` and `results.zip`. Promotion remains `NONE`.
