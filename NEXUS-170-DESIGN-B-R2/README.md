# NEXUS-170-DESIGN-B-R2 — M1 Joint Contract Finalization Candidate

**DESIGN ONLY · `joint_approval=PENDING` · `native_adapter_implementation=NOT_STARTED` · `native_inference=NOT_RUN` · `training=NOT_RUN` · `independent_cognitive_evaluation=NOT_RUN` · `historical_mechanisms_modified=NONE` · `capability_promotion=NONE`.**

Revision reconciling `NEXUS-170-DESIGN-B-R1R1` (learner-side), René's pinned
Phase15/16 evaluator review bundle (`61600d13970f1a258b73cf48118cec0fc0baf053`)
and proposed M1 defaults into a single proposed candidate:

- Protocol `tril-nexus-educational-contract`
- Version **`0.4-proposed-joint-m1`**
- Schema version **`tril-educational-interface/0.4-proposed-joint-m1`**
- M1 profile **`m1-candidate-r2`**

No earlier file, native mechanism, checkpoint, journal, manifest or result was
modified. No adapter, inference, training, sealed exam access or new cognitive
module/parser/transformer was implemented/executed.

## Status fields

- Design completeness: `COMPLETE` (after owner-run validation; as authored validation pending)
- Schema validation: `PASS` expected after owner-run validator; authored `NOT_RUN`
- Lifecycle design validation: `PASS` expected after owner-run validator; authored `NOT_RUN`
- Joint approval: `PENDING`
- Native adapter implementation: `NOT_STARTED`
- Native inference: `NOT_RUN`
- Training: `NOT_RUN`
- Independent cognitive evaluation: `NOT_RUN`
- Historical mechanisms modified: `NONE`
- Capability promotion: `NONE`

Final candidate status only if all required design deliverables and applicable
validation checks pass: `M1_JOINT_CONTRACT_FINALIZATION_CANDIDATE_READY_FOR_REVIEW`.

## Deliverables / authoritative map

- `JOINT_CONTRACT_SPECIFICATION.md` — single authoritative R2 contract spec.
- `JOINT_DECISION_REGISTER.md` + `CONTRACT_RECONCILIATION_MATRIX.json` — 14+
  joint decisions and field-level reconciliation with explicit decision states.
- `CANONICAL_SERIALIZATION_SPEC.md` + `CANONICALIZATION_VECTORS.json` —
  TRIL-CJ-1 restricted RFC 8785 profile and public vectors V01–V12.
- `LIFECYCLE_INTEGRITY_CONTRACT.md` — reset/save/cold-reload, manifest/state
  identity, schema-vs-lifecycle limits, René wrong-hash/other-learner cases.
- `IDENTITY_AND_REPLAY_CONTRACT.md` — identity scopes, durable event
  idempotency, crash/retry semantics, no exactly-once overclaim.
- `EVIDENCE_ACCOUNTING_CONTRACT.md` — item-level accounting, provenance,
  resource units, startup vs steady-state, no double counting.
- `LEARNER_EPISTEMIC_AUTONOMY.md` — byte-identical R1R1 autonomy principles.
- `EXAMINATION_ISOLATION_CONTRACT.md` — education vs raw-language vs structured
  diagnostics, read-only persistent state, transient cognition permitted.
- `NATIVE_OPERATION_MAPPING.md` / `NATIVE_OPERATION_MAPPING.json` — exact native
  callables/signatures/source lines/dependencies/gaps for eight operations.
- `M1_IMPLEMENTATION_SCOPE.md` / `M1_ACCEPTANCE_PLAN.md` — bounded adapter
  scope (no cognition) and Tiers 1–5 validation/acceptance criteria.
- `R1R1_TO_R2_CHANGELOG.md` — wire changes and supersession/migration notes.
- `RENE_JOINT_REVIEW_BRIEF.md` — concise English brief for joint review.
- `SOURCE_MANIFEST.json` — baseline commit, R1R1 tree digest, legacy copies,
  native sources, evaluator Phase15/16 pinned file hashes.
- `schemas/` — R2 Draft 2020-12 `common.defs.json`, request/response entry
  points, eight operation payload entry points.
- `legacy/r1r1/schemas/` + `legacy/r1r1/fixtures/` — immutable original R1R1
  schemas and 26 positive + 37 negative fixtures for historical regression.
- `fixtures/valid/` + `fixtures/negative/` — R2 native synthetic fixtures
  (new profile/retry/capability/hash/feedback/raw-query cases).
- `fixtures/lifecycle_cases.json` — schema-neutral synthetic lifecycle cases
  L01–L11 (test-only reference checker, not native adapter).
- `tests/tril_canonical.py`, `tests/migrate_r1r1_fixtures.py`,
  `tests/run_schema_conformance.py` — canonical reference implementation,
  explicit mechanical migration helper, executable Tiers 1–3 runner.
- `validate_design.py` — local design validator entry point.

## Local design validation command (single line)

```powershell
& 'D:\Installed Programs\Python314t\python.exe' -u -B .\NEXUS-170-DESIGN-B-R2\validate_design.py --out .\NEXUS-170-DESIGN-B-R2\runs\design-validation-v1
```

The project `.venv-neural` interpreter does not have `jsonschema` installed;
the verified system Python 3.14 environment has `jsonschema` 4.26.0 (used for
R1/R1R1 validation).

If the output folder exists, use `runs\design-validation-v2`. The validator
writes a fresh run directory with `summary.json`, schema conformance results,
fixture results and materialized migrated counterparts. It performs package,
schema, synthetic lifecycle reference and consistency validation only; it is
**not** native adapter execution or cognitive validation. Tier 4 native
integration and Tier 5 independent cognitive evaluation remain `NOT_RUN`.

**Stop condition:** await owner review and explicit joint approval before
starting native M1 implementation. No automatic commit/push; promotion remains
`NONE`.
