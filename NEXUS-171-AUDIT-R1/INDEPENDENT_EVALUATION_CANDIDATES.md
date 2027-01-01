# NEXUS-171-AUDIT — Independent Evaluation Candidates

**Baseline:** `5334647cba1ce42146328754347ecf628b49901b`. Audit/design only.
No independent examination items, hidden answers or sealed datasets were created
by this audit; René retains independent control of those artifacts. `M1
implementation=NOT_STARTED`; `promotion=NONE`.

Two existing native candidates have non-redundant HRL decision responsibility
under source inspection: **Academy conjunction-world verification** and the
**NEXUS-021R1 HRL contract planner**. A third family (R12/128 candidate-local
selection) is recorded as a considered/falsification baseline because source
analysis shows it is structurally redundant in its current graph construction;
it is not recommended as an advantage candidate. No new callable is invented.

## Candidate 1 (strongest) — Academy conjunction-world verification

- **Exact callables / source:**
  - `nexus039_frontier_core.FrozenFrontierEngine.eval_academy_worlds`
    (`nexus039_frontier_core.py:71-107`).
  - `nexus039_frontier_core.build_academy_world` (`nexus039_frontier_core.py:
    110-154`).
  - Full Academy-learn entry: `nexus_academy_learn.Evidence.build` (`...:27-78`)
    and `nexus_academy_learn.infer` (`...:91-118`).
  - Additional callers using same mechanism: `nexus067_frontier_selector.py:
    246-321`, `nexus065_skill_acquisition.py:338-354`,
    `nexus069_general_causal.py:238-261`, `nexus041_category_frontier.py:77-105`.
- **Minimal invocation requirements:**
  - `FrozenFrontierEngine(device, checkpoints=<runs dir>, seed)`; it loads the
    frozen NEXUS-007/005R7/006/008 models via `nexus009.load_models` (checkpoint
    integrity checked against `nexus009_reference.json`).
  - For generic path: list of worlds `{edges, candidates, goals, size}` built by
    `build_academy_world(...)`; call `eval_academy_worlds(worlds, options)`.
    For Academy learn path: public rows/question/bindings, studied rule pack and
    frozen E1/HR L solve callbacks; `Evidence.build` creates worlds for every
    branch, `infer` calls the frozen `solve` callback.
- **Required artifacts / dependencies:** frozen HRL checkpoints under `runs/`
  (core/head/controller/verifier paths in `nexus009.py:21`, integrity via
  `nexus009_reference.json`); `nexus039_frontier_core.py`, `nexus009.py`
  import chain; for Academy learn, `nexus_academy_learn.py`,
  `nexus_academy_rules.py`, `nexus_academy_compose.py` and its declared
  curriculum/rule config (not modified or executed here).
- **Existing capability evidence:** source-level path inspected; historical
  Academy lineage exists (NEXUS-014/039/041/065/067); preliminary external
  report (unpublished/non-reproduced here) says four tested outcomes match
  classical verification and exact BFS. No independent native evaluation was
  run in this audit.
- **Why HRL may have non-redundant decision responsibility:** `eval_academy_
  worlds` constructs worlds for all branches; Python does not precompute/
  filter the winning candidate option or condition-match verdict. The HRL
  predicted reachability for each candidate→goal pair is read into all-goals
  reachable acceptance; winner is intersection across worlds, else abstain.
  A wrong HRL distance changes winner/abstention. Candidate/branch membership
  and condition values are encoded in edges, but the selector decision is HRL
  output.
- **What remains unproven:** whether HRL provides any advantage over exact
  classical/BFS reachability on independently authored fresh tasks; whether it
  generalizes across larger/multi-branch/wildcard/contradictory rule packs;
  error/false-commit rate; calibration; cost; whether graph construction
  already leaks resolution; transfer/cold-start; behavior under parser/front-end
  changes (parser must remain advisory).
- **Suitable independent task family:** opaque public rule-branch conjunction
  identification from public observations (multiple candidate values per
  option, wildcard/unconstrained keys, distractor branches, inconsistent or
  partial observations, worlds where zero or multiple candidates match).
  René should author sealed tasks independently, including held-out rule
  structures not used in any audit example; no hidden answers in runtime.
