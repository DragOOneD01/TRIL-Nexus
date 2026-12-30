# NEXUS-149FR1 — ACADEMY_LEXICAL_GENERALIZATION_DIAGNOSTIC

Production promotion — none.
Character-level lexical generalization + transparent semantic verification + calibrated confidence on independent curriculum; frozen 149E parent; frozen GSM8K diagnostic rechecked; official test untouched; no benchmark fitting.

capability_result — `PASS`
provenance_status — `VERIFIED`
promotion — `NONE`.

## Parent, lexical probe, and objective

- Parent: `F:\Project Wall-E\components\TRIL-Nexus\NEXUS-149E\runs\known-vocab-v1\models\math149e.pt` sha256 `eef143f636c71a95755641813da69d778b780ab8c4ed88948531f861e6cf6214` (unchanged `True`)
- Lexical probe OOV for parent: `28` / `28` (all `True`); program signatures covered by parent: `True`
- Active objective targets: `['lexical_grounding']` (28/28 probe cases)
- Evidence need: `['independent_examples_for_unseen_terms']`

## Lexical transfer probe before / after

- Before (word-level parent): `{'total': 28, 'answer_correct': 0, 'answer_accuracy': 0.0, 'program_exact': 0, 'wrong_answers': 0, 'false_accepts': 0, 'active_abstentions': 28, 'passive_abstentions': 0, 'verification_rejected': 0, 'low_confidence_abstentions': 0, 'candidate_answer_correct': 0, 'mean_confidence': None, 'status_counts': {'abstained': 28}, 'per_skill': {'sub': {'total': 4, 'correct': 0}, 'mul': {'total': 4, 'correct': 0}, 'div': {'total': 4, 'correct': 0}, 'fraction': {'total': 4, 'correct': 0}, 'units': {'total': 4, 'correct': 0}, 'multi_step': {'total': 4, 'correct': 0}, 'add': {'total': 4, 'correct': 0}}}`
- After (char-level model): `{'total': 28, 'answer_correct': 25, 'answer_accuracy': 0.8928571428571429, 'program_exact': 25, 'wrong_answers': 0, 'false_accepts': 0, 'active_abstentions': 3, 'passive_abstentions': 0, 'verification_rejected': 3, 'low_confidence_abstentions': 0, 'candidate_answer_correct': 25, 'mean_confidence': 0.9796583248036248, 'status_counts': {'abstained': 3, 'verified_answer': 25}, 'per_skill': {'sub': {'total': 4, 'correct': 3}, 'mul': {'total': 4, 'correct': 4}, 'div': {'total': 4, 'correct': 3}, 'fraction': {'total': 4, 'correct': 4}, 'units': {'total': 4, 'correct': 4}, 'multi_step': {'total': 4, 'correct': 4}, 'add': {'total': 4, 'correct': 3}}}`
- Active abstentions resolved to correct answers: `25` / `28` (rate `0.8928571428571429`)

## Retention (base 149B, paraphrase 149D, composition 149E)

