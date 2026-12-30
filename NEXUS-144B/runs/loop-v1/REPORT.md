# NEXUS-144B — DIAGNOSTIC

Production promotion — none.
Bounded autonomous-hypothesis loop: retrieval from public observation worlds, HRL contract-planned verification, HRL Frontier selection/reconciliation, persistent lexical memory and cold reload.
Read-only model/checkpoints; no training; no external LLM; no internet.
promotion — `NONE`.

## Step A — inventory snapshot

- Components scanned: `42`
- All components present: `True`
- All interface markers found: `True`
- All 16 checkpoint sidecars unchanged: `True`

## Checkpoint

- `F:\Project Wall-E\components\TRIL-Nexus\NEXUS-136R4\runs\concept-acquisition-v1\arms\direct-frozen\step-2048.pt`; step `2048`; integrity `True`; unchanged after `True`.
- Historical core unchanged: `True`.

## HRL configuration

- Frontier engine: `nexus039_frontier_core.FrozenFrontierEngine`; frozen: `True`; new parameters: `0`; weight updates: `0`
- Frontier calls total (evidence phase): `78`
- HRL contract planner controller calls total: `84`

## Integrity, stage and loop gates

- Historical core unchanged: `True`
- All 16 checkpoint sidecars intact: `True`
- NEXUS-090R1 access: `11`/`11`
- Native retention match: `True`
- HRL Frontier frozen config valid: `True`
- HRL Frontier invoked: `True`
- HRL contract planner invoked: `True`
- Stage status expectations matched: `True`
- Stage effect expectations matched: `True`
- Stage surface-set expectations matched: `True`
- Stage commit expectations matched: `True`
- Stage retraction expectations matched: `True`
- Evidence query check correct/refused: `True`
- Memory acquisition all expected targets bound: `True`
- Memory probes before reload correct: `True`
- Memory probes after cold reload correct: `True`
- Cold reload fresh process: `True`
- Journals contain no answer/expected keys: `True`

## Evidence streams — retrieval-driven hypotheses + HRL loop

| Stage | Word | Role | Obs | Retrieved candidates | Expected status | Status | Compatible surfaces | Committed | Retracted | HRL planner calls | Frontier calls |
|---|---|---|---:|---|---|---|---|---:|---:|---:|---:|
| vora-stage-1 | `vora` | attribute | 1 | `['blue', 'green', 'red']` | `partial` | `partial` | `['blue', 'green']` | False | False | 14 | 6 |
| vora-stage-2 | `vora` | attribute | 2 | `['blue', 'green', 'red']` | `resolved_unique` | `resolved_unique` | `['blue']` | True | False | 14 | 13 |
| vora-stage-3 | `vora` | attribute | 3 | `['blue', 'green', 'red']` | `inconsistent` | `inconsistent` | `[]` | False | True | 14 | 20 |
| shen-stage-1 | `shen` | item | 1 | `['apples', 'boxes', 'cups']` | `partial` | `partial` | `['boxes', 'cups']` | False | False | 14 | 6 |
| shen-stage-2 | `shen` | item | 2 | `['apples', 'boxes', 'cups']` | `resolved_unique` | `resolved_unique` | `['cups']` | True | False | 14 | 13 |
| shen-stage-3 | `shen` | item | 3 | `['apples', 'boxes', 'cups']` | `resolved_unique` | `resolved_unique` | `['cups']` | True | False | 14 | 20 |

### HRL selection at `vora-stage-1`

- Planner selected operations: `['retrieve_candidates', 'propose_hypotheses', 'verify_native', 'select_reconcile']`
- HRL status: `HRL_TIE`; reachable counts: `[1, 1, 0]`; goal count: `1`; full-goal candidates: `['blue', 'green']`; tie: `True`

### HRL selection at `vora-stage-2`

- Planner selected operations: `['retrieve_candidates', 'propose_hypotheses', 'verify_native', 'select_reconcile']`
- HRL status: `HRL_SELECTED`; reachable counts: `[2, 1, 0]`; goal count: `2`; full-goal candidates: `['blue']`; tie: `False`

### HRL selection at `vora-stage-3`

- Planner selected operations: `['retrieve_candidates', 'propose_hypotheses', 'verify_native', 'select_reconcile']`
- HRL status: `HRL_TIE`; reachable counts: `[2, 2, 0]`; goal count: `3`; full-goal candidates: `[]`; tie: `True`

### HRL selection at `shen-stage-1`

