# Existing Cognitive Competency Inventory

**Audit:** NEXUS-173-A  
**Baseline:** `5334647cba1ce42146328754347ecf628b49901b` (frozen native baseline)  
**Contract:** `NEXUS-170-DESIGN-B-R2R2-R1` @ `8b16ca157218c6e1a5d3c593f5cf97f295e971a1`  
**Method:** static source inspection only. `NEXUS-171-AUDIT-R1` was used as a starting map, then relevant source files were independently read to verify entry points, line ranges, inputs/outputs, checkpoint dependencies and limitations. No Python/script/model was executed; historical reports and published evaluator phases are labeled as external/historical evidence, not runtime reproduction.

## 1. Summary map

| Requested area | Existing native mechanism(s) | What exists | What is missing / bounded |
|---|---|---|---|
| Hypothesis generation | R12 `HypothesisGenerator.generate` (`NEXUS-167R12/hypothesis_runtime.py:92-152`); E1 proposals in `nexus076r2.propose` (`74-103`) | Positional role hypotheses over declared before/after delta primitives; bounded E1 proposal alternatives in reconsideration experiment | No general grammar/semantic hypothesis generator; no conflict-triggered generation in current M1-R2 |
| Contradiction detection | R12 `observe_acquire` (`461-560`); S/Tier4 `acquire` (`semantic_runtime.py:32-58`, `tier4_runtime.py:27-52`); L/W/P/C `acquire/learn*`; `nexus012r6` compatibility/consensus | Detects and records conflicts, fails closed/abstains | Detection does not revise/retract; R12 records conflict and preserves old schema; S/Tier4 conflicts preserve existing entry |
| Epistemic memory | `nexus010.Journal/Index` (`41-81`); component journals; `nexus076r2.WitnessMemory` (`106-137`); M1 `NativeLearner.journals/content_projection` (`143-191`) | Append-only/versioned journals, retrieval, persisted provenance, content-only state digest | Memory retrieval does not decide truth/revision; no general truth-maintenance graph in baseline; M1 lifecycle continuation gaps |
| Evidence acquisition | `NEXUS-078/native.Engine.investigate/acquire` (`108-144,160-206`); `nexus012r6.choose` (`163-176`); HRL contract planner (`nexus021r1.Composer`) | Probe choice by epistemic utility; HRL schedules operation/catalog; public query callback | No HRL-selected informative observation; bounded 8-world/card model; host query callback supplies observations; not wired into M1 raw language |
| Evidence verification | R12 `ObservableVerifier.verify` (`155-180`); `nexus009.verify` (`140-150`); S `verify_claim` / compose (`semantic_runtime.py:209-300+`); `nexus075r3_core` verifier audit | Replays hypotheses on public observations; native neural typed-trace verify; semantic claim verification | Bounded domains; no general semantic truth verification; verification alone does not choose how to revise |
| Commitment formation | R12 `DiscoveryRuntime._select_and_commit`/`discover` (`240-353`); R12 `observe_acquire` acquisition (`540-560`); `nexus076r2.Revision.run` commit phase (`240-305`); S/Tier4 lexicon acquire | Commits schemas/entries after verification/selection; records provenance | No conflict-triggered reconsideration of committed schema; R12 preserves existing schema on conflicting same-key proposal |
| Commitment retraction | R12 `DiscoveryRuntime.retract` (`562-577`); S/Tier4 `retract` (`semantic_runtime.py:69-78`, `tier4_runtime.py:63-72`) | Explicit native retraction removes commitment and records retraction provenance | Manual only; no automatic invocation in M1-R2; L/W/P/C do not have retract methods; no belief-strength/alternative policy |
| Error detection | R12 `observe_acquire` conflict/no_commitment; verifier mismatch in `nexus076r2.Revision.run` verify (`270-274`); `nexus075r3_core` verifier failure (`159-187`); `nexus090r4` competing/uncertain handling (`112-210`) | Detects mismatch/conflict/insufficient evidence in bounded domains | Different mechanisms not unified; R12 conflict is not an error signal to a revision policy |
| Error recovery | R12 `retract` (manual); `nexus009.repair` (`168-195`), `feedback_route` (`nexus076r2.py:169-237`), `nexus075r3_core` alternate representation/competence rounds (`92-250`); M1-R2 reload no-partial-restore (`732-868`) | Native repair/rollback/replanning in bounded typed/observational domains; fail-closed snapshot reload | No general active recovery from contradictory R12 commitment; triggers in historical mechanisms are explicit Python conditions; no new native reconsideration policy |
| Reconsideration | `nexus076r2.Revision.run` (`240-305`); `nexus075r3_core._solve_single_objective` (`92-250`); `nexus090r4` adjudication/clarification (`29-210`); M1-R2 only records conflicts | Bounded reconsideration exists in older/historical synthetic domains; M1-R2 declares autonomous reconsideration unsupported | Conflict-triggered, evidence-weighted, alternative-evaluating reconsideration is absent from current R12/M1 chain; conflict recording is not resolution |
| Alternative hypothesis evaluation | R12 generator + verifier + `LocalRelationalSelector`/HRL (`discover`, `_candidate_infos`, `_select_and_commit`); E1 proposals (`nexus076r2.propose`); `nexus012r6.bayes/neural/trajectory`; Academy worlds (`eval_academy_worlds`) | Generates/verifies/scores bounded alternatives; HRL can select over encoded candidate/evidence graphs | Evaluator must isolate causal contribution; R12 complete-anchor clique can be structurally redundant; no automatic alternative re-evaluation on conflict in feedback path |
| HRL/Frontier decision-making | `nexus039_frontier_core.FrozenFrontierEngine.distances/eval_academy_worlds`; `nexus021r1.Composer`; `NEXUS-126/frontier126.py`, `NEXUS-128/relational128.py`; R12 selector | Frozen neural reachability/selection over caller-built graphs; strong genuine decision responsibility in Academy worlds/contract planning (per NEXUS-171 static audit) | Not a belief-revision policy; graph capacity 16; host supplies catalog/semantics; no training; exact classical/BFS baseline matches graph reachability; HRL superiority unestablished |
| Persistent memory and dependency tracking | component journals (`L/W/P/C/S/TIER4/R12`); `nexus010`; M1-R2 save/load manifest; `SOURCE_MANIFEST`/baseline hashes; snapshot inventories (`EXPECTED_SNAPSHOT_FILES`) | Journals persist schemas/lexicons/conflicts/retractions; content-only state digest; per-file SHA-256 save/reload verification | No continuation record/session-change support in M1-R2; no general provenance truth-maintenance graph across arbitrary records; M1 mutable manifest projection incomplete |