- Base before: `{'total': 70, 'answer_correct': 70, 'answer_accuracy': 1.0, 'program_exact': 70, 'wrong_answers': 0, 'false_accepts': 0, 'active_abstentions': 0, 'passive_abstentions': 0, 'verification_rejected': 0, 'low_confidence_abstentions': 0, 'candidate_answer_correct': 70, 'mean_confidence': None, 'status_counts': {'verified_answer': 70}, 'per_skill': {'sub': {'total': 10, 'correct': 10}, 'mul': {'total': 10, 'correct': 10}, 'div': {'total': 10, 'correct': 10}, 'fraction': {'total': 10, 'correct': 10}, 'units': {'total': 10, 'correct': 10}, 'multi_step': {'total': 10, 'correct': 10}, 'add': {'total': 10, 'correct': 10}}}`
- Base after: `{'total': 70, 'answer_correct': 64, 'answer_accuracy': 0.9142857142857143, 'program_exact': 64, 'wrong_answers': 0, 'false_accepts': 0, 'active_abstentions': 6, 'passive_abstentions': 0, 'verification_rejected': 6, 'low_confidence_abstentions': 0, 'candidate_answer_correct': 64, 'mean_confidence': 0.9898126746926988, 'status_counts': {'verified_answer': 64, 'abstained': 6}, 'per_skill': {'sub': {'total': 10, 'correct': 8}, 'mul': {'total': 10, 'correct': 10}, 'div': {'total': 10, 'correct': 10}, 'fraction': {'total': 10, 'correct': 10}, 'units': {'total': 10, 'correct': 9}, 'multi_step': {'total': 10, 'correct': 10}, 'add': {'total': 10, 'correct': 7}}}`
- Paraphrase before: `{'total': 24, 'answer_correct': 24, 'answer_accuracy': 1.0, 'program_exact': 24, 'wrong_answers': 0, 'false_accepts': 0, 'active_abstentions': 0, 'passive_abstentions': 0, 'verification_rejected': 0, 'low_confidence_abstentions': 0, 'candidate_answer_correct': 24, 'mean_confidence': None, 'status_counts': {'verified_answer': 24}, 'per_skill': {'div_sharing_paraphrase': {'total': 24, 'correct': 24}}}`
- Paraphrase after: `{'total': 24, 'answer_correct': 23, 'answer_accuracy': 0.9583333333333334, 'program_exact': 23, 'wrong_answers': 0, 'false_accepts': 0, 'active_abstentions': 1, 'passive_abstentions': 0, 'verification_rejected': 1, 'low_confidence_abstentions': 0, 'candidate_answer_correct': 23, 'mean_confidence': 0.9902623618642489, 'status_counts': {'verified_answer': 23, 'abstained': 1}, 'per_skill': {'div_sharing_paraphrase': {'total': 24, 'correct': 23}}}`
- Composition before: `{'total': 24, 'answer_correct': 24, 'answer_accuracy': 1.0, 'program_exact': 24, 'wrong_answers': 0, 'false_accepts': 0, 'active_abstentions': 0, 'passive_abstentions': 0, 'verification_rejected': 0, 'low_confidence_abstentions': 0, 'candidate_answer_correct': 24, 'mean_confidence': None, 'status_counts': {'verified_answer': 24}, 'per_skill': {'two_owner_total_composition': {'total': 24, 'correct': 24}}}`
- Composition after: `{'total': 24, 'answer_correct': 24, 'answer_accuracy': 1.0, 'program_exact': 24, 'wrong_answers': 0, 'false_accepts': 0, 'active_abstentions': 0, 'passive_abstentions': 0, 'verification_rejected': 0, 'low_confidence_abstentions': 0, 'candidate_answer_correct': 24, 'mean_confidence': 0.9998863190412521, 'status_counts': {'verified_answer': 24}, 'per_skill': {'two_owner_total_composition': {'total': 24, 'correct': 24}}}`

## Character-level Academy training

- Parameters: `780726`; char vocab size `45`; program vocab size `310`
- Early stop: `{'metric': 'dev_exact', 'target_score': 1.0, 'patience': 2, 'min_steps': 50, 'configured_steps': 1500, 'observed_evaluations': 15, 'best_step': 1400, 'best_score': 0.9135338345864662, 'best_loss': 0.0864661654135338, 'stopped_early': False, 'stop_step': None, 'stop_reason': None, 'steps_saved': 0}`
- Checkpoint: `F:\Project Wall-E\components\TRIL-Nexus\NEXUS-149FR1\runs\lexical-v1\models\char149fr1.pt` sha256 `922173fda5a6fc2b80066fb50059cc5a9ef524b065d6158a88e984519ee27054`
- Training evolution: `training-curve.csv`, `training-curve.svg` (15 evaluations)

## Confidence calibration (curriculum dev only)

