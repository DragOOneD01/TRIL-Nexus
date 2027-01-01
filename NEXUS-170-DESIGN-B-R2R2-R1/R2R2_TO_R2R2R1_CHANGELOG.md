# R2R2 → R2R2-R1 Changelog (Corrective Release)

## Version relationship and preservation

- **Published parent:** `NEXUS-170-DESIGN-B-R2R1` at Git revision
  `30bd65984748d0dbd0ba7994a14a82b016361689`.
- **Delivered predecessor (preserved unchanged):** `NEXUS-170-DESIGN-B-R2R2`
  (`Joint Contract Freeze Clarifications`), including its untouched owner-run
  validation output under
  `NEXUS-170-DESIGN-B-R2R2/runs/design-validation-v1/`.
- **This implementation:** `NEXUS-170-DESIGN-B-R2R2-R1`, the corrective design
  release. All four R2R2 clarification semantics, fixtures, vectors, historical
  documents and legacy copies are retained; no historical file, checkpoint,
  journal, native source, R2, R1R1 or R2R1 artifact was modified.

## Observed R2R2 owner-run failure (preserved as history)

The owner ran the R2R2 validator command:

```powershell
& 'D:\Installed Programs\Python314t\python.exe' -u -B .\NEXUS-170-DESIGN-B-R2R2\validate_design.py --out .\NEXUS-170-DESIGN-B-R2R2\runs\design-validation-v1
```

It returned `DESIGN_VALIDATION_PARTIAL` and
`M1_JOINT_CONTRACT_FREEZE_CANDIDATE_PARTIAL` with:

- `PASS`: historical digest reproduction, resource-budget clarification,
  resource accounting reference, canonical numeric closure, cognitive identity
  continuity, historical regression validation, lifecycle design validation,
  Tier 1 schema integrity and Tier 3 design/lifecycle consistency.
- `FAIL`: Git source provenance verification, checkout-byte verification,
  R2R1 published-revision verification, schema validation (because Tier 2
  inherited the provenance/checkout failure), and consequently
  `historical_tree_digest_clarification=PARTIAL`.
- All schema fixtures passed (`failed_fixtures: []`): 4 R2 + 8 R2 negative,
  3 R2R1 positive + 3 negative, 1 R2R2 positive + 1 negative, 26 legacy R1R1
  positive + 37 negative, 26 migrated R1R1 positive + 37 negative, and
  4 preserved R2 positive + 8 negative.
- Tier 4 native integration and Tier 5 independent cognitive evaluation
  remained `NOT_RUN`.

**Root cause:** `tests/run_schema_conformance.py::_classify_git_vs_checkout`
parsed Git LFS pointer text by looking for `": "` field separators, but actual
Git LFS pointers in this repository use a space separator:

```text
version https://git-lfs.github.com/spec/v1
oid sha256:<64 hex>
size <bytes>
```

Consequently every LFS-smudged file was recorded as
`lfs_pointer_mismatch` in `unexplained_differences`: 76 R1R1 files and 136
R2R1 files, producing `lfs_smudge_differences=0` and failing provenance/
checkout verification even though the actual checkout/Git digests matched the
recorded historical identities. The historical checkout digest itself
(`1daf5235…` for R1R1, 96 files; `7d4ec305…` for R2R1, 164 files) was already
correctly reproduced.

## R2R2-R1 corrective changes

1. **LFS pointer parser fix (`tests/run_schema_conformance.py`):** added
   `_parse_lfs_pointer(blob)` that validates the exact LFS version line,
   splits `oid sha256:<64 lowercase hex>` and `size <non-negative integer>` on
   the actual space separator, and returns `None` for non-pointers. The
   classification now verifies each LFS-smudged checkout file's SHA-256 and
   byte length against the pointer `oid`/`size`; non-LFS CRLF-only differences
   remain separately classified; anything else remains `unexplained`/fail.
2. **Parser self-check:** `_run_historical_tree_digest` constructs a synthetic
   LFS pointer from known bytes and requires the parser to recover the exact
   SHA-256/size before the historical-tree status can be `PASS`.
3. **Versioned paths/metadata:** `validate_design.py` and
   `tests/run_schema_conformance.py` now identify as
   `NEXUS-170-DESIGN-B-R2R2-R1` and require output inside the R2R2-R1 `runs/`
   directory. `SOURCE_MANIFEST.json`, `CURRENT_LEARNER_BASELINE.json`,
   `NATIVE_OPERATION_MAPPING.json`, `SNAPSHOT_MANIFEST_REQUIREMENTS.json` and
   `CONTRACT_RECONCILIATION_MATRIX.json` carry R2R2-R1 version metadata.
   `R2R2_TO_R2R2R1_CHANGELOG.md` is a required deliverable.
4. **Schema namespace:** current schemas use the R2R2-R1 `$id` namespace
   (`https://tril-nexus.local/schemas/170-design-b-r2r2-r1/...`) with titles
   updated; structural constraints, protocol/version/profile constants and
   fixture data are unchanged from R2R2.
5. **Documentation:** package headings, validation commands, source-provenance
   notes and the joint review brief now describe R2R2-R1 as the corrective
   release and explicitly preserve the R2R2 validation failure as history.
   `CONTRACT_RECONCILIATION_MATRIX.json` row C23 and the decision register
   row for historical tree digest now state the casefold ordering rule and the
   verifier correction.

## Unchanged from R2R2

- All four clarification contents and compatibility/joint-approval decisions:
  historical checkout-vs-Git identity specification and T01–T11 vectors;
  resource-budget contract, R01–R13 fixtures and schema optional accounting/
  `UNAVAILABLE` extension; canonical numeric-domain closure V29–V42 and
  preserved historical V01–V28/V17; persistent cognitive-content `tril-state-v1`
  and D01–D12 continuity cases.
- Exact R2R1 learner baseline/integration boundaries; native baseline
  `5334647cba1ce42146328754347ecf628b49901b`; learner epistemic autonomy
  byte-identical to R1R1.
- Wire contract foundation: protocol `tril-nexus-educational-contract`,
  version `0.4-proposed-joint-m1`, schema version
  `tril-educational-interface/0.4-proposed-joint-m1`, profile
  `m1-candidate-r2`.
- Legacy copies under `legacy/r1r1/`, `legacy/r2/` and `legacy/r2r1/`; all
  fixtures, vectors, historical documents, sealed/unseen evaluation statuses
  and unchanged native sources.
- `joint_approval=PENDING`; `native_adapter_authorization=NOT_GRANTED`;
  `native_adapter_implementation=NOT_STARTED`; native inference, training and
  independent cognitive evaluation `NOT_RUN`; historical mechanisms modified
  `NONE`; capability promotion `NONE`; Tier 4/5 `NOT_RUN`.

## R2R2-R1 validation status

The author did not execute the R2R2-R1 validator. Authored validation statuses
are therefore `NOT_RUN`; the owner should run the single-line command in
`README.md`/`REPORT.md`. Only after that real run may the status become
`M1_JOINT_CONTRACT_FREEZE_CANDIDATE_READY_FOR_APPROVAL` (if every required
check passes). Stop after R2R2-R1; no commit/push, no R2R3 and no native
implementation.
