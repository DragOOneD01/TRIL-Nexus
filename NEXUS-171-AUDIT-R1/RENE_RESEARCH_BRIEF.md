# Research Brief for René — Native HRL Causal Responsibility Audit

**Audit:** `NEXUS-171-AUDIT` · **Baseline commit:** `5334647cba1ce42146328754347ecf628b49901b` (local HEAD, clean worktree; read-only static audit). **No native inference, training, historical experiment execution, M1 implementation or independent cognitive evaluation was run.** `promotion=NONE`.

## Verified source-level findings

1. **HRL Frontier is a frozen neural reachability service.** `nexus039_frontier_core.FrozenFrontierEngine` loads the frozen NEXUS-007/005R7/006/008 models and exposes `distances` (nexus039_frontier_core.py:43-69) and `eval_academy_worlds` (71-107); `build_academy_world` (110-154) constructs `candidate -> branch -> binding` worlds. No HRL weights are updated; `nexus009.load_models` checks checkpoint hashes.
2. **R12/128 selection path is structurally redundant under its current graph construction.** In R12 `DiscoveryRuntime._candidate_infos` (NEXUS-167R12/hypothesis_runtime.py:219-238), anchors are verifier-matched experience IDs, goals are same-length experience IDs (anchors ⊆ goals), and relations are the complete directed anchor clique. `LocalRelationalSelector.evaluate_candidate` (NEXUS-128/relational128.py:67-126) builds candidate→anchor edges plus anchor-clique edges; hence `reachable_goals = anchors ∩ goals = anchors` and `count == goal_count` iff anchors = goals — the verifier's own full-coverage condition. The same clique/full-goal pattern appears in NEXUS-128R1 (`selector128r1.py:32-173`) and NEXUS-145B (`harness145b.py:127-304`). HRL adds no decision-relevant information in this graph; it can change a commit only through prediction approximation error.
3. **`FrontierEvidenceSelector` direct-edge graph** (NEXUS-126/frontier126.py:47-148) adds candidate→goal edges iff goal is in that candidate's evidence set, so exact reachable count = `evidence_set ∩ universe`. NEXUS-147B-1 `select_evidence_need` (evidence_planning147b.py:17-31) uses this on trivial derived address sets; the harness adds predeclared evidence regardless of selected need.
4. **Academy conjunction-world verification is the strongest genuine decision-responsibility path.** `nexus_academy_learn.Evidence.build` (27-78) builds every rule branch as a world without pre-selecting the applicable branch; `infer` (91-118) requires HRL distances of 2 for all goals of some branch and selects the unique winner else abstains; parser output is recorded but is not a graph veto. Generic `eval_academy_worlds` declares a candidate accepted iff HRL predicts every goal reachable in a world; unique winner across worlds else `None`. Python encodes branch output and condition-node equality into edges, but does not pre-filter condition-mismatched branches or precompute the winner. Callers include NEXUS-041/065/066/067/069; their policy-CLI fallbacks are deterministic equality checks and are not HRL.
5. **NEXUS-021R1 HRL contract planning is a second genuine operation-selection path.** `nexus021r1.graph` (15-26) builds a host-catalog dependency graph; `Composer.paths` (28-38) predicts distances; `Composer.run` (82-99) selects the ready capability with minimum predicted distance in `(0, UNREACH)` with no symbolic path fallback. Reused by 075R3/076R2/078/079/082/086R2/145B. Host supplies catalog/state; exact BFS on the same graph is a matched classical baseline.
6. **Active observation choice is not HRL.** `nexus012r6.choose` (163-176) selects the probe using expected uncertainty reduction/certified preference and a native learned `PremiseVerifier`; NEXUS-078/079 `investigate` and NEXUS-082 `choose_probe` call it. HRL 021R1 selects the next operation (e.g., whether to run investigate/commit) and can rank candidate endpoints in NEXUS-082, but does not choose the informative observation identity. NEXUS-147B-1 evidence-need selection is effectively a trivial intersection label.
7. **Autonomous reconsideration is not demonstrated.** R12 `observe_acquire` detects conflict but records conflict and returns without revising the existing schema (lines 491-498); `retract` is explicit caller action. NEXUS-076R2 `Revision.run` (246-305) schedules recall/verify/revise/commit via HRL planner, while mismatch detection and route/revision values come from observations and native verifier/rollback (`feedback_route`, 169-237). NEXUS-075R3 triggers reconsideration/alternate competence by explicit Python conditions on verifier failure/revision round (170-187). NEXUS-090R4 adjudication/dialogue has no HRL invocation in the inspected path.
8. **NEXUS-086R2** uses HRL only to order executable candidate attempts; final winner selection is host verification/plan logic. NEXUS-065/066/067/069 rule-world gates reproduce fixed conjunction truth tables over host-precomputed flags/bindings.

