# NEXUS-150 — ACADEMY_MULTISTEP_PLANNING_DIAGNOSTIC

Production promotion — none.
Multi-step five-quantity chain planning with stepwise working memory, verification, rollback/recovery and calibrated confidence on independent curriculum; frozen 149FR1 parent; frozen GSM8K diagnostic rechecked; official test untouched; no benchmark fitting.

capability_result — `PASS`
provenance_status — `VERIFIED`
promotion — `NONE`.

## Parent, chain contract, and objective

- Parent: `F:\Project Wall-E\components\TRIL-Nexus\NEXUS-149FR1\runs\lexical-v1\models\char149fr1.pt` sha256 `922173fda5a6fc2b80066fb50059cc5a9ef524b065d6158a88e984519ee27054` (unchanged `True`)
- Chain vocab known: `True`; 5 distinct quantities all rows: `True`; signature unseen by parent: `True`
- Parent covered signatures: `['add(mul(num,num),mul(num,num))', 'add(num,num)', 'div(num,num)', 'mul(num,num)', 'sub(mul(num,num),num)', 'sub(num,frac_of(num,num,num))', 'sub(num,num)']`
- After covered signatures: `['add(mul(num,num),mul(num,num))', 'add(num,num)', 'div(num,num)', 'mul(num,num)', 'sub(mul(add(num,num),num),add(num,num))', 'sub(mul(num,num),num)', 'sub(num,frac_of(num,num,num))', 'sub(num,num)']`
- Active objective targets: `['semantic_binding']` (24/24 probe cases)
- Evidence need: `['explicit_quantity_binding', 'fraction_whole_examples', 'valid_proper_fraction_examples']`

## Five-quantity chain probe before / after

- Before (149FR1 char parent): `{'total': 24, 'answer_correct': 0, 'answer_accuracy': 0.0, 'program_exact': 0, 'wrong_answers': 0, 'false_accepts': 0, 'active_abstentions': 24, 'passive_abstentions': 0, 'verification_rejected': 24, 'low_confidence_abstentions': 0, 'candidate_answer_correct': 0, 'mean_confidence': 0.8668734033902487, 'planner_recovered': 0, 'planner_total_attempts': 0, 'planner_rollbacks': 0, 'planner_max_operation_steps': 0, 'status_counts': {'abstained': 24}, 'per_skill': {'multi_step_five_quantity_chain': {'total': 24, 'correct': 0}}}`
- After (150 planner model): `{'total': 24, 'answer_correct': 24, 'answer_accuracy': 1.0, 'program_exact': 24, 'wrong_answers': 0, 'false_accepts': 0, 'active_abstentions': 0, 'passive_abstentions': 0, 'verification_rejected': 0, 'low_confidence_abstentions': 0, 'candidate_answer_correct': 23, 'mean_confidence': 0.983977384865284, 'planner_recovered': 1, 'planner_total_attempts': 25, 'planner_rollbacks': 0, 'planner_max_operation_steps': 4, 'status_counts': {'verified_answer': 24}, 'per_skill': {'multi_step_five_quantity_chain': {'total': 24, 'correct': 24}}}`
- Active abstentions resolved to correct answers: `24` / `24` (rate `1.0`)

## Retention (base 149B, paraphrase 149D, composition 149E, lexical 149FR1)

