# NEXUS-149E — ACADEMY_KNOWN_VOCAB_VERIFICATION_DIAGNOSTIC

Production promotion — none.
Known-vocabulary semantic verification + bounded epistemic Academy loop on an independent two-owner composition curriculum; frozen 149D parent; frozen GSM8K diagnostic rechecked; official test untouched; no benchmark fitting.

capability_result — `PASS`
provenance_status — `VERIFIED`
promotion — `NONE`.

## Parent, known vocabulary, and objective

- Parent: `F:\Project Wall-E\components\TRIL-Nexus\NEXUS-149D\runs\academy-loop-v1\models\math149d.pt` sha256 `c0e852ca84a0f748a20afce3f5f8fa32a6937bc02e873f44f5eedbd9d4cc5614` (unchanged `True`)
- Composition uses known parent vocabulary: `True`; unseen structure by parent: `True`
- Parent covered signatures: `['add(num,num)', 'div(num,num)', 'mul(num,num)', 'sub(mul(num,num),num)', 'sub(num,frac_of(num,num,num))', 'sub(num,num)']`
- Composition signatures: `['add(mul(num,num),mul(num,num))']`
- Active objective targets: `['compositional_planning', 'program_structure', 'semantic_binding']` (24/24 probe cases)
- Evidence need: `['explicit_quantity_binding', 'independent_examples_for_unseen_program_structure', 'valid_program_examples_for_question_family']`

## Composition transfer probe before / after Academy

- Before: `{'total': 24, 'answer_correct': 0, 'answer_accuracy': 0.0, 'program_exact': 0, 'wrong_answers': 0, 'false_accepts': 0, 'active_abstentions': 24, 'passive_abstentions': 0, 'verification_rejected': 20, 'candidate_answer_correct': 0, 'status_counts': {'abstained': 20, 'parse_failure': 4}, 'per_skill': {'two_owner_total_composition': {'total': 24, 'correct': 0}}}`
- After: `{'total': 24, 'answer_correct': 24, 'answer_accuracy': 1.0, 'program_exact': 24, 'wrong_answers': 0, 'false_accepts': 0, 'active_abstentions': 0, 'passive_abstentions': 0, 'verification_rejected': 0, 'candidate_answer_correct': 24, 'status_counts': {'verified_answer': 24}, 'per_skill': {'two_owner_total_composition': {'total': 24, 'correct': 24}}}`
- Active abstentions resolved to correct answers: `24` / `24` (rate `1.0`)

## Retention (base 149B exam and 149D paraphrase)

- Base before: `{'total': 70, 'answer_correct': 70, 'answer_accuracy': 1.0, 'program_exact': 70, 'wrong_answers': 0, 'false_accepts': 0, 'active_abstentions': 0, 'passive_abstentions': 0, 'verification_rejected': 0, 'candidate_answer_correct': 70, 'status_counts': {'verified_answer': 70}, 'per_skill': {'sub': {'total': 10, 'correct': 10}, 'mul': {'total': 10, 'correct': 10}, 'div': {'total': 10, 'correct': 10}, 'fraction': {'total': 10, 'correct': 10}, 'units': {'total': 10, 'correct': 10}, 'multi_step': {'total': 10, 'correct': 10}, 'add': {'total': 10, 'correct': 10}}}`
- Base after: `{'total': 70, 'answer_correct': 70, 'answer_accuracy': 1.0, 'program_exact': 70, 'wrong_answers': 0, 'false_accepts': 0, 'active_abstentions': 0, 'passive_abstentions': 0, 'verification_rejected': 0, 'candidate_answer_correct': 70, 'status_counts': {'verified_answer': 70}, 'per_skill': {'sub': {'total': 10, 'correct': 10}, 'mul': {'total': 10, 'correct': 10}, 'div': {'total': 10, 'correct': 10}, 'fraction': {'total': 10, 'correct': 10}, 'units': {'total': 10, 'correct': 10}, 'multi_step': {'total': 10, 'correct': 10}, 'add': {'total': 10, 'correct': 10}}}`
- Paraphrase before: `{'total': 24, 'answer_correct': 24, 'answer_accuracy': 1.0, 'program_exact': 24, 'wrong_answers': 0, 'false_accepts': 0, 'active_abstentions': 0, 'passive_abstentions': 0, 'verification_rejected': 0, 'candidate_answer_correct': 24, 'status_counts': {'verified_answer': 24}, 'per_skill': {'div_sharing_paraphrase': {'total': 24, 'correct': 24}}}`
- Paraphrase after: `{'total': 24, 'answer_correct': 24, 'answer_accuracy': 1.0, 'program_exact': 24, 'wrong_answers': 0, 'false_accepts': 0, 'active_abstentions': 0, 'passive_abstentions': 0, 'verification_rejected': 0, 'candidate_answer_correct': 24, 'status_counts': {'verified_answer': 24}, 'per_skill': {'div_sharing_paraphrase': {'total': 24, 'correct': 24}}}`

