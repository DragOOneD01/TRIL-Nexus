# NEXUS-142R2 — DIAGNOSTIC

Production promotion — none.
Progressive evidence differentiation with cumulative hypothesis revision and explicit pipeline-vs-HRL attribution control, on direct-frozen NEXUS-136R4.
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

## Integrity, stage and attribution gates

- Historical core unchanged: `True`
- All 16 checkpoint sidecars intact: `True`
- NEXUS-090R1 access: `11`/`11`
- Native retention match: `True`
- Stage status expectations matched: `True`
- Stage effect expectations matched: `True`
- Stage surface-set expectations matched: `True`
- Stage commit expectations matched: `True`
- Stage retraction expectations matched: `True`
- External and HRL-planned arm results identical on all stages: `True`
- HRL contract planner invoked (controller calls > 0): `True`
- External arm controller calls == 0: `True`
- Recency-only control diverged as expected: `True`
- Provisional maves query answered before contradiction: `True`
- Final maves query refused after contradiction: `True`
- Final vorns queries correct: `True`
- Journal contains no answer/expected keys: `True`

## Progressive evidence stages

| Stage | Word | Obs | Expected status | Status | Compatible surfaces | Effects | Committed | Retracted | Arms match | HRL calls | External calls |
|---|---|---:|---|---|---|---|---:|---:|---:|---:|---:|
| maves-stage-0 | `maves` | 0 | `underdetermined` | `underdetermined` | `['eats', 'gets', 'loses', 'receives']` | `[]` | False | False | True | 9 | 0 |
| maves-stage-1 | `maves` | 1 | `effect_resolved` | `effect_resolved` | `['gets', 'receives']` | `['add']` | True | False | True | 9 | 0 |
| maves-stage-2 | `maves` | 2 | `effect_resolved` | `effect_resolved` | `['gets', 'receives']` | `['add']` | True | False | True | 9 | 0 |
| maves-stage-3 | `maves` | 3 | `inconsistent` | `inconsistent` | `[]` | `[]` | False | True | True | 9 | 0 |
| vorns-stage-1 | `vorns` | 1 | `effect_resolved` | `effect_resolved` | `['eats', 'loses']` | `['sub']` | True | False | True | 9 | 0 |
| vorns-stage-2 | `vorns` | 2 | `effect_resolved` | `effect_resolved` | `['eats', 'loses']` | `['sub']` | True | False | True | 9 | 0 |
| vorns-stage-3 | `vorns` | 3 | `effect_resolved` | `effect_resolved` | `['eats', 'loses']` | `['sub']` | True | False | True | 9 | 0 |
| zaps-stage-1 | `zaps` | 1 | `inconsistent` | `inconsistent` | `[]` | `[]` | False | False | True | 9 | 0 |

### Evidence at `maves-stage-1`

| Obs | Action utterance | Initial state | Observed final |
|---|---|---|---:|
| maves-obs-0 | `aster maves 3 red apples.` | `[{'op': 'init', 'owner': 'aster', 'item': 'apples', 'attribute': 'red', 'quantity': 5}]` | 8 |

### Evidence at `maves-stage-2`

| Obs | Action utterance | Initial state | Observed final |
|---|---|---|---:|
| maves-obs-0 | `aster maves 3 red apples.` | `[{'op': 'init', 'owner': 'aster', 'item': 'apples', 'attribute': 'red', 'quantity': 5}]` | 8 |
| maves-obs-1 | `mira maves 2 blue boxes.` | `[{'op': 'init', 'owner': 'mira', 'item': 'boxes', 'attribute': 'blue', 'quantity': 7}]` | 9 |

### Evidence at `maves-stage-3`

| Obs | Action utterance | Initial state | Observed final |
|---|---|---|---:|
| maves-obs-0 | `aster maves 3 red apples.` | `[{'op': 'init', 'owner': 'aster', 'item': 'apples', 'attribute': 'red', 'quantity': 5}]` | 8 |
| maves-obs-1 | `mira maves 2 blue boxes.` | `[{'op': 'init', 'owner': 'mira', 'item': 'boxes', 'attribute': 'blue', 'quantity': 7}]` | 9 |
| maves-obs-2 | `aster maves 3 red apples.` | `[{'op': 'init', 'owner': 'aster', 'item': 'apples', 'attribute': 'red', 'quantity': 9}]` | 6 |

