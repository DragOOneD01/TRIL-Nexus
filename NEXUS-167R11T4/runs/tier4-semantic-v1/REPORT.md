# NEXUS-167R11T4 — R11_TIER4_SEMANTIC_EXPANSION_PASSED

Production promotion — none. Tier-4 semantic-vocabulary expansion 1000→3000 over 3000 learned word concepts (licensed train word types + transparent synthetic fill if needed) + transparent public curriculum; no external dictionaries/network; no training/neural encoder/external adapter/LLM; promotion NONE.

protocol_gates_all_true — `True`
capability_result — `PARTIAL`
provenance_status — `VERIFIED`
promotion — `NONE`.

## Frozen parents (read-only)

- chain statuses `{'stage_l_summary': 'STAGE_L_ORTHOGRAPHIC_EXAMS_PASSED', 'stage_w_summary': 'STAGE_W_WORD_CONCEPTS_PASSED', 'stage_p_summary': 'STAGE_P_PHRASE_CONCEPTS_PASSED', 'stage_c_summary': 'STAGE_C_COMPOSED_STRUCTURES_PASSED', 'stage_s_summary': 'STAGE_S_SEMANTIC_LAYER_PASSED', 'stage_r10_summary': 'DIAGNOSTIC_COMPLETE', 'stage_r11_summary': 'R11_TIER1_SEMANTIC_EXPANSION_PASSED', 'stage_tier2_summary': 'R11_TIER2_SEMANTIC_EXPANSION_PASSED', 'stage_tier3_summary': 'R11_TIER3_SEMANTIC_EXPANSION_PASSED'}`; Tier3 lexicon entries `1000`
- retention: Stage L `{'predictions_equal': True, 'passed': True}`; Stage W `{'with_stage_l_predictions_equal': True, 'without_stage_l_predictions_equal': True, 'passed': True}`; Stage P `{'with_stage_w_predictions_equal': True, 'without_stage_w_predictions_equal': True, 'passed': True}`; Stage C `{'with_stage_p_predictions_equal': True, 'without_stage_p_predictions_equal': True, 'passed': True}`; Stage S `{'with_semantic_predictions_equal': True, 'structure_only_predictions_equal': True, 'passed': True}`; R11 Tier1 `{'tier1_predictions_equal': True, 'passed': True}`; Tier2 `{'tier2_predictions_equal': True, 'passed': True}`; Tier3 `{'tier3_predictions_equal': True, 'passed': True}`; artifacts unchanged `True`

## Tier-4 lexical + semantic lexicon acquisition

- vocabulary words `3000` (legacy Tier3 1200 + new real train words 1800 + synthetic fill 0); grounded concepts `3000` (legacy Tier3 1000 + new 2000); types `['action', 'attribute', 'category', 'context', 'entity', 'frame', 'modifier', 'object', 'process', 'property', 'quantity', 'relation', 'state']`; type counts `{'action': 272, 'attribute': 260, 'category': 320, 'context': 210, 'entity': 210, 'frame': 90, 'modifier': 210, 'object': 210, 'process': 260, 'property': 210, 'quantity': 108, 'relation': 320, 'state': 320}`
- word statuses `{'bound': 3000}`; legacy words preserved `True`; semantic statuses `{'bound': 3000}`; legacy lexicon preserved `True`; conflict fail-closed `True`; retraction roundtrip `True`

## Tier-4 fresh exams — Tier-4 3000-concept runtime

- T4 structure control `{'total': 50, 'correct': 50, 'accuracy': 1.0}`
- T4 recall `{'total': 3000, 'correct': 3000, 'accuracy': 1.0}`; unseen abstention `{'total': 20, 'correct': 20, 'accuracy': 1.0}`; false-accept `0.0`
- T4 composition `{'total': 250, 'correct': 250, 'accuracy': 1.0}`; bindings `{'total': 120, 'correct': 120, 'accuracy': 1.0}`
- T4 claims true `{'total': 100, 'correct': 100, 'accuracy': 1.0}`; false `{'total': 100, 'correct': 100, 'accuracy': 1.0}`
- T4 reasoning unique `{'total': 25, 'correct': 25, 'accuracy': 1.0}`; abstention `{'total': 50, 'correct': 50, 'accuracy': 1.0}`

## Baseline frozen Tier-3 1000-entry runtime (same public items)

- baseline structure control `{'total': 50, 'correct': 0, 'accuracy': 0.0}`
- baseline recall `{'total': 3000, 'correct': 1000, 'accuracy': 0.3333333333333333}`; unseen `{'total': 20, 'correct': 20, 'accuracy': 1.0}`
- baseline composition `{'total': 250, 'correct': 2, 'accuracy': 0.008}`; bindings `{'total': 120, 'correct': 1, 'accuracy': 0.008333333333333333}`
- baseline claims true `{'total': 100, 'correct': 0, 'accuracy': 0.0}`; false `{'total': 100, 'correct': 2, 'accuracy': 0.02}`
- baseline reasoning unique `{'total': 25, 'correct': 0, 'accuracy': 0.0}`; abstention `{'total': 50, 'correct': 50, 'accuracy': 1.0}`

## Scaling metrics Tier3 -> Tier4 (measured; VRAM 0/NA)

