# NEXUS-166A-3 — PARTIAL_OR_FAILED

Production promotion — none.
166A-3 Native Cognitive Language Grounding generalization: template/phrasing coverage, temporal and action contrasts, explanation chains/conflicts, no-journal and prior-journal baselines, full association ablations, prototype geometry/lesions, cold reload; frozen 136R4 + HRL/VM; no training/LLM/third-party data; promotion NONE.

protocol_gates_all_true — `False`
capability_result — `PARTIAL` (protocol success is not a capability PASS)
provenance_status — `UNKNOWN`
promotion — `NONE`.

## Checkpoint / HRL

- checkpoint: `{'path': 'F:\\Project Wall-E\\components\\TRIL-Nexus\\NEXUS-136R4\\runs\\concept-acquisition-v1\\arms\\direct-frozen\\step-2048.pt', 'sha256': '32540e9f0e7ecb7336644cf808f3e90da38074f4f25f7576941a985d3c4b5ea9', 'step': 2048, 'arm': 'direct-frozen', 'hrl_mode': 'frozen', 'integrity': True}`
- HRL config frozen: `True`; HRL calls `521`; planner calls `224`

## Stages (acquisition + composition)

- stage checks all: `True` (16 stage readings)
- final category entries: `['dela', 'vrin', 'dral', 'luma']`

## Explanation acquisition / conflicts

- bound outcomes: `[{'id': 'kora', 'status': 'bound', 'target': 'red'}, {'id': 'bela', 'status': 'bound', 'target': 'cups'}, {'id': 'nira', 'status': 'bound', 'target': 'gets'}, {'id': 'sola', 'status': 'bound', 'target': 'red'}, {'id': 'virel', 'status': 'bound', 'target': 'red'}, {'id': 'fela', 'status': 'bound', 'target': 'cups'}, {'id': 'tavi', 'status': 'bound', 'target': 'gets'}, {'id': 'ruvo', 'status': 'bound', 'target': 'gets'}]`
- conflict outcomes: `[{'id': 'conflict-kora-blue', 'status': 'conflict', 'existing': 'red', 'proposed': 'blue'}, {'id': 'conflict-nira-loses', 'status': 'conflict', 'existing': 'gets', 'proposed': 'loses'}, {'id': 'conflict-tavi-receives', 'status': 'conflict', 'existing': 'gets', 'proposed': 'receives'}]`
- conflict journal unchanged: `True`
- bindings: `['kora', 'bela', 'nira', 'sola', 'virel', 'fela', 'tavi', 'ruvo']`

## Query checks