- Calibration: `{'threshold': 0.8, 'dev_correct_confidence_5pct': 0.9399794936180115, 'confidence_cap': 0.8, 'dev_total': 266, 'dev_verified_candidates': 243, 'dev_correct_candidates': 243, 'dev_wrong_candidates': 0, 'dev_accepted_correct': 241, 'dev_accepted_wrong': 0, 'dev_correct_coverage': 0.9060150375939849, 'policy': 'threshold = min(0.80, 5th percentile of dev verified-correct candidate confidence); if no dev correct candidate, 0.80; dev selection split only, never exam/GSM8K labels', 'gold_used_for_calibration': True, 'calibration_scope': 'curriculum dev selection only'}`
- Dev summary: `{'total': 266, 'answer_correct': 243, 'answer_accuracy': 0.9135338345864662, 'program_exact': 243, 'wrong_answers': 0, 'false_accepts': 0, 'active_abstentions': 23, 'passive_abstentions': 0, 'verification_rejected': 23, 'low_confidence_abstentions': 0, 'candidate_answer_correct': 243, 'mean_confidence': 0.9848393107715406, 'status_counts': {'verified_answer': 243, 'abstained': 23}, 'per_skill': {'sub': {'total': 32, 'correct': 26}, 'mul': {'total': 29, 'correct': 29}, 'div': {'total': 32, 'correct': 28}, 'fraction': {'total': 28, 'correct': 28}, 'units': {'total': 26, 'correct': 26}, 'multi_step': {'total': 32, 'correct': 32}, 'add': {'total': 31, 'correct': 22}, 'div_sharing_paraphrase': {'total': 28, 'correct': 25}, 'two_owner_total_composition': {'total': 28, 'correct': 27}}}`
- Lexical dev summary: `{'total': 70, 'answer_correct': 59, 'answer_accuracy': 0.8428571428571429, 'program_exact': 59, 'wrong_answers': 0, 'false_accepts': 0, 'active_abstentions': 11, 'passive_abstentions': 0, 'verification_rejected': 11, 'low_confidence_abstentions': 0, 'candidate_answer_correct': 59, 'mean_confidence': 0.9740787863731384, 'status_counts': {'abstained': 11, 'verified_answer': 59}, 'per_skill': {'sub': {'total': 11, 'correct': 9}, 'mul': {'total': 9, 'correct': 9}, 'div': {'total': 10, 'correct': 8}, 'fraction': {'total': 10, 'correct': 10}, 'units': {'total': 10, 'correct': 10}, 'multi_step': {'total': 10, 'correct': 10}, 'add': {'total': 10, 'correct': 3}}}`

## Frozen GSM8K diagnostic recheck (not trained on)

- Dataset: `{'total': 50, 'correct': 0, 'solve_rate': 0.0, 'wrong_answers': 0, 'answered': 0, 'active_abstentions': 50, 'passive_abstentions': 0, 'status_counts': {'abstained': 48, 'parse_failure': 2}}`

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
- confidence_threshold_active: `True`
- before_transfer_all_active_abstentions: `True`
- objective_formulated: `True`
- after_transfer_accuracy_ge_0_80: `True`
- after_transfer_no_wrong_answers: `True`
- active_abstentions_resolved_ge_0_80: `True`
- discipline_no_false_accepts: `True`
- gsm8k_diagnostic_no_wrong_answers: `True`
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

- R1 expands independent lexical train/dev (700/70) and uses an active calibrated confidence threshold (5th percentile of dev verified-correct confidence capped at 0.80); it does not change the architecture or touch GSM8K training/test data.
- The char-level model removes the fixed word-vocabulary barrier and is tested on fresh lexical instances (new owner/item names, number words, distractor sentences) under learned independent templates; genuinely unseen sentence patterns and multi-step planning remain future work (NEXUS-150 direction).
- Semantic verification is transparent and bounded; calibrated confidence uses only curriculum dev selection labels and may reject verified correct candidates or miss confident errors.
- Out-of-domain/unknown-operator discipline probes fail closed via missing/quantity-binding checks, not full domain reasoning; conflict probes use explicit fail-closed conflict guards.
- No benchmark-specific rules; no GSM8K train/test data used; no external LLM; historical artifacts read-only; development-stage evidence only; promotion NONE; human semantic audit pending.
