# NEXUS-166A-4 — NATIVE_LANGUAGE_GROUNDING_CONCEPTMEMORY_INTERNALIZED

Production promotion — none.
166A-4 ConceptMemory-native lexical internalization: committed surfaces are copied into a deep-copied Factor136 vocabulary embedding table (frozen encoder/ConceptMemory, no gradient training), evaluated with no lexical journal expansion; external journal 166A-3R1 reference, no-internalization baseline, prototype-anchor diagnostic arm, internalized ablations/lesions, cold reload and read-only 164B comparison audit; promotion NONE.

protocol_gates_all_true — `True`
capability_result — `PARTIAL` (protocol success is not a capability PASS)
provenance_status — `VERIFIED`
promotion — `NONE`.

## Checkpoint / internalized model

- base checkpoint: `{'path': 'F:\\Project Wall-E\\components\\TRIL-Nexus\\NEXUS-136R4\\runs\\concept-acquisition-v1\\arms\\direct-frozen\\step-2048.pt', 'sha256': '32540e9f0e7ecb7336644cf808f3e90da38074f4f25f7576941a985d3c4b5ea9', 'step': 2048, 'arm': 'direct-frozen', 'hrl_mode': 'frozen', 'integrity': True}`
- internalized candidate checkpoint: `{'path': 'F:\\Project Wall-E\\components\\TRIL-Nexus\\NEXUS-166A-4\\runs\\conceptmemory-internalization-v1\\internalized-model.pt', 'sha256': 'a4dcfca8fa4e821cab8de69a316b4557290a6c417ca201dae856e78e23d7b6e9', 'sidecar': 'F:\\Project Wall-E\\components\\TRIL-Nexus\\NEXUS-166A-4\\runs\\conceptmemory-internalization-v1\\internalized-model.sha256', 'integrity': True}`
- surfaces internalized: `['dela', 'vrin', 'dral', 'luma', 'kora', 'bela', 'nira', 'sola', 'virel', 'fela', 'tavi', 'ruvo']`
- embedding init mode (main): token-copy from committed target; diagnostic prototype-anchor arm checks `{'init_mode': 'prototype', 'additions': 12, 'overall': {'total': 38, 'checks_true': 3, 'all_checks': False, 'positive_total': 35, 'positive_correct': 0, 'positive_answered': 2, 'expected_no_commitment_total': 3, 'no_commitment_ok': 3}, 'checks_true': 3}`

## Stages / explanations / conflicts

- stage checks all: `True` (16 stage readings); HRL calls `521`, planner calls `224`
- explanation bindings bound: `True` (`['kora', 'bela', 'nira', 'sola', 'virel', 'fela', 'tavi', 'ruvo']`)
- conflicts fail closed / journal unchanged: `True`

## Internalized vs external journal

- external journal (166A-3R1 mechanism): `{'total': 38, 'checks_true': 38, 'all_checks': True, 'positive_total': 35, 'positive_correct': 35, 'positive_answered': 35, 'expected_no_commitment_total': 3, 'no_commitment_ok': 3}`
- internalized vocab (no journal/string expansion): `{'total': 38, 'checks_true': 38, 'all_checks': True, 'positive_total': 35, 'positive_correct': 35, 'positive_answered': 35, 'expected_no_commitment_total': 3, 'no_commitment_ok': 3}`
- checks equal / equivalence: `True`

## Baselines / internalization verification

