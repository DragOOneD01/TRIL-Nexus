# NEXUS-123 owner run guide

**Deferred Competency Acquisition** — recovery after failed acquisition using
the NEXUS-122 whole-root procedure library.

## What it tests

NEXUS-122 showed that a bad acquisition order leaves many tasks unresolved
(especially `complex_to_simple`: 6/16). NEXUS-123 asks whether the system can
retain unresolved objectives and revisit them after acquiring additional
verified procedures, without changing the grammar or size limit, and at what
search cost.

## Two phases

1. **Initial acquisition:** exact NEXUS-122 fixed-order pass. Solved tasks add
   `learned_<task_id>(a)` to the isolated whole-root library; failed tasks go
   into a pending list.
2. **Recovery:** sweeps over pending tasks in original order using the current
   library. A newly solved task adds its verified procedure and is removed from
   pending. Sweeps continue only while the library grows; if a sweep adds
   nothing, recovery stops. Visible examples drive search; holdout examples are
   scored only after selection.

## Arms

All seven NEXUS-122 orders, same seeds `122001..122005`:
`simple_to_complex`, `complex_to_simple`, `random_1`..`random_5`.

## Metrics

- initial solved vs recovered vs final solved;
- initial/recovery/total nodes and seconds;
- retry sweeps, stop reason and per-task attempt trace;
- final holdout, reused procedures, final library and persistence checks.

## Run

From `F:\Project Wall-E\components\TRIL-Nexus`:

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-123\run.py --out .\NEXUS-123\runs\deferred-v1
```

If the output folder exists, use a fresh name such as `deferred-v2`.

Outputs include `summary.json`, `results.json`, `REPORT.md`,
`diagnostics.jsonl`, `manifest.json`, `arms/<arm>/library.json` and
`results.zip`. Promotion remains `NONE`.
