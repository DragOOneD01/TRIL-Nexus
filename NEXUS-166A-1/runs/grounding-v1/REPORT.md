# NEXUS-166A-1 — NATIVE_LANGUAGE_GROUNDING_PILOT

Production promotion — none.
166A-1 Native Cognitive Language Grounding (bounded stages 1-3): no new transformer/parser; existing frozen 136R4 model + HRL composer/Frontier + native VM + lexical memory; new probes and causal lexical lesions; no training/LLM/third-party data; promotion NONE.

protocol_gates_all_true — `True`
capability_result — `PARTIAL` (protocol success is not a capability PASS)
provenance_status — `VERIFIED`
promotion — `NONE`.

## Checkpoint / HRL

- checkpoint: `{'path': 'F:\\Project Wall-E\\components\\TRIL-Nexus\\NEXUS-136R4\\runs\\concept-acquisition-v1\\arms\\direct-frozen\\step-2048.pt', 'sha256': '32540e9f0e7ecb7336644cf808f3e90da38074f4f25f7576941a985d3c4b5ea9', 'step': 2048, 'arm': 'direct-frozen', 'hrl_mode': 'frozen', 'integrity': True}`
- HRL config: `{'engine': 'nexus039_frontier_core.FrozenFrontierEngine', 'device': 'cuda', 'threshold': [0.5, 0.5], 'unreach': 16, 'abstain': -1, 'checkpoint_hashes': {'core': '191335831268c26aff17016de8cc5eacf044763f2dbab33de4b6998372c747a8', 'head': '58257403a8ffad6c53d874a1b708a3716e568c99fcc0e9ce5129341e9ba2e0f6', 'controller': '2f11d212e863b8dc65f31f99505cc217a968b5956128622e43134771b58850c4', 'verifier': '5fb9087d1ac99c28a50ad4859f9e6148a4abc4effe0f106a0eb7b2a3e39aef81'}, 'frozen': True, 'new_parameters': 0, 'weight_updates': 0, 'graph_capacity': 16, 'max_goals_per_batch': 12}`
- HRL calls: `422`; planner calls: `182`

## Stages

- `zora-stage-1` (zora): status `partial`, category `attribute`, surfaces `['blue', 'green']`, effects `[]`, committed `False`, retracted `False` — checks `{'status': True, 'category': True, 'effects': True, 'surfaces': True, 'committed': True, 'retracted': True}`
- `zora-stage-2` (zora): status `resolved_unique`, category `attribute`, surfaces `['blue']`, effects `[]`, committed `True`, retracted `False` — checks `{'status': True, 'category': True, 'effects': True, 'surfaces': True, 'committed': True, 'retracted': True}`
- `zora-stage-3` (zora): status `category_unknown`, category `None`, surfaces `[]`, effects `[]`, committed `False`, retracted `True` — checks `{'status': True, 'category': True, 'effects': True, 'surfaces': True, 'committed': True, 'retracted': True}`
- `dela-stage-1` (dela): status `partial`, category `item`, surfaces `['boxes', 'cups']`, effects `[]`, committed `False`, retracted `False` — checks `{'status': True, 'category': True, 'effects': True, 'surfaces': True, 'committed': True, 'retracted': True}`
- `dela-stage-2` (dela): status `resolved_unique`, category `item`, surfaces `['cups']`, effects `[]`, committed `True`, retracted `False` — checks `{'status': True, 'category': True, 'effects': True, 'surfaces': True, 'committed': True, 'retracted': True}`
- `dela-stage-3` (dela): status `resolved_unique`, category `item`, surfaces `['cups']`, effects `[]`, committed `True`, retracted `False` — checks `{'status': True, 'category': True, 'effects': True, 'surfaces': True, 'committed': True, 'retracted': True}`
- `vrin-stage-1` (vrin): status `effect_resolved`, category `action`, surfaces `['gets', 'receives']`, effects `['add']`, committed `True`, retracted `False` — checks `{'status': True, 'category': True, 'effects': True, 'surfaces': True, 'committed': True, 'retracted': True}`
- `vrin-stage-2` (vrin): status `effect_resolved`, category `action`, surfaces `['gets', 'receives']`, effects `['add']`, committed `True`, retracted `False` — checks `{'status': True, 'category': True, 'effects': True, 'surfaces': True, 'committed': True, 'retracted': True}`
- `vrin-stage-3` (vrin): status `effect_resolved`, category `action`, surfaces `['gets', 'receives']`, effects `['add']`, committed `True`, retracted `False` — checks `{'status': True, 'category': True, 'effects': True, 'surfaces': True, 'committed': True, 'retracted': True}`
- `dral-stage-1` (dral): status `effect_resolved`, category `action`, surfaces `['eats', 'loses']`, effects `['sub']`, committed `True`, retracted `False` — checks `{'status': True, 'category': True, 'effects': True, 'surfaces': True, 'committed': True, 'retracted': True}`
- `dral-stage-2` (dral): status `effect_resolved`, category `action`, surfaces `['eats', 'loses']`, effects `['sub']`, committed `True`, retracted `False` — checks `{'status': True, 'category': True, 'effects': True, 'surfaces': True, 'committed': True, 'retracted': True}`
- `dral-stage-3` (dral): status `effect_resolved`, category `action`, surfaces `['eats', 'loses']`, effects `['sub']`, committed `True`, retracted `False` — checks `{'status': True, 'category': True, 'effects': True, 'surfaces': True, 'committed': True, 'retracted': True}`
- `flarg-stage-1` (flarg): status `category_unknown`, category `None`, surfaces `[]`, effects `[]`, committed `False`, retracted `False` — checks `{'status': True, 'category': True, 'effects': True, 'surfaces': True, 'committed': True, 'retracted': True}`

