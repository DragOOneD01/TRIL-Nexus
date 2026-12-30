# NEXUS-151 — PARTIAL_OR_FAILED

Production promotion — none.
Slot-program character model trained from scratch on broad independent natural-language math curriculum; transparent quantity binding + verification + stepwise planner; frozen GSM8K diagnostic rechecked; official test untouched; no benchmark fitting.

capability_result — `PARTIAL`
provenance_status — `UNKNOWN`
promotion — `NONE`.

## Lineage and curriculum

- Frozen lineage checkpoints unchanged: `{'149fr1': {'path': 'F:\\Project Wall-E\\components\\TRIL-Nexus\\NEXUS-149FR1\\runs\\lexical-v1\\models\\char149fr1.pt', 'sha256': '922173fda5a6fc2b80066fb50059cc5a9ef524b065d6158a88e984519ee27054', 'expected_sha256': '922173fda5a6fc2b80066fb50059cc5a9ef524b065d6158a88e984519ee27054', 'unchanged': True}, '150': {'path': 'F:\\Project Wall-E\\components\\TRIL-Nexus\\NEXUS-150\\runs\\planning-v1\\models\\char150.pt', 'sha256': 'b474cca2c9b4c56de2876564d89508a39a2bbb246e7a25c1c425219ab8c9c820', 'expected_sha256': 'b474cca2c9b4c56de2876564d89508a39a2bbb246e7a25c1c425219ab8c9c820', 'unchanged': True}}`
- Counts: `{'base': {'train': 1400, 'dev': 140, 'exam': 70}, 'paraphrase': {'academy_train': 120, 'academy_dev': 28, 'transfer_probe': 24}, 'composition': {'academy_train': 120, 'academy_dev': 28, 'transfer_probe': 24}, 'lexical': {'train': 700, 'dev': 70, 'transfer_probe': 28}, 'chain': {'train': 160, 'dev': 28, 'transfer_probe': 24, 'stress_probe': 12}, 'nlsynth': {'train': 1200, 'dev': 140, 'transfer_probe': 120}}`
- Slot summary: `{'train_total': 3700, 'train_old': 2500, 'train_nlsynth': 1200, 'dev_total': 434, 'dev_old': 294, 'dev_nlsynth': 140, 'max_slots_used': 5, 'covered_signatures': ['add(mul(q,q),mul(q,q))', 'add(mul(q,q),q)', 'add(q,add(q,q))', 'add(q,q)', 'div(q,q)', 'mul(div(q,q),q)', 'mul(q,q)', 'sub(add(mul(q,q),q),q)', 'sub(mul(add(q,q),q),add(q,q))', 'sub(mul(q,q),q)', 'sub(q,frac_of(q,q,q))', 'sub(q,q)']}`

## Independent slot-program transfer and calibration

