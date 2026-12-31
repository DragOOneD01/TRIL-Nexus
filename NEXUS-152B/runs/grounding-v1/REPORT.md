# NEXUS-152B — ACADEMY_SEMANTIC_GROUNDING_PILOT

Production promotion — none.
Bounded semantic-grounding pilot: public structured evidence graphs + J1–J8 justification predicates + contrast/gap probes; frozen 151 proposal arm filtered by justification; no GSM8K data; official test untouched.

capability_result — `PASS`
provenance_status — `VERIFIED`
promotion — `NONE`.

## Scope (important)

- 152B is a **component pilot** with PUBLIC structured evidence graphs supplied alongside independent natural-language questions; raw-language-to-evidence extraction is NOT implemented yet.
- The exposed 50-row GSM8K diagnostic was NOT used/selected on; official GSM8K test was not accessed.
- No training, no weight/threshold/core change, no external LLM or internet oracle.

## Justification component results

- Fresh independent eval cases: `64`; contrast candidates: `320`
- Justified target acceptance: `64/64` (false rejects `0`, wrong accepted `0`)
- Contrast accepted (false accepts): `0/320`; status counts `{'UNJUSTIFIED': 320}`
- Justified accept rate: `1.0`; contrast false accept rate: `0.0`

## Evidence-gap probes

- Total `16`; active abstention with evidence_need `16/16`; status match `16/16`; false accepts `0`
- Status counts: `{'INSUFFICIENT_EVIDENCE': 12, 'CONFLICT': 4}`
- Evidence-need examples: `[{'case_id': 'gap-missing_quantity-945185cf5845', 'gap_type': 'missing_quantity', 'status': 'INSUFFICIENT_EVIDENCE', 'evidence_need': ['missing_quantity_observation:q1']}, {'case_id': 'gap-conflict-69f53d5fcb15', 'gap_type': 'conflict', 'status': 'CONFLICT', 'evidence_need': ['resolve_conflict:c0:conflicting_quantity_observations']}, {'case_id': 'gap-missing_relation-cb966a06f116', 'gap_type': 'missing_relation', 'status': 'INSUFFICIENT_EVIDENCE', 'evidence_need': ['relation_support_for_goal_target:v0']}, {'case_id': 'gap-missing_goal-a7e6fdb8b420', 'gap_type': 'missing_goal', 'status': 'INSUFFICIENT_EVIDENCE', 'evidence_need': ['goal_specification']}, {'case_id': 'gap-missing_quantity-805f86b923e8', 'gap_type': 'missing_quantity', 'status': 'INSUFFICIENT_EVIDENCE', 'evidence_need': ['missing_quantity_observation:q1']}, {'case_id': 'gap-conflict-44fa828bdb8b', 'gap_type': 'conflict', 'status': 'CONFLICT', 'evidence_need': ['resolve_conflict:c0:conflicting_quantity_observations']}]`

## Frozen 151 proposal arm (if executed)

- Metrics: `{'executed': True, 'total': 64, 'justified_correct': 63, 'justified_wrong': 0, 'active_abstentions': 1, 'raw_top_executable': 64, 'raw_top_correct': 59, 'status_counts': {'abstained_active': 1, 'justified_answer': 63}, 'note': 'frozen 151 slot model proposals filtered by semantic justification; no model weight/threshold changes'}`

## Gates

- evidence_schema_selfcheck: `True`
- grounding_schema_selfcheck: `True`
- design_docs_present: `True`
- fresh_eval_hashes_unique: `True`
- fresh_eval_disjoint_from_prior_nlsynth: `True`
- gap_probes_disjoint_from_eval: `True`
- fresh_eval_evidence_consistent: `True`
- contrast_generation_ge_2_per_case: `True`
- contrast_candidates_structurally_executable: `True`
- contrast_candidates_wrong_answer: `True`
- justified_accept_rate_100: `True`
- contrast_zero_unjustified_accepts: `True`
- gap_probes_active_abstention_with_evidence_need_100: `True`
- gap_probes_status_matches_expected: `True`
- gap_zero_false_accepts: `True`
- trace_hash_present_all: `True`
- no_gold_leakage_in_justifier: `True`
- proposal_arm_executed: `True`
- proposal_arm_only_justified_answers: `True`
- proposal_arm_no_false_accepts: `True`
- proposal_checkpoint_integrity: `True`
- lineage_checkpoints_unchanged: `True`
- historical_core_unchanged: `True`
- checkpoint_integrity: `True`
- native_access_regressions: `True`
- native_retention: `True`
- no_training_performed: `True`
- no_external_llm: `True`
- official_gsm8k_test_not_accessed: `True`
- exposed_50_diagnostic_not_used_in_selection: `True`

## Limits

- This pilot validates semantic justification given public structured evidence graphs; it does NOT yet demonstrate raw natural-language evidence extraction/grounding. That is the next bounded step (e.g. NEXUS-152C) and must be tested on fresh unobserved language tasks.
- The evidence graph/relations encode public semantics (not evaluator gold numeric answers); justification checks correspondence, not arbitrary real-world truth.
- Proposal arm uses frozen NEXUS-151 slot model read-only; its accuracy is reported honestly and not tuned here.
- No GSM8K fitting; no benchmark-specific rules; no external hidden solver; `promotion = NONE`; human semantic audit pending.
