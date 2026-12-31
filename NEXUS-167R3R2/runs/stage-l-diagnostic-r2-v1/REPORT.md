# NEXUS-167R3R2 — STAGE_L_MASTERY_NOT_REACHED_DIAGNOSTIC_COMPLETE

Production promotion — none.
167R3 Stage-L-only diagnostic: ONLY litere/ortografie; NO Stage W/P/C. Stable all-position single-mask evaluation, bootstrap CI/SE, unigram/bigram baselines, masked64/masked128/full-recon arms, statistically grounded rollback + LR halving; mastery threshold 0.40 unchanged; promotion NONE.

protocol_gates_all_true — `True`
capability_result — `FAIL` (diagnostic only; not a promotion PASS)
provenance_status — `VERIFIED`
promotion — `NONE`.

## Stage L only — hard boundary

- Stage W/P/C code is not present/executed in NEXUS-167R3; `downstream_stages_executed=False` regardless of accuracy.
- mastery threshold `0.4`; best arm `masked_bgru128`; best stable accuracy `0.3525065963060686`; mastery `False`

## Baselines (held-out real word types, all positions)

- `{'unigram': {'total_positions': 1895, 'correct': 240, 'accuracy': 0.1266490765171504, 'most_frequent_char': 'e'}, 'context_bigram': {'total_positions': 1895, 'correct': 573, 'accuracy': 0.30237467018469655, 'context_coverage': 0.9947229551451188, 'unique_contexts': 563}, 'train_word_types': 2819, 'heldout_word_types': 319}`

## Arms (train-only real word types, heldout all-position eval)

- `masked_bgru64` (masked_positions, emb=32, hidden=64): stable acc `0.32770448548812664` (SE `0.012812754705941206`, 95% CI `0.30387029288702927`–`0.3531540847983454`, 621/1895 positions); legacy single-mask acc `0.3125`; best step `800`, rollbacks `0`, LR halvings `0`, legacy-would-rollback `3`
- `masked_bgru128` (masked_positions, emb=64, hidden=128): stable acc `0.3525065963060686` (SE `0.013288109215436624`, 95% CI `0.3245566899516389`–`0.3782188841201717`, 668/1895 positions); legacy single-mask acc `0.35546875`; best step `700`, rollbacks `0`, LR halvings `0`, legacy-would-rollback `0`
- `full_recon_bgru64` (full_recon, emb=32, hidden=64): stable acc `0.3150395778364116` (SE `0.013063965582802895`, 95% CI `0.2898089171974522`–`0.3403225806451613`, 597/1895 positions); legacy single-mask acc `0.29296875`; best step `700`, rollbacks `0`, LR halvings `0`, legacy-would-rollback `0`

## Best-arm position strata

- `{'first': {'total': 319, 'correct': 62, 'accuracy': 0.19435736677115986}, 'middle': {'total': 1261, 'correct': 466, 'accuracy': 0.3695479777954005}, 'last': {'total': 315, 'correct': 140, 'accuracy': 0.4444444444444444}, 'single': {'total': 4, 'correct': 1, 'accuracy': 0.25}}`

## Rollback / metric audit

- old metric `legacy_single_mask_accuracy` (one hash position on 256 words) vs stable all-position metric on same best checkpoint: legacy `0.35546875` vs stable `0.3525065963060686`
- stable rollback tolerance = max(0.02, 2*SE); legacy ±0.01 would-trigger count across arms: `[3, 0, 0]`

## Checks

- selfcheck: `True`
- license_acknowledged: `True`
- source_corpus_present: `True`
- source_license_present: `True`
- corpus_valid_rows_ge_1: `True`
- splits_unique: `True`
- splits_disjoint: `True`
- no_exposed50_overlap_in_splits: `True`
- word_type_split_valid: `True`
- baselines_reported: `True`
- arms_executed: `True`
- stable_all_positions_eval: `True`
- rollback_audit_reported: `True`
- no_downstream_stages_in_version: `True`
- no_stage_w_p_c_executed: `True`
- official_gsm8k_test_not_accessed: `True`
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

- Stage-L diagnostic only on real train word types (2819/319 split style; no dev/sealed question text used). Mastery threshold 0.40 unchanged; failure does not relax it and does not proceed to Stage W.
- Word types are real words from ASDiv/MAWPS train; held-out word types are validation within the training corpus, not a new benchmark. No raw question text stored; no external LLM; official GSM8K test untouched; promotion NONE.
- If 0.40 remains above achievable single-mask accuracy, the objective/metric itself must be redefined before any progression; do not lower the threshold just to continue.