- overall: `{'total': 38, 'checks_true': 33, 'all_checks': False, 'positive_total': 35, 'positive_correct': 30, 'positive_answered': 30, 'expected_no_commitment_total': 3, 'no_commitment_ok': 3}`
- by category: `{'regression_166a2': {'total': 2, 'check_ok': 2, 'answer_correct': 2}, 'negative_retracted': {'total': 1, 'check_ok': 1, 'answer_correct': 0}, 'negative_unacquired': {'total': 1, 'check_ok': 1, 'answer_correct': 0}, 'template_current_have': {'total': 1, 'check_ok': 1, 'answer_correct': 1}, 'template_current_left': {'total': 1, 'check_ok': 1, 'answer_correct': 1}, 'template_initial_initially': {'total': 1, 'check_ok': 1, 'answer_correct': 1}, 'template_initial_start': {'total': 1, 'check_ok': 1, 'answer_correct': 1}, 'template_current_have_chain': {'total': 1, 'check_ok': 1, 'answer_correct': 1}, 'template_current_left_chain': {'total': 1, 'check_ok': 1, 'answer_correct': 1}, 'template_initial_initially_chain': {'total': 1, 'check_ok': 1, 'answer_correct': 1}, 'template_initial_start_chain': {'total': 1, 'check_ok': 1, 'answer_correct': 1}, 'explanation_chain': {'total': 3, 'check_ok': 3, 'answer_correct': 3}, 'conflict_retention': {'total': 3, 'check_ok': 3, 'answer_correct': 3}, 'counterfactual_owner': {'total': 2, 'check_ok': 0, 'answer_correct': 0}, 'counterfactual_attribute': {'total': 1, 'check_ok': 0, 'answer_correct': 0}, 'counterfactual_item': {'total': 2, 'check_ok': 0, 'answer_correct': 0}, 'regression_166a2_action': {'total': 2, 'check_ok': 2, 'answer_correct': 2}, 'template_action_add': {'total': 1, 'check_ok': 1, 'answer_correct': 1}, 'template_action_sub': {'total': 1, 'check_ok': 1, 'answer_correct': 1}, 'template_action_add_chain': {'total': 1, 'check_ok': 1, 'answer_correct': 1}, 'template_action_add_chain2': {'total': 1, 'check_ok': 1, 'answer_correct': 1}, 'temporal_action_contrast': {'total': 2, 'check_ok': 2, 'answer_correct': 2}, 'counterfactual_action_owner': {'total': 1, 'check_ok': 1, 'answer_correct': 1}, 'counterfactual_action_effect': {'total': 2, 'check_ok': 2, 'answer_correct': 2}, 'action_sequence_two': {'total': 2, 'check_ok': 2, 'answer_correct': 2}, 'action_sequence_three': {'total': 1, 'check_ok': 1, 'answer_correct': 1}, 'negative_unknown_action': {'total': 1, 'check_ok': 1, 'answer_correct': 0}}`
- checks: `{'r-dela-current': True, 'r-kora-bela': True, 'r-zora-no-commit': True, 'r-quen-no-commit': True, 't-current-have-luma-dela': True, 't-current-left-luma-dela': True, 't-initial-initially-luma-dela': True, 't-initial-start-luma-dela': True, 't2-current-have-virel-fela': True, 't2-current-left-virel-fela': True, 't2-initial-initially-virel-fela': True, 't2-initial-start-virel-fela': True, 'e-sola-current': True, 'e-virel-current': True, 'e-fela-current': True, 'e-conflict-kora-still-red': True, 'c-owner-bella': False, 'c-owner-nora': False, 'c-attr-red': False, 'c-item-boxes': False, 'c-mixed-virel-boxes': False, 'r-vrin-state': True, 'r-dral-state': True, 't-action-add-vrin': True, 't-action-sub-dral': True, 't-action-add-tavi': True, 't-action-add-ruvo': True, 't-initial-after-add': True, 't-initial-after-sub': True, 'c-action-owner': True, 'c-action-vrin-pair': True, 'c-action-dral-pair': True, 's-vrin-then-nira': True, 's-dral-then-tavi': True, 's-three-actions': True, 'n-conflict-nira-still-add': True, 'n-conflict-tavi-still-gets': True, 'n-unknown-flarg-action': True}`

## Contrast pairs

- `{'luma-current-vs-initial': {'first_probe': 't-current-have-luma-dela', 'second_probe': 't-initial-initially-luma-dela', 'first_answer': 9, 'second_answer': 7, 'expected_first': 9, 'expected_second': 7, 'ok': True}, 'luma-left-vs-start': {'first_probe': 't-current-left-luma-dela', 'second_probe': 't-initial-start-luma-dela', 'first_answer': 9, 'second_answer': 7, 'expected_first': 9, 'expected_second': 7, 'ok': True}, 'chain-current-vs-initial': {'first_probe': 't2-current-have-virel-fela', 'second_probe': 't2-initial-initially-virel-fela', 'first_answer': 4, 'second_answer': 5, 'expected_first': 4, 'expected_second': 5, 'ok': True}, 'chain-left-vs-start': {'first_probe': 't2-current-left-virel-fela', 'second_probe': 't2-initial-start-virel-fela', 'first_answer': 4, 'second_answer': 5, 'expected_first': 4, 'expected_second': 5, 'ok': True}, 'action-add-vs-sub': {'first_probe': 'c-action-vrin-pair', 'second_probe': 'c-action-dral-pair', 'first_answer': 13, 'second_answer': 7, 'expected_first': 13, 'expected_second': 7, 'ok': True}}`