## Historical reported results (not re-executed by this audit)

- **NEXUS-167R12R1** historical `summary.json`/`REPORT.md`: status `R12_BOUNDED_DISCOVERY_PASSED`, capability `PARTIAL`, provenance `VERIFIED`, protocol gates all true, promotion `NONE`; HRL calls main 12 / total 76; primary/paraphrase discovery had `generator_proposals=1`, selector `reachable_counts=[3]`, `goal_count=3`, selected unique; transfer/paraphrase/unknown/retraction/insufficient/ cold-reload/control gates reported true (control baseline selection-only full accuracy confirmed selection is not sole difficulty). No audit rerun.
- **NEXUS-128 / 128R1 / 128R2 / 128R3:** NEXUS-128 diagnostic summary exists; NEXUS-128R1 summary is `FAIL` due an `emit` TypeError before evaluation; R2/R3 diagnostic summaries report arms match/all stage gates (R2 `action_queries_ok=False`, R3 `True`), promotion `NONE`. These are bounded diagnostics, not promotion of a general learner.
- **NEXUS-021R1** project context records `BOUNDED_NATIVE_COMPOSITION_PASS` (32/32 bounded exam, 8 recoveries; source/doc context only, not rerun).

## Preliminary external findings (René's reported investigation; not independently reproduced here)

- R12 acquisition/transfer/cold reload; contradiction detection without autonomous revision.
- 16 matched probes: compatibility-only selector vs frozen HRL selector identical outcomes.
- Agreement on 256 abstract oracle checks and two held-out real Frontier controls.
- Four tested Academy conjunction-world outcomes matching classical verification and exact BFS.
- An unpublished structural-equivalence hypothesis for R12/128. **Our independent source audit supports the R12/128 clique-graph equivalence as summarized above**, but the external reports/reproducers are not published/executed here; treat empirical parts as preliminary.

## Untested hypotheses (do not treat as findings)

- HRL may help on richer/incomplete/noisy public relation graphs (e.g., NEXUS-128 `build_local_graph` with public behavior relations) if exact BFS lacks the same graph; not tested, and any advantage must be compared against exact BFS on the identical graph.
- Neural reachability might generalize/calibrate better on larger graphs or partial edge information; graph capacity is 16 in current helpers.
- HRL operation planning (021R1) might provide recovery/cost advantage over exact shortest-path on fresh capability catalogs; historical source exists, independent advantage untested.
- Passive HRL graph readout might have calibrated abstention under edge perturbations; untested.

## Unsupported capabilities / limits

- No HRL active observation/information-gain selection demonstrated; 012R6 handles probe choice.
- No autonomous contradiction revision demonstrated (R12 preserves old commitment; manual retract; 076/075 recovery triggers explicit).
- No general linguistic/semantic interpretation by HRL; host/native models supply graphs/catalogs/bindings; parser is advisory, never a veto.
- No evidence here that HRL is superior to exact classical BFS/verification; decision responsibility (where present) is distinct from measurable comparative advantage.
- No general grammar/real-world semantics/M1/ongoing learning claim; checkpoints frozen.

## Recommended next investigation

1. Run an independent, bounded, evaluator-controlled experiment on **Candidate 1 (Academy conjunction-world verification)**: fresh opaque multi-branch conjunction tasks with wildcards/distractors/ambiguity; compare HRL-NATIVE vs exact BFS/classical graph reachability vs direct symbolic conjunction checker vs random/frontier-disabled/edge-ablated controls, matched resources and sealed evaluator-owned items. Predefine advantage/equivalence/disadvantage/insufficient-evidence criteria in `PROPOSED_EXPERIMENT_DESIGN.md`; do not modify graph construction to create advantage.
2. If Candidate 1 shows only classical equivalence, record bounded decision responsibility with no measurable advantage and move to Candidate 2 (**021R1 contract planner**) with independent capability-catalog tasks and exact shortest-path/random/fixed-order controls.
3. Treat R12/128 clique selection as a **redundancy/equivalence control**, not an advantage candidate; only test richer relation graphs as a separate encoding-change question with identical BFS baselines.
4. Any new mechanism/M1 implementation requires separate owner approval and a new version; this audit stops at static findings and experiment design.

**Core finding:** investigate where HRL genuinely changes a decision, not whether it can be made to look superior. For sharing with René; audit validation is package consistency only, not cognitive validation.
