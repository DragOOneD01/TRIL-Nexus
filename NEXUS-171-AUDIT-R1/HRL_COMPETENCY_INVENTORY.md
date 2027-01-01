# NEXUS-171-AUDIT — HRL Competency Inventory

**Baseline:** `5334647cba1ce42146328754347ecf628b49901b` (local HEAD, clean
worktree at inspection). **Audit type:** static source/artifact audit only.
`native_inference=NOT_RUN` · `training=NOT_RUN` ·
`independent_cognitive_evaluation=NOT_RUN` · `m1_implementation=NOT_STARTED` ·
`historical_mechanisms_modified=NONE` · `capability_promotion=NONE`.

## Scope and classification vocabulary

This inventory covers the ten competency areas requested by the task, using
the actual source implementations rather than experiment titles. Mechanisms
are classified only per `NATIVE_CALLABLE_MAP.json` fields:
`NATIVE_DECISION_RESPONSIBILITY`,
`NATIVE_DECISION_WITH_UPSTREAM_CONSTRAINTS`,
`POTENTIALLY_REDUNDANT_VERIFICATION`, `SYMBOLIC_ORCHESTRATION_ONLY`,
`PARTIAL_OR_UNSUPPORTED`, `UNVERIFIED`.

**Critical distinction:** a mechanism can have native decision responsibility
(its output changes the outcome) without having measurable comparative
advantage over an exact classical solver. `POTENTIALLY_REDUNDANT_VERIFICATION`
means the graph construction already determines the decision-relevant
information; it does not mean the neural component is experimentally superior
or inferior merely because it agrees with a baseline.

## 1. HRL/HLR reasoning and binding

- **Frozen chain:** `nexus009.py` (`load_models` lines 234-247; `CHECKPOINTS`
  line 21: core `NEXUS-007/replay/selected.pt`, head
  `NEXUS-005R7/frontier_deep/selected.pt`, controller
  `NEXUS-006/controller.pt`, verifier `NEXUS-008/verifier.pt`; checkpoint
  hashes checked against `nexus009_reference.json`). `nexus009.py` is the
  historical integrated frozen examination; it is **not** re-executed here.
- **HRL Frontier service:** `nexus039_frontier_core.py` `FrozenFrontierEngine`
  loads the frozen models (lines 27-40) and exposes `distances` (43-69) and
  `eval_academy_worlds` (71-107); `build_academy_world` (110-154) constructs
  2-hop conjunction worlds. `FrozenFrontierEngine` adds zero parameters and
  zero weight updates; models are `.eval().requires_grad_(False)`.
- **Typed binding/repair mechanisms:** frozen `nexus009.repair`/`initial`/
  `route` (lines 152-206) are used by NEXUS-078/079/082 etc.; these are native
  non-HRL binding/verification helpers. NEXUS-021R1 composition uses the
  frozen HRL controller/head/core through `Composer.paths` (lines 28-38).
- **Classification:** `FrozenFrontierEngine.distances` is a computational
  primitive (`PARTIAL_OR_UNSUPPORTED` as a decision mechanism; caller owns the
  policy). `Composer.paths` and `eval_academy_worlds` are the principal
  decision callables.

## 2. Frozen Frontier reachability and decision mechanisms

| Mechanism | Source / lines | What HRL receives | What it can change | Classification |
|---|---|---|---|---|
| `FrozenFrontierEngine.distances` | `nexus039_frontier_core.py:43-69` | caller-built edges, pairs, graph size | distances only; caller readout decides | primitive; caller audit needed |
| `FrontierEvidenceSelector.evaluate` | `NEXUS-126/frontier126.py:47-148` | candidate evidence sets -> direct candidate→goal edges | reachable count = `evidence_set ∩ universe` | `POTENTIALLY_REDUNDANT_VERIFICATION` |
| `LocalRelationalSelector.evaluate_candidate/select` | `NEXUS-128/relational128.py:48-158` | candidate-local anchors/goals/relations | reachable goals; full-goal filtering | `POTENTIALLY_REDUNDANT_VERIFICATION` for complete-anchor graphs; general relation graphs unverified |
| `DiscoveryRuntime` R12 | `NEXUS-167R12/hypothesis_runtime.py:203-638` | generator candidates + verifier anchors + complete-anchor clique | full-goal reachable counts; schema commit/tie | `POTENTIALLY_REDUNDANT_VERIFICATION` (selector) |
| `FrozenFrontierEngine.eval_academy_worlds` | `nexus039_frontier_core.py:71-107` | candidate→branch→goal graphs | unique winner / None across worlds | `NATIVE_DECISION_WITH_UPSTREAM_CONSTRAINTS` |
| `Composer.paths` over `nexus021r1.graph` | `nexus021r1.py:15-99` | host catalog/state dependency graph | next ready capability / operation | `NATIVE_DECISION_WITH_UPSTREAM_CONSTRAINTS` |