## Baselines

- no journal: `{'total': 38, 'checks_true': 3, 'all_checks': False, 'positive_total': 35, 'positive_correct': 0, 'positive_answered': 0, 'expected_no_commitment_total': 3, 'no_commitment_ok': 3}`
- no-journal positive correct ids: `[]`
- prior 166A-2 journal: `{'total': 38, 'checks_true': 20, 'all_checks': False, 'positive_total': 35, 'positive_correct': 17, 'positive_answered': 17, 'expected_no_commitment_total': 3, 'no_commitment_ok': 3}`; old_checks_all=`False`; new_positive_fail_closed=`True`; new_positive_correct=`[]`; old_failures=`{'c-owner-bella': {'status': 'unresolved', 'answer_correct': False, 'check_ok': False}, 'c-owner-nora': {'status': 'unresolved', 'answer_correct': False, 'check_ok': False}, 'c-item-boxes': {'status': 'unresolved', 'answer_correct': False, 'check_ok': False}}`

## Causal ablations

- `dela`: affected_fail=`True` (17), retained_ok=`False` (21), retained_failures=`{'c-attr-red': {'status': 'unresolved', 'check_ok': False, 'answer_correct': False}, 'c-item-boxes': {'status': 'unresolved', 'check_ok': False, 'answer_correct': False}, 'c-mixed-virel-boxes': {'status': 'unresolved', 'check_ok': False, 'answer_correct': False}}`
- `vrin`: affected_fail=`True` (7), retained_ok=`False` (31), retained_failures=`{'c-owner-bella': {'status': 'unresolved', 'check_ok': False, 'answer_correct': False}, 'c-owner-nora': {'status': 'unresolved', 'check_ok': False, 'answer_correct': False}, 'c-attr-red': {'status': 'unresolved', 'check_ok': False, 'answer_correct': False}, 'c-item-boxes': {'status': 'unresolved', 'check_ok': False, 'answer_correct': False}, 'c-mixed-virel-boxes': {'status': 'unresolved', 'check_ok': False, 'answer_correct': False}}`
- `dral`: affected_fail=`True` (6), retained_ok=`False` (32), retained_failures=`{'c-owner-bella': {'status': 'unresolved', 'check_ok': False, 'answer_correct': False}, 'c-owner-nora': {'status': 'unresolved', 'check_ok': False, 'answer_correct': False}, 'c-attr-red': {'status': 'unresolved', 'check_ok': False, 'answer_correct': False}, 'c-item-boxes': {'status': 'unresolved', 'check_ok': False, 'answer_correct': False}, 'c-mixed-virel-boxes': {'status': 'unresolved', 'check_ok': False, 'answer_correct': False}}`
- `luma`: affected_fail=`True` (17), retained_ok=`False` (21), retained_failures=`{'c-attr-red': {'status': 'unresolved', 'check_ok': False, 'answer_correct': False}, 'c-item-boxes': {'status': 'unresolved', 'check_ok': False, 'answer_correct': False}, 'c-mixed-virel-boxes': {'status': 'unresolved', 'check_ok': False, 'answer_correct': False}}`
- `kora`: affected_fail=`True` (3), retained_ok=`False` (35), retained_failures=`{'c-owner-bella': {'status': 'unresolved', 'check_ok': False, 'answer_correct': False}, 'c-owner-nora': {'status': 'unresolved', 'check_ok': False, 'answer_correct': False}, 'c-attr-red': {'status': 'unresolved', 'check_ok': False, 'answer_correct': False}, 'c-mixed-virel-boxes': {'status': 'unresolved', 'check_ok': False, 'answer_correct': False}}`
- `bela`: affected_fail=`True` (1), retained_ok=`False` (37), retained_failures=`{'c-owner-bella': {'status': 'unresolved', 'check_ok': False, 'answer_correct': False}, 'c-owner-nora': {'status': 'unresolved', 'check_ok': False, 'answer_correct': False}, 'c-attr-red': {'status': 'unresolved', 'check_ok': False, 'answer_correct': False}, 'c-item-boxes': {'status': 'unresolved', 'check_ok': False, 'answer_correct': False}, 'c-mixed-virel-boxes': {'status': 'unresolved', 'check_ok': False, 'answer_correct': False}}`
- `nira`: affected_fail=`True` (2), retained_ok=`False` (36), retained_failures=`{'c-owner-bella': {'status': 'unresolved', 'check_ok': False, 'answer_correct': False}, 'c-owner-nora': {'status': 'unresolved', 'check_ok': False, 'answer_correct': False}, 'c-attr-red': {'status': 'unresolved', 'check_ok': False, 'answer_correct': False}, 'c-item-boxes': {'status': 'unresolved', 'check_ok': False, 'answer_correct': False}, 'c-mixed-virel-boxes': {'status': 'unresolved', 'check_ok': False, 'answer_correct': False}}`
- `sola`: affected_fail=`True` (1), retained_ok=`False` (37), retained_failures=`{'c-owner-bella': {'status': 'unresolved', 'check_ok': False, 'answer_correct': False}, 'c-owner-nora': {'status': 'unresolved', 'check_ok': False, 'answer_correct': False}, 'c-attr-red': {'status': 'unresolved', 'check_ok': False, 'answer_correct': False}, 'c-item-boxes': {'status': 'unresolved', 'check_ok': False, 'answer_correct': False}, 'c-mixed-virel-boxes': {'status': 'unresolved', 'check_ok': False, 'answer_correct': False}}`
- `virel`: affected_fail=`True` (11), retained_ok=`False` (27), retained_failures=`{'c-owner-bella': {'status': 'unresolved', 'check_ok': False, 'answer_correct': False}, 'c-owner-nora': {'status': 'unresolved', 'check_ok': False, 'answer_correct': False}, 'c-item-boxes': {'status': 'unresolved', 'check_ok': False, 'answer_correct': False}}`
- `fela`: affected_fail=`True` (10), retained_ok=`False` (28), retained_failures=`{'c-owner-bella': {'status': 'unresolved', 'check_ok': False, 'answer_correct': False}, 'c-owner-nora': {'status': 'unresolved', 'check_ok': False, 'answer_correct': False}, 'c-item-boxes': {'status': 'unresolved', 'check_ok': False, 'answer_correct': False}, 'c-mixed-virel-boxes': {'status': 'unresolved', 'check_ok': False, 'answer_correct': False}}`
- `tavi`: affected_fail=`True` (3), retained_ok=`False` (35), retained_failures=`{'c-owner-bella': {'status': 'unresolved', 'check_ok': False, 'answer_correct': False}, 'c-owner-nora': {'status': 'unresolved', 'check_ok': False, 'answer_correct': False}, 'c-attr-red': {'status': 'unresolved', 'check_ok': False, 'answer_correct': False}, 'c-item-boxes': {'status': 'unresolved', 'check_ok': False, 'answer_correct': False}, 'c-mixed-virel-boxes': {'status': 'unresolved', 'check_ok': False, 'answer_correct': False}}`
- `ruvo`: affected_fail=`True` (2), retained_ok=`False` (36), retained_failures=`{'c-owner-bella': {'status': 'unresolved', 'check_ok': False, 'answer_correct': False}, 'c-owner-nora': {'status': 'unresolved', 'check_ok': False, 'answer_correct': False}, 'c-attr-red': {'status': 'unresolved', 'check_ok': False, 'answer_correct': False}, 'c-item-boxes': {'status': 'unresolved', 'check_ok': False, 'answer_correct': False}, 'c-mixed-virel-boxes': {'status': 'unresolved', 'check_ok': False, 'answer_correct': False}}`