## Query probes / state transformations

- checks: `{'zora_retracted_no_commitment': True, 'dela_retained_item_correct': True, 'vrin_action_correct': True, 'dral_action_correct': True, 'vrin_novel_state_transform_correct': True, 'dral_novel_state_transform_correct': True, 'flarg_unknown_no_commitment': True}`
- attr/item metrics: `{'total': 2, 'objective_exact': 1, 'answer_correct': 1, 'no_commitment': 1, 'objective_exact_rate': 0.5, 'answer_correct_rate': 0.5}`
- action metrics: `{'total': 5, 'objective_exact': 5, 'action_objective_exact': 4, 'native_executed': 4, 'answer_correct': 4, 'objective_exact_rate': 1.0, 'action_objective_exact_rate': 0.8, 'native_executed_rate': 0.8, 'answer_correct_rate': 0.8}`

## Causal ablations (lexical association removal)

- `remove_dela_item`: affected_fail=`True`, retained_ok=`True`, affected=`{'q-dela-apples': {'status': 'no_commitment', 'answer_correct': False}}`, retained=`{'q-vrin-pens': {'status': 'evaluated', 'answer_correct': True}, 'q-dral-pens': {'status': 'evaluated', 'answer_correct': True}}`
- `remove_vrin_add`: affected_fail=`True`, retained_ok=`True`, affected=`{'q-vrin-pens': {'status': 'no_commitment', 'answer_correct': False}, 'q-vrin-novel': {'status': 'no_commitment', 'answer_correct': False}}`, retained=`{'q-dral-pens': {'status': 'evaluated', 'answer_correct': True}, 'q-dral-novel': {'status': 'evaluated', 'answer_correct': True}, 'q-dela-apples': {'status': 'evaluated', 'answer_correct': True}}`
- `remove_dral_sub`: affected_fail=`True`, retained_ok=`True`, affected=`{'q-dral-pens': {'status': 'no_commitment', 'answer_correct': False}, 'q-dral-novel': {'status': 'no_commitment', 'answer_correct': False}}`, retained=`{'q-vrin-pens': {'status': 'evaluated', 'answer_correct': True}, 'q-vrin-novel': {'status': 'evaluated', 'answer_correct': True}, 'q-dela-apples': {'status': 'evaluated', 'answer_correct': True}}`

## Cold reload

- returncode `0`, entries loaded `3`, checks `{'zora_retracted_no_commitment': True, 'dela_retained_item_correct': True, 'vrin_action_correct': True, 'dral_action_correct': True, 'vrin_novel_state_transform_correct': True, 'dral_novel_state_transform_correct': True, 'flarg_unknown_no_commitment': True}`

## Gates

- all_stages_expected: `True`
- query_checks_all: `True`
- causal_ablations_selective: `True`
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

- Bounded formal-inventory world/curriculum (136R4 concepts, 5 new surfaces, stages 1-3); not SVAMP/GSM8K and not general open-world language understanding.
- Lexical association hypotheses and native checks are transparent Python harness code around frozen model/VM/HRL, as in 145B; no claim of native autonomy beyond measured experiment.
- Causal probes lesion lexical associations only (frozen checkpoint cannot be altered); convergence/geometry of internal representations not yet measured. 164B/165A remain comparative baselines; no promotion; human semantic audit pending.
