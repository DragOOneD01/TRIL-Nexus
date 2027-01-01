# NEXUS-170-DESIGN-B-R2R2-R1 — Joint Contract Freeze Clarifications (Corrective Release)

**DESIGN ONLY · `joint_approval=PENDING` · `native_adapter_authorization=NOT_GRANTED` · `native_adapter_implementation=NOT_STARTED` · `native_inference=NOT_RUN` · `training=NOT_RUN` · `independent_cognitive_evaluation=NOT_RUN` · `historical_mechanisms_modified=NONE` · `capability_promotion=NONE`.**

Narrow clarification revision of published R2R1 revision
`30bd65984748d0dbd0ba7994a14a82b016361689`; preserves R2R1, R2, R1R1 and all
historical experiments unchanged. **R2R2-R1 is the versioned corrective release
of R2R2:** the owner-run R2R2 validation (`runs/design-validation-v1`) returned
`DESIGN_VALIDATION_PARTIAL` because the local reference verifier's Git LFS
pointer parser expected colon-space fields while actual Git LFS pointers use a
space separator; R2R2 itself and its run record remain untouched. R2R2-R1 fixes
that parser (with a parser self-check), updates version metadata/schema `$id`
namespace, and keeps all four clarification semantics and fixtures unchanged.
See `R2R2_TO_R2R2R1_CHANGELOG.md`. Resolves exactly four freeze clarification
groups:

1. **A — Historical tree digest:** `HISTORICAL_TREE_DIGEST_SPEC.md`,
   `HISTORICAL_TREE_DIGEST_VECTORS.json`, `tests/historical_tree_digest.py`.
   Exact deterministic checkout-byte preimage reproduces R1R1 `1daf5235…`;
   distinguishes Git blob content/object-id/checkout identities, LFS/CRLF
   classification and records R2R1 published identities; no historical file or
   line-ending config modified.
2. **B — Resource budgets/accounting:** `RESOURCE_BUDGET_CONTRACT.md`,
   `tests/resource_reference.py`, `fixtures/resource_cases.json` (R01–R13);
   per-field units/measurement/scopes/startup/cold-reload/retry/unavailable/
   exhaustion; optional schema accounting and `UNAVAILABLE` metric values;
   evidence contract cross-referenced.
3. **C — Canonical numeric closure:** `CANONICAL_NUMERIC_CLOSURE_REPORT.md`,
   `CANONICALIZATION_VECTORS_R2R2.json` V29–V42; historical V01–V28 preserved;
   current canonicalizer closes numeric domain (rejects canonical bare integers
   outside safe range such as `1e20`; preserves `1e21`/decimal/exponent/safe/
   equivalent closure); V17→V29 compatibility narrowing marked for joint approval.
4. **D — Cognitive identity continuity:** `COGNITIVE_IDENTITY_CONTINUITY_REPORT.md`,
   `fixtures/cognitive_identity_cases.json` D01–D12; `tril-state-v1` content-only;
   ownership/session/snapshot/continuation independently verified; unchanged
   content retains digest across authorized session change; cross-scope
   restoration rejected even with identical content hash.

Contract foundation retained: protocol `tril-nexus-educational-contract`,
version `0.4-proposed-joint-m1`, schema
`tril-educational-interface/0.4-proposed-joint-m1`, profile `m1-candidate-r2`
(schema `$id` namespace updated to R2R2-R1). Exact R2R1 learner baseline and
integration boundaries retained unchanged. René's review of R2 at
`9b74b619…` is treated as externally reported/independent R2 evidence, not as
approval of R2R1/R2R2/R2R2-R1 changes; René Tier 3 is not claimed complete.

## Status fields (authored; R2R2-R1 validation not executed by author)

The R2R2 owner-run actual statuses are preserved in the untouched R2R2 package:
`DESIGN_VALIDATION_PARTIAL` / `M1_JOINT_CONTRACT_FREEZE_CANDIDATE_PARTIAL`
with historical digest reproduction, resource accounting, canonical closure,
cognitive identity continuity, historical regression, lifecycle and Tier 1/3
PASS, and Git provenance/checkout-byte/R2R1 published-revision verification and
schema validation FAIL due to the now-fixed LFS pointer parser. R2R2-R1 authored
statuses below are `NOT_RUN` until the owner runs the corrective validator.

- Historical tree-digest clarification: pending `COMPLETE/PARTIAL/BLOCKED`
  (documented; owner validation expected)
- Historical digest reproduction: `NOT_RUN` authored (expected `PASS` if R1R1
  checkout digest `1daf5235…` reproduces; `UNAVAILABLE` if source unavailable)
- Git source provenance verification: `NOT_RUN` authored (expected `PASS` if
  pinned commit/blob/object-id provenance matches)
- Checkout-byte verification: `NOT_RUN` authored (expected `PASS` if checkout
  digest/classification matches)