- NLSynth transfer: `{'total': 120, 'answer_correct': 110, 'answer_accuracy': 0.9166666666666666, 'program_exact': 110, 'wrong_answers': 7, 'false_accepts': 7, 'active_abstentions': 3, 'passive_abstentions': 0, 'verification_rejected': 0, 'low_confidence_abstentions': 2, 'candidate_answer_correct': 110, 'mean_confidence': 0.9838112150629361, 'planner_recovered': 1, 'planner_total_attempts': 130, 'planner_rollbacks': 0, 'planner_max_operation_steps': 3, 'status_counts': {'verified_answer': 117, 'abstained': 3}, 'per_skill': {'sub_difference': {'total': 11, 'correct': 9}, 'mul_groups': {'total': 11, 'correct': 9}, 'div_share': {'total': 11, 'correct': 11}, 'add_mul_groups': {'total': 11, 'correct': 11}, 'mul_then_sub': {'total': 11, 'correct': 9}, 'fraction_remaining': {'total': 11, 'correct': 11}, 'three_step_chain': {'total': 11, 'correct': 11}, 'two_group_total': {'total': 11, 'correct': 11}, 'unit_rate_total': {'total': 11, 'correct': 9}, 'comparison_total': {'total': 11, 'correct': 10}, 'add_total': {'total': 10, 'correct': 9}}}`
- Dev summary: `{'total': 434, 'answer_correct': 424, 'answer_accuracy': 0.9769585253456221, 'program_exact': 424, 'wrong_answers': 7, 'false_accepts': 7, 'active_abstentions': 3, 'passive_abstentions': 0, 'verification_rejected': 2, 'low_confidence_abstentions': 0, 'candidate_answer_correct': 424, 'mean_confidence': 0.9971964927862317, 'planner_recovered': 0, 'planner_total_attempts': 434, 'planner_rollbacks': 0, 'planner_max_operation_steps': 4, 'status_counts': {'verified_answer': 431, 'abstained': 3}, 'per_skill': {'sub': {'total': 32, 'correct': 31}, 'mul': {'total': 29, 'correct': 29}, 'div': {'total': 32, 'correct': 32}, 'fraction': {'total': 28, 'correct': 28}, 'units': {'total': 26, 'correct': 26}, 'multi_step': {'total': 32, 'correct': 32}, 'add': {'total': 31, 'correct': 31}, 'div_sharing_paraphrase': {'total': 28, 'correct': 28}, 'two_owner_total_composition': {'total': 28, 'correct': 28}, 'multi_step_five_quantity_chain': {'total': 28, 'correct': 28}, 'sub_difference': {'total': 13, 'correct': 12}, 'mul_groups': {'total': 13, 'correct': 11}, 'div_share': {'total': 13, 'correct': 13}, 'add_mul_groups': {'total': 13, 'correct': 13}, 'mul_then_sub': {'total': 13, 'correct': 13}, 'fraction_remaining': {'total': 13, 'correct': 13}, 'three_step_chain': {'total': 13, 'correct': 12}, 'two_group_total': {'total': 13, 'correct': 11}, 'unit_rate_total': {'total': 12, 'correct': 11}, 'comparison_total': {'total': 12, 'correct': 12}, 'add_total': {'total': 12, 'correct': 10}}}`
- NLSynth dev summary: `{'total': 140, 'answer_correct': 131, 'answer_accuracy': 0.9357142857142857, 'program_exact': 131, 'wrong_answers': 6, 'false_accepts': 6, 'active_abstentions': 3, 'passive_abstentions': 0, 'verification_rejected': 2, 'low_confidence_abstentions': 0, 'candidate_answer_correct': 131, 'mean_confidence': 0.9930929545845304, 'planner_recovered': 0, 'planner_total_attempts': 140, 'planner_rollbacks': 0, 'planner_max_operation_steps': 3, 'status_counts': {'verified_answer': 137, 'abstained': 3}, 'per_skill': {'sub_difference': {'total': 13, 'correct': 12}, 'mul_groups': {'total': 13, 'correct': 11}, 'div_share': {'total': 13, 'correct': 13}, 'add_mul_groups': {'total': 13, 'correct': 13}, 'mul_then_sub': {'total': 13, 'correct': 13}, 'fraction_remaining': {'total': 13, 'correct': 13}, 'three_step_chain': {'total': 13, 'correct': 12}, 'two_group_total': {'total': 13, 'correct': 11}, 'unit_rate_total': {'total': 12, 'correct': 11}, 'comparison_total': {'total': 12, 'correct': 12}, 'add_total': {'total': 12, 'correct': 10}}}`
- Calibration: `{'threshold': 0.8, 'dev_correct_confidence_5pct': 0.9950984120368958, 'confidence_cap': 0.8, 'dev_total': 434, 'dev_verified_candidates': 431, 'dev_correct_candidates': 424, 'dev_wrong_candidates': 7, 'dev_accepted_correct': 424, 'dev_accepted_wrong': 7, 'dev_correct_coverage': 0.9769585253456221, 'policy': 'threshold = min(0.80, 5th percentile of dev verified-correct candidate confidence); if no dev correct candidate, 0.80; dev selection split only, never exam/GSM8K labels', 'gold_used_for_calibration': True, 'calibration_scope': 'curriculum dev selection only'}`

