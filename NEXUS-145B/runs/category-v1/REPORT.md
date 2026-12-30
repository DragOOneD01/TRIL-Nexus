# NEXUS-145B — PARTIAL_OR_FAILED

Production promotion — none.
Autonomous semantic-category discovery loop without harness-supplied role: category hypotheses, retrieval, native verification, HRL planner/selection, progressive revision/retraction and cold reload.
Read-only model/checkpoints; no training; no external LLM; no internet.
capability_result — `PARTIAL`
provenance_status — `VERIFIED`
promotion — `NONE`.

## Step A — inventory snapshot

- Components scanned: `31`
- All components present: `True`
- All interface markers found: `True`
- All 16 checkpoint sidecars unchanged: `True`

## Checkpoint

- `F:\Project Wall-E\components\TRIL-Nexus\NEXUS-136R4\runs\concept-acquisition-v1\arms\direct-frozen\step-2048.pt`; step `2048`; integrity `True`; unchanged after `True`.
- Historical core unchanged: `True`.

## HRL configuration

- Frontier engine: `nexus039_frontier_core.FrozenFrontierEngine`; frozen: `True`; new parameters: `0`; weight updates: `0`
- Frontier calls total (evidence phase): `332`
- HRL contract planner controller calls total: `154`

## Integrity, category and loop gates

- Historical core unchanged: `True`
- All 16 checkpoint sidecars intact: `True`
- NEXUS-090R1 access: `11`/`11`
- Native retention match: `True`
- HRL Frontier frozen config valid: `True`
- HRL Frontier invoked: `True`
- HRL contract planner invoked: `True`
- Stage status expectations matched: `False`
- Stage category expectations matched: `True`
- Stage effect expectations matched: `True`
- Stage surface-set expectations matched: `True`
- Stage commit expectations matched: `True`
- Stage retraction expectations matched: `True`
- Attribute/item query check correct/refused: `True`
- Action query check correct: `True`
- Cold reload matches query expectations: `True`
- Cold reload fresh process: `True`
- Journal contains no answer/expected keys: `True`

## Category discovery stages (no role supplied to runtime)

| Stage | Surface | Obs | Retrieved category candidates | Expected category | Resolved category | Status | Expected status | Compatible surfaces | Effects | Committed | Retracted | Planner calls | Frontier calls |
|---|---|---:|---|---|---|---|---|---|---|---:|---:|---:|---:|
| vora-stage-1 | `vora` | 1 | `{'attribute': ['blue', 'green', 'red'], 'item': ['apples'], 'action': ['eats', 'gets', 'loses', 'receives']}` | `attribute` | `attribute` | `partial` | `category_resolved` | `['blue', 'green']` | `[]` | False | False | 14 | 16 |
| vora-stage-2 | `vora` | 2 | `{'attribute': ['blue', 'green', 'red'], 'item': ['apples'], 'action': ['eats', 'gets', 'loses', 'receives']}` | `attribute` | `attribute` | `resolved_unique` | `category_resolved` | `['blue']` | `[]` | True | False | 14 | 33 |
| vora-stage-3 | `vora` | 3 | `{'attribute': ['blue', 'green', 'red'], 'item': ['apples'], 'action': ['eats', 'gets', 'loses', 'receives']}` | `None` | `None` | `category_unknown` | `category_unknown` | `[]` | `[]` | False | True | 14 | 50 |
| shen-stage-1 | `shen` | 1 | `{'attribute': ['blue'], 'item': ['apples', 'boxes', 'cups'], 'action': ['eats', 'gets', 'loses', 'receives']}` | `item` | `item` | `partial` | `category_resolved` | `['boxes', 'cups']` | `[]` | False | False | 14 | 16 |
| shen-stage-2 | `shen` | 2 | `{'attribute': ['blue'], 'item': ['apples', 'boxes', 'cups'], 'action': ['eats', 'gets', 'loses', 'receives']}` | `item` | `item` | `resolved_unique` | `category_resolved` | `['cups']` | `[]` | True | False | 14 | 33 |
| shen-stage-3 | `shen` | 3 | `{'attribute': ['blue'], 'item': ['apples', 'boxes', 'cups'], 'action': ['eats', 'gets', 'loses', 'receives']}` | `item` | `item` | `resolved_unique` | `category_resolved` | `['cups']` | `[]` | True | False | 14 | 50 |
| frin-stage-1 | `frin` | 1 | `{'attribute': ['red'], 'item': ['apples'], 'action': ['eats', 'gets', 'loses', 'receives']}` | `action` | `action` | `effect_resolved` | `category_resolved` | `['gets', 'receives']` | `['add']` | True | False | 14 | 12 |
| frin-stage-2 | `frin` | 2 | `{'attribute': ['blue', 'red'], 'item': ['apples', 'boxes'], 'action': ['eats', 'gets', 'loses', 'receives']}` | `action` | `action` | `effect_resolved` | `category_resolved` | `['gets', 'receives']` | `['add']` | True | False | 14 | 32 |
| frin-stage-3 | `frin` | 3 | `{'attribute': ['blue', 'green', 'red'], 'item': ['apples', 'bags', 'boxes'], 'action': ['eats', 'gets', 'loses', 'receives']}` | `action` | `action` | `effect_resolved` | `category_resolved` | `['gets', 'receives']` | `['add']` | True | False | 14 | 60 |
| flarg-stage-1 | `flarg` | 1 | `{'attribute': ['blue', 'green', 'red'], 'item': ['apples'], 'action': ['eats', 'gets', 'loses', 'receives']}` | `None` | `None` | `category_unknown` | `category_unknown` | `[]` | `[]` | False | False | 14 | 16 |
| beside-stage-1 | `beside` | 1 | `{'attribute': ['blue'], 'item': ['boxes', 'cups'], 'action': ['eats', 'gets', 'loses', 'receives']}` | `None` | `None` | `category_unknown` | `category_unknown` | `[]` | `[]` | False | False | 14 | 14 |

