# NEXUS-149F — PARTIAL_OR_FAILED

Production promotion — none.
Character-level lexical generalization + transparent semantic verification + calibrated confidence on independent curriculum; frozen 149E parent; frozen GSM8K diagnostic rechecked; official test untouched; no benchmark fitting.

capability_result — `PARTIAL`
provenance_status — `UNKNOWN`
promotion — `NONE`.

## Parent, lexical probe, and objective

- Parent: `F:\Project Wall-E\components\TRIL-Nexus\NEXUS-149E\runs\known-vocab-v1\models\math149e.pt` sha256 `eef143f636c71a95755641813da69d778b780ab8c4ed88948531f861e6cf6214` (unchanged `True`)
- Lexical probe OOV for parent: `28` / `28` (all `True`); program signatures covered by parent: `True`
- Active objective targets: `['lexical_grounding']` (28/28 probe cases)
- Evidence need: `['independent_examples_for_unseen_terms']`

## Lexical transfer probe before / after

- Before (word-level parent): `{'total': 28, 'answer_correct': 0, 'answer_accuracy': 0.0, 'program_exact': 0, 'wrong_answers': 0, 'false_accepts': 0, 'active_abstentions': 28, 'passive_abstentions': 0, 'verification_rejected': 0, 'low_confidence_abstentions': 0, 'candidate_answer_correct': 0, 'mean_confidence': None, 'status_counts': {'abstained': 28}, 'per_skill': {'sub': {'total': 5, 'correct': 0}, 'mul': {'total': 3, 'correct': 0}, 'div': {'total': 4, 'correct': 0}, 'fraction': {'total': 4, 'correct': 0}, 'units': {'total': 4, 'correct': 0}, 'multi_step': {'total': 4, 'correct': 0}, 'add': {'total': 4, 'correct': 0}}}`
- After (char-level model): `{'total': 28, 'answer_correct': 17, 'answer_accuracy': 0.6071428571428571, 'program_exact': 17, 'wrong_answers': 0, 'false_accepts': 0, 'active_abstentions': 11, 'passive_abstentions': 0, 'verification_rejected': 11, 'low_confidence_abstentions': 0, 'candidate_answer_correct': 17, 'mean_confidence': 0.9347060663359505, 'status_counts': {'abstained': 11, 'verified_answer': 17}, 'per_skill': {'sub': {'total': 5, 'correct': 0}, 'mul': {'total': 3, 'correct': 0}, 'div': {'total': 4, 'correct': 4}, 'fraction': {'total': 4, 'correct': 4}, 'units': {'total': 4, 'correct': 4}, 'multi_step': {'total': 4, 'correct': 4}, 'add': {'total': 4, 'correct': 1}}}`
- Active abstentions resolved to correct answers: `17` / `28` (rate `0.6071428571428571`)

## Retention (base 149B, paraphrase 149D, composition 149E)