- Base before: `{'total': 70, 'answer_correct': 64, 'answer_accuracy': 0.9142857142857143, 'program_exact': 64, 'wrong_answers': 0, 'false_accepts': 0, 'active_abstentions': 6, 'passive_abstentions': 0, 'verification_rejected': 6, 'low_confidence_abstentions': 0, 'candidate_answer_correct': 64, 'mean_confidence': 0.9898126746926988, 'planner_recovered': 0, 'planner_total_attempts': 0, 'planner_rollbacks': 0, 'planner_max_operation_steps': 0, 'status_counts': {'verified_answer': 64, 'abstained': 6}, 'per_skill': {'sub': {'total': 10, 'correct': 8}, 'mul': {'total': 10, 'correct': 10}, 'div': {'total': 10, 'correct': 10}, 'fraction': {'total': 10, 'correct': 10}, 'units': {'total': 10, 'correct': 9}, 'multi_step': {'total': 10, 'correct': 10}, 'add': {'total': 10, 'correct': 7}}}`
- Base after: `{'total': 70, 'answer_correct': 68, 'answer_accuracy': 0.9714285714285714, 'program_exact': 70, 'wrong_answers': 0, 'false_accepts': 0, 'active_abstentions': 2, 'passive_abstentions': 0, 'verification_rejected': 0, 'low_confidence_abstentions': 2, 'candidate_answer_correct': 68, 'mean_confidence': 0.9900771805218288, 'planner_recovered': 0, 'planner_total_attempts': 72, 'planner_rollbacks': 0, 'planner_max_operation_steps': 2, 'status_counts': {'verified_answer': 68, 'abstained': 2}, 'per_skill': {'sub': {'total': 10, 'correct': 9}, 'mul': {'total': 10, 'correct': 10}, 'div': {'total': 10, 'correct': 10}, 'fraction': {'total': 10, 'correct': 10}, 'units': {'total': 10, 'correct': 10}, 'multi_step': {'total': 10, 'correct': 10}, 'add': {'total': 10, 'correct': 9}}}`
- Paraphrase before: `{'total': 24, 'answer_correct': 23, 'answer_accuracy': 0.9583333333333334, 'program_exact': 23, 'wrong_answers': 0, 'false_accepts': 0, 'active_abstentions': 1, 'passive_abstentions': 0, 'verification_rejected': 1, 'low_confidence_abstentions': 0, 'candidate_answer_correct': 23, 'mean_confidence': 0.9902623618642489, 'planner_recovered': 0, 'planner_total_attempts': 0, 'planner_rollbacks': 0, 'planner_max_operation_steps': 0, 'status_counts': {'verified_answer': 23, 'abstained': 1}, 'per_skill': {'div_sharing_paraphrase': {'total': 24, 'correct': 23}}}`
- Paraphrase after: `{'total': 24, 'answer_correct': 24, 'answer_accuracy': 1.0, 'program_exact': 24, 'wrong_answers': 0, 'false_accepts': 0, 'active_abstentions': 0, 'passive_abstentions': 0, 'verification_rejected': 0, 'low_confidence_abstentions': 0, 'candidate_answer_correct': 24, 'mean_confidence': 0.9993794361750284, 'planner_recovered': 0, 'planner_total_attempts': 24, 'planner_rollbacks': 0, 'planner_max_operation_steps': 1, 'status_counts': {'verified_answer': 24}, 'per_skill': {'div_sharing_paraphrase': {'total': 24, 'correct': 24}}}`
- Composition before: `{'total': 24, 'answer_correct': 24, 'answer_accuracy': 1.0, 'program_exact': 24, 'wrong_answers': 0, 'false_accepts': 0, 'active_abstentions': 0, 'passive_abstentions': 0, 'verification_rejected': 0, 'low_confidence_abstentions': 0, 'candidate_answer_correct': 24, 'mean_confidence': 0.9998863190412521, 'planner_recovered': 0, 'planner_total_attempts': 0, 'planner_rollbacks': 0, 'planner_max_operation_steps': 0, 'status_counts': {'verified_answer': 24}, 'per_skill': {'two_owner_total_composition': {'total': 24, 'correct': 24}}}`
- Composition after: `{'total': 24, 'answer_correct': 24, 'answer_accuracy': 1.0, 'program_exact': 24, 'wrong_answers': 0, 'false_accepts': 0, 'active_abstentions': 0, 'passive_abstentions': 0, 'verification_rejected': 0, 'low_confidence_abstentions': 0, 'candidate_answer_correct': 24, 'mean_confidence': 0.9999808222055435, 'planner_recovered': 0, 'planner_total_attempts': 24, 'planner_rollbacks': 0, 'planner_max_operation_steps': 3, 'status_counts': {'verified_answer': 24}, 'per_skill': {'two_owner_total_composition': {'total': 24, 'correct': 24}}}`
- Lexical before: `{'total': 28, 'answer_correct': 25, 'answer_accuracy': 0.8928571428571429, 'program_exact': 25, 'wrong_answers': 0, 'false_accepts': 0, 'active_abstentions': 3, 'passive_abstentions': 0, 'verification_rejected': 3, 'low_confidence_abstentions': 0, 'candidate_answer_correct': 25, 'mean_confidence': 0.9796583248036248, 'planner_recovered': 0, 'planner_total_attempts': 0, 'planner_rollbacks': 0, 'planner_max_operation_steps': 0, 'status_counts': {'abstained': 3, 'verified_answer': 25}, 'per_skill': {'sub': {'total': 4, 'correct': 3}, 'mul': {'total': 4, 'correct': 4}, 'div': {'total': 4, 'correct': 3}, 'fraction': {'total': 4, 'correct': 4}, 'units': {'total': 4, 'correct': 4}, 'multi_step': {'total': 4, 'correct': 4}, 'add': {'total': 4, 'correct': 3}}}`
- Lexical after: `{'total': 28, 'answer_correct': 25, 'answer_accuracy': 0.8928571428571429, 'program_exact': 27, 'wrong_answers': 0, 'false_accepts': 0, 'active_abstentions': 3, 'passive_abstentions': 0, 'verification_rejected': 0, 'low_confidence_abstentions': 2, 'candidate_answer_correct': 25, 'mean_confidence': 0.9661745152303151, 'planner_recovered': 0, 'planner_total_attempts': 35, 'planner_rollbacks': 0, 'planner_max_operation_steps': 2, 'status_counts': {'abstained': 3, 'verified_answer': 25}, 'per_skill': {'sub': {'total': 4, 'correct': 2}, 'mul': {'total': 4, 'correct': 4}, 'div': {'total': 4, 'correct': 4}, 'fraction': {'total': 4, 'correct': 4}, 'units': {'total': 4, 'correct': 4}, 'multi_step': {'total': 4, 'correct': 4}, 'add': {'total': 4, 'correct': 3}}}`

