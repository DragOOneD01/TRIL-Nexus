# René Joint Review Brief — NEXUS-170-DESIGN-B-R2R2-R1 Joint Contract Freeze Clarifications (Corrective Release)

**Status:** DESIGN ONLY; `joint_approval=PENDING`;
`native_adapter_authorization=NOT_GRANTED`;
`native_adapter_implementation=NOT_STARTED`; `native_inference=NOT_RUN`;
`training=NOT_RUN`; `independent_cognitive_evaluation=NOT_RUN`;
`historical_mechanisms_modified=NONE`; `capability_promotion=NONE`.
Base published R2R1 revision: `30bd65984748d0dbd0ba7994a14a82b016361689`;
native source baseline unchanged `5334647cba1ce42146328754347ecf628b49901b`.
Your R2 review at `9b74b619…` (14 ACCEPT, 2 CLARIFY, zero blocking fixes,
88/88 non-cognitive checks, Tiers 1–2 public pass, Tier 3 externally reported
Windows checkout byte mismatch, independent canonicalization V01–V06/V07–V10
reproduced, Tiers 4–5 NOT_RUN) is treated as **externally reported**, not
locally reproduced; your Tier 3 is not claimed complete. **Your acceptance of
R2 is not approval of R2R1/R2R2/R2R2-R1 changes.** R2R2-R1 is the corrective
release of R2R2: the owner-run R2R2 validation returned PARTIAL only because
the local reference verifier's LFS pointer parser mis-read actual Git LFS
pointers (`oid sha256:...` / `size ...` use a space separator); R2R2 and its
run record are preserved untouched and R2R2-R1 fixes that parser.

## 1. Historical tree digest clarification (COMPLETE/response)

`HISTORICAL_TREE_DIGEST_SPEC.md` freezes `tril-tree-digest-checkout-v1`:
included regular files excluding any `runs/` directory; relative UTF-8 POSIX
paths without path normalization/case-folding; sorted by Unicode casefold of
the relative path with exact UTF-8 bytes as tie-break (required to reproduce
the historical WindowsPath-sorted digest; plain byte order would be a new
identity); per-file SHA-256 lowercase hex of exact checkout bytes (no CRLF
normalization); record
`path || LF || 64hex || LF`; final SHA-256 of concatenated records; duplicate/
traversal/backslash/control/symlink rejection. It reproduces the historical
R1R1 digest `1daf5235afb2c76f02890db4a0afd66dfbfbdedeee834758197dde7363193e01`
exactly (96 files, 3 tracked run files excluded). Separate versioned identities
are preserved and not conflated: Git blob content bytes (LFS pointer bytes for
LFS-managed files) aggregate `8f214cd7…`; Git SHA-1 object-id aggregate
`6e490737…`; SHA-256 of Git blob content vs SHA-256 of checkout bytes vs
historical aggregate. R1R1 local difference classification: 76 JSON LFS
smudge differences, 0 CRLF files, 0 unexplained; René external CRLF report is
kept separate/not locally reproduced. R2R1 published revision/Git tree
identities and checkout/Git provenance recorded. Vectors T01–T11 cover base,
permutation, LF vs CRLF, changed content, exclusion, duplicate/traversal/
symlink rejects. No historical file/config modified. Local validation status
authored `NOT_RUN`.

## 2. Resource-budget clarification (COMPLETE/response)

`RESOURCE_BUDGET_CONTRACT.md` is authoritative for every existing budget field
(unit, type/range, measurement, enforcement, scope, accumulation, reset,
exhaustion, direct/learner-reported): `max_teach_items`, `max_observe_items`,
`max_feedback_items`, `max_query_chars` (Unicode code points of canonical query
payload), `max_wall_seconds`, `max_steps`, `max_hrl_calls`,
`max_candidate_evaluations`, `max_evidence_items`, optional `max_wall_ms` exact
alias. Distinguishes per-request transport limits, per-educational-event
cognitive budgets, cumulative session and arm budgets, startup/cold-reload
costs, steady-state costs and transport/administrative costs. Idempotent retry
records real transport/admin cost but never duplicates exposure or cognitive
execution; rejected duplicate has no exposure/consumption; unavailable native
measurement is reported `UNAVAILABLE` (schema additive values) not zero;
exhaustion is distinct from wrong answer/unsupported/insufficient/contradictory/
protocol/execution failure; no unimplemented transactional guarantee claimed.
Optional schema `accounting` scopes + R01–R13 synthetic cases; no speculative
native metrics. Requires joint approval for additive optional accounting/UNAVAILABLE
representation.

## 3. Canonical numeric-domain consistency resolution

