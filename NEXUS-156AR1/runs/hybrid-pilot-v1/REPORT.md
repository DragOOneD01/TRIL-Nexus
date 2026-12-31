# NEXUS-156AR1 — PARTIAL_OR_INCOMPLETE

Production promotion — none.
Hibrid: sinteză nativă din graf de dovezi publice + verificare nativă; armă B cu cvc5/Stitch explicite; regresie limbaj brut prin extractorul frozen 152C. Fără antrenament; fără GSM8K test; fără LLM extern; promotion NONE.

protocol_gates_all_true — `False`
capability_result — `PARTIAL` (protocol success is not a capability PASS)
provenance_status — `UNKNOWN`
promotion — `NONE`.

## External tools

- cvc5: `{'available': True, 'version': '1.5.0'}`
- stitch_core: `{'available': True, 'version': 'unknown'}`
- stitch discovery: `4` abstracții pe corpusul bibliotecă (separat de eval)

## Structured public-evidence synthesis

- **Arm A native-only**: `{'total': 64, 'justified_correct': 64, 'justified_wrong': 0, 'active_abstentions': 0, 'passive_abstentions': 0, 'exact_accuracy': 1.0, 'program_exact': 64, 'status_counts': {'JUSTIFIED': 64}, 'per_skill': {'sub_difference': {'total': 8, 'justified_correct': 8, 'justified_wrong': 0, 'active_abstentions': 0}, 'mul_groups': {'total': 8, 'justified_correct': 8, 'justified_wrong': 0, 'active_abstentions': 0}, 'div_share': {'total': 8, 'justified_correct': 8, 'justified_wrong': 0, 'active_abstentions': 0}, 'fraction_remaining': {'total': 8, 'justified_correct': 8, 'justified_wrong': 0, 'active_abstentions': 0}, 'add_mul_groups': {'total': 8, 'justified_correct': 8, 'justified_wrong': 0, 'active_abstentions': 0}, 'mul_then_sub': {'total': 8, 'justified_correct': 8, 'justified_wrong': 0, 'active_abstentions': 0}, 'three_step_chain': {'total': 8, 'justified_correct': 8, 'justified_wrong': 0, 'active_abstentions': 0}, 'add_total': {'total': 8, 'justified_correct': 8, 'justified_wrong': 0, 'active_abstentions': 0}}, 'mean_synthesis_steps': 4.375, 'cvc5_checked': 0, 'cvc5_equivalent': 0}`
- **Arm B hybrid explicit tools**: `{'total': 64, 'justified_correct': 64, 'justified_wrong': 0, 'active_abstentions': 0, 'passive_abstentions': 0, 'exact_accuracy': 1.0, 'program_exact': 64, 'status_counts': {'JUSTIFIED': 64}, 'per_skill': {'sub_difference': {'total': 8, 'justified_correct': 8, 'justified_wrong': 0, 'active_abstentions': 0}, 'mul_groups': {'total': 8, 'justified_correct': 8, 'justified_wrong': 0, 'active_abstentions': 0}, 'div_share': {'total': 8, 'justified_correct': 8, 'justified_wrong': 0, 'active_abstentions': 0}, 'fraction_remaining': {'total': 8, 'justified_correct': 8, 'justified_wrong': 0, 'active_abstentions': 0}, 'add_mul_groups': {'total': 8, 'justified_correct': 8, 'justified_wrong': 0, 'active_abstentions': 0}, 'mul_then_sub': {'total': 8, 'justified_correct': 8, 'justified_wrong': 0, 'active_abstentions': 0}, 'three_step_chain': {'total': 8, 'justified_correct': 8, 'justified_wrong': 0, 'active_abstentions': 0}, 'add_total': {'total': 8, 'justified_correct': 8, 'justified_wrong': 0, 'active_abstentions': 0}}, 'mean_synthesis_steps': 4.375, 'cvc5_checked': 0, 'cvc5_equivalent': 0}`
- **Contrast rejection**: `{'contrast_total': 320, 'contrast_accepted': 0, 'contrast_false_accept_rate': 0.0, 'status_counts': {'UNJUSTIFIED': 320}}`
- **Gap probes A**: `{'total': 16, 'active_abstentions': 15, 'evidence_need_nonempty': 15, 'status_match': 15, 'false_accepts': 1, 'passive_abstentions': 0, 'status_counts': {'INSUFFICIENT_EVIDENCE': 11, 'CONFLICT': 4, 'JUSTIFIED': 1}}`
- **Gap probes B**: `{'total': 16, 'active_abstentions': 15, 'evidence_need_nonempty': 15, 'status_match': 15, 'false_accepts': 1, 'passive_abstentions': 0, 'status_counts': {'INSUFFICIENT_EVIDENCE': 11, 'CONFLICT': 4, 'JUSTIFIED': 1}}`

## Raw-language regression (frozen 152C extractor, observed sets)

