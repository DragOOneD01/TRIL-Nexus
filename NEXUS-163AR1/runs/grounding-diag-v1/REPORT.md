# NEXUS-163AR1 — GROUNDING_DIAGNOSTIC_COMPLETE

Production promotion — none.
Diagnostic unde stăm: Arm A specificație structurată (graf de dovezi din curriculum → sinteză nativă 157A → J1–J8 → VM nativ) vs Arm B limbaj natural brut (model 162A frozen). Include error analysis 162A și audit catalog HRL 8 contracte; fără antrenament; promotion NONE.

protocol_gates_all_true — `True`
capability_result — `PARTIAL` (protocol success is not a capability PASS)
provenance_status — `VERIFIED`
promotion — `NONE`.

## Comparație directă pe aceleași rânduri reale

| set | total | single-op | Arm A spec structurată (corect/greșit/abț) | Arm B limbaj brut single-op (corect/greșit/abț) | Arm B raw top |
|---|---:|---:|---|---|---|
| dev | 233 | 152 | 233/0/0 (exact 1.0) | 76/13/63 (exact 0.5) | 102/152 (0.6710526315789473) |
| sealed | 271 | 176 | 271/0/0 (exact 1.0) | 73/21/82 (exact 0.4147727272727273) | 107/176 (0.6079545454545454) |

- **Sealed full raw 162A**: `{'total': 271, 'correct': 74, 'wrong': 28, 'active_abstentions': 169, 'passive_abstentions': 0, 'low_confidence_abstentions': 169, 'exact_accuracy': 0.2730627306273063, 'answered': 102, 'answered_accuracy': 0.7254901960784313, 'threshold': 0.9953581492106119, 'status_counts': {'abstained': 169, 'verified_answer': 102}, 'raw_top_executable': 271, 'raw_top_correct': 111, 'raw_top_accuracy': 0.4095940959409594, 'per_skill': {'sub': {'total': 86, 'correct': 28, 'wrong': 10, 'abstained': 48}, 'add': {'total': 67, 'correct': 24, 'wrong': 0, 'abstained': 43}, 'div': {'total': 55, 'correct': 9, 'wrong': 6, 'abstained': 40}, 'mul': {'total': 63, 'correct': 13, 'wrong': 12, 'abstained': 38}}}`
- **Exposed-50 raw 162A**: `{'total': 50, 'correct': 0, 'wrong': 3, 'active_abstentions': 47, 'passive_abstentions': 0, 'low_confidence_abstentions': 46, 'exact_accuracy': 0.0, 'answered': 3, 'answered_accuracy': 0.0, 'threshold': 0.9953581492106119, 'status_counts': {'abstained': 47, 'verified_answer': 3}, 'raw_top_executable': 49, 'raw_top_correct': 0, 'raw_top_accuracy': 0.0, 'per_skill': {'gsm8k_exposed_diagnostic': {'total': 50, 'correct': 0, 'wrong': 3, 'abstained': 47}}}`
- **SVAMP raw 162A**: `{'total': 1000, 'correct': 60, 'wrong': 211, 'active_abstentions': 729, 'passive_abstentions': 0, 'low_confidence_abstentions': 728, 'exact_accuracy': 0.06, 'answered': 271, 'answered_accuracy': 0.22140221402214022, 'threshold': 0.9953581492106119, 'status_counts': {'verified_answer': 271, 'abstained': 729}, 'raw_top_executable': 999, 'raw_top_correct': 169, 'raw_top_accuracy': 0.169, 'per_skill': {'Subtraction': {'total': 531, 'correct': 31, 'wrong': 112, 'abstained': 388}, 'Addition': {'total': 195, 'correct': 5, 'wrong': 46, 'abstained': 144}, 'Multiplication': {'total': 108, 'correct': 8, 'wrong': 15, 'abstained': 85}, 'Common-Division': {'total': 165, 'correct': 16, 'wrong': 38, 'abstained': 111}, 'Common-Divison': {'total': 1, 'correct': 0, 'wrong': 0, 'abstained': 1}}}`

## Error analysis 162A (raw single-op, unde a greșit)

- dev categories: `{'op_wrong': 26, 'accepted_wrong_total': 54, 'op_wrong+left_pointer_wrong+right_pointer_wrong+operands_swapped': 5, 'left_pointer_wrong+right_pointer_wrong+operands_swapped': 14, 'left_pointer_wrong+right_pointer_wrong': 2, 'op_wrong+left_pointer_wrong': 3, 'op_wrong+left_pointer_wrong+right_pointer_wrong': 1, 'left_pointer_wrong': 1, 'right_pointer_wrong': 2}`
- sealed categories: `{'op_wrong': 41, 'accepted_wrong_total': 73, 'right_pointer_wrong': 1, 'op_wrong+left_pointer_wrong+right_pointer_wrong+operands_swapped': 9, 'left_pointer_wrong+right_pointer_wrong+operands_swapped': 14, 'left_pointer_wrong': 2, 'op_wrong+left_pointer_wrong': 1, 'left_pointer_wrong+right_pointer_wrong': 2, 'op_wrong+left_pointer_wrong+right_pointer_wrong': 3}`

## Catalog HRL 8 contracte

- contracte detectate: `8` `['recall', 'soft_feedback', 'acquire_program', 'typed_binding', 'verify_repair', 'frontier', 'cost_vm', 'formal_vm']`
- rapoarte 144B/145B/146: `{'144B': {'present': True, 'status': 'DIAGNOSTIC', 'capability_result': None, 'provenance_status': None, 'hrl_calls_total': 78, 'planner_calls_total': 84, 'training_updates': 0}, '145B-R1': {'present': True, 'status': 'DIAGNOSTIC', 'capability_result': 'PASS', 'provenance_status': 'VERIFIED', 'hrl_calls_total': 332, 'planner_calls_total': 154, 'training_updates': 0}, '146R2': {'present': True, 'status': 'DIAGNOSTIC', 'capability_result': 'PASS', 'provenance_status': 'VERIFIED', 'hrl_calls_total': 968, 'planner_calls_total': 434, 'training_updates': 0}}`
- 162A a folosit doar 4 prototipuri de operație + 2 pointeri, fără planner-ul HRL cu 8 contracte/verify_repair/memorie; 163A nu pretinde că a testat bucla HRL completă.

## Checks

- selfcheck: `True`
- license_acknowledged: `True`
- source_corpus_present: `True`
- source_license_present: `True`
- corpus_valid_rows_ge_1: `True`
- splits_unique: `True`
- splits_disjoint: `True`
- no_exposed50_overlap_in_splits: `True`
- frozen_162a_checkpoint_integrity: `True`
- structured_spec_arm_executed: `True`
- structured_spec_correct_ge_1: `True`
- raw_language_arm_executed: `True`
- error_analysis_reported: `True`
- hrl_8_contracts_detected: `True`
- hrl_reports_present: `True`
- exposed50_regression_reported: `True`
- svamp_regression_reported: `True`
- no_training_performed: `True`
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

- Arm A primește specificația structurată (graf de dovezi din curriculum); Arm B primește doar textul brut. Nu e o comparație între două modele identice, ci separă capacitatea backend-ului simbolic/nativ de grounding-ul din limbaj.
- Arm B single-op e modelul 162A antrenat doar pe single-op; rândurile multi-step din sealed full nu sunt suportate de 162A și sunt raportate separat/full.
- SVAMP/exposed-50 sunt regresie observată; fără antrenament pe SVAMP/GSM8K; test oficial GSM8K sigilat; `promotion = NONE`; audit semantic uman în așteptare.
