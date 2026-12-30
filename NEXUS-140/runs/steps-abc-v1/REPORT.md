# NEXUS-140 — DIAGNOSTIC

Production promotion — none.
Harder Steps A/B/C with direct-frozen NEXUS-136R4: noisy/multi-definition binding, fail-closed negatives, deeper chains and larger composition library.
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
- Negative definitions created no binding: `True`
- Negative definitions matched expected fail-closed status: `True`
- Library unchanged after negative probes: `True`

## Step B — noisy/multi-definition binding (direct-frozen)

| Episode | Group | Surface -> concept word | Status | Calibration objective | Native answer |
|---|---|---|---|---:|---:|
| navy | noisy_definition | `navy` -> `blue` | `bound` | `{'op': 'current', 'owner': 'aster', 'item': 'apples', 'attribute': 'blue'}` | `5` |
| emerald | noisy_definition | `emerald` -> `green` | `bound` | `{'op': 'current', 'owner': 'aster', 'item': 'boxes', 'attribute': 'green'}` | `6` |
| crimson | noisy_definition | `crimson` -> `red` | `bound` | `{'op': 'current', 'owner': 'aster', 'item': 'pens', 'attribute': 'red'}` | `7` |
| saffron | noisy_definition | `saffron` -> `yellow` | `bound` | `{'op': 'initial', 'owner': 'aster', 'item': 'bags', 'attribute': 'yellow'}` | `6` |
| pouches | noisy_definition | `pouches` -> `bags` | `bound` | `{'op': 'current', 'owner': 'aster', 'item': 'bags', 'attribute': 'red'}` | `4` |
| bundles | noisy_definition | `bundles` -> `boxes` | `bound` | `{'op': 'current', 'owner': 'aster', 'item': 'boxes', 'attribute': 'green'}` | `5` |
| tubs | noisy_definition | `tubs` -> `cups` | `bound` | `{'op': 'current', 'owner': 'aster', 'item': 'cups', 'attribute': 'blue'}` | `5` |
| tomes | noisy_definition | `tomes` -> `pens` | `bound` | `{'op': 'current', 'owner': 'aster', 'item': 'pens', 'attribute': 'yellow'}` | `4` |
| indigo | multi_definition_context | `indigo` -> `blue` | `bound` | `{'op': 'current', 'owner': 'aster', 'item': 'apples', 'attribute': 'blue'}` | `5` |
| ochre | multi_definition_context | `ochre` -> `yellow` | `bound` | `{'op': 'initial', 'owner': 'aster', 'item': 'pears', 'attribute': 'yellow'}` | `6` |
| sacks | multi_definition_context | `sacks` -> `bags` | `bound` | `{'op': 'current', 'owner': 'aster', 'item': 'bags', 'attribute': 'red'}` | `4` |
| vessels | multi_definition_context | `vessels` -> `cups` | `bound` | `{'op': 'current', 'owner': 'aster', 'item': 'cups', 'attribute': 'blue'}` | `5` |
| obtains | multi_definition_context | `obtains` -> `gets` | `bound` | `{'op': 'add', 'owner': 'aster', 'item': 'apples', 'attribute': 'red', 'quantity': 2}` | `8` |
| discards | multi_definition_context | `discards` -> `loses` | `bound` | `{'op': 'sub', 'owner': 'aster', 'item': 'boxes', 'attribute': 'green', 'quantity': 2}` | `5` |
| collects | multi_definition_context | `collects` -> `receives` | `bound` | `{'op': 'add', 'owner': 'aster', 'item': 'apples', 'attribute': 'red', 'quantity': 2}` | `7` |
| consumes | multi_definition_context | `consumes` -> `eats` | `bound` | `{'op': 'sub', 'owner': 'aster', 'item': 'pears', 'attribute': 'blue', 'quantity': 2}` | `4` |

### Fail-closed negative definitions (with library)

| Episode | Definition | Status | Expected | Existing -> proposed |
|---|---|---|---|---|
| neg-slate-alternatives | `slate means blue or red.` | `ambiguous` | `ambiguous` | `None` -> `None` |
| neg-taupe-conjunction | `taupe means green and yellow.` | `ambiguous` | `ambiguous` | `None` -> `None` |
| neg-cobalt-unknown-target | `cobalt means qwerty.` | `unresolved` | `unresolved` | `None` -> `None` |
| neg-zinc-self-reference | `zinc means zinc.` | `unresolved` | `unresolved` | `None` -> `None` |
| neg-missing-surface | `means blue.` | `unresolved` | `unresolved` | `None` -> `None` |
| neg-conflict-navy-red | `navy means red.` | `conflict` | `conflict` | `blue` -> `red` |
| neg-conflict-pouches-boxes | `pouches means boxes.` | `conflict` | `conflict` | `bags` -> `boxes` |