## Prototype geometry / lesions

- shape `[22, 128]`, rank `22.0`, mean within-action cos `0.048790703217188515`, within-object cos `0.08811482658299306`, within-attribute cos `0.3331228494644165`
- `act:add`: applied=`True`, affected_changed=`True`, retained_ok=`False`, affected_total=`12`, retained_total=`26`, retained_failures=`{'c-owner-bella': {'status': 'unresolved', 'check_ok': False, 'answer_correct': False}, 'c-owner-nora': {'status': 'unresolved', 'check_ok': False, 'answer_correct': False}, 'c-attr-red': {'status': 'unresolved', 'check_ok': False, 'answer_correct': False}, 'c-item-boxes': {'status': 'unresolved', 'check_ok': False, 'answer_correct': False}, 'c-mixed-virel-boxes': {'status': 'unresolved', 'check_ok': False, 'answer_correct': False}}`
- `act:sub`: applied=`True`, affected_changed=`True`, retained_ok=`False`, affected_total=`6`, retained_total=`32`, retained_failures=`{'c-owner-bella': {'status': 'unresolved', 'check_ok': False, 'answer_correct': False}, 'c-owner-nora': {'status': 'unresolved', 'check_ok': False, 'answer_correct': False}, 'c-attr-red': {'status': 'unresolved', 'check_ok': False, 'answer_correct': False}, 'c-item-boxes': {'status': 'unresolved', 'check_ok': False, 'answer_correct': False}, 'c-mixed-virel-boxes': {'status': 'unresolved', 'check_ok': False, 'answer_correct': False}}`
- `obj:cup`: applied=`True`, affected_changed=`True`, retained_ok=`False`, affected_total=`28`, retained_total=`10`, retained_failures=`{'c-item-boxes': {'status': 'unresolved', 'check_ok': False, 'answer_correct': False}, 'c-mixed-virel-boxes': {'status': 'unresolved', 'check_ok': False, 'answer_correct': False}}`
- `attr:red`: applied=`True`, affected_changed=`True`, retained_ok=`False`, affected_total=`18`, retained_total=`20`, retained_failures=`{'c-owner-bella': {'status': 'unresolved', 'check_ok': False, 'answer_correct': False}, 'c-owner-nora': {'status': 'unresolved', 'check_ok': False, 'answer_correct': False}}`

