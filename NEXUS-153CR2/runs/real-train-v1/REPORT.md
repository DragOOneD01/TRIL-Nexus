# NEXUS-153CR2 — PARTIAL_OR_FAILED

Production promotion — none.
Real-language curriculum/training pilot on approved ASDiv/MAWPS source corpus bundled in SVAMP checkout; new isolated char→slot model; sealed real split + exposed-50 & SVAMP regressions; no GSM8K test; no external LLM; promotion NONE.

capability_result — `PARTIAL`
provenance_status — `UNKNOWN`
promotion — `NONE`.

## Corpus / license scope

- Source: `F:\Project Wall-E\components\TRIL-Nexus\external\real-datasets\SVAMP\data\mawps-asdiv-a_svamp\train.csv` sha256 `3a3dd956dd7416580ef05cd347d0f292dcdecc1cef945aace85560aa419b9b87` (ASDiv/MAWPS placeholder corpus bundled in SVAMP repo)
- License/README file: `F:\Project Wall-E\components\TRIL-Nexus\external\real-datasets\SVAMP\LICENSE` sha256 `27b37965af426adcb01cf3498903ee954286a437edbe7a15166d6165f9f367c5`; owner `--license-ack = True`
- No SVAMP challenge items used for training; no raw third-party question text copied to run artifacts.
- Corpus stats: `{'csv': 'F:\\Project Wall-E\\components\\TRIL-Nexus\\external\\real-datasets\\SVAMP\\data\\mawps-asdiv-a_svamp\\train.csv', 'sha256': '3a3dd956dd7416580ef05cd347d0f292dcdecc1cef945aace85560aa419b9b87', 'license_file': 'F:\\Project Wall-E\\components\\TRIL-Nexus\\external\\real-datasets\\SVAMP\\LICENSE', 'license_sha256': '27b37965af426adcb01cf3498903ee954286a437edbe7a15166d6165f9f367c5', 'license_acknowledged': True, 'loaded_rows': 2977, 'valid_rows': 2574, 'errors': {'unsupported_equation_token': 79, 'answer_equation_mismatch': 51, 'slot_verification_failed': 30, 'placeholder_value_mapping_mismatch': 1}, 'duplicates': 403, 'exposed50_overlap_dropped': 0, 'source_note': 'ASDiv/MAWPS source corpus bundled in SVAMP repo; owner must verify upstream license terms (ASDiv CC BY-NC etc); no raw question text in run artifacts'}`
- Splits: `2039 train / 262 dev / 273 sealed eval`
- Exposed-50 overlap in splits: `0`; official GSM8K test NOT accessed.

## Results

- **Sealed real split** (new unobserved): `{'total': 273, 'correct': 85, 'wrong': 159, 'active_abstentions': 29, 'passive_abstentions': 0, 'exact_accuracy': 0.31135531135531136, 'answered': 244, 'status_counts': {'abstained': 29, 'verified_answer': 244}, 'per_skill': {'unknown': {'total': 273, 'correct': 85, 'wrong': 159, 'abstained': 29}}}`
- **Exposed 50 GSM8K diagnostic regression** (not trained on): `{'total': 50, 'correct': 0, 'wrong': 41, 'active_abstentions': 9, 'passive_abstentions': 0, 'exact_accuracy': 0.0, 'answered': 41, 'status_counts': {'abstained': 9, 'verified_answer': 41}, 'per_skill': {'gsm8k_exposed_diagnostic': {'total': 50, 'correct': 0, 'wrong': 41, 'abstained': 9}}}`
- **SVAMP observed regression** (153B baseline 5/1000; not unseen/selection): `{'total': 1000, 'correct': 89, 'wrong': 766, 'active_abstentions': 145, 'passive_abstentions': 0, 'exact_accuracy': 0.089, 'answered': 855, 'status_counts': {'verified_answer': 855, 'abstained': 145}, 'per_skill': {'Subtraction': {'total': 531, 'correct': 53, 'wrong': 393, 'abstained': 85}, 'Addition': {'total': 195, 'correct': 18, 'wrong': 150, 'abstained': 27}, 'Multiplication': {'total': 108, 'correct': 7, 'wrong': 89, 'abstained': 12}, 'Common-Division': {'total': 165, 'correct': 11, 'wrong': 133, 'abstained': 21}, 'Common-Divison': {'total': 1, 'correct': 0, 'wrong': 1, 'abstained': 0}}}`
- Confidence calibration: `{'threshold': 0.7817128896713257, 'dev_correct_confidence_5pct': 0.7817128896713257, 'confidence_cap': 0.8, 'dev_total': 262, 'dev_verified_candidates': 237, 'dev_correct_candidates': 101, 'dev_wrong_candidates': 136, 'dev_accepted_correct': 96, 'dev_accepted_wrong': 125, 'dev_correct_coverage': 0.366412213740458, 'policy': 'threshold = min(0.80, 5th percentile of dev verified-correct candidate confidence); if no dev correct candidate, 0.80; dev selection split only, never exam/GSM8K labels', 'gold_used_for_calibration': True, 'calibration_scope': 'curriculum dev selection only'}`

## Training

- Parameters: `706453`; char vocab `45`; slot vocab `21`
- Early stop: `{'metric': 'dev_exact', 'target_score': 1.0, 'patience': 2, 'min_steps': 50, 'configured_steps': 1200, 'observed_evaluations': 12, 'best_step': 1200, 'best_score': 0.366412213740458, 'best_loss': 0.633587786259542, 'stopped_early': False, 'stop_step': None, 'stop_reason': None, 'steps_saved': 0}`
- Checkpoint: `F:\Project Wall-E\components\TRIL-Nexus\NEXUS-153CR2\runs\real-train-v1\models\real153c.pt` sha256 `757bda4bada4d069878f9598e638775decb35ea375f27d2b10f08e0fbd899381`
- Training curve: `training-curve.csv`, `training-curve.svg` (12 evals)

## Gates

- curriculum_selfcheck: `True`
- license_acknowledged: `True`
- source_corpus_present: `True`
- source_license_present: `True`
- corpus_valid_rows_ge_1: `True`
- splits_unique: `True`
- splits_disjoint: `True`
- no_exposed50_overlap_in_splits: `True`
- training_executed: `True`
- training_curve_written: `True`
- checkpoint_sha_written: `True`
- confidence_calibration_reported: `False`
- confidence_threshold_active: `True`
- sealed_real_eval_reported: `True`
- sealed_real_eval_correct_ge_1: `True`
- sealed_real_eval_wrong_le_correct: `False`
- exposed50_regression_reported: `True`
- svamp_regression_reported: `True`
- official_gsm8k_test_not_accessed: `True`
- exposed50_not_used_for_training: `True`
- no_gsm8k_training_data_used: `True`
- no_external_llm: `True`
- no_training_on_svamp_challenge: `True`
- lineage_checkpoints_unchanged: `True`
- historical_core_unchanged: `True`
- checkpoint_integrity: `True`
- native_access_regressions: `True`
- native_retention: `True`
- no_promotion: `True`

## Limits

- Source archive bundles ASDiv/MAWPS-derived data; owner must verify upstream license terms (ASDiv noncommercial etc) before any redistribution/use; no third-party text copied into our artifacts.
- New sealed split is held out from the approved corpus distribution, not an external benchmark; SVAMP is an observed regression (not unseen) and exposed-50 diagnostic is regression only; official GSM8K test remains sealed.
- No external LLM, hidden solver, benchmark fitting; `promotion = NONE`; human semantic audit pending.