- no-internalization baseline: `{'total': 38, 'checks_true': 3, 'all_checks': False, 'positive_total': 35, 'positive_correct': 0, 'positive_answered': 0, 'expected_no_commitment_total': 3, 'no_commitment_ok': 3}`; positive correct ids `[]`
- embedding copy exact all: `True`
- hidden-state equivalence vs target-substituted base model: `{'texts_checked': 59, 'max_abs_state_diff': 0.0, 'exact_equivalent': True}`
- ConceptMemory prototype alignment: surfaces measured `12/12`, top1 `116/116`, mean rank `1.0`
- alignment per surface: `{'dela': {'occurrences': 29, 'target_concept': 'obj:cup', 'target_word': 'cups', 'top1': 29, 'top1_rate': 1.0, 'mean_rank': 1.0, 'min_rank': 1, 'max_rank': 1}, 'vrin': {'occurrences': 7, 'target_concept': 'act:add', 'target_word': 'gets', 'top1': 7, 'top1_rate': 1.0, 'mean_rank': 1.0, 'min_rank': 1, 'max_rank': 1}, 'dral': {'occurrences': 6, 'target_concept': 'act:sub', 'target_word': 'eats', 'top1': 6, 'top1_rate': 1.0, 'mean_rank': 1.0, 'min_rank': 1, 'max_rank': 1}, 'luma': {'occurrences': 29, 'target_concept': 'attr:blue', 'target_word': 'blue', 'top1': 29, 'top1_rate': 1.0, 'mean_rank': 1.0, 'min_rank': 1, 'max_rank': 1}, 'kora': {'occurrences': 3, 'target_concept': 'attr:red', 'target_word': 'red', 'top1': 3, 'top1_rate': 1.0, 'mean_rank': 1.0, 'min_rank': 1, 'max_rank': 1}, 'bela': {'occurrences': 1, 'target_concept': 'obj:cup', 'target_word': 'cups', 'top1': 1, 'top1_rate': 1.0, 'mean_rank': 1.0, 'min_rank': 1, 'max_rank': 1}, 'nira': {'occurrences': 2, 'target_concept': 'act:add', 'target_word': 'gets', 'top1': 2, 'top1_rate': 1.0, 'mean_rank': 1.0, 'min_rank': 1, 'max_rank': 1}, 'sola': {'occurrences': 1, 'target_concept': 'attr:red', 'target_word': 'red', 'top1': 1, 'top1_rate': 1.0, 'mean_rank': 1.0, 'min_rank': 1, 'max_rank': 1}, 'virel': {'occurrences': 17, 'target_concept': 'attr:red', 'target_word': 'red', 'top1': 17, 'top1_rate': 1.0, 'mean_rank': 1.0, 'min_rank': 1, 'max_rank': 1}, 'fela': {'occurrences': 16, 'target_concept': 'obj:cup', 'target_word': 'cups', 'top1': 16, 'top1_rate': 1.0, 'mean_rank': 1.0, 'min_rank': 1, 'max_rank': 1}, 'tavi': {'occurrences': 3, 'target_concept': 'act:add', 'target_word': 'gets', 'top1': 3, 'top1_rate': 1.0, 'mean_rank': 1.0, 'min_rank': 1, 'max_rank': 1}, 'ruvo': {'occurrences': 2, 'target_concept': 'act:add', 'target_word': 'gets', 'top1': 2, 'top1_rate': 1.0, 'mean_rank': 1.0, 'min_rank': 1, 'max_rank': 1}}`

## Internalized lexical ablations

- `bela`: affected_fail=`True` (1), retained_ok=`True` (37), retained_failures=`{}`
- `dela`: affected_fail=`True` (17), retained_ok=`True` (21), retained_failures=`{}`
- `dral`: affected_fail=`True` (6), retained_ok=`True` (32), retained_failures=`{}`
- `fela`: affected_fail=`True` (10), retained_ok=`True` (28), retained_failures=`{}`
- `kora`: affected_fail=`True` (3), retained_ok=`True` (35), retained_failures=`{}`
- `luma`: affected_fail=`True` (17), retained_ok=`True` (21), retained_failures=`{}`
- `nira`: affected_fail=`True` (2), retained_ok=`True` (36), retained_failures=`{}`
- `ruvo`: affected_fail=`True` (2), retained_ok=`True` (36), retained_failures=`{}`
- `sola`: affected_fail=`True` (1), retained_ok=`True` (37), retained_failures=`{}`
- `tavi`: affected_fail=`True` (3), retained_ok=`True` (35), retained_failures=`{}`
- `virel`: affected_fail=`True` (11), retained_ok=`True` (27), retained_failures=`{}`
- `vrin`: affected_fail=`True` (7), retained_ok=`True` (31), retained_failures=`{}`

## Prototype geometry / lesions

- shape `[22, 128]`, rank `22.0`, mean within-action cos `0.048790703217188515`, within-object cos `0.08811482658299306`, within-attribute cos `0.3331228494644165`
- `act:add`: applied=`True`, affected_changed=`True`, retained_ok=`True`, affected_total=`12`, retained_total=`26`, retained_failures=`{}`
- `act:sub`: applied=`True`, affected_changed=`True`, retained_ok=`True`, affected_total=`6`, retained_total=`32`, retained_failures=`{}`
- `obj:cup`: applied=`True`, affected_changed=`True`, retained_ok=`True`, affected_total=`28`, retained_total=`10`, retained_failures=`{}`
- `attr:red`: applied=`True`, affected_changed=`True`, retained_ok=`True`, affected_total=`18`, retained_total=`20`, retained_failures=`{}`

## Cold reload (candidate internalized checkpoint)

- returncode `0`, candidate sha `a4dcfca8fa4e821cab8de69a316b4557290a6c417ca201dae856e78e23d7b6e9`, surfaces `12`, all checks `True`, overall `{'total': 38, 'checks_true': 38, 'all_checks': True, 'positive_total': 35, 'positive_correct': 35, 'positive_answered': 35, 'expected_no_commitment_total': 3, 'no_commitment_ok': 3}`

## 164B comparison audit (read-only; NOT direct metric compare)