## GSM8K diagnostic (frozen 148B questions; not trained on)

- Metrics: `{'total': 50, 'correct': 1, 'solve_rate': 0.02, 'wrong_answers': 29, 'answered': 30, 'active_abstentions': 20, 'passive_abstentions': 0, 'status_counts': {'abstained': 20, 'verified_answer': 30}}`
- Preregistered target: correct >= 1 and wrong_answers == 0

## Retention (converted prior independent probes)

- Base 149B: `{'total': 70, 'answer_correct': 70, 'answer_accuracy': 1.0, 'program_exact': 70, 'wrong_answers': 0, 'false_accepts': 0, 'active_abstentions': 0, 'passive_abstentions': 0, 'verification_rejected': 0, 'low_confidence_abstentions': 0, 'candidate_answer_correct': 70, 'mean_confidence': 0.9997984281608037, 'planner_recovered': 0, 'planner_total_attempts': 70, 'planner_rollbacks': 0, 'planner_max_operation_steps': 2, 'status_counts': {'verified_answer': 70}, 'per_skill': {'sub': {'total': 10, 'correct': 10}, 'mul': {'total': 10, 'correct': 10}, 'div': {'total': 10, 'correct': 10}, 'fraction': {'total': 10, 'correct': 10}, 'units': {'total': 10, 'correct': 10}, 'multi_step': {'total': 10, 'correct': 10}, 'add': {'total': 10, 'correct': 10}}}`
- Paraphrase 149D: `{'total': 24, 'answer_correct': 24, 'answer_accuracy': 1.0, 'program_exact': 24, 'wrong_answers': 0, 'false_accepts': 0, 'active_abstentions': 0, 'passive_abstentions': 0, 'verification_rejected': 0, 'low_confidence_abstentions': 0, 'candidate_answer_correct': 24, 'mean_confidence': 0.9999939774473509, 'planner_recovered': 0, 'planner_total_attempts': 24, 'planner_rollbacks': 0, 'planner_max_operation_steps': 1, 'status_counts': {'verified_answer': 24}, 'per_skill': {'div_sharing_paraphrase': {'total': 24, 'correct': 24}}}`
- Composition 149E: `{'total': 24, 'answer_correct': 24, 'answer_accuracy': 1.0, 'program_exact': 24, 'wrong_answers': 0, 'false_accepts': 0, 'active_abstentions': 0, 'passive_abstentions': 0, 'verification_rejected': 0, 'low_confidence_abstentions': 0, 'candidate_answer_correct': 24, 'mean_confidence': 0.9982489471634229, 'planner_recovered': 0, 'planner_total_attempts': 24, 'planner_rollbacks': 0, 'planner_max_operation_steps': 3, 'status_counts': {'verified_answer': 24}, 'per_skill': {'two_owner_total_composition': {'total': 24, 'correct': 24}}}`
- Lexical 149FR1: `{'total': 28, 'answer_correct': 28, 'answer_accuracy': 1.0, 'program_exact': 28, 'wrong_answers': 0, 'false_accepts': 0, 'active_abstentions': 0, 'passive_abstentions': 0, 'verification_rejected': 0, 'low_confidence_abstentions': 0, 'candidate_answer_correct': 28, 'mean_confidence': 0.9959654424871717, 'planner_recovered': 0, 'planner_total_attempts': 28, 'planner_rollbacks': 0, 'planner_max_operation_steps': 2, 'status_counts': {'verified_answer': 28}, 'per_skill': {'sub': {'total': 4, 'correct': 4}, 'mul': {'total': 4, 'correct': 4}, 'div': {'total': 4, 'correct': 4}, 'fraction': {'total': 4, 'correct': 4}, 'units': {'total': 4, 'correct': 4}, 'multi_step': {'total': 4, 'correct': 4}, 'add': {'total': 4, 'correct': 4}}}`
- Chain 150: `{'total': 24, 'answer_correct': 24, 'answer_accuracy': 1.0, 'program_exact': 24, 'wrong_answers': 0, 'false_accepts': 0, 'active_abstentions': 0, 'passive_abstentions': 0, 'verification_rejected': 0, 'low_confidence_abstentions': 0, 'candidate_answer_correct': 24, 'mean_confidence': 0.9999915758768717, 'planner_recovered': 0, 'planner_total_attempts': 24, 'planner_rollbacks': 0, 'planner_max_operation_steps': 4, 'status_counts': {'verified_answer': 24}, 'per_skill': {'multi_step_five_quantity_chain': {'total': 24, 'correct': 24}}}`

