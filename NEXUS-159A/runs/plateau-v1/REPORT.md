# NEXUS-159A — DIAGNOSTIC_COMPLETE

Production promotion — none.
Diagnostic plafon ~70%: capacitate mică vs mare vs augmentare lexicală din enunțuri reale; train exact vs dev exact; split 158A; sealed/SVAMP observate; fără antrenament pe SVAMP/GSM8K; fără LLM extern; promotion NONE.

protocol_gates_all_true — `True`
capability_result — `PARTIAL` (protocol success is not a capability PASS)
provenance_status — `VERIFIED`
promotion — `NONE`.

## Sumar arme

| armă | params | train_rows | best_dev | train_exact_full | sealed (C/W/A) | SVAMP (C/W/A) | exposed-50 (C/W/A) |
|---|---:|---:|---:|---:|---|---|---|
| small_plain | 709845 | 2070 | 0.6781 | 0.9671 | 155/27/89 | 90/345/565 | 0/6/44 |
| large_plain | 3195285 | 2070 | 0.6738 | 0.9836 | 155/30/86 | 119/463/418 | 0/15/35 |
| large_aug | 3195285 | 4140 | 0.7039 | 0.9739 | 164/29/78 | 119/397/484 | 0/8/42 |

## Calibrare dev-only

- **small_plain**: `{'target_min_precision': 0.85, 'dev_total': 233, 'dev_candidates': 230, 'dev_correct_candidates': 162, 'dev_wrong_candidates': 68, 'gold_used_for_calibration': True, 'calibration_scope': 'curriculum dev selection only', 'threshold': 0.900640070438385, 'policy': 'maximize dev accepted correct subject to accepted precision >= target_min_precision; ties prefer fewer wrong then higher threshold', 'dev_accepted_correct': 147, 'dev_accepted_wrong': 25, 'dev_precision': 0.8546511627906976, 'dev_recall': 0.9074074074074074, 'dev_f1': 0.8802395209580838, 'dev_correct_coverage': 0.630901287553648}`
- **large_plain**: `{'target_min_precision': 0.85, 'dev_total': 233, 'dev_candidates': 222, 'dev_correct_candidates': 162, 'dev_wrong_candidates': 60, 'gold_used_for_calibration': True, 'calibration_scope': 'curriculum dev selection only', 'threshold': 0.9056217074394226, 'policy': 'maximize dev accepted correct subject to accepted precision >= target_min_precision; ties prefer fewer wrong then higher threshold', 'dev_accepted_correct': 143, 'dev_accepted_wrong': 25, 'dev_precision': 0.8511904761904762, 'dev_recall': 0.8827160493827161, 'dev_f1': 0.8666666666666667, 'dev_correct_coverage': 0.6137339055793991}`
- **large_aug**: `{'target_min_precision': 0.85, 'dev_total': 233, 'dev_candidates': 228, 'dev_correct_candidates': 169, 'dev_wrong_candidates': 59, 'gold_used_for_calibration': True, 'calibration_scope': 'curriculum dev selection only', 'threshold': 0.9037035703659058, 'policy': 'maximize dev accepted correct subject to accepted precision >= target_min_precision; ties prefer fewer wrong then higher threshold', 'dev_accepted_correct': 150, 'dev_accepted_wrong': 26, 'dev_precision': 0.8522727272727273, 'dev_recall': 0.8875739644970414, 'dev_f1': 0.8695652173913043, 'dev_correct_coverage': 0.6437768240343348}`

## Training logs complete (toate armele)

### small_plain

Checkpoint: `F:\Project Wall-E\components\TRIL-Nexus\NEXUS-159A\runs\plateau-v1\arms\small_plain\models\small_plain.pt` sha256 `0fdccdc49479b09553895bf1f22594b22d400be1aea0cc590089de2960d86476`
Early stop: `{'metric': 'dev_exact', 'target_score': 1.0, 'patience': 5, 'min_steps': 500, 'configured_steps': 5000, 'observed_evaluations': 16, 'best_step': 2750, 'best_score': 0.6781115879828327, 'best_loss': 0.34833555761325, 'stopped_early': True, 'stop_step': 4000, 'stop_reason': 'dev_exact no improvement for 5 evals', 'steps_saved': 1000}`
Train exact full (original train rows): `0.9671` (2002/2070)

