# NEXUS-143R1 — DIAGNOSTIC

Production promotion — none.
Progressive semantic differentiation across attribute, item and action roles with cumulative revision/retraction, on direct-frozen NEXUS-136R4.
Read-only model/checkpoint; isolated progressive journal; no training; no external LLM; no internet.
promotion — `NONE`.

## Step A — inventory and audits

- All components present: `True`
- All interface markers found: `True`
- All 16 checkpoint sidecars unchanged: `True`
- Full audit: `INVENTORY_STEP_A.md` and `inventory.json`

## Checkpoint

- `F:\Project Wall-E\components\TRIL-Nexus\NEXUS-136R4\runs\concept-acquisition-v1\arms\direct-frozen\step-2048.pt`; step `2048`; integrity `True`; unchanged after `True`.
- Historical core unchanged: `True`.

## Integrity, stage and query gates

- Historical core unchanged: `True`
- All 16 checkpoint sidecars intact: `True`
- NEXUS-090R1 access: `11`/`11`
- Native retention match: `True`
- Stage status expectations matched: `True`
- Stage effect expectations matched: `True`
- Stage surface-set expectations matched: `True`
- Stage commit expectations matched: `True`
- Stage retraction expectations matched: `True`
- Recency-only controls matched expected flips: `True`
- Stage-1 partial hypotheses diverged (no forced answer): `True`
- Stage-2 resolved hypotheses answered both queries: `True`
- Final retracted word refused: `True`
- Final retained word query correct: `True`
- Cold reload matches final expectations: `True`
- Journal contains no answer/expected keys: `True`

## Progressive evidence stages

| Stage | Word | Role | Obs | Expected status | Status | Compatible surfaces | Effects | Committed | Retracted |
|---|---|---|---:|---|---|---|---|---:|---:|
| zorb-stage-0 | `zorb` | attribute | 0 | `underdetermined` | `underdetermined` | `['blue', 'green', 'red', 'yellow']` | `[]` | False | False |
| zorb-stage-1 | `zorb` | attribute | 1 | `partial` | `partial` | `['blue', 'green']` | `[]` | False | False |
| zorb-stage-2 | `zorb` | attribute | 2 | `resolved_unique` | `resolved_unique` | `['blue']` | `[]` | True | False |
| zorb-stage-3 | `zorb` | attribute | 3 | `inconsistent` | `inconsistent` | `[]` | `[]` | False | True |
| quill-stage-0 | `quill` | item | 0 | `underdetermined` | `underdetermined` | `['apples', 'bags', 'boxes', 'cups', 'pears', 'pens']` | `[]` | False | False |
| quill-stage-1 | `quill` | item | 1 | `partial` | `partial` | `['boxes', 'cups']` | `[]` | False | False |
| quill-stage-2 | `quill` | item | 2 | `resolved_unique` | `resolved_unique` | `['cups']` | `[]` | True | False |
| quill-stage-3 | `quill` | item | 3 | `resolved_unique` | `resolved_unique` | `['cups']` | `[]` | True | False |
| blims-stage-0 | `blims` | action | 0 | `underdetermined` | `underdetermined` | `['eats', 'gets', 'loses', 'receives']` | `[]` | False | False |
| blims-stage-1 | `blims` | action | 1 | `effect_resolved` | `effect_resolved` | `['gets', 'receives']` | `['add']` | True | False |
| blims-stage-2 | `blims` | action | 2 | `effect_resolved` | `effect_resolved` | `['gets', 'receives']` | `['add']` | True | False |
| blims-stage-3 | `blims` | action | 3 | `inconsistent` | `inconsistent` | `[]` | `[]` | False | True |

## Recency-only controls

| Stream | Expected surface/effect | Result status | Compatible surfaces | Effects | Matches |
|---|---|---|---|---|---:|
| `zorb` | `['green']` / `[]` | `resolved_unique` | `['green']` | `[]` | True |
| `blims` | `['eats', 'loses']` / `['sub']` | `effect_resolved` | `['eats', 'loses']` | `['sub']` | True |

## Held-out queries — baseline (no induction)

- Objective exact: 0/2
- Answer correct: 0/2
- No commitment: 1/2

| Probe | Category | Role | Status | Expanded query | Hypothesis answers | Consensus | Expected | Correct |
|---|---|---|---|---|---|---:|---:|---:|
| `q-zorb-pears` | attribute_resolved_query | attribute | `evaluated` | `how many zorb pears does aster have?` | `{}` | `2` | `4` | False |
| `q-quill-cups` | item_resolved_query | item | `evaluated` | `how many blue quill does aster have?` | `{}` | `None` | `7` | False |

## Held-out queries — stage-1 partial hypotheses (should diverge, no forced answer)

- Objective exact: 0/2
- Answer correct: 0/2
- No commitment: 2/2

