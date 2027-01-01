# NEXUS-170-DESIGN-B-R2R2-R1 — M1 Implementation Scope (unchanged from R2R1)

**Status:** DESIGN ONLY; `native_adapter_authorization=NOT_GRANTED`;
`native_adapter_implementation=NOT_STARTED`;
`native_inference=NOT_RUN`; `training=NOT_RUN`;
`independent_cognitive_evaluation=NOT_RUN`; `joint_approval=PENDING`;
`capability_promotion=NONE`.

## 1. Goal and baseline

M1 is enabling infrastructure for TRIL to acquire, retain, mobilize and combine
cognitive competencies through education and demonstrate them in independent
examinations. It is not general intelligence and not an HRL redesign. No
native adapter or cognitive capability is implemented in this task.

Exact verified baseline (`CURRENT_LEARNER_BASELINE.json`/`.md`): L, W, P, C, S
and R11 Tier-4 component runtimes with JSON journals; standalone R12/R12R1
`DiscoveryRuntime` with its own journal; frozen HRL/Frontier selector invoked
only inside R12/R12R1/R169A discovery; NEXUS-169A evaluates only R12R1;
NEXUS-169B compares frozen result rows only. **No single existing native
learner entry point exposes the eight required educational operations.**
Future M1 adapter scope is therefore minimal integration/routing/lifecycle/
accounting over existing native callables, not a new cognitive layer.

## 2. Proposed M1 native scope (only after explicit joint approval)

Supported by existing native mechanisms/adapter lifecycle:

- isolated `reset` with declared component baselines and fresh isolated state;
- bounded `teach` routed to existing L/W/P/C/S/Tier4 component callables;
- bounded `observe` routed to existing R12 public before/after/token callables;
- supported structured diagnostics/queries (`structured_native_probe`:
  controlled_tokens/structure_claim/equivalence) routed to W/P/C/S/R12;
- `inspect` allow-listed diagnostic-only view (non-mutating; outside decisions);
- `save` per-component journals + complete manifest/state/admin/byte hashes
  (`SNAPSHOT_MANIFEST_REQUIREMENTS.json`, independent expected inventory);
- cold `reload` in fresh process with independent manifest/identity/hash
  verification, fail-closed no partial restore, verified continuation;
- durable administrative event ledger/idempotency/correlation separate from
  persistent cognitive state.

Partial/unsupported in M1 (must stay visible):

- `feedback`: evidence-only public feedback/challenge supported where adapter
  can route; commitment-linked feedback and autonomous reconsideration are
  **partial/unsupported** because native R12 records conflict but preserves
  old commitment, retract is manual, and no unified reconsideration loop
  exists. Manual retraction must not be reported as autonomous revision.
  Unsupported feedback behavior is exposed, not simulated.
- `query` raw-language examination: **unsupported** for current native chain
  (no validated raw-English parser/front-end); returns honest
  `unsupported`/abstain with evidence_need, never fabricated answer. No parser,
  transformer, external LLM or hidden semantic front-end is introduced.
- `capability_declaration` includes `raw_language_exam=unsupported` and
  `autonomous_reconsideration=unsupported`.

## 3. Adapter responsibilities (no cognition)

The future adapter may: route operations to exact native callables; validate
profile/version/complete identity scope/request shape; maintain lifecycle,
separate persistent cognitive vs administrative state, durable event ledger
and verified continuation records; meter resource/evidence accounting;
serialize native journals and complete manifests; enforce read-only exam
wrapper, path/symlink safety and independent manifest/byte/identity/hash
verification; expose honest native statuses/errors/unsupported. It must not:
generate hypotheses or target semantic roles; select candidate interpretations;
parse raw language; repair representations; perform evaluator reasoning;
retract/replace/accept corrections on learner's behalf; use admin/evaluator
state as educational evidence; modify frozen mechanisms/checkpoints; rewrite
native serialization formats; or simulate cognitive success.

## 4. Missing lifecycle infrastructure (future implementation, separate approval)

Unified runtime container/reset/baseline manifest; canonical persistent/
admin state digest + manifest implementation (TRIL-CJ-1); atomic
multi-journal save/reload and production cold-child harness; independent
expected-inventory manifest verifier; symlink-safe isolated snapshot root and
fail-closed no-partial-restore restoration; durable admin event ledger/replay
correlation and verified continuation persistence; shared teach/observe/
feedback/query routing; item-level evidence/resource ledger; multi-learner/
session/arm/experiment/run/seed isolation manager; read-only exam enforcement
process; allow-listed inspect serializer/redaction; capability/status mapping
adapter; raw-language front-end (separate future task, not M1); commitment
registry/reconsideration (native cognitive development, not M1 adapter).

## 5. Out of scope / prohibited in this task

Native adapter implementation, native inference, training/fine-tuning,
cognitive experiments, modification of historical mechanisms/checkpoints/
journals, new parsers/transformers/cognitive modules, external runtime LLM,
sealed examination access, historical HRL redevelopment, simulated cognitive
success, capability promotion, automatic commit/push. Tier 4/5 remain
`NOT_RUN`.