| pas | lr | train_loss | train_exact_sample | dev_exact | dev_loss | stopped |
|---:|---:|---:|---:|---:|---:|:---:|
| 250 | 0.000667 | 1.5217 | 0.4492 | 0.3863 | 0.6017 | false |
| 500 | 0.000796 | 0.8325 | 0.7148 | 0.5279 | 0.4535 | false |
| 750 | 0.000782 | 0.6945 | 0.8477 | 0.6352 | 0.3815 | false |
| 1000 | 0.000758 | 0.6259 | 0.8750 | 0.6352 | 0.3814 | false |
| 1250 | 0.000723 | 0.5843 | 0.9023 | 0.6352 | 0.3825 | false |
| 1500 | 0.000680 | 0.5413 | 0.9023 | 0.6481 | 0.3666 | false |
| 1750 | 0.000629 | 0.5172 | 0.9375 | 0.6524 | 0.3555 | false |
| 2000 | 0.000571 | 0.4987 | 0.9648 | 0.6652 | 0.3754 | false |
| 2250 | 0.000509 | 0.4791 | 0.9531 | 0.6481 | 0.3673 | false |
| 2500 | 0.000445 | 0.4653 | 0.9609 | 0.6652 | 0.3589 | false |
| 2750 | 0.000379 | 0.4562 | 0.9492 | 0.6781 | 0.3483 | false |
| 3000 | 0.000313 | 0.4451 | 0.9492 | 0.6738 | 0.3758 | false |
| 3250 | 0.000251 | 0.4383 | 0.9531 | 0.6609 | 0.3778 | false |
| 3500 | 0.000192 | 0.4311 | 0.9531 | 0.6609 | 0.3722 | false |
| 3750 | 0.000140 | 0.4279 | 0.9609 | 0.6695 | 0.3699 | false |
| 4000 | 0.000095 | 0.4257 | 0.9688 | 0.6695 | 0.3702 | true |

### large_plain

Checkpoint: `F:\Project Wall-E\components\TRIL-Nexus\NEXUS-159A\runs\plateau-v1\arms\large_plain\models\large_plain.pt` sha256 `2cc045f49808754f069f2e766e661b7be75d20bb6141986d0c0b4ae2cdb0f124`
Early stop: `{'metric': 'dev_exact', 'target_score': 1.0, 'patience': 5, 'min_steps': 500, 'configured_steps': 5000, 'observed_evaluations': 20, 'best_step': 3750, 'best_score': 0.6738197424892703, 'best_loss': 0.4488495447604953, 'stopped_early': True, 'stop_step': 5000, 'stop_reason': 'dev_exact no improvement for 5 evals', 'steps_saved': 0}`
Train exact full (original train rows): `0.9836` (2036/2070)

| pas | lr | train_loss | train_exact_sample | dev_exact | dev_loss | stopped |
|---:|---:|---:|---:|---:|---:|:---:|
| 250 | 0.000667 | 1.1978 | 0.5547 | 0.4378 | 0.5734 | false |
| 500 | 0.000796 | 0.7251 | 0.8281 | 0.5751 | 0.4730 | false |
| 750 | 0.000782 | 0.5896 | 0.8828 | 0.6524 | 0.4098 | false |
| 1000 | 0.000758 | 0.5274 | 0.9258 | 0.6094 | 0.4793 | false |
| 1250 | 0.000723 | 0.4875 | 0.9258 | 0.6352 | 0.4303 | false |
| 1500 | 0.000680 | 0.4536 | 0.9492 | 0.6609 | 0.4349 | false |
| 1750 | 0.000629 | 0.4331 | 0.9648 | 0.6223 | 0.4675 | false |
| 2000 | 0.000571 | 0.4169 | 0.9727 | 0.6309 | 0.5104 | false |
| 2250 | 0.000509 | 0.4047 | 0.9688 | 0.6609 | 0.4614 | false |
| 2500 | 0.000445 | 0.3926 | 0.9727 | 0.6652 | 0.4670 | false |
| 2750 | 0.000379 | 0.3837 | 0.9648 | 0.6652 | 0.4615 | false |
| 3000 | 0.000313 | 0.3776 | 0.9688 | 0.6695 | 0.4425 | false |
| 3250 | 0.000251 | 0.3713 | 0.9648 | 0.6567 | 0.4537 | false |
| 3500 | 0.000192 | 0.3666 | 0.9844 | 0.6481 | 0.4558 | false |
| 3750 | 0.000140 | 0.3630 | 0.9727 | 0.6738 | 0.4488 | false |
| 4000 | 0.000095 | 0.3622 | 0.9844 | 0.6738 | 0.4512 | false |
| 4250 | 0.000059 | 0.3614 | 0.9844 | 0.6567 | 0.4621 | false |
| 4500 | 0.000032 | 0.3589 | 0.9844 | 0.6738 | 0.4521 | false |
| 4750 | 0.000016 | 0.3572 | 0.9844 | 0.6652 | 0.4551 | false |
| 5000 | 0.000010 | 0.3583 | 0.9844 | 0.6738 | 0.4522 | true |

