# NEXUS-170-DESIGN-B-R2 — Lifecycle Integrity Contract

**Status:** `PROPOSED_RESOLUTION` / `REQUIRES_JOINT_APPROVAL`; DESIGN ONLY;
`joint_approval=PENDING`; native adapter `NOT_STARTED`; `native_inference=
NOT_RUN`; `training=NOT_RUN`; `independent_cognitive_evaluation=NOT_RUN`;
`capability_promotion=NONE`.

## 1. State categories and separate identities/manifests

1. **Frozen components (immutable):** native cognitive mechanisms/source,
   frozen HRL/Frontier checkpoints and required implementation artifacts,
   immutable experimental configuration. Identity: `tril-manifest-v1` over
   exact artifact byte SHA-256 hashes and `architecture_baseline`/
   `core_hash`/`core_hashes`. Never mutated by education; lifecycle verifies
   unchanged before/after and across save/cold reload.
2. **Mutable persistent learner state:** acquired knowledge, learner-owned
   commitments, evidence associations, persistent educational journals, and
   required event-deduplication ledger. Identity: full tuple + state/manifest
   digests (`tril-mutable-state-v1` and `tril-state-v1`) plus per-component raw
   journal byte hashes. Only changed through declared teach/observe/feedback
   operations; frozen during examination.
3. **Transient cognition:** working hypotheses, temporary reasoning structures,
   intermediate computations, temporary investigation plans/bindings/HRL
   activations. Allowed during read-only examination; never part of persistent
   state digest; discarded after operation/episode.

**Cognitive journals vs evaluator audit logs:** learner persistent journals
belong to mutable learner state; evaluator-owned audit logs, gold keys and
scoring stay in evaluator custody, are not learner knowledge, not part of
learner state digest, and never provide examination answers or future-learning
content to the learner.

## 2. Reset lifecycle requirements

- Verify frozen component identity/core hashes against baseline manifest; wrong
  core/profile/version rejected (`profile_not_supported`/protocol error).
- Verify experiment/learner/run/session/arm/seed identity and fresh isolation
  (`scope=arm_session`, `fresh_memory:true`).
- Construct isolated initial learner state with no unintended historical
  knowledge; explicit `declared_initial_baselines` for L/W/P/C/S/TIER4/R12 or
  verified declared baseline manifest.
- Record baseline identity/state hash, capability declaration and event ledger
  initial state; reset must not mutate frozen mechanisms/historical artifacts.
- Reset confirmed response must reflect actual new state hash/core hash; schema
  cannot verify authenticity—lifecycle recomputes.

## 3. Save lifecycle requirements

- Snapshot must be a consistent persistent-state snapshot: all required
  component journals + event ledger + manifest written durably; snapshot
  identity includes snapshot_id, experiment/learner/run/session/arm, seed,
  core_hash, state_hash, component_hashes and R2 manifest fields
  (`frozen_component_manifest_sha256`, `mutable_state_manifest_sha256`,
  `event_ledger_sha256`).
- Artifact byte hashes are raw SHA-256 of exact files; canonical manifest
  digest uses TRIL-CJ-1 domain separation. Manifest fields record exact
  included/excluded domains per `CANONICAL_SERIALIZATION_SPEC.md`.
- **Failure/atomicity behavior:** save must fail closed on write error/partial
  write; previous valid snapshot remains intact; no partial snapshot advertised
  as complete. Atomic multi-journal save is required of the future adapter and
  not implemented here. Durable event identity information is saved with the
  state so replay protection survives cold reload.

## 4. Cold reload lifecycle requirements

- Fresh process/runtime; independent verification of manifest schema, TRAIL
  profile/version, identity tuple, frozen component manifest byte hashes,
  mutable component/journal byte hashes, state digest, event ledger digest,
  snapshot_id and core hash.
- Load components in declared dependency order (L→W→P→C→S/TIER4; R12
  independent) and reject corrupted/mismatched/traversal/symlink snapshots
  before applying any state.
- Reject wrong learner/arm/session/experiment/run/seed/core/hash and any
  incompatible manifest format/profile (fail closed); **no partial restoration
  after failed verification**. Fresh process must reproduce state digest and
  predictions; replay ledger restored consistently.
- Lifecycle checks validate two René-reported limitations explicitly:
  1. **syntactically valid but incorrect state hash** — schema pattern accepts
     any 64-hex; lifecycle recomputes `tril-state-v1` from actual state and
     rejects mismatch (reference case L06; correct L07).
  2. **syntactically valid identity belonging to another learner** — schema
     pattern accepts; lifecycle compares manifest identity tuple with current
     request/runtime identity and rejects mismatch (reference case L05).
- Explicit distinction: **JSON Schema validation ≠ runtime lifecycle
  validation**. Schema enforces structure/patterns/status conditionals;
  actual state authenticity, snapshot identity equality, byte hashes, cold
  process load, traversal/symlink checks and atomicity are runtime lifecycle
  controls (test-only synthetic reference checker in runner; not a native
  adapter or evidence of native lifecycle enforcement).

## 5. Native integration status and scope

Existing native capabilities: per-component `journal()/save/load` and R12
cold-child precedent (historical R12R1 report: cold-reload child returncode 0,
predictions equal, verified true; read-only evidence, not rerun here). Missing
lifecycle infrastructure: unified reset/baseline manifest, canonical state
implementation, atomic multi-journal save/reload, durable event ledger,
manifest/byte verifier, isolation namespace manager and production cold-child
harness. This task does not implement them; `Tier 4 native integration=NOT_RUN`.
