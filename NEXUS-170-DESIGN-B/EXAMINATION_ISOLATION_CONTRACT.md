# NEXUS-170-DESIGN-B — Examination Isolation and Result Integrity Contract

**Design only; joint approval pending; `native_conformance=NOT_RUN`;
`cognitive_evaluation=NOT_RUN`; `promotion=NONE`.**

## 1. Permitted examination inputs

Only: (a) raw examination questions, (b) legitimately available contextual
evidence declared for the session/arm, (c) previously acquired learner
knowledge, (d) native cognitive mechanisms (L/W/P/C/S/R12/HRL/evidence).
Prohibited: gold answers, gold logical forms, target semantic roles,
evaluator-only metadata, hidden task-specific assistance, semantic repair by
interface, persistent knowledge modification during standard examination.
Tutor may not supply hidden parse/representation; no parser/semantic veto;
HRL/evidence access preserved when linguistic interpretation fails.

## 2. Protocol vs cognitive outcome taxonomy

Joint response keeps evaluator compatibility fields and explicit semantics:

- `transport_status`: `ok` / `transport_error`.
- `protocol_status`: `completed`, `rejected_invalid_request`,
  `protocol_violation`, `execution_failure`, `resource_exhausted`,
  `unsupported_operation`, `error`.
- `learner_outcome` projection: `accepted`, `abstain`, `unsupported`, `error`.
- Required response semantics:
  - **answer produced** → `learner_outcome=accepted`,
    `cognitive_outcome.status=answer`, answer/response_text required;
  - **abstention** → `abstain` / `cognitive_outcome.status=abstain*`,
    `evidence_need` non-empty; never counted as correct for supported items;
  - **unsupported capability** → `unsupported`/`unsupported`, not an execution
    error; evidence_need may list missing capability/front-end;
  - **insufficient evidence** → `abstain_insufficient_evidence` (or explicit
    evidence_need), not fabrication;
  - **contradictory evidence** → `abstain_contradictory_evidence`/`conflict`
    with evidence refs; learner must not silently retain contradicted answer;
  - **resource exhaustion** → `protocol_status=resource_exhausted` or
    `cognitive_outcome.status=resource_exhausted`, with resource consumption;
  - **execution failure** → `protocol_status=execution_failure`/
    `cognitive_outcome.status=execution_failure`, not a capability claim;
  - **protocol violation** → `protocol_status=protocol_violation` (transport
    may be `ok` if message moved), failure claimed in result integrity.

## 3. Read-only enforcement and evaluator boundary

- Query defaults to read-only; `mode='evaluation'` for sealed examination;
  `examination_mode.state_mutation_allowed=false`;
  `state_hashes.before == state_hashes.after`; any persistent mutation or
  journal write during examination is a protocol violation.
- Transient cognitive activity (active hypotheses, working memory, temporary
  bindings, investigation state, HRL activations, intermediate verification)
  is allowed; only persistent acquired state is frozen.
- Independent evaluator process owns examination construction, gold, scoring,
  custody and result interpretation. Gold/scoring fields are syntactically
  forbidden in schemas; free-text semantic leakage is a procedural/lifecycle
  control (tripwire/content review), not a JSON Schema proof.
- `inspect` is diagnostic-only, allow-listed, non-mutating, never a learner
  decision input; never exposes weights/gold/evaluator scoring fields.

## 4. Schema vs lifecycle checks (review findings)

The evaluator draft has prose-only requirements; the joint candidate makes
them explicit/lifecycle-validated where possible:

- Conditional answer/response_text: add JSON Schema if/then AND lifecycle
  non-empty answer attribution.
- Evidence counts consistency: lifecycle verify offered/processed/consumed/
  rejected counts match item IDs/lists and accounting rules.
- Referential integrity: evidence/context/target IDs must exist in same
  session/arm; missing/cross-arm/gold refs rejected.
- State-hash equality: lifecycle independently computes before/after; equality
  required; schema const alone does not prove immutability.
- Session/arm isolation: namespace isolation + cross-arm leak negative tests.
- Replay handling: per-session seen request_id ledger; replay rejected.
- Snapshot identity: session/arm/seed/core hash must match; mismatch fail
  closed error, never partial restore.
- Semantic leakage: schemas cannot prove; evaluator content review/tripwire +
  audit logs required; do not present schema validation as semantic isolation.

## 5. Result integrity

Every response records protocol/cognitive statuses separately, state hashes,
consumed/rejected evidence accounting, resource consumption and architecture/
core hashes. Evaluator verifies response schema and lifecycle invariants,
scores externally, and reports protocol integrity separately from cognitive
accuracy/abstention/transfer. Clean protocol with bad cognition and dirty
protocol with good cognition are distinct findings.