## 2. Detailed mechanisms

### 2.1 Hypothesis generation

- **Source:** `NEXUS-167R12/hypothesis_runtime.py`.
- **Entry points/lines:** `extract_delta` 32-62; `apply_hypothesis` 65-91; `HypothesisGenerator.generate` 92-152.
- **Inputs:** public experiences with `tokens` and `before`/`after` inventories; declared delta primitives (`lose`, `gain`, `object`, `quantity`); role list `ROLES`.
- **Outputs:** proposal records with positional role hypotheses, open-token skeleton, roles/open positions, generator counts; no grammar table/lexeme table in generator.
- **Checkpoint dependencies:** none in R12 generator.
- **Validation evidence:** historical R12R1 report/summary reports bounded discovery pass (capability `PARTIAL`, promotion `NONE`), not rerun here; published Phase-22/23 evaluator results report native R12 acquisition/recombination on public dev fixtures, externally reported.
- **Limitations:** synthetic positional mini-world; no general grammar/language induction; only before/after delta primitives; does not automatically generate alternatives on conflict feedback.
- **Reusability:** HIGH for a new native reconsideration experiment as candidate generator over retained+corrective public experiences.

### 2.2 Contradiction detection

- **R12:** `DiscoveryRuntime.observe_acquire` (`NEXUS-167R12/hypothesis_runtime.py:461-560`). For an existing matching schema, it computes expected delta from roles and applies the schema; if no consistent signature it appends an `observation_conflict` dict to `self.conflicts` and returns `status='conflict'` **without modifying `self.schemas`** (491-498). A schema-key conflict path returns `schema_key_conflict` (540-543). `_select_and_commit` also records `conflicting_schema` and preserves existing schema when roles differ (291-299).
- **Stage S/Tier4:** `SemanticLexicon.acquire` (`NEXUS-167R9/semantic_runtime.py:32-58`) and `Tier4SemanticLexicon.acquire` (`NEXUS-167R11T4/tier4_runtime.py:27-52`) append a conflict record and return `conflict`, preserving existing bound entry.
- **Stage L/W/P/C:** `LetterConceptSpace.acquire` (`NEXUS-167R5/letter_runtime.py:36-56`), `WordConceptMemory.learn` (`NEXUS-167R6/word_runtime.py:51-77`), `PhraseConceptRuntime.learn_phrase` (`NEXUS-167R7/phrase_runtime.py:64-99`), `StructureConceptRuntime.learn_structure` (`NEXUS-167R8/structure_runtime.py:260-292`) record conflicts and fail closed/preserve existing entry.
- **Epistemic abstention:** `nexus012r6.allowed/bayes/neural/consensus/trajectory` (`136-194`) filters or abstains under contradictory certified evidence/uncertainty in the bounded 8-world model.
- **Interpretation:** contradiction detection exists; conflict resolution is not implied by recording a conflict.

