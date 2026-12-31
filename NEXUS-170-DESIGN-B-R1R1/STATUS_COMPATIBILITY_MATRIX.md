# NEXUS-170-DESIGN-B-R1 — Status Compatibility Matrix

**Design only.** `execution_scope: DESIGN_ONLY` · `joint_approval: PENDING` ·
`native_conformance: NOT_RUN` · `cognitive_evaluation: NOT_RUN` ·
`training_calls: 0` · `inference_calls: 0` · `promotion: NONE`.

## 1. Four dimensions and their independence

| Dimension | Values | Meaning | Independent? |
|---|---|---|---|
| `transport_status` | `ok`, `transport_error` | Did the message transport complete? | Yes: transport can fail while no learner cognition occurred. |
| `protocol_status` | `completed`, `rejected_invalid_request`, `protocol_violation`, `execution_failure`, `resource_exhausted`, `unsupported_operation`, `error` | Did protocol/adapter processing complete, reject or fail? | Yes: protocol completion does not imply cognitive correctness. |
| `cognitive_outcome.status` (+ evidence fields) | see §2 | Detailed learner-side result, evidence need and uncertainty | Yes: native cognitive result is distinct from transport/protocol. |
| `learner_outcome` | `accepted`, `abstain`, `unsupported`, `error` | Coarse compatibility projection consumed by evaluator draft | **Not independent**: deterministic projection from `protocol_status` + `cognitive_outcome.status`; retained provisionally for compatibility. |

The evaluator owns independent correctness scoring; `answer` is an answer
produced, not a claim that it is correct. The learner must not score its own
examination; evaluator score/gold fields are forbidden from learner responses.

## 2. Cognitive status meanings

- `answer` — learner produced an answer for an accepted query, with `answer`,
  `learner_response_id`, `commitment_id`; evaluator scoring is external.
- `acquired` / `consistent` — native acquisition or consistency result on
  teach/observe/feedback evidence.
- `retracted` / `conflict` — learner-owned revision/conflict outcome; not a
  fabricated success claim.
- `reset` / `saved` / `reloaded` / `inspected` — matching operation lifecycle
  results only.
- `abstain`, `abstain_insufficient_evidence`,
  `abstain_contradictory_evidence` — honest non-answer with nonempty
  `evidence_need`.
- `unsupported` — capability absent/unsupported (e.g., current raw-language
  front-end); nonempty `evidence_need`; never an execution error and never a
  verified answer.
- `resource_exhausted`, `execution_failure` — protocol/native execution
  limitation; not cognitive findings and not successful conclusions.
- `unknown` — no valid cognitive outcome attributable (transport/protocol
  rejection/violation/error); must not claim acquisition or answer.

## 3. Allowed combinations

| `transport_status` | `protocol_status` | `learner_outcome` | Allowed `cognitive_outcome.status` | Meaning |
|---|---|---|---|---|
| `ok` | `completed` | `accepted` | op-specific: reset→`reset`; teach/observe→`acquired|consistent`; feedback→`acquired|consistent|retracted`; query→`answer`; save→`saved`; reload→`reloaded`; inspect→`inspected` | Protocol completed and learner produced an accepted result; correctness is scored externally. |
| `ok` | `completed` | `abstain` | `abstain`, `abstain_insufficient_evidence`, `abstain_contradictory_evidence`, `conflict` | Honest uncertainty/contradiction; `evidence_need` nonempty. |
| `ok` | `completed` | `unsupported` | `unsupported` | Honest capability limitation; `evidence_need` nonempty; distinct from error/answer. |
| `ok` | `rejected_invalid_request` | `error` | `unknown` | Message rejected before valid cognitive outcome. |
| `ok` | `protocol_violation` | `error` | `unknown` | Protocol integrity failure; cannot carry accepted result. |
| `ok` | `execution_failure` | `error` | `execution_failure`, `unknown` | Native execution failed; no conclusion claimed. |
| `ok` | `resource_exhausted` | `error` | `resource_exhausted`, `unknown` | Resources exhausted; not a completed verified conclusion. |
| `ok` | `unsupported_operation` | `error` | `unknown` | Protocol operation unsupported at protocol layer (distinct from cognitive `unsupported` capability). |
| `ok` | `error` | `error` | `unknown`, `execution_failure` | Transport ok but processing error. |
| `transport_error` | `error` | `error` | `unknown` | Transport failed; no learner acquisition/answer can be claimed. |

`schema` enforces these core combinations; additional lifecycle constraints
(e.g., a real native execution occurred, state hashes equal in read-only exam,
snapshot identity matched) are **adapter/evaluator checks**, not schema proofs.

## 4. Explicitly prohibited combinations (schema-enforced where possible)

- **Accepted cognitive answer with protocol violation** — rejected by
  `response_R09_accepted_with_protocol_violation.json` (accepted requires
  `completed`; `protocol_violation` forces error/unknown).
- **Transport failure reported as successful learner acquisition/answer** —
  `transport_error` forces protocol `error`, learner `error`, cognitive
  `unknown`.
- **Unsupported capability reported as verified answer** — learner
  `unsupported` requires cognitive `unsupported`, nonempty `evidence_need`;
  answer requires accepted/completed.
- **Resource exhaustion reported as completed verified conclusion** —
  `resource_exhausted` forces learner `error` with `resource_exhausted|unknown`.
- **Abstention missing evidence need** — abstain variants require nonempty
  `evidence_need`.
- **Answer without learner provenance** — `answer` requires `answer`,
  `learner_response_id`, `commitment_id`; query accepted answer requires
  nonempty `payload.response_text`.
- **Evaluator scoring/gold in learner response** — `score` and similar fields
  rejected by closed response schema; free-text leakage is procedural (not
  schema-provable).
- **Successful native execution when no native execution occurred** — cannot be
  proven structurally; must be attributed by lifecycle/evaluator logs (Tier 4
  NOT_RUN).

## 5. Operation response requirements

- Query responses require `examination_mode.is_examination=true` and
  `state_mutation_allowed=false`, read-only payload flags and state hashes.
- Inspect responses require diagnostic-only signals and unchanged state hash.
- Reload responses with `identity_match=false` force fail-closed error
  statuses and no partial restore claim.
- Answer production is not equated with independent correctness; protocol
  acceptance is not equated with cognitive correctness.

## 6. Test coverage

Status fixtures are included in `fixtures/negative/` and `fixtures/valid/` and
listed in `field_reconciliation_matrix.json` (F038–F042, F046). Validation
results are produced only by the owner-run command; this document claims no
execution pass.