## Exploratory unseen-wording stress probe (not gated)

- Stress (unseen third wording variant): `{'total': 12, 'answer_correct': 0, 'answer_accuracy': 0.0, 'program_exact': 0, 'wrong_answers': 0, 'false_accepts': 0, 'active_abstentions': 12, 'passive_abstentions': 0, 'verification_rejected': 2, 'low_confidence_abstentions': 0, 'candidate_answer_correct': 0, 'mean_confidence': 0.8640425254901251, 'planner_recovered': 0, 'planner_total_attempts': 72, 'planner_rollbacks': 0, 'planner_max_operation_steps': 0, 'status_counts': {'abstained': 12}, 'per_skill': {'multi_step_five_quantity_chain': {'total': 12, 'correct': 0}}}`

## Continuation training

- Parameters: `780726`; char vocab `45`; program vocab `310`
- Early stop: `{'metric': 'dev_exact', 'target_score': 1.0, 'patience': 2, 'min_steps': 50, 'configured_steps': 800, 'observed_evaluations': 8, 'best_step': 500, 'best_score': 0.9489795918367347, 'best_loss': 0.05102040816326525, 'stopped_early': False, 'stop_step': None, 'stop_reason': None, 'steps_saved': 0}`
- Checkpoint: `F:\Project Wall-E\components\TRIL-Nexus\NEXUS-150\runs\planning-v1\models\char150.pt` sha256 `b474cca2c9b4c56de2876564d89508a39a2bbb246e7a25c1c425219ab8c9c820`
- Training evolution: `training-curve.csv`, `training-curve.svg` (8 evaluations)

## Confidence calibration (curriculum dev only)

