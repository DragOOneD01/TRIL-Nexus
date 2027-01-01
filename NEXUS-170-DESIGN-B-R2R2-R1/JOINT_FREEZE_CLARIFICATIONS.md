# NEXUS-170-DESIGN-B-R2R2-R1 — Joint Contract Freeze Clarifications (Corrective Release)

**Status:** DESIGN ONLY; `joint_approval=PENDING`;
`native_adapter_authorization=NOT_GRANTED`;
`native_adapter_implementation=NOT_STARTED`; `capability_promotion=NONE`.
R2R2-R1 is the corrective release of R2R2: the four clarification groups and
their semantics are unchanged from R2R2, while the local LFS pointer
classification verifier and version metadata/schema `$id` are corrected after
the owner-run R2R2 validation failed on the pointer parser (see
`R2R2_TO_R2R2R1_CHANGELOG.md`). It resolves exactly four clarification groups;
it does not redesign the contract or implement an adapter. René's review concerns R2 at
`9b74b619d528dd175b4a8c35fbeb61341778d650` (14 ACCEPT, 2 CLARIFY, zero blocking
fixes, 88/88 non-cognitive checks, Tiers 1–2 public pass, Tier 3 Windows
checkout byte-hash mismatch externally reported, independent canonicalization
reproduced V01–V06/rejected V07–V10, event identity stable under retry, Tiers
4–5 NOT_RUN). Those findings are treated as **externally reported**, not
locally reproduced; René's Tier 3 pass is not claimed complete. His acceptance
of R2 is **not** approval of every R2R1 or R2R2 change.

| Group | Original R2R1 specification/behavior | R2R2 clarification | Compatibility / joint approval | Authoritative document + validation |
|---|---|---|---|---|
| **A. Historical tree digest** | R2R1 recorded R1R1 digest `1daf…` with one-line algorithm prose; did not fully distinguish Git blob content bytes, Git object id/framing, SHA-256 of Git blob content, SHA-256 of checkout bytes and aggregate historical digest; Windows CRLF/LFS handling undocumented. | Defines `tril-tree-digest-checkout-v1` preimage exactly (96 included R1R1 files excluding any `runs/` directory: LF-delimited path+64-hex records sorted by Unicode casefold of relative POSIX path with exact UTF-8 bytes as tie-break; SHA-256 exact checkout bytes; no normalization; reject duplicate/traversal/backslash/control/symlink; LFS pointer vs materialized checkout and CRLF classifications explicit). Casefold ordering is required to reproduce the historical WindowsPath-sorted `1daf5235…` exactly; plain UTF-8 byte order would be a different new identity. Separately defines `tril-tree-digest-git-blob-v1` (`8f214cd7…` R1R1) and `tril-git-object-id-v1` (`6e490737…` R1R1), Git SHA-1 object framing `blob <len>\0<bytes>`, R1R1 76 LFS pointer differences/0 CRLF/0 unexplained, R2R1 published revision `30bd6598…` identities; vectors T01–T11. | Historical checkout meaning preserved (`1daf…` not replaced); Git provenance identities recorded separately; no historical file or repo config modified. René external CRLF report treated separately. | `HISTORICAL_TREE_DIGEST_SPEC.md`, `HISTORICAL_TREE_DIGEST_VECTORS.json`, `tests/historical_tree_digest.py`; vectors + actual reproduction/git/checkout statuses in validator. |
| **B. Resource-budget units/accounting** | R2R1 listed budget field names and required `resource_consumption` totals; units/measurement/scopes/startup/cold-reload/retry/unavailable/exhaustion accounting were underspecified. | Authoritative per-field table (unit, type/range, measurement, enforcement, scope, accumulation, reset, exhaustion, direct/learner-reported) for all 10 existing fields incl. `max_wall_ms` alias; separates per-request transport, per-educational-event cognitive, cumulative session, cumulative arm, startup/cold-reload and steady-state; idempotent retry records real transport/admin cost but no second exposure/cognitive execution; `UNAVAILABLE` explicit not fabricated zero; exhaustion distinct from wrong answer/unsupported/insufficient/contradictory/protocol/execution failure; optional schema `accounting` scopes + metric `UNAVAILABLE` values; R01–R13 synthetic cases. | Existing budget/consumption fields retained; numeric fixtures remain valid; `UNAVAILABLE`/optional accounting are additive wire-compatible extensions requiring joint approval; no speculative native metrics invented. | `RESOURCE_BUDGET_CONTRACT.md`, `EVIDENCE_ACCOUNTING_CONTRACT.md` cross-ref, `tests/resource_reference.py`, `fixtures/resource_cases.json`, R2R2 resource schema fixture. |
| **C. Canonical numeric-domain closure** | R2R1 accepted `1e20`, canonicalized to `100000000000000000000`, then reparse rejected as unsafe integer -> closure failure. Historical V17 expected acceptance. | R2R2 narrows admitted numeric domain: finite binary64 whose canonical JCS text is a bare decimal integer outside safe range (`1e20`, `-1e20`, `9007199254740992.0`, huge integer literal) is rejected `unsafe_integer`; `1e21`→`1e+21`, `0.000001`, `0.0000001`→`1e-7`, `-0.0`→`0`, safe boundaries, equivalent spellings remain admitted with closure `canonicalize(parse(canonicalize(x))) == canonicalize(x)`. V01–V28 preserved historical; V29–V42 closure vectors added; V17→V29 versioned counterpart; independent Node/RFC evidence and explicit differences from unrestricted RFC 8785. | Intentional narrowing of previously accepted `1e20` wire input (compatibility-impacting; requires joint approval). No domain expansion/safe-integer weakening; protocol/version/profile unchanged. | `CANONICAL_NUMERIC_CLOSURE_REPORT.md`, `CANONICALIZATION_VECTORS_R2R2.json`, `legacy/r2r1/CANONICALIZATION_VECTORS.json`, `legacy/r2r1/tests/tril_canonical.py`, updated `CANONICAL_SERIALIZATION_SPEC.md`. |
| **D. Cognitive identity across sessions** | R2R1 spec included full identity tuple including `session_id` in `tril-state-v1`; R2R1 fixtures did not inject identity fields, so authorized cold-reload session change would alter cognitive state identity under the documented definition. | R2R2 defines `tril-state-v1` as persistent cognitive-content identity only (content: state schema version + knowledge/commitments/evidence associations/persistent journals; excludes ownership tuple, session, snapshot/continuation ids, admin/evaluator/transient). Ownership scope `(experiment_id, learner_id, run_id, arm_id, seed)`, transport session, snapshot/lifecycle transaction and continuation are independent verified bindings; identical content hash alone never authorizes cross-learner/arm/run/experiment/seed restoration. D01–D12 continuity tests cover unchanged content across authorized session change, legitimate learning change, admin-only, wrong learner/arm/run/experiment/seed, unauthorized continuation, replay after cold reload, exam admin records, invalid continuation. | Clarifies state digest semantics; implementations that included ownership/session in `tril-state-v1` must recompute; existing content-only fixtures unchanged; no schema field shape change; requires joint approval. | `COGNITIVE_IDENTITY_CONTINUITY_REPORT.md`, `tests/lifecycle_reference.py`, `fixtures/cognitive_identity_cases.json`, updated identity/lifecycle/canonical/examination/requirements docs. |

