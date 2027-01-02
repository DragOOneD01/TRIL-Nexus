# NEXUS-173-C-R2 — Native Self-Justification Accessibility

**Status:** static inspection plus existing owner-run C/D outputs; no new metacognitive reasoning implemented.

## 1. Is justification native or only evaluator-side?

Static source confirms justification is part of the native implementation layer, not exclusively an evaluator trace reader:

- `NEXUS-173-C/instrumented_runtime.py` subclasses preserved `NEXUS-173-B.ReconsiderationRuntime`, records provenance at actual operation boundaries, and exposes native methods `justify(...)`, `justify_reassessment(...)`, `provenance_record(...)`, `provenance_snapshot(...)`, `provenance_decisions(...)`.
- `NEXUS-173-C/native_justification.py` provides the native structured request interface and JSONL CLI; it does not import the classical reference or any external LLM.
- `NEXUS-173-C/decision_provenance.py` builds structured justifications only from recorded provenance/state; it does not call a language model or hidden solver.
- Existing owner outputs `dev-justification-C-v1.jsonl` and `dev-justification-D-v2.jsonl` show native runtime returning structured justifications and `cognitive_access` results directly from the native interface.

The evaluator-side classical reference E remains separate and is used only for comparison; justification does not depend on E.

## 2. Public structured request equivalents

`native_justification.py` supports 13 structured `request_kind` values:

- `why_decision`, `why_retain`, `why_revise`, `why_retract`, `why_abstain`, `why_request_evidence`;
- `supporting_evidence`, `alternatives_considered`, `alternatives_rejected`;
- `remaining_uncertainty`, `what_would_reconsider`;
- `hrl_participation`, `mechanism_final`.

These correspond to the required questions including why decide, why revise/retain/abstain, supporting evidence, alternatives considered, remaining uncertainty, what evidence would cause reconsideration, and HRL role. Natural-language realization is optional and not required; the interface is structured semantic data.

Public requests rejected if they try to supply justification/explanation/rationale/claims/expected/gold fields. The educator/evaluator can request but not supply justification.

## 3. Three capabilities explicitly distinguished

| Capability | Implemented/claimed? | Evidence |
|---|---|---|
| Retrieval of original decision provenance | Yes | Provenance store loads records/snapshots; cold-reload tests/outputs expose original decision IDs/outcomes/evidence refs. |
| Reconstruction of structured justification from recorded information | Yes, deterministic rendering | `build_justification` builds claims from recorded fields; `new_reasoning_performed=false`; existing D-v2/C-v1 outputs have COMPLETE status and traceable claims. |
| New cognitive reasoning about a previous decision | **Not implemented/not claimed** | No new metacognitive inference loop; justification-driven automatic reconsideration disabled (`automatic_reconsideration_triggered=false`). Future metacognitive use requires separate authorization. |

## 4. Read-only accessibility view

`cognitive_access_view(...)` exposes structured facts for future native/HRL inspection:

- availability/justification completeness/sufficiently-justified flag;
- unresolved contradictions/unresolved commitment keys;
- dependence on uncertain evidence;
- whether additional evidence might resolve uncertainty;
- whether original justification appears applicable given later recorded state/decisions;
- optional current commitment query result.

Existing C/D outputs record `read_only=true`, `automatic_reconsideration_triggered=false`, `justification_driven_reconsideration_enabled=false`. R2 does not implement justification-triggered reconsideration or new metacognitive reasoning.

## 5. Persistence and historical grounding

Stage 5 `persistence_regression.py` will run in a fresh owner process on historical D-v2/C-v1 state/provenance copies, verifying cold-reload origin, decision IDs, evidence references, commitment history presence and unchanged original hashes. Existing F8 (same process) is partial evidence only until that stage runs.

## 6. Static verification entry

R2 `test_dev_r2.py::test_07_native_accessibility_static` verifies source presence of native access methods, read-only/automatic-reconsideration flags, `new_reasoning_performed`, and absence of classical-reference imports from native justification/instrumentation modules.
