# NEXUS-170-DESIGN-B-R1 — Joint Educational Contract Proposal v0.3 (PENDING JOINT APPROVAL)

**Design only.** `execution_scope: DESIGN_ONLY` · `joint_approval: PENDING` ·
`native_conformance: NOT_RUN` · `cognitive_evaluation: NOT_RUN` ·
`training_calls: 0` · `inference_calls: 0` · `promotion: NONE`.

This is a remediation candidate for `NEXUS-170-DESIGN-B`, not an accepted API
and not an implementation. It uses JSON Schema Draft 2020-12 with the standard
Python `jsonschema` library.

## 1. Wire identity and executable schema entry points

- `protocol = "tril-nexus-educational-contract"`
- `version = "0.3-proposed-joint-r1"`
- `schema_version = "tril-educational-interface/0.3-proposed-joint-r1"`

Schema files are in `schemas/`; each validation test names its exact entry
point:

| Purpose | Entry point | Root constraint |
|---|---|---|
| Request message | `schemas/request_envelope.schema.json` | `$ref` → `common.defs.json#/$defs/requestEnvelope` |
| Response message | `schemas/response_envelope.schema.json` | `$ref` → `common.defs.json#/$defs/responseEnvelope` |
| Shared library | `schemas/common.defs.json` | definitions only; not a message entry point |
| Reset payload | `schemas/ops/reset.payload.schema.json` | `$ref` → `#/$defs/resetPayload` |
| Teach payload | `schemas/ops/teach.payload.schema.json` | `$ref` → `#/$defs/teachPayload` |
| Observe payload | `schemas/ops/observe.payload.schema.json` | `$ref` → `#/$defs/observePayload` |
| Feedback payload | `schemas/ops/feedback.payload.schema.json` | `$ref` → `#/$defs/feedbackPayload` |
| Query payload | `schemas/ops/query.payload.schema.json` | `$ref` → `#/$defs/queryPayload` |
| Save payload | `schemas/ops/save.payload.schema.json` | `$ref` → `#/$defs/savePayload` |
| Reload payload | `schemas/ops/reload.payload.schema.json` | `$ref` → `#/$defs/reloadPayload` |
| Inspect payload | `schemas/ops/inspect.payload.schema.json` | `$ref` → `#/$defs/inspectPayload` |

The request/response envelopes are **active root `$ref` schemas**; validating
`{}` against them must fail. Shared definitions alone are not a message
validation entry point. Meta-validation (`Draft202012Validator.check_schema`)
is never reported as message validation.

## 2. Identity separation (request, event, response, commitment)

- `request_id` — transport request identity, UUIDv4, required.
- `event_id` — educational event identity (`evt-*`), required, distinct from
  `request_id`; a transport retry reuses `event_id` and must not create a new
  educational event or duplicate a cognitive commitment (lifecycle).
- `response_id` (`rsp-*`) — message response identity.
- `learner_response_id` (`lresp-*`) — learner-generated response identity.
- `commitment_id` (`cmt-*`) — learner-generated cognitive commitment identity.
- `feedback_id` (`fb-*`), `evidence_id` (`ev-*`), `snapshot_id` (`snap-*`),
  `session_id` (`sess-*`), `arm_id` (`arm-*`) — distinct namespaces.
- Full identity tuple `session_id/arm_id/experiment_id/learner_id/run_id/seed`
  is required and echoed; snapshot manifest carries the same tuple. A cognitive
  commitment is always learner-generated; feedback targets it but never
  assigns it.

## 3. Envelope fields

- `op` is the single canonical operation enum (eight operations); the parent
  `operation` alias is removed.
- `budgets` is one object with required item/query/wall/resource limits;
  `max_wall_seconds` is canonical and optional `max_wall_ms` is a
  lifecycle-checked alias. Parent `resource_budget` duplicate removed.
- `architecture_baseline` requires `identifier`, `core_hash`, `core_hashes`,
  optional `baseline_ref` and `frozen_artifact_refs`; reset retains
  `baseline_ref`/`expected_core_hash`. Equality with real frozen manifests is
  lifecycle.
- `additionalProperties:false` is enforced across envelopes, operation payloads
  and typed sub-objects; unknown fields fail closed.

## 4. Operation contracts

### reset

Requires `baseline_ref`, `expected_core_hash`,
`isolation{scope:"arm_session", fresh_memory:true}` and
`declared_initial_baselines` for `L,W,P,C,S,TIER4,R12`; optional `mode` is
`fresh|from_declared_baseline`; `preserve_frozen_artifacts` may only be true.
Response requires `state_hash`, `core_hash`, `arm_id`, `session_id`,
`reset_confirmed:true`.

### teach

Requires `curriculum_track` (`supervised_form_meaning|situated_grounding`) and
`items[]`. Each item requires `evidence_id,type,origin,observable,stage,
curriculum_track,target`; `type=paired_annotation` requires `annotation`
(`supervision:"supplied_semantic_annotation"`, `logical_form`); other types
forbid `annotation`. Supplied annotations are supervision only, never grounded
or independently acquired knowledge. Parent `examples` alias removed.

### observe

Each observation requires `evidence_id,type,origin,observation_type`.
- `before_after_world_state` requires `tokens`, `before`, `after`.
- `single_world_state` requires `state`.
- `surface_text` and `demonstration` require `text`.
No `annotation` field is permitted in observation items/payloads. Not every
observation is required to be a transition. Surface text remains structurally
valid but native interpretation is a current capability limitation; no hidden
semantic conversion is allowed.