- {'vocabulary_words_tier3': 1200, 'vocabulary_words_tier4': 3000, 'grounded_concepts_tier3': 1000, 'grounded_concepts_tier4': 3000, 'word_journal_bytes_tier3': 159819, 'word_journal_bytes_tier4': 396632, 'lexicon_journal_bytes_tier3': 117581, 'lexicon_journal_bytes_tier4': 356751, 'word_load_seconds_tier3': 0.0029466000269167125, 'word_load_seconds_tier4': 0.007134400017093867, 'lexicon_load_seconds_tier3': 0.0018585000070743263, 'lexicon_load_seconds_tier4': 0.004044900008011609, 'legacy_word_refresh_seconds': 0.004170799977146089, 'new_word_acquisition_seconds': 0.00634140003239736, 'semantic_acquisition_seconds': 0.00992079998832196, 'tier4_items': 3715, 'tier4_predict_seconds': 0.1389020000351593, 'tier4_latency_ms_per_item': 0.037389502028306675, 'baseline_tier3_predict_seconds': 0.6906892000115477, 'baseline_tier3_latency_ms_per_item': 0.18591903095869386, 'tier4_reload_predict_seconds': 0.26877359999343753, 'tier4_reload_predictions_equal': True, 'tracemalloc_peak_bytes': 4631207, 'tracemalloc_current_bytes': 4594119, 'vram': '0 / not applicable (no neural component)', 'memory_note': 'explicit symbolic journals; tracemalloc peak covers fresh Tier-4 word/lexicon load + predict; no process-RSS instrumentation', 'owner_machine': 'i7-6700K / 16 GB RAM / GTX 1060 6 GB', 'teacher_calls': 0, 'training_updates': 0}

## Legacy Tier-3 compatibility / semantic growth

- {'legacy_tier3_grounded_predictions_preserved': True, 'checked_blocks': ['T3_structure_control', 'T3_recall', 'T3_composition', 'T3_bindings', 'T3_claims', 'T3_reasoning'], 'semantic_growth_differences_expected': 15, 'note': 'old Tier-3 ungrounded words now grounded in Tier-4 produce expected changed predictions only on prior abstention items; legacy 1000 semantics and grounded items unchanged'}

## Cold reload (Tier-4 word+lexicon journals child, no gold)

- returncode `0`; predictions equal `True`; metrics equal `True`; verified `True`

## Historical Transformer baseline reference (read-only)

- head-to-head performed `False`; historical Transformer baselines are evidence-extraction/native-answer models on real ASDiv/MAWPS questions; Tier-4 exams are controlled opaque-semantic-lexicon exams; no direct numeric comparison; future matched comparison: same corpus/split/word-type provenance preserved for future matched R169 comparison; no Transformer runtime use here

## Stage Tier-4 mastery

- structure_control_tier4_floor: `True`
- recall_tier4_floor: `True`
- recall_gain_vs_baseline: `True`
- unseen_abstention_tier4_floor: `True`
- unseen_abstention_baseline_floor: `True`
- composition_tier4_floor: `True`
- composition_gain_vs_baseline: `True`
- bindings_tier4_floor: `True`
- bindings_gain_vs_baseline: `True`
- claims_true_tier4_floor: `True`
- claims_true_gain_vs_baseline: `True`
- claims_false_tier4_floor: `True`
- claims_false_gain_vs_baseline: `True`
- reasoning_unique_tier4_floor: `True`
- reasoning_unique_gain_vs_baseline: `True`
- reasoning_abstention_tier4_floor: `True`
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
- stage_tier2_competence_retained: `True`
- stage_tier3_competence_retained: `True`
- frozen_artifacts_unchanged: `True`
- word_vocabulary_3000_bound: `True`
- legacy_word_concepts_preserved: `True`
- lexicon_entries_bound_3000: `True`
- legacy_lexicon_preserved: `True`
- lexicon_conflict_fail_closed: `True`
- lexicon_retraction_roundtrip: `True`
- legacy_tier3_grounded_predictions_preserved: `True`
- synthetic_lexical_fill_recorded: `True`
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
- structure_control_tier4_floor: `True`
- recall_tier4_floor: `True`
- recall_gain_vs_baseline: `True`
- unseen_abstention_tier4_floor: `True`
- unseen_abstention_baseline_floor: `True`
- composition_tier4_floor: `True`
- composition_gain_vs_baseline: `True`
- bindings_tier4_floor: `True`
- bindings_gain_vs_baseline: `True`
- claims_true_tier4_floor: `True`
- claims_true_gain_vs_baseline: `True`
- claims_false_tier4_floor: `True`
- claims_false_gain_vs_baseline: `True`
- reasoning_unique_tier4_floor: `True`
- reasoning_unique_gain_vs_baseline: `True`
- reasoning_abstention_tier4_floor: `True`
- reasoning_abstention_baseline_floor: `True`
- false_accept_limit: `True`

## Limits

- Controlled Tier-4 semantic pilot: 3000 grounded concepts over 3000 learned word concepts (legacy Tier-3 1200 + real train word types + transparent synthetic fill if licensed pool insufficient); legacy Tier-3 1000 mappings preserved; no WordNet/Wiktionary/external dictionaries/network; no real-world dictionary semantics and no grammar discovery claim.
- Baseline is frozen Tier-3 1000-entry runtime on identical fresh Tier-4 public items; historical Transformer baselines are read-only references on a different task; matched final comparison remains R169.
- Scaling metrics measured explicitly; no training/neural encoder/external adapter/LLM; no semantic authority/veto; promotion NONE; human semantic audit pending.
