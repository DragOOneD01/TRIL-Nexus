# NEXUS-167R9 — STAGE_S_SEMANTIC_LAYER_PASSED

Production promotion — none. Stage-S bounded semantic layer over frozen Stage-C structures with separate grounded lexicon journal, semantic composition/binds/claims and semantically constrained reconstruction/repair; structure-only baseline + lexicon-lesion + no-semantic-bind ablations; no grammar discovery claim; no semantic authority veto; no neural encoder/training; no LLM.

protocol_gates_all_true — `True`
capability_result — `PARTIAL`
provenance_status — `VERIFIED`
promotion — `NONE`.

## Frozen L / W / P / C parents (read-only)

- chain statuses `{'stage_l': 'STAGE_L_ORTHOGRAPHIC_EXAMS_PASSED', 'stage_w': 'STAGE_W_WORD_CONCEPTS_PASSED', 'stage_p': 'STAGE_P_PHRASE_CONCEPTS_PASSED', 'stage_c': 'STAGE_C_COMPOSED_STRUCTURES_PASSED'}`; audit status `AUDIT_COMPLETE`
- retention re-execution: Stage L `{'predictions_equal': True, 'passed': True}`; Stage W `{'with_stage_l_predictions_equal': True, 'without_stage_l_predictions_equal': True, 'passed': True}`; Stage P `{'with_stage_w_predictions_equal': True, 'without_stage_w_predictions_equal': True, 'passed': True}`; Stage C `{'with_stage_p_predictions_equal': True, 'without_stage_p_predictions_equal': True, 'passed': True}`; artifacts unchanged `True`

## Semantic lexicon teaching (public curriculum, identical arms)

- grounded concepts `24`; semantic types `['action', 'entity', 'object', 'quantity']`; ungrounded concepts `10`
- acquisition statuses `{'bound': 24}`; entries `24`; conflict fail-closed `True`; retraction roundtrip `True`

## Stage S exams — WITH semantic layer

- S0 structure control `{'total': 60, 'correct': 60, 'accuracy': 1.0}`
- S1 recall `{'total': 24, 'correct': 24, 'accuracy': 1.0}`; unseen abstention `{'total': 20, 'correct': 20, 'accuracy': 1.0}`; false-accept `0.0`
- S2 composition `{'total': 60, 'correct': 60, 'accuracy': 1.0}`; bindings `{'total': 60, 'correct': 60, 'accuracy': 1.0}`; variants `{'total': 50, 'correct': 50, 'accuracy': 1.0}`
- S3 true accept `{'total': 30, 'correct': 30, 'accuracy': 1.0}`; false rejection `{'total': 30, 'correct': 30, 'accuracy': 1.0}`; unresolved abstention `{'total': 20, 'correct': 20, 'accuracy': 1.0}`
- S4 reconstruct unique `{'total': 25, 'correct': 25, 'accuracy': 1.0}`; abstention `{'total': 35, 'correct': 35, 'accuracy': 1.0}`; repair unique `{'total': 20, 'correct': 20, 'accuracy': 1.0}`; abstention `{'total': 25, 'correct': 25, 'accuracy': 1.0}`

## Stage S exams — structure-only baseline (no semantic layer)

- S0 structure control `{'total': 60, 'correct': 60, 'accuracy': 1.0}`
- S1 recall `{'total': 24, 'correct': 0, 'accuracy': 0.0}`; unseen abstention `{'total': 20, 'correct': 20, 'accuracy': 1.0}`
- S2 composition `{'total': 60, 'correct': 0, 'accuracy': 0.0}`; bindings `{'total': 60, 'correct': 0, 'accuracy': 0.0}`; variants `{'total': 50, 'correct': 0, 'accuracy': 0.0}`
- S3 true accept `{'total': 30, 'correct': 0, 'accuracy': 0.0}`; false rejection `{'total': 30, 'correct': 0, 'accuracy': 0.0}`; unresolved `{'total': 20, 'correct': 20, 'accuracy': 1.0}`
- S4 reconstruct unique `{'total': 25, 'correct': 0, 'accuracy': 0.0}`; repair unique `{'total': 20, 'correct': 0, 'accuracy': 0.0}`; abstention `{'total': 25, 'correct': 25, 'accuracy': 1.0}`

## Separate contribution / mandatory comparison

- S1 recall gain vs structure-only: `1.0`
- S2 composition gain: `1.0`; bindings gain `1.0`
- S3 true/false with `1.0`/`1.0` vs structure-only `0.0`/`0.0`
- S4 reconstruct unique: with `1.0` vs structure-only `0.0`; repair unique: with `1.0` vs structure-only `0.0`

## Causal ablations