R2R1 defect reproduced: `1e20` accepted -> canonical `100000000000000000000`
-> reparse rejected `unsafe_integer`, breaking closure. `CANONICAL_NUMERIC_CLOSURE_REPORT.md`
resolves with a narrower consistent restricted domain: values whose canonical
ECMAScript/JCS text is a bare decimal integer outside safe interval
(`|n|<=9007199254740991`) are rejected `unsafe_integer`; `1e21`→`1e+21`,
`0.000001`, `0.0000001`→`1e-7`, `-0.0`→`0`, safe bounds and equivalent
accepted spellings retain closure `canonicalize(parse(canonicalize(x))) ==
canonicalize(x)`. V01–V28 preserved historical; V29–V42 closure vectors
added; V17→V29 versioned counterpart; independent Node/RFC evidence recorded;
explicit differences from unrestricted RFC 8785 documented. **Compatibility
impact:** `1e20` (and equivalent bare-large-integer canonical values such as
`9007199254740992.0`) were previously accepted and are now rejected; no
expansion/safe-integer weakening; schema/protocol identifiers unchanged;
requires joint approval.

## 4. Cognitive identity across authorized session changes resolution

`COGNITIVE_IDENTITY_CONTINUITY_REPORT.md` corrects R2R1 spec: `tril-state-v1`
is persistent cognitive-**content** identity only (state schema version +
acquired knowledge/commitments/evidence associations/persistent journals);
excludes ownership tuple (`experiment_id, learner_id, run_id, arm_id, seed`),
`session_id`, snapshot/continuation ids, admin/evaluator/transient state.
Ownership scope, transport session, snapshot/lifecycle transaction and
continuation are independently verified bindings. Unchanged content retains
same content digest across authorized cold reload (D01); learning changes it
(D02); admin-only does not (D03/D08); cross-learner/arm/run/experiment/seed
restoration with identical content is rejected (D04/D05/D09–D11); unauthorized
session change/invalid continuation rejected (D06/D12); replay after cold
reload idempotent (D07). All R2R1 identity/lifecycle/state tests preserved.
Requires joint approval for content-only state digest semantics.

## 5. Wire compatibility implications

Contract foundation preserved: `tril-nexus-educational-contract` /
`0.4-proposed-joint-m1` / `m1-candidate-r2` / schema
`tril-educational-interface/0.4-proposed-joint-m1`; schema `$id` namespace
updated to R2R2-R1. R2R2 compatibility-affecting clarifications: numeric narrowing
V17→V29; content-only `tril-state-v1` semantic clarification; optional
resource-accounting schema extension/`UNAVAILABLE` values; historical
checkout-vs-Git identity distinction. None is silently expanded or jointly
approved.

## 6. Local validation results and remaining limitations

R2R2 owner-run validation actually executed and returned PARTIAL: historical
digest reproduction PASS, resource-budget clarification COMPLETE/resource
accounting PASS, canonical numeric closure PASS, cognitive identity continuity
PASS, historical regression PASS, lifecycle/Tier 1/3 PASS, but Git source
provenance/checkout-byte/R2R1 published-revision verification FAIL and schema
validation FAIL because of the local LFS pointer parser; all schema fixtures
passed. R2R2-R1 authored validation has **not** been executed by the author;
expected statuses after owner run: historical digest reproduction/Git
provenance/checkout verification PASS if local Git provenance matches pinned
sources; resource accounting reference
PASS; canonical closure PASS; cognitive identity continuity PASS; schema and
historical regression PASS; Tier 4/5 NOT_RUN. Local Git provenance is verified
by design validator against pinned source commit and blob/object identities;
René external CRLF report remains not locally reproduced; no third-party JCS
library installed locally (Node/V8 + RFC samples cross-check recorded).
Historical `1e20` acceptance is intentionally narrowed; if the joint review
prefers an alternative binary64/application-level rule it requires a separate
profile/vectors review.

## 7. Unchanged native baseline and M1 scope

Exact NEXUS-168/169 learner baseline and integration boundaries from R2R1 are
unchanged: no single unified native learner entry point; L/W/P/C/S/R11 Tier4
components, standalone R12/R12R1, HRL selector only in R12/R169A discovery;
raw-English comprehension unsupported; autonomous reconsideration unsupported;
learner epistemic autonomy byte-identical to R1R1. Minimal M1 scope remains
reset, teach, observe, structured query, inspect, save, reload; feedback
partial/evidence-only contract operation; no external LLM/parser/semantic
repair/adapter-generated hypotheses/conclusions/tutor-directed recovery.

## 8. Confirmation and joint decisions

**Native implementation has not started; native adapter authorization is
`NOT_GRANTED`.** No adapter, native inference, training, cognitive experiment,
new cognitive mechanism, checkpoint/journal/history modification, sealed exam
access or capability promotion occurred. Pending joint approval: findings 1–4
clarifications/compatibility implications (especially V17→V29 numeric
narrowing, content-only `tril-state-v1`, optional resource accounting/UNAVAILABLE,
and historical identity distinction) plus existing R2R1 decisions. Local
validation command is in `README.md`/`REPORT.md`; stop after R2R2-R1, await
owner review, René confirmation and explicit native implementation authorization.
