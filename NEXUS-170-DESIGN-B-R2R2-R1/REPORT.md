# NEXUS-170-DESIGN-B-R2R2-R1 — Design Report (Joint Contract Freeze Clarifications, Corrective Release)

**R2R2-R1 is a versioned corrective release of R2R2.** The owner-run R2R2
validation (`NEXUS-170-DESIGN-B-R2R2/runs/design-validation-v1`) returned
`DESIGN_VALIDATION_PARTIAL` / `M1_JOINT_CONTRACT_FREEZE_CANDIDATE_PARTIAL`.
All 12 original R2 fixtures, 6 R2R1 extra fixtures, 2 R2R2 extra fixtures, 63
legacy R1R1 fixtures, 63 migrated R1R1 fixtures and 12 preserved R2 fixtures
passed; historical digest reproduction, resource accounting, canonical
numeric closure, cognitive identity continuity, historical regression,
lifecycle and Tier 1/3 passed. Git provenance, checkout-byte and R2R1
published-revision verification failed because the R2R2 reference verifier's
LFS pointer parser expected colon-space fields while actual Git LFS pointer
lines are space-separated (`oid sha256:<hex>` and `size <n>`), causing 76 R1R1
and 136 R2R1 LFS-smudged files to be labeled `lfs_pointer_mismatch`.
R2R2-R1 fixes `tests/run_schema_conformance.py` to parse actual LFS pointer
bytes, adds a parser self-check, and version-updates metadata/schema `$id`/
documentation. R2R2 and its run record remain untouched; clarification
semantics, fixtures, historical artifacts and contract version/profile are
unchanged. See `R2R2_TO_R2R2R1_CHANGELOG.md`.

## Required status reporting (R2R2-R1 authored; validation NOT_RUN by author)

- Historical tree-digest clarification: `NOT_RUN` authored; expected
  `COMPLETE/PARTIAL/BLOCKED` after owner validation (documented complete in
  specification/vectors; Git provenance may be `NOT_RUN`/`UNAVAILABLE` if Git
  unavailable—not hidden).
- Historical digest reproduction: `NOT_RUN` authored; expected `PASS` if
  checkout digest reproduces historical R1R1 `1daf5235…`; `FAIL`/`UNAVAILABLE`
  otherwise.
- Git source provenance verification: `NOT_RUN` authored; expected `PASS` if
  pinned R1R1 subtree/blob/object identities and R2R1 publication match.
- Checkout-byte verification: `NOT_RUN` authored; expected `PASS` if checkout
  digest/classification matches (R1R1 96 files; 76 LFS smudge, 0 CRLF,
  0 unexplained locally).
- Resource-budget clarification: `NOT_RUN` authored; expected `COMPLETE`.
- Resource-accounting reference validation: `NOT_RUN` authored; expected `PASS`
  (R01–R13).
- Canonical numeric closure: `NOT_RUN` authored; expected `PASS` (V29–V42
  closure + V17→V29 counterpart + reproduction).
- Cognitive identity continuity: `NOT_RUN` authored; expected `PASS`
  (D01–D12).
- Schema validation: `NOT_RUN` authored; expected `PASS`.
- Historical regression validation: `NOT_RUN` authored; expected `PASS`.
- Joint approval: `PENDING`.
- Native adapter authorization: `NOT_GRANTED`.
- Native adapter implementation: `NOT_STARTED`.
- Native inference: `NOT_RUN`.
- Training: `NOT_RUN`.
- Independent cognitive evaluation: `NOT_RUN`.
- Historical mechanisms modified: `NONE`.
- Capability promotion: `NONE`.
- Tier 4 native integration / Tier 5 independent cognitive evaluation:
  `NOT_RUN`.

Final candidate status only if all four clarification groups resolve, required
validation passes and remaining compatibility decisions are documented:
`M1_JOINT_CONTRACT_FREEZE_CANDIDATE_READY_FOR_APPROVAL`. No validation was
executed by the author; no PASS is claimed by authoring; if historical
reproduction/Git provenance cannot complete, report precise limitation/impact,
never hide blocker to obtain desired status.

## Clarification outcomes

### Clarification A — historical tree digest

`HISTORICAL_TREE_DIGEST_SPEC.md` defines exact `tril-tree-digest-checkout-v1`
algorithm (inventory excluding any `runs/` dir; relative POSIX UTF-8 paths;
Unicode casefold ordering + exact UTF-8 tie-break required to reproduce the
historical WindowsPath-sorted digest; exact checkout bytes; per-file SHA-256
lowercase hex; record `path\nhex\n`; final SHA-256; duplicate/traversal/
backslash/control/symlink rejection; LFS pointer/materialization and CRLF
classification).
It reproduces R1R1 historical digest
`1daf5235afb2c76f02890db4a0afd66dfbfbdedeee834758197dde7363193e01` exactly
(96 files, 3 tracked run files excluded). Git blob content/object-id/checkout
identities are distinguished; R1R1 Git provenance aggregates
`8f214cd7…`/`6e49…`, 76 LFS smudges, 0 CRLF, 0 unexplained in this checkout.
R2R1 published revision `30bd65984748d0dbd0ba7994a14a82b016361689` exact
publication and package tree/Git identities recorded; no historical file or
line-ending configuration modified. René external CRLF report is externally
reported, not locally reproduced; local mismatch classification is LFS smudge.
Synthetic/rejection vectors T01–T11 in
`HISTORICAL_TREE_DIGEST_VECTORS.json`; reference implementation
`tests/historical_tree_digest.py`.