- **Classical and ablation controls:** exact BFS/graph reachability on the
  identical graph; direct symbolic conjunction checker over the same declared
  branches/bindings; random-option selection; order/permutation control;
  branch-omission/edge-ablation control (remove correct branch or condition
  edge); frontier-disabled deterministic policy fallback; parser-failure
  control (parser advisory, graph-independent). Use only relevant controls.
- **Potential confounds:** Python graph encoding of candidate→branch and
  condition node equality; node budget/capacity 16; symbol permutation/seed;
  reading of distances into winner; input rule/bindings provenance; same
  model/checkpoint; CPU/GPU/threading variability; any parser/model component
  that supplies bindings.
- **Explicit falsification criteria:**
  1. If HRL decisions (including abstentions) are identical to exact BFS and
     direct symbolic conjunction across every pre-registered independent task
     and condition, no accuracy/recovery advantage is demonstrated
     (equivalence; not a benefit claim).
  2. If HRL differs from exact BFS on fully specified graphs, any difference is
     an error or an unexplained approximation; if false commitments > exact BFS
     baseline or justified abstention lower, no advantage.
  3. If HRL only matches when graph edges already encode the answer and fails
     under benign changes to graph encoding that preserve classical semantics
     (e.g., node permutation/extra padding), it is not robust
     decision-responsibility evidence.
  4. If HRL beats exact BFS only on inputs whose topology was altered using
     evaluator-only information, that is leakage/confound, not advantage.

## Candidate 2 — NEXUS-021R1 HRL contract composition/scheduling

- **Exact callables / source:**
  - `nexus021r1.graph` (`nexus021r1.py:15-26`),
    `nexus021r1.Composer.paths` (`nexus021r1.py:28-38`),
    `Composer.run` (`nexus021r1.py:82-99`).
  - Reuse sites: `nexus075r3_core.py:92-250` (trunk contracts/recovery),
    `nexus076r2.py:246-305` (reconsideration contracts),
    `NEXUS-078/native.py:160-206`, `NEXUS-082/native082.py:195-215`,
    `NEXUS-145B/harness145b.py:318-392`, `NEXUS-086R2/runtime086r2.py:56-68`.
- **Minimal invocation requirements:** frozen runtime with `composer` (e.g.,
  `Nexus075R3Core`/trunk), host-declared capability catalog
  `(name, required_state_fields, produced_field)`, current public state field
  set, failed set, goal field, seed. `graph` creates graph; `Composer.paths`
  calls frozen R7/R006 models.
- **Required artifacts / dependencies:** `nexus021r1.py`, frozen R7/R006/R009
  checkpoints loaded via `nexus009` check-integrity chain, host catalog/config
  for the selected bounded task; no new checkpoints.
- **Existing capability evidence:** historical project-context report
  `NEXUS-021R1-AUTONOMOUS-COMPOSITION` `BOUNDED_NATIVE_COMPOSITION_PASS` with
  bounded 32/32 exam and 8 recoveries (historical reported, not rerun here);
  source includes goal-switch and failed-capability replanning code.
- **Why HRL may have non-redundant decision responsibility:** host does not
  precompute which ready capability reaches goal; graph encodes host-declared
  prerequisite/outcome dependencies; HRL predicted distances determine
  next-capability selection; wrong/unreachable prediction changes action path,
  blocks or recovers. Genuine operation decision responsibility within
  upstream constraints.
- **What remains unproven:** advantage vs exact shortest path/DAG search over
  the same host graph; generalization to new catalogs/goals; behavior when
  capability execution fails/returns unexpected state; calibration and cost;
  whether host-supplied graph construction already encodes the solution.
- **Suitable independent task family:** bounded typed capability-catalog
  planning with opaque dependency graphs, multiple ready actions, goal
  switching, failed/blocked capabilities, recovery replanning, factorized
  contract names; independent task catalogs authored by evaluator with no
  best-path labels in runtime.
- **Controls:** exact BFS/Dijkstra shortest-path over identical graph;
  symbolic dependency planner; random ready-capability selection; fixed
  catalog-order selection; HRL-disabled/permuted graph; no-recovery ablation;
  resource-matched budget.