### 2.3 Epistemic memory

- **Source:** `nexus010.py` `Record` (`33-40`), `Journal` (`41-60`), `Index` (`61-81`), `KeyFactory` (`83-90`).
- **Inputs/outputs:** append-only record fields (id, revision, key, typed payload, graph, deleted flag); retrieval by exact/hybrid cue with optional torch similarity; save/restore JSONL.
- **Checkpoint dependencies:** full NEXUS-010 experiment used historical `nexus009` models; persistent `Journal/Index` is content-addressed code.
- **Evidence/limitations:** historical NEXUS-010 lineage and NEXUS-078/090 usages; memory stores/retrieves evidence records but does not decide truth, retract beliefs, or maintain a general dependency network.
- **Reusability:** MEDIUM for append-only provenance/journal persistence in a reconsideration experiment; do not conflate retrieval with justification.

### 2.4 Evidence acquisition

- **Sources/functions:** `NEXUS-078/native.py` `Engine.investigate` (`108-144`) and `Engine.acquire` (`160-206`); `nexus012r6.choose` (`163-176`); `nexus021r1.graph/Composer` (`15-38,82-99`); `NEXUS-082`/`NEXUS-086R2`/`NEXUS-147B-1` follow patterns documented in NEXUS-171 source audit.
- **Inputs/outputs:** public cards/scenes/observations, prior epistemic model, budget; native `engine.acquire` returns observations/proposed/result/committed record and trace; `choose` returns next probe card based on expected uncertainty reduction with certified preference; HRL `Composer` selects next catalog operation.
- **Checkpoint dependencies:** frozen HRL checkpoints (core/head/controller/verifier); `NEXUS-012R6/premise_verifier.pt`; frozen E1/other domain models for `observe_academy` etc.
- **Evidence/limitations:** historical NEXUS-078/079/082 reports and NEXUS-171 audit; host supplies query callback/evidence; probe selection is not HRL; bounded card/world toy model; no autonomous belief revision.
- **Reusability:** MEDIUM for a native `REQUEST_EVIDENCE` / investigation pattern; evaluator must supply public observations and preserve gold custody.

### 2.5 Evidence verification

- **R12:** `ObservableVerifier.verify` (`NEXUS-167R12/hypothesis_runtime.py:155-180`) replays candidate hypotheses over public experiences and returns anchors/failures; `apply_hypothesis` (`65-91`).
- **Native neural verification:** `nexus009.verify` (`140-150`), `repair` (`168-195`), `route` (`196-233`) with four frozen checkpoints; used in NEXUS-021R1/075R3/076R2/078/079/082 etc.
- **Semantic verification:** `NEXUS-167R9/semantic_runtime.py` `compose_semantic`/`verify_claim` (from ~209 onward) maps structure trees to typed semantics and verifies claims with abstention; Tier4 uses same `SemanticRuntime`.
- **Evidence/limitations:** historical component exams and NEXUS-171 source audit; bounded form/structure/semantic/typed-trace domains; no general scientific/free-language verification; verification result alone does not select retain/retract/revise outcome.
- **Reusability:** HIGH as independent verification components for alternatives/evidence; must be combined with a native decision policy.

