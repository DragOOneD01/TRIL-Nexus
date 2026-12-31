# NEXUS-170-AUDIT-R1R2 — Cognitive Educational Interface Inventory

**Status:** AUDIT_COMPLETE · `capability_result=INVENTORY_ONLY` · `provenance_status=VERIFIED` · `promotion=NONE`

Read-only static inventory of cognitive educational interfaces that complement `NEXUS-170-AUDIT` (latest L/W/P/C/S). Scope is focused exclusively on: observation-driven acquisition, HRL/Frontier reuse, hypothesis formulation/verification, feedback/contradictions/recovery, and persistence/isolation of learner cognitive state. No project module was imported or executed; no training/inference/network/file edits.

## Cognitive educational domains

### D1_observation_acquisition — Knowledge acquisition through observations

- **Interfaces:** `['DiscoveryRuntime.discover(experiences, selector, ...)', 'DiscoveryRuntime.observe_acquire(tokens, before, after)', 'DiscoveryRuntime.predict_sentence / equivalent', 'Evidence_need from unknown surface tokens']`
- **Reusable for:** a learner can receive public before/after state observations and acquire/extend a surface schema without a target grammar table; unknown forms request before_after_inventories instead of fabricating
- **Evidence/controls:** R12 primary/paraphrase discovery, unknown-word before/after, conflict/retraction/restore, insufficient states; R169-A limits measured
- **Caveats:** R12 generator reasons over declared single-frame delta roles (lose/gain/object/quantity); R169-A showed gaps for multi-event, context, same-surface remapping, new length templates, type guards; observations must be public and structured enough to extract a delta

### D2_hrl_frontier_reuse — Reuse of HRL and Frontier

- **Interfaces:** `['FrozenFrontierEngine.distances(edges, pairs, size, case_id)', 'FrontierEvidenceSelector.evaluate/config', 'LocalRelationalSelector.select/evaluate_candidate', 'candidate_infos {anchors, goals, relations}']`
- **Reusable for:** frozen candidate-local selection over public evidence graphs; no new parameters/weight updates; checkpoint hashes and call counts recorded; ties/full-goal sets retained without Python fallback in owner runs
- **Evidence/controls:** R12R1 HRL config frozen CPU, 12 main calls/76 total in R12R1, 4 checkpoint hashes unchanged; R169-A protocol HRL frozen
- **Caveats:** graph capacity capped at 16; external independent audit found reachability-equivalent-to-BFS and much slower (Phase 7A), and HRL is not wired into raw-language or 151C semantic certification; retain as frozen resource, do not regress or claim language gains from HRL alone

### D3_hypothesis_formulation_verification — Hypothesis formulation and verification

- **Interfaces:** `['HypothesisGenerator.generate(experiences)', 'ObservableVerifier.verify(hypothesis, experiences)', 'ReachabilitySelector / HRL selector candidate selection', 'DiscoveryRuntime.discover report counts']`
- **Reusable for:** generic hypothesis generation over declared observable primitives, independent public-state replay verification, candidate selection separate from generation/verification, hand-coded/selection-only baseline separation
- **Evidence/controls:** R12 reports generator enumeration/proposals, verifier verified/inconsistent, selector selection; R169-A H1 12/12 vs harder categories failed (H2 0/8, H3 4/12, H4 4/8, H5 8/12, H6 4/12)
- **Caveats:** current generator enumerates role-position alignments consistent with public observations; R12 is a saturated pilot (hand-coded/selection-only also 1.0); reference 144B/145B/156A/152B patterns are historical/reference, not a single unified native hypothesis engine

### D4_feedback_contradiction_recovery — Feedback, contradictions and error recovery

