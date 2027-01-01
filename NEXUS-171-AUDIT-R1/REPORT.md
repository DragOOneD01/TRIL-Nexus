# NEXUS-171-AUDIT-R1 — Final Report (validator remediation)

**Objective:** static source-level audit of existing TRIL-Nexus mechanisms to
identify native HRL/Frontier responsibilities suitable for independent causal
evaluation.

**Validator remediation:** `NEXUS-171-AUDIT-R1` is a child of
`NEXUS-171-AUDIT` preserving all audit content and source hashes. It fixes the
validator result-shape bug (`KeyError: 'checks'` in `_run_checks`): both
`_check_json` and `_check_required_files` now return boolean-only `checks`
mappings, and non-boolean metadata (`missing`, `parse_errors`) is excluded from
the `all(bool(value) for value in checks.values())` aggregation. No acceptance
criterion was weakened; the old audit directory and historical artifacts remain
unchanged.

## Final status (reported separately as required)

- **Audit completeness:** `COMPLETE` (static audit + experiment design only)
- **Native inference:** `NOT_RUN`
- **Training:** `NOT_RUN`
- **Independent cognitive evaluation:** `NOT_RUN`
- **M1 implementation:** `NOT_STARTED`
- **Historical mechanisms modified:** `NONE`
- **Capability promotion:** `NONE`