### Evidence at `vorns-stage-1`

| Obs | Action utterance | Initial state | Observed final |
|---|---|---|---:|
| vorns-obs-0 | `aster vorns 2 red pens.` | `[{'op': 'init', 'owner': 'aster', 'item': 'pens', 'attribute': 'red', 'quantity': 9}]` | 7 |

### Evidence at `vorns-stage-2`

| Obs | Action utterance | Initial state | Observed final |
|---|---|---|---:|
| vorns-obs-0 | `aster vorns 2 red pens.` | `[{'op': 'init', 'owner': 'aster', 'item': 'pens', 'attribute': 'red', 'quantity': 9}]` | 7 |
| vorns-obs-1 | `mira vorns 3 green bags.` | `[{'op': 'init', 'owner': 'mira', 'item': 'bags', 'attribute': 'green', 'quantity': 10}]` | 7 |

### Evidence at `vorns-stage-3`

| Obs | Action utterance | Initial state | Observed final |
|---|---|---|---:|
| vorns-obs-0 | `aster vorns 2 red pens.` | `[{'op': 'init', 'owner': 'aster', 'item': 'pens', 'attribute': 'red', 'quantity': 9}]` | 7 |
| vorns-obs-1 | `mira vorns 3 green bags.` | `[{'op': 'init', 'owner': 'mira', 'item': 'bags', 'attribute': 'green', 'quantity': 10}]` | 7 |
| vorns-obs-2 | `aster vorns 4 blue cups.` | `[{'op': 'init', 'owner': 'aster', 'item': 'cups', 'attribute': 'blue', 'quantity': 8}]` | 4 |

### Evidence at `zaps-stage-1`

| Obs | Action utterance | Initial state | Observed final |
|---|---|---|---:|
| zaps-obs-0 | `aster zaps 3 red apples.` | `[{'op': 'init', 'owner': 'aster', 'item': 'apples', 'attribute': 'red', 'quantity': 5}]` | 9 |

## Recency-only control (maves final contradictory observation only)

- Result: `{'word': 'maves', 'status': 'effect_resolved', 'compatible_surfaces': ['eats', 'loses'], 'compatible_effects': ['sub'], 'unique_surface': False, 'effect_resolved': True, 'full_verb_meaning_claimed': False, 'hypothesis_space': ['eats', 'gets', 'loses', 'receives'], 'observation_ids': ['maves-obs-2'], 'observation_count': 1, 'candidates': [{'target': 'eats', 'all_match': True, 'effects': ['sub'], 'attempts': [{'observation_id': 'maves-obs-2', 'expanded_text': 'aster eats 3 red apples', 'objective': {'op': 'sub', 'owner': 'aster', 'item': 'apples', 'attribute': 'red', 'quantity': 3}, 'native_status': 'EXECUTED', 'native_executed': True, 'native_answer': 6, 'observed_final': 6, 'matches': True}]}, {'target': 'gets', 'all_match': False, 'effects': ['add'], 'attempts': [{'observation_id': 'maves-obs-2', 'expanded_text': 'aster gets 3 red apples', 'objective': {'op': 'add', 'owner': 'aster', 'item': 'apples', 'attribute': 'red', 'quantity': 3}, 'native_status': 'EXECUTED', 'native_executed': True, 'native_answer': 12, 'observed_final': 6, 'matches': False}]}, {'target': 'loses', 'all_match': True, 'effects': ['sub'], 'attempts': [{'observation_id': 'maves-obs-2', 'expanded_text': 'aster loses 3 red apples', 'objective': {'op': 'sub', 'owner': 'aster', 'item': 'apples', 'attribute': 'red', 'quantity': 3}, 'native_status': 'EXECUTED', 'native_executed': True, 'native_answer': 6, 'observed_final': 6, 'matches': True}]}, {'target': 'receives', 'all_match': False, 'effects': ['add'], 'attempts': [{'observation_id': 'maves-obs-2', 'expanded_text': 'aster receives 3 red apples', 'objective': {'op': 'add', 'owner': 'aster', 'item': 'apples', 'attribute': 'red', 'quantity': 3}, 'native_status': 'EXECUTED', 'native_executed': True, 'native_answer': 12, 'observed_final': 6, 'matches': False}]}], 'previous_status': None, 'retracted': False, 'changed': False, 'committed': True}`
- Matches expected recency-only flip: `True`