## Step B baseline (no bindings)

- Candidate recall: 11/16 (68.8%)
- Objective exact: 5/16 (31.2%)
- Native executed: 7/16 (43.8%)
- Answer correct: 5/16 (31.2%)

| Query | Expanded | Objective exact | Answer correct |
|---|---|---|---:|---:|
| `base-navy-0` | `how many navy pears does aster have` | False | False |
| `base-emerald-0` | `aster gets 2 emerald boxes` | True | True |
| `base-crimson-0` | `aster loses 3 crimson pens` | False | False |
| `base-saffron-0` | `how many saffron cups does aster have` | False | False |
| `base-pouches-0` | `aster receives 2 blue pouches` | True | True |
| `base-bundles-0` | `how many blue bundles did aster have initially` | False | False |
| `base-tubs-0` | `aster eats 2 red tubs` | False | False |
| `base-tomes-0` | `how many red tomes does aster have left` | False | False |
| `base-indigo-0` | `aster gets 2 indigo pears` | False | False |
| `base-ochre-0` | `how many ochre bags does aster have` | False | False |
| `base-sacks-0` | `aster loses 2 green sacks` | True | True |
| `base-vessels-0` | `how many yellow vessels did aster have initially` | False | False |
| `base-obtains-0` | `aster obtains 3 blue boxes` | True | True |
| `base-discards-0` | `aster discards 2 yellow bags` | False | False |
| `base-collects-0` | `aster collects 3 green cups` | True | True |
| `base-consumes-0` | `aster consumes 3 red pens` | False | False |

## Step B bound — held-out reuse before reload

- Candidate recall: 16/16 (100.0%)
- Objective exact: 16/16 (100.0%)
- Native executed: 16/16 (100.0%)
- Answer correct: 16/16 (100.0%)

| Query | Expanded | Objective exact | Answer correct |
|---|---|---|---:|---:|
| `base-navy-0` | `how many blue pears does aster have` | True | True |
| `base-emerald-0` | `aster gets 2 green boxes` | True | True |
| `base-crimson-0` | `aster loses 3 red pens` | True | True |
| `base-saffron-0` | `how many yellow cups does aster have` | True | True |
| `base-pouches-0` | `aster receives 2 blue bags` | True | True |
| `base-bundles-0` | `how many blue boxes did aster have initially` | True | True |
| `base-tubs-0` | `aster eats 2 red cups` | True | True |
| `base-tomes-0` | `how many red pens does aster have left` | True | True |
| `base-indigo-0` | `aster gets 2 blue pears` | True | True |
| `base-ochre-0` | `how many yellow bags does aster have` | True | True |
| `base-sacks-0` | `aster loses 2 green bags` | True | True |
| `base-vessels-0` | `how many yellow cups did aster have initially` | True | True |
| `base-obtains-0` | `aster gets 3 blue boxes` | True | True |
| `base-discards-0` | `aster loses 2 yellow bags` | True | True |
| `base-collects-0` | `aster receives 3 green cups` | True | True |
| `base-consumes-0` | `aster eats 3 red pens` | True | True |

## Step B bound — held-out reuse after cold reload

- Candidate recall: 16/16 (100.0%)
- Objective exact: 16/16 (100.0%)
- Native executed: 16/16 (100.0%)
- Answer correct: 16/16 (100.0%)

| Query | Expanded | Objective exact | Answer correct |
|---|---|---|---:|---:|
| `base-navy-0` | `how many blue pears does aster have` | True | True |
| `base-emerald-0` | `aster gets 2 green boxes` | True | True |
| `base-crimson-0` | `aster loses 3 red pens` | True | True |
| `base-saffron-0` | `how many yellow cups does aster have` | True | True |
| `base-pouches-0` | `aster receives 2 blue bags` | True | True |
| `base-bundles-0` | `how many blue boxes did aster have initially` | True | True |
| `base-tubs-0` | `aster eats 2 red cups` | True | True |
| `base-tomes-0` | `how many red pens does aster have left` | True | True |
| `base-indigo-0` | `aster gets 2 blue pears` | True | True |
| `base-ochre-0` | `how many yellow bags does aster have` | True | True |
| `base-sacks-0` | `aster loses 2 green bags` | True | True |
| `base-vessels-0` | `how many yellow cups did aster have initially` | True | True |
| `base-obtains-0` | `aster gets 3 blue boxes` | True | True |
| `base-discards-0` | `aster loses 2 yellow bags` | True | True |
| `base-collects-0` | `aster receives 3 green cups` | True | True |
| `base-consumes-0` | `aster eats 3 red pens` | True | True |

