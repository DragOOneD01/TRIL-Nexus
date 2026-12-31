# NEXUS-167R8 — STAGE_C_COMPOSED_STRUCTURES_PASSED

Production promotion — none. Stage-C composed hierarchical structures over frozen Stage-P phrase runtime with mandatory WITH-Stage-P vs WITHOUT-Stage-P comparison under equivalent stream/evaluation; cross-phrase binds, order/hierarchy, partial reconstruction, selective leaf/bind repair; no hand-coded grammar/semantic layer; no neural encoder/training; no LLM.

protocol_gates_all_true — `True`
capability_result — `PARTIAL`
provenance_status — `VERIFIED`
promotion — `NONE`.

## Frozen Stage L / W / P parents (read-only)

- Stage L `STAGE_L_ORTHOGRAPHIC_EXAMS_PASSED`; Stage W `STAGE_W_WORD_CONCEPTS_PASSED` (vocabulary `180`); Stage P `STAGE_P_PHRASE_CONCEPTS_PASSED` (taught phrases `150`)
- retention re-execution: Stage L `{'predictions_equal': True, 'passed': True}`; Stage W `{'with_stage_l_predictions_equal': True, 'without_stage_l_predictions_equal': True, 'passed': True}`; Stage P `{'with_stage_w_predictions_equal': True, 'without_stage_w_predictions_equal': True, 'passed': True}`; artifacts unchanged `True`

## Stage C teaching (identical for both arms)

- structure meaning `resolved ordered hierarchy of phrase concepts with cross-phrase binds`; taught structures `120`; known phrases `150`
- with Stage P statuses `{'bound': 120}`; learned `120`
- without Stage P statuses `{'bound': 120}`; learned `120`
- conflict probe with `{'status': 'conflict', 'existing_target': ['group', [['phrase', [38, 100]], ['phrase', [159, 25, 57]], ['phrase', [20, 174]], ['bind', 20]]], 'proposed_target': ['group', [['phrase', [39, 100]], ['phrase', [159, 25, 57]], ['phrase', [20, 174]], ['bind', 20]]]}` / fail-closed `True`; without `{'status': 'conflict', 'existing_target': ['group', [['phrase', [38, 100]], ['phrase', [159, 25, 57]], ['phrase', [20, 174]], ['bind', 20]]], 'proposed_target': ['group', [['phrase', [39, 100]], ['phrase', [159, 25, 57]], ['phrase', [20, 174]], ['bind', 20]]]}` / fail-closed `True`

## Stage C exams — WITH Stage P

- C1 recall `{'total': 120, 'correct': 120, 'accuracy': 1.0}`; unseen abstention `{'total': 30, 'correct': 30, 'accuracy': 1.0}`; false-accept `0.0`
- C2 composition `{'total': 120, 'correct': 120, 'accuracy': 1.0}`; case variants `{'total': 80, 'correct': 80, 'accuracy': 1.0}`
- C3 order/hierarchy `{'total': 100, 'correct': 100, 'accuracy': 1.0}`
- C4 binding `{'total': 80, 'correct': 80, 'accuracy': 1.0}`
- C5 unique reconstruction `{'total': 60, 'correct': 60, 'accuracy': 1.0}`; abstention `{'total': 40, 'correct': 40, 'accuracy': 1.0}`; false-accept `0.0`
- C6 valid `{'total': 30, 'correct': 30, 'accuracy': 1.0}`; word-typo repair `{'total': 30, 'correct': 30, 'accuracy': 1.0}`; leaf repair `{'total': 30, 'correct': 30, 'accuracy': 1.0}`; bind repair `{'total': 25, 'correct': 25, 'accuracy': 1.0}`; abstention `{'total': 44, 'correct': 44, 'accuracy': 1.0}`; false-accept `0.0`

## Stage C exams — WITHOUT Stage P (equivalent conditions)

- C1 recall `{'total': 120, 'correct': 120, 'accuracy': 1.0}`; unseen abstention `{'total': 30, 'correct': 30, 'accuracy': 1.0}`; false-accept `0.0`
- C2 composition `{'total': 120, 'correct': 0, 'accuracy': 0.0}`; case variants `{'total': 80, 'correct': 0, 'accuracy': 0.0}`
- C3 order/hierarchy `{'total': 100, 'correct': 0, 'accuracy': 0.0}`
- C4 binding `{'total': 80, 'correct': 0, 'accuracy': 0.0}`
- C5 unique reconstruction `{'total': 60, 'correct': 0, 'accuracy': 0.0}`; abstention `{'total': 40, 'correct': 40, 'accuracy': 1.0}`
- C6 valid `{'total': 30, 'correct': 0, 'accuracy': 0.0}`; word-typo repair `{'total': 30, 'correct': 0, 'accuracy': 0.0}`; leaf repair `{'total': 30, 'correct': 0, 'accuracy': 0.0}`; bind repair `{'total': 25, 'correct': 0, 'accuracy': 0.0}`; abstention `{'total': 44, 'correct': 44, 'accuracy': 1.0}`