## Training

- Parameters: `706453`; char vocab `45`; slot vocab `21`
- Early stop: `{'metric': 'dev_exact', 'target_score': 1.0, 'patience': 2, 'min_steps': 50, 'configured_steps': 1200, 'observed_evaluations': 12, 'best_step': 1200, 'best_score': 0.9769585253456221, 'best_loss': 0.02304147465437789, 'stopped_early': False, 'stop_step': None, 'stop_reason': None, 'steps_saved': 0}`
- Checkpoint: `F:\Project Wall-E\components\TRIL-Nexus\NEXUS-151\runs\slot-v1\models\slot151.pt` sha256 `fee0a108420607f6d0f8fb1e499cb66fd8bdfd15bb2054bb8b2105f43e4d3eeb`
- Training evolution: `training-curve.csv`, `training-curve.svg` (12 evaluations)

## Epistemic discipline probes (must abstain)

- Metrics: `{'total': 8, 'false_accepts': 0, 'all_abstained': True, 'active_abstentions': 8, 'passive_abstentions': 0}`

## Gates

- active_abstention_schema_selfcheck: `True`
- verification_schema_selfcheck: `True`
- quantities_schema_selfcheck: `True`
- slot_runtime_schema_selfcheck: `True`
- char_tokenizer_selfcheck: `True`
- lineage_checkpoints_unchanged: `True`
- curriculum_unique: `True`
- nlsynth_disjoint_from_prior_curricula: `True`
- old_slot_conversion_consistent: `True`
- nlsynth_slot_binding_consistent: `True`
- slot_indices_in_vocabulary: `True`
- conflict_guard_clean_on_curriculum: `True`
- curriculum_verification_clean: `True`
- slot_training_executed: `True`
- training_curve_written: `True`
- confidence_calibration_reported: `False`
- confidence_threshold_active: `True`
- slot_transfer_accuracy_ge_0_80: `True`
- slot_transfer_no_wrong_answers: `False`
- base_exam_retention_ge_0_80: `True`
- paraphrase_retention_ge_0_80: `True`
- composition_retention_ge_0_80: `True`
- lexical_retention_ge_0_80: `True`
- chain_retention_ge_0_80: `True`
- retention_no_wrong_answers: `True`
- discipline_no_false_accepts: `True`
- gsm8k_diagnostic_correct_ge_1: `True`
- gsm8k_diagnostic_no_wrong_answers: `False`
- historical_core_unchanged: `True`
- checkpoint_integrity: `True`
- native_access_regressions: `True`
- native_retention: `True`
- no_gsm8k_training_data_used: `True`
- gsm8k_test_not_accessed: `True`

## Limits

- The slot-program curriculum is independent synthetic natural-language math; transfer to real GSM8K wording is not guaranteed and the frozen diagnostic is reported honestly (correct, wrong, abstentions).
- Quantity extraction is transparent (digits, decimals, number words zero..twenty); unsupported language constructs (e.g. percentages, multi-word number compounds, complex pronouns) remain outside this bounded increment.
- Slot verification checks structure coverage, slot range, distinct-slot minimum and fraction invariants; stepwise execution cross-checks native arithmetic. It does not fully verify arbitrary semantic relations.
- Discipline out_of_domain/unknown_operator fail closed via missing-quantity/distinct-slot checks, not full domain reasoning; conflict probes use explicit fail-closed conflict guards.
- No benchmark-specific rules; no GSM8K train/test data used; no external LLM; historical artifacts read-only; development-stage evidence only; promotion NONE; human semantic audit pending.
