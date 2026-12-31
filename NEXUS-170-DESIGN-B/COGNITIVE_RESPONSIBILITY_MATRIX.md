# NEXUS-170-DESIGN-B — Cognitive Responsibility Matrix

**Design only; no implementation/conformance claim; `promotion=NONE`.**

| Operation | Tutor | Interface / adapter | Learner (native TRIL) | Evaluator |
|---|---|---|---|---|
| reset | Supplies declared public baseline/curriculum provenance only | Validates baseline/core hash, creates isolated session/arm namespace, no cognition | Native runtime constructors/load implement fresh baseline; no reset callable yet | Holds baseline registry/exam custody; verifies core hash/identity |
| teach | Supplies public explicit form–meaning lessons/supplied annotations; never hidden hypotheses/repairs | Maps lesson wire representation to native L/W/P/C/S calls; no semantic conversion beyond declared public curriculum fields | Native L/W/P/C/S acquire/learn/compose/ground using existing callables; owns verification/conflict/recovery | May supply public COGS train/dev material; owns held-out exam/key custody |
| observe | Supplies public world observations (before/after/tokens) or legitimate surface text | Validates evidence/origin/scope; routes world_state to R12; marks text-only unsupported where native cannot interpret | R12 extract_delta/HypothesisGenerator/ObservableVerifier/DiscoveryRuntime/HRL selector acquire/verify/abstain | May provide public interaction observations; does not provide hidden role assignments |
| feedback | Supplies feedback type/note and public corrective evidence; no target hypothesis/repair/answer | Links target evidence/commitment ids; enforces referential integrity; routes only as feedback evidence, never performs reconsideration | Must detect inconsistency, investigate evidence, generate/verify alternatives, revise/retract/retain/abstain, preserve unrelated knowledge; current R12 only partial | Owns scoring/contradiction controls and custody of hidden answer keys |
| query | Supplies only public raw question/context; no gold/role assignment/LF | Enforces read-only exam mode, reference/evidence scope, validates response envelope; does not answer or parse for learner | Uses native learned competencies/HRL/evidence to answer, abstain, unsupported, etc.; no parser/semantic veto | Constructs items, supplies legitimate context, owns gold/scoring/custody |
| save | No cognitive role | Builds manifest/snapshot identity; serializes native journals; no learning | Native per-stage journal/save persists acquired knowledge/transient state according to state contract | May verify snapshot hashes/custody but cannot inject gold |
| reload | No cognitive role | Validates identity/hashes/dependency order, fresh process reload; no silent partial restore | Native load restores declared learner state; cold reload deterministic | May verify restored state/retention independently |
| inspect | No role | Allow-list diagnostic serialization/redaction; no decision input | Native journal introspection read-only; does not learn via inspect | May inspect declared diagnostics only; gold/scoring never exposed |

## Commitment-linked feedback responsibilities (WP-D)

| Step | Responsible party | Existing native capability | Gap / dishonest shortcut prohibited |
|---|---|---|---|
| Detect inconsistency | Learner (native) | R12 `observe_acquire` conflict status; journal conflict record | R12 currently records conflict but preserves old commitment; interface must not declare inconsistency resolved |
| Reconsider previous commitment | Learner | explicit `retract(tokens)`; 090R1/090R4 reconsideration references separate | No commitment registry or automatic reconsideration loop; adapter must not retract/repair on learner's behalf |
| Investigate relevant evidence | Learner | R12 `evidence_need`; 144B/145B reference probes; HRL/evidence access | No unified active evidence-acquisition loop in R12 for arbitrary feedback |
| Generate alternative hypotheses | Learner | `HypothesisGenerator` / `DiscoveryRuntime` (bounded single-frame) | Cannot handle multi-event/context/counterfactual remap/new template fully (R169-A); no hidden generation by interface |
| Verify alternatives | Learner | `ObservableVerifier`, frozen HRL selector, public-state replay | Verification limited to declared observation primitives; HRL graph capacity 16 |
| Revise/retract/retain/abstain | Learner | `retract`, `predict_sentence`/`equivalent` no_commitment | No unified recovery policy; R169-A invalid-slot false accepts; must report honestly |
| Preserve unrelated knowledge | Learner / lifecycle | per-schema key retract; per-component journals; no cross-schema mutation | No formal rollback/cascade/unrelated-knowledge test in R12; future conformance must test it |

## Explicitly prohibited responsibility transfers

- Tutor/interface may not supply target semantic roles, logical-form interpretation,
  hidden parse trees, corrective hypotheses, semantic repairs, answer keys or
  scoring decisions as learner cognition.
- Evaluator may not perform cognition on behalf of TRIL or expose gold/scoring to
  the learner; it owns examination construction, scoring and independent
  interpretation.
- Interface adapters may translate *representations* and manage lifecycle only;
  they must not synthesize missing cognitive mechanisms or convert raw English
  text into hidden structured states.
- HRL/Frontier and independent evidence remain accessible even when linguistic
  interpretation fails; no parser/semantic layer can veto access.
