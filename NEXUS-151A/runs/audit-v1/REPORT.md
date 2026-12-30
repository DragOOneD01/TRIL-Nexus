# NEXUS-151A — read-only audit of NEXUS-151

No training, inference, weight, threshold or core change performed.
Source run: `F:\Project Wall-E\components\TRIL-Nexus\NEXUS-151\runs\slot-v1`

## Audit verdict

- NEXUS-151 accepted 30/50 GSM8K diagnostic cases: **1 correct, 29 wrong**.
- All 30 accepted cases passed the same structural certification predicates (covered structure, valid slots, >=2 distinct slots, fraction invariants, stepwise execution/native agreement, confidence >= threshold 0.8).
- Some cases used only a subset of question quantities (wrong: 20/29; correct: 1/1).
- Semantic role/entity/relation grounding is **not** checked by the 151 verifier; structural+executable validity was treated as answer validity.
- The single correct case is not evidence of semantic competence: its accepted program reused a covered five-quantity signature over a subset of the question quantities and happened to match the gold number.

## GSM8K answered-case audit

- Answered: 30; correct: 1; wrong: 29; abstained: 20.
- All answered structurally certified: `True`
- All answered confidence >= threshold: `True`
- Wrong accepted confidences: `{'count': 29, 'min': 0.8061532378196716, 'max': 0.9999948740005493, 'mean': 0.9582295520552273}`
- Correct accepted confidences: `{'count': 1, 'min': 0.9960421323776245, 'max': 0.9960421323776245, 'mean': 0.9960421323776245}`

### Wrong answer trace summary

- Signatures: `{'sub(mul(q,q),q)': 5, 'sub(mul(add(q,q),q),add(q,q))': 10, 'sub(q,frac_of(q,q,q))': 1, 'add(q,q)': 3, 'sub(q,q)': 8, 'div(q,q)': 1, 'add(mul(q,q),q)': 1}`
- Full per-case trace is in `wrong-answers-trace.json`.

### Single correct case trace

- Correct trace: `[{'id': 'diag-009', 'exact_match': True, 'status': 'verified_answer', 'detail': None, 'answer': 2, 'evaluator_gold': 2, 'confidence': 0.9960421323776245, 'confidence_at_or_above_threshold': True, 'predicted_tokens': ['sub', 'mul', 'add', 'q0', 'q1', 'q2', 'add', 'q3', 'q4'], 'extracted_quantities': ['4', '5', '2', '4', '12', '13', '4', '15', '11', '5', '9', '13', '5', '10', '11'], 'used_quantities': ['4', '5', '2', '4', '12'], 'unused_quantities': ['13', '4', '15', '11', '5', '9', '13', '5', '10', '11'], 'used_only_subset': True, 'verification_ok': True, 'signature_name': 'sub(mul(add(q,q),q),add(q,q))', 'signature_covered': True, 'referenced_slots': [0, 1, 2, 3, 4], 'verification_issues': [], 'planner_steps': 9, 'planner_operation_steps': 4, 'planner_recovered': False, 'planner_attempts': 1, 'certification_predicates': {'status_verified_answer': True, 'verification_ok': True, 'signature_covered': True, 'no_verification_issues': True, 'planner_steps_positive': True, 'confidence_above_threshold': True, 'semantic_role_binding_checked': False}}]`

## Confidence calibration audit

- threshold `0.8`; cap `0.8`; dev correct 5th percentile `0.9950984120368958`; dev accepted wrong `7`
- Dev accepted-wrong confidences: `[0.9986997842788696, 0.9018256068229675, 0.9894260168075562, 0.8432210087776184, 0.944456160068512, 0.9992901682853699, 0.9951602816581726]`
- Transfer wrong accepted confidences: `[0.9194737076759338, 0.9463457465171814, 0.887031614780426, 0.9385392665863037, 0.8509517908096313, 0.9964989423751831, 0.8786268830299377]`
- Raising/using a statistical confidence threshold alone does not validate semantic correspondence; it only changes coverage.

## Historical competence inventory actually invoked by 151 runtime

- Runtime calls: `({'hrl_binding_used': False, 'hrl_frontier_used': False, 'nexus141_145_action_category_discovery_used': False, 'associative_memory_used': False, 'epistemic_reasoning_runtime_used': False, 'historical_native_core_used_in_answer_verification': False, 'extended_exact_arithmetic_used': True, 'transparent_guard_conflict_and_quantity_extraction_used': True, 'structural_slot_verification_used': True, 'stepwise_planner_rollback_recovery_used': True, 'neural_char_to_slot_model_used': True, 'note': '151 runtime uses slotmodel151/slot_runtime151/quantities151 plus structural predicates; historical HRL/141-145/associative/epistemic/core modules appear only in run.py integrity gates and historical lineage hashes'},)`
- HRL Binding / HRL Frontier / NEXUS-141–145 discovery / associative memory / runtime epistemic reasoning / historical native core are not called in the per-answer certification path.
- Historical core/access/native retention are invoked only in `run.py` post-run integrity gates (lines `[690, 693, 697]`).

## Exact certification point

- slotmodel151.evaluate_rows_slot: guards -> char encode -> charmodel150.generate_candidates (beam)
- slot_runtime151.recover_and_execute: parse_slot_program -> verify_slot_program -> bind_slot_program -> execute_bound_stepwise (native agreement)
- slotmodel151.evaluate_rows_slot: accepted if outcome.ok and confidence >= threshold -> status=verified_answer
- verify_slot_program predicates: covered program signature, slot range, >=2 distinct slots, fraction invariants; no entity/role/relation semantic grounding predicate

## Exposed diagnostic warning

- The frozen 50-row GSM8K diagnostic has now been observed and analyzed repeatedly; it is no longer an unseen evaluation set. Use it only for regression analysis; future independent evaluation requires previously unobserved problems; official GSM8K test remains sealed until freeze.

## Checks

- no_weights_or_thresholds_modified: `True`
- all_answered_cases_structurally_accepted: `True`
- all_answered_confidence_above_threshold: `True`
- wrong_answers_were_not_semantic_binding_checked: `True`
- correct_case_exists: `True`
- wrong_case_count_recorded: `True`
- runtime_does_not_call_historical_core: `True`
- historical_core_only_in_run_gates: `True`
- exposed_diagnostic_noted: `True`

## Next-step implication

- Do not change weights, thresholds or core before an explicit semantic-grounding design/approval.
- A future version must separate structural validity from semantic justification (e.g., evidence/role binding audited through HRL/Frontier or transparently grounded binding), keep active evidence-gap abstention, and evaluate on previously unobserved independent problems while keeping the official GSM8K test sealed.
