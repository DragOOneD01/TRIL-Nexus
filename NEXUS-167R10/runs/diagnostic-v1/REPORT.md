# NEXUS-167R10 — DIAGNOSTIC_COMPLETE

Production promotion — none. Integrated L/W/P/C/S diagnostic only; no promotion threshold, no tuning, no training; frozen NEXUS-167R9 runtime read-only; gold sealed; promotion NONE.

protocol_gates_all_true — `True`
capability_result — `DIAGNOSTIC_ONLY`
provenance_status — `VERIFIED`
promotion — `NONE`.

## Frozen parents (read-only)

- chain statuses `{'stage_l_summary': 'STAGE_L_ORTHOGRAPHIC_EXAMS_PASSED', 'stage_w_summary': 'STAGE_W_WORD_CONCEPTS_PASSED', 'stage_p_summary': 'STAGE_P_PHRASE_CONCEPTS_PASSED', 'stage_c_summary': 'STAGE_C_COMPOSED_STRUCTURES_PASSED', 'stage_s_summary': 'STAGE_S_SEMANTIC_LAYER_PASSED'}`; semantic lexicon entries `24`; vocabulary words `180`
- retention re-execution: Stage L `{'predictions_equal': True, 'passed': True}`; Stage W `{'with_stage_l_predictions_equal': True, 'without_stage_l_predictions_equal': True, 'passed': True}`; Stage P `{'with_stage_w_predictions_equal': True, 'without_stage_w_predictions_equal': True, 'passed': True}`; Stage C `{'with_stage_p_predictions_equal': True, 'without_stage_p_predictions_equal': True, 'passed': True}`; Stage S `{'with_semantic_predictions_equal': True, 'structure_only_predictions_equal': True, 'passed': True}`; artifacts unchanged `True`

## Diagnostic design (fresh items, no promotion threshold)

- items `100`; blocks `{'D1_lexical_unknown': 15, 'D2_semantic_gap': 15, 'D3_semantic_claims': 20, 'D4_semantic_composition': 20, 'D5_semantic_reasoning': 20, 'D6_structure_control': 10}`
- disjoint from R9 public payloads: `True` (overlap `0`); frozen reload deterministic `True`

## Per-block diagnostic results

- D1_lexical_unknown: correct `15/15` (1.0); correct abstentions `15`; overaccepts `0`; missed positives `0`; wrong-ok `0`; false-accept `0.0`
- D2_semantic_gap: correct `15/15` (1.0); correct abstentions `15`; overaccepts `0`; missed positives `0`; wrong-ok `0`; false-accept `0.0`
- D3_semantic_claims: correct `20/20` (1.0); correct abstentions `0`; overaccepts `0`; missed positives `0`; wrong-ok `0`; false-accept `0.0`
- D4_semantic_composition: correct `20/20` (1.0); correct abstentions `0`; overaccepts `0`; missed positives `0`; wrong-ok `0`; false-accept `0.0`
- D5_semantic_reasoning: correct `20/20` (1.0); correct abstentions `10`; overaccepts `0`; missed positives `0`; wrong-ok `0`; false-accept `0.0`
- D6_structure_control: correct `10/10` (1.0); correct abstentions `0`; overaccepts `0`; missed positives `0`; wrong-ok `0`; false-accept `0.0`

- totals: `{'total': 100, 'correct': 100, 'correct_abstentions': 40, 'overaccepts': 0, 'missed_positives': 0, 'wrong_ok': 0, 'accuracy': 1.0}`

## Failure taxonomy / attribution

- failure taxonomy: `{}`
- failure attribution: `{}`

## Checks

- selfcheck: `True`
- license_acknowledged: `True`
- source_corpus_present: `True`
- source_license_present: `True`
- corpus_valid_rows_ge_1: `True`
- splits_unique: `True`
- splits_disjoint: `True`
- no_exposed50_overlap_in_splits: `True`
- parents_verified: `True`
- stage_l_competence_retained: `True`
- stage_w_competence_retained: `True`
- stage_p_competence_retained: `True`
- stage_c_competence_retained: `True`
- stage_s_competence_retained: `True`
- frozen_artifacts_unchanged: `True`
- diagnostic_items_disjoint_from_r9_public: `True`
- frozen_runtime_reload_deterministic: `True`
- no_promotion_threshold: `True`
- no_training_or_neural_encoder: `True`
- no_external_adapter: `True`
- no_external_llm: `True`
- no_network: `True`
- no_raw_question_text_stored: `True`
- official_gsm8k_test_not_accessed: `True`
- no_training_on_svamp_challenge: `True`
- no_colab_or_cloud: `True`
- lineage_checkpoints_unchanged: `True`
- historical_core_unchanged: `True`
- checkpoint_integrity: `True`
- native_access_regressions: `True`
- native_retention: `True`
- no_promotion: `True`

## Limits

- Diagnostic over the current frozen controlled NEXUS-167R9 runtime (24 opaque typed semantic atoms over 180 learned word concepts). It measures current-layer behavior and failure attribution; it is not a general English or reasoning exam, has no promotion threshold and does not claim real-world dictionary semantics or grammar discovery.
- Fresh items use new structure ref-id prefixes and fresh unseen/ungrounded word samples, disjoint from R9 public payloads; no tuning; frozen L/W/P/C/S competences re-executed read-only; no training/neural encoder/external adapter/LLM; promotion NONE; human semantic audit pending.
