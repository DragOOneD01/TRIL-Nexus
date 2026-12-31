# NEXUS-167R12R1 — R12_BOUNDED_DISCOVERY_PASSED

Production promotion — none. Bounded R12 discovery pilot in a grounded transfer/inventory mini-world; generator / selector / verifier separated; no training/neural encoder/external adapter/external LLM/network; promotion NONE.

protocol_gates_all_true — `True`
capability_result — `PARTIAL`
provenance_status — `VERIFIED`
promotion — `NONE`.

## Frozen parents (read-only)

- chain statuses `{'stage_l_summary': 'STAGE_L_ORTHOGRAPHIC_EXAMS_PASSED', 'stage_w_summary': 'STAGE_W_WORD_CONCEPTS_PASSED', 'stage_p_summary': 'STAGE_P_PHRASE_CONCEPTS_PASSED', 'stage_c_summary': 'STAGE_C_COMPOSED_STRUCTURES_PASSED', 'stage_s_summary': 'STAGE_S_SEMANTIC_LAYER_PASSED', 'stage_r10_summary': 'DIAGNOSTIC_COMPLETE', 'stage_r11_summary': 'R11_TIER1_SEMANTIC_EXPANSION_PASSED', 'stage_tier2_summary': 'R11_TIER2_SEMANTIC_EXPANSION_PASSED', 'stage_tier3_summary': 'R11_TIER3_SEMANTIC_EXPANSION_PASSED', 'stage_tier4_summary': 'R11_TIER4_SEMANTIC_EXPANSION_PASSED', 'stage_audit168_summary': 'AUDIT_COMPLETE'}`
- recorded parent artifacts checked `61` ok `True`
- retention: L `True`; W `True`; P `True`; C `True`; S `True`; R10 baseline `True`; R11 Tier1 `True`; Tier2 `True`; Tier3 `True`; Tier4 `True`; artifacts unchanged `True`

## Discovery separation — generator / selector / verifier

- HRL Frontier: device `cpu`; frozen `True`; new parameters `0`; weight updates `0`; calls in main discovery `12`; total calls `76`; checkpoint hashes unchanged `True`
- primary discovery: generator `generic_delta_role_position_enumeration` enumerated `120` role-position hypotheses -> proposals `1`; verifier verified `1` / inconsistent `0`; selector `frozen_hrl_frontier_candidate_local_reachability` selections `{'5': {'status': 'selected_unique', 'selector_status': 'HRL_SELECTED', 'proposals_count': 1, 'goal_count': 3, 'compatible_count': 1, 'reachable_counts': [3], 'selector_policy': 'frozen HRL Frontier candidate-local reachability; full-goal candidates retained nonexclusively; ties retained; no Python fallback', 'bfs_witness_counts': [3], 'calls_delta': None}}`; committed schemas `1`
- paraphrase discovery: generator enumerated `360` hypotheses -> proposals `1`; selector selections `{'6': {'status': 'selected_unique', 'selector_status': 'HRL_SELECTED', 'proposals_count': 1, 'goal_count': 3, 'compatible_count': 1, 'reachable_counts': [3], 'selector_policy': 'frozen HRL Frontier candidate-local reachability; full-goal candidates retained nonexclusively; ties retained; no Python fallback', 'bfs_witness_counts': [3], 'calls_delta': None}}`; committed schemas `1`; final schema count `3`

## Fresh bounded-discovery exams

- main transfer `{'total': 12, 'correct': 12, 'accuracy': 1.0, 'errors': []}`
- paraphrase equivalence `{'total': 16, 'correct': 16, 'accuracy': 1.0, 'errors': []}`
- unknown before observation (abstention/evidence_need) `{'total': 4, 'correct': 4, 'accuracy': 1.0, 'errors': []}`
- unknown-word reuse after observation `{'total': 8, 'correct': 8, 'accuracy': 1.0, 'errors': []}`
- still-unknown verbs after acquisition `{'total': 4, 'correct': 4, 'accuracy': 1.0, 'errors': []}`
- after retraction/restore `{'total': 4, 'correct': 4, 'accuracy': 1.0, 'errors': []}`
- insufficient observations `{'total': 4, 'correct': 4, 'accuracy': 1.0, 'errors': []}`
- protocol checks `{'acquire_status': True, 'conflict_fail_closed': True, 'retract_status': True, 'after_retract_abstains': True, 'restore_status': True, 'after_restore_existing_event': True, 'insufficient_no_schema_change': True}`

## Mandatory controls / baselines / ablations

