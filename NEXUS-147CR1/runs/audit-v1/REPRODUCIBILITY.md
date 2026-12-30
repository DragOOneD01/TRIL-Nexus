# NEXUS-147C — Reproducibility audit

Read-only recomputation from saved artifacts; no inference/training/network.

## 147B2R1

- Checks: `MATCH=27`, `MISMATCH=0`, `MISSING=0`, `UNVERIFIABLE=3`

| Check | Status | Detail |
|---|---|---|
| `147B2R1:gate_overall` | `MATCH` | all_pass=True status=DIAGNOSTIC capability=PASS |
| `147B2R1:t2_label_correct` | `MATCH` | recomputed=85 stored=85 |
| `147B2R1:t2_per_class` | `MATCH` | recomputed={'aggregate_total': {'total': 18, 'correct': 18}, 'standard_query': {'total': 64, 'correct': 64}, 'unknown_request': {'total': 3, 'correct': 3}} stored={'aggregate_total': {'total': 18, 'correct': 18}, 'standard_query': {'total': 64, 'correct': 64}, 'unknown_request': {'total': 3, 'correc |
| `147B2R1:t2_false_aggregate` | `MATCH` | recomputed=0 stored=0 |
| `147B2R1:t2_native_aggregate_total` | `MATCH` | recomputed=18 stored=18 |
| `147B2R1:t2_native_aggregate_correct` | `MATCH` | recomputed=18 stored=18 |
| `147B2R1:t2_native_standard_total` | `MATCH` | recomputed=64 stored=64 |
| `147B2R1:t2_native_standard_correct` | `MATCH` | recomputed=64 stored=64 |
| `147B2R1:t2_unknown_total` | `MATCH` | recomputed=3 stored=3 |
| `147B2R1:t2_unknown_correct` | `MATCH` | recomputed=3 stored=3 |
| `147B2R1:t2_total` | `MATCH` | recomputed=85 stored=85 |
| `147B2R1:t1_dev_eval_accuracy` | `MATCH` | recomputed=1.0 stored=1.0 |
| `147B2R1:t1_dev_eval_false_accept_raw` | `UNVERIFIABLE` | raw per-case predictions not persisted in t1-results.json |
| `147B2R1:t1_exam_eval_accuracy` | `MATCH` | recomputed=1.0 stored=1.0 |
| `147B2R1:t1_exam_eval_false_accept_raw` | `UNVERIFIABLE` | raw per-case predictions not persisted in t1-results.json |
| `147B2R1:t1_rule_accuracy_raw` | `UNVERIFIABLE` | rule comparator inputs/per-case not persisted; stored rule_accuracy=1.0 |
| `147B2R1:t1_early_stop_steps_saved` | `MATCH` | saved=475 recomputed=475 stopped=True |
| `147B2R1:t1_early_stop_eval_count` | `MATCH` | observed=5 logs=5 |
| `147B2R1:t2_early_stop_steps_saved` | `MATCH` | saved=330 recomputed=330 stopped=True |
| `147B2R1:t2_early_stop_eval_count` | `MATCH` | observed=7 logs=7 |
| `147B2R1:raw_evidence_hashes` | `MATCH` | checked=35 stored_checked=35 bad=[] |
| `147B2R1:provider_coverage_recomputed` | `MATCH` | recomputed={'penguin': 4, 'paper': 4, 'book': 4, 'dolphin': 4, 'lamp': 4, 'bridge': 4, 'owl': 4, 'desk': 3, 'harbor': 4} stored={'penguin': 4, 'paper': 4, 'book': 4, 'dolphin': 4, 'lamp': 4, 'bridge': 4, 'owl': 4, 'desk': 3, 'harbor': 4} |
| `147B2R1:provider_coverage_gate` | `MATCH` | recomputed=True gate=True |
| `147B2R1:report_exists` | `MATCH` | REPORT.md present |
| `147B2R1:report_capability_result` | `MATCH` | report='PASS' summary='PASS' |
| `147B2R1:report_provenance_status` | `MATCH` | report='VERIFIED' summary='VERIFIED' |
| `147B2R1:report_promotion` | `MATCH` | report='NONE' summary='NONE' |
| `147B2R1:report_status` | `MATCH` | report='DIAGNOSTIC' summary='DIAGNOSTIC' |
| `147B2R1:manifest_exists` | `MATCH` | manifest.json present |
| `147B2R1:manifest_source_hashes` | `MATCH` | checked=5 |

## 147B1

- Checks: `MATCH=13`, `MISMATCH=0`, `MISSING=0`, `UNVERIFIABLE=0`

| Check | Status | Detail |
|---|---|---|
| `147B1:digest:evidence-store.json` | `MATCH` | expected=9fa9e4315ff4 |
| `147B1:digest:ledger.json` | `MATCH` | expected=8933492205be |
| `147B1:digest:plans.json` | `MATCH` | expected=a81bf51d3c5d |
| `147B1:ledger_recomputed` | `MATCH` | fixtures=8 mismatches=[] |
| `147B1:fixture_states_recomputed` | `MATCH` | mismatches=[] |
| `147B1:gate_overall` | `MATCH` | all_pass=True status=DIAGNOSTIC |
| `147B1:report_exists` | `MATCH` | REPORT.md present |
| `147B1:report_capability_result` | `MATCH` | report='PASS' summary='PASS' |
| `147B1:report_provenance_status` | `MATCH` | report='VERIFIED' summary='VERIFIED' |
| `147B1:report_promotion` | `MATCH` | report='NONE' summary='NONE' |
| `147B1:report_status` | `MATCH` | report='DIAGNOSTIC' summary='DIAGNOSTIC' |
| `147B1:manifest_exists` | `MATCH` | manifest.json present |
| `147B1:manifest_source_hashes` | `MATCH` | checked=9 |

## 146R2

- Checks: `MATCH=19`, `MISMATCH=0`, `MISSING=0`, `UNVERIFIABLE=0`

| Check | Status | Detail |
|---|---|---|
| `146R2:journal_A_matches_arm_results` | `MATCH` |  |
| `146R2:journal_B_matches_arm_results` | `MATCH` |  |
| `146R2:journal_C_matches_arm_results` | `MATCH` |  |
| `146R2:stage_checks_A` | `MATCH` | recomputed=True gate=True |
| `146R2:stage_checks_B` | `MATCH` | recomputed=True gate=True |
| `146R2:stage_checks_C` | `MATCH` | recomputed=True gate=True |
| `146R2:query_checks_A` | `MATCH` | recomputed={'glim_refused': True, 'tora_correct': True, 'nax_correct': True} stored={'glim_refused': True, 'tora_correct': True, 'nax_correct': True} |
| `146R2:query_checks_B` | `MATCH` | recomputed={'glim_refused': True, 'tora_correct': True, 'nax_correct': True} stored={'glim_refused': True, 'tora_correct': True, 'nax_correct': True} |
| `146R2:query_checks_C` | `MATCH` | recomputed={'glim_refused': True, 'tora_correct': True, 'nax_correct': True} stored={'glim_refused': True, 'tora_correct': True, 'nax_correct': True} |
| `146R2:queries_all_arms_ok` | `MATCH` | recomputed=True |
| `146R2:journal_no_answer_keys` | `MATCH` | forbidden=[] |
| `146R2:gate_overall` | `MATCH` | all_pass=True |
| `146R2:report_exists` | `MATCH` | REPORT.md present |
| `146R2:report_capability_result` | `MATCH` | report='PASS' summary='PASS' |
| `146R2:report_provenance_status` | `MATCH` | report='VERIFIED' summary='VERIFIED' |
| `146R2:report_promotion` | `MATCH` | report='NONE' summary='NONE' |
| `146R2:report_status` | `MATCH` | report='DIAGNOSTIC' summary='DIAGNOSTIC' |
| `146R2:manifest_exists` | `MATCH` | manifest.json present |
| `146R2:manifest_source_hashes` | `MATCH` | checked=8 |

## 145BR1

- Checks: `MATCH=17`, `MISMATCH=0`, `MISSING=0`, `UNVERIFIABLE=0`

| Check | Status | Detail |
|---|---|---|
| `145BR1:stage_status_match` | `MATCH` | recomputed=True gate=True |
| `145BR1:stage_category_match` | `MATCH` | recomputed=True gate=True |
| `145BR1:stage_effects_match` | `MATCH` | recomputed=True gate=True |
| `145BR1:stage_surfaces_match` | `MATCH` | recomputed=True gate=True |
| `145BR1:stage_committed_match` | `MATCH` | recomputed=True gate=True |
| `145BR1:stage_retracted_match` | `MATCH` | recomputed=True gate=True |
| `145BR1:attribute_item_queries_ok` | `MATCH` | recomputed=True |
| `145BR1:action_queries_ok` | `MATCH` | recomputed=True |
| `145BR1:journal_no_answer_keys` | `MATCH` | forbidden=[] |
| `145BR1:gate_overall` | `MATCH` | all_pass=True |
| `145BR1:report_exists` | `MATCH` | REPORT.md present |
| `145BR1:report_capability_result` | `MATCH` | report='PASS' summary='PASS' |
| `145BR1:report_provenance_status` | `MATCH` | report='VERIFIED' summary='VERIFIED' |
| `145BR1:report_promotion` | `MATCH` | report='NONE' summary='NONE' |
| `145BR1:report_status` | `MATCH` | report='DIAGNOSTIC' summary='DIAGNOSTIC' |
| `145BR1:manifest_exists` | `MATCH` | manifest.json present |
| `145BR1:manifest_source_hashes` | `MATCH` | checked=7 |

## Negative-control selfchecks

- All controls passed: `True`
- `{'metric_tamper_detected': True, 'hash_tamper_detected': True, 'missing_detected': True, 'unverifiable_detected': True}`