## Contract freeze boundaries retained

- Protocol `tril-nexus-educational-contract`, version
  `0.4-proposed-joint-m1`, profile `m1-candidate-r2`; schema version
  `tril-educational-interface/0.4-proposed-joint-m1` (version/profile
  unchanged; schema metadata `$id` updated to R2R2-R1 package namespace).
- Exact R2R1 learner baseline and integration boundaries retained unchanged;
  no new native mechanism or adapter.
- Minimal native M1 scope retained: reset, teach, observe, structured query,
  inspect, save, reload; feedback remains contract operation with honest
  partial/unsupported native behavior; raw-English comprehension unsupported;
  autonomous reconsideration unsupported; HRL/Frontier remains cognitive
  backbone; adapter must not introduce external LLM/parser/semantic repair/
  hypotheses/conclusions/tutor-directed recovery; learner epistemic autonomy
  preserved byte-identically from R1R1.
- `JOINT_FREEZE_CLARIFICATIONS.md` is a design record, **not** joint approval:
  `joint_approval=PENDING`, `native_adapter_authorization=NOT_GRANTED`.
  R2R2-R1 authoring did not execute the validator; actual R2R2-R1 statuses are
  recorded by the owner-run validation, while the prior R2R2 run remains
  preserved as `DESIGN_VALIDATION_PARTIAL`.
- Final candidate status only after owner-run validation and compatibility
  documentation: `M1_JOINT_CONTRACT_FREEZE_CANDIDATE_READY_FOR_APPROVAL`.
  Tier 4 native integration and Tier 5 independent cognitive evaluation remain
  `NOT_RUN`.
