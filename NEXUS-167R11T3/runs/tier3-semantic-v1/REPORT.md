# NEXUS-167R11T3 — R11_TIER3_SEMANTIC_EXPANSION_PASSED

Production promotion — none. Tier-3 semantic-vocabulary expansion 500→1000 over expanded licensed ASDiv/MAWPS train word-type chain (1200 word concepts) + transparent public curriculum; no external dictionaries/network; no training/neural encoder/external adapter/LLM; promotion NONE.

protocol_gates_all_true — `True`
capability_result — `PARTIAL`
provenance_status — `VERIFIED`
promotion — `NONE`.

## Frozen parents (read-only)

- chain statuses `{'stage_l_summary': 'STAGE_L_ORTHOGRAPHIC_EXAMS_PASSED', 'stage_w_summary': 'STAGE_W_WORD_CONCEPTS_PASSED', 'stage_p_summary': 'STAGE_P_PHRASE_CONCEPTS_PASSED', 'stage_c_summary': 'STAGE_C_COMPOSED_STRUCTURES_PASSED', 'stage_s_summary': 'STAGE_S_SEMANTIC_LAYER_PASSED', 'stage_r10_summary': 'DIAGNOSTIC_COMPLETE', 'stage_r11_summary': 'R11_TIER1_SEMANTIC_EXPANSION_PASSED', 'stage_tier2_summary': 'R11_TIER2_SEMANTIC_EXPANSION_PASSED'}`; Tier2 lexicon entries `500`
- retention: Stage L `{'predictions_equal': True, 'passed': True}`; Stage W `{'with_stage_l_predictions_equal': True, 'without_stage_l_predictions_equal': True, 'passed': True}`; Stage P `{'with_stage_w_predictions_equal': True, 'without_stage_w_predictions_equal': True, 'passed': True}`; Stage C `{'with_stage_p_predictions_equal': True, 'without_stage_p_predictions_equal': True, 'passed': True}`; Stage S `{'with_semantic_predictions_equal': True, 'structure_only_predictions_equal': True, 'passed': True}`; R11 Tier1 `{'tier1_predictions_equal': True, 'passed': True}`; Tier2 `{'tier2_predictions_equal': True, 'passed': True}`; artifacts unchanged `True`

## Tier-3 lexical + semantic lexicon acquisition

- vocabulary words `1200` (legacy Tier2 600 + new 600 real train word types); grounded concepts `1000` (legacy Tier2 500 + new 500); types `['action', 'attribute', 'category', 'context', 'entity', 'frame', 'modifier', 'object', 'process', 'property', 'quantity', 'relation', 'state']`; type counts `{'action': 72, 'attribute': 80, 'category': 120, 'context': 90, 'entity': 60, 'frame': 20, 'modifier': 70, 'object': 60, 'process': 80, 'property': 60, 'quantity': 48, 'relation': 120, 'state': 120}`
- word statuses `{'bound': 1200}`; legacy words preserved `True`; semantic statuses `{'bound': 1000}`; legacy lexicon preserved `True`; conflict fail-closed `True`; retraction roundtrip `True`

## Tier-3 fresh exams — Tier-3 1000-concept runtime

- T3 structure control `{'total': 40, 'correct': 40, 'accuracy': 1.0}`
- T3 recall `{'total': 1000, 'correct': 1000, 'accuracy': 1.0}`; unseen abstention `{'total': 25, 'correct': 25, 'accuracy': 1.0}`; false-accept `0.0`
- T3 composition `{'total': 150, 'correct': 150, 'accuracy': 1.0}`; bindings `{'total': 80, 'correct': 80, 'accuracy': 1.0}`
- T3 claims true `{'total': 60, 'correct': 60, 'accuracy': 1.0}`; false `{'total': 60, 'correct': 60, 'accuracy': 1.0}`
- T3 reasoning unique `{'total': 20, 'correct': 20, 'accuracy': 1.0}`; abstention `{'total': 30, 'correct': 30, 'accuracy': 1.0}`

## Baseline frozen Tier-2 500-entry runtime (same public items)

- baseline structure control `{'total': 40, 'correct': 1, 'accuracy': 0.025}`
- baseline recall `{'total': 1000, 'correct': 500, 'accuracy': 0.5}`; unseen `{'total': 25, 'correct': 25, 'accuracy': 1.0}`
- baseline composition `{'total': 150, 'correct': 3, 'accuracy': 0.02}`; bindings `{'total': 80, 'correct': 4, 'accuracy': 0.05}`
- baseline claims true `{'total': 60, 'correct': 1, 'accuracy': 0.016666666666666666}`; false `{'total': 60, 'correct': 3, 'accuracy': 0.05}`
- baseline reasoning unique `{'total': 20, 'correct': 0, 'accuracy': 0.0}`; abstention `{'total': 30, 'correct': 29, 'accuracy': 0.9666666666666667}`

## Scaling metrics Tier2 -> Tier3 (measured; VRAM 0/NA)

