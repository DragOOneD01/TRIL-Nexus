# NEXUS-171-AUDIT — Causal Decision Paths

**Baseline:** `5334647cba1ce42146328754347ecf628b49901b`. Static source audit
only; no native execution, inference, training or examination. Line references
are to the baseline working tree. The question for every path is: **where does
the decisive information first become available, and which mechanism actually
resolves the decision?**

## Path 1 — R12 bounded discovery and schema commitment

**Original evidence → outcome.**
Public teaching experiences contain `tokens`, `before`, `after` inventories
(`NEXUS-167R12/hypothesis_runtime.py`). `extract_delta` (32-62) derives exactly
one losing entity/object/quantity and one gaining entity/object/quantity.
`HypothesisGenerator.generate` (92-152) enumerates role-position assignments
that are consistent with all valid experiences of each length and records
open-token skeleton. `ObservableVerifier.verify` (155-180) independently
replays each generated hypothesis on each experience; it returns
`status='verified'` only when there are no failures and anchors exist, with
`anchors` = IDs of matching experiences. `DiscoveryRuntime.discover` (314-353)
generates proposals, verifies each, then calls `_select_and_commit` (240-312).
`_candidate_infos` (219-238) groups candidates by length, sets
`goals = [exp id for exp with that token length]`, `anchors = verification.
anchors`, and `relations` = all directed pairs among anchors. The owner
`run.py` passes `hrl_select` (658-672), which wraps
`LocalRelationalSelector.select` (NEXUS-128/relational128.py:128-158) around
`FrozenFrontierEngine.distances` (nexus039_frontier_core.py:43-69). The
selector builds per-candidate graphs (relational128:67-126) with
candidate→anchor edges and anchor-clique edges, queries HRL distances
candidate→goal, counts distances outside `UNREACH/ABSTAIN` and `>0`; `_select_
and_commit` retains candidates with count equal to `goal_count`; exactly one
commits schema; multiple → `compatible_set`; none → `inconsistent`.

**Decisive information first available.** `ObservableVerifier.verify` computes
the exact set of matching experiences (`anchors`) and failures. For every
same-length goal, the candidate's hypothesis has already been checked against
that observation. `HypothesisGenerator` has already filtered out hypotheses
inconsistent with the valid experiences. The HRL graph adds no new observation,
no additional relation beyond a complete clique among anchors, and no
cross-candidate information.

**Who resolves the decision.** Source-supported: for the R12 `_candidate_infos`
graph, reachable goals = `anchors ∩ goals = anchors` (proof in
`R12_128_REDUNDANCY_ANALYSIS.md`). Thus HRL reachable count equals `|anchors|`;
`count == goal_count` iff `anchors == goals`; that is the verifier's own
full-coverage condition. The decisive compatibility decision is resolved by
the verifier/graph-encoded anchors; HRL reproduces the count. HRL can change
the final decision only through prediction approximation error (e.g., if the
neural model predicts a reachable pair as unreachable), not through additional
semantic information. Historical R12R1 run had only one proposal per stage
(`proposals_count=1`, `reachable_counts=[3]`, `goal_count=3`), making the
selection even more degenerate (historical reported, not rerun).

**Next action / persistent knowledge.** HRL selection can authorize committing
a schema to `runtime.schemas` (persistent in journal and cold-reloadable); no
HRL weights change. `observe_acquire` conflict records a conflict and preserves
the old schema (491-498); `retract` is explicit caller action (562-577). No
active observation-choice loop exists in R12: caller supplies observations.

**Classification:** `POTENTIALLY_REDUNDANT_VERIFICATION` for the selector;
`PARTIAL_OR_UNSUPPORTED` for autonomous reconsideration/recovery.

## Path 2 — NEXUS-128R1/145B progressive category hypothesis selection

**Original evidence → outcome.** `NEXUS-128R1/selector128r1.py:32-173` runs
`evaluate_candidate` attempts for each candidate role surface on every public
observation; `matched_ids` become `anchors`; `goals` = all observation IDs;
`relations` = complete directed anchor clique (lines 71-77); selector returns
reachable counts; `full_indices` require count == goal count; compatible
effects/surfaces grouped; `all_match` is also computed directly at lines 87-88.
`NEXUS-145B/harness145b.py:127-177` builds the same anchors/goals/complete
clique from native/model verification attempts; `select_reconcile_categories`
(180-304) uses the same reachable-count readout; `run_hrl_loop_stage`
(318-392) separately uses `nexus021r1.graph`/`Composer.paths` to choose among
loop contracts.

