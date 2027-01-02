# NEXUS-173-B — HRL/Frontier Causal Role

**Implementation status:** authored, NOT executed. No runtime validation, HRL call count or causal-superiority claim is made from static code. HRL superiority is **not claimed**.

## 1. What is reused

- **Frozen HRL Frontier engine/selector:** `NEXUS-126/frontier126.py::FrontierEvidenceSelector` wrapping `nexus039_frontier_core.py::FrozenFrontierEngine`, and `NEXUS-128/relational128.py::LocalRelationalSelector`.
- **Frozen checkpoints:** `runs/NEXUS-007/replay/selected.pt` (core), `runs/NEXUS-005R7/frontier_deep/selected.pt` (head), `runs/NEXUS-006/controller.pt`, `runs/NEXUS-008/verifier.pt`, with `nexus009_reference.json` hash verification in frozen `nexus009.load_models`.
- **HRL contract planning graph:** `nexus021r1.py::graph` over a host-supplied reconsideration operation catalog, combined with frozen `FrozenFrontierEngine.distances` path distances.
- **Frozen R12 verifier/generator/retraction:** `NEXUS-167R12/hypothesis_runtime.py` provides evidence-independent constraint/verification machinery; HRL is never allowed to override its established constraints.

`reconsideration_runtime.py::HRLFrontierIntegration` lazily initializes these frozen components and verifies config `frozen=true`, `new_parameters=0`, `weight_updates=0`. Missing/unavailable checkpoints raise `HRLUnavailableError`/`HRL_UNAVAILABLE`; no Python/classical fallback is represented as HRL. Mode D explicitly disables HRL; mode C uses frozen HRL hooks.

## 2. Decisions made by HRL/Frontier

### 2.1 Selection among epistemically admissible alternatives

`ReconsiderationRuntime._hrl_select_top_candidates` calls HRL only when **all** of the following hold:

1. Native evidence assessment/verification (`ObservableVerifier.verify`, `apply_hypothesis`, independent public evidence support/contradiction counts) has produced **more than one** top candidate with equal maximal independent support.
2. Those candidates are already admissible under evidence constraints; no candidate with lower support can be selected.
3. Mode is C (`native_reconsideration_with_hrl`) and frozen checkpoints initialize successfully.

The graph is built transparently from public structures:

- candidate nodes indexed by alternative candidate;
- anchors = candidate-supporting public evidence ids;
- goals = all unique applicable public evidence ids;
- relations = public anchor relations (complete directed anchor relation as used by existing R12/128 candidate-local selector pattern);
- frozen `LocalRelationalSelector.select` returns `HRL_SELECTED`, `HRL_TIE`, or `HRL_NO_REACHABLE_GOAL`, with reachable counts, BFS audit witness counts, and engine `calls` delta.

If HRL returns `HRL_SELECTED` with a unique selected candidate, policy may choose that candidate (then `RETAIN` if prior or `REVISE` if alternative). If HRL returns `HRL_TIE`/`HRL_NO_REACHABLE_GOAL`/unavailable, outcome is `ABSTAIN` with evidence need; prior commitment is marked unresolved. HRL never selects a candidate with lower evidence support or a verification-inadmissible candidate.

**Honest limitation:** For equal-support candidates on the existing complete-anchor/direct-evidence graph pattern, reachable counts are often equal and HRL returns `HRL_TIE`; HRL may therefore often have no unique decision to make, and policy abstains rather than manufacturing a choice. This is a known graph-encoding limitation of the existing selectors, not hidden HRL participation.

### 2.2 Operation planning / reconsideration coordination

`HRLFrontierIntegration.plan_operation` uses existing `nexus021r1.graph` over the reconsideration catalog:

- `contextualize_evidence` and `deduplicate_evidence` are independently ready after conflict detection; `assess_evidence` → `generate_alternatives` → `verify_alternatives` → `reconsider` → `commit_update` follow dependency edges.
- If multiple operations are ready, frozen `FrozenFrontierEngine.distances` evaluates predicted paths from each ready operation to the `committed` goal; policy selects the unique minimum distance in `(0, UNREACH)` if one exists.
- If only one operation is dependency-ready, no HRL choice is forced (`UNIQUE_READY_OPERATION`/`NO_DECISION_REQUIRED`); policy follows dependency order.
- If HRL returns a tie/no supported operation, the cycle records `HRL_OPERATION_TIE`/`HRL_NO_SUPPORTED_OPERATION`; policy-order fallback in the coordination layer is explicitly marked as policy integrity/scheduling coordination, not evidence/outcome choice. It does not alter verification/evidence constraints or select a belief outcome.

