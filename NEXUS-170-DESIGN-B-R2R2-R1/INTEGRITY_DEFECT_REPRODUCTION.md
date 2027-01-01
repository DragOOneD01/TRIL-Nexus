# NEXUS-170-DESIGN-B-R2R1 — Integrity Defect Reproduction

**Status (authored; validation not executed by author):** DESIGN ONLY;
defect-reproduction probes implemented for owner-run validation;
`integrity_defect_reproduction` is expected `COMPLETE` only after the owner-run
validator confirms all probes; authored status = `NOT_RUN`. No native learner
was imported or executed. R2 and R2R1 are read-only test modules for these
synthetic design probes.

The validator (`tests/run_schema_conformance.py` →
`_run_defect_reproduction`) loads the **original R2** canonical module and
original R2 `_lifecycle_check` function read-only and compares them with the
corrected R2R1 reference checker on the same synthetic probes. It writes
`runs/<run>/schema-conformance/defect-reproduction.json`.

## Defect 1 — Canonical serialization (`0.000001`)

- **Reported defect:** R2 reference canonicalizer serialized admitted finite
  value `0.000001` as `1e-6`, conflicting with ECMAScript/JCS decimal
  representation; equivalent accepted inputs could produce different hashes.
- **Synthetic probe:** input JSON text `{"n":0.000001}` through
  `parse_json_strict` + `canonicalize`.
- **Original R2 result (reproduced by probe):** canonical output
  `{"n":1e-6}` — failure reproduced.
- **Corrected R2R1 result:** canonical output `{"n":0.000001}`; raw digest and
  domain digests match vector **V13** (`expected_raw_sha256
  28343867...`, `tril-state-v1 bdfe1191...`); equivalent spellings V14
  (`1e-6`), V15/V16 (`0.0000001`/`1e-7`), V17 (`1e20` decimal), V18 (`1e21`
  exponent `1e+21`), V19/V20 (`-0.0`/`-0`→`0`), V21 safe boundaries, V22 unsafe
  literal rejection, V23 UTF-16 key order, V24 lone-surrogate key rejection,
  V25/V26 equivalent spellings, V27 RFC 8785 Appendix B numeric samples and
  V28 separate digest scopes all pass in the R2R1 vector suite.
- **Independent reference:** accepted V13–V27 outputs/digests independently
  cross-checked with Node.js v26.15.0/V8 ECMAScript `JSON.stringify` and
  published RFC 8785 Appendix B numeric samples; V28 digests computed
  independently over literal canonical bytes. Limitation recorded: no separate
  third-party JCS library installed.
- **Supplementary defect discovered/fixed:** lone surrogate in an object key
  (V24). Original R2 canonicalizer reached `_sort_key(...).encode('utf-16-be')`
  and raised `UnicodeEncodeError` rather than a canonical rejection; R2R1
  strict parser validates Unicode in keys/values and rejects with
  `CanonicalError('lone_surrogate')`. This is recorded alongside the reported
  numeric defect.

## Defect 2 — Identity and replay integrity (incomplete identity scope)

- **Reported defect:** R2 synthetic replay checker compared only `learner_id`
  and `arm_id` in `event_replay`, ignoring experiment/run/session/seed and
  replay-evidence conflicts.
- **Synthetic probe:** first/second records with the same `event_id`,
  `learner_id`, `arm_id`, `event_digest`, `evidence_digest`, `request_id`,
  learner and arm but **different `experiment_id` (`exp-one` vs
  `exp-other`)**. Original R2 `_lifecycle_check` returns
  `(True, 'idempotent_replay_no_duplicate_mutation')` — defect reproduced: a
  cross-experiment replay was accepted as idempotent because experiment identity
  was not checked.
- **Corrected R2R1 result:** strict reference checker returns
  `(False, 'cross_experiment_replay')`; identical R2R1 fixture case **I06**
  passes; complete identity scope cases I01–I16 cover:
  identical retry; new request ID for same event; conflicting duplicate payload;
  wrong learner; wrong arm; wrong experiment; wrong run; unauthorized session
  change; authorized cold-reload continuation; replay after cold reload;
  duplicate event identity with different evidence; invalid continuation
  identity; request/event conflict; new event same scope; invalid retry
  correlation; wrong seed. Original L01–L11 remain preserved legacy regression
  evidence (limited old fields), not used to weaken the strict checker.
- **State/scope distinction:** S01–S06 cover persistent cognitive state vs
  administrative protocol state vs evaluator custody vs transient cognition.

## Defect 3 — Manifest completeness and snapshot integrity

- **Reported defect:** R2 synthetic manifest checker verified hashes of files
  listed in the supplied manifest but did not establish required inventory
  completeness; a manifest from which required artifacts were entirely absent
  could be accepted.
- **Synthetic probe:** manifest listing only `journal.json` with content
  `hello` and matching raw hash; all required frozen/persistent/admin artifacts
  absent (manifest missing required artifacts). Original R2 `_lifecycle_check`
  returns `(True, 'manifest_verified')` — defect reproduced.
- **Corrected R2R1 result:** expected inventory is derived independently from
  `SNAPSHOT_MANIFEST_REQUIREMENTS.json` + approved baseline + enabled
  components; synthetic **M08** (correctly hashed but incomplete manifest
  missing frozen core checkpoint) returns
  `lifecycle_accept=False, reason_code='missing_required_artifact'`,
  `restoration_gate='BLOCKED'`. M01–M19 cover complete valid manifest, missing
  required persistent/frozen artifact, missing optional accepted, unexpected
  artifact, duplicate normalized identity, incorrect artifact hash, incorrect
  manifest hash, wrong learner identity, wrong frozen-component identity, path
  traversal, symlink, evaluator-owned artifact forbidden, wrong persistent
  state hash/admin ledger digest/mutable/frozen sub-manifest/component hash,
  and partial snapshot restoration attempt blocked before any simulated
  restoration step (`simulated_restoration_performed=False`). This is synthetic
  reference checking only; native atomic restoration remains an implementation
  requirement, not a validated capability.

## Reproduction status

- Probes implemented in `tests/run_schema_conformance.py`; expected results
  are listed above. **Integrity defect reproduction: `NOT_RUN` as authored;
  expected `COMPLETE` after owner validation if all probes reproduce the R2
  failures and demonstrate corrected R2R1 handling.** If a probe cannot be
  loaded/reproduced on the owner environment, the validator reports `PARTIAL`
  or `BLOCKED` and documents the discrepancy rather than manufacturing a
  failure. No validation suite was executed by the author.
