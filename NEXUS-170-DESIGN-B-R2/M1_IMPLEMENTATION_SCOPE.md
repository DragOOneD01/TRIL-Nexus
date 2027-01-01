# NEXUS-170-DESIGN-B-R2 — M1 Implementation Scope

**Status:** DESIGN ONLY; `native_adapter_implementation=NOT_STARTED`;
`native_inference=NOT_RUN`; `training=NOT_RUN`;
`independent_cognitive_evaluation=NOT_RUN`; `joint_approval=PENDING`;
`capability_promotion=NONE`.

## 1. Goal

M1 is enabling infrastructure for TRIL to acquire, retain, mobilize and combine
cognitive competencies through education and demonstrate them in independent
examinations. It is not general intelligence and not an HRL redesign. No
nature adapter or cognitive capability is implemented in this task.

## 2. Proposed M1 native scope (only after explicit joint approval)

Supported by existing native mechanisms/adapter lifecycle:

- isolated `reset` with declared component baselines and fresh isolated state;
- bounded `teach` routed to existing L/W/P/C/S/Tier4 component callables;
- bounded `observe` routed to existing R12 public before/after/token callables;
- supported structured diagnostics/queries (`structured_native_probe`:
  controlled_tokens/structure_claim/equivalence) routed to W/P/C/S/R12;
- `inspect` allow-listed diagnostic-only view (non-mutating; outside decisions);
- `save` per-component journals + manifest/state/byte hashes + event ledger;
- cold `reload` in fresh process with independent verification, fail-closed
  no partial restore.

Partial/unsupported in M1 (must stay visible):

- `feedback`: evidence-only/challenge delivery supported where adapter can
  route; commitment-linked feedback and autonomous reconsideration are
  **partial/unsupported** because native R12 records conflict but preserves
  old commitment, retract is manual, and no unified reconsideration loop
  exists. Manual retraction must not be reported as autonomous revision.
  Unsupported feedback behavior is exposed, not simulated.
- `query` raw-language examination: **unsupported** for current native chain
  (no validated raw-English parser/front-end); returns honest
  `unsupported`/abstain with evidence_need, never fabricated answer. No parser,
  transformer, external LLM or hidden semantic front-end is introduced.
- full capability matrix includes `raw_language_exam=unsupported` and
  `autonomous_reconsideration=unsupported` in reset capability declaration.

## 3. Adapter responsibilities (no cognition)

The future adapter may: route operations to exact native callables; validate
profile/version/identity/request shape; maintain lifecycle/event ledger and
resource/evidence accounting; serialize native journals and manifests; enforce
read-only exam wrapper and identity/hash verification; expose honest native
statuses/errors/unsupported. It must not: generate hypotheses or target
semantic roles; select candidate interpretations; parse raw language; repair
representations; perform evaluator reasoning; retract/replace/accept
corrections on learner's behalf; modify frozen mechanisms/checkpoints; or
simulate cognitive success.

## 4. Missing lifecycle infrastructure (future implementation, separate approval)

Unified reset/baseline manifest; canonical state hash/manifest implementation
(TRIL-CJ-1); atomic multi-journal save/reload and cold-child production
harness; durable event ledger/replay correlation; item-level evidence ledger;
multi-learner/session/arm isolation manager; read-only exam enforcement
process; allow-listed inspect serializer/redaction; capability/status mapping
adapter; raw-language front-end (separate future task, not M1); commitment
registry/reconsideration (native cognitive development, not M1 adapter).

## 5. Out of scope / prohibited in this task

Native adapter implementation, native inference, training/fine-tuning,
modification of historical mechanisms/checkpoints/journals, new parsers/
transformers/cognitive modules, external runtime LLM, sealed examination
access, historical HRL redevelopment, simulated cognitive success, automatic
commit/push. No capability promotion from design validation.
