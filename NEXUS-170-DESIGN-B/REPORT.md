# NEXUS-170-DESIGN-B — Joint Educational Contract Reconciliation Report

**Status:** `JOINT_CONTRACT_CANDIDATE_READY_FOR_REVIEW`  
**Execution scope:** `DESIGN_ONLY`  
**Joint approval:** `PENDING`  
**Native conformance:** `NOT_RUN`  
**Cognitive evaluation:** `NOT_RUN`  
**Promotion:** `NONE`

## 1. Sources and integrity

- **Learner-side specification:** complete local `NEXUS-170-DESIGN-A/`
  directory (16 files: report, operation mapping JSON/MD, schemas, state/
  examination/evidence contracts, gaps, remediation note, validator) hashed in
  `SOURCE_MANIFEST.json`; no file modified.
- **Evaluator-side specification:** `phase14c/` in
  `https://github.com/tire0011/tril-nexus-evaluation` at pinned commit
  `0c8636b0fd1715235963206beb5262ac98781ff6`; all **45** `phase14c/` files
  inspected and SHA-256 hashed in `SOURCE_MANIFEST.json` (including review,
  README, common/8 op schemas, 8 valid + 15 negative fixtures, mock transport,
  conformance runner, results/evidence, phase14b-reference docs/manifest).
  Required sources were accessible; no source reconstructed from assumptions.
- **Authoritative audits:** `NEXUS-170-AUDIT/runs/audit-v1/` and
  `NEXUS-170-AUDIT-R1R2/runs/audit-r1r2-v1/` summaries + interface inventories
  hashed; both `AUDIT_COMPLETE`, provenance `VERIFIED`, promotion `NONE`.
  R1R2 explicitly records the historical `NEXUS-156A/synthesis156a.py` parse
  defect; no functional dependency on it.
- **Frozen baselines:** R169-A (`R169A_HARD_EXAM_COMPLETED`, `PARTIAL`) and
  R169-B (`R169B_REAL_LANGUAGE_COMPARISON_COMPLETE`, `FAIL` for current native
  chain raw-language scope, protocol gates true/VERIFIED) hashes recorded; not
  re-executed or modified.
- **Historical defect:** `NEXUS-156A/synthesis156a.py` remains untouched
  read-only (`SyntaxError unmatched ')'` line 356); any future implementation
  needing synthesis must create a fresh corrected file under its own version.

## 2. Field reconciliation result

- **Number of fields reconciled:** `60` (F001–F060) in
  `field_reconciliation_matrix.json` and `FIELD_RECONCILIATION_MATRIX.md`.
- **Classification counts:**
  - `MATCH`: 4
  - `COMPATIBLE_EXTENSION`: 22
  - `SEMANTIC_CONFLICT`: 18
  - `MISSING_LEARNER_CAPABILITY`: 5
  - `MISSING_PROTOCOL_FIELD`: 10
  - `UNRESOLVED`: 1

### Agreements

Both drafts share the eight operations, integer seed, fail-closed unknown-field
rejection (`additionalProperties:false`), supplied semantic annotation vs
observable distinction, read-only query state-hash invariant, diagnostic-only
inspect allow-list direction, snapshot identity, and separation of protocol
from cognitive outcomes. HRL/Frontier/evidence authority, no parser/semantic
veto, no external LLM/agent/solver, and immutable frozen artifacts are
non-negotiable agreed principles.

### Incompatibilities / missing protocol fields

- Protocol/version/schema naming and `protocol` presence differ.
- `request_id`/`event_id`, `op`/`operation`, session/arm vs
  experiment/learner/run identities differ.
- Budget field sets and wall time units differ (`wall_ms` vs `wall_seconds`).
- Baseline identity differs: single `baseline_ref`/`expected_core_hash` vs
  multi-component `architecture_baseline.core_hashes`.
- Text-only `observe` in evaluator draft cannot feed native R12 observation
  acquisition, which requires public `tokens` + `before`/`after` world states.
- Feedback is evidence-targeted (`target_evidence_id`) in evaluator draft vs
  commitment-linked in learner draft; no unified native commitment/recovery.
- Query raw `text` vs structured native tokens/nodes/claims; raw English is
  currently unsupported by the validated native chain.
- Save request is empty in evaluator draft vs learner components/manifest;
  inspect include allow-list vs learner scopes.
- Evaluator status taxonomy (`transport_status`/`learner_outcome`) does not
  expose the richer joint protocol/cognitive outcome semantics required by the
  task (insufficient evidence, contradictory evidence, resource exhaustion,
  execution failure, protocol violation).