## Mandatory comparison

- C2 composition gain: `1.0`
- C2 variants gain: `1.0`
- C3 order/hierarchy gain: `1.0`
- C4 binding gain: `1.0`
- C5 reconstruct: with `1.0` vs without `0.0`
- C6 leaf repair: with `1.0` vs without `0.0`; bind repair: with `1.0` vs without `0.0`

## Causal ablations

- phrase-memory-only: C2 variants `0.0` (drop `1.0`); C5 reconstruct `0.0` (drop `1.0`)
- no-word-repair: C6 typo repair `0.0` (drop `1.0`)
- no-uppercase-associations: C2 variants `0.0` (drop `1.0`)

## Cold reload children (no gold passed)

- with_stage_p: rc `0`, predictions equal `True`, metrics equal `True`, verified `True`
- without_stage_p: rc `0`, predictions equal `True`, metrics equal `True`, verified `True`

## Stage C mastery

- C1_recall_with_floor: `True`
- C1_recall_without_parity: `True`
- C1_unseen_abstention_with_floor: `True`
- C1_unseen_abstention_without_floor: `True`
- C2_composition_with_floor: `True`
- C2_composition_gain_vs_without: `True`
- C2_variants_with_floor: `True`
- C2_variants_gain_vs_without: `True`
- C3_order_with_floor: `True`
- C3_order_gain_vs_without: `True`
- C4_binding_with_floor: `True`
- C4_binding_gain_vs_without: `True`
- C5_reconstruct_with_floor: `True`
- C5_abstention_with_floor: `True`
- C5_abstention_without_floor: `True`
- C6_valid_with_floor: `True`
- C6_typo_repair_with_floor: `True`
- C6_leaf_repair_with_floor: `True`
- C6_bind_repair_with_floor: `True`
- C6_abstention_with_floor: `True`
- C6_abstention_without_floor: `True`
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
- parents_verified: `True`
- stage_l_competence_retained: `True`
- stage_w_competence_retained: `True`
- stage_p_competence_retained: `True`
- frozen_artifacts_unchanged: `True`
- structure_associations_with_stage_p: `True`
- structure_associations_without_stage_p: `True`
- structure_conflict_fail_closed: `True`
- C1_recall_with_floor: `True`
- C1_recall_without_parity: `True`
- C1_unseen_abstention_with_floor: `True`
- C1_unseen_abstention_without_floor: `True`
- C2_composition_with_floor: `True`
- C2_composition_gain_vs_without: `True`
- C2_variants_with_floor: `True`
- C2_variants_gain_vs_without: `True`
- C3_order_with_floor: `True`
- C3_order_gain_vs_without: `True`
- C4_binding_with_floor: `True`
- C4_binding_gain_vs_without: `True`
- C5_reconstruct_with_floor: `True`
- C5_abstention_with_floor: `True`
- C5_abstention_without_floor: `True`
- C6_valid_with_floor: `True`
- C6_typo_repair_with_floor: `True`
- C6_leaf_repair_with_floor: `True`
- C6_bind_repair_with_floor: `True`
- C6_abstention_with_floor: `True`
- C6_abstention_without_floor: `True`
- false_accept_limit: `True`
- ablation_phrase_memory_only_drops_variants: `True`
- ablation_phrase_memory_only_drops_reconstruct: `True`
- ablation_no_word_repair_drops_typo: `True`
- ablation_no_uppercase_drops_variants: `True`
- cold_reload_verified: `True`
- no_semantic_layer_executed: `True`
- no_downstream_stages_in_version: `True`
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

- Controlled symbolic hierarchical-structure pilot: structure forms are explicit ordered trees over known phrases with explicit cross-phrase bind nodes; structure meaning is the resolved ordered hierarchy of opaque word-concept tuples; no semantic roles/relations, no grammar discovery, no semantics layer claim.
- WITH Stage P resolves phrase leaves and composes new hierarchical structures/binds/order/hierarchy/partial reconstruction/selective repair from frozen Stage-P competences (which chain to Stage W/L); WITHOUT Stage P learns only exact taught whole structures via raw salted-hash memory under the identical stream and evaluation. Causal ablations isolate phrase composition, word repair and Stage-L letter associations.
- Semantics remains a separate future layer; no semantic layer executed here. No neural encoder/training/external adapter/LLM; no raw question text stored; historical core/checkpoints/access/retention checked read-only; promotion NONE; human semantic audit pending.