- Resource-budget clarification: pending `COMPLETE/PARTIAL/BLOCKED`
- Resource-accounting reference validation: `NOT_RUN` authored (expected `PASS`)
- Canonical numeric closure: `NOT_RUN` authored (expected `PASS`)
- Cognitive identity continuity: `NOT_RUN` authored (expected `PASS`)
- Schema validation: `NOT_RUN` authored (expected `PASS`)
- Historical regression validation: `NOT_RUN` authored (expected `PASS`)
- Joint approval: `PENDING`
- Native adapter authorization: `NOT_GRANTED`
- Native adapter implementation: `NOT_STARTED`
- Native inference: `NOT_RUN`
- Training: `NOT_RUN`
- Independent cognitive evaluation: `NOT_RUN`
- Historical mechanisms modified: `NONE`
- Capability promotion: `NONE`

Final candidate status only when all four clarifications resolve, required
validation passes and remaining compatibility decisions are documented:
`M1_JOINT_CONTRACT_FREEZE_CANDIDATE_READY_FOR_APPROVAL`. Tier 4 native
integration and Tier 5 independent cognitive evaluation remain `NOT_RUN`.

## Deliverables / authoritative map

- `JOINT_CONTRACT_SPECIFICATION.md` — authoritative contract spec (version/
  profile retained).
- `JOINT_FREEZE_CLARIFICATIONS.md` — four clarification groups, compatibility/
  joint approval map.
- `HISTORICAL_TREE_DIGEST_SPEC.md` + `HISTORICAL_TREE_DIGEST_VECTORS.json` —
  deterministic tree digest and Git/LFS/CRLF identity spec/vectors.
- `RESOURCE_BUDGET_CONTRACT.md` — authoritative budget/accounting contract.
- `CANONICAL_NUMERIC_CLOSURE_REPORT.md` + `CANONICALIZATION_VECTORS_R2R2.json`
  — closure resolution/vectors; historical `CANONICALIZATION_VECTORS.json`
  V01–V28 preserved.
- `COGNITIVE_IDENTITY_CONTINUITY_REPORT.md` — content identity across sessions.
- `CANONICAL_SERIALIZATION_SPEC.md`, `LIFECYCLE_INTEGRITY_CONTRACT.md`,
  `IDENTITY_AND_REPLAY_CONTRACT.md`, `EVIDENCE_ACCOUNTING_CONTRACT.md`,
  `EXAMINATION_ISOLATION_CONTRACT.md` — updated authoritative definitions.
- `JOINT_DECISION_REGISTER.md` (28 rows) +
  `CONTRACT_RECONCILIATION_MATRIX.json` (26 rows) — decisions/statuses.
- `SNAPSHOT_MANIFEST_REQUIREMENTS.json` — updated ownership/session/state
  hash scope requirements.
- `CURRENT_LEARNER_BASELINE.md/.json` + `NATIVE_INTEGRATION_BOUNDARIES.md` —
  exact baseline unchanged from R2R1.
- `NATIVE_OPERATION_MAPPING.md/.json` + `M1_IMPLEMENTATION_SCOPE.md` +
  `M1_ACCEPTANCE_PLAN.md` — unchanged minimal M1 scope/baseline mapping.
- `R2R1_TO_R2R2_CHANGELOG.md`, `R2R2_TO_R2R2R1_CHANGELOG.md`,
  `R2R2_REGRESSION_REPORT.md`, `INTEGRITY_DEFECT_REPRODUCTION.md`,
  `R2_TO_R2R1_CHANGELOG.md`, `R1R1_TO_R2_CHANGELOG.md`,
  `RENE_JOINT_REVIEW_BRIEF.md`, `REPORT.md`.
- `SOURCE_MANIFEST.json` — R1R1/R2/R2R1 provenance, tree/Git identities,
  source/baseline/checkpoint/evaluator hashes.
- `schemas/` — R2R2-R1 Draft 2020-12 schemas (same structure as R2R2) with
  optional resource accounting/`UNAVAILABLE` metric values and R2R2-R1 `$id`
  namespace; version/profile consts same.
- `legacy/r1r1/`, `legacy/r2/`, `legacy/r2r1/` — immutable historical schemas/
  fixtures/vectors/canonical module.
- `fixtures/` — preserved R2/R2R1 schema fixtures + R2R2 schema fixtures,
  lifecycle L01–L11, identity I01–I16, state-scope S01–S06, manifest M01–M19,
  cognitive D01–D12, resource R01–R13.
- `tests/` — `tril_canonical.py` (R2R2 closure), `lifecycle_reference.py`,
  `resource_reference.py`, `historical_tree_digest.py`,
  `migrate_r1r1_fixtures.py`, `run_schema_conformance.py`.
- `validate_design.py` — single local design validator entry point.

## Local design validation command (single line)

```powershell
& 'D:\Installed Programs\Python314t\python.exe' -u -B .\NEXUS-170-DESIGN-B-R2R2-R1\validate_design.py --out .\NEXUS-170-DESIGN-B-R2R2-R1\runs\design-validation-v1
```

`.venv-neural` lacks `jsonschema`; verified system Python 3.14 has
`jsonschema` 4.26.0. Use `runs\design-validation-v2` if the folder exists.
Design/synthetic validation only; not native adapter/lifecycle/cognitive
validation. Tier 4/5 remain `NOT_RUN`. **Stop after R2R2-R1; await owner
review, René confirmation and explicit native implementation authorization. No
R2R3 or native implementation. No commit/push; promotion NONE.**
