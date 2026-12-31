# NEXUS-167R6 — STAGE_W_WORD_CONCEPTS_PASSED

Production promotion — none. Stage-W word-concept learner with mandatory WITH-Stage-L vs WITHOUT-Stage-L comparison under equivalent exposures and evaluation; no Stage P/C; no external adapter; no neural encoder/training; no LLM.

protocol_gates_all_true — `True`
capability_result — `PARTIAL`
provenance_status — `VERIFIED`
promotion — `NONE`.

## Stage L parent (frozen, read-only)

- status `STAGE_L_ORTHOGRAPHIC_EXAMS_PASSED`; verified `True`; letter forms `52`; retained `True`
- associations sha256 `47087411acd2be80f3f7979df09b3071375529c948d421e60c746a6644f0ffff`

## Stage W teaching (identical for both arms)

- taught words `180` (real `168`, synthetic `12`), unique opaque concepts `180`
- with Stage L acquisition statuses `{'bound': 180}`; learned `180`
- without Stage L acquisition statuses `{'bound': 180}`; learned `180`
- conflict probe with `{'status': 'conflict', 'existing_target': 131, 'proposed_target': 132}` / fail-closed `True`; without `{'status': 'conflict', 'existing_target': 131, 'proposed_target': 132}` / fail-closed `True`

## Stage W exams — WITH Stage L

- W1 recall `{'total': 180, 'correct': 180, 'accuracy': 1.0}`; unseen abstention `{'total': 65, 'correct': 65, 'accuracy': 1.0}`; false-accept `0.0`
- W2 variant transfer `{'total': 540, 'correct': 540, 'accuracy': 1.0}`
- W3 repair `{'total': 120, 'correct': 120, 'accuracy': 1.0}`; abstention `{'total': 37, 'correct': 37, 'accuracy': 1.0}`; false-accept `0.0`
- W4 query accuracy `{'total': 240, 'correct': 240, 'accuracy': 1.0}`

## Stage W exams — WITHOUT Stage L (equivalent conditions)

- W1 recall `{'total': 180, 'correct': 180, 'accuracy': 1.0}`; unseen abstention `{'total': 65, 'correct': 65, 'accuracy': 1.0}`; false-accept `0.0`
- W2 variant transfer `{'total': 540, 'correct': 0, 'accuracy': 0.0}`
- W3 repair `{'total': 120, 'correct': 0, 'accuracy': 0.0}`; abstention `{'total': 37, 'correct': 37, 'accuracy': 1.0}`; false-accept `0.0`
- W4 query accuracy `{'total': 240, 'correct': 240, 'accuracy': 1.0}`

## Mandatory comparison / efficiency

- W2 variant transfer gain (with - without): `1.0`
- W4 exposures to criterion (1.0): with `60` vs without `240`; reduction ratio `4.0`
- W4 accuracy at fixed budget (60 exposures): with `1.0` vs without `0.25`; gain `0.75`
- W4 final accuracy: with `1.0` vs without `1.0`

## Causal ablations

- no-uppercase-associations: W2 `{'total': 540, 'correct': 0, 'accuracy': 0.0}` (drop `1.0`)
- no-repair: W3 repair `0.0` (drop `1.0`)

## Cold reload children (no gold passed)

- with_stage_l: rc `0`, predictions equal `True`, metrics equal `True`, verified `True`
- without_stage_l: rc `0`, predictions equal `True`, metrics equal `True`, verified `True`

## Stage W mastery

- W1_recall_with_floor: `True`
- W1_recall_without_parity: `True`
- W1_unseen_abstention_with_floor: `True`
- W1_unseen_abstention_without_floor: `True`
- W2_variant_transfer_with_floor: `True`
- W2_transfer_gain_vs_without: `True`
- W3_repair_with_floor: `True`
- W3_abstention_with_floor: `True`
- W4_query_accuracy_with_floor: `True`
- W4_fixed_budget_accuracy_floor: `True`
- W4_transfer_gain_vs_without: `True`
- W4_exposure_reduction: `True`
- false_accept_limit: `True`

## Checks

- selfcheck: `True`
- license_acknowledged: `True`
- source_corpus_present: `True`
- source_license_present: `True`
- corpus_valid_rows_ge_1: `True`
- splits_unique: `True`
- splits_disjoint: `True`
- no_exposed50_overlap_in_splits: `True`
- word_type_split_valid: `True`
- stage_l_parent_verified: `True`
- stage_l_retained: `True`
- word_associations_with_stage_l: `True`
- word_associations_without_stage_l: `True`
- conflict_fail_closed: `True`
- W1_recall_with_floor: `True`
- W1_recall_without_parity: `True`
- W1_unseen_abstention_with_floor: `True`
- W1_unseen_abstention_without_floor: `True`
- W2_variant_transfer_with_floor: `True`
- W2_transfer_gain_vs_without: `True`
- W3_repair_with_floor: `True`
- W3_abstention_with_floor: `True`
- W4_query_accuracy_with_floor: `True`
- W4_fixed_budget_accuracy_floor: `True`
- W4_transfer_gain_vs_without: `True`
- W4_exposure_reduction: `True`
- W4_without_reaches_final_mastery: `True`
- false_accept_limit: `True`
- ablation_no_uppercase_drops_transfer: `True`
- ablation_no_repair_drops_repair: `True`
- cold_reload_verified: `True`
- no_downstream_stages_in_version: `True`
- no_stage_p_c_executed: `True`
- no_training_or_neural_encoder: `True`
- no_external_adapter: `True`
- no_external_llm: `True`
- no_network: `True`
- no_raw_question_text_stored: `True`
- official_gsm8k_test_not_accessed: `True`
- no_training_on_svamp_challenge: `True`
- no_colab_or_cloud: `True`
- lineage_checkpoints_unchanged: `True`
- historical_core_unchanged: `True`
- checkpoint_integrity: `True`
- native_access_regressions: `True`
- native_retention: `True`
- no_promotion: `True`

## Limits

- Controlled symbolic lexical-association pilot: concept IDs are opaque unique integers taught only by exposure; no semantic grounding or general language claim.
- WITH Stage L uses the frozen R5R4 learned letter-form associations, positional binding and single-substitution repair/abstention; WITHOUT Stage L uses the same memory algorithm with raw-string exact identity only, under the same word stream and evaluation. The measured advantage is surface-form invariance/noise robustness and exposure efficiency, not semantic generalization beyond learned orthographic competences; the no-uppercase and no-repair ablations test causal reliance.
- No Stage P/C; no external adapter/neural encoder/training/LLM; no raw question text stored; historical core/checkpoints/access/retention checked read-only; promotion NONE; human semantic audit pending.
