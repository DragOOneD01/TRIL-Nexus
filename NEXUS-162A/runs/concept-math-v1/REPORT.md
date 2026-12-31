# NEXUS-162A — CONCEPT_MATH_PILOT_COMPLETE

Production promotion — none.
Pilot concept-grounded 136R4-style pe matematică (encoder + ConceptMemory + pointer queries, fără decoder) pe rânduri reale single-op; compunere slot + verificare/execuție nativă 151; calibrare dev-only; fără SVAMP/GSM8K training; fără LLM extern; promotion NONE.

protocol_gates_all_true — `True`
capability_result — `PARTIAL` (protocol success is not a capability PASS)
provenance_status — `VERIFIED`
promotion — `NONE`.

## Rezultate

- **Dev single-op**: `{'total': 152, 'correct': 76, 'wrong': 13, 'active_abstentions': 63, 'passive_abstentions': 0, 'low_confidence_abstentions': 63, 'exact_accuracy': 0.5, 'answered': 89, 'answered_accuracy': 0.8539325842696629, 'threshold': 0.9953581492106119, 'status_counts': {'verified_answer': 89, 'abstained': 63}, 'raw_top_executable': 152, 'raw_top_correct': 102, 'raw_top_accuracy': 0.6710526315789473, 'per_skill': {'unknown': {'total': 152, 'correct': 76, 'wrong': 13, 'abstained': 63}}}`
- **Sealed full (271)**: `{'total': 271, 'correct': 74, 'wrong': 28, 'active_abstentions': 169, 'passive_abstentions': 0, 'low_confidence_abstentions': 169, 'exact_accuracy': 0.2730627306273063, 'answered': 102, 'answered_accuracy': 0.7254901960784313, 'threshold': 0.9953581492106119, 'status_counts': {'abstained': 169, 'verified_answer': 102}, 'raw_top_executable': 271, 'raw_top_correct': 111, 'raw_top_accuracy': 0.4095940959409594, 'per_skill': {'sub': {'total': 86, 'correct': 28, 'wrong': 10, 'abstained': 48}, 'add': {'total': 67, 'correct': 24, 'wrong': 0, 'abstained': 43}, 'div': {'total': 55, 'correct': 9, 'wrong': 6, 'abstained': 40}, 'mul': {'total': 63, 'correct': 13, 'wrong': 12, 'abstained': 38}}}`
- **Sealed single-op subset (176)**: `{'total': 176, 'correct': 73, 'wrong': 21, 'active_abstentions': 82, 'passive_abstentions': 0, 'low_confidence_abstentions': 82, 'exact_accuracy': 0.4147727272727273, 'answered': 94, 'answered_accuracy': 0.776595744680851, 'threshold': 0.9953581492106119, 'status_counts': {'abstained': 82, 'verified_answer': 94}, 'raw_top_executable': 176, 'raw_top_correct': 107, 'raw_top_accuracy': 0.6079545454545454, 'per_skill': {'sub': {'total': 57, 'correct': 27, 'wrong': 5, 'abstained': 25}, 'add': {'total': 52, 'correct': 24, 'wrong': 0, 'abstained': 28}, 'div': {'total': 37, 'correct': 9, 'wrong': 6, 'abstained': 22}, 'mul': {'total': 30, 'correct': 13, 'wrong': 10, 'abstained': 7}}}`
- **Exposed-50 full**: `{'total': 50, 'correct': 0, 'wrong': 3, 'active_abstentions': 47, 'passive_abstentions': 0, 'low_confidence_abstentions': 46, 'exact_accuracy': 0.0, 'answered': 3, 'answered_accuracy': 0.0, 'threshold': 0.9953581492106119, 'status_counts': {'abstained': 47, 'verified_answer': 3}, 'raw_top_executable': 49, 'raw_top_correct': 0, 'raw_top_accuracy': 0.0, 'per_skill': {'gsm8k_exposed_diagnostic': {'total': 50, 'correct': 0, 'wrong': 3, 'abstained': 47}}}`
- **SVAMP full observed**: `{'total': 1000, 'correct': 60, 'wrong': 211, 'active_abstentions': 729, 'passive_abstentions': 0, 'low_confidence_abstentions': 728, 'exact_accuracy': 0.06, 'answered': 271, 'answered_accuracy': 0.22140221402214022, 'threshold': 0.9953581492106119, 'status_counts': {'verified_answer': 271, 'abstained': 729}, 'raw_top_executable': 999, 'raw_top_correct': 169, 'raw_top_accuracy': 0.169, 'per_skill': {'Subtraction': {'total': 531, 'correct': 31, 'wrong': 112, 'abstained': 388}, 'Addition': {'total': 195, 'correct': 5, 'wrong': 46, 'abstained': 144}, 'Multiplication': {'total': 108, 'correct': 8, 'wrong': 15, 'abstained': 85}, 'Common-Division': {'total': 165, 'correct': 16, 'wrong': 38, 'abstained': 111}, 'Common-Divison': {'total': 1, 'correct': 0, 'wrong': 0, 'abstained': 1}}}`
- **Calibrare dev (precision target 0.85)**: `{'target_min_precision': 0.85, 'dev_total': 152, 'dev_candidates': 152, 'dev_correct_candidates': 102, 'dev_wrong_candidates': 50, 'gold_used_for_calibration': True, 'calibration_scope': 'curriculum dev selection only', 'threshold': 0.9953581492106119, 'policy': 'maximize dev accepted correct subject to accepted precision >= target_min_precision; ties prefer fewer wrong then higher threshold', 'dev_accepted_correct': 76, 'dev_accepted_wrong': 13, 'dev_precision': 0.8539325842696629, 'dev_recall': 0.7450980392156863, 'dev_f1': 0.7958115183246073, 'dev_correct_coverage': 0.5}`

