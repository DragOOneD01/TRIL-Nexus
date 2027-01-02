# NEXUS-173-A — Summary

**Audit:** NEXUS-173-A — M1-R2 Review & Native Epistemic Reconsideration Audit  
**Execution mode:** STATIC ANALYSIS ONLY. No Python script, test, model load, training, adapter run, sealed examination or commit/push was performed by this audit.  
**Deliverable location:** `D:\TRIL-Storage\Audits\NEXUS-173-A-DESIGN\` (outside the repository because the concurrent NEXUS-172A storage audit requires the repository to remain unchanged).

## Overall status

- **Static analysis status:** `PARTIAL` — available pinned sources and published evidence reviewed; Phase-24 artifacts are absent at the pinned evaluator commit; no runtime reproduction is claimed by task restriction.
- **Static source inspection:** `COMPLETE` for available pinned M1-R2 source, local frozen baseline source, contract/specs and pinned Phase 19–23 evaluator reports/results.
- **Independent runtime reproduction:** `NOT_RUN` (forbidden by task).
- **M1-R2 static contract compliance:** `PARTIAL` (findings below).
- **Native reconsideration gap:** documented; missing native conflict-triggered reconsideration policy/orchestration over existing detection/verification/retraction primitives.
- **Implementation / experiment:** `NOT_STARTED`; proposed future version `NEXUS-173-B` requires explicit owner authorization.
- **Training:** `NOT_RUN`.
- **Native inference:** `NOT_RUN`.
- **Sealed examination access:** `NONE`.
- **Historical/native mechanisms modified:** `NONE` by this audit.
- **Capability promotion:** `NONE`.

## Provenance

- Frozen native baseline: `5334647cba1ce42146328754347ecf628b49901b`.
- Educational contract: `NEXUS-170-DESIGN-B-R2R2-R1` @ `8b16ca157218c6e1a5d3c593f5cf97f295e971a1`.
- Pinned M1-R2 implementation: `tire0011/TRIL-Nexus` @ `8e660cd58ca5b12fdd60c3f2ed0d7d33b6f394a7`, `NEXUS-172-M1-R2` (`README.md`, `m1_adapter.py`, `m1_runtime.py`, `m1_wire.py`), inspected read-only from the pinned commit.
- Pinned evaluator evidence: `tire0011/tril-nexus-evaluation` @ `33e2bc4e0e74d30ef46374cb7ec6d77ccec2664b` (published Phases 19–23; no Phase-24 directory at that commit; publication notes mention a Phase-24 rerun but its artifacts are unavailable at the pinned commit).
- Local source inspected: frozen baseline components (`NEXUS-167R5/6/7/8/9/R11T4/R12`, `nexus009.py`, `nexus010.py`, `nexus012r6.py`, `nexus021r1.py`, `nexus039_frontier_core.py`, `nexus076r2.py`, `nexus075r3_core.py`, `NEXUS-078/native.py`, `NEXUS-090R4/runtime090r4.py`, `nexus_academy_learn.py`) and `NEXUS-171-AUDIT-R1` as starting map independently checked.

## Principal findings

### A. M1-R2 static review

1. **Native routing is real and source-supported:** frozen L/W/P/C/S/Tier4/R12 construction, native callable routing, frozen HRL initialization on R12 discovery, schema validation, raw-language unsupported, no external LLM/parser generation found.
2. **Numeric closure defect in `m1_wire.py`:** `_check_value` rejects any finite float with integer mathematical value above `2^53-1` (`v.is_integer() and abs(v) > SAFE_INT_MAX`). This wrongly rejects contract-admitted exponent-form values such as `1e21` (`1e+21`) and `1.7976931348623157e308`, whereas R2R2-R1 requires rejection only when canonical text is a bare decimal integer outside safe range (e.g., `1e20`, `9007199254740992.0`).
3. **Lifecycle/identity gaps:** no `tril-continuation-v1`/authorized session-change continuation; `op_reload` requires identical `session_id`, state namespace includes session, so D01/D07/D12 continuation semantics are unsupported. `tril-mutable-state-v1` is computed over `{"components": journals}` only, missing required ownership scope/state digest/admin digest/component-hash/capability-profile projection. Frozen artifact expected inventory is hard-coded rather than derived from baseline manifest.
4. **Resource/accounting gaps:** item/char limits partially enforced; `max_query_chars` uses non-canonical `json.dumps` length; `max_evidence_items` is not checked for feedback/query; `budget_enforcement_status` and `unavailable_metrics` are hard-coded; no UNAVAILABLE path; cumulative_session omits startup/cold-reload/event costs; partial-batch evidence omits unexecuted offered items; feedback/query evidence accounting does not reconcile as required; discovery acquisition can change native state while consumed=0. `handle` swallows admin ledger persistence exceptions; replay transport update not persisted. Thus claims that all nine keys are fully enforced/accounted are overstated despite Phase-23 external matrix results.
5. **Feedback conflict reporting:** `op_feedback` routes contradictory public observations to R12 `observe_acquire` but returns `accepted/consistent` even when trace records a conflict; does not trigger retraction/reconsideration.
6. **No autonomous reconsideration:** capability declaration says unsupported; static path confirms conflict record is diagnostic and old schema is preserved; manual `retract` exists but is not invoked by M1-R2.
7. **Published evidence:** external Phase-21/22/23 reports/results support bounded Tier-4/resource/hard-learning behavior as published, not independently reproduced here; Phase 21 compatibility 13/0/1 unavailable, Tier-4 18/0/2 not_run, Phase 23 R2 enforcement 18/0/2 info (`r2verify`), hard learning 15/15 per arm across five seeds; Phase 24 artifacts unavailable at pinned commit. Phase-23 notes symlink A5 unavailable (`WinError 1314`), R1 learning rerun had an intermittent Windows save error; these are preserved limitations, not dismissed.

### B. Existing cognitive competency inventory

Inventoried all requested areas with exact source/function/line/input/output/checkpoint/evidence/limitation/reusability fields in `COGNITIVE-COMPETENCY-INVENTORY.md` and `REUSE-MATRIX.json` (20 entries). Key reusable primitives:

- R12 `HypothesisGenerator.generate`, `ObservableVerifier.verify`, `DiscoveryRuntime.observe_acquire`, `discover`, `retract`, journals;
- frozen HRL `FrozenFrontierEngine.distances`/`eval_academy_worlds`, `LocalRelationalSelector`/`FrontierEvidenceSelector`, `nexus021r1` Composer (frozen checkpoints);
- S/Tier4 semantic lexicons with conflict/retract; L/W/P/C conflict fail-closed and verification/repair;
- `nexus010` journal/index; `nexus012r6` epistemic compatibility/query/abstention; `nexus009` repair/verify;
- historical bounded reconsideration patterns in `nexus076r2`, `nexus075r3_core`, `nexus090r4`, `NEXUS-078` evidence acquisition; M1-R2 adapter boundary and persistent snapshot/content digest pattern.

### C. Native reconsideration gap diagnosis

The commitment-linked contradictory evidence path is traced in `NATIVE-RECONSIDERATION-GAP-ANALYSIS.md`:

- **Enters:** `op_observe` / `op_feedback` public before/after observation → `NativeLearner.route_observe` → `R12.DiscoveryRuntime.observe_acquire`.
- **Conflict detected:** direct schema mismatch appends `observation_conflict` to `self.conflicts` and returns `status='conflict'`, preserving `self.schemas` (`hypothesis_runtime.py:461-560`); schema-key conflict also preserved (`540-543`); `_select_and_commit` preserves conflicting old key (`291-299`).
- **Commitment representation:** `schemas` keyed by length/open tokens with roles/role_positions/open_tokens/evidence_ids/source; persisted in journal; prediction reads only schemas.
- **Conflicting evidence retained:** yes in `self.conflicts`/journal, but **not used for later reasoning**.
- **Why no reconsideration:** missing native conflict-triggered policy connecting conflict detection to evidence assessment, alternative generation/verification, retraction/revise decision and persistent update; manual `retract` not exposed/invoked; feedback path has no discovery/reconsideration; M1-R2 declares autonomous reconsideration unsupported.
- **Retraction/alternatives:** `R12.retract`/S/Tier4 `retract` exist manually; R12 generator+verifier+selector can generate/evaluate alternatives in bounded `discover`, but not triggered by conflict/feedback; historical reconsideration mechanisms are bounded/domain-specific with explicit triggers.
- **Diagnosis:** conflict detection exists; autonomous conflict resolution is missing. This is primarily a **missing native orchestration/decision policy/integration** over existing bounded primitives, not absence of detection; general belief-revision capability is not present and historical bounded reconsideration cannot be claimed as general. HRL/Frontier is a frozen selector/planner over encoded graphs, not a truth-maintenance policy; HRL superiority is unestablished.

### D. Proposed smallest native experiment

`PROPOSED-NATIVE-ARCHITECTURE.md` proposes future versioned `NEXUS-173-B` using existing frozen R12 generator/verifier/retraction/journal + HRL selector/planner, adding only a minimal versioned native reconsideration controller/policy to produce `RETAIN`/`RETRACT`/`REVISE`/`ABSTAIN`/`REQUEST_EVIDENCE` from public observations/verification/provenance. No training/new neural architecture; HRL evaluated as bounded selector/planner with no fallback claimed as HRL; decision must originate natively; no implementation performed.

### E. Joint evaluation protocol proposal

`JOINT-EVALUATION-PROTOCOL.md` defines required categories C1–C8 (incorrect commitment+sufficient evidence; correct commitment+misleading feedback; insufficient conflicting evidence; ambiguous evidence needing observation; preservation of unrelated knowledge; cold-reload retention; repeated reconsideration without oscillation; unseen transfer), required controls (frozen baseline, no-revision baseline, matched evidence exposure, classical belief-revision/TMS reference, HRL/Frontier ablation, plus no-conflict-trigger/evidence controls), evaluator custody, pre-registration, anti-leakage/tripwires, metrics, acceptance/falsification gates, and the prohibition on HRL superiority claims without causal isolation.

## Deliverables created in `D:\TRIL-Storage\Audits\NEXUS-173-A-DESIGN\`

1. `M1-R2-STATIC-REVIEW.md`
2. `COGNITIVE-COMPETENCY-INVENTORY.md`
3. `NATIVE-RECONSIDERATION-GAP-ANALYSIS.md`
4. `PROPOSED-NATIVE-ARCHITECTURE.md`
5. `JOINT-EVALUATION-PROTOCOL.md`
6. `REUSE-MATRIX.json`
7. `SUMMARY.md`

**Repository effect:** this analysis wrote no files inside the repository and made no source, checkpoint, journal, commit, branch, or adapter changes. All deliverables were written outside the repository at the location above. Stop after delivering this analysis/design; await explicit authorization before any `NEXUS-173-B` implementation, experiment, training, or capability promotion.
