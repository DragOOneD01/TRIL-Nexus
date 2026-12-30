# NEXUS-144B owner run guide

**Bounded autonomous-hypothesis loop (post-144A inventory).**

## What it tests

### 1. Evidence streams: retrieval-driven hypotheses + HRL loop
- `vora` (unknown attribute) and `shen` (unknown item), progressive stages;
- candidates retrieved from public observation worlds (observed inventory
  attribute/item values), not from a fixed role lexicon;
- HRL contract planner schedules:
  `retrieve_candidates -> propose_hypotheses -> verify_native -> select_reconcile`;
- candidate-local HRL Frontier selection (`LocalRelationalSelector`) retains
  full-goal candidates non-exclusively; progressive streams show partial ->
  resolved unique -> contradiction/retraction (`vora`) and partial -> unique
  -> confirmed (`shen`);
- evidence queries: retracted `vora` refused (`no_commitment`), retained
  `shen` answered correctly.

### 2. Persistent lexical memory
- 3 explicit-definition aliases (`zeph -> blue`, `lorp -> cups`,
  `frin -> gets`) acquired via NEXUS-140 binding into isolated journal;
- fresh probes using those aliases evaluated before/after cold reload;
- no answer keys stored in journal.

No training, no LLM, no internet, no checkpoint changes. `promotion = NONE`.

## Run

From `F:\Project Wall-E\components\TRIL-Nexus` (single line, fresh output):

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-144B\run.py --device cuda --out .\NEXUS-144B\runs\loop-v1
```

If the folder exists, use a fresh name such as `loop-v2`.

Outputs: `inventory.json`, `INVENTORY_STEP_A.md`, `stages.json`,
`evidence-hypotheses.json`, `evidence-query-results.json`,
`memory-bindings.json`, `cold-reload/summary.json`, `summary.json`,
`REPORT.md`, `diagnostics.jsonl`, `manifest.json`, `native-access.json`,
`results.zip`.