- Planner selected operations: `['retrieve_candidates', 'propose_hypotheses', 'verify_native', 'select_reconcile']`
- HRL status: `HRL_TIE`; reachable counts: `[0, 1, 1]`; goal count: `1`; full-goal candidates: `['boxes', 'cups']`; tie: `True`

### HRL selection at `shen-stage-2`

- Planner selected operations: `['retrieve_candidates', 'propose_hypotheses', 'verify_native', 'select_reconcile']`
- HRL status: `HRL_SELECTED`; reachable counts: `[0, 1, 2]`; goal count: `2`; full-goal candidates: `['cups']`; tie: `False`

### HRL selection at `shen-stage-3`

- Planner selected operations: `['retrieve_candidates', 'propose_hypotheses', 'verify_native', 'select_reconcile']`
- HRL status: `HRL_SELECTED`; reachable counts: `[0, 1, 3]`; goal count: `3`; full-goal candidates: `['cups']`; tie: `False`

## Evidence query check

- Objective exact: 1/2
- Answer correct: 1/2
- No commitment: 1/2

| Probe | Status | Role | Expanded query | Hypothesis answers | Consensus | Expected | Correct |
|---|---|---|---|---|---:|---:|---:|
| `q-vora-pears` | `no_commitment` | attribute | `None` | `{}` | `None` | `4` | False |
| `q-shen-cups` | `evaluated` | item | `how many blue cups does aster have` | `{'cups': 7}` | `7` | `7` | True |

## Persistent lexical memory phase

### Acquired bindings

| Episode | Surface -> target | Status | Calibration native answer |
|---|---|---|---:|
| zeph | `zeph` -> `blue` | `bound` | `5` |
| lorp | `lorp` -> `cups` | `bound` | `5` |
| frin | `frin` -> `gets` | `bound` | `7` |

### Memory probes before cold reload

| Probe | Surface | Expanded text | Objective exact | Native answer | Expected | Correct |
|---|---|---|---:|---:|---:|---:|
| `mem-zeph` | `zeph` | `how many blue pears does aster have` | True | `4` | `4` | True |
| `mem-lorp` | `lorp` | `how many blue cups does aster have` | True | `6` | `6` | True |
| `mem-frin` | `frin` | `aster gets 3 red apples` | True | `8` | `8` | True |

### Memory probes after cold reload

| Probe | Surface | Expanded text | Objective exact | Native answer | Expected | Correct |
|---|---|---|---:|---:|---:|---:|
| `mem-zeph` | `zeph` | `how many blue pears does aster have` | True | `4` | `4` | True |
| `mem-lorp` | `lorp` | `how many blue cups does aster have` | True | `6` | `6` | True |
| `mem-frin` | `frin` | `aster gets 3 red apples` | True | `8` | `8` | True |

## Attribution audit

- **hypothesis_source_evidence**: retrieved from public observation worlds (attribute/item values present in observed inventory facts), not a fixed role enumeration
- **hypothesis_source_memory**: explicit-definition aliases acquired via NEXUS-140 binding and retrieved from isolated journal before/after reload
- **loop_planner**: frozen HRL contract planner (nexus021r1.graph + composer.paths) schedules retrieve -> propose -> native verify -> select/reconcile
- **selection_owner**: frozen FrozenFrontierEngine via LocalRelationalSelector
- **native_execution**: frozen direct-frozen model + native VM/Frontier
- **capability_implementation**: external Python harness; no claim of native core hypothesis generation
- **planner_calls_total**: 84
- **frontier_calls_total**: 78
- **note**: Bounded integration of existing binding/memory/HRL/VM mechanisms; still structured evidence, not open-world natural conversation extraction.

## Scope and limits

- Evidence remains structured independent observations (world + query + observed answer); unconstrained natural-conversation extraction is not demonstrated.
- Evidence-stream hypothesis candidates are retrieved from public observation worlds (attribute/item values present in observed inventory facts), not from a fixed role enumeration. Verification is native; HRL Frontier selection/reconciliation is used.
- Memory aliases are acquired from explicit definitions through NEXUS-140 binding and retrieved from isolated journal before/after cold reload; no held-out answers stored.
- Capability implementations (retrieval, proposal, native verification, reconciliation) remain external Python harness code; frozen HRL contract planner schedules operations and frozen HRL Frontier selects; no native core hypothesis-generation claim.
- No training, no external LLM, no internet; historical checkpoints/core read-only; human semantical audit pending; promotion `NONE`.