## Step C — deeper chains and larger library

### Chain definitions without prior library (baseline)

| Episode | Definition | Status |
|---|---|---|
| azure | `azure means navy.` | `unresolved` |
| cerulean | `cerulean means azure.` | `unresolved` |
| ultramarine | `ultramarine means cerulean.` | `unresolved` |
| scarlet | `scarlet means crimson.` | `unresolved` |
| vermilion | `vermilion means scarlet.` | `unresolved` |
| jade | `jade means emerald.` | `unresolved` |
| mint | `mint means jade.` | `unresolved` |
| pales | `pales means ochre.` | `unresolved` |
| ivory | `ivory means pales.` | `unresolved` |
| gains | `gains means obtains.` | `unresolved` |
| presents | `presents means gains.` | `unresolved` |
| forfeits | `forfeits means discards.` | `unresolved` |
| rejects | `rejects means forfeits.` | `unresolved` |
| hoards | `hoards means sacks.` | `unresolved` |
| flagons | `flagons means vessels.` | `unresolved` |
| finishes | `finishes means consumes.` | `unresolved` |

### Chain definitions with library

| Episode | Definition | Surface -> resolved target | Status | Calibration objective | Native answer |
|---|---|---|---|---:|---:|
| azure | `azure means navy.` | `azure` -> `blue` | `bound` | `{'op': 'current', 'owner': 'aster', 'item': 'apples', 'attribute': 'blue'}` | `5` |
| cerulean | `cerulean means azure.` | `cerulean` -> `blue` | `bound` | `{'op': 'current', 'owner': 'aster', 'item': 'boxes', 'attribute': 'blue'}` | `6` |
| ultramarine | `ultramarine means cerulean.` | `ultramarine` -> `blue` | `bound` | `{'op': 'current', 'owner': 'aster', 'item': 'pears', 'attribute': 'blue'}` | `4` |
| scarlet | `scarlet means crimson.` | `scarlet` -> `red` | `bound` | `{'op': 'current', 'owner': 'aster', 'item': 'apples', 'attribute': 'red'}` | `5` |
| vermilion | `vermilion means scarlet.` | `vermilion` -> `red` | `bound` | `{'op': 'current', 'owner': 'aster', 'item': 'pens', 'attribute': 'red'}` | `7` |
| jade | `jade means emerald.` | `jade` -> `green` | `bound` | `{'op': 'current', 'owner': 'aster', 'item': 'boxes', 'attribute': 'green'}` | `6` |
| mint | `mint means jade.` | `mint` -> `green` | `bound` | `{'op': 'current', 'owner': 'aster', 'item': 'bags', 'attribute': 'green'}` | `4` |
| pales | `pales means ochre.` | `pales` -> `yellow` | `bound` | `{'op': 'current', 'owner': 'aster', 'item': 'pears', 'attribute': 'yellow'}` | `6` |
| ivory | `ivory means pales.` | `ivory` -> `yellow` | `bound` | `{'op': 'current', 'owner': 'aster', 'item': 'apples', 'attribute': 'yellow'}` | `5` |
| gains | `gains means obtains.` | `gains` -> `gets` | `bound` | `{'op': 'add', 'owner': 'aster', 'item': 'apples', 'attribute': 'red', 'quantity': 2}` | `8` |
| presents | `presents means gains.` | `presents` -> `gets` | `bound` | `{'op': 'add', 'owner': 'aster', 'item': 'pears', 'attribute': 'blue', 'quantity': 2}` | `6` |
| forfeits | `forfeits means discards.` | `forfeits` -> `loses` | `bound` | `{'op': 'sub', 'owner': 'aster', 'item': 'boxes', 'attribute': 'green', 'quantity': 2}` | `5` |
| rejects | `rejects means forfeits.` | `rejects` -> `loses` | `bound` | `{'op': 'sub', 'owner': 'aster', 'item': 'bags', 'attribute': 'yellow', 'quantity': 2}` | `6` |
| hoards | `hoards means sacks.` | `hoards` -> `bags` | `bound` | `{'op': 'current', 'owner': 'aster', 'item': 'bags', 'attribute': 'red'}` | `4` |
| flagons | `flagons means vessels.` | `flagons` -> `cups` | `bound` | `{'op': 'current', 'owner': 'aster', 'item': 'cups', 'attribute': 'blue'}` | `5` |
| finishes | `finishes means consumes.` | `finishes` -> `eats` | `bound` | `{'op': 'sub', 'owner': 'aster', 'item': 'apples', 'attribute': 'red', 'quantity': 2}` | `4` |