### 2.6 Commitment formation

- **R12:** `DiscoveryRuntime._select_and_commit` (`240-312`) commits a schema only when selector returns unique full-goal candidate; `discover` (`314-353`) builds generator→verifier→selector→commit pipeline; `observe_acquire` commits an acquired schema after unique role template (`540-560`). Schema includes length, roles, role_positions, open_positions, open_tokens, evidence_ids, source; stored in `self.schemas` and journal.
- **S/Tier4:** `SemanticLexicon.acquire` / `Tier4SemanticLexicon.acquire` bind concept→atom/type/evidence without retracting existing.
- **Historical reconsideration:** `nexus076r2.Revision.run` commits final decision only after `recall/verify/revise` contract chain (`240-305`); `nexus075r3_core._commit_verified_to_memory` stores verified premises/conclusions (`75-90`).
- **Limitations:** bounded commitments; R12 same-key conflict preserves existing schema; no probabilistic belief strength/truth-maintenance dependency graph; M1-R2 feedback does not create/retract R12 commitment except via incoming public observation routed to observe_acquire.
- **Reusability:** HIGH for reusing commitment storage/journal; new experiment must make outcome decision native and evidence-grounded.

### 2.7 Commitment retraction

- **R12 `retract(tokens)`:** `NEXUS-167R12/hypothesis_runtime.py:562-577`; requires exactly one matching schema; deletes from `self.schemas`, appends retraction record with tokens/schema_key/roles/role_positions/reason `evidence_retraction`, returns retracted. Manual explicit method only; M1-R2 adapter never calls it.
- **S/Tier4 `retract(concept)`:** `semantic_runtime.py:69-78`, `tier4_runtime.py:63-72`; removes concept entry, appends retraction record; manual only.
- **L/W/P/C:** no retraction method found in their runtimes; conflict fail-closed preserves entries; no explicit unlearning method in inspected sources.
- **Historical recovery retraction/rollback:** `nexus076r2.feedback_route`/`Revision.run` revises representation; `nexus075r3_core` reclaims/replans after verifier failure; these are not R12 schema retraction and use explicit triggers.
- **Reusability:** HIGH as native retraction primitive if a justified native RETRACT/REVISE decision is made; not autonomous by itself.

### 2.8 Error detection

- R12 conflict/no_commitment statuses (see 2.2); R12 `predict_sentence` returns `no_commitment` with `evidence_need` for ambiguous/unknown/no schema (`435-449`); `equivalent` returns `no_commitment` if either unresolved (`451-459`).
- `nexus076r2.Revision.run` detects conflicts from `WitnessMemory.recall` and mismatches between initial proposals and observed values (`270-274`).
- `nexus075r3_core` verifies objective result and records `recovery_trace` when verifier fails (`157-187`), distinguishing `reconsider_representation` vs `try_alternate_competence`.
- `nexus090r4` adjudication returns `UNRESOLVED`/`competing`/`conditional`/`uncertain_inventory` on missing/conflicting evidence (`29-82,112-210`).
- `nexus012r6` returns `ABSTAIN` under contradictory certified evidence (`178-194`).
- **Gap:** these error signals are not wired into a unified R12 conflict-triggered reconsideration policy in current M1-R2.

### 2.9 Error recovery

