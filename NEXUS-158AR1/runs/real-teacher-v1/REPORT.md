# NEXUS-158AR1 — PRE_RENE_REAL_TEACHER_PILOT

Production promotion — none.
Revenire la linia pre-René direct slot-program + limbaj real al profesorilor (ASDiv/MAWPS train); split salted nou NEXUS-158A; calibrare pe precizie dev; fără SVAMP în antrenament; fără GSM8K test; fără LLM extern; promotion NONE.

protocol_gates_all_true — `True`
capability_result — `PARTIAL` (protocol success is not a capability PASS)
provenance_status — `VERIFIED`
promotion — `NONE`.

## Audit distribuție profesor real vs curriculum nostru

- OOV SVAMP față de vocabularul train real: `0.022424618781480714`
- OOV sintetic față de vocabularul train real: `0.09118486795146324`
- Lungime medie cuvinte: sintetic `19.19178082191781`, real `25.825563325563326`, SVAMP `28.986`
- Acoperire semnături 151 pe rânduri reale: `0.6616161616161617` (1703/2574)
- Distribuție operații real: `{'mul': 488, 'add': 708, 'sub': 897, 'div': 481}`
- Top cuvinte distinctive SVAMP vs sintetic: `[{'word': 'the', 'svamp_count': 1358, 'real_count': 2808, 'synthetic_count': 585, 'score': 0.9573150684931508}, {'word': 'he', 'svamp_count': 634, 'real_count': 1086, 'synthetic_count': 0, 'score': 0.634}, {'word': 'of', 'svamp_count': 841, 'real_count': 1702, 'synthetic_count': 326, 'score': 0.6177123287671232}, {'word': 'to', 'svamp_count': 499, 'real_count': 1303, 'synthetic_count': 0, 'score': 0.499}, {'word': 'did', 'svamp_count': 492, 'real_count': 879, 'synthetic_count': 0, 'score': 0.492}, {'word': 'and', 'svamp_count': 890, 'real_count': 1461, 'synthetic_count': 606, 'score': 0.47493150684931507}, {'word': 'had', 'svamp_count': 371, 'real_count': 789, 'synthetic_count': 0, 'score': 0.371}, {'word': 'she', 'svamp_count': 371, 'real_count': 1047, 'synthetic_count': 0, 'score': 0.371}, {'word': 'more', 'svamp_count': 507, 'real_count': 437, 'synthetic_count': 199, 'score': 0.37069863013698634}, {'word': 'than', 'svamp_count': 394, 'real_count': 119, 'synthetic_count': 132, 'score': 0.3035890410958904}, {'word': 'if', 'svamp_count': 384, 'real_count': 1034, 'synthetic_count': 130, 'score': 0.294958904109589}, {'word': 'his', 'svamp_count': 243, 'real_count': 322, 'synthetic_count': 0, 'score': 0.243}, {'word': 'peaches', 'svamp_count': 173, 'real_count': 21, 'synthetic_count': 0, 'score': 0.173}, {'word': 'some', 'svamp_count': 157, 'real_count': 133, 'synthetic_count': 0, 'score': 0.157}, {'word': 'on', 'svamp_count': 370, 'real_count': 612, 'synthetic_count': 314, 'score': 0.15493150684931506}, {'word': 'were', 'svamp_count': 139, 'real_count': 436, 'synthetic_count': 0, 'score': 0.139}, {'word': 'day', 'svamp_count': 134, 'real_count': 132, 'synthetic_count': 0, 'score': 0.134}, {'word': 'her', 'svamp_count': 130, 'real_count': 529, 'synthetic_count': 0, 'score': 0.13}, {'word': 'pages', 'svamp_count': 116, 'real_count': 75, 'synthetic_count': 0, 'score': 0.116}, {'word': 'school', 'svamp_count': 116, 'real_count': 168, 'synthetic_count': 0, 'score': 0.116}]`

## Rezultate

- **Sealed real (salt NEXUS-158A)**: `{'total': 271, 'correct': 157, 'wrong': 32, 'active_abstentions': 82, 'passive_abstentions': 0, 'low_confidence_abstentions': 80, 'exact_accuracy': 0.5793357933579336, 'answered': 189, 'answered_accuracy': 0.8306878306878307, 'threshold': 0.91966313123703, 'status_counts': {'abstained': 82, 'verified_answer': 189}, 'raw_top_executable': 269, 'raw_top_correct': 187, 'raw_top_accuracy': 0.6900369003690037, 'raw_program_exact': 175, 'raw_program_exact_rate': 0.6457564575645757, 'per_skill': {'sub': {'total': 86, 'correct': 50, 'wrong': 8, 'abstained': 28}, 'add': {'total': 67, 'correct': 34, 'wrong': 10, 'abstained': 23}, 'div': {'total': 55, 'correct': 35, 'wrong': 6, 'abstained': 14}, 'mul': {'total': 63, 'correct': 38, 'wrong': 8, 'abstained': 17}}}`
- **Exposed-50 regression**: `{'total': 50, 'correct': 0, 'wrong': 11, 'active_abstentions': 39, 'passive_abstentions': 0, 'low_confidence_abstentions': 37, 'exact_accuracy': 0.0, 'answered': 11, 'answered_accuracy': 0.0, 'threshold': 0.91966313123703, 'status_counts': {'abstained': 39, 'verified_answer': 11}, 'raw_top_executable': 48, 'raw_top_correct': 1, 'raw_top_accuracy': 0.02, 'raw_program_exact': 0, 'raw_program_exact_rate': 0.0, 'per_skill': {'gsm8k_exposed_diagnostic': {'total': 50, 'correct': 0, 'wrong': 11, 'abstained': 39}}}`
- **SVAMP observed regression**: `{'total': 1000, 'correct': 123, 'wrong': 458, 'active_abstentions': 419, 'passive_abstentions': 0, 'low_confidence_abstentions': 395, 'exact_accuracy': 0.123, 'answered': 581, 'answered_accuracy': 0.2117039586919105, 'threshold': 0.91966313123703, 'status_counts': {'verified_answer': 581, 'abstained': 419}, 'raw_top_executable': 976, 'raw_top_correct': 181, 'raw_top_accuracy': 0.181, 'raw_program_exact': 0, 'raw_program_exact_rate': 0.0, 'per_skill': {'Subtraction': {'total': 531, 'correct': 62, 'wrong': 242, 'abstained': 227}, 'Addition': {'total': 195, 'correct': 22, 'wrong': 94, 'abstained': 79}, 'Multiplication': {'total': 108, 'correct': 16, 'wrong': 37, 'abstained': 55}, 'Common-Division': {'total': 165, 'correct': 23, 'wrong': 84, 'abstained': 58}, 'Common-Divison': {'total': 1, 'correct': 0, 'wrong': 1, 'abstained': 0}}}`
- **Calibrare dev (precision target 0.85)**: `{'target_min_precision': 0.85, 'dev_total': 233, 'dev_candidates': 230, 'dev_correct_candidates': 164, 'dev_wrong_candidates': 66, 'gold_used_for_calibration': True, 'calibration_scope': 'curriculum dev selection only', 'threshold': 0.91966313123703, 'policy': 'maximize dev accepted correct subject to accepted precision >= target_min_precision; ties prefer fewer wrong then higher threshold', 'dev_accepted_correct': 149, 'dev_accepted_wrong': 25, 'dev_precision': 0.8563218390804598, 'dev_recall': 0.9085365853658537, 'dev_f1': 0.8816568047337279, 'dev_correct_coverage': 0.6394849785407726}`

