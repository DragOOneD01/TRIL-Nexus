# NEXUS-149D — ACADEMY_ACTIVE_ABSTENTION_DIAGNOSTIC

Production promotion — none.
Active abstention + bounded epistemic Academy loop on an independent division-sharing paraphrase curriculum; frozen 149CR3 parent; frozen GSM8K diagnostic rechecked; official test untouched; no benchmark fitting.

capability_result — `PASS`
provenance_status — `VERIFIED`
promotion — `NONE`.

## Parent and objective

- Parent: `F:\Project Wall-E\components\TRIL-Nexus\NEXUS-149CR3\runs\train-v1\models\math149c.pt` sha256 `9feee1d63da1b890644586751f0b49f884a50df1cee3520e3fd038bbc0c0af0f` (unchanged `True`)
- Active objective targets: `['lexical_grounding']` (24/24 probe cases)
- Evidence need: `['independent_examples_for_unseen_terms']`

## Transfer probe before / after Academy

- Before: `{'total': 24, 'answer_correct': 0, 'answer_accuracy': 0.0, 'program_exact': 0, 'wrong_answers': 0, 'false_accepts': 0, 'active_abstentions': 24, 'passive_abstentions': 0, 'status_counts': {'abstained': 24}, 'per_skill': {'div_sharing_paraphrase': {'total': 24, 'correct': 0}}}`
- After: `{'total': 24, 'answer_correct': 24, 'answer_accuracy': 1.0, 'program_exact': 24, 'wrong_answers': 0, 'false_accepts': 0, 'active_abstentions': 0, 'passive_abstentions': 0, 'status_counts': {'verified_answer': 24}, 'per_skill': {'div_sharing_paraphrase': {'total': 24, 'correct': 24}}}`
- Active abstentions resolved to correct answers: `24` / `24` (rate `1.0`)

## Base 149B exam retention

- Before: `{'total': 70, 'answer_correct': 70, 'answer_accuracy': 1.0, 'program_exact': 70, 'wrong_answers': 0, 'false_accepts': 0, 'active_abstentions': 0, 'passive_abstentions': 0, 'status_counts': {'verified_answer': 70}, 'per_skill': {'sub': {'total': 10, 'correct': 10}, 'mul': {'total': 10, 'correct': 10}, 'div': {'total': 10, 'correct': 10}, 'fraction': {'total': 10, 'correct': 10}, 'units': {'total': 10, 'correct': 10}, 'multi_step': {'total': 10, 'correct': 10}, 'add': {'total': 10, 'correct': 10}}}`
- After: `{'total': 70, 'answer_correct': 70, 'answer_accuracy': 1.0, 'program_exact': 70, 'wrong_answers': 0, 'false_accepts': 0, 'active_abstentions': 0, 'passive_abstentions': 0, 'status_counts': {'verified_answer': 70}, 'per_skill': {'sub': {'total': 10, 'correct': 10}, 'mul': {'total': 10, 'correct': 10}, 'div': {'total': 10, 'correct': 10}, 'fraction': {'total': 10, 'correct': 10}, 'units': {'total': 10, 'correct': 10}, 'multi_step': {'total': 10, 'correct': 10}, 'add': {'total': 10, 'correct': 10}}}`

## Academy training

- Parameters: `808935`; added vocab: `['among', 'distributes', 'evenly', 'friend', 'friends', 'get']`
- Early stop: `{'metric': 'dev_exact', 'target_score': 1.0, 'patience': 2, 'min_steps': 50, 'configured_steps': 400, 'observed_evaluations': 8, 'best_step': 150, 'best_score': 0.9880952380952381, 'best_loss': 0.011904761904761862, 'stopped_early': False, 'stop_step': None, 'stop_reason': None, 'steps_saved': 0}`
- Checkpoint: `F:\Project Wall-E\components\TRIL-Nexus\NEXUS-149D\runs\academy-loop-v1\models\math149d.pt` sha256 `c0e852ca84a0f748a20afce3f5f8fa32a6937bc02e873f44f5eedbd9d4cc5614`
- Training evolution: `training-curve.csv`, `training-curve.svg` (8 evaluations)

## Frozen GSM8K diagnostic recheck (not trained on)

- Dataset: `{'total': 50, 'correct': 0, 'solve_rate': 0.0, 'wrong_answers': 0, 'answered': 0, 'active_abstentions': 50, 'passive_abstentions': 0, 'status_counts': {'abstained': 50}}`

## Epistemic discipline probes (must abstain)

- Metrics: `{'total': 5, 'false_accepts': 0, 'all_abstained': True, 'active_abstentions': 5, 'passive_abstentions': 0}`

## Gates

- active_abstention_schema_selfcheck: `True`
- parent_checkpoint_integrity: `True`
- curriculum_unique: `True`
- paraphrase_disjoint_from_base: `True`
- paraphrase_independent_of_gsm8k: `True`
- academy_training_executed: `True`
- training_curve_written: `True`
- active_before_all_transfer_abstained: `True`
- objective_formulated: `True`
- transfer_after_accuracy_ge_0_80: `True`
- transfer_after_no_wrong_answers: `True`
- active_abstentions_resolved_ge_0_80: `True`
- discipline_no_false_accepts: `True`
- gsm8k_diagnostic_no_wrong_answers: `True`
- base_exam_retention_ge_0_80: `True`
- historical_core_unchanged: `True`
- checkpoint_integrity: `True`
- native_access_regressions: `True`
- native_retention: `True`
- no_gsm8k_training_data_used: `True`
- gsm8k_test_not_accessed: `True`

## Limits

- Paraphrase competence is tested on independent synthetic curriculum; this is development-stage evidence, not a GSM8K mastery or promotion claim.
- Before-Academy abstention came from fail-closed vocabulary coverage; active diagnosis reports lexical grounding / math-language interface candidates, not semantic understanding.
- Contradictory-premise probe abstention also came from the lexical gate; contradiction reasoning itself is not claimed.
- No benchmark-specific rules; no GSM8K train/test data used; no external LLM; historical artifacts read-only; promotion NONE; human semantic audit pending.
