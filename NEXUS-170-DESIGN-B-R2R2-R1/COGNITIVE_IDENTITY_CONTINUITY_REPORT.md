# NEXUS-170-DESIGN-B-R2R2-R1 — Cognitive Identity Continuity Report

**Status:** DESIGN ONLY; authored validation `NOT_RUN`; expected
`cognitive_identity_continuity=PASS` only after owner-run validator; joint
approval `PENDING`; `native_adapter_authorization=NOT_GRANTED`;
`capability_promotion=NONE`.

## 1. Original R2R1 behavior and reported issue

R2R1 `CANONICAL_SERIALIZATION_SPEC.md` §4 defined `tril-state-v1` as including
the full learner/experiment identity tuple
`(experiment_id, learner_id, run_id, session_id, arm_id, seed)` together with
acquired cognitive content. R2R1 `LIFECYCLE_INTEGRITY_CONTRACT.md` also called
the full identity tuple part of mutable persistent learner-state identity, and
`tests/lifecycle_reference.py` `mutable_manifest_projection` included
`session_id` in the identity block.

Reference-checker behavior in R2R1: `check_state_scope_case` computed
`domain_digest('tril-state-v1', persistent_before)` over the fixture's
persistent content object; the R2R1 state-scope fixtures (`S01`–`S06`) did not
inject identity fields into that object, so the documented identity-tuple
inclusion was not exercised by those tests. The specification defect is
reproduced as follows:

- under R2R1's documented inclusion, the same acquired content with
  `session_id=A` vs `session_id=B` would receive different `tril-state-v1`
  digests;
- an authorized cold reload into a new transport session therefore would imply
  a changed cognitive-state identity even though acquired knowledge is
  unchanged;
- conversely, if implemented by content-only hashing but authorized solely by
  content hash equality, identical content across learners/arms would be
  insufficient to block cross-scope restoration.

The owner-side review issue is therefore valid at the contract level and is
corrected without weakening identity containment or replay protection.

## 2. Corrected R2R2 identity separation

| Scope | Identity / digest | Included fields | Excluded fields / purpose |
|---|---|---|---|
| 1. Frozen-component identity | `tril-manifest-v1` frozen component manifest; `core_hash`, `core_hashes`, baseline identifier | frozen source/checkpoint raw byte SHA-256, manifest schema/profile/baseline/component metadata | learner/session state, mutable journals, admin/evaluator/transient state; proves mechanisms unchanged |
| 2. Persistent cognitive-content identity | **`tril-state-v1` content digest** | `state_schema_version`, acquired knowledge/schemas/concepts, learner commitments/hypotheses committed, evidence associations/provenance, persistent educational journal semantic content | **all ownership tuple fields, `session_id`, snapshot/lifecycle ids, admin/evaluator/transient state, transport framing**. Stable across authorized session change; changes only with actual persistent cognitive content |
| 3. Learner ownership and experimental-scope identity | independent verified binding: `experiment_id`, `learner_id`, `run_id`, `arm_id`, `seed` | stable ownership/experimental scope in request/response/event/snapshot/continuation records | never inferred from content hash; cross-learner/arm/run/experiment/seed restoration rejected even with identical content digest |
| 4. Administrative protocol-state identity | `tril-admin-state-v1` (`event_ledger_sha256`) | event ledger/dedup, request correlation, replay protection, transport bookkeeping, lifecycle transaction metadata, verified continuation records | never educational knowledge; may change with exam/admin bookkeeping; does not alter `tril-state-v1` |
| 5. Transport session identity | `session_id` (`sess-*`), `old_session_id`/`new_session_id` in continuation | runtime/transport session context; recorded in admin state/snapshot/lifecycle binding | not in `tril-state-v1`; may change only via verified authorized cold-reload continuation; unauthorized change rejected |
| 6. Snapshot/lifecycle transaction identity | `snapshot_id`, full snapshot manifest digest (`tril-snapshot-manifest-v1`), mutable manifest (`tril-mutable-state-v1`), `continuation_id` (`tril-continuation-v1`) | full snapshot identity tuple including `snapshot_id`/`session_id`, ownership scope, `state_hash` content digest, component/admin/frozen hashes, verified reload binding | transaction/lifecycle binding; does not replace content digest; identity binding verified independently |

`tril-mutable-state-v1` (R2R2 clarification) now projects the stable ownership
scope (`experiment_id`, `learner_id`, `run_id`, `arm_id`, `seed`) + content
digest + component hashes + admin ledger digest + capability profile; it no
longer embeds transport `session_id`. The full snapshot manifest
(`tril-snapshot-manifest-v1`) still includes `snapshot_id` and `session_id`
and is the lifecycle authorization record. `tril-continuation-v1` remains the
verified admin binding old_session -> new_session + ownership scope +
snapshot_id + content state hash + core/frozen/mutable/admin digests.

## 3. Required invariants (enforced by D01–D12 reference cases)

1. Unchanged cognitive content retains the same `tril-state-v1` digest across
   an authorized cold-reload session change (D01).
2. Actual learning changes the `tril-state-v1` digest when persistent cognitive
   content changes (D02).
3. Administrative bookkeeping does not alter `tril-state-v1` (D03, D08).
4. A new transport session has independently identifiable admin/snapshot
   context and requires a verified continuation record (D01, D06, D12).
5. Unauthorized cross-learner, cross-arm, cross-run, cross-experiment and
   cross-seed restoration is rejected even with identical cognitive content
   digest (D04, D05, D09, D10, D11).
6. Educational event deduplication remains effective after authorized cold
   reload; replay is idempotent with no duplicate mutation (D07; R2R1 I10
   preserved).
7. Identical content hashes alone are insufficient to establish restoration
   authorization; ownership scope + continuation snapshot binding are
   independently verified (D04/D05/D09–D12).
8. Examination queries may create administrative records without changing
   persistent cognitive content (D08; S01–S06 preserved).

## 4. Compatibility impact and joint approval

- This is a clarification/correction of the `tril-state-v1` field domain:
  implementations that followed R2R1's documented inclusion of ownership
  tuple/session in `tril-state-v1` must recompute state digests using
  content-only definition. State objects in existing R2R1 fixtures contained
  content only, so their expected digest behavior is preserved; no historical
  fixture or expectation is rewritten.
- Protocol/version/profile identifiers remain
  `tril-nexus-educational-contract` / `0.4-proposed-joint-m1` /
  `m1-candidate-r2`; no schema field shape change is required for this group.
- Cross-owner/arm authorization and replay protection are not weakened:
  ownership scope and snapshot/continuation binding remain mandatory and are
  tested with identical-content negative controls.
- Compatibility clarification requires explicit joint approval; it is a
  semantic correction, not capability or adapter implementation evidence. No
  native adapter, inference, training or historical mechanism modification was
  performed; local validation was not executed by the author.