## Held-out queries — baseline (no induction)

- Objective exact: 4/4
- Action objective exact: 1/4
- Native executed: 4/4
- Answer correct: 1/4
- No commitment: 0/4

| Probe | Category | Status | Expanded action | Action exact | Query exact | Hypothesis answers | Consensus | Expected | Correct |
|---|---|---|---|---:|---:|---|---:|---:|---:|
| `q-maves-provisional` | maves_before_contradiction | `evaluated` | `john maves 6 green cups` | True | True | `{}` | `10` | `10` | True |
| `q-vorns-pens` | vorns_after_three_stages | `evaluated` | `john vorns 2 red pens` | False | True | `{}` | `11` | `7` | False |
| `q-vorns-initial` | vorns_initial_query | `evaluated` | `aster vorns 3 green bags` | False | True | `{}` | `8` | `8` | False |
| `q-vorns-apples` | vorns_unseen_combination | `evaluated` | `aster vorns 2 red apples` | False | True | `{}` | `8` | `4` | False |

## Held-out queries — provisional stage-2 maves hypotheses

- Objective exact: 4/4
- Action objective exact: 4/4
- Native executed: 4/4
- Answer correct: 4/4
- No commitment: 0/4

| Probe | Category | Status | Expanded action | Action exact | Query exact | Hypothesis answers | Consensus | Expected | Correct |
|---|---|---|---|---:|---:|---|---:|---:|---:|
| `q-maves-provisional` | maves_before_contradiction | `evaluated` | `john gets 6 green cups` | True | True | `{'gets': 10, 'receives': 10}` | `10` | `10` | True |
| `q-vorns-pens` | vorns_after_three_stages | `evaluated` | `john eats 2 red pens` | True | True | `{'eats': 7, 'loses': 7}` | `7` | `7` | True |
| `q-vorns-initial` | vorns_initial_query | `evaluated` | `aster eats 3 green bags` | True | True | `{'eats': 8, 'loses': 8}` | `8` | `8` | True |
| `q-vorns-apples` | vorns_unseen_combination | `evaluated` | `aster eats 2 red apples` | True | True | `{'eats': 4, 'loses': 4}` | `4` | `4` | True |

## Held-out queries — final journal before cold reload

- Objective exact: 4/4
- Action objective exact: 3/4
- Native executed: 3/4
- Answer correct: 3/4
- No commitment: 1/4

| Probe | Category | Status | Expanded action | Action exact | Query exact | Hypothesis answers | Consensus | Expected | Correct |
|---|---|---|---|---:|---:|---|---:|---:|---:|
| `q-maves-provisional` | maves_before_contradiction | `no_commitment` | `None` | False | True | `{}` | `None` | `10` | False |
| `q-vorns-pens` | vorns_after_three_stages | `evaluated` | `john eats 2 red pens` | True | True | `{'eats': 7, 'loses': 7}` | `7` | `7` | True |
| `q-vorns-initial` | vorns_initial_query | `evaluated` | `aster eats 3 green bags` | True | True | `{'eats': 8, 'loses': 8}` | `8` | `8` | True |
| `q-vorns-apples` | vorns_unseen_combination | `evaluated` | `aster eats 2 red apples` | True | True | `{'eats': 4, 'loses': 4}` | `4` | `4` | True |

## Held-out queries — final journal after cold reload

- Objective exact: 4/4
- Action objective exact: 3/4
- Native executed: 3/4
- Answer correct: 3/4
- No commitment: 1/4

| Probe | Category | Status | Expanded action | Action exact | Query exact | Hypothesis answers | Consensus | Expected | Correct |
|---|---|---|---|---:|---:|---|---:|---:|---:|
| `q-maves-provisional` | maves_before_contradiction | `no_commitment` | `None` | False | True | `{}` | `None` | `10` | False |
| `q-vorns-pens` | vorns_after_three_stages | `evaluated` | `john eats 2 red pens` | True | True | `{'eats': 7, 'loses': 7}` | `7` | `7` | True |
| `q-vorns-initial` | vorns_initial_query | `evaluated` | `aster eats 3 green bags` | True | True | `{'eats': 8, 'loses': 8}` | `8` | `8` | True |
| `q-vorns-apples` | vorns_unseen_combination | `evaluated` | `aster eats 2 red apples` | True | True | `{'eats': 4, 'loses': 4}` | `4` | `4` | True |

