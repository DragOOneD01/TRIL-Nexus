# NEXUS-170-DESIGN-B-R1 — Evidence and Commitment-Linked Feedback Contract

**Design only.** `joint_approval: PENDING` · `native_conformance: NOT_RUN` ·
`cognitive_evaluation: NOT_RUN` · `promotion: NONE`.

## 1. Evidence kinds (kept distinct)

| Evidence kind | Meaning | Contract representation | Native reality |
|---|---|---|---|
| Surface linguistic material | Public text/tokens | teach `observable` / observe `surface_text` `text` / raw query `text` | L/W/P/C/S only with declared tokenized teaching; no current raw-English parser; R12 needs public world state |
| Explicit form–meaning teaching | Public paired teaching | teach items with `stage`, `curriculum_track`, `target`; `paired_annotation` requires annotation | maps to native L/W/P/C/S/Tier4 callables only with an approved adapter; mapping not built |
| Supplied semantic annotations | Tutor-provided LF | `annotation.supervision="supplied_semantic_annotation"`, `logical_form` | supervision only; never grounded/independently acquired knowledge |
| Observable world states / before-after evidence | Public inventory states | observe `observation_type=before_after_world_state` with `tokens,before,after`; single state variant | R12 `extract_delta`/discover/observe_acquire; required for native observation acquisition |
| Demonstrations | Public example sequences | observe `observation_type=demonstration` with `text` | structurally valid; native interpretation depends on approved representation |
| Contextual evidence | Legitimately available public context | query `context_refs` / typed `evidence_refs` (public context types only) | must reference same-session/arm permitted evidence; no gold/LF/roles |
| Corrective feedback | Reported disagreement/correction + public evidence | feedback `target_type` evidence-only or commitment; typed public observation; public evidence refs | R12 conflict/retract partial; historical reconsideration references separate; no unified recovery |
| Learner-generated hypotheses/commitments | Learner-created | response cognitive outcome, `commitment_id`, `learner_response_id`; never tutor-assigned | native R12 predictions/commitments; no registry yet |

## 2. Evidence accounting (item-level, not aggregate-only)

Response `evidence_accounting` requires `offered`, `processed`, `consumed`,
`rejected`, `items[]`. Each item has `evidence_id` and `status` in
`offered|processed|consumed|rejected`:

- `rejected` items require a nonempty `reason` (`invalid_schema`,
  coordinate/scope mismatch, cross-arm/cross-session, missing target,
  conflicting duplicate, identical repeat, unsupported representation,
  unsupported language front-end, budget exceeded, gold/evaluator field
  forbidden, conflict recorded, retracted, abstained, resource exhausted, etc.);
- `consumed` items require `used_in_acquisition_or_reasoning:true`;
- `repeat_of` records duplicate/repeat relations;
- counts must reconcile with listed items and `resource_consumption.
  evidence_items_consumed` — arithmetic/list consistency is a **lifecycle**
  check, not schema-enforced;
- offered/processed/consumed/rejected must not be conflated; duplicate,
  repeated, contradictory and unsupported evidence must remain visible.

Native R12/L/W/P/C/S journals return statuses but there is no unified item-level
evidence ledger; adapter implementation is required and not performed here.

## 3. Commitment identity and feedback linkage

Contracts distinguish six identities: transport request (`request_id`),
educational event (`event_id`), evidence (`evidence_id`), learner response
(`learner_response_id`), cognitive commitment (`commitment_id`), feedback
(`feedback_id`). `request_id` and `event_id` are **not aliases**; retries must
not create a new educational event or duplicate a cognitive commitment.

Feedback item requirements:
- `target_type="evidence_only"`: requires `target_evidence_id`; forbids
  `target_commitment_id` and `previous_learner_response_id`.
- `target_type="commitment"`: requires `target_commitment_id` and
  `previous_learner_response_id`; feedback references the prior commitment
  unambiguously.
- `feedback_type` is reported information (`positive|negative|correction|
  clarification_request`); `feedback_kind` values are `reported_disagreement|
  reported_correction|additional_observation|explanatory_teaching|confirmation`
  — no `retraction` instruction.
- Optional `note`, `public_evidence_refs`, typed `public_observation`,
  typed `explanatory_material` (with optional labelled supplied annotation).
- **Removed:** tutor-facing `requested_policy` and all recovery-strategy /
  forced-abstention / automatic-retraction instructions; `policy_outcome` in
  learner revision.
- A tutor correction remains supplied information; it is not automatically
  verified knowledge. The learner decides whether to accept, question, keep
  uncertainty, request evidence, detect contradiction, reconsider, reject an
  unsupported correction, revise when justified or preserve a supported prior
  conclusion.

All seven WP-D steps remain learner-owned (see
`COGNITIVE_RESPONSIBILITY_MATRIX.md`). Current native support is partial:
R12 `observe_acquire` records conflict but retains the old commitment;
explicit `retract` exists; R169-A exposed conflict false accepts; 090R1/090R4
historical mechanisms are not wired into a unified recovery loop. This design
does not implement commitment registry/reconsideration/recovery.

## 4. Lifecycle requirements (not implemented here)

- Referential integrity: every evidence/context/target reference exists in the
  same session/arm; missing/cross-session/cross-arm/gold references rejected.
- Replay handling: per-session seen event/request ledger; replay rejected or
  idempotently returns the original result without duplicate commitment.
- Idempotency: transport retry with same `event_id` must not duplicate
  educational event or cognitive commitment.
- Duplicate/repeated evidence: recorded with `repeat_of`/reasons; contradictory
  duplicates flagged; never silently dropped.
- Commitment provenance: commitment is learner-generated; target references
  resolve to that learner's prior response/commitment in the same session/arm.
- Cross-session/cross-arm references rejected.

## 5. Supervision vs grounding and raw language

The public 280-example COGS pilot (40 × 7 stages) is **supervised form–meaning
material** (surface sentence + supplied COGS LF under
`supplied_semantic_annotation`), not grounded world interaction, not a complete
L→W→P→C→S curriculum, not proof of native TRIL learning, and not a verified
prerequisite-respecting shuffle. Supplied annotations must never be reported as
independently acquired knowledge. Raw-language questions/teaching remain
unsupported/abstain for the current native chain; no hidden semantic conversion
is introduced; absence of a parser is a current capability limitation, not an
architectural prohibition on future approved language interfaces.
