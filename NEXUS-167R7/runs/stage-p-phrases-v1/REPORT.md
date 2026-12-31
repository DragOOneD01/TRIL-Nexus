# NEXUS-167R7 — STAGE_P_PHRASE_CONCEPTS_PASSED

Production promotion — none. Stage-P phrase-concept composition over the frozen Stage-W word memory with mandatory WITH-Stage-W vs WITHOUT-Stage-W comparison under equivalent stream/evaluation; no Stage C; no hand-coded grammar; no external adapter; no neural encoder/training; no LLM.

protocol_gates_all_true — `True`
capability_result — `PARTIAL`
provenance_status — `VERIFIED`
promotion — `NONE`.

## Stage W / Stage L parent (frozen, read-only)

- Stage W status `STAGE_W_WORD_CONCEPTS_PASSED`; verified `True`; word-memory associations `180`; vocabulary coverage `180/180`; retained `True`
- Stage L associations sha256 `47087411acd2be80f3f7979df09b3071375529c948d421e60c746a6644f0ffff`

## Stage P teaching (identical for both arms)

- vocabulary from Stage W `180` learned words; taught phrases `150`; phrase meaning `ordered tuple of learned word-concept IDs`
- with Stage W statuses `{'bound': 150}`; learned `150`
- without Stage W statuses `{'bound': 150}`; learned `150`
- conflict probe with `{'status': 'conflict', 'existing_target': [162, 104], 'proposed_target': [163, 104]}` / fail-closed `True`; without `{'status': 'conflict', 'existing_target': [162, 104], 'proposed_target': [163, 104]}` / fail-closed `True`

## Stage P exams — WITH Stage W

- P1 recall `{'total': 150, 'correct': 150, 'accuracy': 1.0}`; unseen abstention `{'total': 30, 'correct': 30, 'accuracy': 1.0}`; false-accept `0.0`
- P2 composition `{'total': 150, 'correct': 150, 'accuracy': 1.0}`; case variants `{'total': 100, 'correct': 100, 'accuracy': 1.0}`
- P3 order discrimination `{'total': 120, 'correct': 120, 'accuracy': 1.0}`
- P4 unique reconstruction `{'total': 80, 'correct': 80, 'accuracy': 1.0}`; abstention `{'total': 45, 'correct': 45, 'accuracy': 1.0}`; false-accept `0.0`
- P5 valid `{'total': 40, 'correct': 40, 'accuracy': 1.0}`; word-typo repair `{'total': 40, 'correct': 40, 'accuracy': 1.0}`; phrase repair `{'total': 40, 'correct': 40, 'accuracy': 1.0}`; abstention `{'total': 55, 'correct': 55, 'accuracy': 1.0}`; false-accept `0.0`

## Stage P exams — WITHOUT Stage W (equivalent conditions)

- P1 recall `{'total': 150, 'correct': 150, 'accuracy': 1.0}`; unseen abstention `{'total': 30, 'correct': 30, 'accuracy': 1.0}`; false-accept `0.0`
- P2 composition `{'total': 150, 'correct': 0, 'accuracy': 0.0}`; case variants `{'total': 100, 'correct': 0, 'accuracy': 0.0}`
- P3 order discrimination `{'total': 120, 'correct': 0, 'accuracy': 0.0}`
- P4 unique reconstruction `{'total': 80, 'correct': 0, 'accuracy': 0.0}`; abstention `{'total': 45, 'correct': 45, 'accuracy': 1.0}`
- P5 valid `{'total': 40, 'correct': 0, 'accuracy': 0.0}`; word-typo repair `{'total': 40, 'correct': 0, 'accuracy': 0.0}`; phrase repair `{'total': 40, 'correct': 0, 'accuracy': 0.0}`; abstention `{'total': 55, 'correct': 55, 'accuracy': 1.0}`

## Mandatory comparison

- P2 composition gain (with - without): `1.0`
- P2 variants gain: `1.0`
- P3 order gain: `1.0`
- P4 unique reconstruction: with `1.0` vs without `0.0`
- P5 typo repair: with `1.0` vs without `0.0`

## Causal ablations

- no-word-repair: P5 typo repair `0.0` (drop `1.0`)
- no-uppercase-associations: P2 variants `0.0` (drop `1.0`)

## Cold reload children (no gold passed)

- with_stage_w: rc `0`, predictions equal `True`, metrics equal `True`, verified `True`
- without_stage_w: rc `0`, predictions equal `True`, metrics equal `True`, verified `True`

## Stage P mastery

- P1_recall_with_floor: `True`
- P1_recall_without_parity: `True`
- P1_unseen_abstention_with_floor: `True`
- P1_unseen_abstention_without_floor: `True`
- P2_composition_with_floor: `True`
- P2_composition_gain_vs_without: `True`
- P2_variants_with_floor: `True`
- P2_variants_gain_vs_without: `True`
- P3_order_with_floor: `True`
- P3_order_gain_vs_without: `True`
- P4_reconstruct_with_floor: `True`
- P4_abstention_with_floor: `True`
- P4_abstention_without_floor: `True`
- P5_valid_with_floor: `True`
- P5_typo_repair_with_floor: `True`
- P5_repair_with_floor: `True`
- P5_abstention_with_floor: `True`
- P5_abstention_without_floor: `True`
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
- stage_w_parent_verified: `True`
- stage_l_associations_consistent_with_stage_w_parent: `True`
- stage_w_memory_covers_vocabulary: `True`
- stage_parent_retained: `True`
- phrase_associations_with_stage_w: `True`
- phrase_associations_without_stage_w: `True`
- phrase_conflict_fail_closed: `True`
- P1_recall_with_floor: `True`
- P1_recall_without_parity: `True`
- P1_unseen_abstention_with_floor: `True`
- P1_unseen_abstention_without_floor: `True`
- P2_composition_with_floor: `True`
- P2_composition_gain_vs_without: `True`
- P2_variants_with_floor: `True`
- P2_variants_gain_vs_without: `True`
- P3_order_with_floor: `True`
- P3_order_gain_vs_without: `True`
- P4_reconstruct_with_floor: `True`
- P4_abstention_with_floor: `True`
- P4_abstention_without_floor: `True`
- P5_valid_with_floor: `True`
- P5_typo_repair_with_floor: `True`
- P5_repair_with_floor: `True`
- P5_abstention_with_floor: `True`
- P5_abstention_without_floor: `True`
- false_accept_limit: `True`
- ablation_no_word_repair_drops_typo: `True`
- ablation_no_uppercase_drops_variants: `True`
- cold_reload_verified: `True`
- no_downstream_stages_in_version: `True`
- no_stage_c_executed: `True`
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

- Controlled symbolic phrase-composition pilot: phrase forms are synthetic token sequences over the 180 learned word types; phrase meaning is the ordered tuple of learned opaque word-concept IDs; no semantic roles, relations, syntax or hand-coded grammar/parser; no general-language claim.
- WITH Stage W composes phrases from the frozen R6 word memory (which reuses frozen Stage-L learned letter associations, positional binding and word repair); WITHOUT Stage W learns only exact taught phrase forms via raw salted-hash phrase memory under the identical stream and evaluation. The measured advantage is compositional generalization/order/partial-repair reuse, confirmed by the no-word-repair and no-uppercase causal ablations.
- No Stage C; no external adapter/neural encoder/training/LLM; no raw question text stored; historical core/checkpoints/access/retention checked read-only; promotion NONE; human semantic audit pending.
