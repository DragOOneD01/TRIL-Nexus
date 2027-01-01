# NEXUS-170-DESIGN-B-R2R1 — Design Report (M1 Contract Integrity and Current Learner Baseline)

## Required status reporting (separate fields; authored validation NOT_RUN)

- Integrity defect reproduction: `NOT_RUN` as authored; expected `COMPLETE`
  after owner-run validator reproduces R2 failures and confirms corrected R2R1
  handling.
- Canonicalization validation: `NOT_RUN` as authored; expected `PASS`.
- Identity and replay reference validation: `NOT_RUN` as authored; expected `PASS`.
- Manifest completeness reference validation: `NOT_RUN` as authored; expected `PASS`.
- Current learner baseline identification: `COMPLETE` as documented (exact
  baseline and boundaries explicitly documented; no unified native entry point
  claimed); pending owner validation of package consistency.
- Schema validation: `NOT_RUN` as authored; expected `PASS`.
- Historical regression validation: `NOT_RUN` as authored; expected `PASS`.
- Lifecycle design validation: `NOT_RUN` as authored; expected `PASS`.
- Joint approval: `PENDING`.
- Native adapter implementation: `NOT_STARTED`.
- Native inference: `NOT_RUN`.
- Training: `NOT_RUN`.
- Independent cognitive evaluation: `NOT_RUN`.
- Historical mechanisms modified: `NONE`.
- Capability promotion: `NONE`.
- Tier 4 native integration: `NOT_RUN`; Tier 5 independent cognitive
  evaluation: `NOT_RUN`.

Final candidate status only if all required design checks pass and baseline/
integration boundaries are explicitly documented:
`M1_CONTRACT_INTEGRITY_AND_LEARNER_BASELINE_READY_FOR_JOINT_REVIEW`.
No validation suite/validator was executed by the author; no PASS is claimed
by authoring. Unresolved technical blockers, if any appear in owner validation,
must be reported directly.

## Source integrity and preservation

- Native source baseline `5334647cba1ce42146328754347ecf628b49901b`; local HEAD
  `9b74b619d528dd175b4a8c35fbeb61341778d650` adds only NEXUS-170-DESIGN-B-R2 and
  NEXUS-171-AUDIT/R1 design/audit files (213 added entries; 24 non-R2 audit/
  design files); **no native cognitive source file changed**.
- R2 published package (123 non-runs files) tree digest
  `4accaea9...` and R1R1 parent (96 non-runs files) tree digest
  `1daf5235...` recorded in `SOURCE_MANIFEST.json`.
- Preserved byte-identical legacy copies: R1R1 12 schemas + 26 positive + 37
  negative fixtures under `legacy/r1r1/`; R2 12 schemas + 4 valid + 8 negative
  fixtures + 11 lifecycle cases under `legacy/r2/`.
- Evaluator Phase15/16 public review/protocol files pinned at commit
  `61600d13970f1a258b73cf48118cec0fc0baf053` (28 files hashed); read-only
  inspection, no sealed exams accessed, no evaluator repository modification.
- René Phase17 findings and preliminary R12 pilot treated as externally
  reported evidence; no sealed items/keys accessed/reconstructed.

## Exact current learner baseline (main clarification)

- **No single existing native learner entry point currently exposes all eight
  required educational operations.** L (NEXUS-167R5), W (R6), P (R7), C (R8),
  S (R9), R11 Tier-4 (NEXUS-167R11T4) are component runtimes/journals; R12/R12R1
  is a standalone `DiscoveryRuntime` with its own journal; frozen HRL/Frontier
  selector is invoked only in R12/R12R1/R169A discovery; NEXUS-169A examines
  R12R1 only (32/64, category failures); NEXUS-169B compares frozen rows only
  and reports current native chain raw-language unsupported/FAIL. Exact source
  paths/lines, callables, checkpoints, journals, dependencies, mechanisms,
  HRL involvement, integration boundaries, historical evidence and unsupported
  behaviors are in `CURRENT_LEARNER_BASELINE.json` / `.md` and
  `NATIVE_INTEGRATION_BOUNDARIES.md`.
- Minimal future adapter responsibilities are integration/routing/identity/
  lifecycle/accounting only; no new parser/transformer/LLM/cognitive module.

