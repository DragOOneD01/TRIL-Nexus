# NEXUS-167R11T2 — R11_TIER2_SEMANTIC_EXPANSION_PASSED

Production promotion — none. Tier-2 semantic-vocabulary expansion 100→500 over expanded licensed ASDiv/MAWPS train word-type chain (600 word concepts) + transparent public curriculum; no external dictionaries/network; no training/neural encoder/external adapter/LLM; promotion NONE.

protocol_gates_all_true — `True`
capability_result — `PARTIAL`
provenance_status — `VERIFIED`
promotion — `NONE`.

## Frozen parents (read-only)

- chain statuses `{'stage_l_summary': 'STAGE_L_ORTHOGRAPHIC_EXAMS_PASSED', 'stage_w_summary': 'STAGE_W_WORD_CONCEPTS_PASSED', 'stage_p_summary': 'STAGE_P_PHRASE_CONCEPTS_PASSED', 'stage_c_summary': 'STAGE_C_COMPOSED_STRUCTURES_PASSED', 'stage_s_summary': 'STAGE_S_SEMANTIC_LAYER_PASSED', 'stage_r10_summary': 'DIAGNOSTIC_COMPLETE', 'stage_r11_summary': 'R11_TIER1_SEMANTIC_EXPANSION_PASSED'}`; R11 Tier1 lexicon entries `100`
- retention: Stage L `{'predictions_equal': True, 'passed': True}`; Stage W `{'with_stage_l_predictions_equal': True, 'without_stage_l_predictions_equal': True, 'passed': True}`; Stage P `{'with_stage_w_predictions_equal': True, 'without_stage_w_predictions_equal': True, 'passed': True}`; Stage C `{'with_stage_p_predictions_equal': True, 'without_stage_p_predictions_equal': True, 'passed': True}`; Stage S `{'with_semantic_predictions_equal': True, 'structure_only_predictions_equal': True, 'passed': True}`; R11 Tier1 `{'tier1_predictions_equal': True, 'passed': True}`; artifacts unchanged `True`

## Tier-2 lexical + semantic lexicon acquisition

- vocabulary words `600` (legacy 180 + new 420 real train word types); grounded concepts `500` (legacy 100 + new 400); types `['action', 'category', 'context', 'entity', 'object', 'property', 'quantity', 'relation', 'state']`; type counts `{'action': 48, 'category': 80, 'context': 60, 'entity': 40, 'object': 40, 'property': 40, 'quantity': 32, 'relation': 80, 'state': 80}`
- word statuses `{'bound': 600}`; legacy words preserved `True`; semantic statuses `{'bound': 500}`; legacy lexicon preserved `True`; conflict fail-closed `True`; retraction roundtrip `True`

## Tier-2 fresh exams — Tier-2 500-concept runtime

- T2 structure control `{'total': 30, 'correct': 30, 'accuracy': 1.0}`
- T2 recall `{'total': 500, 'correct': 500, 'accuracy': 1.0}`; unseen abstention `{'total': 20, 'correct': 20, 'accuracy': 1.0}`; false-accept `0.0`
- T2 composition `{'total': 100, 'correct': 100, 'accuracy': 1.0}`; bindings `{'total': 60, 'correct': 60, 'accuracy': 1.0}`
- T2 claims true `{'total': 40, 'correct': 40, 'accuracy': 1.0}`; false `{'total': 40, 'correct': 40, 'accuracy': 1.0}`
- T2 reasoning unique `{'total': 16, 'correct': 16, 'accuracy': 1.0}`; abstention `{'total': 24, 'correct': 24, 'accuracy': 1.0}`

## Baseline frozen Tier-1 100-entry runtime (same public items)

- baseline structure control `{'total': 30, 'correct': 0, 'accuracy': 0.0}`
- baseline recall `{'total': 500, 'correct': 100, 'accuracy': 0.2}`; unseen `{'total': 20, 'correct': 20, 'accuracy': 1.0}`
- baseline composition `{'total': 100, 'correct': 0, 'accuracy': 0.0}`; bindings `{'total': 60, 'correct': 0, 'accuracy': 0.0}`
- baseline claims true `{'total': 40, 'correct': 0, 'accuracy': 0.0}`; false `{'total': 40, 'correct': 0, 'accuracy': 0.0}`
- baseline reasoning unique `{'total': 16, 'correct': 0, 'accuracy': 0.0}`; abstention `{'total': 24, 'correct': 24, 'accuracy': 1.0}`

## Scaling metrics Tier1 -> Tier2 (measured; VRAM 0/NA)

- {'vocabulary_words_tier1': 180, 'vocabulary_words_tier2': 600, 'grounded_concepts_tier1': 100, 'grounded_concepts_tier2': 500, 'word_journal_bytes_tier1': 23809, 'word_journal_bytes_tier2': 78847, 'lexicon_journal_bytes_tier1': 12043, 'lexicon_journal_bytes_tier2': 58717, 'word_load_seconds_tier1': 0.0019249000470153987, 'word_load_seconds_tier2': 0.01055029995040968, 'lexicon_load_seconds_tier1': 0.0019478999893181026, 'lexicon_load_seconds_tier2': 0.0026363000506535172, 'legacy_word_refresh_seconds': 0.0006611000280827284, 'new_word_acquisition_seconds': 0.0013611000031232834, 'semantic_acquisition_seconds': 0.0006353999488055706, 'tier2_items': 830, 'tier2_predict_seconds': 0.03573169995797798, 'tier2_latency_ms_per_item': 0.043050240913226484, 'baseline_tier1_predict_seconds': 0.0303507000207901, 'baseline_tier1_latency_ms_per_item': 0.036567108458783255, 'tier2_reload_predict_seconds': 0.2799940000404604, 'tier2_reload_predictions_equal': True, 'tracemalloc_peak_bytes': 1393693, 'tracemalloc_current_bytes': 1389868, 'vram': '0 / not applicable (no neural component)', 'memory_note': 'explicit symbolic journals; tracemalloc peak covers fresh Tier-2 word/lexicon load + predict; no process-RSS instrumentation', 'owner_machine': 'i7-6700K / 16 GB RAM / GTX 1060 6 GB', 'teacher_calls': 0, 'training_updates': 0}

