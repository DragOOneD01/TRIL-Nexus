# NEXUS-167R11R1 — R11_TIER1_SEMANTIC_EXPANSION_PASSED

Production promotion — none. Tier-1 semantic-vocabulary expansion 24→100 over existing licensed ASDiv/MAWPS train word-type chain + transparent public curriculum; no external dictionaries/network; no training/neural encoder/external adapter/LLM; promotion NONE.

protocol_gates_all_true — `True`
capability_result — `PARTIAL`
provenance_status — `VERIFIED`
promotion — `NONE`.

## Frozen parents (read-only)

- chain statuses `{'stage_l_summary': 'STAGE_L_ORTHOGRAPHIC_EXAMS_PASSED', 'stage_w_summary': 'STAGE_W_WORD_CONCEPTS_PASSED', 'stage_p_summary': 'STAGE_P_PHRASE_CONCEPTS_PASSED', 'stage_c_summary': 'STAGE_C_COMPOSED_STRUCTURES_PASSED', 'stage_s_summary': 'STAGE_S_SEMANTIC_LAYER_PASSED', 'stage_r10_summary': 'DIAGNOSTIC_COMPLETE'}`; R10 totals `{'total': 100, 'correct': 100, 'correct_abstentions': 40, 'overaccepts': 0, 'missed_positives': 0, 'wrong_ok': 0, 'accuracy': 1.0}`; audit `AUDIT_COMPLETE`
- retention re-execution: Stage L `{'predictions_equal': True, 'passed': True}`; Stage W `{'with_stage_l_predictions_equal': True, 'without_stage_l_predictions_equal': True, 'passed': True}`; Stage P `{'with_stage_w_predictions_equal': True, 'without_stage_w_predictions_equal': True, 'passed': True}`; Stage C `{'with_stage_p_predictions_equal': True, 'without_stage_p_predictions_equal': True, 'passed': True}`; Stage S `{'with_semantic_predictions_equal': True, 'structure_only_predictions_equal': True, 'passed': True}`; R10 `{'status': 'DIAGNOSTIC_COMPLETE', 'baseline_totals_preserved': True}`; artifacts unchanged `True`

## Tier-1 semantic lexicon acquisition

- grounded concepts `100` (legacy 24 + new 76); vocabulary words `180`; types `['action', 'entity', 'object', 'property', 'quantity']`; type counts `{'action': 24, 'entity': 20, 'object': 20, 'property': 20, 'quantity': 16}`
- statuses `{'bound': 100}`; legacy 24 preserved `True`; conflict fail-closed `True`; retraction roundtrip `True`; acquisition seconds `0.000152`

## Tier-1 fresh exams — Tier-1 100-concept runtime

- T1 structure control `{'total': 20, 'correct': 20, 'accuracy': 1.0}`
- T1 recall `{'total': 100, 'correct': 100, 'accuracy': 1.0}`; unseen abstention `{'total': 20, 'correct': 20, 'accuracy': 1.0}`; false-accept `0.0`
- T1 composition `{'total': 60, 'correct': 60, 'accuracy': 1.0}`; bindings `{'total': 40, 'correct': 40, 'accuracy': 1.0}`
- T1 claims true `{'total': 25, 'correct': 25, 'accuracy': 1.0}`; false rejection `{'total': 25, 'correct': 25, 'accuracy': 1.0}`
- T1 reasoning unique `{'total': 12, 'correct': 12, 'accuracy': 1.0}`; abstention `{'total': 18, 'correct': 18, 'accuracy': 1.0}`

## Baseline frozen R9 24-entry runtime (same public items)

- baseline structure control `{'total': 20, 'correct': 20, 'accuracy': 1.0}`
- baseline recall `{'total': 100, 'correct': 24, 'accuracy': 0.24}`; unseen abstention `{'total': 20, 'correct': 20, 'accuracy': 1.0}`
- baseline composition `{'total': 60, 'correct': 0, 'accuracy': 0.0}`; bindings `{'total': 40, 'correct': 0, 'accuracy': 0.0}`
- baseline claims true `{'total': 25, 'correct': 0, 'accuracy': 0.0}`; false `{'total': 25, 'correct': 0, 'accuracy': 0.0}`
- baseline reasoning unique `{'total': 12, 'correct': 0, 'accuracy': 0.0}`; abstention `{'total': 18, 'correct': 18, 'accuracy': 1.0}`

