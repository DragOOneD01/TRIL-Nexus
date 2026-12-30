# NEXUS-141 — DIAGNOSTIC

Production promotion — none.
Semantic induction from observed consequences with direct-frozen NEXUS-136R4: no explicit definitions for new action words; native execution verifies hypotheses against observed final quantities.
Read-only model/checkpoint; isolated induced journal; no training; no external LLM; no internet.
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
- Induction expected status matched: `True`
- Induction expected effects matched: `True`
- Effect-only claim (no full verb meaning claimed): `True`
- Inconsistent observations created no commitment: `True`
- Journal contains no answer/expected keys: `True`

## Consequence-based action induction (no explicit definitions)

| Episode | Word | Expected status | Status | Compatible surfaces | Compatible effects | Unique surface? | Full verb meaning claimed? |
|---|---|---|---|---|---|---:|---:|
| daxes | `daxes` | `effect_resolved` | `effect_resolved` | `['gets', 'receives']` | `['add']` | False | False |
| blorps | `blorps` | `effect_resolved` | `effect_resolved` | `['eats', 'loses']` | `['sub']` | False | False |
| zaps | `zaps` | `inconsistent` | `inconsistent` | `[]` | `[]` | False | False |
| plinks | `plinks` | `inconsistent` | `inconsistent` | `[]` | `[]` | False | False |

### Observations for `daxes`

| Obs | Action utterance | Initial state | Observed final |
|---|---|---|---:|
| daxes-obs-0 | `aster daxes 3 red apples.` | `[{'op': 'init', 'owner': 'aster', 'item': 'apples', 'attribute': 'red', 'quantity': 5}]` | 8 |
| daxes-obs-1 | `mira daxes 2 blue boxes.` | `[{'op': 'init', 'owner': 'mira', 'item': 'boxes', 'attribute': 'blue', 'quantity': 7}]` | 9 |

### Observations for `blorps`

| Obs | Action utterance | Initial state | Observed final |
|---|---|---|---:|
| blorps-obs-0 | `aster blorps 2 red pens.` | `[{'op': 'init', 'owner': 'aster', 'item': 'pens', 'attribute': 'red', 'quantity': 9}]` | 7 |
| blorps-obs-1 | `mira blorps 3 green bags.` | `[{'op': 'init', 'owner': 'mira', 'item': 'bags', 'attribute': 'green', 'quantity': 10}]` | 7 |

### Observations for `zaps`

| Obs | Action utterance | Initial state | Observed final |
|---|---|---|---:|
| zaps-obs-0 | `aster zaps 3 red apples.` | `[{'op': 'init', 'owner': 'aster', 'item': 'apples', 'attribute': 'red', 'quantity': 5}]` | 9 |

### Observations for `plinks`

| Obs | Action utterance | Initial state | Observed final |
|---|---|---|---:|
| plinks-obs-0 | `aster plinks 2 red apples.` | `[{'op': 'init', 'owner': 'aster', 'item': 'apples', 'attribute': 'red', 'quantity': 5}]` | 7 |
| plinks-obs-1 | `mira plinks 3 blue boxes.` | `[{'op': 'init', 'owner': 'mira', 'item': 'boxes', 'attribute': 'blue', 'quantity': 8}]` | 5 |

## Held-out queries — baseline (no induction)

- Objective exact: 6/6 (100.0%)
- Action objective exact: 3/6 (50.0%)
- Native executed: 6/6 (100.0%)
- Answer correct: 3/6 (50.0%)

| Probe | Category | Status | Expanded action | Action obj exact | Query obj exact | Hypothesis answers | Consensus | Expected | Correct |
|---|---|---|---|---:|---:|---|---:|---:|---:|
| `q-daxes-chatgpt-wording` | chatgpt_exact_wording | `evaluated` | `john daxes 6 green cups` | True | True | `{}` | `10` | `10` | True |
| `q-daxes-canonical` | canonical_template | `evaluated` | `john daxes 6 green cups` | True | True | `{}` | `10` | `10` | True |
| `q-daxes-bags` | unseen_combination | `evaluated` | `aster daxes 3 yellow bags` | True | True | `{}` | `8` | `8` | True |
| `q-blorps-pens` | canonical_template | `evaluated` | `john blorps 2 red pens` | False | True | `{}` | `11` | `7` | False |
| `q-blorps-initial` | initial_query | `evaluated` | `aster blorps 3 green bags` | False | True | `{}` | `8` | `8` | False |
| `q-blorps-apples` | unseen_combination | `evaluated` | `aster blorps 2 red apples` | False | True | `{}` | `8` | `4` | False |

