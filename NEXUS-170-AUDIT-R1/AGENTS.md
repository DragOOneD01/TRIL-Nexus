# NEXUS-170-AUDIT-R1 — Cognitive Educational Interface Inventory

Read-only cognitive inventory complementing `NEXUS-170-AUDIT` (latest
L/W/P/C/S). Owner-requested scope is exclusively:

1. knowledge acquisition through observations (`NEXUS-167R12` /
   `NEXUS-167R12R1`: public before/after states, `observe_acquire`,
   `evidence_need`, conflict/retraction/restore, journals);
2. reuse of frozen HRL and Frontier (`nexus039_frontier_core`,
   `NEXUS-126/frontier126`, `NEXUS-127/relational127`,
   `NEXUS-128/relational128`, candidate-local anchors/goals/relations,
   checkpoint/hash verification);
3. hypothesis formulation and verification (`HypothesisGenerator`,
   `ObservableVerifier`, selector separation; reference 144B/145B/156A/152B
   patterns);
4. feedback, contradictions and error recovery (R12 statuses/retract/
   evidence_need + native 090R1 access/gates + 090R4 runtime/evidence/dialogue
   references);
5. persistence and isolation of learner cognitive state (R12
   journal/save/load, cold-reload child without gold, per-run isolation,
   frozen checkpoints; `nexus010` episodic memory reference).

- Verifies frozen R12R1/audit169/R169-A summaries, R12R1 recorded parent
  artifact hashes, and HRL checkpoint hashes against R12R1 `hrl_config`.
- Static AST extraction of classes/functions/signatures/hashes for all
  components; **no project module imports/execution**.
- Records honest gaps: R12 is single-frame and R169-A exposed multi-event/
  context/counterfactual-remap/new-template/type-guard limits; conflict keeps
  old commitment (needs explicit contradiction/recovery policy); HRL is
  frozen and reusable but external Phase 7A found reachability equivalent to
  BFS and slower; no multi-learner/session isolation/merge API yet.
- No parser, no external LLM/network/training, no raw question text;
  `capability_result=INVENTORY_ONLY`, provenance `VERIFIED` when all checks
  pass, `promotion=NONE`; owner approval required before implementation.