## Cold reload

- returncode `0`, entries `4`, bindings `8`, all checks `False`, overall `{'total': 38, 'checks_true': 33, 'all_checks': False, 'positive_total': 35, 'positive_correct': 30, 'positive_answered': 30, 'expected_no_commitment_total': 3, 'no_commitment_ok': 3}`

## Gates

- all_stages_expected: `True`
- explanation_definitions_bound: `True`
- explanation_conflicts_fail_closed: `True`
- all_query_checks: `False`
- temporal_and_action_contrasts: `True`
- no_journal_baseline_zero: `True`
- prior_journal_boundary: `False`
- causal_ablations_selective: `False`
- prototype_geometry_reported: `True`
- prototype_lesions_executed: `True`
- cold_reload_ok: `False`
- checkpoint_integrity: `True`
- checkpoint_unchanged: `True`
- historical_core_unchanged: `True`
- imported_assets_unchanged: `True`
- native_access_regressions: `True`
- native_retention: `True`
- hrl_frontier_frozen: `True`
- hrl_calls_positive: `True`
- planner_calls_positive: `True`
- journal_no_answer_keys: `True`
- no_training: `True`
- no_external_llm: `True`
- no_internet: `True`
- no_gsm8k_or_svamp_used: `True`
- no_promotion: `True`

## Limits

- Bounded formal-inventory 136R4 world: newly authored probes only; not SVAMP/GSM8K/open-world language and not a direct rerun of 164B (different real-corpus domain); 165A remains optional/unrun.
- Capability/evaluator and lexical/explanation association memory are transparent Python harness around frozen model/VM/HRL; no new transformer/parser and no weight updates.
- Prior-journal baseline removes the five new chain aliases and checks old-only probes still pass while new-alias probes fail closed; no claim that the parser alone solves unseen words.
- Prototype geometry is measured and lesions are in-memory deep copies; lesion selectivity is reported, not a proof of shared geometric structure. `promotion=NONE`; human semantic audit pending.
