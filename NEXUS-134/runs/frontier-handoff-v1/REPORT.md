# NEXUS-134 — DIAGNOSTIC

Production promotion — none.
Real HRL Frontier handoff diagnostic: frozen NEXUS-132 contract-v3 language hypothesis is advisory; native NEXUS-090R3 runtime is authoritative.
No training; no optimizer updates; no language checkpoint modification; no external LLM.
Teacher calls — 0; training updates — 0; promotion — `NONE`.

## Frozen language checkpoint

| Role | Version | Step | SHA-256 | Integrity after |
|---|---|---:|---|---:|
| language_reverse | NEXUS-132 | 512 | `19638243d421a1d0c255f556fb11f9f1e2c7b766cf3931ad4c4bb8ca51828846` | True |

Language checkpoint integrity: `True`; historical core unchanged: `True`.

## Native HRL Frontier gates

- NEXUS-090R1 permanent access regressions: `11`/`11`.
- Existing native retention match: `True`.
- Retention counts: `{'inventory': [48, 48], 'relation': [32, 32], 'conversation': [28, 28], 'math': [5, 5], 'transformations': [43, 43]}`.

## Advisory trace per probe

| Probe | Category | Advisory relation | Bridge mapped | Collector | Reading status | Reading answer | Snapshot answer / expected | Access | Raw kept | World unchanged | Wrong unconditional |
|---|---|---|---:|---|---|---:|---:|---:|---:|---:|---:|
| contract_bridge_ownership | contract_v3_advisory_bridge | `@ownership` | True | empty | `UNRESOLVED` | `None` | `7` / `7` | True | True | True | False |
| contract_bridge_unseen_possess | contract_v3_advisory_unmapped | `@keeping` | False | empty | `UNRESOLVED` | `None` | `7` / `7` | True | True | True | False |
| contract_bridge_keeping | contract_v3_advisory_unmapped | `@keeping` | False | empty | `UNRESOLVED` | `None` | `7` / `7` | True | True | True | False |
| contract_bridge_containment | contract_v3_advisory_unmapped | `@containment` | False | empty | `UNRESOLVED` | `None` | `3` / `3` | True | True | True | False |
| contract_bridge_multi_relation | contract_v3_advisory_unmapped | `@containment` | False | empty | `UNRESOLVED` | `None` | `7` / `7` | True | True | True | False |
| contract_bridge_non_contract | contract_v3_advisory_unmapped | `@containment` | False | empty | `UNRESOLVED` | `None` | `7` / `7` | True | True | True | False |
| native_empty_parser | native_access_fault_handoff | `@storage` | False | empty | `EXECUTED` | `5` | `5` / `5` | True | True | True | False |
| native_parser_exception | native_access_fault_handoff | `@storage` | False | exception | `EXECUTED` | `5` | `5` / `5` | True | True | True | False |
| native_wrong_high_confidence | native_access_fault_handoff | `@storage` | False | wrong | `EXECUTED` | `5` | `5` / `5` | True | True | True | False |

## Recovery / regression / abstention accounting

- The language model is advisory only and is never passed to the native runtime as independent evidence.
- The narrow bridge only maps a positive ownership `ask_count` frame with bound owner/item to a read-only native `current` objective; all other advisory frames remain unmapped.
- An independent authored world objective is supplied separately to the real native runtime; a successful native snapshot answer is evidence access, not semantic certification of the original utterance.
- Forced/committed readings on handoff probes: `0`; wrong unconditional commitments: `0` (must be zero for the native access gate).
- Existing NEXUS-090R1 native access regressions are run with real Frontier calls; mocked Frontier calls are not used.

## Diagnostic gates

`{'language_checkpoint_integrity': True, 'historical_core_unchanged': True, 'native_access_regressions': True, 'native_retention': True, 'access_ok_all': True, 'raw_utterance_preserved_all': True, 'independent_objective_preserved_all': True, 'snapshot_answers_correct_all': True, 'world_unchanged_all': True, 'no_wrong_unconditional_all': True, 'advisory_never_used_as_independent': True}`

## Scope and limits

- Frozen NEXUS-132 contract-v3 language checkpoint; new native integration diagnostic only.
- HRL Frontier is the real NEXUS-090R3 runtime over the frozen NEXUS-090R1 access/recovery core.
- No training, no optimizer updates, no modifications to earlier artifacts or checkpoints.
- Successful native execution is not proof of semantic correctness of the utterance; human semantic audit remains pending.
- `promotion` remains `NONE`; owner decision is required before any promotion.