**Baseline:** requested revision `5334647` resolved to
`5334647cba1ce42146328754347ecf628b49901b` (commit date 2026-12-31 21:21:42
+0200; subject "NEXUS-170: Joint Educational Contract and Learner Epistemic
Autonomy"). Local `HEAD` equals this baseline; the inspected worktree was clean
(`git status --short` empty). No checkout/reset/worktree mutation or LFS
download occurred. Read-only current worktree inspection used.

## 1. Scope, method, and constraints observed

Allowed activities performed: read-only repository/AGENTS/history inspection;
AST/static call-path reading; artifact/manifest inspection; SHA-256 hashing;
audit package preparation. Prohibited activities **not** performed: native
inference, training/fine-tuning, executing historical cognitive experiments,
checkpoint modification, new cognitive modules, new learner adapters, M1
implementation, external LLM integration, sealed-exam access, task-specific
semantic repair, fabricated/simulated native results. The audit validator
(`validate_audit.py`) checks package completeness, source references, manifest
integrity and internal consistency only; it does not validate cognition.

## 2. Principal source-supported findings

1. **R12/128 structural redundancy is source-supported for the current graph
   construction.** In R12 `DiscoveryRuntime._candidate_infos`
   (`NEXUS-167R12/hypothesis_runtime.py:219-238`), anchors are verifier-matched
   experience IDs, goals are same-length experience IDs, and relations are the
   complete directed anchor clique. `LocalRelationalSelector` builds
   candidate→anchor edges plus anchor-clique edges, so `reachable_goals =
   anchors ∩ goals = anchors` and full-goal selection reduces to the verifier's
   full-coverage condition. Same pattern in NEXUS-128R1 (`selector128r1.py:
   32-173`) and NEXUS-145B (`harness145b.py:127-304`). `FrontierEvidenceSelector`
   direct-edge graph (`NEXUS-126/frontier126.py:47-148`) similarly makes exact
   reachable count = `evidence_set ∩ universe`. Full proof/assumptions and
   conditions that would break equivalence are in
   `R12_128_REDUNDANCY_ANALYSIS.md`. HRL output in these paths can change a
   commit only through prediction approximation error, not additional
   information.
2. **Academy conjunction-world verification is the strongest genuine native
   HRL decision path.** `build_academy_world` (`nexus039_frontier_core.py:
   110-154`) builds every rule branch as a world; `eval_academy_worlds`
   (71-107) declares a candidate accepted iff HRL predicts all goals reachable
   in a world; unique winner across worlds else `None`. `nexus_academy_learn.
   Evidence.build` (27-78) / `infer` (91-118) follow the same all-branch design;
   parser output is advisory and not a graph veto. HRL readout determines
   winner/abstention, but condition/branch semantics are already encoded in
   edges and exact BFS can decide the same graph. Callers in 041/065/066/067/069
   have explicit non-HRL policy fallbacks (`HRL_FRONTIER_POLICY_CLI`/`POLICY`);
   those fallbacks are not HRL.
3. **NEXUS-021R1 HRL contract planner is a second genuine decision path.**
   `nexus021r1.graph` (15-26) builds a host-catalog dependency graph;
   `Composer.paths` (28-38) predicts distances; `Composer.run` (82-99) selects
   the ready capability with minimum predicted distance in `(0, UNREACH)` with
   no symbolic path fallback in neural mode. Reused by 075R3/076R2/078/079/082/
   086R2/145B; host supplies catalog/state; exact shortest-path on the same
   graph is the matched classical baseline.
4. **Active evidence acquisition is not HRL-selected at the observation level.**
   `nexus012r6.choose` (163-176) selects probe card via expected uncertainty
   reduction/certified preference plus native learned `PremiseVerifier`;
   NEXUS-078/079 investigate and NEXUS-082 choose_probe call it. HRL 021R1
   selects the next operation (including whether to investigate/commit) and
   can rank candidate endpoints in 082, but does not select the informative
   probe identity. NEXUS-147B-1 evidence-need selection is a trivial
   intersection over derived `addresses` and acquisition content is fixed
   externally; NEXUS-086R2 HRL agenda orders candidate attempts but final
   winner selection is host verification/plan logic.
5. **Autonomous reconsideration/recovery is not demonstrated.** R12
   `observe_acquire` (491-498) records conflict but preserves the old schema;
   `retract` (562-577) is explicit. NEXUS-076R2 `Revision.run` (246-305) uses
   HRL planner to schedule recall/verify/revise/commit while mismatch detection
   and route/revision values come from native observations/verifier/rollback;
   NEXUS-075R3 recovery triggers are explicit Python conditions on goal/
   revision round/verifier failure (170-187). NEXUS-090R4 adjudication/dialogue
   inspected path has no HRL invocation.
6. **Decision responsibility vs measurable advantage:** HRL has genuine
   decision responsibility where its readout selects/abstains (Academy
   conjunction worlds; 021R1 contract scheduling; 067/065/069 gates), but no
   source evidence establishes advantage over exact BFS/classical checkers.
   R12/128 clique selection and direct-set selectors are structurally redundant
   given graph encoding; agreement with a classical baseline alone is not the
   basis for that conclusion.

## 3. Competency inventory summary

`HRL_COMPETENCY_INVENTORY.md` covers all ten requested areas with source paths,
line references, callables, inputs/provenance, checkpoints/dependencies,
outputs/downstream use and limitations. `NATIVE_CALLABLE_MAP.json` records 18
mechanism entries with signatures, decision-path fields and classifications.
`CAUSAL_DECISION_PATHS.md` traces original evidence to final outcome and names
where decisive information first becomes available for each key path.

## 4. Priority investigation answers

- **A. Active evidence acquisition:** HRL selects operations/plans (021R1
  composer; 078/079/082/145B; 086R2 ordering) and can rank candidate endpoints
  in 082, but the informative observation/probe is selected by NEXUS-012R6
  epistemic choose, not HRL. NEXUS-147B-1 evidence-need selection is trivial/
  non-causal over acquisition content. No inspected mechanism demonstrates HRL
  selecting an informative observation.
- **B. Autonomous reconsideration:** contradiction detection exists in R12 and
  native epistemic mechanisms; R12 preserves prior commitment on conflict;
  manual retraction exists; 076R2/075R3 recovery actions are explicitly
  triggered/host/native-verifier driven; HRL planner schedules operations but
  does not autonomously select recovery/replacement conclusions. 090R4 has no
  HRL in inspected adjudication path.
- **C. Compositional competency reuse:** NEXUS-021R1 composes host-declared
  capability contracts via HRL reachability; composition graph/catalog is
  external supplied representation, not inferred from free language. It is a
  genuine operation-selection responsibility within host constraints, not an
  open-ended composition generator.

## 5. Candidates and proposed experiment

`INDEPENDENT_EVALUATION_CANDIDATES.md` provides two recommended native
candidates (Academy conjunction-world verification strongest; 021R1 contract
planner second) and records R12/128 candidate-local selection as a
considered/reduced-to-redundancy baseline, with callables, minimal invocation,
dependencies, evidence, unproven aspects, task families, controls, confounds
and falsification criteria. `PROPOSED_EXPERIMENT_DESIGN.md` gives a bounded
experiment for the strongest candidate: HRL-NATIVE vs exact BFS/classical
graph/symbolic conjunction checker, random, frontier-disabled/edge-ablated and
parser-advisory controls; matched initial evidence/semantics/budgets; metrics
and pre-defined advantage/equivalence/disadvantage/insufficient-evidence
conditions. No independent exam items, hidden answers or sealed datasets were
created; René retains independent control.

## 6. Historical vs preliminary vs hypotheses (transparency)

- **Historical reported results** (artifacts inspected read-only, not rerun):
  R12R1 `R12_BOUNDED_DISCOVERY_PASSED` (`capability_result=PARTIAL`,
  `provenance_status=VERIFIED`, promotion NONE; HRL calls main 12/total 76;
  proposals 1, reachable counts [3], goal count 3; transfer/ablation/cold
  reload/controls reported); NEXUS-128 diagnostic summary; NEXUS-128R1 FAIL
  (emit TypeError before evaluation); NEXUS-128R2/R3 diagnostics with
  arms-match/stage gates (R2 action query gate false; R3 true), all promotion
  NONE; NEXUS-021R1 historical project-context composition pass reported.
- **Preliminary external findings** (René's reported unpublished investigation,
  not independently reproduced/published; treated as preliminary): R12
  acquisition/transfer/cold reload; contradiction without autonomous revision;
  16 matched probes compatibility-only vs HRL identical; 256 abstract oracle
  checks and two held-out real Frontier controls; four Academy conjunction
  outcomes matching classical/BFS. Our independent source audit supports the
  R12/128 clique equivalence structurally, but no external reproducers were run.
- **Untested hypotheses:** benefit on richer/noisy/incomplete relation graphs;
  neural approximation/calibration advantage on larger graphs; operation
  planner recovery/cost advantage; all explicitly separated from findings.
- **Unsupported capabilities:** HRL active probe selection; autonomous
  conflict revision; general linguistic/semantic interpretation; HRL
  superiority over exact BFS; general learning/M1. Checkpoints frozen; no
  capability promotion.

## 7. Deliverables and validation handoff

Deliverables in `NEXUS-171-AUDIT/`: `README.md`, `REPORT.md`,
`HRL_COMPETENCY_INVENTORY.md`, `NATIVE_CALLABLE_MAP.json`,
`CAUSAL_DECISION_PATHS.md`, `R12_128_REDUNDANCY_ANALYSIS.md`,
`INDEPENDENT_EVALUATION_CANDIDATES.md`, `PROPOSED_EXPERIMENT_DESIGN.md`,
`SOURCE_MANIFEST.json`, `RENE_RESEARCH_BRIEF.md`, `validate_audit.py`.

Audit validation only checks deliverable completeness, source references,
manifest hashes and internal consistency. It is **not** cognitive validation.
Run locally (single line):

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-171-AUDIT-R1\validate_audit.py --out .\NEXUS-171-AUDIT-R1\runs\audit-validation-v1
```

If the output folder exists, use `runs\audit-validation-v2`. Output is written
in a fresh versioned run directory. No automatic commit/push; stop after audit
and await owner review before any further implementation or cognitive
experiment.