- reference present: `True`, checkpoint intact: `True`
- reference status/capability/provenance/promotion: `SEMANTIC_COMPETENCY_PILOT_COMPLETE` / `PARTIAL` / `VERIFIED` / `NONE`
- 164B extraction/end-to-end reference keys: dev_extraction=`{'total': 233, 'schema_valid': 208, 'schema_valid_rate': 0.8927038626609443, 'extraction_exact': 154, 'extraction_exact_rate': 0.6609442060085837, 'roles_exact': 188, 'roles_exact_rate': 0.8068669527896996, 'relations_exact': 154, 'relations_exact_rate': 0.6609442060085837, 'goal_exact': 203, 'goal_exact_rate': 0.871244635193133, 'raw_executable_justified': 208, 'raw_answer_correct': 159}`, sealed_extraction=`{'total': 271, 'schema_valid': 245, 'schema_valid_rate': 0.9040590405904059, 'extraction_exact': 163, 'extraction_exact_rate': 0.6014760147601476, 'roles_exact': 218, 'roles_exact_rate': 0.8044280442804428, 'relations_exact': 163, 'relations_exact_rate': 0.6014760147601476, 'goal_exact': 235, 'goal_exact_rate': 0.8671586715867159, 'raw_executable_justified': 245, 'raw_answer_correct': 174}`, dev_end2end=`{'total': 233, 'correct': 141, 'wrong': 24, 'active_abstentions': 68, 'passive_abstentions': 0, 'low_confidence_abstentions': 43, 'exact_accuracy': 0.6051502145922747, 'answered': 165, 'answered_accuracy': 0.8545454545454545, 'threshold': 0.9521701335906982, 'status_counts': {'abstained': 68, 'verified_answer': 165}, 'abstention_reasons': {'low_confidence': 43, 'schema_invalid': 25}}`, sealed_end2end=`{'total': 271, 'correct': 139, 'wrong': 27, 'active_abstentions': 105, 'passive_abstentions': 0, 'low_confidence_abstentions': 79, 'exact_accuracy': 0.5129151291512916, 'answered': 166, 'answered_accuracy': 0.8373493975903614, 'threshold': 0.9521701335906982, 'status_counts': {'abstained': 105, 'verified_answer': 166}, 'abstention_reasons': {'low_confidence': 79, 'schema_invalid': 26}}`, svamp_end2end=`{'total': 1000, 'correct': 107, 'wrong': 351, 'active_abstentions': 542, 'passive_abstentions': 0, 'low_confidence_abstentions': 309, 'exact_accuracy': 0.107, 'answered': 458, 'answered_accuracy': 0.2336244541484716, 'threshold': 0.9521701335906982, 'status_counts': {'verified_answer': 458, 'abstained': 542}, 'abstention_reasons': {'low_confidence': 309, 'schema_invalid': 231, 'evidence_or_synthesis_abstained': 2}}`
- comparison scope: `protocol/mechanism comparison only: 164B is a trained silver evidence extractor on real ASDiv/MAWPS text (dev/sealed/SVAMP), whereas 166A-4 is a bounded formal-inventory internalization pilot on authored probes; accuracy values are not comparable.`
- differences: `['data domain: real ASDiv/MAWPS vs formal-inventory 136R4', 'supervision: 164B trained on silver equation-derived graphs; 166A-4 has no gradient training and copy-initializes extended vocabulary from committed target embeddings', 'runtime interface: 164B extracts evidence graph tokens; 166A-4 runs frozen Factor136 with internalized token embeddings and no lexical journal expansion', 'evaluation: 164B dev/sealed/SVAMP/exposed-50 vs 166A-4 38 authored formal probes']`

## Gates

- all_stages_expected: `True`
- explanation_definitions_bound: `True`
- explanation_conflicts_fail_closed: `True`
- external_journal_reference_all_checks: `True`
- internalized_vocab_all_checks: `True`
- journal_internalized_equivalence: `True`
- no_internalization_baseline_zero: `True`
- internalized_embedding_copy_exact: `True`
- state_equivalence_to_target_substitution: `True`
- concept_memory_alignment_measured: `True`
- internalized_causal_ablations_selective: `True`
- prototype_geometry_reported: `True`
- prototype_lesions_selective: `True`
- prototype_anchor_arm_reported: `True`
- comparison_164b_recorded: `True`
- cold_reload_ok: `True`
- checkpoint_integrity: `True`
- checkpoint_unchanged: `True`
- base_checkpoint_unchanged: `True`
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

- Bounded formal-inventory 136R4 world and authored probes; internalization is copy-initialization of new vocabulary rows from committed target embeddings (no gradient training). Not open-world language understanding and not a direct real-corpus/SVAMP/GSM8K comparison with 164B.
- ConceptMemory alignment is measured in the prototype lexicon space; embedding copy/state equivalence shows the internalized model reproduces target-substituted frozen behavior on the authored probe texts, not that the model learned arbitrary new meanings. Prototype lesions/ablations are in-memory copies; historical checkpoint untouched.
- Candidate internalized checkpoint is written only under this run folder and is not promoted; `promotion=NONE`; human semantic audit pending.