### feedback

Feedback items require `feedback_id`, `target_type`, `feedback_type`.
- `target_type="evidence_only"` requires `target_evidence_id` and forbids
  `target_commitment_id`/`previous_learner_response_id`.
- `target_type="commitment"` requires `target_commitment_id` and
  `previous_learner_response_id`.

Feedback may contain reported disagreement/correction (`feedback_kind` safe
information values), `note`, public evidence refs, typed `public_observation`,
and typed `explanatory_material`. There is **no `requested_policy`** and no
directive `retraction` kind. Tutor corrections remain supplied information;
the learner decides whether to investigate, revise, preserve a supported prior
conclusion, retract or abstain.

### query

`queryPayload` is `oneOf`:

1. **Raw-language examination** (`query_kind:"raw_language_examination"`,
   `mode:"evaluation"`): `query_id`, `text`, optional `context_refs` and typed
   `evidence_refs` (public context only). Gold answers, supplied semantic
   interpretations, target role assignments, expected answers, reasoning graphs
   and structured execution targets are absent and rejected as unknown fields.
2. **Structured native probe** (`query_kind:"structured_native_probe"`,
   `probe_type` one of `controlled_tokens|structure_claim|equivalence`,
   `diagnostic_label:"structured_diagnostic_evaluation"`, `mode:"evaluation"`):
   probe-specific fields required and mutually exclusive. These are diagnostic
   evaluations and must never be reported as raw-language understanding results;
   metrics and denominators stay separate.

Raw-language unsupported capability remains honest `unsupported`/abstain. No
mandatory parser/front-end dependency is encoded. Raw-language limitation is a
current capability limitation, not a permanent architectural restriction.

### save

Optional `snapshot_id`, `components` (stage enum), `journal_root_ref`,
`description`; empty payload valid. Response requires snapshot identity, state
hash, core hash, arm/session/seed.

### reload

Requires `snapshot_id` and full `manifest` (`snapshot_id`, experiment/learner/
run/session/arm identity, seed, `state_hash`, `core_hash`,
`component_hashes`); optional `cold_process`, `components`. **No
`verify_hashes` field exists**; official reload always requires integrity
verification. Identity mismatch produces `identity_match:false` and must force
`learner_outcome=error` with a failure `protocol_status` (fail closed; no
partial restore).

### inspect

Requires `diagnostic_only:true` and nonempty allow-listed `include`; optional
`scope`, `include_hashes`, `component`. Weights/gold/evaluator scoring fields
are rejected. Response requires `state_hash_unchanged:true` and diagnostics;
inspect is diagnostic-only and outside learner decision inputs.

## 5. Responses and status compatibility

The response envelope requires both evaluator-compatible dimensions and the
canonical semantic dimensions:

- `transport_status`: `ok | transport_error`.
- `protocol_status`: `completed | rejected_invalid_request |
  protocol_violation | execution_failure | resource_exhausted |
  unsupported_operation | error`.
- `learner_outcome`: `accepted | abstain | unsupported | error` — a deterministic
  compatibility projection (see `STATUS_COMPATIBILITY_MATRIX.md`), not an
  independent measure of cognitive correctness.
- `cognitive_outcome`: required `status`, `evidence_need`, `evidence_refs`,
  `uncertainty`; status enum covers `answer`, abstention variants,
  `unsupported`, `resource_exhausted`, `execution_failure`, `conflict`,
  `acquired`, `consistent`, `retracted`, `reset`, `saved`, `reloaded`,
  `inspected`, `unknown`. `answer` requires `answer`, `learner_response_id`,
  `commitment_id` and only applies to accepted `query`; non-answer forbids
  `answer`.

Schema conditionals enforce core prohibitions: accepted requires completed and
an operation-appropriate result status; `protocol_violation`,
`rejected_invalid_request`, `execution_failure`, `resource_exhausted`,
`unsupported_operation`, `error` force `learner_outcome=error` with non-answer
cognitive status; transport failure forces protocol error/learner error/unknown
cognition; abstain and unsupported require nonempty `evidence_need`; query
requires `examination_mode{is_examination:true, state_mutation_allowed:false}`;
query accepted answers require nonempty `payload.response_text`. The learner
never scores its own independent examination; evaluator scoring/gold fields
are prohibited from learner responses.

`state_hashes` carries `{algorithm, before, after}`; `evidence_accounting`
carries offered/processed/consumed/rejected counts plus items (rejected items
require a reason; consumed items require used flag true);
`resource_consumption` carries steps/calls/candidate evaluations/seconds/
evidence consumed. Count arithmetic, referential integrity, state-hash
equality, replay, isolation and snapshot atomicity are lifecycle/evaluator
checks, not JSON Schema proofs.

## 6. Learner autonomy and cognitive responsibility

`LEARNER_EPISTEMIC_AUTONOMY.md` defines the invariant. The educator provides
information, instruction, observations, demonstrations and feedback; the learner
forms, evaluates, revises and justifies its own conclusions using its cognitive
mechanisms and available evidence. No tutor assertion automatically becomes
verified knowledge. HRL/Frontier remains the cognitive backbone; no parser,
semantic encoder, confidence threshold or recovery adapter may veto access to
independent legitimate evidence. No external LLM, parser-as-oracle, hidden
solver or evaluator cognition is permitted.

## 7. Approval status

Nothing in this proposal is authorized for implementation, training,
inference, adapter production or examination execution. Joint maintainer +
independent evaluator approval is required. `promotion=NONE`.