- **svamp_observed**: `{'total': 1000, 'extraction_schema_valid': 321, 'extraction_schema_valid_rate': 0.321, 'justified_correct': 11, 'justified_wrong': 296, 'active_abstentions': 693, 'passive_abstentions': 0, 'exact_accuracy': 0.011, 'status_counts': {'abstained_extraction': 679, 'UNJUSTIFIED': 14, 'JUSTIFIED': 307}, 'per_skill': {'Subtraction': {'total': 531, 'justified_correct': 2, 'justified_wrong': 169, 'active_abstentions': 360}, 'Addition': {'total': 195, 'justified_correct': 3, 'justified_wrong': 64, 'active_abstentions': 128}, 'Multiplication': {'total': 108, 'justified_correct': 2, 'justified_wrong': 31, 'active_abstentions': 75}, 'Common-Division': {'total': 165, 'justified_correct': 4, 'justified_wrong': 32, 'active_abstentions': 129}, 'Common-Divison': {'total': 1, 'justified_correct': 0, 'justified_wrong': 0, 'active_abstentions': 1}}, 'evidence_need_counts': {'evidence_graph_from_raw_language': 679, 'evidence_need_for_synthesis_from_predicted_graph': 14}}`
- **exposed50**: `{'total': 50, 'extraction_schema_valid': 12, 'extraction_schema_valid_rate': 0.24, 'justified_correct': 0, 'justified_wrong': 11, 'active_abstentions': 39, 'passive_abstentions': 0, 'exact_accuracy': 0.0, 'status_counts': {'abstained_extraction': 38, 'JUSTIFIED': 11, 'UNJUSTIFIED': 1}, 'per_skill': {'gsm8k_exposed_diagnostic': {'total': 50, 'justified_correct': 0, 'justified_wrong': 11, 'active_abstentions': 39}}, 'evidence_need_counts': {'evidence_graph_from_raw_language': 38, 'evidence_need_for_synthesis_from_predicted_graph': 1}}`
- **sealed_salted_regression**: `{'total': 243, 'extraction_schema_valid': 65, 'extraction_schema_valid_rate': 0.2674897119341564, 'justified_correct': 9, 'justified_wrong': 56, 'active_abstentions': 178, 'passive_abstentions': 0, 'exact_accuracy': 0.037037037037037035, 'status_counts': {'abstained_extraction': 178, 'JUSTIFIED': 65}, 'per_skill': {'sub': {'total': 83, 'justified_correct': 5, 'justified_wrong': 21, 'active_abstentions': 57}, 'add': {'total': 76, 'justified_correct': 2, 'justified_wrong': 20, 'active_abstentions': 54}, 'mul': {'total': 45, 'justified_correct': 2, 'justified_wrong': 6, 'active_abstentions': 37}, 'div': {'total': 39, 'justified_correct': 0, 'justified_wrong': 9, 'active_abstentions': 30}}, 'evidence_need_counts': {'evidence_graph_from_raw_language': 178}}`

## Gates

- synthesis_selfcheck: `True`
- evidence_selfcheck: `True`
- grounding_selfcheck: `True`
- extractor_selfcheck: `True`
- curriculum_selfcheck: `True`
- license_acknowledged: `True`
- frozen_extractor_checkpoint_integrity: `True`
- structured_cases_disjoint: `True`
- arm_a_native_only_executed: `True`
- arm_a_structured_targets_100: `True`
- arm_a_no_structured_wrong: `True`
- arm_b_structured_executed: `True`
- arm_b_structured_targets_100: `True`
- arm_b_no_structured_wrong: `True`
- arm_b_external_tools_available: `True`
- cvc5_verification_reported: `False`
- stitch_discovery_reported: `True`
- contrast_zero_false_accepts: `True`
- gaps_active_abstention_with_evidence_need: `False`
- no_training_performed: `True`
- official_gsm8k_test_not_accessed: `True`
- no_gsm8k_training_data_used: `True`
- no_svamp_challenge_training: `True`
- no_external_llm: `True`
- exposed50_regression_reported: `True`
- svamp_regression_reported: `True`
- lineage_checkpoints_unchanged: `True`
- historical_core_unchanged: `True`
- checkpoint_integrity: `True`
- native_access_regressions: `True`
- native_retention: `True`
- no_promotion: `True`

## Limits

- Arm A/B structured evaluate SINTEZA din grafuri de dovezi publice (specificație dată), nu grounding din limbaj brut; grounding-ul rămâne separat și este raportat prin regresia raw cu extractorul 152C.
- cvc5/Stitch sunt unelte externe explicite (BSD-3/MIT), folosite pentru verificare/abstractizare cu atribuire; nu sunt runtime solver ascuns și nu sunt declarate cogniție nativă. Dacă lipsesc, arm B e raportată incompletă.
- SVAMP/exposed-50/salted split sunt observate (regresie), nu unseen; testul oficial GSM8K rămâne sigilat; `promotion = NONE`; audit semantic uman în așteptare.