## Training logs complete

| pas | lr | train_loss | dev_op | dev_left | dev_right | dev_program_exact | stopped |
|---:|---:|---:|---:|---:|---:|---:|:---:|
| 200 | 0.000800 | 0.5488 | 0.6711 | 0.7961 | 0.7961 | 0.4934 | false |
| 400 | 0.000793 | 0.2222 | 0.6711 | 0.8092 | 0.8421 | 0.5526 | false |
| 600 | 0.000772 | 0.1670 | 0.7171 | 0.8092 | 0.8355 | 0.6118 | false |
| 800 | 0.000737 | 0.1174 | 0.7434 | 0.8092 | 0.8421 | 0.6118 | false |
| 1000 | 0.000691 | 0.0142 | 0.7434 | 0.8092 | 0.8421 | 0.6184 | false |
| 1200 | 0.000634 | 0.0040 | 0.7303 | 0.8092 | 0.8224 | 0.5987 | false |
| 1400 | 0.000569 | 0.0645 | 0.7500 | 0.8026 | 0.8224 | 0.6250 | false |
| 1600 | 0.000498 | 0.0004 | 0.7697 | 0.8289 | 0.8421 | 0.6447 | false |
| 1800 | 0.000424 | 0.0083 | 0.7697 | 0.8026 | 0.8224 | 0.6250 | false |
| 2000 | 0.000349 | 0.0355 | 0.7829 | 0.8026 | 0.8224 | 0.6316 | false |
| 2200 | 0.000276 | 0.0002 | 0.7632 | 0.8026 | 0.8224 | 0.6316 | false |
| 2400 | 0.000208 | 0.0016 | 0.7763 | 0.8092 | 0.8421 | 0.6316 | false |
| 2600 | 0.000146 | 0.0027 | 0.7697 | 0.8158 | 0.8421 | 0.6447 | false |
| 2800 | 0.000095 | 0.0015 | 0.7763 | 0.8026 | 0.8355 | 0.6382 | true |

- Parameters: `680192`; vocab `3141`; train single-op `1339`; dev single-op `152`
- Early stop: `{'metric': 'dev_program_exact', 'target_score': 1.0, 'patience': 6, 'min_steps': 400, 'configured_steps': 3500, 'observed_evaluations': 14, 'best_step': 1600, 'best_score': 0.6447368264198303, 'stopped_early': True, 'stop_step': 2800, 'stop_reason': 'dev_program_exact no improvement for 6 evals', 'steps_saved': 700}`
- Checkpoint: `F:\Project Wall-E\components\TRIL-Nexus\NEXUS-162A\runs\concept-math-v1\models\factor_math162a.pt` sha256 `521e9c8c4d3e223731978c19ad31850c7811332728fee2b17d7a2e548780f601`

## Gates

- model_selfcheck: `True`
- calibration_selfcheck: `True`
- curriculum_selfcheck: `True`
- concept_audit_161a_verified: `True`
- license_acknowledged: `True`
- source_corpus_present: `True`
- source_license_present: `True`
- corpus_valid_rows_ge_1: `True`
- splits_unique: `True`
- splits_disjoint: `True`
- no_exposed50_overlap_in_splits: `True`
- training_executed: `True`
- training_loss_decreased: `True`
- training_curve_written: `True`
- checkpoint_sha_written: `True`
- confidence_calibration_reported: `True`
- confidence_threshold_active: `True`
- dev_singleop_reported: `True`
- sealed_full_reported: `True`
- sealed_singleop_reported: `True`
- sealed_singleop_correct_ge_1: `True`
- sealed_singleop_wrong_le_correct: `True`
- exposed50_regression_reported: `True`
- svamp_regression_reported: `True`
- official_gsm8k_test_not_accessed: `True`
- exposed50_not_used_for_training: `True`
- no_gsm8k_training_data_used: `True`
- no_external_llm: `True`
- no_training_on_svamp_challenge: `True`
- no_colab_or_cloud: `True`
- lineage_checkpoints_unchanged: `True`
- historical_core_unchanged: `True`
- checkpoint_integrity: `True`
- native_access_regressions: `True`
- native_retention: `True`
- no_promotion: `True`

## Limits

- 162A acoperă doar o operație binară (add/sub/mul/div) cu doi pointeri de cantitate; rândurile multi-step/nested nu sunt încă suportate (raportate separat/full).
- Subsetul sealed single-op e selectat după tipul programului din curriculum doar pentru diagnostic, nu e filtru runtime; sealed full aplică modelul pe toate rândurile.
- SVAMP/exposed-50 sunt regresie observată; fără antrenament pe SVAMP/GSM8K; test oficial GSM8K sigilat; `promotion = NONE`; audit semantic uman în așteptare.