- **Native repair/rollback:** `nexus009.repair/initial/verify` (`140-195`) over typed traces with frozen neural models; `nexus076r2.feedback_route` (`168-237`) uses native repair and verified posterior conditioned on rollback result; `nexus075r3_core._solve_single_objective` (`145-241`) bounded revision rounds and failed-capability replanning.
- **HRL scheduling:** `nexus021r1.Composer` selects next contract/operation; failures add capability to `failed` and replanning continues (`nexus021r1.py:82-99`); `nexus075r3_core` uses this.
- **Lifecycle fail-closed:** M1-R2 `op_reload` verifies manifest/inventory/hashes/digests before swapping learner (`m1_adapter.py:780-868`), no partial restore; published external evidence reports corrupted-snapshot/wrong-learner rejection.
- **Limits:** bounded typed/catalog domains; explicit triggers in older mechanisms; no automatic recovery from contradictory R12 commitment; M1-R2 has no continuation/retraction integration.

### 2.10 Reconsideration

- **Historical bounded mechanism:** `nexus076r2.Revision.run` (`240-305`) schedules `recall -> verify -> revise -> commit` via NEXUS-021R1 HRL; `WitnessMemory.recall` (`122-137`) quarantines conflicting observations; `feedback_route` (`168-237`) uses native R6/008 repair and verified feedback posterior; `propose` (`74-103`) supplies E1 initial/alternative proposals. Domain fixed to `FIELDS` (`owner,item,quantity,ownership`) and toy typed observations; triggers are explicit verify mismatch/conflict.
- **Historical recovery loop:** `nexus075r3_core` (`92-250`) has two revision rounds with `reconsider_representation` trigger when `formal_world_answer` verification fails round 0; `verifier_report` checks support/evidence; HRL schedules contracts within round.
- **Dialogue reconsideration:** `NEXUS-090R4/runtime090r4.py` `adjudicate_r4` (`29-82`), `preserve_premises` (`84-110`), `acquire_turn` (`112-210`) verify competing candidates against independent occurrence witnesses, return UNRESOLVED/conditional/competing/uncertain rather than rewriting beliefs; no HRL in inspected path.
- **Current R12/M1 chain:** conflict detection and manual retraction exist; no autonomous reconsideration policy; M1-R2 capability declaration `autonomous_reconsideration: unsupported`; Phase-23 external evidence reports old commitment persists after conflict/feedback, consistent re-observation restores.
- **Conclusion:** bounded reconsideration mechanisms exist in historical/narrow domains; current R12/M1 conflict-to-reconsideration link is missing. Reuse as patterns, not as direct R12 capability.

### 2.11 Alternative hypothesis evaluation

- **R12:** `HypothesisGenerator.generate`+`ObservableVerifier.verify`+HRL selector in `discover`/`discover_fixed` (`314-420`). `_candidate_infos` (`219-238`) builds candidate anchors/goals/relations; `_select_and_commit` (`240-312`) selects unique full-goal candidate else compatible_set/inconsistent; bounded alternative evaluation exists.
- **E1/Reconsideration:** `nexus076r2.propose` (`74-103`) returns initial + at most one alternate per coordinate from E1 softmax; `Revision.run` evaluates proposals against observations via `feedback_route`; fixed small domain.
- **Epistemic model:** `nexus012r6.bayes/neural/trajectory` (`143-194`) evaluates compatible worlds/posteriors and chooses queries; toy 8-world model.
- **Academy:** `nexus_academy_learn.infer` (`91-118`) / `eval_academy_worlds` evaluates all branch worlds and returns unique winner or abstain.
- **Limits:** alternative generation and selection are bounded; R12 selector graph anchors complete clique gives structural redundancy per NEXUS-171 audit; no conflict-triggered re-evaluation in M1-R2 feedback path; no HRL superiority established.

### 2.12 HRL/Frontier decision-making

