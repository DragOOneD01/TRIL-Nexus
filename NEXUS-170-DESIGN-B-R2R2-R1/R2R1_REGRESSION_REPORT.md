# NEXUS-170-DESIGN-B-R2R1 — Regression Report

**Authored validation status:** design-only; no validation suite/validator was
run by the author. Expected results below are produced by the owner-run
validator; results must be read from `runs/<run>/summary.json` and
`runs/<run>/schema-conformance/summary.json`. Tier 4 native integration and
Tier 5 independent cognitive evaluation are `NOT_RUN`; joint approval
`PENDING`; native adapter `NOT_STARTED`; historical mechanisms modified
`NONE`; capability promotion `NONE`.

## Preserved historical regression coverage

| Set | Preserved location | Count | Expected validation |
|---|---|---:|---|
| R1R1 historical positive fixtures (validated against frozen R1R1 schemas) | `legacy/r1r1/fixtures/valid` + `legacy/r1r1/schemas` | 26 | PASS |
| R1R1 historical negative fixtures (validated against frozen R1R1 schemas) | `legacy/r1r1/fixtures/negative` | 37 | PASS |
| Migrated R1R1 counterparts validated against R2R1 schemas (explicit test-only mechanical helper) | generated into run output `migrated_r1r1_fixtures/` | 63 (26 + 37) | PASS |
| Original R2 schema fixtures (4 valid + 8 negative) validated against R2R1 schemas | `fixtures/valid` + `fixtures/negative` | 12 | PASS |
| Original R2 schema fixtures validated against preserved R2 schemas | `legacy/r2/fixtures` + `legacy/r2/schemas` | 12 (4 + 8) | PASS |
| Original R2 canonicalization vectors | `CANONICALIZATION_VECTORS.json` V01–V12 | 12 | PASS (unchanged) |
| Original R2 lifecycle reference cases | `fixtures/lifecycle_cases.json` (and `legacy/r2/fixtures/lifecycle_cases.json`) | 11 (L01–L11) | PASS via preserved legacy checker |

## New R2R1 coverage

| Set | Location | Count | Expected validation |
|---|---|---:|---|
| R2R1 extra schema fixtures (3 valid + 3 negative: raw exam context, read-only unsupported response, schema-valid other-learner manifest; exam mutation allowed negative, raw interpretation field negative, manifest missing learner negative) | `fixtures/r2r1/valid`, `fixtures/r2r1/negative` | 6 | PASS |
| Canonicalization vectors V13–V28 added (numeric thresholds, negative zero, safe/unsafe integers, equivalent spellings, Unicode ordering/lone surrogate, RFC 8785 Appendix B samples, new domain separation) | `CANONICALIZATION_VECTORS.json` | 16 added, 28 total | PASS |
| Strict identity/replay reference cases I01–I16 | `fixtures/lifecycle_cases_r2r1.json` | 16 | PASS |
| State-scope reference cases S01–S06 (persistent cognitive vs administrative vs evaluator vs transient) | `fixtures/lifecycle_cases_r2r1.json` | 6 | PASS |
| Manifest completeness/snapshot integrity reference cases M01–M19 | `fixtures/manifest_cases.json` + `SNAPSHOT_MANIFEST_REQUIREMENTS.json` | 19 | PASS |
| R2 defect reproduction probes (original R2 read-only vs corrected R2R1) | `tests/run_schema_conformance.py` / `defect-reproduction.json` | 3 reported defects + supplementary lone-surrogate key | expected `COMPLETE` |
| Preserved R2 old lifecycle cases L01–L11 | `fixtures/lifecycle_cases.json` | 11 | PASS |

## Expected validator status fields (owner run)

- Integrity defect reproduction: expected `COMPLETE`; authored `NOT_RUN`.
- Canonicalization validation: expected `PASS` (V01–V28 + defect probe); authored `NOT_RUN`.
- Identity and replay reference validation: expected `PASS` (I01–I16/S01–S06); authored `NOT_RUN`.
- Manifest completeness reference validation: expected `PASS` (M01–M19); authored `NOT_RUN`.
- Current learner baseline identification: expected `COMPLETE`; authored pending validation.
- Schema validation: expected `PASS`; authored `NOT_RUN`.
- Historical regression validation: expected `PASS`; authored `NOT_RUN`.
- Lifecycle design validation: expected `PASS`; authored `NOT_RUN`.
- Joint approval: `PENDING`.
- Native adapter implementation: `NOT_STARTED`.
- Native inference: `NOT_RUN`.
- Training: `NOT_RUN`.
- Independent cognitive evaluation: `NOT_RUN`.
- Historical mechanisms modified: `NONE`.
- Capability promotion: `NONE`.
- Tier 4 native integration: `NOT_RUN`; Tier 5 independent cognitive evaluation: `NOT_RUN`.

Final candidate status only if all required design checks pass and baseline/
integration boundaries are documented:
`M1_CONTRACT_INTEGRITY_AND_LEARNER_BASELINE_READY_FOR_JOINT_REVIEW`. Otherwise
report unresolved technical blockers directly. Reference checker passing
synthetic cases does **not** establish native lifecycle enforcement or
cognitive capability.

## What is deliberately not validated here

No native adapter implementation/execution, no native inference, no training/
fine-tuning, no cognitive experiment, no new parser/transformer/cognitive
module, no external runtime LLM/network, no checkpoint/journal/history
modification, no sealed examination access, no simulated cognitive success,
no capability promotion. Tier 4/5 remain `NOT_RUN`; joint approval remains
`PENDING`.
