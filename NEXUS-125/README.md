# NEXUS-125 owner run guide

**Competency Utility Selection** with mandatory frozen **HRL Frontier**
integration.

## What it tests

NEXUS-124 found multiple valid intermediate procedures for strategic-multiplicity
targets (for example `10x` had `4x`, `5x`, `6x`). NEXUS-125 asks whether the
system can select among valid procedures using observable utility profiles
while letting frozen HRL Frontier perform the selection — without a parallel
Python selector and without future-transfer leakage.

## Protocol

1. Acquire the same three seed competencies (`shift2`, `double`, `triple`)
   with the frozen NEXUS-120 whole-root mechanism.
2. Build the bounded candidate pool from NEXUS-124 (`AUX_MAX_SIZE = 3`).
3. For each selection case (`fourteen_x`, `ten_x`, `eleven_x`, `thirteen_x`,
   `twenty_x`):
   - run baseline target synthesis;
   - if it fails, test candidate intermediates on visible examples;
   - if no candidate enables target: `ABSTAIN_NO_HYPOTHESIS`;
   - otherwise compute decision-time utility profiles for every valid `h`:
     estimated target solve cost, complexity, full AST nodes, library
     dependency count, bounded-composition reuse proxy, execution steps;
   - build a host-declared contract graph encoding profile ranking as path
     lengths;
   - let frozen HRL Frontier (`FrozenFrontierEngine`) predict distances from
     each candidate capability node to the goal; select minimum reachable
     predicted distance; no Python fallback;
   - commit selected `h`, retry target, run no-h ablation, evaluate the
     independent transfer suite (`twelve_x`, `fifteen_x`, `eighteen_x`), and
     verify persistence.
4. Transfer tasks are hidden from selection; they are only used after the HRL
   choice to measure utility.

## Run

From `F:\Project Wall-E\components\TRIL-Nexus`:

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-125\run.py --device cuda --out .\NEXUS-125\runs\utility-v1
```

If the output folder exists, use a fresh name such as `utility-v2`. Use
`--device cpu` only if needed. `--checkpoints` defaults to `runs/` and
`--hrl-seed` defaults to `125001`.

Outputs include `summary.json`, `results.json`, `REPORT.md`,
`diagnostics.jsonl`, `manifest.json`, `seed/library.json`,
`cases/<case>/library.json` and `results.zip`. Promotion remains `NONE`.
