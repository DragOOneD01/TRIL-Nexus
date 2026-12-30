# NEXUS-139R1 — DIAGNOSTIC

Production promotion — none.
Steps A/B/C: read-only inventory + bounded contextual lexical binding + bounded alias-library reuse with direct-frozen NEXUS-136R4.
Read-only model/checkpoint; isolated persistent binding journals; no training; no external LLM; no internet.
promotion — `NONE`.

## Step A — component inventory

- All components present: `True`
- All interface markers found: `True`
- All 16 checkpoint sidecars unchanged: `True`
- Full inventory: `INVENTORY_STEP_A.md` and `inventory.json`

## Checkpoint

- `F:\Project Wall-E\components\TRIL-Nexus\NEXUS-136R4\runs\concept-acquisition-v1\arms\direct-frozen\step-2048.pt`; step `2048`; integrity `True`; unchanged after `True`.
- Historical core unchanged: `True`.

## Integrity and native gates

- Historical core unchanged: `True`
- All 16 checkpoint sidecars intact: `True`
- NEXUS-090R1 access: `11`/`11`
- Native retention match: `True`

## Step B — in-context lexical binding (direct-frozen, no library)

| Episode | Surface -> concept word | Status | Calibration objective | Native answer |
|---|---|---|---:|---:|
| cobalt | `cobalt` -> `blue` | `bound` | `{'op': 'current', 'owner': 'aster', 'item': 'apples', 'attribute': 'blue'}` | `5` |
| crates | `crates` -> `boxes` | `bound` | `{'op': 'current', 'owner': 'aster', 'item': 'boxes', 'attribute': 'green'}` | `6` |
| gains | `gains` -> `gets` | `bound` | `{'op': 'add', 'owner': 'aster', 'item': 'apples', 'attribute': 'red', 'quantity': 3}` | `10` |
| drops | `drops` -> `loses` | `bound` | `{'op': 'sub', 'owner': 'aster', 'item': 'apples', 'attribute': 'red', 'quantity': 2}` | `5` |
| amber | `amber` -> `yellow` | `bound` | `{'op': 'initial', 'owner': 'aster', 'item': 'pears', 'attribute': 'yellow'}` | `6` |
| totes | `totes` -> `bags` | `bound` | `{'op': 'current', 'owner': 'aster', 'item': 'bags', 'attribute': 'red'}` | `4` |

## Step B baseline (no bindings)

- Candidate recall: 8/12 (66.7%)
- Objective exact: 4/12 (33.3%)
- Native executed: 6/12 (50.0%)
- Answer correct: 4/12 (33.3%)

| Query | Expanded | Objective exact | Answer correct |
|---|---|---|---:|---:|
| `cobalt-0` | `how many cobalt pears does aster have` | False | False |
| `cobalt-1` | `aster gets 2 cobalt apples` | False | False |
| `crates-0` | `aster loses 2 green crates` | False | False |
| `crates-1` | `how many blue crates did aster have initially` | False | False |
| `gains-0` | `aster gains 2 blue pears` | True | True |
| `gains-1` | `aster gains 4 green boxes` | True | True |
| `drops-0` | `aster drops 3 yellow bags` | False | False |
| `drops-1` | `aster drops 2 blue cups` | False | False |
| `amber-0` | `how many amber pears does aster have` | False | False |
| `amber-1` | `aster gets 2 amber bags` | False | False |
| `totes-0` | `aster gets 2 yellow totes` | True | True |
| `totes-1` | `aster loses 2 red totes` | True | True |

## Step B bound — held-out reuse before reload

- Candidate recall: 12/12 (100.0%)
- Objective exact: 12/12 (100.0%)
- Native executed: 12/12 (100.0%)
- Answer correct: 12/12 (100.0%)

| Query | Expanded | Objective exact | Answer correct |
|---|---|---|---:|---:|
| `cobalt-0` | `how many blue pears does aster have` | True | True |
| `cobalt-1` | `aster gets 2 blue apples` | True | True |
| `crates-0` | `aster loses 2 green boxes` | True | True |
| `crates-1` | `how many blue boxes did aster have initially` | True | True |
| `gains-0` | `aster gets 2 blue pears` | True | True |
| `gains-1` | `aster gets 4 green boxes` | True | True |
| `drops-0` | `aster loses 3 yellow bags` | True | True |
| `drops-1` | `aster loses 2 blue cups` | True | True |
| `amber-0` | `how many yellow pears does aster have` | True | True |
| `amber-1` | `aster gets 2 yellow bags` | True | True |
| `totes-0` | `aster gets 2 yellow bags` | True | True |
| `totes-1` | `aster loses 2 red bags` | True | True |

## Step B bound — held-out reuse after cold reload

- Candidate recall: 12/12 (100.0%)
- Objective exact: 12/12 (100.0%)
- Native executed: 12/12 (100.0%)
- Answer correct: 12/12 (100.0%)

| Query | Expanded | Objective exact | Answer correct |
|---|---|---|---:|---:|
| `cobalt-0` | `how many blue pears does aster have` | True | True |
| `cobalt-1` | `aster gets 2 blue apples` | True | True |
| `crates-0` | `aster loses 2 green boxes` | True | True |
| `crates-1` | `how many blue boxes did aster have initially` | True | True |
| `gains-0` | `aster gets 2 blue pears` | True | True |
| `gains-1` | `aster gets 4 green boxes` | True | True |
| `drops-0` | `aster loses 3 yellow bags` | True | True |
| `drops-1` | `aster loses 2 blue cups` | True | True |
| `amber-0` | `how many yellow pears does aster have` | True | True |
| `amber-1` | `aster gets 2 yellow bags` | True | True |
| `totes-0` | `aster gets 2 yellow bags` | True | True |
| `totes-1` | `aster loses 2 red bags` | True | True |