`NEXUS-128`'s own `build_local_graph` (lines 19-45) can encode public
behavior-relation edges beyond an anchor clique; callers using that richer
graph need separate empirical audit. R12/128R1/145B construct complete
directed relations among anchors, which is the basis of the structural
redundancy result in `R12_128_REDUNDANCY_ANALYSIS.md`.

## 3. Academy conjunction-world reasoning

- **Core:** `nexus039_frontier_core.build_academy_world` (110-154) builds
  `candidate -> branch -> binding` worlds; `eval_academy_worlds` (71-107)
  declares a candidate successful in a world iff HRL predicts every goal
  reachable; a unique winning option across worlds is returned, otherwise
  `None`.
- **Academy learn:** `nexus_academy_learn.Evidence.build` (27-78) creates all
  rule-branch worlds without selecting the applicable branch; `infer` (91-118)
  collects HRL distances, requires every pair predicted known (2/16), and
  selects the unique candidate with some branch all distance 2; parser output
  is reported but explicitly not a graph veto (lines 101-105).
- **Neural vs policy fallback:** `nexus065_skill_acquisition.py:338-354`,
  `nexus067_frontier_selector.py:246-321`, `nexus069_general_causal.py:238-261`
  invoke `eval_academy_worlds` only when a real frontier object exists; their
  CLI fallback explicitly performs deterministic equality checks
  (`HRL_FRONTIER_POLICY_CLI`/`HRL_FRONTIER_POLICY`) and must not be reported as
  HRL decisions. `nexus041_category_frontier.py:77-105` uses the frontier for
  category disjunction.
- **Why this is the strongest responsibility candidate:** Python builds the
  graph for every branch and does not pre-filter condition-mismatched branches
  (it encodes mismatches as edges to non-goal condition nodes); HRL output
  determines the verdict/abstention. However, exact BFS on the same graph yields
  the same reachability; the graph itself encodes the conjunction semantics.
  Preliminary external report: four tested outcomes match classical
  verification and exact BFS (not independently reproduced/published; treat as
  preliminary).

## 4. Evidence acquisition and investigation planning

- **NEXUS-078/079/082 investigation:** in `NEXUS-078/native.py:108-144` the
  specific probe card is selected by `nexus012r6.choose` (`nexus012r6.py:163-176`,
  classical expected uncertainty reduction plus certified preference, with a
  learned `PremiseVerifier` for weights); `Engine.acquire` (160-206) uses
  `nexus021r1.graph` + `core.composer.paths` HRL to select the next catalog
  operation (`recall`, `predict`, `investigate`, `trial`, `commit`).
  `NEXUS-079/address.py:141-213` follows the same split. `NEXUS-082/native082.py`:
  `dispatch` (195-215) uses HRL contract graph to select next research contract
  (including `observe`), `choose_probe` (217-224) uses `epistemic.choose` for
  probe identity, `rank_atoms`/`propose` (97-174) use HRL path distances to rank
  candidate endpoints within model/VM-derived candidates.
- **NEXUS-147B-1 evidence needs:** `select_evidence_need`
  (`evidence_planning147b.py:17-31`) passes `addresses` sets to
  `FrontierEvidenceSelector`, where one derived need has one address and the
  alternative has none; HRL selection is a trivial intersection label. The
  harness adds `supplied_facts`/definitions regardless of selected need
  (`harness147b.py:93-107`, 222-227, 273-280), so HRL does not select an actual
  informative observation there.
- **NEXUS-086R2 agenda:** `Runtime.agenda` (`runtime086r2.py:56-68`) uses
  `nexus021r1.graph`/composer to order executable candidates; the final winner
  is chosen by host verification/plan checks (lines 145-153), so this is
  ordering only.
- **Finding:** no inspected mechanism has HRL choosing the *informative
  observation/probe identity*; 012R6's native epistemic model does that.
  HRL can influence whether/when an investigation operation executes through
  the 021R1 contract planner and can rank hypotheses/candidates in 082, but
  this is operation scheduling, not information-gain probe selection.
  Classification: operation planner `NATIVE_DECISION_WITH_UPSTREAM_CONSTRAINTS`;
  012R6 probe chooser `NATIVE_DECISION_RESPONSIBILITY` (non-HRL);
  NEXUS-147B-1 evidence-need selection `SYMBOLIC_ORCHESTRATION_ONLY`.

## 5. Incomplete-evidence reasoning and epistemic uncertainty

