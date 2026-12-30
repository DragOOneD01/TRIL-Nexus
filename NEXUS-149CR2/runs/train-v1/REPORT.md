# NEXUS-149CR2 — ACADEMY_DIAGNOSTIC

Production promotion — none.
Academy Phase B training on independent general math curriculum; new isolated MathSeq2Seq model; no GSM8K training/fitting; same frozen 148B diagnostic rechecked; test split untouched.

capability_result — `PARTIAL`
provenance_status — `VERIFIED`
promotion — `NONE`.

## Curriculum and training

- Counts: `{'train': 1400, 'dev': 140, 'exam': 70}`; unique `True`; exam from 149B frozen and excluded from training
- Parameters: `806625`; early stop: `{'metric': 'dev_exact', 'target_score': 1.0, 'patience': 2, 'min_steps': 50, 'configured_steps': 900, 'observed_evaluations': 18, 'best_step': 600, 'best_score': 0.3, 'best_loss': 0.7, 'stopped_early': False, 'stop_step': None, 'stop_reason': None, 'steps_saved': 0}`
- Checkpoint: `F:\Project Wall-E\components\TRIL-Nexus\NEXUS-149CR2\runs\train-v1\models\math149c.pt` sha256 `98201963b50069e54ad147ab40c8eacf562b6a40227ab395713de068a9b578ac`

## Curriculum exam results

- Answer accuracy: `0.3000` (21/70); program exact `21`
- Per skill: `{'sub': {'total': 10, 'correct': 0}, 'mul': {'total': 10, 'correct': 0}, 'div': {'total': 10, 'correct': 1}, 'fraction': {'total': 10, 'correct': 10}, 'units': {'total': 10, 'correct': 0}, 'multi_step': {'total': 10, 'correct': 10}, 'add': {'total': 10, 'correct': 0}}`

## Same GSM8K diagnostic recheck (not trained on)

- Dataset: `{'total': 50, 'correct': 0, 'solve_rate': 0.0, 'status_counts': {'abstained': 50}}`

## Gates

- curriculum_unique: `True`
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