- **Frozen models/checkpoints:** `nexus009.py` CHECKPOINTS (21): `NEXUS-007/replay/selected.pt` core, `NEXUS-005R7/frontier_deep/selected.pt` head, `NEXUS-006/controller.pt`, `NEXUS-008/verifier.pt`; `load_models` hash-checks against `nexus009_reference.json` (`234-247`).
- **Primitive:** `FrozenFrontierEngine.distances` (`nexus039_frontier_core.py:42-69`) queries R7/R006 learned models; `calls` counter.
- **Decision paths:** `eval_academy_worlds` (`71-107`) genuine decision responsibility within graph-encoded conjunction worlds; `nexus021r1.Composer.paths/run` (`28-38,82-99`) operation selection over host catalog; `NEXUS-126/frontier126.py` / `NEXUS-128/relational128.py` candidate-local selectors; R12 `_candidate_infos` complete-anchor clique may be structurally redundant (NEXUS-171 static audit).
- **Limits:** graph capacity 16; frozen weights; host supplies semantics/catalog; no training; exact BFS/classical matching; no active probe selection (012R6 does that); no autonomous conflict revision policy (HRL only schedules/selects supplied candidates).
- **Reusability:** HIGH as frozen decision/readout primitive; any proposed reconsideration experiment must test HRL causal contribution with ablation/classical reference, not assume superiority.

### 2.13 Persistent memory and dependency tracking

- **Native journals:** L `LetterConceptSpace`/`OrthographicMemory`; W `WordConceptMemory`; P `PhraseConceptRuntime`; C `StructureConceptRuntime`; S `SemanticLexicon`; TIER4 `Tier4SemanticLexicon`; R12 `DiscoveryRuntime.journal` (`579-602`) serializing `schemas`, `acquisitions`, `conflicts`, `retractions`, `discovery_history`, `last_discovery`. Save/load versions:
  - R5 `JOURNAL_VERSION`/save/load (`letter_runtime.py:60-87,243-262`);
  - R6 (`word_runtime.py:119-171`);
  - R7 (`phrase_runtime.py:229-290`);
  - R8 (`structure_runtime.py:528-585`);
  - R9 (`semantic_runtime.py:80-119`);
  - Tier4 (`tier4_runtime.py:74-113`);
  - R12 (`hypothesis_runtime.py:579-638`).
- **M1-R2 runtime:** `NativeLearner.journals` (`143-152`), `content_projection` (`154-184`), `state_hash` (`186-191`), save/load component methods (`322-360`); journal bytes hashed into manifest; `EXPECTED_SNAPSHOT_FILES` (`m1_adapter.py:71-73`) hard-coded list; content-only `tril-state-v1` excludes ownership/session/admin/evaluator/transient.
- **Dependency tracking:** `SOURCE_MANIFEST.json` / current baseline hashes (read in contract); R12 `evidence_ids` anchors per schema; conflicts/retractions in journals; semantic provenance fields in lexicons; `nexus010` append-only records. M1-R2 does not implement a general truth-maintenance dependency graph across beliefs; no continuation record.
- **Evidence:** historical component reports/selfchecks; NEXUS-170 baseline; Phase-21/22 external reports cold-process state match (`18/0/2` etc.); no runtime reproduction here.
- **Reusability:** HIGH for persistent journals/provenance; new reconsideration experiment should use new versioned journal/state extension and retain conflict/retraction history without mutating frozen baseline formats.

## 3. Competencies that should not be claimed

- Autonomous epistemic reconsideration as a current M1-R2 capability: **not demonstrated**; conflict detection/retention is not revision.
- General natural-language comprehension: **unsupported**; raw-language exam routes to unsupported; no parser/LLM front-end.
- HRL superiority over exact BFS/classical checkers: **not established**; existing evidence shows genuine decision responsibility in some encoded-graph paths but no isolated causal advantage; HRL is frozen and bounded.
- General truth maintenance/AGM-style belief revision: **not present** in baseline; bounded domain-specific reconsideration patterns exist historically.
- Current M1-R2 full continuation/session-change lifecycle or numeric profile compliance: **not supported by source** (see M1-R2 static review).

## 4. Reuse priority for the proposed experiment

1. Keep frozen native baseline and all historical artifacts read-only.
2. Reuse R12 conflict detector/verifier/generator/retraction/journal and frozen HRL selector/planner (no new training).
3. Add only a versioned native reconsideration experiment/policy layer that connects existing conflict detection → evidence assessment → alternative generation/verification → native decision → persistent update.
4. Explicitly compare HRL-active vs no-HRL/BFS/ablation; do not attribute success to HRL without isolation.
5. Keep evaluator gold and sealed examinations outside learner-visible requests; report unsupported/unknown/unavailable separately.
