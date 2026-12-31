# NEXUS-169B — R169B_REAL_LANGUAGE_COMPARISON_COMPLETE

Production promotion — none. Read-only matched comparison on the frozen salt=NEXUS-158A ASDiv/MAWPS split, SVAMP observed regression and exposed-50; no Transformer runtime inference/training in this run; current validated native chain has no raw-language question-to-answer interface and honestly abstains; promotion NONE.

protocol_gates_all_true — `True`
capability_result — `FAIL` (scope: current validated native chain on raw real-language questions; `FAIL_UNSUPPORTED`)
provenance_status — `VERIFIED`
promotion — `NONE`.

## Answer: where do we stand versus Transformer?

| Arm | dev extraction | dev e2e | sealed extraction | sealed e2e | SVAMP e2e | exposed-50 e2e |
|---|---:|---:|---:|---:|---:|---:|
| Transformer 164B (read-only) | 66.09% | 60.52% | 60.15% | 51.29% | 10.70% | 0.00% |
| Transformer 166B (read-only) | 67.38% | 61.80% | 58.30% | 55.72% | 10.30% | 0.00% |
| Native historical 167R2 (read-only, partial/failed) | 60.09% | 24.89% | 57.93% | 20.66% | 5.10% | 0.00% |
| Current validated native chain (L/W/P/C/S/R11 Tier1-4 + R12R1) | n/a | 0.00% (unsupported/abstain) | n/a | 0.00% (unsupported/abstain) | 0.00% (unsupported/abstain) | 0.00% (unsupported/abstain) |

## Paired deltas on identical item hash sets (pp)

- dev `transformer_166b_vs_transformer_164b`: e2e delta `+1.29 pp`, extraction delta `+1.29 pp`; both correct `128` / first-only `16` / second-only `13` / total `233`
- dev `native_historical_167r2_vs_transformer_164b`: e2e delta `-35.62 pp`, extraction delta `-6.01 pp`; both correct `54` / first-only `4` / second-only `87` / total `233`
- dev `native_historical_167r2_vs_transformer_166b`: e2e delta `-36.91 pp`, extraction delta `-7.30 pp`; both correct `52` / first-only `6` / second-only `92` / total `233`
- sealed `transformer_166b_vs_transformer_164b`: e2e delta `+4.43 pp`, extraction delta `-1.85 pp`; both correct `123` / first-only `28` / second-only `16` / total `271`
- sealed `native_historical_167r2_vs_transformer_164b`: e2e delta `-30.63 pp`, extraction delta `-2.21 pp`; both correct `51` / first-only `5` / second-only `88` / total `271`
- sealed `native_historical_167r2_vs_transformer_166b`: e2e delta `-35.06 pp`, extraction delta `-0.37 pp`; both correct `51` / first-only `5` / second-only `100` / total `271`
- svamp `transformer_166b_vs_transformer_164b`: e2e delta `-0.40 pp`, extraction delta `+0.00 pp`; both correct `65` / first-only `38` / second-only `42` / total `1000`
- svamp `native_historical_167r2_vs_transformer_164b`: e2e delta `-5.60 pp`, extraction delta `+0.00 pp`; both correct `38` / first-only `13` / second-only `69` / total `1000`
- svamp `native_historical_167r2_vs_transformer_166b`: e2e delta `-5.20 pp`, extraction delta `+0.00 pp`; both correct `36` / first-only `15` / second-only `67` / total `1000`
- exposed50 `transformer_166b_vs_transformer_164b`: e2e delta `+0.00 pp`, extraction delta `+0.00 pp`; both correct `0` / first-only `0` / second-only `0` / total `50`
- exposed50 `native_historical_167r2_vs_transformer_164b`: e2e delta `+0.00 pp`, extraction delta `+0.00 pp`; both correct `0` / first-only `0` / second-only `0` / total `50`
- exposed50 `native_historical_167r2_vs_transformer_166b`: e2e delta `+0.00 pp`, extraction delta `+0.00 pp`; both correct `0` / first-only `0` / second-only `0` / total `50`

## Native structured-evidence reference (163AR1)

- structured spec dev `{'total': 233, 'correct': 233, 'wrong': 0, 'active_abstentions': 0, 'passive_abstentions': 0, 'exact_accuracy': 1.0, 'program_exact': 233, 'status_counts': {'JUSTIFIED': 233}}`
- structured spec sealed `{'total': 271, 'correct': 271, 'wrong': 0, 'active_abstentions': 0, 'passive_abstentions': 0, 'exact_accuracy': 1.0, 'program_exact': 271, 'status_counts': {'JUSTIFIED': 271}}`
- exposed-50 raw `{'total': 50, 'correct': 0, 'wrong': 3, 'active_abstentions': 47, 'passive_abstentions': 0, 'low_confidence_abstentions': 46, 'exact_accuracy': 0.0, 'answered': 3, 'answered_accuracy': 0.0, 'threshold': 0.9953581492106119, 'status_counts': {'abstained': 47, 'verified_answer': 3}, 'raw_top_executable': 49, 'raw_top_correct': 0, 'raw_top_accuracy': 0.0, 'per_skill': {'gsm8k_exposed_diagnostic': {'total': 50, 'correct': 0, 'wrong': 3, 'abstained': 47}}}`
- SVAMP raw `{'total': 1000, 'correct': 60, 'wrong': 211, 'active_abstentions': 729, 'passive_abstentions': 0, 'low_confidence_abstentions': 728, 'exact_accuracy': 0.06, 'answered': 271, 'answered_accuracy': 0.22140221402214022, 'threshold': 0.9953581492106119, 'status_counts': {'verified_answer': 271, 'abstained': 729}, 'raw_top_executable': 999, 'raw_top_correct': 169, 'raw_top_accuracy': 0.169, 'per_skill': {'Subtraction': {'total': 531, 'correct': 31, 'wrong': 112, 'abstained': 388}, 'Addition': {'total': 195, 'correct': 5, 'wrong': 46, 'abstained': 144}, 'Multiplication': {'total': 108, 'correct': 8, 'wrong': 15, 'abstained': 85}, 'Common-Division': {'total': 165, 'correct': 16, 'wrong': 38, 'abstained': 111}, 'Common-Divison': {'total': 1, 'correct': 0, 'wrong': 0, 'abstained': 1}}}`

