# NEXUS-170-DESIGN-B-R2R2-R1 — Regression Report (R2R2 Clarifications Retained)

**R2R2-R1 corrective-release note:** the preserved R2R2 package was run by the
owner and returned `DESIGN_VALIDATION_PARTIAL`; all schema fixtures passed and
historical digest reproduction/resource/canonical/cognitive/historical
regression/lifecycle/Tier 1/Tier 3 passed, while Git provenance, checkout-byte
and R2R1 published-revision verification FAILed due to the R2R2 local LFS
pointer parser expecting colon-space fields. R2R2-R1 fixes that parser and adds
a parser self-check; the R2R2 run record remains untouched. See
`R2R2_TO_R2R2R1_CHANGELOG.md`.

**Authored validation status (R2R2-R1):** no validation suite/validator was
executed by the author. Expected results below are produced by the owner-run
validator; read actual status from `runs/<run>/summary.json` and
`runs/<run>/schema-conformance/summary.json`. Author statuses: all validation
fields `NOT_RUN`/pending; `joint_approval=PENDING`;
`native_adapter_authorization=NOT_GRANTED`;
`native_adapter_implementation=NOT_STARTED`; Tier 4/5 `NOT_RUN`;
`capability_promotion=NONE`; `historical_mechanisms_modified=NONE`.

## Preserved regression suite (R2R1 and earlier)

- R1R1 26 positive + 37 negative historical fixtures against frozen R1R1
  schemas (63); migrated R1R1 counterparts against R2R2-R1 schemas (63).
- R2 originals 4 positive + 8 negative against preserved R2 schemas and R2R2-R1
  schemas; R2R1 extra 3 positive + 3 negative against R2R2-R1 schemas; R2R2 extra
  1 positive resource-accounting fixture + 1 negative nested-accounting
  fixture.
- Historical canonicalization V01–V28 preserved byte-identically in
  `CANONICALIZATION_VECTORS.json` and validated with preserved
  `legacy/r2r1/tests/tril_canonical.py` (V17 historical acceptance preserved).
- Original lifecycle L01–L11 preserved; R2R1 strict identity/replay I01–I16,
  state-scope S01–S06, manifest M01–M19 preserved (manifest tests use updated
  ownership-scoped mutable projection).
- R2 defect reproduction probes preserved (R2R1 integrity defects).

## New R2R2 coverage

- **Historical tree digest:** synthetic T01 (base tree exact records/
  preimage/digest under casefold order), T02 order permutation, T03/T04 LF vs CRLF different,
  T05 changed content negative, T06 exclusion rule, T07–T11 duplicate/
  traversal/absolute/backslash/symlink rejection; actual R1R1 historical
  reproduction `1daf5235…` (96 files); separate R1R1 Git provenance
  `8f214cd7…` / `6e490737…` with 76 LFS smudges, 0 CRLF, 0 unexplained;
  R2R1 published revision `30bd6598…` checkout/Git identities.
  Expected: `historical_tree_digest_clarification=COMPLETE`,
  `historical_digest_reproduction=PASS`,
  `git_source_provenance_verification=PASS`,
  `checkout_byte_verification=PASS`, `r2r1_published_revision_verification=PASS`.
- **Resource accounting:** R01–R13 (+R04b) covering per-event limits,
  cumulative session, cumulative arm, startup once, no recount, cold reload,
  idempotent retry no duplicate exposure, legitimate retry transport cost,
  rejected duplicate, runtime exhaustion partial consumption, unavailable
  metric not zero, exhaustion vs cognitive correctness, interrupted partial
  accounting, transport/admin separation. Expected
  `resource_accounting_reference_validation=PASS`,
  `resource_budget_clarification=COMPLETE`.
- **Canonical numeric closure:** R2R1 legacy defect reproduction (`1e20` ->
  `100000000000000000000` -> reparse unsafe_integer); historical V01–V28
  legacy PASS; R2R2 V29–V42 closure vectors PASS (V29/V30/V38–V40 unsafe
  domain rejects, V31–V37 closure/round-trip, V41/V42 non-finite rejects);
  V17→V29 versioned counterpart. Expected `canonical_numeric_closure=PASS`.
- **Cognitive identity continuity:** D01–D12 covering unchanged content across
  authorized session change, legitimate learning change, admin-only mutation,
  wrong learner/arm/run/experiment/seed with identical content, unauthorized
  session continuation, replay after cold reload, exam admin records, invalid
  continuation. Expected `cognitive_identity_continuity=PASS`.

## Required status reporting (owner run)

Separate fields: historical tree-digest clarification
`COMPLETE/PARTIAL/BLOCKED`; historical digest reproduction
`PASS/FAIL/NOT_RUN/UNAVAILABLE`; Git source provenance verification
`PASS/FAIL/NOT_RUN`; checkout-byte verification `PASS/FAIL/NOT_RUN`;
resource-budget clarification `COMPLETE/PARTIAL/BLOCKED`; resource-accounting
reference validation `PASS/FAIL/NOT_RUN`; canonical numeric closure
`PASS/FAIL/NOT_RUN`; cognitive identity continuity `PASS/FAIL/NOT_RUN`; schema
validation `PASS/FAIL/NOT_RUN`; historical regression validation
`PASS/FAIL/NOT_RUN`; joint approval `PENDING`; native adapter authorization
`NOT_GRANTED`; native adapter implementation `NOT_STARTED`; native inference
`NOT_RUN`; training `NOT_RUN`; independent cognitive evaluation `NOT_RUN`;
historical mechanisms modified `NONE`; capability promotion `NONE`.
Final candidate status only if all four clarification groups resolve, required
validation passes and remaining compatibility decisions are documented:
`M1_JOINT_CONTRACT_FREEZE_CANDIDATE_READY_FOR_APPROVAL`. If historical
reproduction/Git provenance cannot complete, report limitation and impact;
never obscure blocker to obtain final status. Local validation is reported
separately from René's independent R2 validation; René Tier 3 is not claimed
complete and his R2 acceptance is not R2R1/R2R2/R2R2-R1 approval.
