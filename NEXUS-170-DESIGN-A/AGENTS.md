# NEXUS-170-DESIGN-A — Native Educational Interface Mapping

Read-only design task for the jointly reviewed TRIL Educational Interface
contract. Root TRIL-Nexus instructions apply; all prior versions/runs/
artifacts read-only; no earlier file edited. **No implementation, training or
inference is authorized until joint contract review and explicit owner
approval.** `promotion=NONE`.

- Inputs: `NEXUS-170-AUDIT`, `NEXUS-170-AUDIT-R1R2`, both machine-readable
  interface inventories, frozen R169-A/B baselines, architectural invariants,
  TRIL Educational Interface v0.1 and evaluator refinements.
- Deliverables: `REPORT.md`, `NATIVE_OPERATION_MAPPING.md`,
  `native_operation_mapping.json`, `schemas/*.schema.json`,
  `LEARNER_STATE_CONTRACT.md`, `EXAMINATION_ISOLATION_CONTRACT.md`,
  `EVIDENCE_BOUNDARIES.md`, `OPEN_INTERFACE_QUESTIONS.md`,
  `IMPLEMENTATION_GAP_INVENTORY.md`, `REMEDIATION_NEXUS_156A.md`.
- Maps operations reset/teach/observe/feedback/query/save/reload/inspect to
  exact existing sources/classes/callables, inputs/outputs, prerequisites,
  HRL/evidence access, mutation/persistence, verification/recovery, limits and
  gaps; classifications distinguish static availability from experimental
  validation.
- Proposes versioned request/response schemas separating protocol status from
  cognitive outcome and explicit answer/abstain/unsupported/unknown outcomes.
- Keeps supervised form–meaning education and situated grounding tracks
  distinct; tutor may not generate learner hypotheses, repairs or hidden exam
  representations; no parser/semantic veto, no external LLM/agent/solver.
- Defines examination isolation (read-only default, independent evaluator owns
  gold/scoring, diagnostic-only inspect, HRL/independent evidence preserved).
- Defines learner state lifecycle/isolation/conflict-retraction/save-reload and
  documents existing contradiction-recovery limitation (R12 conflict retains
  old commitment; R169-A false accepts) without implementing new recovery.
- Supports order-neutral Arm A/B/C/no-teaching/ablation/paired-seed/matched
  budget/retention experimental compatibility design only.
- Historical NEXUS-156A syntax defect is recorded and excluded from functional
  dependencies; any future implementation must use a fresh corrected
  versioned file, never import old defective source.
- `validate_design.py` is read-only design validation only; it does not claim
  schema conformance against an implementation or integrated functionality.
