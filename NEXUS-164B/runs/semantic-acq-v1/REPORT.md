# NEXUS-164B — SEMANTIC_COMPETENCY_PILOT_COMPLETE

Production promotion — none.
164B Semantic Competency Acquisition: extractor semantic token-level antrenat pe limbaj real ASDiv/MAWPS cu grafuri de dovezi silver derivate din ecuații (roluri used/distractor, relații cu direcție/operanzi/rezultate, obiectiv); graf prezis → sinteză nativă 157A → J1–J8 → VM nativ; fără antrenament pe SVAMP/GSM8K; fără LLM extern; promotion NONE.

protocol_gates_all_true — `True`
capability_result — `PARTIAL` (protocol success is not a capability PASS)
provenance_status — `VERIFIED`
promotion — `NONE`.

## Extraction metrics

- **dev**: `{'total': 233, 'schema_valid': 208, 'schema_valid_rate': 0.8927038626609443, 'extraction_exact': 154, 'extraction_exact_rate': 0.6609442060085837, 'roles_exact': 188, 'roles_exact_rate': 0.8068669527896996, 'relations_exact': 154, 'relations_exact_rate': 0.6609442060085837, 'goal_exact': 203, 'goal_exact_rate': 0.871244635193133, 'raw_executable_justified': 208, 'raw_answer_correct': 159}`
- **sealed**: `{'total': 271, 'schema_valid': 245, 'schema_valid_rate': 0.9040590405904059, 'extraction_exact': 163, 'extraction_exact_rate': 0.6014760147601476, 'roles_exact': 218, 'roles_exact_rate': 0.8044280442804428, 'relations_exact': 163, 'relations_exact_rate': 0.6014760147601476, 'goal_exact': 235, 'goal_exact_rate': 0.8671586715867159, 'raw_executable_justified': 245, 'raw_answer_correct': 174}`
- **exposed-50**: `{'total': 50, 'schema_valid': 22, 'schema_valid_rate': 0.44, 'extraction_exact': 0, 'extraction_exact_rate': 0.0, 'roles_exact': 0, 'roles_exact_rate': 0.0, 'relations_exact': 0, 'relations_exact_rate': 0.0, 'goal_exact': 0, 'goal_exact_rate': 0.0, 'raw_executable_justified': 21, 'raw_answer_correct': 0}`
- **SVAMP**: `{'total': 1000, 'schema_valid': 769, 'schema_valid_rate': 0.769, 'extraction_exact': 0, 'extraction_exact_rate': 0.0, 'roles_exact': 0, 'roles_exact_rate': 0.0, 'relations_exact': 0, 'relations_exact_rate': 0.0, 'goal_exact': 0, 'goal_exact_rate': 0.0, 'raw_executable_justified': 767, 'raw_answer_correct': 155}`

## End-to-end predicted graph → synthesis → J1-J8 → native VM

- **dev**: `{'total': 233, 'correct': 141, 'wrong': 24, 'active_abstentions': 68, 'passive_abstentions': 0, 'low_confidence_abstentions': 43, 'exact_accuracy': 0.6051502145922747, 'answered': 165, 'answered_accuracy': 0.8545454545454545, 'threshold': 0.9521701335906982, 'status_counts': {'abstained': 68, 'verified_answer': 165}, 'abstention_reasons': {'low_confidence': 43, 'schema_invalid': 25}}`
- **sealed**: `{'total': 271, 'correct': 139, 'wrong': 27, 'active_abstentions': 105, 'passive_abstentions': 0, 'low_confidence_abstentions': 79, 'exact_accuracy': 0.5129151291512916, 'answered': 166, 'answered_accuracy': 0.8373493975903614, 'threshold': 0.9521701335906982, 'status_counts': {'abstained': 105, 'verified_answer': 166}, 'abstention_reasons': {'low_confidence': 79, 'schema_invalid': 26}}`
- **exposed-50**: `{'total': 50, 'correct': 0, 'wrong': 5, 'active_abstentions': 45, 'passive_abstentions': 0, 'low_confidence_abstentions': 16, 'exact_accuracy': 0.0, 'answered': 5, 'answered_accuracy': 0.0, 'threshold': 0.9521701335906982, 'status_counts': {'verified_answer': 5, 'abstained': 45}, 'abstention_reasons': {'schema_invalid': 28, 'low_confidence': 16, 'evidence_or_synthesis_abstained': 1}}`
- **SVAMP**: `{'total': 1000, 'correct': 107, 'wrong': 351, 'active_abstentions': 542, 'passive_abstentions': 0, 'low_confidence_abstentions': 309, 'exact_accuracy': 0.107, 'answered': 458, 'answered_accuracy': 0.2336244541484716, 'threshold': 0.9521701335906982, 'status_counts': {'verified_answer': 458, 'abstained': 542}, 'abstention_reasons': {'low_confidence': 309, 'schema_invalid': 231, 'evidence_or_synthesis_abstained': 2}}`
- **Calibrare dev (precision target 0.85)**: `{'target_min_precision': 0.85, 'dev_total': 233, 'dev_candidates': 208, 'dev_correct_candidates': 159, 'dev_wrong_candidates': 49, 'gold_used_for_calibration': True, 'calibration_scope': 'curriculum dev selection only', 'threshold': 0.9521701335906982, 'policy': 'maximize dev accepted correct subject to accepted precision >= target_min_precision; ties prefer fewer wrong then higher threshold', 'dev_accepted_correct': 141, 'dev_accepted_wrong': 24, 'dev_precision': 0.8545454545454545, 'dev_recall': 0.8867924528301887, 'dev_f1': 0.8703703703703703, 'dev_correct_coverage': 0.6051502145922747}`