### Clarification B — resource budget units/accounting

`RESOURCE_BUDGET_CONTRACT.md` is authoritative for all existing request budget
fields (`max_teach_items`, `max_observe_items`, `max_feedback_items`,
`max_query_chars`, `max_wall_seconds`, `max_steps`, `max_hrl_calls`,
`max_candidate_evaluations`, `max_evidence_items`, optional `max_wall_ms`
alias) with unit/type/range/measurement/enforcement/scope/accumulation/reset/
exhaustion/measurability; separates per-request transport, per-educational-event
cognitive, cumulative session, cumulative experimental-arm, startup/cold
reload and steady-state costs; idempotent retry no duplicate exposure/cognitive
execution while actual transport/administrative cost recorded; rejected
duplicate no execution/exposure; `UNAVAILABLE` explicit not zero; exhaustion
distinct from wrong answer/unsupported/insufficient/contradictory/protocol/
execution failure; interrupted/partial consumption accounting without claiming
unimplemented transactional guarantees. Schema adds optional `accounting`
scopes and `UNAVAILABLE` metric values (compatible additive extension requiring
joint approval). Synthetic R01–R13 reference cases.

### Clarification C — canonical numeric-domain closure

R2R1 closure defect reproduced (`1e20`→`100000000000000000000`→reparse
`unsafe_integer`). R2R2 narrows admitted numeric domain: finite binary64 whose
canonical text is a bare integer outside safe range (`1e20`, `-1e20`,
`9007199254740992.0`, huge literal) rejected `unsafe_integer`; `1e21`→`1e+21`,
`0.000001`, `0.0000001`→`1e-7`, `-0.0`→`0`, safe bounds and equivalent
accepted spellings round-trip with closure. V01–V28 historical preserved in
`CANONICALIZATION_VECTORS.json` and legacy module; V29–V42 closure vectors
added; V17→V29 versioned counterpart; independent Node/RFC evidence and
explicit differences from unrestricted RFC 8785 documented. Compatibility
impact: `1e20` previously accepted is now rejected; requires joint approval; no
numeric expansion/safe-integer weakening, no contract version/profile change.

### Clarification D — cognitive identity across sessions

`COGNITIVE_IDENTITY_CONTINUITY_REPORT.md` defines `tril-state-v1` as persistent
cognitive-content identity only (no ownership tuple/session/snapshot/admin/
evaluator/transient); ownership scope `(experiment_id, learner_id, run_id,
arm_id, seed)`, transport session, snapshot/lifecycle transaction and
continuation are independently verified. D01–D12 cover unchanged content
across authorized session change, legitimate learning change, admin-only
mutation, wrong learner/arm/run/experiment/seed with identical content,
unauthorized session change, replay after authorized cold reload, exam admin
records and invalid continuation. All R2R1 identity/lifecycle/state tests
preserved. Semantic state-digest clarification requires joint approval.

## Source provenance, preservation and validation

- Native source baseline unchanged `5334647cba1ce42146328754347ecf628b49901b`;
  R2R2-R1 local base is published R2R1 revision `30bd6598…`; no native source,
  checkpoint, journal or historical file modified. R2/R2R1/R1R1 and the
  delivered R2R2 package/run are preserved immutable; legacy R2R1 vectors/
  canonical module/schemas/fixtures preserved under `legacy/r2r1/`.
- René's independent R2 validation (14 ACCEPT, 2 CLARIFY, zero blocking fixes,
  88/88 non-cognitive checks, Tiers 1–2 public pass, Tier 3 reported checkout
  byte mismatch, independent canonicalization V01–V06/V07–V10, event identity
  stable under retry, Tiers 4–5 NOT_RUN) is treated as
  externally reported, not locally reproduced; René Tier 3 is not claimed
  complete and his R2 acceptance is not R2R1/R2R2/R2R2-R1 approval.
- Validator runs Tiers 1–3 design/synthetic: schema integrity/conformance,
  historical regression (R1R1/R2/R2R1 fixtures/vectors/lifecycle), historical
  tree digest/Git provenance/checkout verification, canonical closure,
  cognitive continuity, resource accounting, manifest/identity/state/lifecycle
  checks. Tier 4 native integration and Tier 5 independent cognitive evaluation
  are `NOT_RUN`; schema/reference validation is not native lifecycle or
  cognitive validation; no native adapter/inference/training/sealed exam
  access/capability promotion. No commit/push; stop after R2R2-R1.

## Validation command (single line)

```powershell
& 'D:\Installed Programs\Python314t\python.exe' -u -B .\NEXUS-170-DESIGN-B-R2R2-R1\validate_design.py --out .\NEXUS-170-DESIGN-B-R2R2-R1\runs\design-validation-v1
```

Use `runs\design-validation-v2` if exists. `.venv-neural` lacks `jsonschema`;
verified system Python 3.14 has 4.26.0. Await owner review, René confirmation
and explicit native implementation authorization; do not start R2R3 or native
M1 implementation.