- **Native non-HRL epistemic core:** `nexus012r6.py` `allowed` (136-138),
  `neural` (151-153), `consensus` (155-156), `choose` (163-176),
  `trajectory` (178-194): compatibility filtering, PremiseVerifier posteriors,
  abstention, and query policy. It supports contradiction/incompleteness
  handling and probe selection.
- **R12:** `observe_acquire` returns `no_commitment` + `evidence_need` on
  insufficient/ambiguous observation (lines 461-469, 523-538), and preserves
  old commitments on conflicts (491-498); `predict_sentence`/`equivalent`
  return `no_commitment` + `evidence_need` (423-459).
- **HRL role:** HRL does not itself represent epistemic truth/uncertainty; it
  receives graph reachability queries. The operation planner can schedule
  investigation/commit steps; epistemic inference/abstention decisions are in
  native 012R6/R12/harness code.

## 6. Contradiction detection and reconsideration

- **R12 conflict:** `DiscoveryRuntime.observe_acquire` detects conflicting
  observation for an existing schema and appends `conflicts` but **returns
  `conflict` without changing `self.schemas`** (lines 491-498). This is
  contradiction detection, not autonomous revision. `retract(tokens)`
  (562-577) removes a schema only when explicitly called.
- **NEXUS-076R2 reconsideration:** `Revision.run` (246-305) uses HRL 021R1 to
  schedule `recall -> verify -> revise -> commit`; conflict/mismatch detection
  happens in `verify` (`values[f] and v not in values[f]`, lines 270-274);
  `revise` calls `feedback_route` (169-237), which uses native R6/R7/R8/R9
  rollback/verification and a controlled forward hook to deliver reconsidered
  representation. The route answers come from native route/verification, not
  HRL; the planner chooses whether/when the `revise` contract executes.
- **NEXUS-075R3 recovery:** `_solve_single_objective` (92-250) explicitly
  triggers `reconsider_representation` when `goal == formal_world_answer` and
  revision round 0 verifier fails, or `try_alternate_competence` otherwise
  (lines 170-187); HRL selects the next contract within each round.
- **NEXUS-090R4:** `adjudicate_r4`/`acquire_turn`
  (`NEXUS-090R4/runtime090r4.py:29-211`) perform evidence/witness adjudication
  and dialogue update with no HRL invocation in the inspected path.
- **Finding:** contradiction detection exists in R12 and native epistemic
  mechanisms; autonomous revision is **not** demonstrated. R12 requires manual
  retraction; 076R2/075R3 recovery triggers are explicit Python/native rules;
  HRL planning is upstream scheduling, not the recovery decision. Classification
  for R12 conflict/reconsideration: `PARTIAL_OR_UNSUPPORTED`; 076R2/075R3
  planner: `NATIVE_DECISION_WITH_UPSTREAM_CONSTRAINTS` for contract scheduling
  only.

## 7. Recovery after incorrect decisions

- **Native rollback/repair:** `nexus009.repair` (168-195), R6/R7 routes used by
  `NEXUS-076R2.feedback_route` and `NEXUS-075R3`; `NEXUS-021R1` adds failed
  capabilities to `failed` and replanning continues (lines 82-99); 075R3
  revision rounds and explicit contract blacklist (lines 145-241).
- **HRL role:** selects next ready contract/operation during recovery attempts;
  HRL cannot itself verify or repair a representation without native
  verifier/rollback/vm; classification `NATIVE_DECISION_WITH_UPSTREAM_CONSTRAINTS`
  for scheduling, `SYMBOLIC_ORCHESTRATION_ONLY`/native non-HRL for actual repair.
- **Limits:** fixed templates, bounded rounds/catalog, no general recovery
  from arbitrary incorrect conclusions, no evidence of HRL autonomous recovery
  policy. R12 does not use HRL for retraction (manual method).

## 8. Autonomous hypothesis selection

- **R12/128R1/145B:** hypotheses/options are enumerated/generated externally
  (R12 generator; 128R1 role surfaces; 145B candidate retrieval); HRL runs
  `LocalRelationalSelector` over anchors/goals/relations. For the inspected
  complete-anchor graphs, selection is equivalent to upstream `all_match` /
  `anchors == goals`; classification `POTENTIALLY_REDUNDANT_VERIFICATION`.
- **Academy learn:** rule application candidates/branches are generated from
  public rules/facts; HRL selects/abstains on the all-branch graph; genuine
  decision responsibility within graph encoding, but candidate/rule generation
  is external code; classification `NATIVE_DECISION_WITH_UPSTREAM_CONSTRAINTS`.
