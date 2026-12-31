# NEXUS-152C — ACADEMY_RAW_EVIDENCE_EXTRACTION_PILOT

Production promotion — none.
Raw-language → evidence-graph extraction (learned char encoder + evidence-token decoder) + NEXUS-152B J1-J8 justification on fresh unseen independent eval; no GSM8K data; official test untouched.

capability_result — `PASS`
provenance_status — `VERIFIED`
promotion — `NONE`.

## Scope (important)

- Raw-language evidence extractor is a NEW isolated model trained from scratch on independent evidence-annotated curriculum.
- Evidence graphs are evaluator-only gold for comparison in this run; runtime extractor sees only the raw question text.
- Fresh eval questions (seed 152201) are disjoint from NEXUS-151 nlsynth and NEXUS-152B eval/gap questions.
- Exposed 50-row GSM8K diagnostic NOT used; official GSM8K test NOT accessed; no external LLM/internet/hidden solver.
- Raw-language gap/conflict extraction (missing/contradictory evidence from text) is NOT yet implemented; 152B public gap probes remain a separate validated component.

## Evidence extraction results (fresh eval)

- Metrics: `{'total': 64, 'schema_valid': 64, 'schema_valid_rate': 1.0, 'exact': 64, 'exact_rate': 1.0, 'roles_exact': 64, 'roles_exact_rate': 1.0, 'relations_exact': 64, 'relations_exact_rate': 1.0, 'goal_exact': 64, 'goal_exact_rate': 1.0, 'quantities_count_ok': 64, 'quantities_count_rate': 1.0}`

## Justification with predicted vs oracle evidence

- Oracle evidence (upper bound): `{'target_total': 64, 'target_accepted': 64, 'target_wrong': 0, 'target_accept_rate': 1.0, 'contrast_total': 320, 'contrast_accepted': 0, 'contrast_false_accept_rate': 0.0, 'contrast_status_counts': {'UNJUSTIFIED': 320}, 'trace_hash_present_all': True}`
- Predicted evidence from raw language: `{'target_total': 64, 'target_accepted': 64, 'target_wrong': 0, 'target_accept_rate': 1.0, 'contrast_total': 320, 'contrast_accepted': 0, 'contrast_false_accept_rate': 0.0, 'contrast_status_counts': {'UNJUSTIFIED': 320}, 'trace_hash_present_all': True}`

## Frozen 151 proposal arm filtered by predicted evidence

- Metrics: `{'executed': True, 'total': 64, 'justified_correct': 63, 'justified_wrong': 0, 'active_abstentions': 1, 'extraction_invalid_abstentions': 0, 'raw_top_executable': 64, 'raw_top_correct': 62, 'status_counts': {'abstained_active': 1, 'justified_answer': 63}, 'note': 'frozen 151 slot proposals filtered by J1-J8 justification using raw-language predicted evidence'}`

## Training

- Parameters: `713392`; char vocab `45`; evidence vocab `48`
- Early stop: `{'metric': 'dev_exact', 'target_score': 1.0, 'patience': 2, 'min_steps': 50, 'configured_steps': 1000, 'observed_evaluations': 10, 'best_step': 700, 'best_score': 1.0, 'best_loss': 0.0, 'stopped_early': False, 'stop_step': None, 'stop_reason': None, 'steps_saved': 0}`
- Checkpoint: `F:\Project Wall-E\components\TRIL-Nexus\NEXUS-152C\runs\raw-evidence-v1\models\evidence152c.pt` sha256 `827db0563d38301ff94275fde80c296a4125f8a70e1cf27bdd1b1078f9d5be70`
- Training evolution: `training-curve.csv`, `training-curve.svg` (10 evaluations)

## Gates

- evidence_schema_selfcheck: `True`
- grounding_schema_selfcheck: `True`
- extractor_schema_selfcheck: `True`
- design_and_152b_dependencies_present: `True`
- fresh_eval_hashes_unique: `True`
- fresh_eval_disjoint_from_prior_nlsynth_and_152b: `True`
- fresh_eval_disjoint_from_train_dev: `True`
- training_executed: `True`
- training_curve_written: `True`
- evidence_extraction_schema_valid_100: `True`
- evidence_extraction_exact_ge_0_80: `True`
- evidence_roles_exact_ge_0_80: `True`
- evidence_relations_exact_ge_0_80: `True`
- evidence_goal_exact_ge_0_80: `True`
- contrast_generation_ge_2_per_case: `True`
- contrast_candidates_structurally_executable: `True`
- contrast_candidates_wrong_answer: `True`
- oracle_justified_accept_100: `True`
- oracle_contrast_zero_false_accepts: `True`
- predicted_justified_accept_ge_0_80: `True`
- predicted_justified_target_no_wrong_answers: `True`
- predicted_contrast_zero_false_accepts: `True`
- justification_trace_hash_present: `True`
- no_gold_leakage_in_extractor_or_justifier: `True`
- proposal_arm_executed: `True`
- proposal_arm_only_justified_answers: `True`
- proposal_arm_no_false_accepts: `True`
- proposal_arm_correct_ge_0_50: `True`
- proposal_checkpoint_integrity: `True`
- lineage_checkpoints_unchanged: `True`
- historical_core_unchanged: `True`
- checkpoint_integrity: `True`
- native_access_regressions: `True`
- native_retention: `True`
- independent_training_only: `True`
- no_gsm8k_training_data_used: `True`
- no_external_llm: `True`
- official_gsm8k_test_not_accessed: `True`
- exposed_50_diagnostic_not_used_in_selection: `True`

## Limits

- 152C extracts complete evidence graphs on independent synthetic natural-language instances of learned general schemas; genuinely unseen sentence patterns and raw-language missing/conflict evidence remain future work.
- Evidence graphs are public structured observations in 152B; here they are predicted from raw text and compared to evaluator gold; no claim of open-domain semantics.
- No GSM8K fitting/test access; no benchmark-specific rules; no external hidden solver; `promotion = NONE`; human semantic audit pending.
