# NEXUS-155A — TRAINING_PILOT_DIAGNOSTIC

Production promotion — none.
Token-level transformer + classical seq2seq training recipe on approved ASDiv/MAWPS real corpus; same salted split and dev-only safety calibration; no GSM8K test; no external LLM; promotion NONE.

protocol_gates_all_true — `True`
capability_result — `PARTIAL` (protocol success is not a capability PASS)
provenance_status — `VERIFIED`
promotion — `NONE`.

## Rețeta nouă (155A)

- Tokenizer hibrid cuvânt/caracter, `<num>` pentru cifre și cuvinte-număr, vocabular construit doar din train: `2296` tokeni.
- Model nou izolat `CharMathSeq2Seq` token-level: `dim=192, heads=4, layers=3, ff=512, dropout=0.2`, antrenat de la zero.
- Rețetă clasică: AdamW, warmup 300 + cosine decay, weight decay 0.01, label smoothing 0.05, gradient clipping 1.0, early stop pe dev exact cu patience 6 evaluări și restore best checkpoint.
- Runtime neschimbat: extracție transparentă cantități 151, verificare sloturi, planner pas-cu-pas + acord nativ, abținere activă; calibrare de siguranță doar pe dev.

## Rezultate

- **Sealed real split** (nou, unobserved): `{'total': 243, 'correct': 157, 'wrong': 81, 'active_abstentions': 5, 'passive_abstentions': 0, 'low_confidence_abstentions': 4, 'exact_accuracy': 0.6460905349794238, 'answered': 238, 'answered_accuracy': 0.6596638655462185, 'threshold': 0.7216232419013977, 'status_counts': {'verified_answer': 238, 'abstained': 5}, 'raw_top_executable': 242, 'raw_top_correct': 158, 'raw_top_accuracy': 0.6502057613168725, 'raw_program_exact': 148, 'raw_program_exact_rate': 0.6090534979423868, 'per_skill': {'sub': {'total': 83, 'correct': 56, 'wrong': 25, 'abstained': 2}, 'add': {'total': 76, 'correct': 45, 'wrong': 28, 'abstained': 3}, 'mul': {'total': 45, 'correct': 29, 'wrong': 16, 'abstained': 0}, 'div': {'total': 39, 'correct': 27, 'wrong': 12, 'abstained': 0}}}`
- **Exposed 50 GSM8K diagnostic regression**: `{'total': 50, 'correct': 1, 'wrong': 43, 'active_abstentions': 6, 'passive_abstentions': 0, 'low_confidence_abstentions': 5, 'exact_accuracy': 0.02, 'answered': 44, 'answered_accuracy': 0.022727272727272728, 'threshold': 0.7216232419013977, 'status_counts': {'verified_answer': 44, 'abstained': 6}, 'raw_top_executable': 49, 'raw_top_correct': 1, 'raw_top_accuracy': 0.02, 'raw_program_exact': 0, 'raw_program_exact_rate': 0.0, 'per_skill': {'gsm8k_exposed_diagnostic': {'total': 50, 'correct': 1, 'wrong': 43, 'abstained': 6}}}`
- **SVAMP observed regression**: `{'total': 1000, 'correct': 160, 'wrong': 776, 'active_abstentions': 64, 'passive_abstentions': 0, 'low_confidence_abstentions': 53, 'exact_accuracy': 0.16, 'answered': 936, 'answered_accuracy': 0.17094017094017094, 'threshold': 0.7216232419013977, 'status_counts': {'verified_answer': 936, 'abstained': 64}, 'raw_top_executable': 989, 'raw_top_correct': 163, 'raw_top_accuracy': 0.163, 'raw_program_exact': 0, 'raw_program_exact_rate': 0.0, 'per_skill': {'Subtraction': {'total': 531, 'correct': 80, 'wrong': 406, 'abstained': 45}, 'Addition': {'total': 195, 'correct': 37, 'wrong': 149, 'abstained': 9}, 'Multiplication': {'total': 108, 'correct': 23, 'wrong': 80, 'abstained': 5}, 'Common-Division': {'total': 165, 'correct': 20, 'wrong': 140, 'abstained': 5}, 'Common-Divison': {'total': 1, 'correct': 0, 'wrong': 1, 'abstained': 0}}}`
- Confidence calibration: `{'threshold': 0.7216232419013977, 'policy': 'maximize dev accepted correct subject to accepted wrong <= accepted correct; ties prefer fewer wrong then higher threshold', 'dev_total': 242, 'dev_candidates': 237, 'dev_correct_candidates': 167, 'dev_wrong_candidates': 70, 'dev_accepted_correct': 167, 'dev_accepted_wrong': 66, 'dev_precision': 0.7167381974248928, 'dev_recall': 1.0, 'dev_f1': 0.8350000000000001, 'dev_correct_coverage': 0.6900826446280992, 'gold_used_for_calibration': True, 'calibration_scope': 'curriculum dev selection only'}`

## Training

- Parameters: `3021717`; token vocab `2296`; slot vocab `21`
- Early stop: `{'metric': 'dev_exact', 'target_score': 1.0, 'patience': 6, 'min_steps': 500, 'configured_steps': 6000, 'observed_evaluations': 19, 'best_step': 3250, 'best_score': 0.6694214876033058, 'best_loss': 0.4370007027279247, 'stopped_early': True, 'stop_step': 4750, 'stop_reason': 'dev_exact no improvement for 6 evals', 'steps_saved': 1250}`
- Checkpoint: `F:\Project Wall-E\components\TRIL-Nexus\NEXUS-155A\runs\token-recipe-v1\models\token155a.pt` sha256 `701ef970e265d1ea930c0e10a389183dc8a8296ac51b028d29f8e314e3482ca3`
- Curve: `training-curve.csv`, `training-curve-full.csv`, `training-curve.svg`

## Gates

- tokenizer_selfcheck: `True`
- tokenmodel_selfcheck: `True`
- curriculum_selfcheck: `True`
- license_acknowledged: `True`
- source_corpus_present: `True`
- source_license_present: `True`
- corpus_valid_rows_ge_1: `True`
- splits_unique: `True`
- splits_disjoint: `True`
- no_exposed50_overlap_in_splits: `True`
- tokenizer_built_from_train_only: `True`
- training_executed: `True`
- training_loss_decreased: `True`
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

- Corpusul ASDiv/MAWPS rămâne cu termenii upstream de verificat; nu se copiază text brut în artefacte; fără Colab/date terțe în cloud.
- Sealed-ul salted este held-out din corpusul aprobat, nu benchmark extern; SVAMP/exposed-50 sunt regresie observată, nu unseen; testul oficial GSM8K rămâne sigilat.
- `capability_result = PARTIAL/FAIL` este onest; gate-urile `True` înseamnă doar protocol/integritate, nu competență; `promotion = NONE`, audit semantic uman în așteptare.