- **Confounds:** host catalog dependencies/readiness construction; graph
  capacity 16 and horizon 15; `min` readout tie/order; seed symbol permutation;
  host execution of capability bodies and their side effects; differences in
  capability failure diagnostics; host language/curriculum front-end.
- **Falsification criteria:** identical decisions to exact graph solver across
  all pre-registered fresh graphs and no demonstrated recovery/cost advantage
  → equivalence/no advantage; more failed/relevant-action errors than exact
  baseline → disadvantage; success only when graph edges directly encode the
  expected action (e.g., one ready capability has edge to goal) without need for
  predicted reachability → not evidence of planner responsibility; advantage
  disappearing when graph is padded/relabeled or capability bodies masked →
  confound.

## Candidate 3 (considered, not recommended for advantage) — R12/128 candidate-local selection

- **Exact callables / source:** `NEXUS-167R12/hypothesis_runtime.py:219-312`
  (`_candidate_infos`, `_select_and_commit`), `NEXUS-126/frontier126.py:47-148`
  (`FrontierEvidenceSelector.evaluate`), `NEXUS-128/relational128.py:48-158`
  (`LocalRelationalSelector`), `NEXUS-128R1/selector128r1.py:32-173`,
  `NEXUS-145B/harness145b.py:127-304`.
- **Minimal invocation requirements:** candidate anchors/goals/relations or
  evidence_sets/universe, frozen `FrozenFrontierEngine` via selector; owner
  R12 run uses generator/verifier before selector.
- **Artifacts/dependencies:** frozen R7/R006 checkpoints; R12 teaching
  experiences or Academy/128 observations; native JSON/journal runtime for
  persistence.
- **Existing capability evidence:** R12R1 historical report
  `R12_BOUNDED_DISCOVERY_PASSED` (capability PARTIAL, provenance VERIFIED,
  promotion NONE) with all protocol/transfer/retention gates reported true;
  historical R12R1 report primary/paraphrase proposals_count=1,
  reachable_counts=[3]; preliminary external 16 matched probes identical to
  compatibility-only selector. No rerun here.
- **Why HRL may have non-redundant decision responsibility:** under the current
  R12/128R1/145B complete-anchor clique graphs, source proof shows
  `reachable_goals = anchors∩goals = anchors`; HRL receives no extra info;
  responsibility is only approximation-error channel. It is included here as a
  **falsification/equivalence baseline**, not as a positive advantage candidate.
- **What remains unproven:** whether richer public relation graphs (e.g.,
  NEXUS-128 `build_local_graph` with public leaf/S/doubling/add relations)
  create decision content beyond anchor intersection; whether neural
  approximation helps under incomplete/noisy edges; whether HRL can generalize
  to goals not direct anchors in that richer graph. Current source does not
  support claiming this.
- **Suitable independent task family:** progressive evidence hypothesis
  selection with candidate-local anchors and public behavior-relation graphs;
  include two conditions: complete-anchor clique (expected equivalence) and
  richer public relation graph (exploratory); independent fresh surfaces/
  observations authored by evaluator.
- **Controls:** compatibility-only selector computing exact anchors∩goals;
  exact BFS over identical graph; full-match verifier baseline; random
  candidate; relations-ablated graph; candidate shuffled/permuted; note BFS is
  not used as production fallback.
- **Confounds:** anchors computed by external native evaluations; relation
  builder choice (clique vs public relation graph) changes semantics; goal
  universe; graph capacity; neural distance threshold; generator proposal count
  (one candidate trivializes selection); any helper/model leaking matches.
- **Falsification criteria:** if HRL and compatibility-only/BFS are identical on
  every clique graph, the selector is redundant for that regime (expected from
  source); if HRL differs, difference is prediction error unless independent
  evidence shows better decisions with matched semantics/resources; if richer
  relation graph advantage disappears when exact BFS receives the same graph,
  no advantage over classical reachability.

## Recommendation

Proceed first with **Candidate 1 (Academy conjunction-world verification)**,
with Candidate 2 as a secondary independent study. Do not use Candidate 3 to
manufacture HRL superiority; if tested, report equivalence/redundancy honestly
and use only independently authored items controlled by René. Do not modify
graph construction to manufacture an advantage. No M1 implementation or new
mechanism is proposed here.
