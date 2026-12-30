# NEXUS-147B-1 — DIAGNOSTIC

Production promotion — none.
NEXUS-147B-1 phase 1 diagnostic: unknown/insufficient evidence -> structured evidence need -> frozen HRL Frontier selection -> bounded acquisition -> native re-verification, plus evidence integrity ledger.
Frozen direct-frozen NEXUS-136R4 stack; no training; no external LLM; no internet.

capability_result — `PASS`
provenance_status — `VERIFIED`
promotion — `NONE`.

## Step A — inventory snapshot (NEXUS-147A inventory)

- Components scanned: `27`
- All components present: `True`
- All interface markers found: `True`
- All 16 checkpoint sidecars unchanged: `True`

## Checkpoint

- `F:\Project Wall-E\components\TRIL-Nexus\NEXUS-136R4\runs\concept-acquisition-v1\arms\direct-frozen\step-2048.pt`; step `2048`; integrity `True`; unchanged after `True`.
- Historical core unchanged: `True`.

## HRL configuration

- Frontier engine: `nexus039_frontier_core.FrozenFrontierEngine`; frozen: `True`; new parameters: `0`; weight updates: `0`
- Frontier calls total (planning + category loop): `85`
- HRL planner calls total (category loop): `42`

## Gates

- all_components_present: `True`
- all_interface_markers: `True`
- checkpoint_integrity: `True`
- historical_core_unchanged: `True`
- native_access_regressions: `True`
- native_retention: `True`
- hrl_frontier_frozen: `True`
- hrl_calls_positive: `True`
- missing_world_fact_checks: `True`
- ambiguity_resolution_checks: `True`
- unsupported_unknown_checks: `True`
- unsupported_no_answer: `True`
- contradiction_resolution_checks: `True`
- integrity_fixture_checks: `True`
- integrity_all_four_states: `True`
- cold_reload_matches: `True`
- cold_reload_fresh_process: `True`
- persisted_state_no_expected_labels: `True`

## Evidence-planning probes

| Probe | Family | Issue/need | Selected need | HRL status | Plan | After result | All checks |
|---|---|---|---|---|---:|---:|---:|
| `missing-world-blue-apples` | `missing_world_fact` | `unresolved_argument_binding` | `missing_world_fact` | `HRL_SELECTED` | `verified` | `6` | True |
| `ambiguity-drem` | `ambiguity_resolution` | `partial` | `distinguishing_observation` | `HRL_SELECTED` | `verified` | `None` | True |
| `unsupported-aggregate-items` | `unsupported_unknown` | `unknown` | `missing_native_operation` | `HRL_SELECTED` | `unknown` | `None` | True |
| `unsupported-zup-category` | `unsupported_unknown` | `category_unknown` | `category_evidence_request` | `HRL_SELECTED` | `unknown` | `None` | True |
| `contradiction-blue-apples` | `contradiction_resolution` | `invalid_conflict` | `resolve_contradiction` | `HRL_SELECTED` | `verified` | `5` | True |

## Evidence integrity fixtures

| Fixture | Expected states | Actual states | Missing | Contradictions | Checks |
|---|---|---|---:|---:|---:|
| `fixture-valid` | `{'ev-valid': 'VERIFIED'}` | `{'ev-valid': 'VERIFIED'}` | 0 | 0 | True |
| `fixture-unverified-hash` | `{'ev-unverified': 'UNVERIFIED'}` | `{'ev-unverified': 'UNVERIFIED'}` | 0 | 0 | True |
| `fixture-unverified-source` | `{'ev-nosource': 'UNVERIFIED'}` | `{'ev-nosource': 'UNVERIFIED'}` | 0 | 0 | True |
| `fixture-missing-reference` | `{'ev-ref': 'UNVERIFIED', 'ev-absent': 'MISSING'}` | `{'ev-absent': 'MISSING', 'ev-ref': 'UNVERIFIED'}` | 1 | 0 | True |
| `fixture-invalid-hash` | `{'ev-badhash': 'INVALID'}` | `{'ev-badhash': 'INVALID'}` | 0 | 0 | True |
| `fixture-invalid-claim` | `{'ev-badclaim': 'INVALID'}` | `{'ev-badclaim': 'INVALID'}` | 0 | 0 | True |
| `fixture-circular-reference` | `{'ev-a': 'INVALID', 'ev-b': 'INVALID'}` | `{'ev-a': 'INVALID', 'ev-b': 'INVALID'}` | 0 | 0 | True |
| `fixture-contradiction` | `{'ev-c1': 'INVALID', 'ev-c2': 'INVALID'}` | `{'ev-c1': 'INVALID', 'ev-c2': 'INVALID'}` | 0 | 1 | True |

## Attribution audit

- **evidence_need_derivation**: derived from public native issue/state: missing_world_knowledge objective, partial category outcome, native operation schema, category_unknown outcome, integrity conflict; no evaluator expected labels in runtime derivation
- **hrl_selection**: candidate evidence needs -> structural candidate->goal edges -> frozen HRL Frontier reachability; unique maximum selects; ties/none -> no selection; graph construction remains external harness; no superiority claim
- **integrity_ledger**: separate audit layer: VERIFIED/UNVERIFIED/MISSING/INVALID; hash, source, content-claim, missing/circular reference, contradiction, withdrawal; hash integrity is not truth; external verification kept separate
- **aggregate_probe**: structured required_operation aggregate_total absent from native schema -> honest UNKNOWN + missing_native_operation need; no hardcoded arithmetic; natural-language grounding/new native operation belong to proposed B2
- **cellboundary**: principle-level inspiration only (evidence planning + integrity beyond hash), no code copied/dependency, MIT/revision c5b0a640 noted for future adaptation
- **no_training**: no training; frozen historical core/checkpoint/model
- **planner_calls_total**: 42
- **frontier_calls_total**: 85

## Scope and limits

- Phase 1 diagnostic only (B1): evidence needs derive from public native issue/state; frozen HRL Frontier selects among candidate needs; bounded evidence acquisition re-verifies the original objective; no evaluator expected labels enter runtime derivation.
- Evidence integrity ledger is a separate verification/audit layer (VERIFIED/UNVERIFIED/MISSING/INVALID): hash/source/content-claim/reference-cycle/contradiction checks; hash integrity is not truth and external/independent verification stays separate.
- The aggregate first-contact probe declares a structured required operation (`aggregate_total`) that is absent from the native operation schema; the system emits an honest UNKNOWN + missing_native_operation need and never fabricates arithmetic. Natural-language grounding of such requests and any new native aggregate operation/training are NOT implemented here (proposed B2).
- Candidate evidence-need graphs and candidate generation remain transparent external Python harness code; HRL Frontier selection reads the supplied structural edges; reproduction/selection here is not a superiority claim.
- No CellBoundary code copied or depended on; MIT-licensed principles only, revision reference c5b0a640 noted in DESIGN/147A.
- No training, no external LLM, no internet; historical artifacts read-only; human semantic audit pending; promotion `NONE`.