| Probe | Category | Role | Status | Expanded query | Hypothesis answers | Consensus | Expected | Correct |
|---|---|---|---|---|---|---:|---:|---:|
| `q-zorb-pears` | attribute_resolved_query | attribute | `hypothesis_divergence` | `how many blue pears does aster have` | `{'blue': 4, 'green': 2}` | `None` | `4` | False |
| `q-quill-cups` | item_resolved_query | item | `hypothesis_divergence` | `how many blue boxes does aster have` | `{'boxes': 3, 'cups': 7}` | `None` | `7` | False |

## Held-out queries — stage-2 resolved hypotheses

- Objective exact: 2/2
- Answer correct: 2/2
- No commitment: 0/2

| Probe | Category | Role | Status | Expanded query | Hypothesis answers | Consensus | Expected | Correct |
|---|---|---|---|---|---|---:|---:|---:|
| `q-zorb-pears` | attribute_resolved_query | attribute | `evaluated` | `how many blue pears does aster have` | `{'blue': 4}` | `4` | `4` | True |
| `q-quill-cups` | item_resolved_query | item | `evaluated` | `how many blue cups does aster have` | `{'cups': 7}` | `7` | `7` | True |

## Held-out queries — final journal before cold reload

- Objective exact: 1/2
- Answer correct: 1/2
- No commitment: 1/2

| Probe | Category | Role | Status | Expanded query | Hypothesis answers | Consensus | Expected | Correct |
|---|---|---|---|---|---|---:|---:|---:|
| `q-zorb-pears` | attribute_resolved_query | attribute | `no_commitment` | `None` | `{}` | `None` | `4` | False |
| `q-quill-cups` | item_resolved_query | item | `evaluated` | `how many blue cups does aster have` | `{'cups': 7}` | `7` | `7` | True |

## Held-out queries — final journal after cold reload

- Objective exact: 1/2
- Answer correct: 1/2
- No commitment: 1/2

| Probe | Category | Role | Status | Expanded query | Hypothesis answers | Consensus | Expected | Correct |
|---|---|---|---|---|---|---:|---:|---:|
| `q-zorb-pears` | attribute_resolved_query | attribute | `no_commitment` | `None` | `{}` | `None` | `4` | False |
| `q-quill-cups` | item_resolved_query | item | `evaluated` | `how many blue cups does aster have` | `{'cups': 7}` | `7` | `7` | True |

## Role and attribution audit

- **hypothesis_enumeration_owner**: external_python_capability_code
- **native_hrl_did_hypothesis_enumeration**: False
- **native_hrl_contract_planner_used**: False
- **native_role**: frozen direct-frozen model parses substituted queries/action utterances; native VM/Frontier executes and verifies candidate objectives
- **role_audit**: {'attribute_hypothesis_space': ['blue', 'green', 'red', 'yellow'], 'item_hypothesis_space': ['apples', 'bags', 'boxes', 'cups', 'pears', 'pens'], 'action_hypothesis_space': ['eats', 'gets', 'loses', 'receives'], 'distinguishable_native_semantics': {'attributes': 'distinct counts in multi-color worlds -> unique surface resolvable', 'items': 'distinct counts in multi-item worlds -> unique surface resolvable', 'actions': 'gets/receives share native add; loses/eats share native sub -> quantity evidence cannot distinguish lexical synonyms; ceiling reported'}, 'attribution': 'Hypothesis enumeration/update remains external Python capability code; frozen model parses substituted utterances; native VM executes/verifies. No native HRL hypothesis generation is claimed in NEXUS-143.', 'evidence_status': 'Observation worlds and observed answers/finals are structured independent evidence; unconstrained natural conversation extraction not demonstrated.'}
- **note**: NEXUS-143R1 extends progressive differentiation to attribute and item roles; pipeline results are not a claim of native core hypothesis generation.

## Scope and limits

- Evidence remains structured independent observations (world/query substitution + observed answer, or initial state + action utterance + observed final); unconstrained natural-conversation evidence extraction is NOT demonstrated.
- Hypothesis spaces are the frozen model lexicons: 4 attributes, 6 items, 4 transitive action surfaces. Hypothesis enumeration/update is external Python capability code; frozen model parses substituted utterances and native VM executes/verifies. No native HRL hypothesis generation is claimed.
- Native inventory VM supports at most 4 distinct inventory groups per world; quill worlds use 4 groups and absent candidates simply fail native execution.
- Attribute/item native semantics are distinguishable, allowing unique resolution; action synonyms `gets`/`receives` and `loses`/`eats` share native quantity effects, so quantity evidence cannot distinguish lexical synonyms (ceiling reported).
- Stage-1 partial hypotheses are retained and only answer when all compatible hypotheses agree; divergent partial sets produce no commitment.
- `zorb` and `blims` final contradictions retract provisional commitments; `quill` remains resolved in final journal; cold reload uses final journal only.
- No training, no external LLM, no internet; all checkpoints read-only; human semantic audit remains pending; `promotion` remains `NONE`.