**Decisive information.** `evaluate_candidate`/`_candidate_structure_and_native`
produce per-observation match outcomes before selector; anchors ⊆ goals and
relations are clique, so reachable count = `anchors` and full-goal means all
observations matched. Again HRL adds no info beyond upstream attempt matches.
Historical NEXUS-128R2/R3 diagnostic summaries report `arms_match_all=True`;
NEXUS-128R1 summary is `FAIL` due an `emit` TypeError before evaluation (not a
cognitive result); none is promoted. The external 16 matched probes finding
(compatibility-only vs HRL identical) is consistent but preliminary.

**Classification:** `POTENTIALLY_REDUNDANT_VERIFICATION` for selection (source
supported); loop planner `NATIVE_DECISION_WITH_UPSTREAM_CONSTRAINTS` but only
schedules fixed operations; no HRL observation selection.

## Path 3 — Academy conjunction-world verification

**Original evidence → outcome.** `nexus_academy_learn.Evidence.build` (27-78)
builds every rule branch as an independent world: options are public candidate
values; each branch creates `candidate → branch` edges only for options whose
value set contains the branch output mapping key (lines 63-66), and
`branch → condition node` edges for observed bindings; a branch key absent from
`when` uses the observed value as wildcard (`cond = b['when'].get(k, v)`,
lines 68-69); goals are condition nodes for observed bindings (line 70). All
branches/options are passed; Python does not select the applicable branch or
compute the answer (comments 48-51). `infer` (91-118) asks frozen HRL for
distances from each candidate to each goal in every branch world; parser
mismatch is recorded but the graph edges remain independent and no parser veto
applies (101-105). Readout: `known` requires every prediction in `(2,16)`;
winner is the unique candidate having at least one branch where all goal
distances equal 2; otherwise `HLR_ABSTAIN`.

Generic `nexus039_frontier_core.build_academy_world` (110-154) and
`eval_academy_worlds` (71-107) implement the same pattern: each world tests all
goals for a candidate; candidates reaching every goal in a world are winners
across worlds; unique winner returned, otherwise `None`. Callers
`nexus065_skill_acquisition.py:338-354` (PROMOTE/REJECT),
`nexus066_causal_logic.py:166-177` (Modus Tollens),
`nexus067_frontier_selector.py:246-321` (competence activation/skip),
`nexus069_general_causal.py:238-261` (deduction status), and
`nexus041_category_frontier.py:77-105` (category disjunction) use the neural
frontier path when a real `FrozenFrontierEngine` is supplied. Several have an
explicit non-HRL deterministic fallback (`HRL_FRONTIER_POLICY_CLI`/`POLICY`)
that must not be counted as HRL.

**Decisive information first available.** The condition/output equality is
already encoded in edge placement by Python (candidate→branch membership;
branch→condition node chosen by `branch_when.get`). However, Python does not
precompute or filter the winning option: it builds worlds for every branch and
the HRL predicted distances determine whether a candidate reaches all goals in
some world and therefore wins or abstains. The first decision-level selector is
the HRL all-goals readout.

**Who resolves and what HRL changes.** HRL output directly determines the
winner/abstention; a wrong distance can change the final answer or cause
abstention. This is genuine decision responsibility within graph-encoded
constraints (`NATIVE_DECISION_WITH_UPSTREAM_CONSTRAINTS`). It is not semantic
interpretation of unencoded text: the graph construction already fixes the
rule conditions/bindings, and exact BFS/classical reachability on the same graph
would decide the same. The only inspected historical evidence quoted by the
task is René's preliminary report of four tested outcomes matching classical
verification and exact BFS; that is preliminary external, not independently
reproduced here. No persistent knowledge update is intrinsic to
`eval_academy_worlds`; callers may use verdicts for skill promotion/activation.

**Classification:** `NATIVE_DECISION_WITH_UPSTREAM_CONSTRAINTS` (strongest
genuine HRL decision path); graph builder `SYMBOLIC_ORCHESTRATION_ONLY`;
fallback policy modes `SYMBOLIC_ORCHESTRATION_ONLY`.

## Path 4 — HRL contract composition / scheduling (NEXUS-021R1 and reuse)

**Original evidence → outcome.** `nexus021r1.graph(catalog,state,failed,goal,
seed)` (15-26) takes a host catalog `(name, required_fields, produced_field)`,
filters out failed capabilities and already-produced outputs, creates a
permuted symbol graph with `root -> all`, `capability -> target` if its output
equals goal, and `producer -> consumer` if its output is a required input for
another not-yet-satisfied capability. `Composer.paths` (28-38) asks frozen
R7/R006 for predicted distances from each ready capability to goal. In
`Composer.run` (82-99), neural mode selects the ready capability with minimum
predicted distance in `(0, UNREACH)`; no symbolic path fallback. Executing a
capability can add state fields or block (failed set), causing replanning.

