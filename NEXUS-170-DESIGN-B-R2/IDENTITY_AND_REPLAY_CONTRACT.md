# NEXUS-170-DESIGN-B-R2 — Identity and Replay Contract

**Status:** `PROPOSED_RESOLUTION` / `REQUIRES_JOINT_APPROVAL`; DESIGN ONLY;
`joint_approval=PENDING`; native adapter `NOT_STARTED`; `promotion=NONE`.

## 1. Identity scope and separation

| Identity | Scope / meaning | Format in R2 schema | Stable across cold reload? |
|---|---|---|---|
| `experiment_id` | experimental campaign/curriculum study | nonempty string | yes (declared baseline identity) |
| `learner_id` | learner identity / state owner | nonempty string | yes |
| `run_id` | experimental run identity | nonempty string | yes |
| `seed` | paired-seed/experimental seed | integer >=0 | yes |
| `arm_id` | experimental arm (A/B/C/D/ablation) | `arm-*` pattern | yes |
| `session_id` | isolation/session namespace | `sess-*` pattern | yes as snapshot identity; new transport session uses new session_id as declared |
| `request_id` | transport request attempt identity | UUIDv4 | no; new transport attempt gets new UUID (retry references old via optional `retry_of_request_id`) |
| `event_id` | educational event identity | `evt-*` pattern | yes for durable event; reused on retries; new educational event gets new event_id |
| `evidence_id` | evidence item identity | `ev-*` pattern | yes within learner provenance/journal |
| `feedback_id` | feedback event identity | `fb-*` pattern | yes in evidence ledger |
| `learner_response_id` | learner-produced response identity | `lresp-*` pattern | yes in commitment/evidence provenance |
| `commitment_id` | learner-generated cognitive commitment identity | `cmt-*` pattern | yes (never tutor-assigned) |
| `snapshot_id` | saved snapshot identity | `snap-*` pattern | yes; reload references exact snapshot |
| `response_id` | response message identity | `rsp-*` pattern | per response; not learner knowledge |

**Transport vs educational identity:** `request_id` identifies one transport
attempt; `event_id` identifies the educational event. They are not aliases.
An identical educational event retry MUST reuse `event_id` and may use a new
`request_id` with optional `retry_of_request_id` referencing the prior
transport request. A new educational event requires a new `event_id`.

**Scope and isolation:** all references are scoped to the full identity tuple
(experiment, learner, run, session, arm, seed). Evidence/context/commitment
references must belong to the same tuple; cross-learner, cross-session and
cross-arm references are rejected (`cross_learner_or_arm_replay`,
`cross_arm_or_session_reference`).

## 2. Event idempotency and durable ledger

The adapter/runtime lifecycle MUST maintain a durable append-only event ledger
(persisted in mutable learner state and included in save/cold reload as
required deduplication state). For each accepted `event_id`, ledger records:
identity tuple, canonical event digest `tril-event-v1` (identity tuple +
`event_id` + `op` + canonical payload; excludes `request_id`/retry metadata),
request ID of original attempt, resulting response/commitment references,
status, and persistence timestamp/sequence (logging metadata not part of
semantic state digest). Rules:

1. **Identical educational event retry** (same `event_id`, same identity tuple,
   same `tril-event-v1` digest, new or same `request_id`): MUST NOT execute the
   cognitive operation again or produce another learning mutation/commitment;
   return the original outcome with `replayed:true` (and original response
   reference) idempotently. `request_content_sha256`/ids verified independently.
2. **Conflicting duplicate event** (same `event_id`, same identity tuple,
   different `tril-event-v1` digest): fail closed — reject as
   `protocol_status="protocol_violation"`/error (or explicit conflict protocol
   error), never execute or overwrite ledger; record both digests for audit.
3. **Cross-learner / cross-arm replay** (same `event_id`/request presented
   under another learner, arm, session or experiment identity): reject as
   protocol/identity violation; no state leakage; durable ledger scoped per
   learner/arm.
4. **Replay protection survives save and cold reload:** ledger contents are
   part of mutable persistent state/manifest; after verified cold reload, a
   replay of an already committed event must still be rejected/idempotent
   rather than re-executed. M1 lifecycle reference cases L01–L04 exercise
   these rules (synthetic/test-only).
5. **Request correlation independently verifiable:** response echoes
   `request_id` and `event_id`; if `request_content_sha256` is supplied,
   lifecycle independently recomputes `tril-request-v1` digest of received
   canonical request bytes and rejects mismatch (`correlation_mismatch`).
   Transport client/server replay detection (René Phase16 ledger) is
   complementary, not a substitute for durable event idempotency.
6. **No exactly-once claim:** R2 does not claim exactly-once execution from
   schema or in-memory retry checks alone. The durable transaction guarantee
   required is: append intent/event key and mutation atomically or fail-closed
   without applying the learning mutation; crash/recovery must recover from a
   consistent ledger/state pair or mark the event failed/unknown for explicit
   reconciliation. Implementation of transactional durability is future
   adapter work, not present in this design.

## 3. Transport retries, crash and recovery semantics

- **Request timeout/transport loss before response:** learner may have applied
  the mutation; retry with same `event_id` and same event digest hits ledger:
  if committed, return original result (`replayed:true`); if intent recorded
  but state commit incomplete, recovery must fail closed/complete
  deterministically from durable transaction; never duplicate mutation.
- **Crash during save/reload:** fail closed on manifest/hash mismatch; prior
  snapshot remains intact; no partial state restoration; event ledger and
  state manifest restored only as a verified consistent pair; corrupted or
  mismatched snapshot/identity rejected.
- **New transport session:** new `request_id`/`session_id` only if explicitly
  declared as a new session; existing durable event ids remain deduplicated
  per learner/arm; cross-session replay of old event must be rejected unless
  explicitly authorized as same learner continuation with matching snapshot
  identity.
- **Conflicting duplicates** never silently overwrite; they fail closed and
  are reported as protocol/identity integrity failures distinct from cognitive
  unsupported/abstain outcomes.

## 4. Correlation and error attribution

`transport_status=ok` only means message moved; `protocol_status` reports
request acceptance/rejection/profile/protocol integrity; `learner_outcome`
and `cognitive_outcome` report learner result. Retry/idempotency replay is a
protocol-level outcome; it must not be reported as a new acquisition or new
learner commitment. Schema validation enforces shape/patterns/required fields
and status conditionals only; equality of echoes, event digest equality,
ledger persistence, cross-scope rejection and crash recovery are **lifecycle/
adapter responsibilities**. This contract specifies them; no adapter is
implemented here.