### HRL selection at `vora-stage-1`

- Planner selected operations: `['generate_category_hypotheses', 'retrieve_knowledge', 'formulate_verify', 'select_reconcile']`
- HRL status: `HRL_TIE`; reachable counts: `[1, 1, 0, 0, 0, 0, 0, 0]`; goal count: `1`; full-goal categories: `['attribute']`; full-goal candidates: `['attribute:blue', 'attribute:green']`; tie: `True`
- Unsupported categories: `[{'category': 'relation', 'candidates': [], 'represented': False, 'reason': 'no native verifier in current direct-frozen path'}, {'category': 'unknown_concept', 'candidates': [], 'represented': False, 'reason': 'no native verifier in current direct-frozen path'}]`

### HRL selection at `vora-stage-2`

- Planner selected operations: `['generate_category_hypotheses', 'retrieve_knowledge', 'formulate_verify', 'select_reconcile']`
- HRL status: `HRL_SELECTED`; reachable counts: `[2, 1, 0, 0, 0, 0, 0, 0]`; goal count: `2`; full-goal categories: `['attribute']`; full-goal candidates: `['attribute:blue']`; tie: `False`
- Unsupported categories: `[{'category': 'relation', 'candidates': [], 'represented': False, 'reason': 'no native verifier in current direct-frozen path'}, {'category': 'unknown_concept', 'candidates': [], 'represented': False, 'reason': 'no native verifier in current direct-frozen path'}]`

### HRL selection at `vora-stage-3`

- Planner selected operations: `['generate_category_hypotheses', 'retrieve_knowledge', 'formulate_verify', 'select_reconcile']`
- HRL status: `HRL_TIE`; reachable counts: `[2, 2, 0, 0, 0, 0, 0, 0]`; goal count: `3`; full-goal categories: `[]`; full-goal candidates: `[]`; tie: `True`
- Unsupported categories: `[{'category': 'relation', 'candidates': [], 'represented': False, 'reason': 'no native verifier in current direct-frozen path'}, {'category': 'unknown_concept', 'candidates': [], 'represented': False, 'reason': 'no native verifier in current direct-frozen path'}]`

### HRL selection at `shen-stage-1`