### large_aug

Checkpoint: `F:\Project Wall-E\components\TRIL-Nexus\NEXUS-159A\runs\plateau-v1\arms\large_aug\models\large_aug.pt` sha256 `251849134623b4fadcb9c113aeecc8073741bdfb85e593424a0149685800feba`
Early stop: `{'metric': 'dev_exact', 'target_score': 1.0, 'patience': 5, 'min_steps': 500, 'configured_steps': 5000, 'observed_evaluations': 19, 'best_step': 3500, 'best_score': 0.703862660944206, 'best_loss': 0.39628891077676043, 'stopped_early': True, 'stop_step': 4750, 'stop_reason': 'dev_exact no improvement for 5 evals', 'steps_saved': 250}`
Train exact full (original train rows): `0.9739` (2016/2070)

| pas | lr | train_loss | train_exact_sample | dev_exact | dev_loss | stopped |
|---:|---:|---:|---:|---:|---:|:---:|
| 250 | 0.000667 | 1.2431 | 0.3867 | 0.3519 | 0.5979 | false |
| 500 | 0.000796 | 0.8337 | 0.6953 | 0.5021 | 0.4980 | false |
| 750 | 0.000782 | 0.7068 | 0.7891 | 0.5880 | 0.4697 | false |
| 1000 | 0.000758 | 0.6349 | 0.8867 | 0.6352 | 0.3943 | false |
| 1250 | 0.000723 | 0.5928 | 0.8945 | 0.6266 | 0.4005 | false |
| 1500 | 0.000680 | 0.5466 | 0.9180 | 0.6094 | 0.4052 | false |
| 1750 | 0.000629 | 0.5182 | 0.9297 | 0.6395 | 0.4121 | false |
| 2000 | 0.000571 | 0.4968 | 0.9492 | 0.6781 | 0.3982 | false |
| 2250 | 0.000509 | 0.4721 | 0.9570 | 0.6695 | 0.3997 | false |
| 2500 | 0.000445 | 0.4477 | 0.9531 | 0.6910 | 0.3779 | false |
| 2750 | 0.000379 | 0.4325 | 0.9531 | 0.6910 | 0.3942 | false |
| 3000 | 0.000313 | 0.4155 | 0.9531 | 0.7039 | 0.4143 | false |
| 3250 | 0.000251 | 0.4089 | 0.9609 | 0.6867 | 0.4259 | false |
| 3500 | 0.000192 | 0.3980 | 0.9688 | 0.7039 | 0.3963 | false |
| 3750 | 0.000140 | 0.3879 | 0.9727 | 0.6953 | 0.4056 | false |
| 4000 | 0.000095 | 0.3855 | 0.9688 | 0.7039 | 0.4007 | false |
| 4250 | 0.000059 | 0.3819 | 0.9766 | 0.6953 | 0.4022 | false |
| 4500 | 0.000032 | 0.3771 | 0.9648 | 0.6996 | 0.4076 | false |
| 4750 | 0.000016 | 0.3757 | 0.9727 | 0.6953 | 0.4072 | true |

## Gates

- model_selfcheck: `True`
- calibration_selfcheck: `True`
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
- arms_executed: `True`
- training_logs_reported: `True`
- training_curves_written: `True`
- training_loss_decreased_all_arms: `True`
- checkpoint_sha_written: `True`
- confidence_calibration_reported: `True`
- train_vs_dev_diagnostic_reported: `True`
- sealed_regression_reported: `True`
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

- Splitul este același ca 158A (salt NEXUS-158A); sealed-ul a fost deja observat în 158A, deci aici e doar regresie comparativă, nu unseen.
- Augmentarea lexicală schimbă doar suprafața de tokenizare (cuvânt vs caractere, aceeași ortografie și același program țintă); nu adaugă șabloane noi și nu schimbă semantica.
- SVAMP/exposed-50 sunt diagnostic/regresie observată; fără antrenament pe SVAMP/GSM8K; test oficial GSM8K sigilat; `promotion = NONE`; audit semantic uman în așteptare.