## Training logs complete

| pas | lr | train_loss | dev_exact | dev_loss | stopped |
|---:|---:|---:|---:|---:|:---:|
| 250 | 0.000667 | 1.1448 | 0.2446 | 0.2663 | false |
| 500 | 0.000796 | 0.5401 | 0.5408 | 0.1603 | false |
| 750 | 0.000782 | 0.4809 | 0.6309 | 0.1482 | false |
| 1000 | 0.000758 | 0.4532 | 0.6223 | 0.1692 | false |
| 1250 | 0.000723 | 0.4345 | 0.6352 | 0.1809 | false |
| 1500 | 0.000680 | 0.4240 | 0.6137 | 0.1938 | false |
| 1750 | 0.000629 | 0.4192 | 0.6223 | 0.1798 | false |
| 2000 | 0.000571 | 0.4106 | 0.6395 | 0.1795 | false |
| 2250 | 0.000509 | 0.4071 | 0.6180 | 0.1970 | false |
| 2500 | 0.000445 | 0.4023 | 0.6395 | 0.1826 | false |
| 2750 | 0.000379 | 0.3989 | 0.6266 | 0.1929 | false |
| 3000 | 0.000313 | 0.3949 | 0.6567 | 0.1847 | false |
| 3250 | 0.000251 | 0.3931 | 0.6266 | 0.1991 | false |
| 3500 | 0.000192 | 0.3922 | 0.6309 | 0.2057 | false |
| 3750 | 0.000140 | 0.3901 | 0.6481 | 0.1899 | false |
| 4000 | 0.000095 | 0.3892 | 0.6609 | 0.1852 | false |
| 4250 | 0.000059 | 0.3879 | 0.6609 | 0.1866 | false |
| 4500 | 0.000032 | 0.3877 | 0.6438 | 0.1937 | false |
| 4750 | 0.000016 | 0.3872 | 0.6524 | 0.1941 | false |
| 5000 | 0.000010 | 0.3869 | 0.6395 | 0.1919 | false |

- Parameters: `3202600`; token vocab `3200`; evidence vocab `40`
- Early stop: `{'metric': 'dev_evidence_exact', 'target_score': 1.0, 'patience': 6, 'min_steps': 500, 'configured_steps': 5000, 'observed_evaluations': 20, 'best_step': 4000, 'best_score': 0.6609442060085837, 'best_loss': 0.18516820004057988, 'stopped_early': False, 'stop_step': None, 'stop_reason': None, 'steps_saved': 0}`
- Checkpoint: `F:\Project Wall-E\components\TRIL-Nexus\NEXUS-164B\runs\semantic-acq-v1\models\evidence164b.pt` sha256 `d88b840f7bad51d70dcb1b10f57a9a0aaee6e8bba6fe9f6b5bd9576fae25465f`

## Checks

- selfcheck: `True`
- license_acknowledged: `True`
- source_corpus_present: `True`
- source_license_present: `True`
- corpus_valid_rows_ge_1: `True`
- splits_unique: `True`
- splits_disjoint: `True`
- no_exposed50_overlap_in_splits: `True`
- curriculum_evidence_validated_all_splits: `True`
- training_executed: `True`
- training_loss_decreased: `True`
- training_curve_written: `True`
- checkpoint_sha_written: `True`
- dev_extraction_reported: `True`
- sealed_extraction_reported: `True`
- dev_end2end_reported: `True`
- sealed_end2end_reported: `True`
- confidence_calibration_reported: `True`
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

- Silver labels sunt derivate din ecuații pe enunțuri reale (roluri only used/distractor; relații/operanzi/rezultate/obiectiv), nu adnotări semantice umane generale pentru entități/proprietăți/evenimente/stări; nu pretindem competență semantică generală.
- 157A synthesis + 152B J1-J8 verifică consistența cu graful prezis și execuția nativă; dacă graful prezis e greșit, sistemul poate accepta o interpretare coerentă dar falsă.
- SVAMP/exposed-50 sunt regresie observată, nu antrenament/selecție; test oficial GSM8K sigilat; `promotion = NONE`; audit semantic uman în așteptare.
