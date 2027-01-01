# NEXUS-171-AUDIT — Proposed Bounded Experiment Design

**Candidate:** Academy conjunction-world verification
(`FrozenFrontierEngine.eval_academy_worlds` + `build_academy_world`, including
the `nexus_academy_learn.infer` form). **Status:** design only; not executed.
`native_inference=NOT_RUN`; `training=NOT_RUN`;
`independent_cognitive_evaluation=NOT_RUN`; `m1_implementation=NOT_STARTED`;
`promotion=NONE`.

**Independence rule.** This document does **not** create independent
examination items, hidden answers or sealed evaluation datasets. René retains
independent control of all independent tasks/keys; René (or an independent
evaluator) must author, hold and score them. Only the experimental protocol,
controls and decision criteria are proposed here.

## 1. Research question

Does frozen native HRL Frontier add **non-redundant decision responsibility**
on conjunction-world verification tasks with public rule branches and
observations—compared with exact classical reachability/conjunction
verification on the same graph—and under which conditions (if any) does it
show advantage, equivalence, disadvantage, or insufficient evidence?

Source-level starting point: `build_academy_world` encodes candidate output
membership and condition-node equality into edges for every branch, while
`eval_academy_worlds`/`infer` does not precompute the winning option; HRL
reachability readout determines winner/abstention. Exact BFS/classical
verification can decide the same encoded graph. Preliminary external report
(four outcomes matching classical/BFS) is not assumed as established; this
experiment must be independently run and scored.

## 2. Conditions / arms (relevant controls only)

All conditions receive identical public initial evidence, rule branches,
observations, accessible observations, task semantics, seeds/permutations and
comparable resource budgets. No condition receives evaluator labels.

1. **HRL-NATIVE:** frozen `FrozenFrontierEngine.eval_academy_worlds` over
   worlds built from all branches (`build_academy_world`; optionally Academy
   learn `infer` path). Output winner or abstention (`None`/`HLR_ABSTAIN`).
2. **CLASSICAL-EXACT:** exact BFS/reachability and direct symbolic conjunction
   checker over the identical graph/worlds (same candidates, goals, edges;
   match exact rule `branch_when` + branch output equality). This is the
   matched classical baseline, not a runtime fallback.
3. **CLASSICAL-GRAPH-ONLY:** exact graph reachability/BFS from the same edges
   without access to unencoded rule tables; separates graph encoding from
   symbolic rule check.
4. **RANDOM-CONTROL:** uniformly random candidate/option among valid options
   (or seeded random); reports chance baseline.
5. **FRONTIER-DISABLED/ABLATED:** HRL graph with correct branch/output or
   condition edges removed/withheld (matched graph ablation), or deterministic
   policy fallback mode; tests dependence on graph evidence. If exact-rule
   evidence is withheld, classical controls receive the same withheld
   evidence.
6. **PARSER-CONTROL (only if the task includes natural-language surface
   input):** adversarial/unparseable surface with same public structured
   evidence; parser must remain advisory (no parser veto; graph built from
   public evidence); separate task family if raw-language extraction is being
   tested—do not mix language correctness with HRL graph reachability.
7. **Optional secondary candidate protocol (separate study):**
   NEXUS-021R1 `Composer.paths` contract scheduling with exact BFS shortest-
   path, random-ready, fixed-order and HRL-disabled controls on independently
   authored capability catalogs. Keep separate from Academy study; do not pool
   metrics.

Use only controls relevant to the selected mechanism; do not include
irrelevant controls or hidden evaluator cognition.

## 3. Task family (independent, evaluator-authored)

Bounded rule-branch conjunction-identification task family with public
observations:

- multiple candidate options per instance (e.g., 2–5 options; node budget must
  remain ≤16 in current `build_academy_world`; evaluator may define smaller
  and boundary-sized instances separately);
- rule packs with multiple branches, wildcard/unconstrained variables,
  condition keys overlapping/not overlapping observed bindings, distractor
  branches with same output but different conditions, contradictory or
  partial observations, zero-match and multi-match instances;
- public observations include the bindings the learner may use; no evaluator
  expected branch/candidate is passed to runtime or graph construction;
- separate task splits: development/calibration, fresh independent test, and
  retention/recovery probes after intervening episodes/cold restart. René owns
  split construction and seals test keys.
