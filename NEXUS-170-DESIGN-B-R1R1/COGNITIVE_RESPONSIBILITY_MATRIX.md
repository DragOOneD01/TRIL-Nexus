# NEXUS-170-DESIGN-B-R1 — Cognitive Responsibility Matrix

**Design only.** `joint_approval: PENDING` · `native_conformance: NOT_RUN` ·
`cognitive_evaluation: NOT_RUN` · `promotion: NONE`.

| Operation | Tutor / educator | Interface / adapter | Learner (native TRIL) | Independent evaluator |
|---|---|---|---|---|
| reset | Supplies declared public baseline provenance only | Validates baseline/core hash, creates isolated session/arm namespace; no cognition | Native constructors/load establish fresh or declared baseline; no unified reset API yet | Holds baseline registry/exam custody; verifies core hash/identity |
| teach | Supplies public explicit form–meaning lessons/observations; annotations labelled supplied supervision; never hidden hypotheses/repairs | Maps declared lesson representation to native L/W/P/C/S/Tier4 calls; representation-preserving only | Native L→W→P→C→S/Tier4 acquire/learn/compose/ground; owns verification/conflict/recovery | Supplies public COGS train/dev material; owns held-out exam/key custody |
| observe | Supplies public world observations (tokens + before/after or single state) or legitimate surface text | Routes structured observation to R12; marks text-only unsupported where native cannot interpret | R12 extract_delta/HypothesisGenerator/ObservableVerifier/DiscoveryRuntime/HRL selector acquire/verify/abstain | May supply public interaction observations; never hidden roles/annotation |
| feedback | Supplies reported disagreement/correction, public evidence refs, typed observation/explanatory material; no policy directive | Links target evidence or commitment + learner response; enforces references; routes as feedback evidence; never retracts/repairs | Detect inconsistency, investigate evidence, generate/verify alternatives, revise/retract/retain/abstain, preserve unrelated knowledge | Owns scoring/custody; supplies public corrective evidence only |
| query (raw-language) | Supplies raw question + legitimately available public context | Enforces read-only exam flags, reference scope; validates envelope; no parsing/answering for learner | Current native chain has no raw-English front-end: honest unsupported/abstain; HRL/evidence access remains permitted; future approved front-end is separate | Constructs items, supplies legitimate context, owns gold/scoring |
| query (structured probe) | Supplies explicitly declared structured diagnostic inputs | Marks `diagnostic_label=structured_diagnostic_evaluation`; never reports as raw-language understanding | Existing native competencies answer/abstain via tokens/structure/equivalence probes | Evaluates separately with separate metrics/denominators |
| save | No cognitive role | Builds snapshot manifest/state hash/identity; serializes native journals; no learning | Native component journal/save persists acquired knowledge; transient state discarded | May verify snapshot hashes/custody; no gold injection |
| reload | No cognitive role | Validates manifest identity/hashes/dependency order; fail closed; fresh process; no silent partial restore | Native load restores declared learner state; cold reload deterministic | May verify restored state/retention independently |
| inspect | No role | Allow-list diagnostic serialization/redaction; outside learner decisions | Native journal introspection read-only; no learning via inspect | Inspects declared diagnostics only; never exposes gold/scoring |

## WP-D: commitment-linked feedback responsibilities (learner-owned)

| Step | Responsible party | Existing native capability / reference | Gap / prohibited shortcut |
|---|---|---|---|
| Detect inconsistency | Learner | R12 `observe_acquire` conflict record; journal | R12 currently records conflict while retaining old commitment; interface must not claim resolved |
| Reconsider previous commitment | Learner | Explicit `retract(tokens)`; 090R1/090R4 historical references separate | No commitment registry/automatic reconsideration loop; adapter must not retract or repair |
| Investigate relevant evidence | Learner | R12 evidence_need; 144B/145B probes; HRL/Frontier evidence access | No unified active acquisition loop for arbitrary feedback |
| Generate alternative hypotheses | Learner | HypothesisGenerator/DiscoveryRuntime bounded single-frame | Limited multi-event/context/counterfactual remapping; no hidden generation by interface |
| Verify alternatives | Learner | ObservableVerifier, frozen HRL selector, public-state replay | Verification limited to observed primitives; HRL capacity 16 |
| Revise/retract/retain/abstain | Learner | `retract`, prediction/equivalence no_commitment options | R12 conflict retains old commitment; R169-A exposed false accepts; no unified policy |
| Preserve unrelated knowledge | Learner/lifecycle | Per-schema key retract; per-component journals | No formal rollback/cascade/unrelated-knowledge test in R12; required in future conformance |

## Prohibited responsibility transfers

- Tutor/interface may not supply target semantic roles, hidden parse trees,
  corrective hypotheses, semantic repairs, answer keys, evaluator scoring or
  predetermined conclusions as learner cognition.
- Tutor feedback is supplied information; it is never silently promoted to
  independently verified knowledge.
- Evaluator does not perform cognition for TRIL; owns examination
  construction, gold custody, scoring and independent interpretation.
- Adapters perform representation-preserving serialization and lifecycle only;
  they do not infer meaning or synthesize missing cognitive mechanisms.
- HRL/Frontier and independently grounded evidence remain accessible even when
  linguistic interpretation fails; no parser/semantic veto.
