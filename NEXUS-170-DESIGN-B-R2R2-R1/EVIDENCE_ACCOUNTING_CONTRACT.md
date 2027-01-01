# NEXUS-170-DESIGN-B-R2R2-R1 — Evidence Accounting Contract

**Status:** `PROPOSED_RESOLUTION`; DESIGN ONLY; `joint_approval=PENDING`;
native adapter `NOT_STARTED`; `native_adapter_authorization=NOT_GRANTED`;
`capability_promotion=NONE`.

Authoritative resource-budget units, measurement methods, scopes, startup/retry
accounting and exhaustion semantics are defined in `RESOURCE_BUDGET_CONTRACT.md`;
this document remains authoritative for evidence-item exposure/disposition and
provenance categories.

## 1. Accounting states and definitions

Evidence items are identified uniquely by `evidence_id` (`ev-*` namespace;
feedback identity `fb-*` is a separate identity namespace, referenced via
public evidence refs/feedback accounting). Within one request/event scope:

- **offered:** items included in the request payload presented to the adapter
  (unique evidence/item identity; duplicates repeated in a request are recorded
  with `repeat_of` and flagged duplicate, not silently deduplicated).
- **processed:** offered items examined/validated by the adapter/native
  boundary (schema/provenance/scope/shape checked), whether or not consumed.
- **consumed:** items actually used by native acquisition or reasoning to
  affect learner state/result; item must be marked
  `used_in_acquisition_or_reasoning:true` and correspond to native evidence/
  learning effect.
- **rejected:** processed/offered items not consumed, each with a nonempty
  `reason` from the taxonomy (invalid schema, scope/coordinate mismatch,
  cross-arm/session, missing target, conflicting duplicate, identical repeat,
  unsupported representation, unsupported language front-end, budget exceeded,
  gold/evaluator field forbidden, conflict recorded, retracted, abstained,
  resource exhausted, etc.).
- **deferred/unprocessed (if supported):** offered items not processed in this
  event (e.g., budget exhausted/partial batch) — must be explicit, not counted
  as consumed or rejected without reason; when unsupported, adapter must
  report them as rejected with budget/resource reason rather than omit.
- For query operations evidence supplied as context refs is accounted
  separately as offered/consumed context evidence; no fabricated consumption.

## 2. Exact set relations, uniqueness and reconciliation

For each response event:

1. Offered IDs form the root multiset/list of items presented; duplicate IDs
   in one request are preserved as separate offered entries with `repeat_of`
   or rejected duplicate record, never silently collapsed.
2. `processed ⊆ offered` (each processed ID appears in offered items).
3. `consumed ⊆ processed ⊆ offered`; `rejected ⊆ offered` and each rejected
   item has nonempty reason; `consumed` items must not also be counted as
   rejected (disjoint final dispositions, or if both attempted the record
   distinguishes final status with reason).
4. `offered = consumed + rejected + deferred` when all offered items receive a
   final disposition; if deferred unsupported, `offered = consumed + rejected`.
   `processed >= consumed + rejected` if processed but pending/deferred;
   counters must reconcile with item list counts.
5. Counters are derived from item ledger entries, not independently invented;
   response `evidence_accounting.{offered,processed,consumed,rejected,items}`
   and compatibility payload counts (`offered`, `consumed`, `rejected`,
   `rejected_evidence_ids`/`rejected_feedback_ids`) must agree.
6. `resource_consumption.evidence_items_consumed` equals consumed count.
   Evaluator independently recounts from request/response logs; self-reported
   learner counters are flagged separately until verified.

## 3. Retry, duplicate, cold-reload and double-count prevention

- **Retries/idempotent replay:** same `event_id` replayed returns original
  accounting with `replayed:true`; it must not add offered/consumed counts to
  learner cumulative exposure or evidence ledger again. Durable event ledger
  (IDENTITY_AND_REPLAY_CONTRACT) links original result.
- **Duplicate evidence across events:** repeated evidence IDs/observations are
  recorded with `repeat_of`/reason; cumulative exposure reports offered and
  consumed separately, counting repeated exposure as offered (and stating
  repeat semantics) while not double-counting a cached/deduplicated
  consumption twice.
- **Cold reload:** evidence provenance/associations are persisted in
  persistent cognitive state and event/replay bookkeeping in administrative
  protocol state; reload must not duplicate prior evidence consumption or lose
  provenance; manifest completeness, raw byte hashes, persistent state digest
  and admin ledger digest verify restored evidence accounting. Administrative
  event-deduplication records are not educational evidence and must never be
  supplied to learner inference as evidence.
- **Rejected vs consumed counters are never conflated;** offered vs consumed
  may be unequal and must be reported as such (René Phase16 exposure control).
- **Administrative records excluded from educational evidence:** examination
  queries may create administrative records/replay entries without changing
  persistent cognitive knowledge or counting as consumed evidence (see
  `EXAMINATION_ISOLATION_CONTRACT.md` and synthetic state-scope cases
  S01–S06). `tril-evidence-v1` covers evidence item/accounting provenance only;
  administrative state uses `tril-admin-state-v1` and persistent knowledge uses
  `tril-state-v1`.

## 4. Provenance and knowledge categories (must stay distinct)

- **Explicit supervised associations:** paired teaching with supplied semantic
  annotation; supervision only, never independently grounded knowledge.
- **Observable evidence:** public before/after world states/tokens, single
  states, allowed context observations.
- **Educator statements/feedback:** reported disagreement/correction/explanation
  as supplied information; not automatically verified knowledge; no prescribed
  recovery.
- **Learner hypotheses:** generated internal candidates; transient unless
  committed; not tutor-assigned.
- **Learner conclusions/commitments:** learner-generated `lresp-*`/`cmt-*`
  identities and outcomes; not evaluator answers.
- **Independent evaluator judgments:** gold/scoring/correctness in evaluator
  custody only; never passed into learner evidence or accounting as learner
  knowledge. A supplied semantic annotation must never be mislabeled as
  independently grounded knowledge in response capability/evidence status.

## 5. Resource budget and accounting cross-reference

- Per-field units, valid ranges, measurement methods, enforcement
  responsibility, scopes (per-request transport vs per-educational-event
  cognitive vs cumulative session/arm), accumulation/reset rules, startup/
  cold-reload costs, retry/idempotency accounting, `UNAVAILABLE` reporting,
  budget exhaustion and interrupted-state semantics are defined authoritatively
  in **`RESOURCE_BUDGET_CONTRACT.md`**. This document does not duplicate that
  table.
- Evidence-specific constraints remain: `evidence_accounting` counters must
  reconcile with item dispositions; `resource_consumption.evidence_items_consumed`
  equals consumed evidence count when measured (or is explicitly
  `UNAVAILABLE`); idempotent retry does not increment cumulative exposure or
  evidence consumption again while actual transport/administrative cost is
  recorded separately; offered/processed/consumed/rejected exposure and actual
  computational consumption remain distinct in fair comparisons; startup
  versus steady-state costs remain separated; budget exhaustion is not a
  completed answer and is distinguished from cognitive incorrectness/
  unsupported/abstain/protocol/execution failure.