- Some evaluator constraints are prose-only (e.g. `response_text` required iff
  accepted); evidence count consistency, referential integrity, state-hash
  equality, replay, snapshot identity, session/arm isolation, and free-text
  semantic leakage require lifecycle/evaluator checks; JSON Schema is not
  semantic-isolation proof.

## 3. Proposed resolutions

`JOINT_CONTRACT_PROPOSAL.md` and
`schemas/joint_contract.v0_2.proposal.schema.json` propose joint candidate
`0.2-proposed-joint` retaining evaluator compatibility fields and adding
canonical learner fields with explicit lifecycle mappings:

- canonical `op`, `request_id` UUID, full identity tuple, budget union with
  seconds canonical, architecture baseline + evaluator reset compatibility;
- teach items enriched with stage/track/target; paired annotation remains
  supplied supervision only;
- observe distinguishes `world_state` vs `surface_text` (text-only unsupported
  for native R12);
- feedback retains target_evidence_id plus commitment-link fields and explicit
  feedback-type/kind mapping/revision record;
- query retains evaluation mode/raw text/context_refs plus query_kind and
  structured native fields; raw English remains unsupported/abstain;
- response retains both protocol/transport and learner/cognitive statuses,
  state hash before/after + algorithm, item-level evidence accounting,
  resource consumption and examination_mode;
- save/reload/inspect retain evaluator identity/allow-list and add learner
  manifest/components/scopes/state hashes with lifecycle validation;
- explicit semantics for answer/abstention/insufficient evidence/contradictory
  evidence/unsupported/resource exhaustion/execution failure/protocol violation.

## 4. Remaining open decisions

`JOINT_REVIEW_QUESTIONS.md` lists unresolved disagreements and approval
decisions: joint version string, canonical aliases vs single names, canonical
state-hash serialization/field set, feedback contradiction/reconsideration
policy, feedback_type/kind mapping, raw-English tokenization/annotation
interface, inspect allow-list/redaction, isolation/merge contract, read-only
enforcement, and schema-vs-procedural leakage controls.

## 5. Native capability gaps

`NATIVE_IMPLEMENTATION_GAPS.md` maps G01–G17: unified adapter/envelope absent;
reset/baseline/state hash/manifest absent; unified teach/observe/feedback/
query/inspect and evidence accounting absent; raw-English interface absent
(R169-B unsupported); R12 conflict retains old commitment and lacks
commitment-linked recovery; multi-learner/session isolation, atomic reload/
identity, read-only exam enforcement, inspect allow-list, arm scheduler and
prerequisite-legal shuffle absent; HRL/Frontier frozen and reusable but not
wired into an educational loop; historical NEXUS-156A defect excluded. No new
cognitive mechanisms implemented.

## 6. Experimental fairness and minimal native plan

`EXPERIMENTAL_FAIRNESS_CONTRACT.md` preserves Arms A/B/C/D, separate axes,
paired seeds/matched budgets, offered vs consumed evidence accounting, retention
and COGS 280 supervised form–meaning caveats (not grounded interaction, not
complete L→W→P→C→S, not native learning proof, not prerequisite-verified
shuffle). `MINIMAL_NATIVE_CONFORMANCE_PLAN.md` designs 15 lifecycle steps + 9
negative controls with existing callables/adapter responsibilities/acceptance/
blockers; it is not executed and does not claim a success path.

## 7. Validation and no-execution confirmation

- **Prepared validator:** `validate_design.py` (read-only design validation:
  files, JSON parsing, field-matrix classification counts/status fields,
  source manifest local hashes, required schema proposal markers, audit status,
  no functional defective-156A dependency). It must be run by owner into a
  fresh `NEXUS-170-DESIGN-B/runs/design-validation-v1` folder; it does not
  execute learner code or claim native conformance.
- **Validation status in this report:** source inspections and SHA-256
  manifest authoring completed; package validator execution is pending owner
  run; JSON Schema meta-validation/lifecycle/synthetic fixture validation
  requires the validator run. No learner execution performed.
- **Zero training and inference calls:** confirmed for this design task
  (`training_updates=0`, `inference_calls=0`, no native learner run, no
  independent exam run, no new mechanisms).
- **Frozen mechanisms unchanged:** confirmed; no edits to prior versions,
  audit artifacts, R169-A/B, checkpoints, schemas or historical NEXUS-156A.
- **Stop condition:** no implementation/adapter/training/inference/commit/push
  until joint contract review and explicit owner approval. Native conformance
  remains `NOT_RUN`; cognitive evaluation remains `NOT_RUN`; promotion `NONE`.
