# NEXUS-153CR3R1 — REAL_LANGUAGE_TRAINING_PILOT

Production promotion — none.
R3 real-language training: warm-start from frozen NEXUS-151 slot grammar, new salted sealed real split, dev safety calibration, exposed-50 + SVAMP regressions; no GSM8K test; no external LLM; promotion NONE.

capability_result — `PASS`
provenance_status — `VERIFIED`
promotion — `NONE`.

## Corpus / license scope

- Source: `F:\Project Wall-E\components\TRIL-Nexus\external\real-datasets\SVAMP\data\mawps-asdiv-a_svamp\train.csv` sha256 `3a3dd956dd7416580ef05cd347d0f292dcdecc1cef945aace85560aa419b9b87` (ASDiv/MAWPS placeholder corpus bundled in SVAMP repo)
- License/README file: `F:\Project Wall-E\components\TRIL-Nexus\external\real-datasets\SVAMP\LICENSE` sha256 `27b37965af426adcb01cf3498903ee954286a437edbe7a15166d6165f9f367c5`; owner `--license-ack = True`
- No SVAMP challenge items used for training; no raw third-party question text copied to run artifacts.
- Corpus stats: `{'csv': 'F:\\Project Wall-E\\components\\TRIL-Nexus\\external\\real-datasets\\SVAMP\\data\\mawps-asdiv-a_svamp\\train.csv', 'sha256': '3a3dd956dd7416580ef05cd347d0f292dcdecc1cef945aace85560aa419b9b87', 'license_file': 'F:\\Project Wall-E\\components\\TRIL-Nexus\\external\\real-datasets\\SVAMP\\LICENSE', 'license_sha256': '27b37965af426adcb01cf3498903ee954286a437edbe7a15166d6165f9f367c5', 'license_acknowledged': True, 'loaded_rows': 2977, 'valid_rows': 2574, 'errors': {'unsupported_equation_token': 79, 'answer_equation_mismatch': 51, 'slot_verification_failed': 30, 'placeholder_value_mapping_mismatch': 1}, 'duplicates': 403, 'exposed50_overlap_dropped': 0, 'source_note': 'ASDiv/MAWPS source corpus bundled in SVAMP repo; owner must verify upstream license terms (ASDiv CC BY-NC etc); no raw question text in run artifacts'}`
- Splits: `2089 train / 242 dev / 243 sealed eval` (new salted split, unobserved in 153C/CR2)
- Exposed-50 overlap in splits: `0`; official GSM8K test NOT accessed.
- Parent warm-start: frozen NEXUS-151 slot model read-only; dev-only safety confidence calibration (wrong <= correct, fallback abstain-all); SVAMP regression beam width `1`.

## Results

- **Sealed real split** (new unobserved): `{'total': 243, 'correct': 74, 'wrong': 49, 'active_abstentions': 120, 'passive_abstentions': 0, 'exact_accuracy': 0.3045267489711934, 'answered': 123, 'status_counts': {'verified_answer': 123, 'abstained': 120}, 'per_skill': {'unknown': {'total': 243, 'correct': 74, 'wrong': 49, 'abstained': 120}}}`
- **Exposed 50 GSM8K diagnostic regression** (not trained on): `{'total': 50, 'correct': 0, 'wrong': 14, 'active_abstentions': 36, 'passive_abstentions': 0, 'exact_accuracy': 0.0, 'answered': 14, 'status_counts': {'verified_answer': 14, 'abstained': 36}, 'per_skill': {'gsm8k_exposed_diagnostic': {'total': 50, 'correct': 0, 'wrong': 14, 'abstained': 36}}}`
- **SVAMP observed regression** (153B baseline 5/1000; not unseen/selection): `{'total': 1000, 'correct': 48, 'wrong': 308, 'active_abstentions': 644, 'passive_abstentions': 0, 'exact_accuracy': 0.048, 'answered': 356, 'status_counts': {'verified_answer': 356, 'abstained': 644}, 'per_skill': {'Subtraction': {'total': 531, 'correct': 23, 'wrong': 160, 'abstained': 348}, 'Addition': {'total': 195, 'correct': 15, 'wrong': 62, 'abstained': 118}, 'Multiplication': {'total': 108, 'correct': 7, 'wrong': 32, 'abstained': 69}, 'Common-Division': {'total': 165, 'correct': 3, 'wrong': 54, 'abstained': 108}, 'Common-Divison': {'total': 1, 'correct': 0, 'wrong': 0, 'abstained': 1}}}`
- Confidence calibration: `{'threshold': 0.9404274821281433, 'policy': 'maximize dev accepted correct subject to accepted wrong <= accepted correct; ties prefer fewer wrong then higher threshold', 'dev_total': 242, 'dev_candidates': 218, 'dev_correct_candidates': 82, 'dev_wrong_candidates': 136, 'dev_accepted_correct': 57, 'dev_accepted_wrong': 56, 'dev_precision': 0.504424778761062, 'dev_recall': 0.6951219512195121, 'dev_f1': 0.5846153846153846, 'dev_correct_coverage': 0.23553719008264462, 'gold_used_for_calibration': True, 'calibration_scope': 'curriculum dev selection only'}`

## Training

- Parameters: `706453`; char vocab `45`; slot vocab `21`
- Early stop: `{'metric': 'dev_exact', 'target_score': 1.0, 'patience': 2, 'min_steps': 100, 'configured_steps': 2600, 'observed_evaluations': 13, 'best_step': 2200, 'best_score': 0.32231404958677684, 'best_loss': 0.6776859504132231, 'stopped_early': False, 'stop_step': None, 'stop_reason': None, 'steps_saved': 0}`
- Checkpoint: `F:\Project Wall-E\components\TRIL-Nexus\NEXUS-153CR3R1\runs\real-train-v1\models\real153cr3.pt` sha256 `575172b85413337bd136fc2066a7b6dffe6d64fbcc657b5914363591a5c1ab01`
- Training curve: `training-curve.csv`, `training-curve.svg` (13 evals)

## Gates

- curriculum_selfcheck: `True`
- parent_slot_checkpoint_integrity: `True`
- salted_new_sealed_split: `True`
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
- confidence_calibration_reported: `True`
- confidence_threshold_active: `True`
- sealed_real_eval_reported: `True`
- sealed_real_eval_correct_ge_1: `True`
- sealed_real_eval_wrong_le_correct: `True`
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