## Training (toate logurile)

| pas | lr | train_loss | dev_exact | dev_loss | stopped |
|---:|---:|---:|---:|---:|:---:|
| 250 | 0.000667 | 1.2542 | 0.4292 | 0.5302 | false |
| 500 | 0.000798 | 0.7265 | 0.6223 | 0.4281 | false |
| 750 | 0.000791 | 0.5996 | 0.6180 | 0.4100 | false |
| 1000 | 0.000779 | 0.5273 | 0.6009 | 0.4182 | false |
| 1250 | 0.000761 | 0.4918 | 0.6009 | 0.4559 | false |
| 1500 | 0.000739 | 0.4608 | 0.6223 | 0.4526 | false |
| 1750 | 0.000712 | 0.4428 | 0.6481 | 0.4749 | false |
| 2000 | 0.000681 | 0.4294 | 0.6524 | 0.4360 | false |
| 2250 | 0.000646 | 0.4119 | 0.6309 | 0.4812 | false |
| 2500 | 0.000608 | 0.4061 | 0.6824 | 0.4179 | false |
| 2750 | 0.000567 | 0.3966 | 0.6781 | 0.4269 | false |
| 3000 | 0.000524 | 0.3891 | 0.6652 | 0.4830 | false |
| 3250 | 0.000479 | 0.3827 | 0.6609 | 0.4694 | false |
| 3500 | 0.000433 | 0.3772 | 0.6395 | 0.4764 | false |
| 3750 | 0.000386 | 0.3725 | 0.6781 | 0.4591 | false |
| 4000 | 0.000340 | 0.3665 | 0.6867 | 0.4638 | false |
| 4250 | 0.000295 | 0.3653 | 0.6910 | 0.4583 | false |
| 4500 | 0.000252 | 0.3626 | 0.6695 | 0.4628 | false |
| 4750 | 0.000210 | 0.3613 | 0.6609 | 0.4593 | false |
| 5000 | 0.000171 | 0.3583 | 0.6824 | 0.4408 | false |
| 5250 | 0.000136 | 0.3565 | 0.6738 | 0.4489 | false |
| 5500 | 0.000104 | 0.3547 | 0.6738 | 0.4484 | false |
| 5750 | 0.000076 | 0.3546 | 0.6867 | 0.4521 | true |

- Parameters: `3195285`; token vocab `3200`; slot vocab `21`
- Early stop: `{'metric': 'dev_exact', 'target_score': 1.0, 'patience': 6, 'min_steps': 500, 'configured_steps': 7000, 'observed_evaluations': 23, 'best_step': 4250, 'best_score': 0.6909871244635193, 'best_loss': 0.45827425089005236, 'stopped_early': True, 'stop_step': 5750, 'stop_reason': 'dev_exact no improvement for 6 evals', 'steps_saved': 1250}`
- Checkpoint: `F:\Project Wall-E\components\TRIL-Nexus\NEXUS-158AR1\runs\real-teacher-v1\models\token158a.pt` sha256 `2ca525aa10cb3150e7f36ccb154458705857c376eb1575ed862042c089b73b81`

## Gates

- audit_selfcheck: `True`
- audit_reported: `True`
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
- no_colab_or_cloud: `True`
- lineage_checkpoints_unchanged: `True`
- historical_core_unchanged: `True`
- checkpoint_integrity: `True`
- native_access_regressions: `True`
- native_retention: `True`
- no_promotion: `True`

## Limits

- SVAMP a fost folosit doar pentru audit/regresie observată, nu pentru antrenament sau selecție; profesorul este corpusul real ASDiv/MAWPS train (license ack).
- Noul split salted este held-out intern din corpusul aprobat, nu benchmark extern; rândurile pot fi fost folosite în alte splituri anterioare, dar modelul 158A e antrenat de la zero și nu vede sealed-ul.
- `capability_result = PARTIAL/FAIL`; gate-urile True sunt protocol/integritate; `promotion = NONE`; audit semantic uman în așteptare.