- hand-coded schema baseline: `{'main_transfer': {'total': 12, 'correct': 12, 'accuracy': 1.0}, 'paraphrase': {'total': 16, 'correct': 16, 'accuracy': 1.0}}`
- selection-only fixed-list baseline (isolates selection from generation): `{'main_transfer': {'total': 12, 'correct': 12, 'accuracy': 1.0}, 'paraphrase': {'total': 16, 'correct': 16, 'accuracy': 1.0}}`; fixed candidates `6`; committed schemas `2`
- random/shuffled states: committed schemas `0`; committed predictions `0` / `12`
- language-only: invented events `0`; abstained with evidence_need `28` / `28`
- role ablations: `{'lose': {'total': 12, 'correct': 0, 'accuracy': 0.0}, 'gain': {'total': 12, 'correct': 0, 'accuracy': 0.0}, 'object': {'total': 12, 'correct': 0, 'accuracy': 0.0}, 'quantity': {'total': 12, 'correct': 0, 'accuracy': 0.0}}`
- experience ablation remove-all: `{'total': 12, 'correct': 0, 'accuracy': 0.0}`; remove-one: `{'total': 12, 'correct': 12, 'accuracy': 1.0}`
- evidence ablation without observation: `{'total': 8, 'correct': 0, 'accuracy': 0.0}`; committed `0`

## Cold reload (hypothesis journal child, no gold)

- returncode `0`; predictions equal `True`; verified `True`

## Historical Transformer reference (read-only)

- head-to-head performed `False`; historical Transformer 164B/166B baselines are evidence-extraction/native-answer references on real ASDiv/MAWPS questions; R12 is a controlled synthetic grounded mini-world discovery pilot; no direct numeric comparison; future matched comparison: matched independent R169 comparison remains reserved; no Transformer runtime use here

## Stage mastery

- main_transfer_floor: `True`
- paraphrase_floor: `True`
- unknown_before_abstention_floor: `True`
- unknown_after_reuse_floor: `True`
- unknown_still_abstention_floor: `True`
- after_restore_floor: `True`
- insufficient_abstention_floor: `True`
- protocol_all_true: `True`
- discovery_primary_unique: `True`
- discovery_paraphrase_unique: `True`
- final_schema_count_three: `True`

## Checks

- selfcheck: `True`
- parents_verified: `True`
- recorded_parent_hashes_ok: `True`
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
- frozen_artifacts_unchanged: `True`
- hrl_frontier_frozen: `True`
- hrl_checkpoints_unchanged: `True`
- hrl_frontier_called_in_discovery: `True`
- generator_generic_enumeration: `True`
- generator_no_target_grammar_table: `True`
- selector_used_frozen_hrl: `True`
- verifier_checked_public_states: `True`
- hand_coded_baseline_reported: `True`
- selection_only_baseline_reported: `True`
- random_shuffled_control_no_commit: `True`
- language_only_control_abstains: `True`
- role_ablations_selective_degradation: `True`
- experience_ablation_degrades: `True`
- evidence_ablation_degrades: `True`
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
- bounded_discovery_only: `True`
- no_general_grammar_discovery_claim: `True`
- no_semantic_authority_veto: `True`
- historical_transformer_reference_read_only: `True`
- lineage_checkpoints_unchanged: `True`
- historical_core_unchanged: `True`
- checkpoint_integrity: `True`
- native_access_regressions: `True`
- native_retention: `True`
- no_promotion: `True`
- main_transfer_floor: `True`
- paraphrase_floor: `True`
- unknown_before_abstention_floor: `True`
- unknown_after_reuse_floor: `True`
- unknown_still_abstention_floor: `True`
- after_restore_floor: `True`
- insufficient_abstention_floor: `True`
- protocol_all_true: `True`
- discovery_primary_unique: `True`
- discovery_paraphrase_unique: `True`
- final_schema_count_three: `True`

## Limits

- Bounded synthetic grounded mini-world only: three primary transfer experiences and three paraphrase experiences; discovery is generic role-position alignment over declared observable delta primitives followed by public-state verification and HRL reachability selection. Not general natural-language grammar discovery, not real-world semantics; no target grammar table in the generator; no hidden solver/LLM/network/training.
- Hand-coded schema and selection-only baselines are explicit baselines, never runtime components; selection-only showing full accuracy is expected and confirms why generation vs selection must be reported separately.
- Historical Transformer 164B/166B baselines remain read-only references on a different task; matched independent comparison remains R169; promotion NONE; human semantic audit pending.