## Scaling metrics (measured; VRAM 0/NA)

- {'vocabulary_words': 180, 'grounded_concepts_tier0': 24, 'grounded_concepts_tier1': 100, 'lexicon_journal_bytes_tier0': 3243, 'lexicon_journal_bytes_tier1': 12043, 'lexicon_load_seconds_tier0': 0.00029910000739619136, 'lexicon_load_seconds_tier1': 0.0003877999843098223, 'acquisition_seconds_tier1': 0.00015159999020397663, 'tier1_items': 320, 'tier1_predict_seconds': 0.024435699975583702, 'tier1_latency_ms_per_item': 0.07636156242369907, 'baseline24_predict_seconds': 0.021103499981109053, 'baseline24_latency_ms_per_item': 0.06594843744096579, 'tier1_reload_predict_seconds': 0.24145529995439574, 'tier1_reload_predictions_equal': True, 'tracemalloc_peak_bytes': 715257, 'tracemalloc_current_bytes': 703196, 'vram': '0 / not applicable (no neural component)', 'memory_note': 'explicit symbolic journals; tracemalloc peak covers fresh lexicon load + Tier-1 predict; no process-RSS instrumentation', 'owner_machine': 'i7-6700K / 16 GB RAM / GTX 1060 6 GB', 'teacher_calls': 0, 'training_updates': 0}

## Legacy compatibility / semantic growth

- {'legacy_grounded_predictions_preserved': True, 'checked_blocks': ['S0_structure_control', 'S1_recall', 'S2_composition', 'S2_bindings', 'S2_variants', 'S4_reconstruct', 'S4_repair', 'S3_verify_claims(s3-true/s3-false)'], 'semantic_growth_differences_expected': 20, 'note': 'old ungrounded words now grounded in Tier-1 produce expected changed predictions only on prior abstention items; legacy 24 semantics and grounded items unchanged'}

## Cold reload (Tier-1 lexicon journal child, no gold)

- returncode `0`; predictions equal `True`; metrics equal `True`; verified `True`

## Historical Transformer baseline reference (read-only)

- 164B `{'path': 'F:\\Project Wall-E\\components\\TRIL-Nexus\\NEXUS-164B\\runs\\semantic-acq-v1\\summary.json', 'sha256': '38be2aae47ac73d45dbf26d3d58d5c0b55bda1c88c61b8a67884a319f7e8624a', 'version': 'NEXUS-164B', 'status': 'SEMANTIC_COMPETENCY_PILOT_COMPLETE', 'capability_result': 'PARTIAL', 'provenance_status': 'VERIFIED', 'promotion': 'NONE', 'corpus_sha256': '3a3dd956dd7416580ef05cd347d0f292dcdecc1cef945aace85560aa419b9b87', 'splits_salt': 'NEXUS-158A', 'dev_extraction': {'total': 233, 'extraction_exact_rate': 0.6609442060085837, 'raw_answer_correct': 159}, 'sealed_extraction': {'total': 271, 'extraction_exact_rate': 0.6014760147601476, 'raw_answer_correct': 174}, 'dev_end2end': {'total': 233, 'exact_accuracy': 0.6051502145922747, 'correct': 141, 'wrong': 24, 'active_abstentions': 68}, 'sealed_end2end': {'total': 271, 'exact_accuracy': 0.5129151291512916, 'correct': 139, 'wrong': 27, 'active_abstentions': 105}}`
- 166B `{'path': 'F:\\Project Wall-E\\components\\TRIL-Nexus\\NEXUS-166B\\runs\\conceptmemory-real-v1\\summary.json', 'sha256': 'cb20a821351e18a521306a67574fe7e0248e6f136c22a5938ca55261e60d5d42', 'version': 'NEXUS-166B', 'status': 'REAL_LANGUAGE_CONCEPTMEMORY_PILOT_COMPLETE', 'capability_result': 'PARTIAL', 'provenance_status': 'VERIFIED', 'promotion': 'NONE', 'corpus_sha256': '3a3dd956dd7416580ef05cd347d0f292dcdecc1cef945aace85560aa419b9b87', 'splits_salt': 'NEXUS-158A', 'dev_extraction': {'total': 233, 'extraction_exact_rate': 0.6738197424892703, 'raw_answer_correct': 161}, 'sealed_extraction': {'total': 271, 'extraction_exact_rate': 0.5830258302583026, 'raw_answer_correct': 172}, 'dev_end2end': {'total': 233, 'exact_accuracy': 0.6180257510729614, 'correct': 144, 'wrong': 25, 'active_abstentions': 64}, 'sealed_end2end': {'total': 271, 'exact_accuracy': 0.5571955719557196, 'correct': 151, 'wrong': 36, 'active_abstentions': 84}}`
- head-to-head performed: `False`; historical Transformer baselines are evidence-extraction/native-answer models on real ASDiv/MAWPS questions; R11 Tier-1 exams are controlled opaque-semantic-lexicon exams; direct numeric comparison would be apples-to-oranges; future matched comparison: same licensed corpus/split/word-type provenance preserved for future matched final exam R169 against frozen Transformer baseline artifacts; no training or use of Transformer at runtime here

