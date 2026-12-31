# NEXUS-166A-2 — NATIVE_LANGUAGE_GROUNDING_STAGE46

Production promotion — none.
166A-2 Native Cognitive Language Grounding stages 4-6: composition, unseen combinations, verbal explanation acquisition, causal lexical ablations, prototype geometry/lesion probes, cold reload; frozen 136R4 + HRL/VM; no training/LLM/third-party data; promotion NONE.

protocol_gates_all_true — `True`
capability_result — `PARTIAL` (protocol success is not a capability PASS)
provenance_status — `VERIFIED`
promotion — `NONE`.

## Stages (acquisition + composition)

- stage checks all: `True` (16 stage readings, including new luma stream)
- HRL calls `521`, planner calls `224`
- final category entries: `['dela', 'vrin', 'dral', 'luma']`
- explanation bindings: `{'kora': {'target': 'red', 'provenance': 'kora means red.', 'calibration': {'text': 'how many kora apples does aster have?', 'expanded_text': 'how many red apples does aster have', 'objective': {'op': 'current', 'owner': 'aster', 'item': 'apples', 'attribute': 'red'}, 'native_answer': 5}, 'library_used': False}, 'bela': {'target': 'cups', 'provenance': 'bela means cups.', 'calibration': {'text': 'how many blue bela does aster have?', 'expanded_text': 'how many blue cups does aster have', 'objective': {'op': 'current', 'owner': 'aster', 'item': 'cups', 'attribute': 'blue'}, 'native_answer': 5}, 'library_used': True}, 'nira': {'target': 'gets', 'provenance': 'nira means gets.', 'calibration': {'text': 'aster nira 2 red apples.', 'expanded_text': 'aster gets 2 red apples', 'objective': {'op': 'add', 'owner': 'aster', 'item': 'apples', 'attribute': 'red', 'quantity': 2}, 'native_answer': 7}, 'library_used': True}}`

## Query checks (all)

- `{'base_zora_retracted_no_commitment': True, 'base_dela_retained_item_correct': True, 'base_vrin_action_correct': True, 'base_dral_action_correct': True, 'base_vrin_novel_state_transform_correct': True, 'base_dral_novel_state_transform_correct': True, 'base_flarg_unknown_no_commitment': True, 'comp_attr_item_composition': True, 'comp_attr_item_novel': True, 'comp_attr_item_unknown_no_commitment': True, 'comp_action_composition_add': True, 'comp_action_composition_sub': True, 'comp_two_action_sequence': True, 'explain_mem-kora': True, 'explain_mem-bela': True, 'explain_mem-nira': True, 'explain_mem-kora-bela': True}`

## Composition metrics

- attr/item: `{'total': 3, 'correct': 2, 'all_ok': True}`
- action: `{'total': 2, 'correct': 2, 'all_ok': True}`
- two-action sequence: `{'total': 1, 'correct': 1, 'all_ok': True}`

## Explanation acquisition

- outcomes: `[{'id': 'kora', 'status': 'bound', 'target': 'red'}, {'id': 'bela', 'status': 'bound', 'target': 'cups'}, {'id': 'nira', 'status': 'bound', 'target': 'gets'}]`
- metrics: `{'total': 4, 'objective_exact': 4, 'answer_correct': 4, 'no_commitment': 0, 'objective_exact_rate': 1.0, 'answer_correct_rate': 1.0}`

## Causal ablations

- category: `{'remove_dela_item': {'removed': ['dela'], 'affected': {'q-dela-apples': {'status': 'no_commitment', 'answer_correct': False}}, 'retained': {'q-vrin-pens': {'status': 'evaluated', 'answer_correct': True}, 'q-dral-pens': {'status': 'evaluated', 'answer_correct': True}}, 'affected_fail': True, 'retained_ok': True}, 'remove_vrin_add': {'removed': ['vrin'], 'affected': {'q-vrin-pens': {'status': 'no_commitment', 'answer_correct': False}, 'q-vrin-novel': {'status': 'no_commitment', 'answer_correct': False}}, 'retained': {'q-dral-pens': {'status': 'evaluated', 'answer_correct': True}, 'q-dral-novel': {'status': 'evaluated', 'answer_correct': True}, 'q-dela-apples': {'status': 'evaluated', 'answer_correct': True}}, 'affected_fail': True, 'retained_ok': True}, 'remove_dral_sub': {'removed': ['dral'], 'affected': {'q-dral-pens': {'status': 'no_commitment', 'answer_correct': False}, 'q-dral-novel': {'status': 'no_commitment', 'answer_correct': False}}, 'retained': {'q-vrin-pens': {'status': 'evaluated', 'answer_correct': True}, 'q-vrin-novel': {'status': 'evaluated', 'answer_correct': True}, 'q-dela-apples': {'status': 'evaluated', 'answer_correct': True}}, 'affected_fail': True, 'retained_ok': True}}`
- explanation: `{'remove_kora': {'removed': ['kora'], 'affected': {'mem-kora': {'status': 'no_commitment', 'objective_exact': False, 'answer_correct': False}, 'mem-kora-bela': {'status': 'no_commitment', 'objective_exact': False, 'answer_correct': False}}, 'retained': {'mem-bela': {'status': 'evaluated', 'objective_exact': True, 'answer_correct': True}, 'mem-nira': {'status': 'evaluated', 'objective_exact': True, 'answer_correct': True}}, 'affected_fail': True, 'retained_ok': True}, 'remove_bela': {'removed': ['bela'], 'affected': {'mem-bela': {'status': 'no_commitment', 'objective_exact': False, 'answer_correct': False}, 'mem-kora-bela': {'status': 'no_commitment', 'objective_exact': False, 'answer_correct': False}}, 'retained': {'mem-kora': {'status': 'evaluated', 'objective_exact': True, 'answer_correct': True}, 'mem-nira': {'status': 'evaluated', 'objective_exact': True, 'answer_correct': True}}, 'affected_fail': True, 'retained_ok': True}, 'remove_nira': {'removed': ['nira'], 'affected': {'mem-nira': {'status': 'no_commitment', 'objective_exact': False, 'answer_correct': False}}, 'retained': {'mem-kora': {'status': 'evaluated', 'objective_exact': True, 'answer_correct': True}, 'mem-bela': {'status': 'evaluated', 'objective_exact': True, 'answer_correct': True}, 'mem-kora-bela': {'status': 'evaluated', 'objective_exact': True, 'answer_correct': True}}, 'affected_fail': True, 'retained_ok': True}}`

