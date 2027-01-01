# NEXUS-170-DESIGN-B-R2R1 — Native Integration Boundaries

**Status:** DESIGN ONLY; `joint_approval=PENDING`;
`native_adapter_implementation=NOT_STARTED`; `native_inference=NOT_RUN`;
`training=NOT_RUN`; `independent_cognitive_evaluation=NOT_RUN`;
`historical_mechanisms_modified=NONE`; `capability_promotion=NONE`.

## 1. What actually exists today (verified static call-path boundaries)

1. **Frozen L→W→P→C→S/Tier chain:** NEXUS-167R5 L, R6 W, R7 P, R8 C, R9 S and
   R11 Tier-1..4 are separate Python runtime classes with JSON journal
   `journal()/save/load` methods. Higher stages accept lower-stage runtime
   instances/journal data through constructors (for example
   `PhraseConceptRuntime(word_memory=...)`,
   `StructureConceptRuntime(phrase_runtime=...)`,
   `SemanticRuntime(structure_runtime=..., lexicon=...)`). The chain links
   constructed objects in experiment scripts; there is no single persistent
   learner facade exposing reset/teach/observe/feedback/query/inspect/save/
   reload.
2. **R12/R12R1 discovery boundary:** `DiscoveryRuntime` is a standalone
   in-memory runtime with its own JSON journal. It does not import or call
   L/W/P/C/S/Tier lever runtime classes in its runtime methods. NEXUS-167R12/run.py
   imports L/W/P/C/S/Tier classes only inside `_build_frozen_runtime()` and
   retention checks; R12 discovery/observation/query runs on tokens + public
   before/after inventory states. R12 owner runs call the frozen HRL Frontier
   selector through a local closure (`frontier126.FrontierEvidenceSelector` +
   `relational128.LocalRelationalSelector`); the selector is not part of the
   L/W/P/C/S/Tier call graph.
3. **HRL/Frontier boundary:** `nexus039_frontier_core.FrozenFrontierEngine`
   wraps frozen checkpoints (`core`, `head`, `controller`, `verifier`) with
   pinned SHA-256 hashes; `FrontierEvidenceSelector` builds evidence graphs and
   `LocalRelationalSelector` calls it during R12/R12R1/R169A discovery. HRL is
   a **selector** only: generation is `HypothesisGenerator` and verification is
   `ObservableVerifier`/public state replay. HRL is not invoked by L/W/P/C/S/
   Tier-4 operations and does not by itself establish general language
   understanding or autonomous revision.
4. **NEXUS-168/169 boundary:** NEXUS-168-AUDIT and NEXUS-169-AUDIT are
   read-only design/inventory audits. NEXUS-169A instantiates only R12R1
   `DiscoveryRuntime` + frozen HRL for a harder synthetic exam. NEXUS-169B is a
   read-only comparison of frozen per-item results and historical checkpoints;
   it does not execute a unified learner. Its current-validated-native-chain
   raw-language arm honestly reports unsupported/abstention (0 answers,
   100% abstention) because no validated raw-language interface exists.
5. **Persistence boundary:** each component writes its own JSON journal via
   `save(path)` and loads via `load(path,...)`. R12R1 and NEXUS-169A launched a
   cold child that reloaded the R12 journal without gold and reproduced
   predictions historically. There is **no** unified atomic multi-journal
   save/reload, no complete expected-inventory manifest verifier, no canonical
   `tril-state-v1` implementation in native code, no durable event ledger, no
   administration/cognitive state separation in native code, and no
   continuation-record implementation.
6. **Examination boundary:** native stage exams are experiment scripts with
   separate sealed gold/evaluator code (e.g., `exams167r5.py`..tier4,
   `exams167r12.py`, `exams169a.py`). There is no runtime read-only examination
   wrapper/process flag for a unified learner; `query` schema flags are contract
   declarations and must be enforced by the future adapter. R2R1 never accesses
   or generates independent sealed examinations.

## 2. Mandatory conclusion

**No single existing native learner entry point exposes the eight required
educational operations.** The current validated chain is a set of component
capabilities and experiment harnesses, not a unified native learner. The future
M1 adapter's job is deliberately bounded to **integration and lifecycle
enforcement over existing native callables**, not new cognition.

## 3. Allowed future M1 adapter responsibilities (after explicit approval)

- Construct/load exact frozen native component instances under verified
  `architecture_baseline`/declared initial baselines in an isolated
  experiment/learner/run/session/arm/seed namespace.
- Route `reset`, `teach`, `observe`, `feedback`, structured `query`, `inspect`,
  `save` and cold `reload` to the exact mapped native callables in
  `NATIVE_OPERATION_MAPPING.json`; preserve raw inputs and native return values
  without hidden semantic conversion.
- Validate profile/version/schema/identity tuple, full exit/path/symlink safety,
  snapshot inventory completeness and raw byte hashes, canonical
  `tril-state-v1` vs `tril-admin-state-v1` digests, frozen/mutable/snapshot
  manifests, fail-closed no-partial-restore, verified continuation records,
  durable event ledger/idempotency and correlation.
- Maintain item-level evidence/resource accounting, capability/status mapping,
  read-only examination wrapper, allow-listed inspect redaction and flags for
  unsupported/partial outcomes.
- Expose honest native outcomes (`supported/partial/unsupported/abstain`), and
  report design/Tier4/Tier5 statuses separately.

## 4. Forbidden adapter behavior (must not cross these boundaries)

- No new parser, transformer, LLM, external runtime inference, hidden symbolic
  solver, semantic switchboard or external tutor/agent as a component.
- No generating hypotheses/target roles/interpretations, no parsing raw English
  into hidden logical forms, no repairing/retracting/replacing commitments or
  forcing abstention on the learner's behalf; learner remains responsible for
  its conclusions through native mechanisms/evidence.
- No linguistic mechanism as mandatory veto over HRL/Frontier access to
  independently grounded evidence; HRL/Frontier remains cognitive backbone.
- No mutation of frozen native source/checkpoints/journals, no rewriting native
  serialization formats to satisfy canonicalization, no use of
  administrative/evaluator state as educational evidence.
- No claim that schema validation, synthetic reference checkers, retention
  gates, structured diagnostics, manual retraction or HRL selection establish
  native lifecycle enforcement, raw-English comprehension, autonomous
  reconsideration or capability promotion.
- No access to independent sealed examination items/keys; no capability
  promotion from design validation (`capability_promotion=NONE`).

## 5. Known boundary gaps that remain for future implementation (Tier 4 NOT_RUN)

Unified runtime container/reset API; shared teach/observe/feedback/query
routing; commitment registry/reconsideration loop (native cognitive work, not
adapter scope); durable admin event ledger + correlation/replay protection;
canonical persistent/admin state serialization and manifest builder; atomic
multi-journal save and production cold-child/reload harness; symlink-safe
isolated snapshot root and independent expected-inventory verifier; allow-listed
inspect/redaction; read-only examination enforcement process; capability/status
mapping & evidence/resource accounting; verified cold-reload continuation
records. Raw-language front-end and autonomous reconsideration are separate
future capabilities and are **not** part of M1 scope.