## Academy training

- Parameters: `808935`; added vocab: `[]`
- Early stop: `{'metric': 'dev_exact', 'target_score': 1.0, 'patience': 2, 'min_steps': 50, 'configured_steps': 450, 'observed_evaluations': 9, 'best_step': 150, 'best_score': 0.9897959183673469, 'best_loss': 0.010204081632653073, 'stopped_early': False, 'stop_step': None, 'stop_reason': None, 'steps_saved': 0}`
- Checkpoint: `F:\Project Wall-E\components\TRIL-Nexus\NEXUS-149E\runs\known-vocab-v1\models\math149e.pt` sha256 `eef143f636c71a95755641813da69d778b780ab8c4ed88948531f861e6cf6214`
- Training evolution: `training-curve.csv`, `training-curve.svg` (9 evaluations)

## Frozen GSM8K diagnostic recheck (not trained on)

- Dataset: `{'total': 50, 'correct': 0, 'solve_rate': 0.0, 'wrong_answers': 0, 'answered': 0, 'active_abstentions': 50, 'passive_abstentions': 0, 'status_counts': {'abstained': 50}}`

## Epistemic discipline probes (must abstain)

- Metrics: `{'total': 7, 'false_accepts': 0, 'all_abstained': True, 'active_abstentions': 7, 'passive_abstentions': 0}`

## Gates

- active_abstention_schema_selfcheck: `True`
- verification_schema_selfcheck: `True`
- parent_checkpoint_integrity: `True`
- curriculum_unique: `True`
- composition_disjoint_from_base_and_paraphrase: `True`
- composition_uses_known_parent_vocabulary: `True`
- composition_structure_unseen_by_parent: `True`
- conflict_guard_clean_on_curriculum: `True`
- academy_training_executed: `True`
- training_curve_written: `True`
- before_transfer_all_active_abstentions: `True`
- objective_formulated: `True`
- after_transfer_accuracy_ge_0_80: `True`
- after_transfer_no_wrong_answers: `True`
- active_abstentions_resolved_ge_0_80: `True`
- discipline_no_false_accepts: `True`
- gsm8k_diagnostic_no_wrong_answers: `True`
- base_exam_retention_ge_0_80: `True`
- paraphrase_retention_ge_0_80: `True`
- historical_core_unchanged: `True`
- checkpoint_integrity: `True`
- native_access_regressions: `True`
- native_retention: `True`
- no_gsm8k_training_data_used: `True`
- gsm8k_test_not_accessed: `True`

## Limits

- Before-Academy abstention came from runtime verification on known vocabulary (unseen program structure and/or quantity binding), not from a lexical OOV gate; verifier is fail-closed and may reject a latent correct candidate.
- The verifier is transparent and bounded: it cannot detect every semantic error that has a covered program shape and matching quantities; explicit conflict probe uses a transparent conflict guard, not full natural-language contradiction reasoning.
- Composition competence is tested on independent synthetic curriculum; development-stage evidence only, not GSM8K mastery or promotion.
- No benchmark-specific rules; no GSM8K train/test data used; no external LLM; historical artifacts read-only; promotion NONE; human semantic audit pending.