- **Interfaces:** `['observe_acquire statuses: acquired / consistent / conflict / no_commitment + evidence_need', 'retract(tokens) -> retracted/no_commitment', 'predict_sentence/equivalent no_commitment + reason', '090R1 native access/reconsideration gates; 090R4 runtime/dialogue/evidence']`
- **Reusable for:** fail-closed conflict recording, explicit retraction and restoration, safe abstention with evidence_need; native access/reconsideration checks; rejection of silent fabrication
- **Evidence/controls:** R12R1 conflict/retraction/restore/insufficient protocol all true; R169-A H3 conflict retained old commitment (4 false accepts), H4 same-surface remapping unsupported, H6 invalid-slot false accepts; controls random/language-only/ablations
- **Caveats:** R12 observe_acquire conflict currently records conflict but keeps the previous commitment (R169-A showed unsafe confidence on conflicting feedback); no general feedback event/update API or rollback of an accepted hypothesis in R12; references 090R1/090R4/144B/145B are separate native components, not yet wired into a single learner loop

### D5_persistence_isolation — Persistence and isolation of learner cognitive state

- **Interfaces:** `['DiscoveryRuntime.journal/save/load (schemas, acquisitions, conflicts, retractions, discovery_history)', 'R12 cold-reload child loads journal without gold', 'R12R1 fresh output folder; frozen HRL checkpoints read-only', 'nexus010 episodic memory persistent store; 090R4 dialogue/checkpoint references']`
- **Reusable for:** reloadable learner state from public journals without gold; conflicts/retractions preserved; immutable frozen HRL checkpoints; separate runtime instances and run folders for test isolation
- **Evidence/controls:** R12R1 cold reload predictions equal True; R169-A cold reload verified; frozen artifacts SHA-256 unchanged; R12R1 recorded 63 parent hashes ok
- **Caveats:** R12 isolation is per-runtime-object/journal/run-folder, there is no explicit multi-learner tenant/session/merge API or per-learner evidence scope in the current runtime; new educational version needs an explicit isolation contract before sharing a learner store

## Static component interfaces (AST)

- `r12_hypothesis_runtime` (`NEXUS-167R12/hypothesis_runtime.py`): present `True`, parsed `True`, sha256 `636386dcf0ac737d715fbf5018461632c582b85c5ad7ce91b51a4aa2da55aaba`; classes `['HypothesisGenerator', 'ObservableVerifier', 'DiscoveryRuntime']`; functions `['extract_delta', 'apply_hypothesis', 'compatibility_select', 'selfcheck']`
  - `HypothesisGenerator` public methods: `['generate']`
  - `ObservableVerifier` public methods: `['verify']`
  - `DiscoveryRuntime` public methods: `['discover', 'discover_fixed', 'predict_sentence', 'equivalent', 'observe_acquire', 'retract', 'journal', 'save', 'load']`
- `r12_exams` (`NEXUS-167R12/exams167r12.py`): present `True`, parsed `True`, sha256 `734dc070b6e2f8d068f3f7139cc6b0f009d82f7b0f512ed465ce8f92bf159b32`; classes `[]`; functions `['build_suite', 'evaluate_r12', 'selfcheck']`
- `r12_controls` (`NEXUS-167R12/controls167r12.py`): present `True`, parsed `True`, sha256 `bcfc76c3d51c4f8a401f43f33f1e1cd4e3f0817feab6fcd86ac534817ecbebe4`; classes `['HandCodedSchemaBaseline']`; functions `['run_hand_coded', 'run_selection_only', 'run_random_shuffled', 'run_language_only', 'run_role_ablations', 'run_experience_ablation', 'run_evidence_ablation', 'selfcheck']`
  - `HandCodedSchemaBaseline` public methods: `['predict_sentence', 'equivalent']`
- `r12_entry` (`NEXUS-167R12/run.py`): present `True`, parsed `True`, sha256 `6d6a732817a9a8cb14fc450f5180b6bd95567844b590a2e6f99998917a78abc4`; classes `[]`; functions `['infer_mode', 'main']`
- `r12r1_entry` (`NEXUS-167R12R1/run.py`): present `True`, parsed `True`, sha256 `78c066c27af8e369bb3c5820a33c8bfb48ba559b759b75f4998a264e354f3915`; classes `[]`; functions `['main']`
- `hrl_frontier_core` (`nexus039_frontier_core.py`): present `True`, parsed `True`, sha256 `895ef8dbf611653c5c4d995425ea5739fc0dec537a3c2d3839808c1d0e44223b`; classes `['FrozenFrontierEngine']`; functions `['digest_obj', 'build_academy_world']`
  - `FrozenFrontierEngine` public methods: `['distances', 'eval_academy_worlds']`