- Base before: `{'total': 70, 'answer_correct': 70, 'answer_accuracy': 1.0, 'program_exact': 70, 'wrong_answers': 0, 'false_accepts': 0, 'active_abstentions': 0, 'passive_abstentions': 0, 'verification_rejected': 0, 'low_confidence_abstentions': 0, 'candidate_answer_correct': 70, 'mean_confidence': None, 'status_counts': {'verified_answer': 70}, 'per_skill': {'sub': {'total': 10, 'correct': 10}, 'mul': {'total': 10, 'correct': 10}, 'div': {'total': 10, 'correct': 10}, 'fraction': {'total': 10, 'correct': 10}, 'units': {'total': 10, 'correct': 10}, 'multi_step': {'total': 10, 'correct': 10}, 'add': {'total': 10, 'correct': 10}}}`
- Base after: `{'total': 70, 'answer_correct': 67, 'answer_accuracy': 0.9571428571428572, 'program_exact': 67, 'wrong_answers': 0, 'false_accepts': 0, 'active_abstentions': 3, 'passive_abstentions': 0, 'verification_rejected': 3, 'low_confidence_abstentions': 0, 'candidate_answer_correct': 67, 'mean_confidence': 0.9850679235798973, 'status_counts': {'verified_answer': 67, 'abstained': 3}, 'per_skill': {'sub': {'total': 10, 'correct': 9}, 'mul': {'total': 10, 'correct': 10}, 'div': {'total': 10, 'correct': 10}, 'fraction': {'total': 10, 'correct': 10}, 'units': {'total': 10, 'correct': 10}, 'multi_step': {'total': 10, 'correct': 10}, 'add': {'total': 10, 'correct': 8}}}`
- Paraphrase before: `{'total': 24, 'answer_correct': 24, 'answer_accuracy': 1.0, 'program_exact': 24, 'wrong_answers': 0, 'false_accepts': 0, 'active_abstentions': 0, 'passive_abstentions': 0, 'verification_rejected': 0, 'low_confidence_abstentions': 0, 'candidate_answer_correct': 24, 'mean_confidence': None, 'status_counts': {'verified_answer': 24}, 'per_skill': {'div_sharing_paraphrase': {'total': 24, 'correct': 24}}}`
- Paraphrase after: `{'total': 24, 'answer_correct': 21, 'answer_accuracy': 0.875, 'program_exact': 21, 'wrong_answers': 0, 'false_accepts': 0, 'active_abstentions': 3, 'passive_abstentions': 0, 'verification_rejected': 3, 'low_confidence_abstentions': 0, 'candidate_answer_correct': 21, 'mean_confidence': 0.9767275700966517, 'status_counts': {'verified_answer': 21, 'abstained': 3}, 'per_skill': {'div_sharing_paraphrase': {'total': 24, 'correct': 21}}}`
- Composition before: `{'total': 24, 'answer_correct': 24, 'answer_accuracy': 1.0, 'program_exact': 24, 'wrong_answers': 0, 'false_accepts': 0, 'active_abstentions': 0, 'passive_abstentions': 0, 'verification_rejected': 0, 'low_confidence_abstentions': 0, 'candidate_answer_correct': 24, 'mean_confidence': None, 'status_counts': {'verified_answer': 24}, 'per_skill': {'two_owner_total_composition': {'total': 24, 'correct': 24}}}`
- Composition after: `{'total': 24, 'answer_correct': 24, 'answer_accuracy': 1.0, 'program_exact': 24, 'wrong_answers': 0, 'false_accepts': 0, 'active_abstentions': 0, 'passive_abstentions': 0, 'verification_rejected': 0, 'low_confidence_abstentions': 0, 'candidate_answer_correct': 24, 'mean_confidence': 0.9998222639163336, 'status_counts': {'verified_answer': 24}, 'per_skill': {'two_owner_total_composition': {'total': 24, 'correct': 24}}}`

## Character-level Academy training

- Parameters: `780726`; char vocab size `45`; program vocab size `310`
- Early stop: `{'metric': 'dev_exact', 'target_score': 1.0, 'patience': 2, 'min_steps': 50, 'configured_steps': 800, 'observed_evaluations': 16, 'best_step': 700, 'best_score': 0.8653061224489796, 'best_loss': 0.13469387755102036, 'stopped_early': False, 'stop_step': None, 'stop_reason': None, 'steps_saved': 0}`
- Checkpoint: `F:\Project Wall-E\components\TRIL-Nexus\NEXUS-149F\runs\lexical-v1\models\char149f.pt` sha256 `19da1207dae5bd915dc770f7f598c5c113325f01d5ba598c13469f83fae78f96`
- Training evolution: `training-curve.csv`, `training-curve.svg` (16 evaluations)

## Confidence calibration (curriculum dev only)