## Interpretation

- **Transformer 166B is best on sealed end-to-end** `55.72%` vs 164B `51.29%`; 166B improves sealed e2e by `+4.43 pp`.
- **Historical native 167R2** is far behind on the same items: sealed e2e `20.66%` vs 166B `55.72%` (delta `-35.06 pp`); its provenance is preserved as `PARTIAL_OR_FAILED`/`UNKNOWN` and it is not the current validated chain.
- **Current validated native chain** (L/W/P/C/S/R11 Tier1-4 + R12R1) has no validated raw-language question→answer interface; on real ASDiv/MAWPS/SVAMP/exposed-50 it honestly reports unsupported/abstention on every item (0 correct, 0 wrong/fabricated, 100% abstention). Its controlled synthetic suites (R12 52/52, Tier-4 3715/3715, R169-A 32/64) are not raw-language comparisons and are reported separately.
- **Native structured-evidence reference 163AR1** reaches 100% dev/sealed when given the structured evidence graph; the bottleneck is raw-language extraction/composition, not native arithmetic/VM execution. Synonyms/paradigms/raw English are not trained yet; external curriculum is a separate future step.

## Frozen parents / retention

- chain statuses `{'stage_l_summary': 'STAGE_L_ORTHOGRAPHIC_EXAMS_PASSED', 'stage_w_summary': 'STAGE_W_WORD_CONCEPTS_PASSED', 'stage_p_summary': 'STAGE_P_PHRASE_CONCEPTS_PASSED', 'stage_c_summary': 'STAGE_C_COMPOSED_STRUCTURES_PASSED', 'stage_s_summary': 'STAGE_S_SEMANTIC_LAYER_PASSED', 'stage_r10_summary': 'DIAGNOSTIC_COMPLETE', 'stage_r11_summary': 'R11_TIER1_SEMANTIC_EXPANSION_PASSED', 'stage_tier2_summary': 'R11_TIER2_SEMANTIC_EXPANSION_PASSED', 'stage_tier3_summary': 'R11_TIER3_SEMANTIC_EXPANSION_PASSED', 'stage_tier4_summary': 'R11_TIER4_SEMANTIC_EXPANSION_PASSED', 'stage_audit168_summary': 'AUDIT_COMPLETE'}`; recorded chain parent hashes ok `True`
- R12R1/audit169/R169A verified; retention L/W/P/C/S/R10/R11 Tier1-4 + R12R1 `True`; artifacts unchanged `True`

## Protocol checks

- selfcheck: `True`
- license_acknowledged: `True`
- datasets_present: `True`
- corpus_and_license_hashes_match: `True`
- split_metadata_consistent_across_arms: `True`
- arms_statuses_preserved: `True`
- arm_result_rows_replayed: `True`
- arm_summary_matches_rows: `True`
- item_hash_sets_aligned: `True`
- matched_comparison_computed: `True`
- native_current_raw_language_arm_honest: `True`
- structured_evidence_reference_recorded: `True`
- controlled_non_raw_language_reference_recorded: `True`
- parents_verified: `True`
- r12r1_audit169_r169a_verified: `True`
- chain_recorded_parent_hashes_ok: `True`
- stage_l_competence_retained: `True`
- stage_w_competence_retained: `True`
- stage_p_competence_retained: `True`
- stage_c_competence_retained: `True`
- stage_s_competence_retained: `True`
- stage_r10_baseline_preserved: `True`
- stage_r11_tier1_competence_retained: `True`
- stage_tier2_competence_retained: `True`
- stage_tier3_competence_retained: `True`
- stage_tier4_competence_retained: `True`
- stage_r12r1_competence_retained: `True`
- frozen_artifacts_unchanged: `True`
- lineage_checkpoints_unchanged: `True`
- historical_core_unchanged: `True`
- checkpoint_integrity: `True`
- native_access_regressions: `True`
- native_retention: `True`
- no_raw_question_text_stored: `True`
- no_transformer_runtime_inference: `True`
- no_training: `True`
- no_neural_encoder: `True`
- no_external_adapter: `True`
- no_external_llm: `True`
- no_network: `True`
- no_external_solver: `True`
- read_only: `True`
- promotion_none: `True`

## Limits

- Read-only matched comparison of frozen per-item result artifacts; no Transformer inference/training, no new native architecture/training, no external LLM/network; no raw question text copied into artifacts (hashes/statuses/aggregates only); no promotion; human semantic audit pending.