- `hrl_frontier_selector` (`NEXUS-126/frontier126.py`): present `True`, parsed `True`, sha256 `1b60320fe04f17d88378609fee641c33db1b66653a46e2b86feb17b66bc1a634`; classes `['FrontierEvidenceSelector']`; functions `[]`
  - `FrontierEvidenceSelector` public methods: `['config', 'evaluate']`
- `hrl_structural_evidence` (`NEXUS-126/structural126.py`): present `True`, parsed `True`, sha256 `35d0e429b0db5a1a6fb379006236fa82431658f97bc28b8d47dc8bd698b7a528`; classes `[]`; functions `['evaluate_expression_steps', 'enumerate_behaviors', 'structural_evidence']`
- `relational_127` (`NEXUS-127/relational127.py`): present `True`, parsed `True`, sha256 `ea9e21f6fbe0d0c72fc290139b0bf711d233638d67a9b9d24564dafecd07ca4e`; classes `['RelationalUtilitySelector']`; functions `['probe_behavior', 'public_leaf_behaviors']`
  - `RelationalUtilitySelector` public methods: `['build_graph', 'bfs_witness_counts', 'evaluate']`
- `relational_128` (`NEXUS-128/relational128.py`): present `True`, parsed `True`, sha256 `8386461331cf8b7bc11ee58d47bb9d4e75e8d12f6af4aba261e86f1b167b4b13`; classes `['LocalRelationalSelector']`; functions `['build_local_graph']`
  - `LocalRelationalSelector` public methods: `['bfs_witness_count', 'evaluate_candidate', 'select']`
- `hypothesis_inventory_144b` (`NEXUS-144B/inventory144b.py`): present `True`, parsed `True`, sha256 `f5e2bed1852632dc4f5e264d38218f6a05969f0158108b9a018d3d072a6eb49e`; classes `[]`; functions `['build_inventory', 'write_inventory_report']`
- `hypothesis_probes_144b` (`NEXUS-144B/probes144b.py`): present `True`, parsed `True`, sha256 `bf24642b3195b1142168b5751fd8d2ca5946ae8ce1bd6618df29039eab493ac4`; classes `[]`; functions `['init', 'objective', 'build_streams', 'build_evidence_query_probes', 'build_memory_seed_episodes', 'build_memory_probes']`
- `hypothesis_probes_145b` (`NEXUS-145B-R1/probes145b.py`): present `True`, parsed `True`, sha256 `d35c034beaeaae895a95604362ae624456ea0edeb188fe15aea1b06cca189a50`; classes `[]`; functions `['init', 'objective', 'build_streams', 'build_query_probes']`
- `native_synthesis_156a` (`NEXUS-156A/synthesis156a.py`): present `True`, parsed `False`, sha256 `None`; classes `None`; functions `None`
- `grounding_152b` (`NEXUS-152B/grounding152b.py`): present `True`, parsed `True`, sha256 `3a75676ab730cdaf665b9e832163780ae9f240146118ab0dadc33c2b2c76dbce`; classes `[]`; functions `['justify', 'selfcheck']`
- `native_access_090r1` (`NEXUS-090R1/access090r1.py`): present `True`, parsed `True`, sha256 `930427d5834c5f8a3ed3a7fadfb6a1f7059f6402b6bfa0da07c42211f8d2f532`; classes `['Runtime']`; functions `['typed_identity', 'compact', 'independent_assignments']`
  - `Runtime` public methods: `['run_plan', 'baseline', 'request_access', 'snapshot', 'relation_trials', 'lexical_conflicts', 'options', 'compose_candidates', 'interpret', 'interpret_scope']`
- `native_gates_090r1` (`NEXUS-090R1/gates090r1.py`): present `True`, parsed `True`, sha256 `9f1c738dbb354260fb5fb20cc4fa2d8bf896f94a776de68d6024fa32a6ebf389`; classes `[]`; functions `['inventory', 'objective', 'initial', 'observed_numbers', 'run']`
- `native_runtime_090r4` (`NEXUS-090R4/runtime090r4.py`): present `True`, parsed `True`, sha256 `1cdca31bf5967f28b3809622bc002c44623a6cad2f01d7e931c2880b0e119566`; classes `['Runtime']`; functions `[]`
  - `Runtime` public methods: `['compose_candidates', 'read_occurrences', 'adjudicate_r4', 'preserve_premises', 'acquire_turn', 'interpret']`