## Step C composition baseline (no bindings/library)

- Candidate recall: 4/12 (33.3%)
- Objective exact: 2/12 (16.7%)
- Native executed: 2/12 (16.7%)
- Answer correct: 2/12 (16.7%)

| Query | Expanded | Objective exact | Answer correct |
|---|---|---|---:|---:|
| `comp-cerulean-bundles` | `how many cerulean bundles does aster have` | False | False |
| `comp-ultramarine-add` | `aster gets 2 ultramarine bundles` | False | False |
| `comp-vermilion-tomes` | `how many vermilion tomes does aster have` | False | False |
| `comp-mint-sacks-initial` | `how many mint sacks did aster have initially` | True | True |
| `comp-presents-ivory` | `aster presents 2 ivory pears` | False | False |
| `comp-crimson-pouches` | `how many crimson pouches does aster have` | False | False |
| `comp-rejects-emerald` | `aster rejects 2 emerald bundles` | False | False |
| `comp-azure-vessels-left` | `how many azure vessels does aster have left` | False | False |
| `comp-forfeits-saffron` | `aster forfeits 2 saffron sacks` | False | False |
| `comp-pales-apples` | `how many pales apples does aster have` | False | False |
| `comp-hoards-red` | `how many red hoards does aster have` | True | True |
| `comp-scarlet-tomes-loses` | `aster loses 2 scarlet tomes` | False | False |

## Step C composition with library — before reload

- Candidate recall: 12/12 (100.0%)
- Objective exact: 12/12 (100.0%)
- Native executed: 12/12 (100.0%)
- Answer correct: 12/12 (100.0%)

| Query | Expanded | Objective exact | Answer correct |
|---|---|---|---:|---:|
| `comp-cerulean-bundles` | `how many blue boxes does aster have` | True | True |
| `comp-ultramarine-add` | `aster gets 2 blue boxes` | True | True |
| `comp-vermilion-tomes` | `how many red pens does aster have` | True | True |
| `comp-mint-sacks-initial` | `how many green bags did aster have initially` | True | True |
| `comp-presents-ivory` | `aster gets 2 yellow pears` | True | True |
| `comp-crimson-pouches` | `how many red bags does aster have` | True | True |
| `comp-rejects-emerald` | `aster loses 2 green boxes` | True | True |
| `comp-azure-vessels-left` | `how many blue cups does aster have left` | True | True |
| `comp-forfeits-saffron` | `aster loses 2 yellow bags` | True | True |
| `comp-pales-apples` | `how many yellow apples does aster have` | True | True |
| `comp-hoards-red` | `how many red bags does aster have` | True | True |
| `comp-scarlet-tomes-loses` | `aster loses 2 red pens` | True | True |

## Step C composition with library — after cold reload

- Candidate recall: 12/12 (100.0%)
- Objective exact: 12/12 (100.0%)
- Native executed: 12/12 (100.0%)
- Answer correct: 12/12 (100.0%)

| Query | Expanded | Objective exact | Answer correct |
|---|---|---|---:|---:|
| `comp-cerulean-bundles` | `how many blue boxes does aster have` | True | True |
| `comp-ultramarine-add` | `aster gets 2 blue boxes` | True | True |
| `comp-vermilion-tomes` | `how many red pens does aster have` | True | True |
| `comp-mint-sacks-initial` | `how many green bags did aster have initially` | True | True |
| `comp-presents-ivory` | `aster gets 2 yellow pears` | True | True |
| `comp-crimson-pouches` | `how many red bags does aster have` | True | True |
| `comp-rejects-emerald` | `aster loses 2 green boxes` | True | True |
| `comp-azure-vessels-left` | `how many blue cups does aster have left` | True | True |
| `comp-forfeits-saffron` | `aster loses 2 yellow bags` | True | True |
| `comp-pales-apples` | `how many yellow apples does aster have` | True | True |
| `comp-hoards-red` | `how many red bags does aster have` | True | True |
| `comp-scarlet-tomes-loses` | `aster loses 2 red pens` | True | True |

## Scope and limits

- Step A is inventory only: no training, no network, no inference.
- Step B definitions are explicit context; binding is anchored to the local `surface means target` entry and verified natively; no held-out answers are stored.
- Negative definitions test fail-closed behavior: ambiguity, unknown/self target, missing surface and conflict with an existing binding.
- Step C is a bounded lexical alias library (depth up to 3) with compositional queries; it is not DreamCoder-scale program synthesis or autonomous concept induction.
- All model/checkpoint usage is read-only; persistent journals live only inside this fresh run folder.
- Human semantic audit remains pending; `promotion` remains `NONE`.