- Planner selected operations: `['generate_category_hypotheses', 'retrieve_knowledge', 'formulate_verify', 'select_reconcile']`
- HRL status: `HRL_TIE`; reachable counts: `[0, 0, 1, 1, 0, 0, 0, 0]`; goal count: `1`; full-goal categories: `['item']`; full-goal candidates: `['item:boxes', 'item:cups']`; tie: `True`
- Unsupported categories: `[{'category': 'relation', 'candidates': [], 'represented': False, 'reason': 'no native verifier in current direct-frozen path'}, {'category': 'unknown_concept', 'candidates': [], 'represented': False, 'reason': 'no native verifier in current direct-frozen path'}]`

### HRL selection at `shen-stage-2`

- Planner selected operations: `['generate_category_hypotheses', 'retrieve_knowledge', 'formulate_verify', 'select_reconcile']`
- HRL status: `HRL_SELECTED`; reachable counts: `[0, 0, 1, 2, 0, 0, 0, 0]`; goal count: `2`; full-goal categories: `['item']`; full-goal candidates: `['item:cups']`; tie: `False`
- Unsupported categories: `[{'category': 'relation', 'candidates': [], 'represented': False, 'reason': 'no native verifier in current direct-frozen path'}, {'category': 'unknown_concept', 'candidates': [], 'represented': False, 'reason': 'no native verifier in current direct-frozen path'}]`

### HRL selection at `shen-stage-3`

- Planner selected operations: `['generate_category_hypotheses', 'retrieve_knowledge', 'formulate_verify', 'select_reconcile']`
- HRL status: `HRL_SELECTED`; reachable counts: `[0, 0, 1, 3, 0, 0, 0, 0]`; goal count: `3`; full-goal categories: `['item']`; full-goal candidates: `['item:cups']`; tie: `False`
- Unsupported categories: `[{'category': 'relation', 'candidates': [], 'represented': False, 'reason': 'no native verifier in current direct-frozen path'}, {'category': 'unknown_concept', 'candidates': [], 'represented': False, 'reason': 'no native verifier in current direct-frozen path'}]`

### HRL selection at `frin-stage-1`

- Planner selected operations: `['generate_category_hypotheses', 'retrieve_knowledge', 'formulate_verify', 'select_reconcile']`
- HRL status: `HRL_TIE`; reachable counts: `[0, 0, 0, 1, 0, 1]`; goal count: `1`; full-goal categories: `['action']`; full-goal candidates: `['action:gets', 'action:receives']`; tie: `True`
- Unsupported categories: `[{'category': 'relation', 'candidates': [], 'represented': False, 'reason': 'no native verifier in current direct-frozen path'}, {'category': 'unknown_concept', 'candidates': [], 'represented': False, 'reason': 'no native verifier in current direct-frozen path'}]`

### HRL selection at `frin-stage-2`

- Planner selected operations: `['generate_category_hypotheses', 'retrieve_knowledge', 'formulate_verify', 'select_reconcile']`
- HRL status: `HRL_TIE`; reachable counts: `[0, 0, 0, 0, 0, 2, 0, 2]`; goal count: `2`; full-goal categories: `['action']`; full-goal candidates: `['action:gets', 'action:receives']`; tie: `True`
- Unsupported categories: `[{'category': 'relation', 'candidates': [], 'represented': False, 'reason': 'no native verifier in current direct-frozen path'}, {'category': 'unknown_concept', 'candidates': [], 'represented': False, 'reason': 'no native verifier in current direct-frozen path'}]`

### HRL selection at `frin-stage-3`

- Planner selected operations: `['generate_category_hypotheses', 'retrieve_knowledge', 'formulate_verify', 'select_reconcile']`
- HRL status: `HRL_TIE`; reachable counts: `[0, 0, 0, 0, 0, 0, 0, 3, 0, 3]`; goal count: `3`; full-goal categories: `['action']`; full-goal candidates: `['action:gets', 'action:receives']`; tie: `True`
- Unsupported categories: `[{'category': 'relation', 'candidates': [], 'represented': False, 'reason': 'no native verifier in current direct-frozen path'}, {'category': 'unknown_concept', 'candidates': [], 'represented': False, 'reason': 'no native verifier in current direct-frozen path'}]`

### HRL selection at `flarg-stage-1`

