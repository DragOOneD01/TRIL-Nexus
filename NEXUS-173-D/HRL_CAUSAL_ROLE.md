# NEXUS-173-D — HRL/Frontier Role in Self-Evaluation

**Status:** static implementation documentation; runtime validation `NOT_RUN`; no HRL superiority claim. Existing NEXUS-173-C-R2 Stage 3 HRL F7 artifacts are reference only, not new D execution.

## 1. Reused frozen components

- `NEXUS-173-B/C HRLFrontierIntegration.plan_operation`, which reuses frozen `nexus021r1.graph` operation-catalog graph and `nexus039_frontier_core.FrozenFrontierEngine.distances`.
- Frozen HRL selector/checkpoint stack remains in preserved C/B runtime; no checkpoints copied or trained.
- `SelfEvaluationRuntime` constructs underlying C runtime mode `C` for HRL-enabled control B and mode `D` for disabled control C/A/E/F. HRL initialization stays lazy.

## 2. How HRL participates in NEXUS-173-D

### Operation planning
- For each evaluation mode, D builds an operation catalog with dependencies (retrieve → reassess → independence/context → reexamine alternatives → generate alternatives → synthesize assessment; control variants adjust catalog).
- If HRL is enabled and **more than one** operation is ready, D calls `runtime.hrl.plan_operation(...)`, recording actual status/selected/ready/distances/calls delta/planner trace.
- If HRL returns a unique selected operation, D executes that selected operation. If it returns a tie/no supported operation, D uses deterministic policy-order fallback explicitly recorded as orchestration coordination, **not** assessment/truth selection.
- If only one operation is ready, HRL is not called (`UNIQUE_READY_OPERATION`/`NO_DECISION_REQUIRED`); no forced participation.
- If HRL is enabled but unavailable (missing torch/checkpoints/init error) at a point where multiple operations are ready, D fails closed for that evaluation: mode returns `UNABLE_TO_EVALUATE` with HRL limitation; no hidden Python fallback is labeled HRL.

### What HRL does NOT decide
- HRL does not select the final epistemic assessment, truth, deficiency label or commitment update.
- Evidence structural/verification results come from R12 `ObservableVerifier`/`apply_hypothesis`/`extract_delta`.
- Alternative proposals come from R12 `HypothesisGenerator`.
- Assessment mapping is deterministic policy over actual operation outputs.
- No automatic reconsideration/revision/retraction is triggered.

### Observed/reported HRL evidence fields
Per mode and top-level `hrl_participation` records:
`enabled`, `engine_enabled`, `status`, `called`, `calls_before/after/delta`, `available_operations`, `selected_operations`, `planner_traces`, `hrl_outputs`, `deterministic_orchestration_decisions`, `structurally_redundant`, note.
Control B vs C comparison reports HRL calls delta and assessment metrics; difference is not required.

## 3. Existing C/R2 HRL evidence treated as context only

NEXUS-173-C-R2 Stage 3 (`hrl_f7_result.json`) recorded for the public dev case:
- HRL available/frozen active;
- planner invoked with `HRL_OPERATION_TIE` fallback for initial independent operation choice;
- unique evidence-supported conclusion did not force HRL selection; C vs D replay outcome identical `REVISE`;
- causal contribution unresolved, no superiority claim.

D does not claim those C results as D self-evaluation results; D must be executed separately.

## 4. Redundancy/limitations

- Existing operation dependency graph may make many steps uniquely ready; HRL may be invoked only at the independent-operation step (independence/context) and may return a tie/fallback. That is meaningful planning reuse but may not change final assessment.
- If HRL is structurally redundant on a case, `structurally_redundant`/planner traces/fallback notes report it explicitly.
- HRL's existing selector/planner is not a general epistemic truth or reliability estimator; no score/reliability invention.
- Control C disables HRL selection/planning, providing an ablation; no HRL superiority acceptance criterion.
- D author executed nothing; HRL calls/availability in owner runs remain unverified until runtime execution.
