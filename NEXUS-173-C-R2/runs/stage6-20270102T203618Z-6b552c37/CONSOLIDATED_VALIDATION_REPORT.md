# NEXUS-173-C-R2 — Consolidated Validation Report

Generated UTC: `20270102T203619Z`

## Status fields

- `static_review_status`: `COMPLETE_FOR_REVIEW`
- `validation_infrastructure_completeness`: `COMPLETE_FOR_REVIEW`
- `existing_supported_experimental_results`: `['F1_execution_fidelity', 'F2_evidence_fidelity', 'F8_cold_reload_justification', 'F9_missing_provenance', 'F10_non_interference', 'F3_decisive_evidence_removal', 'F4_irrelevant_evidence_removal', 'F5_evidence_substitution', 'F6_alternative_hypothesis_intervention']`
- `new_runtime_validation_by_r2_author`: `NOT_RUN`
- `owner_stage_results_present`: `True`
- `experimental_pass`: `NOT_CLAIMED`
- `cognitive_capability_promotion`: `NONE`
- `independent_evaluation`: `PENDING`

## Existing supported results

- `F1_execution_fidelity`
- `F2_evidence_fidelity`
- `F8_cold_reload_justification`
- `F9_missing_provenance`
- `F10_non_interference`
- `F3_decisive_evidence_removal`
- `F4_irrelevant_evidence_removal`
- `F5_evidence_substitution`
- `F6_alternative_hypothesis_intervention`

## Validation stage status

| Stage | Present | Status | Run directory |
|---|---|---|---|
| 1 | True | PASS | `D:\TRIL-Storage\Staging\NEXUS-173-C-R2\runs\stage1-20270102T203449Z-33e90861` |
| 2 | True | PASS | `D:\TRIL-Storage\Staging\NEXUS-173-C-R2\runs\stage2-20270102T203501Z-be5a2cc1` |
| 3 | True | PASS | `D:\TRIL-Storage\Staging\NEXUS-173-C-R2\runs\stage3-20270102T203521Z-655f68ae` |
| 4 | True | PASS_AUDIT | `D:\TRIL-Storage\Staging\NEXUS-173-C-R2\runs\stage4-20270102T203540Z-ac363e60` |
| 5 | True | PASS | `D:\TRIL-Storage\Staging\NEXUS-173-C-R2\runs\stage5-20270102T203602Z-abd5b129` |
| 6 | True | COMPLETED | `D:\TRIL-Storage\Staging\NEXUS-173-C-R2\runs\stage6-20270102T203618Z-6b552c37` |

## Remaining validation requirements

- All stages have at least one recorded run; inspect statuses above.

## Blockers / failed stages

- No failed/blocked stage detected.

## Non-claims

- The author did not run Python, tests, inference, checkpoint loading or experiments for R2.
- `experimental_pass` remains `NOT_CLAIMED`; `independent_evaluation` remains `PENDING`; `cognitive_capability_promotion` remains `NONE`.
- Sealed examination material and evaluator gold are not included.