- Calibration: `{'threshold': 0.8, 'dev_correct_confidence_5pct': 0.9735944867134094, 'confidence_cap': 0.8, 'dev_total': 294, 'dev_verified_candidates': 279, 'dev_correct_candidates': 279, 'dev_wrong_candidates': 0, 'dev_accepted_correct': 279, 'dev_accepted_wrong': 0, 'dev_correct_coverage': 0.9489795918367347, 'policy': 'threshold = min(0.80, 5th percentile of dev verified-correct candidate confidence); if no dev correct candidate, 0.80; dev selection split only, never exam/GSM8K labels', 'gold_used_for_calibration': True, 'calibration_scope': 'curriculum dev selection only'}`
- Dev summary: `{'total': 294, 'answer_correct': 279, 'answer_accuracy': 0.9489795918367347, 'program_exact': 279, 'wrong_answers': 0, 'false_accepts': 0, 'active_abstentions': 15, 'passive_abstentions': 0, 'verification_rejected': 15, 'low_confidence_abstentions': 0, 'candidate_answer_correct': 279, 'mean_confidence': 0.9920682471220185, 'planner_recovered': 0, 'planner_total_attempts': 294, 'planner_rollbacks': 0, 'planner_max_operation_steps': 4, 'status_counts': {'verified_answer': 279, 'abstained': 15}, 'per_skill': {'sub': {'total': 32, 'correct': 28}, 'mul': {'total': 29, 'correct': 29}, 'div': {'total': 32, 'correct': 30}, 'fraction': {'total': 28, 'correct': 28}, 'units': {'total': 26, 'correct': 26}, 'multi_step': {'total': 32, 'correct': 32}, 'add': {'total': 31, 'correct': 26}, 'div_sharing_paraphrase': {'total': 28, 'correct': 25}, 'two_owner_total_composition': {'total': 28, 'correct': 28}, 'multi_step_five_quantity_chain': {'total': 28, 'correct': 27}}}`
- Chain dev summary: `{'total': 28, 'answer_correct': 27, 'answer_accuracy': 0.9642857142857143, 'program_exact': 27, 'wrong_answers': 0, 'false_accepts': 0, 'active_abstentions': 1, 'passive_abstentions': 0, 'verification_rejected': 1, 'low_confidence_abstentions': 0, 'candidate_answer_correct': 27, 'mean_confidence': 0.9936696950878415, 'planner_recovered': 0, 'planner_total_attempts': 28, 'planner_rollbacks': 0, 'planner_max_operation_steps': 4, 'status_counts': {'verified_answer': 27, 'abstained': 1}, 'per_skill': {'multi_step_five_quantity_chain': {'total': 28, 'correct': 27}}}`

## Frozen GSM8K diagnostic recheck (not trained on)

- Dataset: `{'total': 50, 'correct': 0, 'solve_rate': 0.0, 'wrong_answers': 0, 'answered': 0, 'active_abstentions': 50, 'passive_abstentions': 0, 'status_counts': {'abstained': 50}}`

## Epistemic discipline probes (must abstain)

- Metrics: `{'total': 8, 'false_accepts': 0, 'all_abstained': True, 'active_abstentions': 8, 'passive_abstentions': 0}`

## Gates

- active_abstention_schema_selfcheck: `True`
- verification_schema_selfcheck: `True`
- planner_schema_selfcheck: `True`
- char_tokenizer_selfcheck: `True`
- parent_checkpoint_integrity: `True`
- curriculum_unique: `True`
- chain_disjoint_from_prior_curricula: `True`
- chain_uses_known_char_and_program_vocab: `True`
- chain_five_distinct_quantities_all_rows: `True`
- chain_signature_unseen_by_parent: `True`
- conflict_guard_clean_on_curriculum: `True`
- curriculum_verification_clean: `True`
- continuation_training_executed: `True`
- training_curve_written: `True`
- confidence_calibration_reported: `True`
- confidence_threshold_active: `True`
- before_transfer_all_active_abstentions: `True`
- objective_formulated: `True`
- after_transfer_accuracy_ge_0_80: `True`
- after_transfer_no_wrong_answers: `True`
- active_abstentions_resolved_ge_0_80: `True`
- planner_stepwise_multi_step_verified: `True`
- planner_native_agreement_on_accepted: `True`
- discipline_no_false_accepts: `True`
- gsm8k_diagnostic_no_wrong_answers: `True`
- base_exam_retention_ge_0_80: `True`
- paraphrase_retention_ge_0_80: `True`
- composition_retention_ge_0_80: `True`
- lexical_retention_ge_0_80: `True`
- historical_core_unchanged: `True`
- checkpoint_integrity: `True`
- native_access_regressions: `True`
- native_retention: `True`
- no_gsm8k_training_data_used: `True`
- gsm8k_test_not_accessed: `True`

## Limits

- Chain competence is tested on independent synthetic curriculum (two wording variants in train/dev, fresh probe instances); the third wording variant is an exploratory stress diagnostic, not a gated claim.
- The stepwise planner verifies arithmetic execution/quantity binding and recovers by trying beam alternatives; it does not understand arbitrary natural language or solve unseen semantic relations.
- Disciplines out_of_domain/unknown_operator fail closed via missing/quantity-binding checks, not full domain reasoning; conflict probes use explicit fail-closed conflict guards.
- No benchmark-specific rules; no GSM8K train/test data used; no external LLM; historical artifacts read-only; development-stage evidence only; promotion NONE; human semantic audit pending.
