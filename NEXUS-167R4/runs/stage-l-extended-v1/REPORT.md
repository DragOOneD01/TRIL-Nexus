# NEXUS-167R4 — STAGE_L_MASTERY_PASS

Production promotion — none.
167R4 Stage-L-only extended capacity/training diagnostic: ONLY litere/ortografie; NO Stage W/P/C; 2500 steps/arm; stable all-position single-mask eval + bootstrap CI/SE; unigram/bigram baselines; bgru128_long / bgru256_long / bgru256_single; statistically grounded rollback; mastery threshold 0.40 unchanged; promotion NONE.

protocol_gates_all_true — `True`
capability_result — `PARTIAL` (diagnostic only; not a promotion PASS)
provenance_status — `VERIFIED`
promotion — `NONE`.

## Stage L only — hard boundary

- No Stage W/P/C exists/executes in NEXUS-167R4.
- mastery threshold `0.4`; best arm `bgru256_long`; best stable accuracy `0.43852242744063324`; mastery `True`

## Baselines (held-out real word types, all positions)

- `{'unigram': {'total_positions': 1895, 'correct': 240, 'accuracy': 0.1266490765171504, 'most_frequent_char': 'e'}, 'context_bigram': {'total_positions': 1895, 'correct': 573, 'accuracy': 0.30237467018469655, 'context_coverage': 0.9947229551451188, 'unique_contexts': 563}, 'train_word_types': 2819, 'heldout_word_types': 319}`

## Arms (2500 steps/arm, train-only real word types)

- `bgru128_long` (masked_positions, emb=64, hidden=128, layers=1): stable acc `0.4021108179419525` (SE `0.014617667599486172`, 95% CI `0.3719758064516129`–`0.4318779589689637`, 762/1895); legacy `0.40234375`; best step `2300`, rollbacks `0`, LR halvings `0`, legacy-would-rollback `4`
- `bgru256_long` (masked_positions, emb=128, hidden=256, layers=1): stable acc `0.43852242744063324` (SE `0.01477109300093336`, 95% CI `0.40943193997856375`–`0.46732365145228216`, 831/1895); legacy `0.3984375`; best step `2500`, rollbacks `1`, LR halvings `1`, legacy-would-rollback `7`
- `bgru256_single` (single_mask_positions, emb=128, hidden=256, layers=1): stable acc `0.43324538258575196` (SE `0.015364949576484349`, 95% CI `0.4035275253874933`–`0.46161772282328695`, 821/1895); legacy `0.38671875`; best step `2200`, rollbacks `0`, LR halvings `0`, legacy-would-rollback `6`

## Best-arm position strata

- `{'first': {'total': 319, 'correct': 85, 'accuracy': 0.2664576802507837}, 'middle': {'total': 1261, 'correct': 588, 'accuracy': 0.4662965900079302}, 'last': {'total': 315, 'correct': 158, 'accuracy': 0.5015873015873016}, 'single': {'total': 4, 'correct': 0, 'accuracy': 0.0}}`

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

- Stage-L-only diagnostic on real ASDiv/MAWPS train word types; held-out word types are validation within train (2819/319 style), not dev/sealed question text. Threshold 0.40 unchanged; failure does not proceed to Stage W.
- Stable metric is single-character exact top-1 over all positions; first-letter accuracy is inherently harder (R3R2 strata first 0.194 vs last 0.444). If extended capacity still cannot reach 0.40, the objective/metric must be re-examined in a new Stage-L-only version; never lower the threshold just to continue.
- No external LLM/Colab/cloud; official GSM8K test untouched; promotion NONE.
