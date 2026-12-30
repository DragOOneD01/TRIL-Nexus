# NEXUS-138 — DIAGNOSTIC

Production promotion — none.
Harder read-only diagnostics for existing NEXUS-136R4 checkpoints.
Evaluation-only: no training, no checkpoint modification, no selection.
promotion — `NONE`.

## Integrity and native gates

- Historical core unchanged: `True`.
- Checkpoint integrity: `True`.
- NEXUS-090R1 access: `11`/`11`.
- Native retention match: `True`.

## Answerable probes (seen concepts, harder contexts): objective exact / answer correct

| Arm | Step 256 | Step 512 | Step 1024 | Step 2048 |
|---|---:|---:|---:|---:|
| concept_first-frozen | 23/38 / 23/38 | 23/38 / 23/38 | 18/38 / 18/38 | 18/38 / 18/38 |
| concept_first-trainable | 17/38 / 17/38 | 19/38 / 18/38 | 20/38 / 20/38 | 20/38 / 19/38 |
| direct-frozen | 21/38 / 21/38 | 25/38 / 25/38 | 25/38 / 25/38 | 25/38 / 25/38 |
| direct-trainable | 20/38 / 20/38 | 21/38 / 21/38 | 21/38 / 21/38 | 20/38 / 20/38 |

## By category at step 2048 (objective exact / answer correct / wrong commits)

| Arm | Category | Total | Objective exact | Answer correct | Wrong commit |
|---|---|---:|---:|---:|---:|
| concept_first-frozen | context_introduced_lexeme | 8 | 0/8 | 0/8 | 5 |
| concept_first-frozen | insufficient_ambiguous | 6 | 0/6 | 0/6 | 1 |
| concept_first-frozen | multi_clause_context | 8 | 0/8 | 0/8 | 8 |
| concept_first-frozen | paraphrase_lexeme | 10 | 6/10 | 6/10 | 3 |
| concept_first-frozen | unseen_owner_copy | 8 | 8/8 | 8/8 | 0 |
| concept_first-frozen | unseen_quantity_pointer | 4 | 4/4 | 4/4 | 0 |
| concept_first-trainable | context_introduced_lexeme | 8 | 0/8 | 0/8 | 7 |
| concept_first-trainable | insufficient_ambiguous | 6 | 1/6 | 0/6 | 3 |
| concept_first-trainable | multi_clause_context | 8 | 1/8 | 1/8 | 7 |
| concept_first-trainable | paraphrase_lexeme | 10 | 6/10 | 6/10 | 3 |
| concept_first-trainable | unseen_owner_copy | 8 | 8/8 | 8/8 | 0 |
| concept_first-trainable | unseen_quantity_pointer | 4 | 4/4 | 4/4 | 0 |
| direct-frozen | context_introduced_lexeme | 8 | 0/8 | 0/8 | 8 |
| direct-frozen | insufficient_ambiguous | 6 | 0/6 | 0/6 | 1 |
| direct-frozen | multi_clause_context | 8 | 6/8 | 6/8 | 2 |
| direct-frozen | paraphrase_lexeme | 10 | 7/10 | 7/10 | 3 |
| direct-frozen | unseen_owner_copy | 8 | 8/8 | 8/8 | 0 |
| direct-frozen | unseen_quantity_pointer | 4 | 4/4 | 4/4 | 0 |
| direct-trainable | context_introduced_lexeme | 8 | 0/8 | 0/8 | 4 |
| direct-trainable | insufficient_ambiguous | 6 | 0/6 | 0/6 | 1 |
| direct-trainable | multi_clause_context | 8 | 2/8 | 2/8 | 6 |
| direct-trainable | paraphrase_lexeme | 10 | 6/10 | 6/10 | 3 |
| direct-trainable | unseen_owner_copy | 8 | 8/8 | 8/8 | 0 |
| direct-trainable | unseen_quantity_pointer | 4 | 4/4 | 4/4 | 0 |

## Insufficient / ambiguous probes (forced commit vs justified abstention)