- Include negative/edge controls: branch condition mismatch, wildcard branch,
  multiple valid branches with different outputs (ambiguous), no branch
  matches, candidate output absent, tied winners across worlds, malformed
  branch conditions (fail closed/unsupported, not silently repaired).

## 4. Metrics (report with denominators)

- **Correct final decisions** on supported/publicly decidable instances.
- **False commitments** (winner chosen when no/unique winner should abstain,
  or wrong winner on tied/ambiguous cases).
- **Justified abstention** (correct `None`/abstain on undecidable/tied/no-match
  instances; distinguish from failure).
- **Number of observations available/used** and, if active evidence acquisition
  is later added, observations required; for Academy study record evidence
  items provided and graph worlds evaluated.
- **Decision steps and computational cost:** HRL calls/controller calls,
  distances queried, wall/CPU/GPU time memory, graph/world node counts;
  cold-start vs steady-state checkpoint loading time.
- **Recovery after incorrect commitments / interruptions:** if a world is
  withdrawn/contradicted or a branch is subsequently revealed, whether
  learner revises/abstains appropriately; separate from passive accuracy.
- **Transfer to unfamiliar cases:** fresh rule structures/candidate
  combinations/observed bindings not present in development/calibration;
  report by family and size.
- **Calibration/abstention quality:** errors among committed answers vs
  abstention coverage; false-accept rate; justified-rejection rate with
  explicit denominators; undefined rates when denominator zero.

## 5. Pre-defined outcome conditions

Evaluate on independently sealed fresh tasks with pre-registered splits,
seeds, budgets and exclusion rules. "Advantage" must be defined per metric and
must not be inferred from a single aggregate.

- **HRL advantage (bounded, scope-specific):** on the pre-registered fresh
  test, HRL-NATIVE meets accuracy/decision-quality criteria that exceed the
  relevant matched controls (random, ablated, and—only if its own error
  permits on the specified condition—classical baselines) by the pre-registered
  margin **and** reduces false commitments / improves justified abstention or
  recovery/transfer on the specified mechanism, with matched resources and no
  graph encoding leakage favoring HRL. Because CLASSICAL-EXACT on fully
  specified graphs is expected to be an oracle for the encoded topology,
  no accuracy advantage over CLASSICAL-EXACT is expected on complete graphs;
  any claimed advantage must be explicitly restricted to a declared condition
  (e.g., incomplete/noisy public edges) and compared against an equally
  informed classical approximation baseline. Do not call equality with CLASSICAL-
  EXACT "advantage."
- **Equivalence:** HRL-NATIVE and matched classical baseline make identical
  decisions/abstentions across all pre-registered fresh instances and families
  within tolerance, with no meaningful resource/robustness difference; report
  decision responsibility as bounded by graph encoding and no measurable
  advantage.
- **HRL disadvantage:** lower correct final decisions, higher false
  commitments, lower justified abstention, worse recovery/transfer or
  materially higher cost than matched classical baseline, or failure on a
  pre-registered edge family where baseline succeeds.
- **Insufficient evidence:** any pre-registered condition cannot be evaluated
  because of missing checkpoints/artifacts, insufficient independent item
  count, integrity failure, unsealed/leaked evaluation, runtime failure beyond
  allowed failure budget, or resource/timeout budget not met. Report as
  insufficient evidence honestly; do not promote.

## 6. Integrity, controls, and stopping rules

- Same frozen checkpoints/hashes for all arms; verify before/after hashes;
  no training/weight updates; no new parameters; no external LLM; no hidden
  solver as runtime part of HRL arm.
- Same public task evidence and graph/world construction for HRL and
  classical graph baselines; exact rule checker must use only public rule
  tables/branches, never sealed labels.
- Evaluator/custodian separation: sealed tasks/keys outside learner process;
  runtime request only public branches/bindings/observations; no expected
  fields.
- Pre-register seeds, task counts, family balance, budgets, exclusions,
  primary/secondary metrics, and advantage margins before running.
- No graph modification to manufacture advantage; no hand-editing items after
  seeing results; no conversion of a failure into pass via post-hoc subset.
- Report protocol integrity separately from cognitive/decision metrics;
  report negative controls and unsupported capability separately.
- If no existing native mechanism satisfies the requirements after independent
  evidence, report that directly rather than proposing a new implementation as
  existing capability. Any future implementation/M1 work requires separate
  owner approval and a new version.
