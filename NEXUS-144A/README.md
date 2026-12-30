# NEXUS-144A owner run guide

**Read-only inventory + design input for autonomous hypothesis generation.**

## What it does

- no inference, no training, no network;
- scans existing mechanisms needed for the proposed flow:
  - binding / lexical aliases / dynamic entity binding;
  - Neural Cartography;
  - associative/episodic memory (010, 079, 078 journals);
  - competency acquisition/library (120–128) and HRL Frontier selection;
  - epistemic/abstention/VM/recovery;
  - concept-grounded NEXUS-136R4 model;
  - progressive evidence streams/reports;
- verifies interface markers and all 16 NEXUS-136R4 checkpoint sidecars;
- writes an explicit flow map of current capabilities and gaps.

## Run

From `F:\Project Wall-E\components\TRIL-Nexus` (single line, fresh output):

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-144A\run.py --out .\NEXUS-144A\runs\inventory-v1
```

If the folder exists, use a fresh name such as `inventory-v2`.

Outputs: `inventory.json`, `INVENTORY.md`, `summary.json`, `REPORT.md`,
`manifest.json`, `results.zip`. `promotion = NONE`.
