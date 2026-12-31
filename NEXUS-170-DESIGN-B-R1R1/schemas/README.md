# NEXUS-170-DESIGN-B-R1 schemas — PROPOSAL PENDING JOINT APPROVAL

**DESIGN ONLY · not accepted · no production adapter · `promotion=NONE`.**

All schemas use JSON Schema Draft 2020-12 (`https://json-schema.org/draft/2020-12/schema`)
and are validated with the standard Python `jsonschema` library
(`Draft202012Validator`). The schema library is split so each validation test
has an unambiguous executable entry point. **Meta-validation is not message
validation**; validating a request/response means running the root schema
below, whose root `$ref` activates the envelope and conditional payload
constraints in `common.defs.json`.

## Entry points

| Purpose | Validator entry point file | Root constraint |
|---|---|---|
| Request message | `schemas/request_envelope.schema.json` | `$ref` → `common.defs.json#/$defs/requestEnvelope` |
| Response message | `schemas/response_envelope.schema.json` | `$ref` → `common.defs.json#/$defs/responseEnvelope` |
| Shared definitions library | `schemas/common.defs.json` | library only; not a message entry point |
| `reset` request payload | `schemas/ops/reset.payload.schema.json` | `$ref` → `#/$defs/resetPayload` |
| `teach` request payload | `schemas/ops/teach.payload.schema.json` | `$ref` → `#/$defs/teachPayload` |
| `observe` request payload | `schemas/ops/observe.payload.schema.json` | `$ref` → `#/$defs/observePayload` |
| `feedback` request payload | `schemas/ops/feedback.payload.schema.json` | `$ref` → `#/$defs/feedbackPayload` |
| `query` request payload | `schemas/ops/query.payload.schema.json` | `$ref` → `#/$defs/queryPayload` |
| `save` request payload | `schemas/ops/save.payload.schema.json` | `$ref` → `#/$defs/savePayload` |
| `reload` request payload | `schemas/ops/reload.payload.schema.json` | `$ref` → `#/$defs/reloadPayload` |
| `inspect` request payload | `schemas/ops/inspect.payload.schema.json` | `$ref` → `#/$defs/inspectPayload` |

The runner loads all schema documents into a `referencing.Registry` by `$id`
and validates each fixture using the entry point named in the fixture filename
(`request_*` → request envelope, `response_*` → response envelope,
`payload_<op>_*` → operation payload). The exact entry point used is written
into the runner report for every fixture.

## What JSON Schema does NOT prove

Structure, required fields, unknown-field rejection, enum/pattern/type checks,
payload selection by `op`/`query_kind`/`observation_type`/`target_type`, and
limited status/conditional constraints are schema-enforced. The following are
**lifecycle or evaluator responsibilities**, not schema proofs: free-text
semantic leakage, equality of `request_id`/`event_id`/identity across
request/response, evidence count arithmetic and referential integrity, replay
idempotency, cross-session/cross-arm isolation, state-hash before/after
equality, snapshot identity equality between envelope and manifest, atomic
cold reload, and "no native execution occurred" claims. See
`../EXAMINATION_ISOLATION_CONTRACT.md` and `../STATUS_COMPATIBILITY_MATRIX.md`.
