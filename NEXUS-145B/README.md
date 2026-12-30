# NEXUS-145B owner run guide

**Autonomous semantic-category discovery loop without harness-supplied role.**

## What it tests

- common observation format `{id, utterance, world, observed}`; runtime does
  **not** receive `role`/category;
- category hypotheses tried: `attribute`, `item`, `action`, `relation`,
  `unknown_concept`; no specialized neural classifier;
- candidates:
  - attribute/item values retrieved from public observation worlds;
  - action surfaces from frozen model action lexicon;
  - relation/unknown unsupported/no-commit;
- frozen HRL contract planner schedules `generate_category_hypotheses ->
  retrieve_knowledge -> formulate_verify -> select_reconcile`;
- frozen HRL Frontier candidate-local selection groups full-goal candidates by
  category:
  - one category -> `category_resolved`;
  - multiple -> `category_ambiguous`, no commit;
  - none -> `category_unknown`, no commit;
- progressive streams:
  - `vora` attribute: partial -> unique -> contradiction/retracted;
  - `shen` item: partial -> unique -> confirmed;
  - `frin` action: effect_resolved add `{gets,receives}` confirmed;
  - `flarg` unknown / `beside` relation controls -> `category_unknown`.
- query checks: `q-vora-pears` refused, `q-shen-cups` correct, `q-frin-pens`
  correct; cold reload repeats from isolated category journal.
- report/summary include `capability_result`, `provenance_status`, `promotion`.

No training, no LLM, no internet, no checkpoint changes. `promotion = NONE`.

## Run

From `F:\Project Wall-E\components\TRIL-Nexus` (single line, fresh output):

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-145B\run.py --device cuda --out .\NEXUS-145B\runs\category-v1
```

If the folder exists, use a fresh name such as `category-v2`.

Outputs: `inventory.json`, `INVENTORY_STEP_A.md`, `stages.json`,
`category-hypotheses.json`, `query-results.json`, `cold-reload/summary.json`,
`summary.json`, `REPORT.md`, `diagnostics.jsonl`, `manifest.json`,
`native-access.json`, `results.zip`.
