# NEXUS-170-AUDIT-R1R1 — Cognitive Educational Interface Inventory — Reuse Matrix

Read-only NEXUS-170-AUDIT-R1 output. Focus: observation acquisition, HRL/Frontier, hypothesis formulation/verification, feedback/contradictions/recovery, persistence/isolation.

## D1_observation_acquisition — Knowledge acquisition through observations

- **Interfaces:** ['DiscoveryRuntime.discover(experiences, selector, ...)', 'DiscoveryRuntime.observe_acquire(tokens, before, after)', 'DiscoveryRuntime.predict_sentence / equivalent', 'Evidence_need from unknown surface tokens']
- **Reusable for:** a learner can receive public before/after state observations and acquire/extend a surface schema without a target grammar table; unknown forms request before_after_inventories instead of fabricating
- **Evidence/controls:** R12 primary/paraphrase discovery, unknown-word before/after, conflict/retraction/restore, insufficient states; R169-A limits measured
- **Caveats:** R12 generator reasons over declared single-frame delta roles (lose/gain/object/quantity); R169-A showed gaps for multi-event, context, same-surface remapping, new length templates, type guards; observations must be public and structured enough to extract a delta

## D2_hrl_frontier_reuse — Reuse of HRL and Frontier

- **Interfaces:** ['FrozenFrontierEngine.distances(edges, pairs, size, case_id)', 'FrontierEvidenceSelector.evaluate/config', 'LocalRelationalSelector.select/evaluate_candidate', 'candidate_infos {anchors, goals, relations}']
- **Reusable for:** frozen candidate-local selection over public evidence graphs; no new parameters/weight updates; checkpoint hashes and call counts recorded; ties/full-goal sets retained without Python fallback in owner runs
- **Evidence/controls:** R12R1 HRL config frozen CPU, 12 main calls/76 total in R12R1, 4 checkpoint hashes unchanged; R169-A protocol HRL frozen
- **Caveats:** graph capacity capped at 16; external independent audit found reachability-equivalent-to-BFS and much slower (Phase 7A), and HRL is not wired into raw-language or 151C semantic certification; retain as frozen resource, do not regress or claim language gains from HRL alone

## D3_hypothesis_formulation_verification — Hypothesis formulation and verification

- **Interfaces:** ['HypothesisGenerator.generate(experiences)', 'ObservableVerifier.verify(hypothesis, experiences)', 'ReachabilitySelector / HRL selector candidate selection', 'DiscoveryRuntime.discover report counts']
- **Reusable for:** generic hypothesis generation over declared observable primitives, independent public-state replay verification, candidate selection separate from generation/verification, hand-coded/selection-only baseline separation
- **Evidence/controls:** R12 reports generator enumeration/proposals, verifier verified/inconsistent, selector selection; R169-A H1 12/12 vs harder categories failed (H2 0/8, H3 4/12, H4 4/8, H5 8/12, H6 4/12)
- **Caveats:** current generator enumerates role-position alignments consistent with public observations; R12 is a saturated pilot (hand-coded/selection-only also 1.0); reference 144B/145B/156A/152B patterns are historical/reference, not a single unified native hypothesis engine

## D4_feedback_contradiction_recovery — Feedback, contradictions and error recovery

- **Interfaces:** ['observe_acquire statuses: acquired / consistent / conflict / no_commitment + evidence_need', 'retract(tokens) -> retracted/no_commitment', 'predict_sentence/equivalent no_commitment + reason', '090R1 native access/reconsideration gates; 090R4 runtime/dialogue/evidence']
- **Reusable for:** fail-closed conflict recording, explicit retraction and restoration, safe abstention with evidence_need; native access/reconsideration checks; rejection of silent fabrication
- **Evidence/controls:** R12R1 conflict/retraction/restore/insufficient protocol all true; R169-A H3 conflict retained old commitment (4 false accepts), H4 same-surface remapping unsupported, H6 invalid-slot false accepts; controls random/language-only/ablations
- **Caveats:** R12 observe_acquire conflict currently records conflict but keeps the previous commitment (R169-A showed unsafe confidence on conflicting feedback); no general feedback event/update API or rollback of an accepted hypothesis in R12; references 090R1/090R4/144B/145B are separate native components, not yet wired into a single learner loop

## D5_persistence_isolation — Persistence and isolation of learner cognitive state

- **Interfaces:** ['DiscoveryRuntime.journal/save/load (schemas, acquisitions, conflicts, retractions, discovery_history)', 'R12 cold-reload child loads journal without gold', 'R12R1 fresh output folder; frozen HRL checkpoints read-only', 'nexus010 episodic memory persistent store; 090R4 dialogue/checkpoint references']
- **Reusable for:** reloadable learner state from public journals without gold; conflicts/retractions preserved; immutable frozen HRL checkpoints; separate runtime instances and run folders for test isolation
- **Evidence/controls:** R12R1 cold reload predictions equal True; R169-A cold reload verified; frozen artifacts SHA-256 unchanged; R12R1 recorded 63 parent hashes ok
- **Caveats:** R12 isolation is per-runtime-object/journal/run-folder, there is no explicit multi-learner tenant/session/merge API or per-learner evidence scope in the current runtime; new educational version needs an explicit isolation contract before sharing a learner store

## Gaps to resolve in a fresh version

- R12 cognitive discovery is a bounded single-frame pilot; R169-A showed gaps in multi-event composition (0/8), ambiguity/context (4/12), same-surface counterfactual remap (4/8), new length-7 construction (8/12), and invalid-slot false-accept guards (4/12).
- No raw-English parser/tokenizer/observation front-end in R12/L/W/P/C/S; educational observations must arrive as public tokens/before-after states or explicit structures; do not hide a parser.
- R12 observe_acquire conflict records the event but preserves the old schema commitment; a learner feedback interface must add explicit contradiction state/retraction/recovery policy in a new version, never silently keep a contradicted answer.
- HRL/Frontier is frozen and reusable, but external independent Phase 7A found reachability equivalent to BFS and ~1000-1500x slower; it is not causal in 151C or raw-language semantics; preserve as architecture without overclaiming language gains.
- R12 learner state is per runtime instance/journal/run folder; no explicit multi-learner isolation, scoped sharing/merge, or tenant evidence boundary exists yet.
- Reference native components (090R1 access/gates, 090R4 runtime/evidence/dialogue, 144B/145B probes, 152B justification, 156A synthesis, nexus010 memory) are separate historical/native surfaces; integrating them into an educational learner loop requires a fresh versioned implementation and owner approval.
- No external LLM/network/agent at runtime; every educational observation/feedback must be public/evidence-scoped; preserve HRL/evidence authority and avoid parser/semantic veto; promotion NONE.

## Non-negotiable constraints

- No in-place edits; every implementation/fix is a fresh version directory.
- No external LLM/network/agent at runtime; no hardcoded answers/grammar table; preserve HRL/evidence authority; parser/semantic layer never vetoes evidence.
- Learner observations/feedback must be public and evidence-scoped; preserve frozen artifacts and prior competences; promotion NONE.