**Reuse.** `nexus075r3_core._solve_single_objective` (92-250) uses this to
schedule trunk contracts toward candidate goals and around verification
recovery; `nexus076r2.Revision.run` (246-305) schedules
recall→verify→revise→commit; `NEXUS-078/native.py:160-206` schedules
recall/predict/investigate/trial/commit; `NEXUS-082/native082.py:195-215`
schedules observe/assess/revise/predict/retain; `NEXUS-086R2/runtime086r2.py:
56-68` orders executable candidates; `NEXUS-145B/harness145b.py:318-392`
schedules generate/retrieve/verify/select.

**Decisive information.** Host supplies catalog, state, goal, and capability
semantics; graph construction encodes prerequisites/dependency topology.
HRL predicts which ready capability is reachable to goal and its distance; the
host picks min predicted distance. The host does not precompute the selected
capability, so HRL output can change the next operation/action; but any exact
shortest-path/DAG solver on the same graph would compute the same ordering.
The graph still encodes the complete host-supplied contract semantics; HRL does
not invent capabilities or interpret free language.

**Who resolves and scope.** Genuine operation-selection responsibility
(`NATIVE_DECISION_WITH_UPSTREAM_CONSTRAINTS`). In `NEXUS-086R2`, final
interpretation winner is chosen by host verification/plan consistency after
execution, so HRL agenda ordering is `SYMBOLIC_ORCHESTRATION_ONLY` for the final
answer. In `NEXUS-075R3`, recovery trigger `reconsider_representation` vs
`try_alternate_competence` is an explicit Python condition on goal/revision
round/verifier failure (lines 170-187); HRL only schedules contracts within
rounds. In `NEXUS-076R2`, `verify/revise` values come from native observations
and feedback route; HRL schedules whether/when revise runs.

**Classification:** `NATIVE_DECISION_WITH_UPSTREAM_CONSTRAINTS` for the
planner/operation selection; `SYMBOLIC_ORCHESTRATION_ONLY` for fixed
readout/fallback pieces and 086R2 final selection.

## Path 5 — Active evidence acquisition and observation choice

**NEXUS-078/079.** `Engine.investigate` (`NEXUS-078/native.py:108-144`;
`NEXUS-079/address.py:141-159`) builds an 8-world epistemic model from native
predictions and observed outcomes; `epistemic.allowed` filters compatible
worlds, `epistemic.neural` (frozen NEXUS-012R6 `PremiseVerifier`) gives weights,
`epistemic.consensus` produces decision if unique; `epistemic.choose` selects
the next card based on expected entropy reduction with certified-card
preference (`nexus012r6.py:163-176`). The public query callback returns the
observed value only after selection. The engine's operation loop uses
`nexus021r1` HRL planning to choose the next catalog operation; `investigate`
is one available operation.

**NEXUS-082.** `Researcher.choose_probe` (`native082.py:217-224`) delegates to
`epistemic.choose` (except fixed/random control arms). `dispatch` (195-215)
uses `nexus021r1.graph`/`Composer.paths` to choose next research contract
(including observe/assess/revise/predict/retain). `rank_atoms`/`propose`
(97-174) use HRL distances via `core.composer.paths` and model/VM-derived
candidates to rank hypotheses; the injected model/harness supplies candidate
atoms and budget.

**NEXUS-147B-1.** `derive_*` functions construct two candidate evidence needs;
`select_evidence_need` calls `FrontierEvidenceSelector.evaluate` on
`addresses` sets; one candidate has `['resolve_*']`, the other `[]`, so the
selection is a trivial intersection label. Harness functions record
`selected_need_kind` and then add the predeclared supplied facts/definitions
unconditionally (`harness147b.py:93-107`, 222-227, 273-280). HRL does not
choose which real observation to acquire.

**Decisive information first available.** Probe identity/information gain is
decided in `nexus012r6.choose` (native neural/classical epistemic decision, not
HRL). Operation eligibility/next operation is decided in HRL plan readout over
host catalog graph. The actual observation value is revealed by the
environment after selection. There is no evidence in inspected source that HRL
chooses an informative observation; its influence is at the operation-scheduling
level (whether to run `investigate`/`observe`, commit, etc.).

**Classification:** 012R6 probe selection `NATIVE_DECISION_RESPONSIBILITY`
(non-HRL native); HRL operation planner
`NATIVE_DECISION_WITH_UPSTREAM_CONSTRAINTS`; NEXUS-147B-1 evidence-need
selection `SYMBOLIC_ORCHESTRATION_ONLY`.