- `native_evidence_090r4` (`NEXUS-090R4/evidence090r4.py`): present `True`, parsed `True`, sha256 `2d948813312b4ef9c91c6c8df75de7b0819e73cdc9fe7a359cb33acc8efd9efa`; classes `[]`; functions `['source_map', 'raw_span', 'replay', 'supports']`
- `native_dialogue_090r4` (`NEXUS-090R4/dialogue090r4.py`): present `True`, parsed `True`, sha256 `59e8f8fb71430cf8aa5fc80997ca5fc7f5d8d4ed52975ef13ada45c1c6478fa7`; classes `['Dialogue']`; functions `[]`
  - `Dialogue` public methods: `['put', 'read', 'retrieve', 'pending_objectives', 'speak', 'referent', 'checkpoint']`
- `episodic_memory_010` (`nexus010.py`): present `True`, parsed `True`, sha256 `99b4b64c12d5778afffd3ec4509a4e67e8e6984ae7e8aefa7fb1476f6488edb5`; classes `['Record', 'Journal', 'Index', 'KeyFactory']`; functions `['sources', 'history', 'cue', 'filler', 'build', 'requests', 'correct', 'calibrate', 'eval_index', 'public_from', 'pipeline', 'dev_rows', 'main']`
  - `Journal` public methods: `['append', 'active', 'save', 'restore']`
  - `Index` public methods: `['rank', 'choose', 'exact_get', 'hybrid']`
  - `KeyFactory` public methods: `['key']`

## Reusable cognitive competencies

- **CE1_observation_delta_acquisition — Public observation -> delta extraction -> acquired schema** (NEXUS-167R12 hypothesis_runtime; R12R1 run): reuse for teaching new surface constructions/roles from before/after inventory observations; active evidence_need for unknown tokens; interfaces: DiscoveryRuntime.observe_acquire/predict_sentence/equivalent, HypothesisGenerator, ObservableVerifier; caveats: single-frame declared delta roles; no raw-language parser; context/multi-event/remap gaps from R169-A
- **CE2_frozen_hrl_candidate_selection — Frozen HRL Frontier candidate-local selection** (nexus039_frontier_core, NEXUS-126/127/128; R12R1 integration): reuse for selecting candidates over public evidence graphs with frozen checkpoints and no Python fallback in owner run; interfaces: FrozenFrontierEngine.distances, FrontierEvidenceSelector, LocalRelationalSelector; caveats: 16-node cap; external audit finds reachability equivalent BFS/slower; not wired into raw language
- **CE3_generator_verifier_separation — Hypothesis generation + independent public-state verification** (NEXUS-167R12 hypothesis_runtime; R169-A exam): reuse for separating proposals from evidence verification and selection; reporting generator/verifier/selector metrics honestly; interfaces: HypothesisGenerator.generate, ObservableVerifier.verify, ReachabilitySelector/compatibility_select; caveats: R12 saturated pilot; R169-A exposes structural limits; reference 144B/145B/156A/152B are historical patterns
- **CE4_conflict_retraction_abstention — Fail-closed conflict, retraction, evidence_need and recovery** (R12/R12R1 protocol; R169-A; 090R1 native access; 090R4 dialogue/evidence): reuse for explicit feedback/contradiction handling without fabrication; retraction/restore and safe abstention; native reconsideration gates; interfaces: observe_acquire conflict/no_commitment, retract, evidence_need, 090R1 access/gates; caveats: conflict currently preserves old commitment in R12; no unified feedback-update/recovery loop yet
- **CE5_learner_state_journal_cold_reload — Journaled learner state + cold reload + per-run isolation** (R12 schema/acquisition/conflict/retraction journal; R12R1 cold child; nexus010 persistent memory reference): reuse for persisting learned schemas/evidence state, deterministic cold reload without gold, separate run/journal per learner/experiment; interfaces: journal/save/load, cold-reload child, fresh output directories, immutable HRL checkpoint hashes; caveats: no explicit multi-learner/session/merge/evidence-scope contract in current R12 runtime; needs new versioned interface

