# NEXUS-167R5R4 — STAGE_L_ORTHOGRAPHIC_EXAMS_PASSED

Production promotion — none. Stage-L-only explicit LetterConcept exams; no W/P/C; no external adapter; no neural encoder; no LLM.

protocol_gates_all_true — `True`
capability_result — `PARTIAL`
provenance_status — `VERIFIED`
promotion — `NONE`.

## Explicit letter concept acquisition

- forms taught: `52/52`
- acquisition statuses: `{'bound': 52}`
- conflict probe: `{'status': 'conflict', 'existing_target': 0, 'proposed_target': 1}`; fail-closed: `True`
- orthographic memory taught: `200` records; all_ok `True`

## Independent orthographic exams (approved floors)

- approved floors: `{'L1_identity': 0.95, 'L1_discrimination': 0.95, 'L2_binding': 0.9, 'L2_order': 0.9, 'L3_compose': 0.9, 'L3_order': 0.9, 'L4_recall': 0.9, 'L4_reconstruct': 0.9, 'L4_repair': 0.9, 'L4_abstention': 0.9}`; max_false_accept `0.05`
- L1: `{'identity_accuracy': {'total': 52, 'correct': 52, 'accuracy': 1.0}, 'discrimination_accuracy': {'total': 400, 'correct': 400, 'accuracy': 1.0}, 'unknown_abstention_accuracy': {'total': 5, 'correct': 5, 'accuracy': 1.0}, 'false_accept_rate': 0.0}`
- L2: `{'binding_exact': {'total': 200, 'correct': 200, 'accuracy': 1.0}, 'order_exact': {'total': 100, 'correct': 100, 'accuracy': 1.0}, 'letter_at_accuracy': {'total': 100, 'correct': 100, 'accuracy': 1.0}, 'abstention_on_ambiguity': {'total': 18, 'correct': 18, 'accuracy': 1.0}, 'false_accept_rate': 0.0}`
- L3: `{'compose_exact': {'total': 84, 'correct': 84, 'accuracy': 1.0}, 'order_discrimination_accuracy': {'total': 160, 'correct': 160, 'accuracy': 1.0}, 'false_accept_rate': 0.0}`
- L4: `{'memory_recall_exact': {'total': 200, 'correct': 200, 'accuracy': 1.0}, 'reconstruction_exact': {'total': 80, 'correct': 80, 'accuracy': 1.0}, 'verify_exact': {'total': 40, 'correct': 40, 'accuracy': 1.0}, 'repair_exact': {'total': 80, 'correct': 80, 'accuracy': 1.0}, 'abstention_on_insufficient_evidence': {'total': 70, 'correct': 70, 'accuracy': 1.0}, 'false_accept_rate': 0.0}`
- mastery: `{'L1_identity_passed': True, 'L1_discrimination_passed': True, 'L2_binding_passed': True, 'L2_order_passed': True, 'L3_compose_passed': True, 'L3_order_passed': True, 'L4_recall_passed': True, 'L4_reconstruct_passed': True, 'L4_repair_passed': True, 'L4_abstention_passed': True, 'false_accept_passed': True}`
- all mastery: `True`

## Cold reload child (no gold passed)

- returncode `0`; predictions equal `True`; metrics equal `True`; verified `True`

## Historical masked-character benchmark (reference only)

- `{'present': True, 'path': 'F:\\Project Wall-E\\components\\TRIL-Nexus\\NEXUS-167R3R2\\runs\\stage-l-diagnostic-r2-v1\\summary.json', 'sha256': 'c8a0f239596649cad6972c0f808908ce39ef224f1e0ce181d4d34f4df5344332', 'status': 'STAGE_L_MASTERY_NOT_REACHED_DIAGNOSTIC_COMPLETE', 'capability_result': 'FAIL', 'provenance_status': 'VERIFIED', 'best_arm': 'masked_bgru128', 'best_accuracy': 0.3525065963060686, 'historical_threshold': 0.4, 'note': 'masked-character benchmark kept historical only; not rerun and not sole Stage-L mastery proof'}`

## Checks

- selfcheck: `True`
- license_acknowledged: `True`
- source_corpus_present: `True`
- source_license_present: `True`
- corpus_valid_rows_ge_1: `True`
- splits_unique: `True`
- splits_disjoint: `True`
- no_exposed50_overlap_in_splits: `True`
- word_type_split_valid: `True`
- explicit_letter_associations_acquired: `True`
- conflict_fail_closed: `True`
- memory_teach_all_ok: `True`
- L1_mastery: `True`
- L2_mastery: `True`
- L3_mastery: `True`
- L4_mastery: `True`
- false_accept_limit: `True`
- all_exam_mastery: `True`
- cold_reload_verified: `True`
- historical_masked_reference_present: `True`
- no_downstream_stages_in_version: `True`
- no_stage_w_p_c_executed: `True`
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

- Controlled explicit algorithm/letter-concept space, not a learned visual glyph recognizer or general language model: letter forms are single-character symbols; identity/order/composition/repair are exact operations; masked-character benchmark is cited historically only (threshold 0.40).
- L1-L3 use learned form associations + explicit positional/order operations; L4 uses taught concept sequences and public candidate/evidence sets; ambiguous cases must abstain. Real held-out word letter sequences and synthetic sequences are both included; no raw question text stored.
- No Stage W/P/C; no external alias adapter; no neural training/LLM; historical core/checkpoints/access/retention checked read-only; promotion NONE; human semantic audit pending.