## Stage Tier-1 mastery

- structure_control_tier1_floor: `True`
- structure_control_baseline_floor: `True`
- recall_tier1_floor: `True`
- recall_gain_vs_baseline: `True`
- unseen_abstention_tier1_floor: `True`
- unseen_abstention_baseline_floor: `True`
- composition_tier1_floor: `True`
- composition_gain_vs_baseline: `True`
- bindings_tier1_floor: `True`
- bindings_gain_vs_baseline: `True`
- claims_true_tier1_floor: `True`
- claims_true_gain_vs_baseline: `True`
- claims_false_tier1_floor: `True`
- claims_false_gain_vs_baseline: `True`
- reasoning_unique_tier1_floor: `True`
- reasoning_unique_gain_vs_baseline: `True`
- reasoning_abstention_tier1_floor: `True`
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
- r11_audit_verified: `True`
- stage_l_competence_retained: `True`
- stage_w_competence_retained: `True`
- stage_p_competence_retained: `True`
- stage_c_competence_retained: `True`
- stage_s_competence_retained: `True`
- stage_r10_baseline_preserved: `True`
- frozen_artifacts_unchanged: `True`
- lexicon_entries_bound_100: `True`
- legacy_lexicon_preserved: `True`
- lexicon_conflict_fail_closed: `True`
- lexicon_retraction_roundtrip: `True`
- legacy_grounded_predictions_preserved: `True`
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
- structure_control_tier1_floor: `True`
- structure_control_baseline_floor: `True`
- recall_tier1_floor: `True`
- recall_gain_vs_baseline: `True`
- unseen_abstention_tier1_floor: `True`
- unseen_abstention_baseline_floor: `True`
- composition_tier1_floor: `True`
- composition_gain_vs_baseline: `True`
- bindings_tier1_floor: `True`
- bindings_gain_vs_baseline: `True`
- claims_true_tier1_floor: `True`
- claims_true_gain_vs_baseline: `True`
- claims_false_tier1_floor: `True`
- claims_false_gain_vs_baseline: `True`
- reasoning_unique_tier1_floor: `True`
- reasoning_unique_gain_vs_baseline: `True`
- reasoning_abstention_tier1_floor: `True`
- reasoning_abstention_baseline_floor: `True`
- false_accept_limit: `True`

## Limits

- Controlled Tier-1 semantic pilot: 100 grounded concepts over the existing 180 learned word concepts; legacy 24 R9 mappings preserved; new concepts receive opaque typed atoms via transparent public curriculum (no WordNet/Wiktionary/external dictionaries/network); no real-world dictionary semantics and no grammar discovery claim.
- Baseline comparison is against the frozen R9 24-entry lexicon on identical fresh Tier-1 public items; historical Transformer baselines are read-only references on a different task (no head-to-head claim yet); matched final comparison remains R169.
- Scaling metrics measured explicitly (acquisition/load/predict/journal bytes/tracemalloc peak; VRAM 0/NA no neural component); stop criteria and next tiers remain per DESIGN_R11_SCALING.md; no training/neural encoder/external adapter/LLM; no semantic authority/veto; promotion NONE; human semantic audit pending.