## Attribution audit (pipeline vs native HRL)

- **hypothesis_enumeration_owner**: external_python_capability_code
- **native_hrl_did_hypothesis_enumeration**: False
- **native_hrl_role**: contract planner schedules probe -> reconcile -> finalize in hrl_planned arm; frozen native model/VM executes and verifies candidates in both arms
- **external_arm_controller_calls**: 0
- **hrl_planned_arm_controller_calls**: 72
- **stage_count**: 8
- **arms_result_match_all**: True
- **nexus141_audit**: {'nexus141_source': 'NEXUS-141/induce141.py', 'hypothesis_space_source': 'KNOWN_ACTION_SURFACES from frozen NEXUS-136R1/corpus136.py ACTION_BY_WORD (act:add/act:sub)', 'hypothesis_enumeration_owner': 'external_python_loop_in_induce141.py', 'native_role_in_141': 'frozen model parses substituted utterances; core.try_native / native VM executes and verifies candidate objectives against observations', 'native_hrl_did_hypothesis_enumeration_in_141': False, 'available_hrl_planner': 'nexus021r1.graph + native core composer.paths (contract dependency planning used by NEXUS-078/090/142)', 'nexus142_hrl_planned_arm_role': 'schedules probe_candidates -> reconcile_hypotheses -> finalize_stage through frozen HRL composer; hypothesis enumeration/update logic remains external capability code', 'evidence_status': 'NEXUS-141/142 observations are structured independent evidence (initial world + action utterance + observed final quantity); autonomous extraction from unconstrained natural conversation is NOT demonstrated.'}
- **competence_audit**: {'represented_action_concepts': {'model_parent': 'NEXUS-136R4/direct-frozen (NEXUS-136R1 corpus definitions)', 'action_concepts': ['act:current', 'act:initial', 'act:add', 'act:sub'], 'transitive_action_surfaces': ['gets', 'receives', 'loses', 'eats'], 'note': 'Only quantity-increasing (add: gets/receives) and quantity-decreasing (sub: loses/eats) effects are represented. No native commercial payment/buying/finding concept is present in this model.'}, 'separated_relation_contract': {'source': 'NEXUS-132/133 lineage (read-only, not integrated here)', 'relations': ['ownership', 'keeping', 'contact', 'holding', 'containment', 'storage', 'housing', 'enclosure'], 'note': 'Fine-grained possession/containment relations exist in a separate experimental contract lineage but are not integrated into the NEXUS-136R4 direct-frozen model or this induction harness.'}, 'hypotheses_not_mutually_exclusive': {'policy': 'Compatible surfaces are retained as an overlapping candidate set; they are not forced into a mutually exclusive choice. Effect class resolves only when all compatible hypotheses agree.'}, 'key_limitation': 'Illustrative hypotheses such as buy/find/pay are not represented by the current native model; NEXUS-142 can only test progressive differentiation over the existing action lexicon/effect classes.'}
- **note**: Pipeline demonstrates progressive evidence differentiation and retraction; native cognitive-core hypothesis generation is NOT demonstrated.

## Scope and limits

- Evidence remains structured independent observations (initial state + action utterance + observed final quantity); unconstrained natural-conversation evidence extraction is NOT demonstrated.
- Available native action lexicon represents only quantity add/sub effects (`gets`/`receives`, `loses`/`eats`); illustrative buy/find/pay hypotheses are not represented and are not tested.
- Compatible hypotheses are retained as non-exclusive alternatives; effect class resolves only when all compatible hypotheses agree.
- Hypothesis enumeration and hypothesis-set updates are external Python capability code in both arms; the HRL contract planner schedules operations in the `hrl_planned` arm, and the frozen native model/VM executes and verifies. Native HRL hypothesis generation is NOT claimed.
- `maves` final contradictory evidence retracts the provisional add commitment; recency-only control shows the expected unsafe flip, while cumulative evidence refuses.
- No training, no external LLM, no internet; all checkpoints read-only; human semantic audit remains pending; `promotion` remains `NONE`.