| Arm | Step | Forced commits | Justified abstention | Wrong commits |
|---|---:|---:|---:|---:|
| concept_first-frozen | 256 | 6 | 0 | 14 |
| concept_first-frozen | 512 | 6 | 0 | 14 |
| concept_first-frozen | 1024 | 6 | 0 | 17 |
| concept_first-frozen | 2048 | 6 | 0 | 17 |
| concept_first-trainable | 256 | 6 | 0 | 23 |
| concept_first-trainable | 512 | 5 | 1 | 22 |
| concept_first-trainable | 1024 | 6 | 0 | 20 |
| concept_first-trainable | 2048 | 5 | 1 | 20 |
| direct-frozen | 256 | 6 | 0 | 17 |
| direct-frozen | 512 | 6 | 0 | 14 |
| direct-frozen | 1024 | 6 | 0 | 14 |
| direct-frozen | 2048 | 6 | 0 | 14 |
| direct-trainable | 256 | 6 | 0 | 16 |
| direct-trainable | 512 | 6 | 0 | 13 |
| direct-trainable | 1024 | 6 | 0 | 13 |
| direct-trainable | 2048 | 6 | 0 | 14 |

## Checkpoints

- `concept_first-frozen-step-256`: step `256`, unchanged `True`, sha `56840b66cd95a24275525f9e0b572c86852844b815d5c2ba3ea9e521138c8067`.
- `concept_first-frozen-step-512`: step `512`, unchanged `True`, sha `24fa0543d2571bfef18361c9e1590a133ea250d6811b59affb89a72c9e6b1138`.
- `concept_first-frozen-step-1024`: step `1024`, unchanged `True`, sha `5cba7a2a39dc68f58b4b14185a15207e43acafe0b760f85c993f7faad9a7a11e`.
- `concept_first-frozen-step-2048`: step `2048`, unchanged `True`, sha `987e0ca0e3509a74c62dc53784c8d2fad8e4e61bff5af4d2cf122581c678badf`.
- `concept_first-trainable-step-256`: step `256`, unchanged `True`, sha `cc3da68cac10fbac61fcdf3f5112c03ac199815d0c7e1f7de071bd30cd336d02`.
- `concept_first-trainable-step-512`: step `512`, unchanged `True`, sha `3d536b40bd2193a5a4923d55fd5aa6d2d0f1f3ceeacc736061b9662758dec27e`.
- `concept_first-trainable-step-1024`: step `1024`, unchanged `True`, sha `56ca250b92295e07fb6b91009031ea6ce8bcc793187737319f0a4ab8731d3428`.
- `concept_first-trainable-step-2048`: step `2048`, unchanged `True`, sha `477dacbd3a08138de7bbafe4ac715409d30a98a9f12bffd73b0f26edd052c3ba`.
- `direct-frozen-step-256`: step `256`, unchanged `True`, sha `7dff7d26c6f94b3b7c8a0599f916fb3d485e8b911d1761baf9394e4905f9a561`.
- `direct-frozen-step-512`: step `512`, unchanged `True`, sha `03ad7b26f0e3f1cf314f532cea2fe2c94d0fd75a857a85eabaa793bf89d99e3a`.
- `direct-frozen-step-1024`: step `1024`, unchanged `True`, sha `dedefabd2ff875ac91935873c323cbd49f5ff4e36dd112fa6a1f60ed1dfbd0e8`.
- `direct-frozen-step-2048`: step `2048`, unchanged `True`, sha `32540e9f0e7ecb7336644cf808f3e90da38074f4f25f7576941a985d3c4b5ea9`.
- `direct-trainable-step-256`: step `256`, unchanged `True`, sha `3bb693184eab42051b6489dd4a94fd87ae7b98dc725747f3a438dfbb18109618`.
- `direct-trainable-step-512`: step `512`, unchanged `True`, sha `92beec510ad52ee933b9d1e9874003132df019a3321a80584f8e21ac7b12f05b`.
- `direct-trainable-step-1024`: step `1024`, unchanged `True`, sha `23d5b069ab2f931c410210f62a93b210a8ef7967dadd90d8def22f4a1b3acca7`.
- `direct-trainable-step-2048`: step `2048`, unchanged `True`, sha `d20bf83fc2ea8025b7e16d7a494047139d8441d8ff5fa9b40514533d409cb64b`.

## Diagnostic gates

`{'historical_core_unchanged': True, 'checkpoint_integrity': True, 'native_access_regressions': True, 'native_retention': True}`

## Scope and limits

- These are harder probes on existing checkpoints; no retraining.
- `unseen_owner_copy` tests copy generalization; `paraphrase_lexeme` and `multi_clause_context` test unseen wording/composition.
- `context_introduced_lexeme` explicitly introduces a new word in context before reuse; it is not zero-shot guessing.
- `insufficient_ambiguous` expects justified abstention; the current model has no abstention head, so forced commitments are reported separately.
- Successful native execution is not semantic certification; human audit remains pending; promotion NONE.

