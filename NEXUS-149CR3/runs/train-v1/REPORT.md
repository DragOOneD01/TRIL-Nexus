# NEXUS-149CR3 — ACADEMY_DIAGNOSTIC

Production promotion — none.
Academy Phase B training on independent general math curriculum; new isolated MathSeq2Seq model; no GSM8K training/fitting; same frozen 148B diagnostic rechecked; test split untouched.

capability_result — `PASS`
provenance_status — `VERIFIED`
promotion — `NONE`.

## Curriculum and training

- Counts: `{'train': 1400, 'dev': 140, 'exam': 70}`; unique `True`; exam from 149B frozen and excluded from training
- Parameters: `806625`; early stop: `{'metric': 'dev_exact', 'target_score': 1.0, 'patience': 2, 'min_steps': 50, 'configured_steps': 900, 'observed_evaluations': 18, 'best_step': 200, 'best_score': 0.9857142857142858, 'best_loss': 0.014285714285714235, 'stopped_early': False, 'stop_step': None, 'stop_reason': None, 'steps_saved': 0}`
- Checkpoint: `F:\Project Wall-E\components\TRIL-Nexus\NEXUS-149CR3\runs\train-v1\models\math149c.pt` sha256 `9feee1d63da1b890644586751f0b49f884a50df1cee3520e3fd038bbc0c0af0f`
- Training evolution: `training-curve.csv`, `training-curve.svg` (18 evaluations)

## Curriculum exam results

- Answer accuracy: `1.0000` (70/70); program exact `70`
- Per skill: `{'sub': {'total': 10, 'correct': 10}, 'mul': {'total': 10, 'correct': 10}, 'div': {'total': 10, 'correct': 10}, 'fraction': {'total': 10, 'correct': 10}, 'units': {'total': 10, 'correct': 10}, 'multi_step': {'total': 10, 'correct': 10}, 'add': {'total': 10, 'correct': 10}}`

## Same GSM8K diagnostic recheck (not trained on)

- Dataset: `{'total': 50, 'correct': 0, 'solve_rate': 0.0, 'status_counts': {'abstained': 50}}`

## Gates

- curriculum_unique: `True`
- curriculum_independent_of_gsm8k: `True`
- exam_from_149b_excluded_from_training: `True`
- training_executed: `True`
- training_curve_written: `True`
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