## Legacy Tier-1 compatibility / semantic growth

- {'legacy_tier1_grounded_predictions_preserved': True, 'checked_blocks': ['T1_structure_control', 'T1_recall', 'T1_composition', 'T1_bindings', 'T1_claims', 'T1_reasoning'], 'semantic_growth_differences_expected': 10, 'note': 'old Tier-1 ungrounded words now grounded in Tier-2 produce expected changed predictions only on prior abstention items; legacy 100 semantics and grounded items unchanged'}

## Cold reload (Tier-2 word+lexicon journals child, no gold)

- returncode `0`; predictions equal `True`; metrics equal `True`; verified `True`

## Historical Transformer baseline reference (read-only)

- head-to-head performed `False`; historical Transformer baselines are evidence-extraction/native-answer models on real ASDiv/MAWPS questions; Tier-2 exams are controlled opaque-semantic-lexicon exams; no direct numeric comparison; future matched comparison: same corpus/split/word-type provenance preserved for future matched R169 comparison; no Transformer runtime use here

## Stage Tier-2 mastery

- structure_control_tier2_floor: `True`
- recall_tier2_floor: `True`
- recall_gain_vs_baseline: `True`
- unseen_abstention_tier2_floor: `True`
- unseen_abstention_baseline_floor: `True`
- composition_tier2_floor: `True`
- composition_gain_vs_baseline: `True`
- bindings_tier2_floor: `True`
- bindings_gain_vs_baseline: `True`
- claims_true_tier2_floor: `True`
- claims_true_gain_vs_baseline: `True`
- claims_false_tier2_floor: `True`
- claims_false_gain_vs_baseline: `True`
- reasoning_unique_tier2_floor: `True`
- reasoning_unique_gain_vs_baseline: `True`
- reasoning_abstention_tier2_floor: `True`
- reasoning_abstention_baseline_floor: `True`
- false_accept_limit: `True`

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
- stage_r10_baseline_preserved: `True`
- stage_r11_tier1_competence_retained: `True`
- frozen_artifacts_unchanged: `True`
- word_vocabulary_600_bound: `True`
- legacy_word_concepts_preserved: `True`
- lexicon_entries_bound_500: `True`
- legacy_lexicon_preserved: `True`
- lexicon_conflict_fail_closed: `True`
- lexicon_retraction_roundtrip: `True`
- legacy_tier1_grounded_predictions_preserved: `True`
- cold_reload_verified: `True`
- frozen_reload_predictions_equal: `True`
- scaling_metrics_recorded: `True`
- historical_transformer_reference_recorded: `True`
- no_external_dictionary_sources_used: `True`
- no_external_adapter: `True`
- no_external_llm: `True`
- no_training_or_neural_encoder: `True`
- no_network: `True`
- no_raw_question_text_stored: `True`
- no_grammar_discovery_claimed: `True`
- no_semantic_authority_veto: `True`
- official_gsm8k_test_not_accessed: `True`
- no_training_on_svamp_challenge: `True`
- no_colab_or_cloud: `True`
- lineage_checkpoints_unchanged: `True`
- historical_core_unchanged: `True`
- checkpoint_integrity: `True`
- native_access_regressions: `True`
- native_retention: `True`
- no_promotion: `True`
- structure_control_tier2_floor: `True`
- recall_tier2_floor: `True`
- recall_gain_vs_baseline: `True`
- unseen_abstention_tier2_floor: `True`
- unseen_abstention_baseline_floor: `True`
- composition_tier2_floor: `True`
- composition_gain_vs_baseline: `True`
- bindings_tier2_floor: `True`
- bindings_gain_vs_baseline: `True`
- claims_true_tier2_floor: `True`
- claims_true_gain_vs_baseline: `True`
- claims_false_tier2_floor: `True`
- claims_false_gain_vs_baseline: `True`
- reasoning_unique_tier2_floor: `True`
- reasoning_unique_gain_vs_baseline: `True`
- reasoning_abstention_tier2_floor: `True`
- reasoning_abstention_baseline_floor: `True`
- false_accept_limit: `True`

## Limits

- Controlled Tier-2 semantic pilot: 500 grounded concepts over 600 learned word concepts (180 legacy R6 + 420 new real train word types); legacy Tier-1 100 mappings preserved; new concepts receive opaque typed atoms via transparent public curriculum (relation/category/state/context added); no WordNet/Wiktionary/external dictionaries/network; no real-world dictionary semantics and no grammar discovery claim.
- Baseline is frozen Tier-1 100-entry runtime on identical fresh Tier-2 public items; historical Transformer baselines are read-only references on a different task; matched final comparison remains R169.
- Scaling metrics measured explicitly; stop criteria/next tiers per DESIGN_R11_SCALING.md; no training/neural encoder/external adapter/LLM; no semantic authority/veto; promotion NONE; human semantic audit pending.
