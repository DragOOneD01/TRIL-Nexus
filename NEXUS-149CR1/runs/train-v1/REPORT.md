# NEXUS-149CR1 — PARTIAL_OR_FAILED

Production promotion — none.
Academy Phase B training on independent general math curriculum; new isolated MathSeq2Seq model; no GSM8K training/fitting; same frozen 148B diagnostic rechecked; test split untouched.

capability_result — `FAIL`
provenance_status — `UNKNOWN`
promotion — `NONE`.

## Curriculum and training

- Counts: `{'train': 1400, 'dev': 140, 'exam': 70}`; unique `False`; exam from 149B frozen and excluded from training
- Parameters: `807010`; early stop: `{'metric': 'dev_exact', 'target_score': 1.0, 'patience': 2, 'min_steps': 50, 'configured_steps': 900, 'observed_evaluations': 18, 'best_step': 100, 'best_score': 0.2785714285714286, 'best_loss': 0.7214285714285714, 'stopped_early': False, 'stop_step': None, 'stop_reason': None, 'steps_saved': 0}`
- Checkpoint: `F:\Project Wall-E\components\TRIL-Nexus\NEXUS-149CR1\runs\train-v1\models\math149c.pt` sha256 `816da4e0cb9136e9dcab4893841778ec36a04deac054969ca22d93029328eb83`

## Curriculum exam results

- Answer accuracy: `0.0000` (0/70); program exact `20`
- Per skill: `{'add': {'total': 10, 'correct': 0}, 'sub': {'total': 10, 'correct': 0}, 'mul': {'total': 10, 'correct': 0}, 'div': {'total': 10, 'correct': 0}, 'fraction': {'total': 10, 'correct': 0}, 'units': {'total': 10, 'correct': 0}, 'multi_step': {'total': 10, 'correct': 0}}`

## Same GSM8K diagnostic recheck (not trained on)

- Dataset: `{'total': 50, 'correct': 0, 'solve_rate': 0.0, 'status_counts': {'abstained': 50}}`

## Gates

- curriculum_unique: `False`
- curriculum_independent_of_gsm8k: `True`
- exam_from_149b_excluded_from_training: `True`
- training_executed: `True`
- checkpoint_sha_written: `True`
- checkpoint_integrity: `True`
- historical_core_unchanged: `True`
- native_access_regressions: `True`
- native_retention: `True`
- no_gsm8k_training_data_used: `True`
- gsm8k_test_not_accessed: `True`

## Limits

- Trained only on independent synthetic general math curriculum; this is a development-stage competence measurement, not a claim of GSM8K mastery.
- No benchmark-specific rules; no GSM8K train/test data used; no external LLM; historical artifacts read-only; promotion NONE.