## Prototype geometry / lesions

- shape `[22, 128]`, rank `22.0`, mean within-action cos `0.048790703217188515`, within-object cos `0.08811482658299306`, within-attribute cos `0.3331228494644165`
- lesions: `{'act:add': {'applied': True, 'affected': {'q-vrin-pens': {'full_answer_correct': True, 'lesion_answer_correct': False, 'lesion_status': 'evaluated', 'lesion_objective': None}, 'q-vrin-novel': {'full_answer_correct': True, 'lesion_answer_correct': False, 'lesion_status': 'evaluated', 'lesion_objective': None}}, 'retained': {'q-dral-pens': {'full_answer_correct': True, 'lesion_answer_correct': True, 'lesion_status': 'evaluated'}, 'q-dral-novel': {'full_answer_correct': True, 'lesion_answer_correct': True, 'lesion_status': 'evaluated'}, 'q-dela-apples': {'full_answer_correct': True, 'lesion_answer_correct': True, 'lesion_status': 'evaluated'}}, 'affected_changed': True, 'retained_ok': True}, 'act:sub': {'applied': True, 'affected': {'q-dral-pens': {'full_answer_correct': True, 'lesion_answer_correct': False, 'lesion_status': 'evaluated', 'lesion_objective': None}, 'q-dral-novel': {'full_answer_correct': True, 'lesion_answer_correct': False, 'lesion_status': 'evaluated', 'lesion_objective': None}}, 'retained': {'q-vrin-pens': {'full_answer_correct': True, 'lesion_answer_correct': True, 'lesion_status': 'evaluated'}, 'q-vrin-novel': {'full_answer_correct': True, 'lesion_answer_correct': True, 'lesion_status': 'evaluated'}, 'q-dela-apples': {'full_answer_correct': True, 'lesion_answer_correct': True, 'lesion_status': 'evaluated'}}, 'affected_changed': True, 'retained_ok': True}, 'obj:cup': {'applied': True, 'affected': {'q-dela-apples': {'full_answer_correct': True, 'lesion_answer_correct': False, 'lesion_status': 'unresolved', 'lesion_objective': None}}, 'retained': {'q-vrin-pens': {'full_answer_correct': True, 'lesion_answer_correct': True, 'lesion_status': 'evaluated'}, 'q-dral-pens': {'full_answer_correct': True, 'lesion_answer_correct': True, 'lesion_status': 'evaluated'}}, 'affected_changed': True, 'retained_ok': True}}`

## Cold reload

- returncode `0`, entries `4`, bindings `3`, all checks `{'base_zora_retracted_no_commitment': True, 'base_dela_retained_item_correct': True, 'base_vrin_action_correct': True, 'base_dral_action_correct': True, 'base_vrin_novel_state_transform_correct': True, 'base_dral_novel_state_transform_correct': True, 'base_flarg_unknown_no_commitment': True, 'comp_attr_item_composition': True, 'comp_attr_item_novel': True, 'comp_attr_item_unknown_no_commitment': True, 'comp_action_composition_add': True, 'comp_action_composition_sub': True, 'comp_two_action_sequence': True, 'explain_mem-kora': True, 'explain_mem-bela': True, 'explain_mem-nira': True, 'explain_mem-kora-bela': True}`

## Gates

- all_stages_expected: `True`
- all_query_checks: `True`
- explanation_definitions_bound: `True`
- causal_category_ablations_selective: `True`
- explanation_ablation_selective: `True`
- prototype_geometry_reported: `True`
- prototype_lesions_executed: `True`
- cold_reload_ok: `True`
- checkpoint_integrity: `True`
- checkpoint_unchanged: `True`
- historical_core_unchanged: `True`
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

- Bounded formal-inventory 136R4 world: new surfaces and authored probes only; not SVAMP/GSM8K/open-world language.
- Composition evaluator and lexical/explanation association memory are transparent Python harness around frozen model/VM/HRL (as 145B/144B); prototype lesions are in-memory deep copies, historical checkpoint untouched.
- Prototype cosine geometry is measured but does not prove the shared-geometric-structure hypothesis; explanation binding acquisition uses existing explicit `<surface> means <target>` interface. No promotion; human semantic audit pending.
