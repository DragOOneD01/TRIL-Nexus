# NEXUS-169A — R169A_HARD_EXAM_COMPLETED

Production promotion — none. Harder native independent R169-A synthetic exam over frozen R12R1 runtime; no training/network/external LLM/raw third-party text; protocols separate from capability mastery; promotion NONE.

protocol_gates_all_true — `True`
capability_result — `PARTIAL`
provenance_status — `VERIFIED`
promotion — `NONE`.

## Frozen parents (read-only)

- chain statuses `{'stage_l_summary': 'STAGE_L_ORTHOGRAPHIC_EXAMS_PASSED', 'stage_w_summary': 'STAGE_W_WORD_CONCEPTS_PASSED', 'stage_p_summary': 'STAGE_P_PHRASE_CONCEPTS_PASSED', 'stage_c_summary': 'STAGE_C_COMPOSED_STRUCTURES_PASSED', 'stage_s_summary': 'STAGE_S_SEMANTIC_LAYER_PASSED', 'stage_r10_summary': 'DIAGNOSTIC_COMPLETE', 'stage_r11_summary': 'R11_TIER1_SEMANTIC_EXPANSION_PASSED', 'stage_tier2_summary': 'R11_TIER2_SEMANTIC_EXPANSION_PASSED', 'stage_tier3_summary': 'R11_TIER3_SEMANTIC_EXPANSION_PASSED', 'stage_tier4_summary': 'R11_TIER4_SEMANTIC_EXPANSION_PASSED', 'stage_audit168_summary': 'AUDIT_COMPLETE'}`; recorded chain parent hashes ok `True`
- R12R1 status `R12_BOUNDED_DISCOVERY_PASSED`, recorded parent artifacts `63`; audit169 `AUDIT_COMPLETE`
- retention: L `True`; W `True`; P `True`; C `True`; S `True`; R10 baseline `True`; R11 Tier1 `True`; Tier2 `True`; Tier3 `True`; Tier4 `True`; R12R1 `True`; artifacts unchanged `True`

## Harder exam categories (sealed gold)

- overall `32/64` = `0.5000`; false accepts `8`; overall floor `0.7` mastered `False`

- `H1_heldout_combinations`: correct `12/12` = `1.0000`; abstentions `0`; false accepts `0`; floor `0.9` mastered `True`
- `H2_multi_event_composition`: correct `0/8` = `0.0000`; abstentions `8`; false accepts `0`; floor `0.5` mastered `False`
- `H3_ambiguity_context`: correct `4/12` = `0.3333`; abstentions `8`; false accepts `4`; floor `0.6` mastered `False`
- `H4_counterfactual_update`: correct `4/8` = `0.5000`; abstentions `4`; false accepts `0`; floor `0.75` mastered `False`
- `H5_unknown_acquisition`: correct `8/12` = `0.6667`; abstentions `6`; false accepts `0`; floor `0.8` mastered `False`
- `H6_false_accept_guards`: correct `4/12` = `0.3333`; abstentions `8`; false accepts `4`; floor `0.75` mastered `False`

## Discovery / protocol execution

- HRL Frontier CPU frozen `True`; main calls `12`; total calls `12`; checkpoint hashes unchanged `True`
- base schemas `2`; final schemas `5`; unknown observations `['acquired', 'acquired']`
- ambiguous observation `no_commitment`; conflict observation `conflict`; context observations `['no_commitment', 'no_commitment']`; new construction `no_commitment`
- H4 protocol: brix A `acquired`; pre `{'status': 'ok', 'event': {'lose': 'fay', 'gain': 'gus', 'object': 'beads', 'quantity': '4'}}`; retract `retracted`; after-retract `{'status': 'no_commitment', 'reason': 'unknown_surface_token', 'evidence_need': ['before_after_inventories']}`; B update `no_commitment`; restore `acquired`

## Mandatory controls / baselines / ablations