## Held-out queries — induced before cold reload

- Objective exact: 6/6 (100.0%)
- Action objective exact: 6/6 (100.0%)
- Native executed: 6/6 (100.0%)
- Answer correct: 6/6 (100.0%)

| Probe | Category | Status | Expanded action | Action obj exact | Query obj exact | Hypothesis answers | Consensus | Expected | Correct |
|---|---|---|---|---:|---:|---|---:|---:|---:|
| `q-daxes-chatgpt-wording` | chatgpt_exact_wording | `evaluated` | `john gets 6 green cups` | True | True | `{'gets': 10, 'receives': 10}` | `10` | `10` | True |
| `q-daxes-canonical` | canonical_template | `evaluated` | `john gets 6 green cups` | True | True | `{'gets': 10, 'receives': 10}` | `10` | `10` | True |
| `q-daxes-bags` | unseen_combination | `evaluated` | `aster gets 3 yellow bags` | True | True | `{'gets': 8, 'receives': 8}` | `8` | `8` | True |
| `q-blorps-pens` | canonical_template | `evaluated` | `john eats 2 red pens` | True | True | `{'eats': 7, 'loses': 7}` | `7` | `7` | True |
| `q-blorps-initial` | initial_query | `evaluated` | `aster eats 3 green bags` | True | True | `{'eats': 8, 'loses': 8}` | `8` | `8` | True |
| `q-blorps-apples` | unseen_combination | `evaluated` | `aster eats 2 red apples` | True | True | `{'eats': 4, 'loses': 4}` | `4` | `4` | True |

## Held-out queries — induced after cold reload

- Objective exact: 6/6 (100.0%)
- Action objective exact: 6/6 (100.0%)
- Native executed: 6/6 (100.0%)
- Answer correct: 6/6 (100.0%)

| Probe | Category | Status | Expanded action | Action obj exact | Query obj exact | Hypothesis answers | Consensus | Expected | Correct |
|---|---|---|---|---:|---:|---|---:|---:|---:|
| `q-daxes-chatgpt-wording` | chatgpt_exact_wording | `evaluated` | `john gets 6 green cups` | True | True | `{'gets': 10, 'receives': 10}` | `10` | `10` | True |
| `q-daxes-canonical` | canonical_template | `evaluated` | `john gets 6 green cups` | True | True | `{'gets': 10, 'receives': 10}` | `10` | `10` | True |
| `q-daxes-bags` | unseen_combination | `evaluated` | `aster gets 3 yellow bags` | True | True | `{'gets': 8, 'receives': 8}` | `8` | `8` | True |
| `q-blorps-pens` | canonical_template | `evaluated` | `john eats 2 red pens` | True | True | `{'eats': 7, 'loses': 7}` | `7` | `7` | True |
| `q-blorps-initial` | initial_query | `evaluated` | `aster eats 3 green bags` | True | True | `{'eats': 8, 'loses': 8}` | `8` | `8` | True |
| `q-blorps-apples` | unseen_combination | `evaluated` | `aster eats 2 red apples` | True | True | `{'eats': 4, 'loses': 4}` | `4` | `4` | True |

## Scope and limits

- No explicit `X means Y` definition is supplied for the new action words; hypotheses are induced from independent initial states + observed final quantities and native consequence checks.
- Observation initial/final quantities are treated as independent evidence (parser advisory); the action utterance and query are parsed by the frozen model after candidate substitution.
- Hypothesis space is bounded to the frozen model known transitive action surfaces (`gets`, `receives`, `loses`, `eats`); this is not general program synthesis or open-ended concept discovery.
- Induction resolves a quantitative effect class (`add`/`sub`), not full lexical verb meaning: `daxes` compatible with `gets`/`receives` does not prove receive vs buy vs find.
- Color attributes are present in observation utterances because the frozen model grammar requires an attribute concept; this is a controlled extension of the example wording.
- The exact ChatGPT query wording (`have now?`) is evaluated separately from the canonical trained template (`have left?`).
- No training, no external LLM, no internet; all checkpoints read-only; human semantic audit remains pending; `promotion` remains `NONE`.