This is meaningful reuse for **cognitive operation ordering**, not truth adjudication. It does not make HRL an answer generator or belief-revision oracle. If the operation graph is effectively serial (no meaningful scheduling choice), HRL operation planning has no causal decision effect; that is reported as a limitation, not hidden.

### 2.3 Cases where HRL has no meaningful decision to make

- **Unique admissible candidate after native verification/evidence assessment:** HRL is explicitly not called for alternative selection (`NO_DECISION_REQUIRED`). This satisfies the requirement not to force HRL when verifier leaves one candidate.
- **No admissible candidate / only invalid/ambiguous/insufficient/different-context evidence:** outcome is evidence-constrained `REQUEST_EVIDENCE`/`ABSTAIN`/`RETRACT` under generic policy; HRL does not choose a belief because there is no meaningful candidate comparison.
- **Single dependency-ready operation:** HRL operation selection is not forced; policy follows dependency order.
- **Equal-support complete-anchor graph tie:** HRL reports tie/no selection; policy abstains.
- **HRL checkpoints unavailable in mode C when selection is required:** fail closed `HRL_UNAVAILABLE`/`ABSTAIN`, not simulated HRL.

## 3. Decisions made by existing native verification/evidence mechanisms

- R12 `ObservableVerifier.verify` + `apply_hypothesis` + `extract_delta` determine whether each candidate matches or contradicts each public observation and supply anchors/failures; no adapter or orchestration override of these constraints.
- R12 `HypothesisGenerator.generate` generates positional candidate hypotheses; no HRL generation of hypotheses is claimed.
- R12 `DiscoveryRuntime.observe_acquire` performs native conflict detection/preservation; R12 `retract` and `discover_fixed`/`_select_and_commit` perform native commitment removal/commit after policy decision.
- Evidence support/contradiction counts are observable independent public evidence counts; no reliability score/trust weight/HRL prediction substitutes for this.

## 4. Decisions made by the new orchestration/policy

- Structural observation quality gating and context applicability classification.
- Evidence dedup/idempotency and canonical provenance bookkeeping.
- Candidate scope (target token length/context), singleton generation strategy to avoid requiring one candidate satisfy incompatible observations.
- Generic symmetric corroboration/support policy mapping evidence/verification state to `RETAIN`/`RETRACT`/`REVISE`/`ABSTAIN`/`REQUEST_EVIDENCE`.
- Transactional clone/atomic-persist/swap, unresolved commitment marking and provenance/history retention.
- HRL invocation gating/fail-closed handling.
- These are orchestration/integrity/policy responsibilities explicitly permitted by the task; they do not encode answer-specific rules, fixture shortcuts or hidden semantic solvers. The policy choice is simple, public and documented; evaluation must test whether it generalizes and whether it is justified.

## 5. Where existing HRL competencies are insufficient / open limitations

1. Existing HRL selectors operate over caller-built evidence graphs; they do not detect contradictions, represent epistemic reliability, generate hypotheses or decide truth-maintenance semantics. The orchestration/evidence policy supplies those structures; this is why HRL alone is not claimed as complete reconsideration.
2. Existing R12/128 graph construction often yields structural redundancy (complete anchor clique/direct evidence sets); HRL selection over equal-support candidates may frequently return `HRL_TIE`. A richer public relational graph could make HRL causally decisive, but that is not implemented/validated here and must not be fabricated.
3. `nexus021r1` operation planner is host-catalog based; our catalog is a minimal coordination schema, not general intent planning. Its causal effect is limited to operation order and may be nil for dependency-serial steps.
4. Active evidence-acquisition planning (choosing informative public probes) is not reimplemented here; existing `nexus012r6.choose` is bounded to its 8-world model and not wired into this runtime. The policy can return `REQUEST_EVIDENCE` with generic evidence need, but does not simulate observation selection or HRL probe choice.
5. HRL checkpoints/device environment were not loaded/run in this task; actual call counts, checkpoint hashes at runtime, and causal ablation outcomes remain `NOT_RUN` until owner-run/manual evaluation.

## 6. Causal ablation design (prepared in controls E/D and evaluation protocol)

- **C (HRL active):** frozen HRL selector/planner hooks where applicable.
- **D (HRL disabled):** same native reconsideration/evidence policy; unique candidates proceed, multiple tied admissible candidates abstain; explicitly no Python selection fallback.
- **Classical reference E:** evaluator-side truth-maintenance reference separate from native learner; not HRL.
- Evaluation should report HRL calls, selected/tie/no-decision cases, and compare C vs D on matched evidence; **no HRL superiority claim unless an isolated causal difference is demonstrated**. If C and D are identical because HRL has no meaningful decision, report that explicitly (no fabricated HRL participation).
