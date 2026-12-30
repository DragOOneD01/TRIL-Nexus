# NEXUS-145A owner run guide

**Read-only inventory + design input for autonomous semantic-category
discovery** (no classifier, no new mechanism).

## What it does

- no inference, no training, no network;
- audits existing mechanisms that could generate/verify semantic category
  hypotheses for an unknown word:
  - attribute / object / action / relation / unknown concept;
  - NEXUS-136R4 role heads + lexical association;
  - NEXUS-139/140 binding, NEXUS-118R1 dynamic entity/OOV predicates;
  - NEXUS-079/010 associative addressing/memory;
  - NEXUS-083R2-B Neural Cartography geometry diagnostics;
  - NEXUS-125-128 HRL Frontier selection and NEXUS-021R1 planner;
  - NEXUS-132 separate relation-contract model;
  - native VM/epistemic gates and NEXUS-144B loop assets;
- records explicitly that NEXUS-144B role was harness-supplied;
- verifies all interface markers and 16 NEXUS-136R4 checkpoint sidecars;
- writes taxonomy fields `capability_result`, `provenance_status`, `promotion`.

## Run

From `F:\Project Wall-E\components\TRIL-Nexus` (single line, fresh output):

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-145A\run.py --out .\NEXUS-145A\runs\inventory-v1
```

If the folder exists, use a fresh name such as `inventory-v2`.

Outputs: `inventory.json`, `INVENTORY.md`, `summary.json`, `REPORT.md`,
`manifest.json`, `results.zip`. `promotion = NONE`.