- {'vocabulary_words_tier2': 600, 'vocabulary_words_tier3': 1200, 'grounded_concepts_tier2': 500, 'grounded_concepts_tier3': 1000, 'word_journal_bytes_tier2': 78847, 'word_journal_bytes_tier3': 159819, 'lexicon_journal_bytes_tier2': 58717, 'lexicon_journal_bytes_tier3': 117581, 'word_load_seconds_tier2': 0.005177799961529672, 'word_load_seconds_tier3': 0.01164979999884963, 'lexicon_load_seconds_tier2': 0.0018369000172242522, 'lexicon_load_seconds_tier3': 0.00410550000378862, 'legacy_word_refresh_seconds': 0.001990300021134317, 'new_word_acquisition_seconds': 0.0019548999844118953, 'semantic_acquisition_seconds': 0.0011641999590210617, 'tier3_items': 1465, 'tier3_predict_seconds': 0.05033740005455911, 'tier3_latency_ms_per_item': 0.03436000003724171, 'baseline_tier2_predict_seconds': 0.38433919998351485, 'baseline_tier2_latency_ms_per_item': 0.2623475767805562, 'tier3_reload_predict_seconds': 0.3241275000036694, 'tier3_reload_predictions_equal': True, 'tracemalloc_peak_bytes': 2228028, 'tracemalloc_current_bytes': 2216827, 'vram': '0 / not applicable (no neural component)', 'memory_note': 'explicit symbolic journals; tracemalloc peak covers fresh Tier-3 word/lexicon load + predict; no process-RSS instrumentation', 'owner_machine': 'i7-6700K / 16 GB RAM / GTX 1060 6 GB', 'teacher_calls': 0, 'training_updates': 0}

## Legacy Tier-2 compatibility / semantic growth

- {'legacy_tier2_grounded_predictions_preserved': True, 'checked_blocks': ['T2_structure_control', 'T2_recall', 'T2_composition', 'T2_bindings', 'T2_claims', 'T2_reasoning'], 'semantic_growth_differences_expected': 10, 'note': 'old Tier-2 ungrounded words now grounded in Tier-3 produce expected changed predictions only on prior abstention items; legacy 500 semantics and grounded items unchanged'}

## Cold reload (Tier-3 word+lexicon journals child, no gold)

- returncode `0`; predictions equal `True`; metrics equal `True`; verified `True`

## Historical Transformer baseline reference (read-only)

- head-to-head performed `False`; historical Transformer baselines are evidence-extraction/native-answer models on real ASDiv/MAWPS questions; Tier-3 exams are controlled opaque-semantic-lexicon exams; no direct numeric comparison; future matched comparison: same corpus/split/word-type provenance preserved for future matched R169 comparison; no Transformer runtime use here

## Stage Tier-3 mastery

- structure_control_tier3_floor: `True`
- recall_tier3_floor: `True`
- recall_gain_vs_baseline: `True`
- unseen_abstention_tier3_floor: `True`
- unseen_abstention_baseline_floor: `True`
- composition_tier3_floor: `True`
- composition_gain_vs_baseline: `True`
- bindings_tier3_floor: `True`
- bindings_gain_vs_baseline: `True`
- claims_true_tier3_floor: `True`
- claims_true_gain_vs_baseline: `True`
- claims_false_tier3_floor: `True`
- claims_false_gain_vs_baseline: `True`
- reasoning_unique_tier3_floor: `True`
- reasoning_unique_gain_vs_baseline: `True`
- reasoning_abstention_tier3_floor: `True`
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
- frozen_artifacts_unchanged: `True`
- word_vocabulary_1200_bound: `True`
- legacy_word_concepts_preserved: `True`
- lexicon_entries_bound_1000: `True`
- legacy_lexicon_preserved: `True`
- lexicon_conflict_fail_closed: `True`
- lexicon_retraction_roundtrip: `True`
- legacy_tier2_grounded_predictions_preserved: `True`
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
- structure_control_tier3_floor: `True`
- recall_tier3_floor: `True`
- recall_gain_vs_baseline: `True`
- unseen_abstention_tier3_floor: `True`
- unseen_abstention_baseline_floor: `True`
- composition_tier3_floor: `True`
- composition_gain_vs_baseline: `True`
- bindings_tier3_floor: `True`
- bindings_gain_vs_baseline: `True`
- claims_true_tier3_floor: `True`
- claims_true_gain_vs_baseline: `True`
- claims_false_tier3_floor: `True`
- claims_false_gain_vs_baseline: `True`
- reasoning_unique_tier3_floor: `True`
- reasoning_unique_gain_vs_baseline: `True`
- reasoning_abstention_tier3_floor: `True`
- reasoning_abstention_baseline_floor: `True`
- false_accept_limit: `True`

## Limits

- Controlled Tier-3 semantic pilot: 1000 grounded concepts over 1200 learned word concepts (600 legacy Tier-2 + 600 new real train word types); legacy Tier-2 500 mappings preserved; new concepts receive opaque typed atoms via transparent public curriculum (new types process/attribute/modifier/frame); no WordNet/Wiktionary/external dictionaries/network; no real-world dictionary semantics and no grammar discovery claim.
- Baseline is frozen Tier-2 500-entry runtime on identical fresh Tier-3 public items; historical Transformer baselines are read-only references on a different task; matched final comparison remains R169.
- Scaling metrics measured explicitly; stop criteria/next tiers per DESIGN_R11_SCALING.md; no training/neural encoder/external adapter/LLM; no semantic authority/veto; promotion NONE; human semantic audit pending.
