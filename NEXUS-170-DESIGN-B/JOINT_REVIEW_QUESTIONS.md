# NEXUS-170-DESIGN-B — Joint Review Questions

**Status: DESIGN ONLY · joint_approval=PENDING · native_conformance=NOT_RUN ·
cognitive_evaluation=NOT_RUN · promotion=NONE.**
Questions distinguish agreed principles, proposed resolutions, unresolved
disagreements, missing native capabilities and approval decisions.

## A. Agreed principles (both drafts / task invariants)

1. HRL/Frontier remains TRIL's cognitive backbone; existing validated
   competencies are reused; interface is communication/lifecycle boundary, not
   cognitive architecture.
2. Learner owns hypothesis generation, interpretation, reasoning, verification,
   reconsideration and knowledge acquisition; tutor supplies public educational
   evidence/demonstrations/observations/legitimate feedback; evaluator owns
   exam construction/scoring/independent interpretation.
3. No external LLM/parser/agent/hidden solver/evaluator performs cognition on
   TRIL's behalf; no parser/semantic veto over HRL/independent evidence.
4. Supplied semantic annotations are supervision only, never grounded or
   independently acquired knowledge; supervised form–meaning and situated
   grounding are separate tracks.
5. Examination: only raw questions, legitimately available context, prior
   learner knowledge, native mechanisms; gold/LF/roles/evaluator metadata/
   hidden assistance prohibited; standard exam read-only for persistent state;
   diagnostic inspect outside learner decisions.
6. Frozen mechanisms/checkpoints/R169-A/B historical artifacts remain
   untouched; unsupported capabilities stay explicitly unsupported; no claim of
   conformance/cognition before execution.
7. Protocol status/outcome, offered/consumed/rejected evidence, safety/isolation
   and cognitive evaluation must be reported separately.
8. Independent evaluator retains custody of examination items/answer keys.

## B. Proposed technical resolutions (for joint approval)

1. Canonical joint protocol candidate: `protocol='tril-nexus-educational-contract'`,
   `version='0.2-proposed-joint'`, `schema_version=
   'tril-educational-interface/0.2-proposed-joint'`; old draft values rejected
   after approval.
2. Canonical wire aliases: `op` (optionally `operation` equal), `request_id`
   uuid4 (optionally `event_id` equal), full identity tuple
   `session_id/arm_id/experiment_id/learner_id/run_id`, echoed and hashed.
3. Budget union with seconds canonical, wall_ms alias validated; resource
   consumption required in every response.
4. Architecture baseline object (`identifier`, `core_hash`, `core_hashes`,
   refs) plus reset compatibility `baseline_ref/expected_core_hash`; lifecycle
   equality checks against actual frozen manifests.
5. Joint teach uses `items` (evaluator fields + required joint
   `curriculum_track/stage/observed_form/target/evidence_refs`); annotations
   remain supplied supervision; `examples` optional alias.
6. Joint observe supports `world_state` (tokens+before+after) for native R12;
   `surface_text` is explicitly unsupported/abstain for native current chain;
   no hidden text-to-state conversion.
7. Feedback retains evaluator `target_evidence_id/feedback_type/note` and adds
   commitment link (`target_commitment_id/previous_event_id/commitment_ref/
   public_evidence_refs/requested_policy`); explicit feedback_type↔kind mapping
   and revision record.
8. Query retains evaluator `mode='evaluation'/text/context_refs` and adds
   `query_kind` + optional explicit controlled tokens/structure/claim fields;
   raw-English remains unsupported/abstain unless future approved front-end.
9. Joint response includes evaluator compatibility fields and canonical
   `protocol_status`/`cognitive_outcome`, state_hashes before/after + algorithm,
   evidence accounting items/reasons, resource consumption, examination_mode.
10. Explicit status semantics for answer/abstain/unsupported/insufficient
    evidence/contradictory evidence/resource exhaustion/execution failure/
    protocol violation, with learner_outcome projection.
11. Joint lifecycle checks (not JSON Schema proofs): conditional answer/
    evidence_need; offered/processed/consumed/rejected list/count consistency;
    referential integrity; session/arm isolation; replay; snapshot identity;
    state-hash equality; free-text leakage procedural control.