- **NEXUS-147B-1:** evidence need candidates externally derived; HRL picks
  between a nonempty address and an empty one; effectively orchestration label
  (`SYMBOLIC_ORCHESTRATION_ONLY`).
- **NEXUS-012R6/E1:** neural hypothesis/proposals/weights come from learned
  models/native compatibility; not HRL Frontier. Do not attribute autonomous
  hypothesis generation to HRL.

## 9. Compositional reasoning and competency reuse

- **NEXUS-021R1:** explicit host catalog contracts with required state fields
  and produced fields; `graph` builds dependency/outcome edges; `Composer.paths`
  HRL predicts reachability from each ready capability to target; host chooses
  minimum predicted distance; failures enter `failed` and replanning continues.
  This is a genuine operation-selection responsibility within the host-supplied
  contract graph (`NATIVE_DECISION_WITH_UPSTREAM_CONSTRAINTS`). It does not
  infer the catalog or goal from free language; host supplies them.
- **Reuse in later systems:** NEXUS-075R3 trunk calls `c21.graph` and
  `composer.paths` (lines 195-206) for goals including `formal_world_answer`;
  076R2 `Revision` (253-259); 078/079/082/086R2 use the same pattern; 145B
  `run_hrl_loop_stage` (318-392) schedules generate/retrieve/verify/select.
- **Limits:** graph size 16; fixed horizon/readout; host contract validity and
  state perturbations affect results; compositional accuracy from 021R1 is
  historical reported evidence, not re-executed here.

## 10. Transfer and persistent knowledge retention

- **R12R1 historical artifact:** `summary.json`/`REPORT.md` record status
  `R12_BOUNDED_DISCOVERY_PASSED`, `capability_result=PARTIAL`,
  `provenance_status=VERIFIED`, promotion `NONE`; HRL calls main 12 / total 76;
  primary/paraphrase generator proposals 1, reachable_counts [3],
  goal_count 3, selected unique, committed schemas 2 (3 final), transfer exams
  12/12 and 16/16, unknown before 4/4, reuse 8/8, still unknown 4/4,
  retraction/restore 4/4, insufficient 4/4, controls/ablations reported, cold
  reload child returncode 0 predictions equal verified true (historical
  reported results; not rerun by this audit).
- **HRL persistence role:** HRL checkpoints are frozen read-only
  (`frozen_artifacts_unchanged`, `hrl_checkpoints_unchanged` in R12 report);
  no HRL weights are updated. Persistent knowledge is Python runtime journal
  state (`DiscoveryRuntime.schemas`, journal/save/load; NEXUS-076 WitnessMemory;
  NEXUS-075 scoped memory). HRL decision outputs can authorize a schema commit
  in R12/128R1 (selection readout), but the hash/ledger/journal storage is not
  HRL; and in R12 the selection step is structurally redundant with verifier
  anchors. Classification for HRL as persistent learner: `PARTIAL_OR_UNSUPPORTED`
  (frozen inference service; no learning/weight transfer); caller journal
  persistence is native Python/native memory.
- **Cold-start/steady-state:** R12 cold child pattern validated per historical
  report; HRL checkpoint loading cost is untested here (no execution);
  independent evaluation must measure cold vs steady-state cost separately.

## Cross-cutting source-supported findings

1. **R12/128 selection structural redundancy:** for R12 `_candidate_infos`
   graph, `reachable_goals = anchors ∩ goals = anchors` because relations are a
   complete clique among anchors and anchors ⊆ same-length goal IDs; in
   NEXUS-128R1 and 145B anchors are matched observation IDs, goals all
   observation IDs, relations complete anchor clique. HRL output does not add
   information beyond verifier/match anchors. (Proof and assumptions in
   `R12_128_REDUNDANCY_ANALYSIS.md`.)
2. **Academy conjunction path is the strongest genuine responsibility path:**
   upstream does not compute/pre-filter branch condition matches; HRL
   reachability over all-branch worlds determines winner/abstention; exact BFS
   is a matched classical competitor. It remains to be independently evaluated
   whether this provides any advantage beyond classical reachability.
3. **Active observation choice is not HRL:** 012R6 `choose` selects probes;
   HRL only schedules operations (and in 147B-1 the evidence-need selection is
   trivial and not causally connected to acquisition content).
4. **Autonomous reconsideration is not demonstrated:** R12 detects conflict
   but preserves old commitment; retraction is explicit; 076/075 recovery
   triggers/procedures are explicit host/native logic; HRL planner schedules.
5. **No HRL comparative advantage established:** source equivalence and
   preliminary external agreement with classical/BFS indicate decision
   responsibility (where present) must be separated from measurable advantage;
   no new superiority claim is made.
