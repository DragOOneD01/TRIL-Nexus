# NEXUS-147D — PARTIAL_OR_FAILED

Production promotion — none.
NEXUS-147D: B2 redesign with per-case observability, internet ablation, held-out natural phrasings and preregistered gate criteria.

capability_result — `PARTIAL`
provenance_status — `VERIFIED`
promotion — `NONE`.

## Gates

- all_components_present: `True`
- all_interface_markers: `True`
- checkpoint_integrity: `True`
- historical_core_unchanged: `True`
- native_access_regressions: `True`
- native_retention: `True`
- hrl_frontier_frozen: `True`
- preregistration_present: `True`
- t1_provider_coverage: `True`
- t1_raw_evidence_verified: `True`
- t1_live_acquisition: `True`
- t1_exam_accuracy: `True`
- t1_false_accept_zero: `True`
- t1_rule_baseline_lower: `False`
- t1_internet_ablation_drop: `False`
- t1_early_stop_respected: `True`
- t1_parameters_bounded: `True`
- t2_aggregate_selfcheck: `True`
- t2_early_stop_selfcheck: `True`
- t2_early_stop_respected: `True`
- t2_aggregate_recall: `True`
- t2_standard_accuracy: `True`
- t2_unknown_accuracy: `True`
- t2_no_false_aggregate: `True`
- t2_native_aggregate_correct: `True`
- t2_native_standard_correct: `True`
- t2_zero_exact_train_overlap: `True`
- t2_parameters_bounded: `True`
- observability_recomputed_from_saved_cases: `True`

## Preregistration

- Hash: `12324b13f97c5dce92c8518bbb12376249004d3419f4f898b2bb8cebdfd4d47b`
- File: `F:\Project Wall-E\components\TRIL-Nexus\NEXUS-147D\runs\d-v1\PREREGISTRATION.md`

## T1 metrics

`{"dev": {"accuracy": 1.0, "false_accept": 0, "per_class": {"INVALID": {"accuracy": 1.0, "correct": 576, "total": 576}, "UNVERIFIED": {"accuracy": 1.0, "correct": 168, "total": 168}, "VERIFIED": {"accuracy": 1.0, "correct": 24, "total": 24}}, "total": 768}, "exam": {"accuracy": 1.0, "false_accept": 0, "per_class": {"INVALID": {"accuracy": 1.0, "correct": 576, "total": 576}, "UNVERIFIED": {"accuracy": 1.0, "correct": 168, "total": 168}, "VERIFIED": {"accuracy": 1.0, "correct": 24, "total": 24}}, "total": 768}, "train": {"accuracy": 1.0, "false_accept": 0, "per_class": {"INVALID": {"accuracy": 1.0, "correct": 576, "total": 576}, "UNVERIFIED": {"accuracy": 1.0, "correct": 168, "total": 168}, "VERIFIED": {"accuracy": 1.0, "correct": 24, "total": 24}}, "total": 768}}`

## T2 metrics

`{"false_aggregate": 0, "label_correct": 79, "native_aggregate_correct": 60, "native_aggregate_total": 60, "native_standard_correct": 16, "native_standard_total": 16, "per_class": {"aggregate_total": {"correct": 60, "total": 60}, "standard_query": {"correct": 16, "total": 16}, "unknown_request": {"correct": 3, "total": 3}}, "total": 79, "unknown_correct": 3, "unknown_total": 3}`

## Overlap audit

`{"by_class": {"aggregate_total": {"exact_in_train": 0, "exam_cases": 60, "token_coverage": 0.8275862068965517}, "standard_query": {"exact_in_train": 0, "exam_cases": 16, "token_coverage": 0.8571428571428571}, "unknown_request": {"exact_in_train": 0, "exam_cases": 3, "token_coverage": 0.7272727272727273}}, "exact_text_overlap": 0}`

## Observability

- Metrics recomputed from saved cases: `True`
- Details: `{"all_match": true, "checks": {"t1_ablation": true, "t1_accuracy": true, "t1_false_accept": true, "t1_rule": true, "t2_metrics": true}}`

## Scope and limits

- T1 labels remain a declared weighted synthetic trust policy over real public provider packs; not external web truth. Rule baseline and internet ablation are explicit validity controls.
- T2 exam uses manually authored held-out natural phrasings with zero exact train-text overlap; exact/token overlap is reported; bounded template/vocabulary distribution, not open-domain NLU.
- Per-case predictions/features are persisted for audit; no external LLM; promotion NONE; human semantic audit pending.