12. Save/reload retain evaluator snapshot identity with optional learner
    manifest/components/cold_process; mismatch fail closed; atomic multi-journal
    snapshot/state hash requires future implementation.
13. Inspect retains evaluator allow-list; learner scopes map to allow-list;
    diagnostic-only non-mutating and outside learner decisions.
14. Equivalence/status/state-hash algorithms and budget units require final
    frozen definitions before implementation.

## C. Unresolved disagreements / choices still open

1. Exact canonical state-hash serialization/fields and whether per-component
   journal hashes + manifest define the global state hash; evaluator mock
   `core_hash_for(baseline_ref,seed)` is test-only, not a joint baseline
   identity formula.
2. Whether version should be `0.2-proposed-joint` or another joint identifier,
   and migration/compatibility rules for old fixtures.
3. Whether joint wire should retain both alias names (`op`/`operation`,
   `request_id`/`event_id`, `transport_status`/`protocol_status`,
   `learner_outcome`/`cognitive_outcome`) or choose one canonical name after
   review; current proposal retains both with lifecycle equality.
4. Exact semantics/policy for contradiction feedback: record conflict and
   preserve old commitment (current R12 behavior) vs retract/abstain/
   retract-then-reobserve; whether retraction is automatic or learner-decided.
5. Exact mapping of `feedback_type` ↔ `feedback_kind` and which combinations
   are legal (e.g., positive vs confirmation, negative vs contradiction).
6. How raw-English tokens/LF annotations map into native L/W/P/C/S lesson
   payloads without a parser; who supplies tokenization/structure representation;
   whether COGS pilot can be used at all without an approved front-end.
7. Inspect field allow-list union/redaction semantics and whether `scope`
   duplicates/aliases evaluator `include`.
8. Whether `state_hash` core hash includes frozen mechanism hashes vs only
   mutable journals/baseline refs; distinction frozen mechanisms vs acquired
   state must be explicit.
9. Exact state isolation contract (namespace, merge/export/import, evidence
   scope) beyond separate runtime/journal/folder.
10. Whether `mode='practice'` appears in joint query schema or is excluded from
    sealed exam/only evaluator evaluation mode; how read-only is enforced.
11. Error/failure semantics and resource exhaustion attribution at
    transport/protocol/cognitive layers.
12. How examination free-text leakage tripwires/content review are performed
    by evaluator and logged; schema cannot prove semantic isolation.

## D. Missing native capabilities (not decisions by schema alone)

- Unified reset/baseline declaration and canonical state hashing/manifest.
- Unified teach/observe/feedback/query/save/reload/inspect adapter/envelopes.
- Raw-English parser/front-end (current chain has none; R169-B unsupported).
- Text-only observation → native world-state interpretation (R12 requires
  structured before/after/tokens).
- Commitment registry and commitment-linked feedback/reconsideration/recovery;
  current R12 conflict keeps old commitment (R169-A false accepts), 090R1/090R4
  references not wired.
- Multi-learner/session/arm isolation manager, atomic multi-journal save/reload,
  snapshot identity enforcement, replay ledger, read-only exam enforcement.
- Native item-level evidence accounting ledger with rejection reasons.
- Experimental arm scheduler/prerequisite-legal shuffled curriculum/exposure
  accounting/retention harness.
- Historical NEXUS-156A defective syntax is read-only historical source; any
  future implementation needing pattern must create a fresh corrected file,
  never import/alter old source.

## E. Decisions requiring maintainer + evaluator approval

1. Approve/reject joint protocol/version/schema candidate and aliases.
2. Approve canonical baseline/state-hash definitions and lifecycle checks.
3. Decide feedback contradiction/reconsideration policy and commitment linkage.
4. Decide raw-English/annotation interface scope and whether any new language
   front-end experiment is authorized (separate task).
5. Approve minimal native conformance experiment plan and adapter scope before
   any implementation.
6. Approve whether/when to implement missing native capabilities; no
   implementation/auto-commit/training/inference now.
7. Confirm no promotion; native conformance and cognitive evaluation remain
   NOT_RUN until executed and reviewed.