- lexicon lesion (('entity', 'object', 'quantity'), 20 retracted): S1 recall `0.16666666666666666` (drop `0.8333333333333334`); S2 composition `0.0` (drop `1.0`); S0 structure control `1.0`
- no semantic bind: S2 bindings `0.0` (drop `1.0`)

## Cold reload children (no gold passed)

- with_semantic: rc `0`, predictions equal `True`, metrics equal `True`, verified `True`
- structure_only: rc `0`, predictions equal `True`, metrics equal `True`, verified `True`

## Stage S mastery

- S0_structure_control_with_floor: `True`
- S0_structure_control_structure_only_parity: `True`
- S1_recall_with_floor: `True`
- S1_recall_gain_vs_structure_only: `True`
- S1_unseen_abstention_with_floor: `True`
- S1_unseen_abstention_structure_only_floor: `True`
- S2_composition_with_floor: `True`
- S2_composition_gain_vs_structure_only: `True`
- S2_bindings_with_floor: `True`
- S2_bindings_gain_vs_structure_only: `True`
- S2_variants_with_floor: `True`
- S2_variants_gain_vs_structure_only: `True`
- S3_true_with_floor: `True`
- S3_true_gain_vs_structure_only: `True`
- S3_false_rejection_with_floor: `True`
- S3_false_gain_vs_structure_only: `True`
- S3_unresolved_abstention_with_floor: `True`
- S4_reconstruct_unique_with_floor: `True`
- S4_reconstruct_gain_vs_structure_only: `True`
- S4_reconstruct_abstention_with_floor: `True`
- S4_reconstruct_abstention_structure_only_floor: `True`
- S4_repair_unique_with_floor: `True`
- S4_repair_gain_vs_structure_only: `True`
- S4_repair_abstention_with_floor: `True`
- S4_repair_abstention_structure_only_floor: `True`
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
- stage_s_audit_verified: `True`
- stage_l_competence_retained: `True`
- stage_w_competence_retained: `True`
- stage_p_competence_retained: `True`
- stage_c_competence_retained: `True`
- frozen_artifacts_unchanged: `True`
- lexicon_entries_bound: `True`
- lexicon_conflict_fail_closed: `True`
- lexicon_retraction_roundtrip: `True`
- S0_structure_control_with_floor: `True`
- S0_structure_control_structure_only_parity: `True`
- S1_recall_with_floor: `True`
- S1_recall_gain_vs_structure_only: `True`
- S1_unseen_abstention_with_floor: `True`
- S1_unseen_abstention_structure_only_floor: `True`
- S2_composition_with_floor: `True`
- S2_composition_gain_vs_structure_only: `True`
- S2_bindings_with_floor: `True`
- S2_bindings_gain_vs_structure_only: `True`
- S2_variants_with_floor: `True`
- S2_variants_gain_vs_structure_only: `True`
- S3_true_with_floor: `True`
- S3_true_gain_vs_structure_only: `True`
- S3_false_rejection_with_floor: `True`
- S3_false_gain_vs_structure_only: `True`
- S3_unresolved_abstention_with_floor: `True`
- S4_reconstruct_unique_with_floor: `True`
- S4_reconstruct_gain_vs_structure_only: `True`
- S4_reconstruct_abstention_with_floor: `True`
- S4_reconstruct_abstention_structure_only_floor: `True`
- S4_repair_unique_with_floor: `True`
- S4_repair_gain_vs_structure_only: `True`
- S4_repair_abstention_with_floor: `True`
- S4_repair_abstention_structure_only_floor: `True`
- false_accept_limit: `True`
- ablation_lexicon_lesion_drops_S1_recall: `True`
- ablation_lexicon_lesion_drops_S2_composition: `True`
- ablation_lexicon_lesion_keeps_structure_control: `True`
- ablation_no_semantic_bind_drops_S2_bindings: `True`
- cold_reload_verified: `True`
- no_semantic_authority_veto: `True`
- no_grammar_discovery_claimed: `True`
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

- Controlled bounded semantic pilot: 24 selected learned word concepts are assigned opaque typed semantic atoms (entity/object/quantity/action) via a public curriculum; semantic composition maps frozen R8 structure trees to typed semantic trees; no real-world dictionary semantics, no grammar discovery claim, no semantic authority veto.
- Semantic layer output is a revisable reading/hypothesis; claims/requirements are verified against composed semantics with abstention; evaluator gold stays sealed; structure-only baseline and lesion/no-bind ablations measure separate contribution; structure-only passes the S0 structural control at parity.
- Semantics remains separate from native/HRL authority; no training/neural encoder/external adapter/LLM; no raw question text; prior L/W/P/C competences re-executed read-only for retention; promotion NONE; human semantic audit pending.