## Step C — bounded library reuse

### Chain definitions without prior library (baseline)

| Episode | Definition | Status |
|---|---|---|
| azure | `azure means cobalt.` | `unresolved` |
| presents | `presents means gains.` | `unresolved` |
| containers | `containers means crates.` | `unresolved` |
| pale | `pale means amber.` | `unresolved` |
| handbags | `handbags means totes.` | `unresolved` |

### Chain definitions with Step B library

| Episode | Definition | Surface -> resolved target | Status | Calibration objective | Native answer |
|---|---|---|---|---:|---:|
| azure | `azure means cobalt.` | `azure` -> `blue` | `bound` | `{'op': 'current', 'owner': 'aster', 'item': 'apples', 'attribute': 'blue'}` | `5` |
| presents | `presents means gains.` | `presents` -> `gets` | `bound` | `{'op': 'add', 'owner': 'aster', 'item': 'apples', 'attribute': 'red', 'quantity': 2}` | `8` |
| containers | `containers means crates.` | `containers` -> `boxes` | `bound` | `{'op': 'current', 'owner': 'aster', 'item': 'boxes', 'attribute': 'green'}` | `6` |
| pale | `pale means amber.` | `pale` -> `yellow` | `bound` | `{'op': 'initial', 'owner': 'aster', 'item': 'pears', 'attribute': 'yellow'}` | `6` |
| handbags | `handbags means totes.` | `handbags` -> `bags` | `bound` | `{'op': 'current', 'owner': 'aster', 'item': 'bags', 'attribute': 'red'}` | `4` |

## Step C composition baseline (no bindings/library)

- Candidate recall: 3/8 (37.5%)
- Objective exact: 0/8 (0.0%)
- Native executed: 0/8 (0.0%)
- Answer correct: 0/8 (0.0%)

| Query | Expanded | Objective exact | Answer correct |
|---|---|---|---:|---:|
| `comp-cobalt-crates-current` | `how many cobalt crates does aster have` | False | False |
| `comp-azure-crates-add` | `aster gets 2 azure crates` | False | False |
| `comp-amber-totes-initial` | `how many amber totes did aster have initially` | False | False |
| `comp-presents-amber-totes` | `aster presents 2 amber totes` | False | False |
| `comp-cobalt-handbags` | `how many cobalt handbags does aster have` | False | False |
| `comp-pale-pears-left` | `how many pale pears does aster have left` | False | False |
| `comp-azure-boxes-initial` | `how many azure boxes did aster have initially` | False | False |
| `comp-loses-azure-crates` | `aster loses 2 azure crates` | False | False |

## Step C composition with library — before reload

- Candidate recall: 8/8 (100.0%)
- Objective exact: 8/8 (100.0%)
- Native executed: 8/8 (100.0%)
- Answer correct: 8/8 (100.0%)

| Query | Expanded | Objective exact | Answer correct |
|---|---|---|---:|---:|
| `comp-cobalt-crates-current` | `how many blue boxes does aster have` | True | True |
| `comp-azure-crates-add` | `aster gets 2 blue boxes` | True | True |
| `comp-amber-totes-initial` | `how many yellow bags did aster have initially` | True | True |
| `comp-presents-amber-totes` | `aster gets 2 yellow bags` | True | True |
| `comp-cobalt-handbags` | `how many blue bags does aster have` | True | True |
| `comp-pale-pears-left` | `how many yellow pears does aster have left` | True | True |
| `comp-azure-boxes-initial` | `how many blue boxes did aster have initially` | True | True |
| `comp-loses-azure-crates` | `aster loses 2 blue boxes` | True | True |

## Step C composition with library — after cold reload

- Candidate recall: 8/8 (100.0%)
- Objective exact: 8/8 (100.0%)
- Native executed: 8/8 (100.0%)
- Answer correct: 8/8 (100.0%)

| Query | Expanded | Objective exact | Answer correct |
|---|---|---|---:|---:|
| `comp-cobalt-crates-current` | `how many blue boxes does aster have` | True | True |
| `comp-azure-crates-add` | `aster gets 2 blue boxes` | True | True |
| `comp-amber-totes-initial` | `how many yellow bags did aster have initially` | True | True |
| `comp-presents-amber-totes` | `aster gets 2 yellow bags` | True | True |
| `comp-cobalt-handbags` | `how many blue bags does aster have` | True | True |
| `comp-pale-pears-left` | `how many yellow pears does aster have left` | True | True |
| `comp-azure-boxes-initial` | `how many blue boxes did aster have initially` | True | True |
| `comp-loses-azure-crates` | `aster loses 2 blue boxes` | True | True |

## Scope and limits

- Step A is inventory only: no training, no network, no inference.
- Step B binds a lexical surface to an existing model concept word from an explicit definition context + native executable calibration; no held-out answers are stored.
- Step C reuses acquired aliases in chained definitions and compositional queries; it is a bounded lexical alias library, not DreamCoder-scale program synthesis or general concept induction.
- All model/checkpoint usage is read-only; persistent journals live only inside this fresh run folder.
- Human semantic audit remains pending; `promotion` remains `NONE`.