- Planner selected operations: `['generate_category_hypotheses', 'retrieve_knowledge', 'formulate_verify', 'select_reconcile']`
- HRL status: `HRL_NO_REACHABLE_GOAL`; reachable counts: `[0, 0, 0, 0, 0, 0, 0, 0]`; goal count: `1`; full-goal categories: `[]`; full-goal candidates: `[]`; tie: `False`
- Unsupported categories: `[{'category': 'relation', 'candidates': [], 'represented': False, 'reason': 'no native verifier in current direct-frozen path'}, {'category': 'unknown_concept', 'candidates': [], 'represented': False, 'reason': 'no native verifier in current direct-frozen path'}]`

### HRL selection at `beside-stage-1`

- Planner selected operations: `['generate_category_hypotheses', 'retrieve_knowledge', 'formulate_verify', 'select_reconcile']`
- HRL status: `HRL_NO_REACHABLE_GOAL`; reachable counts: `[0, 0, 0, 0, 0, 0, 0]`; goal count: `1`; full-goal categories: `[]`; full-goal candidates: `[]`; tie: `False`
- Unsupported categories: `[{'category': 'relation', 'candidates': [], 'represented': False, 'reason': 'no native verifier in current direct-frozen path'}, {'category': 'unknown_concept', 'candidates': [], 'represented': False, 'reason': 'no native verifier in current direct-frozen path'}]`

## Attribute/item query check (after category discovery)

- Objective exact: 1/2
- Answer correct: 1/2
- No commitment: 1/2

| Probe | Status | Role/Category | Expanded text | Hypothesis answers | Consensus | Expected | Correct |
|---|---|---|---|---|---:|---:|---:|
| `q-vora-pears` | `no_commitment` | attribute | `None` | `{}` | `None` | `4` | False |
| `q-shen-cups` | `evaluated` | item | `how many blue cups does aster have` | `{'cups': 7}` | `7` | `7` | True |

## Action query check (after category discovery)

- Objective exact: 1/1
- Answer correct: 1/1
- No commitment: 0/1

| Probe | Status | Role/Category | Expanded text | Hypothesis answers | Consensus | Expected | Correct |
|---|---|---|---|---|---:|---:|---:|
| `q-frin-pens` | `evaluated` | category_retained_action | `john gets 2 red pens` | `{'gets': 11, 'receives': 11}` | `11` | `11` | True |

## Attribution audit

- **role_supplied_to_runtime**: False
- **category_hypotheses**: attribute,item,action,relation,unknown_concept tried by capability code from common observations
- **candidate_retrieval**: attribute/item values from public observation worlds; action surfaces from frozen model action lexicon; relation/unknown unsupported
- **verifier**: frozen direct-frozen model + native VM; structural cross-check uses known utterance words (no evaluator labels)
- **planner**: frozen HRL contract planner schedules generate_category_hypotheses -> retrieve_knowledge -> formulate_verify -> select_reconcile
- **selection**: frozen HRL Frontier candidate-local selection; full-goal candidates grouped by category; ties retained; no Python fallback
- **capability_implementation**: external Python harness; no claim of native core hypothesis generation or specialized classifier
- **planner_calls_total**: 154
- **frontier_calls_total**: 332
- **unsupported_categories**: relation and unknown_concept have no native verifier and remain no-commit
- **note**: Tests autonomous semantic-category discovery across existing mechanisms without harness-supplied role; structured observations only; natural-conversation extraction remains separate.

## Scope and limits

- NEXUS-145B uses a common observation format with NO role field supplied to runtime; category hypotheses attribute/item/action/relation/unknown_concept are tried by capability code.
- Attribute/item candidates retrieved from public observation worlds; action candidates from frozen model action surface lexicon. Relation and unknown_concept have no native verifier and remain unsupported/no-commit.
- Verification uses frozen direct-frozen model + native VM; HRL contract planner schedules generate_category_hypotheses -> retrieve_knowledge -> formulate_verify -> select_reconcile; HRL Frontier candidate-local selection groups full-goal candidates by category; exactly one category -> category_resolved, multiple -> category_ambiguous, none -> category_unknown; no Python fallback.
- Category candidate retrieval/verification/reconciliation capability implementations remain external Python harness code; no native core hypothesis-generation claim; no specialized neural classifier.
- Evidence is structured observations; unconstrained natural-conversation extraction remains a separate gap. No training/LLM/internet; historical checkpoints/core read-only; promotion `NONE`; human semantic audit pending.