- hand-coded schema baseline (H1): `{'total': 12, 'correct': 12, 'accuracy': 1.0, 'false_accepts': 0}`
- selection-only fixed-list baseline (H1): `{'total': 12, 'correct': 12, 'accuracy': 1.0, 'false_accepts': 0}`; fixed candidates `6`
- random/shuffled states: committed schemas `0`; committed predictions `0` / `12`
- language-only: invented events `0`; abstained with evidence_need `12` / `12`
- role ablations (H1): `{'lose': {'total': 12, 'correct': 0, 'accuracy': 0.0, 'false_accepts': 0}, 'gain': {'total': 12, 'correct': 0, 'accuracy': 0.0, 'false_accepts': 0}, 'object': {'total': 12, 'correct': 0, 'accuracy': 0.0, 'false_accepts': 0}, 'quantity': {'total': 12, 'correct': 0, 'accuracy': 0.0, 'false_accepts': 0}}`
- no-observation ablation (H5): `{'total': 12, 'correct': 2, 'accuracy': 0.16666666666666666, 'false_accepts': 0}`; committed `0`

## Cold reload (journal child, no gold)

- returncode `0`; predictions equal `True`; verified `True`

## Capability mastery vs protocol

- category mastery `{'H1_heldout_combinations': True, 'H2_multi_event_composition': False, 'H3_ambiguity_context': False, 'H4_counterfactual_update': False, 'H5_unknown_acquisition': False, 'H6_false_accept_guards': False}`; overall mastery `False`; capability result `PARTIAL`
- Protocol gates are separated from capability mastery: a complete, honest exam can expose failed categories without turning them into protocol failures.

## Protocol checks

- selfcheck: `True`
- parents_verified: `True`
- chain_recorded_parent_hashes_ok: `True`
- r12r1_parent_verified: `True`
- audit169_verified: `True`
- base_parent_hashes_ok: `True`
- r12r1_audit169_hashes_ok: `True`
- stage_l_competence_retained: `True`
- stage_w_competence_retained: `True`
- stage_p_competence_retained: `True`
- stage_c_competence_retained: `True`
- stage_s_competence_retained: `True`
- stage_r10_baseline_preserved: `True`
- stage_r11_tier1_competence_retained: `True`
- stage_tier2_competence_retained: `True`
- stage_tier3_competence_retained: `True`
- stage_tier4_competence_retained: `True`
- stage_r12r1_competence_retained: `True`
- frozen_artifacts_unchanged: `True`
- hrl_frontier_frozen: `True`
- hrl_checkpoints_unchanged: `True`
- hrl_frontier_called_in_discovery: `True`
- base_schemas_two: `True`
- unknown_observations_acquired: `True`
- ambiguous_observation_rejected: `True`
- conflict_fail_closed: `True`
- context_observations_not_fabricated: `True`
- new_construction_not_fabricated: `True`
- hand_coded_baseline_reported: `True`
- selection_only_baseline_reported: `True`
- random_shuffled_control_no_commit: `True`
- language_only_control_abstains: `True`
- role_ablations_degrade: `True`
- no_observation_ablation_degrades: `True`
- cold_reload_verified: `True`
- cold_reload_predictions_equal: `True`
- gold_not_in_public: `True`
- no_raw_third_party_text_stored: `True`
- no_training: `True`
- no_neural_encoder: `True`
- no_external_adapter: `True`
- no_external_llm: `True`
- no_network: `True`
- no_external_solver: `True`
- bounded_native_exam_only: `True`
- no_general_grammar_discovery_claim: `True`
- no_semantic_authority_veto: `True`
- lineage_checkpoints_unchanged: `True`
- historical_core_unchanged: `True`
- checkpoint_integrity: `True`
- native_access_regressions: `True`
- native_retention: `True`
- no_promotion: `True`

## Limits

- R169-A is the synthetic harder native arm only. It evaluates the frozen R12R1 native discovery runtime without modifying it; failures on multi-event, context, counterfactual-remapping, new-construction and type/distractor categories are real capability findings, not protocol failures.
- No real-language matched Transformer 164B/166B arm was run here; that remains reserved for R169-B. No training/neural encoder/external adapter/external LLM/network/external solver/raw third-party text; no general grammar discovery claim; no semantic authority veto; promotion NONE; human semantic audit pending.

