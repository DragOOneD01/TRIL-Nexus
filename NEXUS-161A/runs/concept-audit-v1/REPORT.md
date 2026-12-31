# NEXUS-161A — CURRICULUM_CONCEPT_AUDIT_COMPLETE

Read-only Phase-1 audit: concept/pointer interface for the recovered 136R4 Factor136-style math architecture; no training, no inference, no SVAMP/GSM8K metric, no external LLM; promotion NONE.

protocol_gates_all_true — `True`
capability_result — `PARTIAL`
provenance_status — `VERIFIED`

## Totals (real ASDiv/MAWPS, same salt=NEXUS-158A split)

- rows: `2574`; single binary op rows: `1667`; pointer-ready: `1667` (`1.0`)
- pointer failures: `{}`

## Split breakdown

| split | total | single-op | pointer-ready | ready rate | single-op ops | token len mean/p90/max |
|---|---:|---:|---:|---:|---|---|
| train | 2070 | 1339 | 1339 | 1.0 | `{'mul': 205, 'add': 445, 'sub': 488, 'div': 201}` | 28.5/40/79 |
| dev | 233 | 152 | 152 | 1.0 | `{'sub': 62, 'add': 43, 'mul': 30, 'div': 17}` | 27.5/38/60 |
| sealed_eval | 271 | 176 | 176 | 1.0 | `{'sub': 57, 'add': 52, 'div': 37, 'mul': 30}` | 28.1/37/70 |

## Concept schema / runtime contract

- architecture line: `136R4 Factor136 concept-grounded encoder + ConceptMemory + pointer queries + HRLAdapter (recovered by 160A; no seq2seq decoder)`
- operation concepts: `['add', 'sub', 'mul', 'div']`
- pointer queries: `['left_operand', 'right_operand']`
- runtime: Predict operation concept + two quantity pointer token positions (mapped transparently to occurrence slots qK); native composer builds slot program; slot verification + stepwise native VM execution + calibrated active abstention; no decoder, no seq2seq generation.
- token length mean/p90/max: `28.334887334887334/39/79`; rows <= proposed max 96: `2574`

## Checks

- selfcheck: `True`
- license_acknowledged: `True`
- source_corpus_present: `True`
- source_license_present: `True`
- corpus_valid_rows_ge_1: `True`
- splits_unique: `True`
- splits_disjoint: `True`
- no_exposed50_overlap_in_splits: `True`
- single_op_rows_ge_1: `True`
- pointer_ready_rows_ge_1: `True`
- pointer_ready_rate_all_splits_ge_0_90: `True`
- no_training_inference_performed: `True`
- no_raw_third_party_text_stored: `True`
- no_gsm8k_test_access: `True`
- no_external_llm: `True`
- no_promotion: `True`

## Limits

- Single-op covers add/sub/mul/div with two distinct quantity slots only; multi-step/nested and frac_of are not yet covered.
- Labels come from curriculum equations for training supervision; no evaluator gold is passed to runtime.
- 136R4 100% was on a small formal-inventory curriculum; real-math transfer is unproven. This run does not train or evaluate a model.
- No raw third-party question text is written; promotion NONE; next 162A concept-model pilot requires separate approval after reviewing these counts.