## Corrected integrity defects

1. **Canonical serialization:** R2 `0.000001`→`1e-6` defect corrected to
   ECMAScript/RFC 8785 rules (`0.000001` decimal, `1e-7` exponent, `1e20`
   decimal, `1e21`→`1e+21`, `-0.0`→`0`, safe-integer literal bound, equivalent
   spellings); lone-surrogate key/value rejection fixed; TRIL-CJ-1 documented
   as restricted profile; V01–V12 preserved, V13–V28 added with independent
   Node/V8 + RFC 8785 Appendix B cross-check and recorded limitation; separate
   digest scopes for persistent cognitive vs administrative/manifest/mutable/
   snapshot/continuation state.
2. **Identity/replay:** complete identity scope enforced in strict reference
   checker (experiment/learner/run/session/arm/seed + request/event/evidence/
   commitment/continuation); conflicting duplicate/evidence conflict/cross-
   scope/unauthorized session change rejected; authorized verified cold-reload
   continuation records; replay after cold reload idempotent without duplicate
   mutation; no exactly-once claim; I01–I16/S01–S06 added; L01–L11 preserved.
3. **Manifest completeness:** expected inventory independent of supplied
   manifest (`SNAPSHOT_MANIFEST_REQUIREMENTS.json` + approved baseline +
   enabled components); requires complete frozen/persistent/admin artifacts,
   optional/conditional rules, unique normalized identities, path/symlink/traversal
   rejection, exact raw byte hashes, manifest/sub-manifest digests, identity/
   frozen/admin/component/state checks, unexpected/evaluator rejection, and
   fail-closed no-partial-restore before restoration; M01–M19 added.
4. **Administrative vs cognitive state:** `tril-state-v1` persistent cognition
   only; `tril-admin-state-v1` event ledger/correlation/replay/transport/
   transaction/continuation; examination admin records allowed/accounted with
   persistent cognition unchanged; transient cognition allowed; evaluator
   custody/access separation; admin never educational evidence.

## Contract and validation tooling

- Wire version/profile retained: `0.4-proposed-joint-m1` /
  `tril-educational-interface/0.4-proposed-joint-m1` / `m1_profile=
  m1-candidate-r2`; schema `$id` namespace updated to R2R1. No wire
  incompatibility requiring version bump was introduced.
- Decision register/matrix updated with 14 required topics + R2R1 correction/
  baseline rows (24 register rows/22 matrix rows); all states explicit; not
  jointly approved; `joint_approval=PENDING`.
- Learner epistemic autonomy `LEARNER_EPISTEMIC_AUTONOMY.md` byte-identical to
  R1R1; feedback remains evidence/challenge only, autonomous reconsideration
  unsupported, manual retraction not autonomous revision; raw-English
  examination unsupported/abstain; no tutor-directed policy/forced recovery.
- Validator (single entry `validate_design.py` → `tests/run_schema_conformance.py`)
  performs Tier 1 schema integrity (R2R1 + preserved R1R1/R2), Tier 2 schema
  conformance + legacy originals 26/37 + migrated 63 + R2 originals 4/8 + R2R1
  extra 3/3 + legacy lifecycle 11 + canonical vectors V01–V28 + strict
  identity/state I01–I16/S01–S06 + manifest M01–M19 + defect reproduction
  probes, Tier 3 manifest/source/baseline/mapping/register/docs consistency.
  Tier 4 native integration and Tier 5 independent cognitive evaluation are
  `NOT_RUN`. Synthetic reference checkers are test-only; not native lifecycle
  enforcement or evidence of cognitive capability.

## Validation command (single line)

```powershell
& 'D:\Installed Programs\Python314t\python.exe' -u -B .\NEXUS-170-DESIGN-B-R2R1\validate_design.py --out .\NEXUS-170-DESIGN-B-R2R1\runs\design-validation-v1
```

Use `runs\design-validation-v2` if the folder exists. `.venv-neural` lacks
`jsonschema`; verified system Python 3.14 has jsonschema 4.26.0. Stop after
delivering R2R1; await owner review and explicit joint approval before native
M1 implementation. No automatic commit/push; `capability_promotion=NONE`.