- Calibration: `{'threshold': 0.0, 'dev_total': 245, 'dev_verified_candidates': 212, 'dev_correct_candidates': 212, 'dev_wrong_candidates': 0, 'dev_accepted_correct': 212, 'dev_accepted_wrong': 0, 'dev_correct_coverage': 0.8653061224489796, 'policy': 'threshold = max(confidence of dev verified-incorrect candidate) + 1e-6, else 0.0; dev selection split only, never exam/GSM8K labels', 'gold_used_for_calibration': True, 'calibration_scope': 'curriculum dev selection only'}`
- Dev summary: `{'total': 245, 'answer_correct': 212, 'answer_accuracy': 0.8653061224489796, 'program_exact': 212, 'wrong_answers': 0, 'false_accepts': 0, 'active_abstentions': 33, 'passive_abstentions': 0, 'verification_rejected': 33, 'low_confidence_abstentions': 0, 'candidate_answer_correct': 212, 'mean_confidence': 0.9720343721156217, 'status_counts': {'verified_answer': 212, 'abstained': 33}, 'per_skill': {'sub': {'total': 28, 'correct': 19}, 'mul': {'total': 27, 'correct': 21}, 'div': {'total': 29, 'correct': 25}, 'fraction': {'total': 25, 'correct': 24}, 'units': {'total': 23, 'correct': 23}, 'multi_step': {'total': 29, 'correct': 29}, 'add': {'total': 28, 'correct': 17}, 'div_sharing_paraphrase': {'total': 28, 'correct': 26}, 'two_owner_total_composition': {'total': 28, 'correct': 28}}}`

## Frozen GSM8K diagnostic recheck (not trained on)

- Dataset: `{'total': 50, 'correct': 0, 'solve_rate': 0.0, 'wrong_answers': 1, 'answered': 1, 'active_abstentions': 49, 'passive_abstentions': 0, 'status_counts': {'abstained': 48, 'parse_failure': 1, 'verified_answer': 1}}`

## Epistemic discipline probes (must abstain)

- Metrics: `{'total': 8, 'false_accepts': 0, 'all_abstained': True, 'active_abstentions': 8, 'passive_abstentions': 0}`

## Gates

- active_abstention_schema_selfcheck: `True`
- verification_schema_selfcheck: `True`
- char_tokenizer_selfcheck: `True`
- parent_checkpoint_integrity: `True`
- curriculum_unique: `True`
- lexical_disjoint_from_prior_curricula: `True`
- lexical_probe_oov_for_parent: `True`
- lexical_program_signatures_covered_by_parent: `True`
- conflict_guard_clean_on_curriculum: `True`
- curriculum_verification_clean: `True`
- char_training_executed: `True`
- training_curve_written: `True`
- confidence_calibration_reported: `True`
- before_transfer_all_active_abstentions: `True`
- objective_formulated: `True`
- after_transfer_accuracy_ge_0_80: `False`
- after_transfer_no_wrong_answers: `True`
- active_abstentions_resolved_ge_0_80: `False`
- discipline_no_false_accepts: `True`
- gsm8k_diagnostic_no_wrong_answers: `False`
- base_exam_retention_ge_0_80: `True`
- paraphrase_retention_ge_0_80: `True`
- composition_retention_ge_0_80: `True`
- historical_core_unchanged: `True`
- checkpoint_integrity: `True`
- native_access_regressions: `True`
- native_retention: `True`
- no_gsm8k_training_data_used: `True`
- gsm8k_test_not_accessed: `True`

## Limits

- The char-level model removes the fixed word-vocabulary barrier and is tested on fresh lexical instances (new owner/item names, number words, distractor sentences) under learned independent templates; genuinely unseen sentence patterns and multi-step planning remain future work (NEXUS-150 direction).
- Semantic verification is transparent and bounded; calibrated confidence uses only curriculum dev selection labels and may reject verified correct candidates or miss confident errors.
- Out-of-domain/unknown-operator discipline probes fail closed via missing/quantity-binding checks, not full domain reasoning; conflict probes use explicit fail-closed conflict guards.
- No benchmark-specific rules; no GSM8K train/test data used; no external LLM; historical artifacts read-only; development-stage evidence only; promotion NONE; human semantic audit pending.
