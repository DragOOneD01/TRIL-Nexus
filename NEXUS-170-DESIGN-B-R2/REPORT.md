# NEXUS-170-DESIGN-B-R2 — Final Design Report (M1 Joint Contract Finalization Candidate)

## Status (reported separately)

- Design completeness: `COMPLETE` (after owner-run validation; as authored `VALIDATION_PENDING`)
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
No validation has been executed by the author; this report claims no PASS.
Tier 4 native integration and Tier 5 independent cognitive evaluation are
`NOT_RUN`.

## Source integrity and provenance

- TRIL-Nexus baseline `5334647cba1ce42146328754347ecf628b49901b` (local HEAD,
  clean worktree; no historical file modified).
- R1R1 parent package (96 non-runs files) pinned in `SOURCE_MANIFEST.json` by
  tree SHA-256 `1daf5235...` and key file hashes; all 26 positive + 37 negative
  R1R1 fixtures + 12 schema files copied byte-identically under
  `legacy/r1r1/` (tree digests recorded).
- Evaluator Phase15/16 public review/protocol files pinned at commit
  `61600d13970f1a258b73cf48118cec0fc0baf053` (base Phase14C `0c8636b...`); 28
  inspected files recorded with SHA-256/bytes; read-only raw fetch, no
  repository modification, no sealed exams accessed.
- Informational audit reference NEXUS-171-AUDIT-R1 hashes recorded; audit does
  not introduce an implementation dependency or redirect M1.
- René Phase17 findings (105 passes, zero unexpected failures, original R1R1
  fixtures, 120 schema-reference checks, schema-valid wrong state hash/other
  learner identity, no native inference/training/sealed exams) are treated as
  externally reported unless reproducible artifacts inspected; not claimed as
  re-run here.

## Contract reconciliation outcome

Single proposed candidate: protocol `tril-nexus-educational-contract`, version
**`0.4-proposed-joint-m1`**, schema
**`tril-educational-interface/0.4-proposed-joint-m1`**, required
**`m1_profile="m1-candidate-r2"`**. `CONTRACT_RECONCILIATION_MATRIX.json` has
16 field/topic rows with learner-side definition, evaluator-side definition,
R2 resolution, semantic rationale, compatibility/native/validation implications
and explicit approval states; `JOINT_DECISION_REGISTER.md` covers all 14
required decision topics plus retained R1R1 questions. No proposed resolution is
described as jointly approved. Phase15 `0.3-joint-proposed`, `operation` rename,
`request_id→event_id` rename, recovery-policy enum and older profile acceptance
are explicitly superseded/rejected; no silent translation between incompatible
semantic contracts.

## Principal design decisions

- **Identity/replay:** separate required `request_id` (UUIDv4 transport) and
  `event_id` (`evt-*` educational event); full six-field tuple; optional
  `retry_of_request_id`; durable event ledger keyed by event_id+identity+
  `tril-event-v1` digest; identical retries idempotent without duplicate
  mutation; conflicting duplicates/cross-learner/cross-arm replays fail closed;
  protection survives save/cold reload; no exactly-once claim without durable
  transaction guarantees. Schema cannot verify equality/replay—lifecycle does.
- **Protocol/profile/capabilities:** required `m1_profile`; explicit
  `profile_not_supported` error; required `capability_declaration` on reset
  response declaring eight operation statuses + `raw_language_exam` and
  `autonomous_reconsideration` unsupported for current native chain/M1.
  Declared capability is not proof; unsupported native behavior distinct from
  malformed request/profile/protocol/cognitive failure.
- **State/lifecycle:** frozen components vs mutable persistent learner state vs
  transient cognition separated; separate frozen/mutable manifests and state
  digest; exact schema vs lifecycle distinction; lifecycle explicitly rejects
  schema-valid wrong state hash (L06) and other-learner identity (L05), permits
  transient cognition in examination (L09), rejects persistent mutation (L08),
  requires atomic/fail-closed save/cold reload, no partial restore, no bypass
  `verify_hashes`; synthetic reference checker L01–L11 is test-only, not native
  adapter.
- **Canonical serialization:** TRIL-CJ-1 restricted RFC 8785 profile with
  explicit UTF-8/key-order/array-order/Unicode/duplicate/numeric/safe-integer/
  non-finite/whitespace/path rules, SHA-256 domain separation (7 domains),
  raw artifact byte hashing vs canonical manifest hashing, exact included/
  excluded fields per digest, public vectors V01–V12 with expected digests;
  requires joint approval; native formats not rewritten.
- **Evidence/accounting:** item-level offered/processed/consumed/rejected (+
  explicit deferred if supported), set relations/uniqueness/counter
  reconciliation, retry/duplicate/cold-reload no double count, provenance
  categories, supplied annotation never grounded; resource units and startup
  vs steady-state separated.
- **Autonomy/feedback:** R1R1 `LEARNER_EPISTEMIC_AUTONOMY.md` byte-identical
  preserved; feedback evidence/challenge only; no requested_policy/
  retract/replace/accept-correction/recovery-policy/forced-abstention fields;
  evaluation categories defined; autonomous reconsideration unsupported,
  manual retraction not autonomous revision; M1 exposes unsupported behavior.
- **Examination/M1 scope:** education vs raw-language exam vs structured
  diagnostic separated; read-only persistent state with transient reasoning
  allowed; evaluator custody/independence; no sealed items generated/accessed;
  M1 scope limited to existing native reset/teach/observe/structured query/
  inspect/save/cold reload + partial evidence-only feedback; raw-English query
  unsupported; adapter only routes/enforces integrity/exposes native results;
  no new cognitive capability/parser/transformer/LLM.

## Deliverables and validation

Deliverables listed in README and present: contract specs, decision register/
reconciliation matrix, canonicalization spec/vectors, lifecycle/identity/
evidence/exam contracts, autonomy, native mapping JSON/MD, M1 scope/plan,
changelog, René brief, source manifest, R2 executable schemas, legacy R1R1
originals, R2 synthetic fixtures, lifecycle cases, canonical/migration/runner
tests, `validate_design.py`.

Validation runner performs:
- Tier 1 schema integrity R2 (parse/meta/reference resolution/10 executable
  entry points/invalid probes) + legacy R1R1 schemas.
- Tier 2 R2 own fixtures (4 valid + 8 negative), legacy R1R1 original 26+37
  against frozen schemas, migrated 63 counterparts against R2 (materialized
  into run output), lifecycle synthetic reference L01–L11, TRIL-CJ-1 vectors
  V01–V12.
- Tier 3 source manifest hashes/tree digests, native mapping source/line
  references, decision register/matrix completeness, status/capability/docs
  consistency, autonomy byte-identity.
- Tier 4 native integration `NOT_RUN`; Tier 5 independent cognitive evaluation
  `NOT_RUN`.
Validation is design/synthetic only; not native adapter or cognitive
validation; unpromoted.

## Validation command (single line)

```powershell
& 'D:\Installed Programs\Python314t\python.exe' -u -B .\NEXUS-170-DESIGN-B-R2\validate_design.py --out .\NEXUS-170-DESIGN-B-R2\runs\design-validation-v1
```

Use `runs\design-validation-v2` if the folder exists. `.venv-neural` lacks
`jsonschema`; the verified system Python 3.14 environment has jsonschema 4.26.0.
Stop after delivering this candidate; await owner review and explicit joint
approval before native M1 implementation. No automatic commit/push;
`capability_promotion=NONE`.
