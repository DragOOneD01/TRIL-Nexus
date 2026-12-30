# NEXUS-145B

Autonomous semantic-category discovery loop (after NEXUS-145A inventory).
Root TRIL-Nexus instructions apply; NEXUS-120..145A and all earlier
artifacts/runs remain read-only.

- Common observation format `{id, utterance, world, observed}` with **no role
  field supplied to runtime**; expected category/status/surfaces are
  evaluator-only checks.
- Categories tried: attribute, item, action, relation, unknown_concept; no
  specialized neural classifier.
- Candidate retrieval per category: attribute/item values from public
  observation worlds; action surfaces from frozen model action lexicon;
  relation/unknown unsupported/no native verifier.
- Frozen HRL contract planner schedules generate -> retrieve -> native verify
  -> select/reconcile; frozen HRL Frontier candidate-local selection groups
  full-goal candidates by category.
- Progressive category loop: partial/unique/confirm/contradiction/retraction,
  category unknown/ambiguous no commit; category journal persistence + cold
  reload.
- Query checks: retracted `vora` refused, retained item `shen` correct,
  retained action `frin` correct.
- Capability code remains external Python harness; HRL planner schedules and
  HRL Frontier selects; native model/VM verifies. No claim of native core
  hypothesis generation.
- Evidence remains structured observations; natural-conversation extraction is
  not demonstrated.
- No training, no checkpoint changes, no external LLM, no internet.
- All 16 NEXUS-136R4 sidecars, `core.unchanged()`, NEXUS-090R1 access (11) and
  native retention checked read-only.
- Uses evaluation taxonomy fields `capability_result`, `provenance_status`,
  `promotion`; `promotion` remains `NONE`; human semantic audit pending.
- New outputs use fresh folders under `NEXUS-145B/runs`.