## Gaps to resolve in a new version

- R12 cognitive discovery is a bounded single-frame pilot; R169-A showed gaps in multi-event composition (0/8), ambiguity/context (4/12), same-surface counterfactual remap (4/8), new length-7 construction (8/12), and invalid-slot false-accept guards (4/12).
- No raw-English parser/tokenizer/observation front-end in R12/L/W/P/C/S; educational observations must arrive as public tokens/before-after states or explicit structures; do not hide a parser.
- R12 observe_acquire conflict records the event but preserves the old schema commitment; a learner feedback interface must add explicit contradiction state/retraction/recovery policy in a new version, never silently keep a contradicted answer.
- HRL/Frontier is frozen and reusable, but external independent Phase 7A found reachability equivalent to BFS and ~1000-1500x slower; it is not causal in 151C or raw-language semantics; preserve as architecture without overclaiming language gains.
- R12 learner state is per runtime instance/journal/run folder; no explicit multi-learner isolation, scoped sharing/merge, or tenant evidence boundary exists yet.
- Reference native components (090R1 access/gates, 090R4 runtime/evidence/dialogue, 144B/145B probes, 152B justification, 156A synthesis, nexus010 memory) are separate historical/native surfaces; integrating them into an educational learner loop requires a fresh versioned implementation and owner approval.
- No external LLM/network/agent at runtime; every educational observation/feedback must be public/evidence-scoped; preserve HRL/evidence authority and avoid parser/semantic veto; promotion NONE.

## Frozen chain / HRL checkpoints verified

- summaries `{'r12r1': {'status': 'R12_BOUNDED_DISCOVERY_PASSED', 'capability_result': 'PARTIAL', 'provenance_status': 'VERIFIED', 'promotion': 'NONE', 'hrl_config': {'engine': 'nexus039_frontier_core.FrozenFrontierEngine', 'device': 'cpu', 'threshold': [0.5, 0.5], 'unreach': 16, 'abstain': -1, 'checkpoint_hashes': {'core': '191335831268c26aff17016de8cc5eacf044763f2dbab33de4b6998372c747a8', 'head': '58257403a8ffad6c53d874a1b708a3716e568c99fcc0e9ce5129341e9ba2e0f6', 'controller': '2f11d212e863b8dc65f31f99505cc217a968b5956128622e43134771b58850c4', 'verifier': '5fb9087d1ac99c28a50ad4859f9e6148a4abc4effe0f106a0eb7b2a3e39aef81'}, 'frozen': True, 'new_parameters': 0, 'weight_updates': 0, 'graph_capacity': 16, 'max_goals_per_batch': 12}, 'hrl_calls_main': 12, 'hrl_calls_total': 76}, 'audit169': {'status': 'AUDIT_COMPLETE'}, 'r169a': {'status': 'R169A_HARD_EXAM_COMPLETED', 'capability_result': 'PARTIAL'}}`
- recorded R12R1 parent artifacts checked `63` ok `True`
- HRL checkpoints matched: `True`

## Checks

- selfcheck: `True`
- artifacts_present: `True`
- frozen_r12r1_audit169_r169a_verified: `True`
- recorded_parent_hashes_ok: `True`
- hrl_checkpoint_hashes_match: `True`
- components_present: `True`
- components_parsed: `True`
- required_components_parsed: `True`
- historical_reference_parse_issues_documented: `True`
- components_unchanged: `True`
- no_training: `True`
- no_inference: `True`
- no_network: `True`
- no_source_imports_executed: `True`
- no_raw_corpus_text: `True`
- read_only: `True`
- no_promotion: `True`

## Limits

- Static read-only inventory only; interfaces collected via AST, not executed; no implementation, training, inference, network or raw corpus text; owner approval required before implementation; promotion NONE.

## Parse issues (read-only source)

- `NEXUS-156A/synthesis156a.py`: `SyntaxError("unmatched ')'", ('<unknown>', 356, 5, '    )', 356, 5))`
