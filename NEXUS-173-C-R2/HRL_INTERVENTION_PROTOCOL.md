# NEXUS-173-C-R2 — HRL Intervention Protocol (F7)

**Status:** focused runner prepared (`hrl_intervention_runner.py`); owner execution required; existing F7 result is blocked `HRL_UNAVAILABLE_IN_C`.

## 1. Question

Under matched isolated conditions, does frozen HRL/Frontier participate in a meaningful cognitive operation or change operation planning, evidence examination, alternative evaluation, final selection, commitment outcome, uncertainty or computational effort? No difference is required for a successful experiment, and no HRL superiority is claimed.

## 2. Preserved components and environment

- Reuses preserved NEXUS-173-C `HRLFrontierIntegration`, `ReconsiderationRuntime`, and `counterfactual_evaluation.hrl_intervention`; no policy edits.
- Requires existing torch environment `F:\Project Wall-E\components\TRIL-Nexus\.venv-neural` and frozen checkpoints under `F:\Project Wall-E\components\TRIL-Nexus\runs` (core/head/controller/verifier and `nexus009_reference.json` hash verification).
- Missing torch/checkpoints fail closed (`HRL_UNAVAILABLE_IN_C`/BLOCKED); no Python fallback is represented as HRL.
- Device default `cpu`; GTX 1060 memory not required for the small dev case, but venv/checkpoints must load lazily.

## 3. Procedure

Stage 3 `hrl_intervention_runner.py --repo-root ... --input fixtures/dev_public_case.json --checkpoints ... --device cpu --output ...`:

1. Create control C mode runtime and run the public bootstrap/observations/queries with `use_hrl=True`; record runtime status and decisions.
2. Take the latest recorded decision provenance and its pre-decision isolated snapshots.
3. Invoke preserved F7 `hrl_intervention`, which replays the same pre-observation state and triggering public observation under matched isolated:
   - **C replay** (HRL enabled/frozen checkpoints);
   - **D replay** (HRL disabled; ties abstain).
4. Record actual HRL status, calls delta, planner/selection traces, operation traces, evidence considered, alternative evaluation maps, selected signature/outcome, uncertainty/evidence need, wall-clock timing and commitment changes.
5. Derive contribution levels without forcing a difference.

## 4. Contribution-level distinctions

The runner reports separately:

- `hrl_invoked`: HRL engine/planner was actually called or `FROZEN_ACTIVE`;
- `hrl_performed_meaningful_selection_or_operation_choice`: HRL uniquely selected an operation/candidate (not merely returned tie/fallback);
- `hrl_observed_intermediate_difference`: operation/evidence/evaluation maps differ between isolated C and D replays;
- `hrl_observed_final_selection_or_outcome_difference`: final selection/outcome differs between C and D replays;
- `hrl_causal_contribution_status`: one of
  - `HRL_UNAVAILABLE_FAIL_CLOSED`;
  - `OBSERVED_DIFFERENCE_IN_ISOLATED_REPLAY_CAUSAL_ATTRIBUTION_REQUIRES_FURTHER_CONTROL`;
  - `HRL_MEANINGFUL_OPERATION_NO_OBSERVED_FINAL_DIFFERENCE`;
  - `HRL_INVOKED_NO_MEANINGFUL_SELECTION_OR_FINAL_DIFFERENCE_CAUSAL_CONTRIBUTION_UNRESOLVED`;
  - `HRL_NOT_INVOKED`.

Existing C dev evidence shows HRL bootstrap/planner invoked and returning `HRL_TIE` for tie candidates, while the final REVISE had unique evidence support and did not force HRL selection. Existing D F7 could not use HRL and is blocked; Stage 3 is needed for an HRL-available matched replay.

## 5. Completion/failure indicators

- **Completed:** runner output JSON exists, `execution_status=COMPLETED`, `hrl_available=true`, both C and D replay statuses completed, original history mutation false. A difference is **not** required.
- **Blocked:** `HRL_UNAVAILABLE`/`HRL_UNAVAILABLE_IN_C`, missing checkpoints/torch; no fallback success.
- **Failure:** runner error, original history mutation, missing contribution fields, or any superiority/causal claim beyond traces.
- **Restart:** rerun `validation_runner.py --stage 3`; it creates a new unique run directory and never overwrites prior runs. Resource expectation: small dev case, CPU; checkpoint load dominates; GPU memory bounded/unused by default.

## 6. Outputs

`stageN-<timestamp>-<id>/hrl_f7_result.json` includes `public_execution`, `contribution_assessment`, full `f7_result`, isolation flags, `difference_required_for_success=false`, `hrl_superiority_claimed=false`, `experimental_pass=NOT_CLAIMED`.