## Path 6 — Contradiction, reconsideration, and recovery

**R12.** `observe_acquire` (461-560): for an existing matching schema where
observed delta conflicts, it appends a `conflicts` record and returns
`status='conflict'` while leaving `self.schemas` untouched (491-498). No new
hypothesis is generated/verified/committed in that branch. `retract` (562-577)
deletes one matched schema only when called explicitly. Thus contradiction
detection yes; autonomous reconsideration/revision no.

**NEXUS-076R2.** `WitnessMemory.recall` (122-137) detects multiple values or
quarantined conflicts; `Revision.run` (246-305) invokes HRL planner for
`recall/verify/revise/commit`; `verify` computes mismatches between E1 proposal
and recalled values (270-274); `revise` uses `make_route`/`feedback_route`
(169-237) over a controlled native R6/verifier route and rejects/accepts based
on native verifier scores and edge support; `commit` constructs decision only
from verified revised fields/VM. HRL planner chooses contract sequence; actual
route/revision values are native non-HRL/model/verifier outcomes, and
`feedback` flag/perturbation is an explicit experimental control.

**NEXUS-075R3.** `_solve_single_objective` (92-250) uses HRL to schedule
contracts; when verifier fails on `formal_world_answer` in round 0 it explicitly
breaks to round 1 (`action='reconsider_representation'`, lines 170-187); other
verification failures blacklist the capability and try another
(`try_alternate_competence`). Recovery path policy is explicit host logic.

**NEXUS-090R4.** `adjudicate_r4` (29-82) checks operation/world delta,
protected bindings, independent occurrences/scoped evidence; `acquire_turn`
(112-211) applies dialogue/evidence updates. No HRL import/call in the
inspected path; this is native/lexical/verifier orchestration.

**Classification:** R12 contradiction detection/reconsideration
`PARTIAL_OR_UNSUPPORTED` (no autonomous revision; manual retract); 076R2/075R3
HRL planner `NATIVE_DECISION_WITH_UPSTREAM_CONSTRAINTS` for scheduling only;
actual recovery/revision mechanism is native non-HRL/verifier and host rules.

## Path 7 — Causal/deductive and competence gates

`nexus067_frontier_selector.FrontierCompetenceSelector.select` (246-321) builds
ACTIVATE and SKIP worlds per competence from public `signals` sliced to
preconditions; when a real frontier is available it calls
`eval_academy_worlds`; otherwise deterministic equality check in policy mode.
`nexus065_skill_acquisition.hrl_frontier_verify_promotion` (338-354) maps
bindings to PROMOTE/REJECT via rule worlds, with deterministic policy fallback.
`nexus069_general_causal._hrl_verify_deduction` (238-261) maps precomputed
refuted/proven booleans to REFUTED/PROVEN_FAULTY/POSSIBLE via rule worlds, with
deterministic fallback. `nexus041_category_frontier.try_verify_necessity`
(77-105) classifies public item/goal text with a separate model/verifier then
calls `eval_academy_worlds` for category disjunction.

**Decisive information:** flags/bindings/classification are computed upstream;
the conjunction truth table is encoded into graph worlds. HRL can change final
status only via prediction error relative to the fixed truth-table/equality
fallback; fallback modes are explicitly symbolic. Classification:
`POTENTIALLY_REDUNDANT_VERIFICATION` / `SYMBOLIC_ORCHESTRATION_ONLY` for
host-computed gates; Academy conjunction contains genuine HRL readout but no
additional semantic information beyond graph encoding.

## Cross-path conclusion

- **Source-supported:** HRL Frontier is a real frozen neural reachability
  service used across the repository; its output can affect outcomes wherever
  callers read distances into decisions (notably 021R1 operation planning and
  Academy conjunction verdicts). In R12/128R1/145B selection and direct
  evidence-set selectors, graph construction makes exact reachability equal an
  upstream set intersection/verifier match, so no additional decision-relevant
  information reaches HRL.
- **Not demonstrated:** HRL selecting the informative probe/observation
  (012R6 chooses it); autonomous contradiction revision (R12 preserves old
  commitment; retract manual); HRL-driven recovery policy (076/075 trigger
  rules explicit); general semantic interpretation (graphs/catalogs supplied by
  host/native models).
- **Hypotheses for future testing (not claims):** richer public relation graphs
  (e.g., NEXUS-128 `build_local_graph` rather than anchor clique) could make
  reachability depend on multi-hop public constraints; that would be a graph
  encoding change and must be evaluated separately against exact BFS, not
  manufactured as HRL advantage.
