# NEXUS-170-DESIGN-B-R2R2-R1 — Lifecycle Integrity Contract

**Status:** `PROPOSED_RESOLUTION` / `REQUIRES_JOINT_APPROVAL`; DESIGN ONLY;
`joint_approval=PENDING`; `native_adapter_authorization=NOT_GRANTED`;
native adapter `NOT_STARTED`; `native_inference=NOT_RUN`; `training=NOT_RUN`;
`independent_cognitive_evaluation=NOT_RUN`; `capability_promotion=NONE`.

This revision retains R2R1 manifest-completeness/state-separation corrections
and applies R2R2 Clarification D: `tril-state-v1` is persistent cognitive
**content** identity only; ownership/experimental scope, transport session,
snapshot/lifecycle transaction and continuation identities are independent
verified bindings. See `COGNITIVE_IDENTITY_CONTINUITY_REPORT.md`.

## 1. State categories and separate identities/digests

1. **Persistent cognitive learner state (mutable):** acquired knowledge,
   learner-owned commitments, evidence associations, persistent educational
   memory and semantic journals. Content identity: persistent cognitive-content
   digest `tril-state-v1` over content only (**excludes experiment/learner/run/
   session/arm/seed identity tuple**, snapshot ids, admin/evaluator/transient
   state) + per-component raw journal byte hashes + `tril-mutable-state-v1`
   snapshot-binding manifest (stable ownership scope + content digest + admin/
   component hashes). Ownership/experimental scope `(experiment_id, learner_id,
   run_id, arm_id, seed)` and snapshot identity tuple (including `session_id`)
   are independently verified bindings; identical content hashes alone do NOT
   authorize cross-learner/arm/run/experiment/seed restoration. Only changed
   through declared teach/observe/feedback operations; **frozen during
   examination**. Unchanged content retains the same `tril-state-v1` digest
   across an authorized cold-reload session change (D01–D12).
2. **Administrative protocol state (mutable):** request correlation, replay
   protection, event-deduplication records, transport bookkeeping, lifecycle
   transaction metadata and verified cold-reload continuation records.
   Identity: `tril-admin-state-v1` digest (recorded as
   `event_ledger_sha256` in snapshot manifests) and raw bytes of admin ledger
   files. **Separate from `tril-state-v1`**; may legitimately change during an
   examination query (e.g., recording a read-only query/replay entry) without
   changing persistent cognitive knowledge. Administrative state must never be
   exposed as educational evidence/knowledge to the learner and cannot become a
   hidden source of educational knowledge.
3. **Frozen components (immutable):** native cognitive mechanisms/source,
   frozen HRL/Frontier checkpoints and required implementation artifacts,
   immutable experimental configuration. Identity: `tril-manifest-v1` over
   exact artifact byte SHA-256 hashes and `architecture_baseline`/
   `core_hash`/`core_hashes`. Never mutated by education; lifecycle verifies
   unchanged before/after and across save/cold reload.
4. **Evaluator-owned state:** examination records, scoring/gold keys,
   independent audit logs and hidden examination material. Custody stays with
   the independent evaluator; never part of learner state/admin state or
   snapshot inventory; learner access prohibited; evaluator state is not
   written into learner accounts.
5. **Transient cognition:** working hypotheses, temporary reasoning structures,
   intermediate computations, temporary investigation plans/bindings/HRL
   activations. Allowed during read-only examination; never part of persistent
   cognitive state, admin state or any persistent digest; discarded after
   operation/episode. Persistent-state immutability checks must not prohibit
   transient cognition.

Separate digest scopes (see `CANONICAL_SERIALIZATION_SPEC.md`):
`tril-state-v1` (persistent cognitive content only, no ownership/session
fields), `tril-admin-state-v1` (administrative protocol state),
`tril-manifest-v1` (frozen components), `tril-mutable-state-v1` (ownership-
scoped mutable manifest projection), `tril-snapshot-manifest-v1` (full
snapshot manifest including session/snapshot ids), `tril-event-v1`,
`tril-request-v1`, `tril-response-v1`, `tril-evidence-v1`,
`tril-continuation-v1` (ownership + old/new session + snapshot + content/
admin/frozen digest binding). Ownership/experimental scope fields are
`experiment_id`, `learner_id`, `run_id`, `arm_id`, `seed`; transport session
`session_id` and `snapshot_id`/`continuation_id` belong to snapshot/lifecycle
binding, never to `tril-state-v1`.

**Cognitive journals vs evaluator audit logs:** learner persistent journals
belong to persistent cognitive state; evaluator-owned audit logs, gold keys
and scoring stay in evaluator custody, are not learner knowledge, not part of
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
- Record baseline identity, persistent state hash, admin ledger initial state,
  capability declaration and event ledger initial state; reset must not mutate
  frozen mechanisms/historical artifacts.
- Reset confirmed response must reflect actual new state hash/core hash; schema
  cannot verify authenticity—lifecycle recomputes.

## 3. Save lifecycle requirements and snapshot manifest completeness

- Snapshot must be a consistent persistent-state snapshot: all required
  component journals + admin event ledger + manifest written durably; snapshot
  identity includes snapshot_id, experiment/learner/run/session/arm, seed,
  core_hash, state_hash, component_hashes and R2R1 manifest fields
  (`frozen_component_manifest_sha256`, `mutable_state_manifest_sha256`,
  `event_ledger_sha256`).
- **Expected inventory is established independently of the supplied manifest.**
  The adapter/lifecycle resolves the approved baseline manifest by
  `architecture_baseline.identifier`/`core_hash`/`core_hashes` and the declared
  enabled components, and derives:
  - **required frozen-component artifacts** (approved baseline frozen
    source/checkpoint files);
  - **required persistent learner-state artifacts** (per enabled component
    journals, e.g. L associations+memory, W/P/C journals, S/Tier4 lexicons,
    R12 hypothesis journal);
  - **required administrative artifacts** (durable event ledger/correlation
    records);
  - **explicitly optional artifacts** (e.g. diagnostic cache/notes; may be
    absent; if present must be inventoried and verified);
  - **state-dependent artifacts with documented inclusion conditions**
    (component journals are required if and only if the component is enabled
    in the declared baseline/initial state; see
    `SNAPSHOT_MANIFEST_REQUIREMENTS.json`);
  - **evaluator-owned administrative logs** (explicitly forbidden in learner
    snapshot inventory; custody remains evaluator-side).
- **Manifest completeness gate:** a snapshot MUST NOT be accepted merely
  because every file it lists has a valid hash. Before any restoration step,
  lifecycle must verify:
  - manifest schema version and full snapshot manifest digest
    (`tril-snapshot-manifest-v1`) over canonical manifest bytes;
  - expected artifact completeness against the independent inventory; missing
    required artifacts reject (`missing_required_artifact`), including
    correctly-hashed but incomplete manifests;
  - unique normalized artifact identities (reject duplicate manifest paths and
    case-insensitive collisions) and no path traversal/absolute/backslash/
    drive/control paths;
  - defined symlink handling: reject any symlink/reparse point; never follow
    symlinks during verification/restoration;
  - explicit handling of unexpected artifacts: reject unknown/unlisted paths
    fail-closed; actual files and manifest entries must correspond exactly;
  - valid artifact raw byte hashes (`SHA-256` exact file bytes, no
    canonicalization) for every listed file, and approved frozen baseline
    hashes for frozen files;
  - correct frozen-component identity (`core_hash`/`core_hashes`/baseline
    identifier) and correct persistent learner-state identity (state hash
    independently recomputed from actual persistent cognitive state);
  - correct learner/experimental scope (full identity tuple; wrong learner or
    session/arm/experiment/run/seed fails closed);
  - correct admin ledger digest (`tril-admin-state-v1`) and mutable manifest
    digest (`tril-mutable-state-v1`); correct `component_hashes` matching raw
    component journal bytes;
  - no evaluator-owned artifacts in learner snapshot.
- **Path/traversal/symlink handling:** manifest paths are normalized relative
  POSIX paths via TRIL-CJ-1 path rules; reject traversal (`..`), absolute paths,
  drive letters, backslashes, dot segments, control chars; reject symlinks and
  case-insensitive path collisions; host path resolution must stay under the
  isolated snapshot root.
- **Fail-closed restoration semantics:** validate the full manifest and all
  hashes/identities BEFORE applying any file; reject invalid snapshots before
  any simulated restoration step (`M12`); **no partial restoration** after
  failed verification; failed save leaves prior valid snapshot intact and never
  advertises a partial snapshot as complete. **Native atomic multi-journal
  save/restore and crash-safe restoration remain implementation requirements
  for the future adapter, not validated native capabilities here.**

## 4. Cold reload lifecycle requirements

- Fresh process/runtime; independent verification of manifest schema/profile/
  version, identity tuple, frozen component manifest byte hashes, mutable
  component/journal byte hashes, state digest, administrative ledger digest,
  snapshot_id, manifest completeness, path/symlink safety and approved baseline
  identity before loading.
- Load components in declared dependency order (L→W→P→C→S/TIER4; R12
  independent) and reject corrupted/mismatched/traversal/symlink/incomplete
  snapshots before applying any state.
- Reject wrong learner/arm/session/experiment/run/seed/core/hash, unexpected or
  missing required artifacts, wrong `component_hashes`, wrong manifest digest,
  wrong frozen identity and incompatible manifest format/profile (fail closed);
  **no partial restoration after failed verification**. Fresh process must
  reproduce persistent cognitive state digest and predictions; admin replay
  ledger and authorized continuation record restored consistently.
- A legitimate cold reload may establish a **verified continuation record**
  allowing a new runtime `session_id` bound to old/new session + ownership
  scope + snapshot identity + **content digest `tril-state-v1`** + core/frozen/
  mutable/admin digests (see `IDENTITY_AND_REPLAY_CONTRACT.md` and
  `COGNITIVE_IDENTITY_CONTINUITY_REPORT.md`); unchanged acquired cognitive
  content retains the same content digest across that authorized session
  change. Unauthorized session changes remain rejected and replay protection
  survives cold reload. Snapshots with identical content but wrong learner/
  arm/run/experiment/seed are rejected by independent ownership binding (D04/
  D05/D09–D12).
- Lifecycle checks validate René-reported limitations explicitly:
  1. **syntactically valid but incorrect state hash** — schema pattern accepts
     any 64-hex; lifecycle recomputes `tril-state-v1` from actual persistent
     cognitive state and rejects mismatch (legacy L06 rejects, L07 correct
     accepts; manifest case M15).
  2. **syntactically valid identity belonging to another learner** — schema
     pattern accepts; lifecycle compares manifest identity tuple with current
     request/runtime identity and rejects mismatch (legacy L05; manifest M09).
  3. **omitted required artifact with valid hashes for listed files** —
     lifecycle compares against independent expected inventory and rejects
     missing required artifacts (manifest M02/M08/M12).
- Explicit distinction: **JSON Schema validation ≠ runtime lifecycle
  validation.** Schema enforces structure/patterns/status conditionals; actual
  state authenticity, snapshot identity equality, manifest completeness, byte
  hashes, cold process load, traversal/symlink checks and atomicity are runtime
  lifecycle controls. The synthetic reference checker (`tests/lifecycle_reference.py`,
  fixture cases L01–L11 preserved plus R2R1 I01–I16/S01–S06/M01–M19 and R2R2
  D01–D12 cognitive-identity continuity cases) is test-only and is not a native
  adapter or evidence of native lifecycle enforcement.

## 5. Native integration status and scope

Existing native capabilities: per-component `journal()/save/load` and R12
cold-child precedent (historical R12R1 report: cold-reload child returncode 0,
predictions equal, verified true; read-only evidence, not rerun here).
Missing lifecycle infrastructure: unified reset/baseline manifest, canonical
state implementation, atomic multi-journal save/reload, durable admin/event
ledger, manifest/byte verifier, isolation namespace manager, production
cold-child harness, symlink-safe snapshot root handling and verified
continuation persistence. This task does not implement them; `Tier 4 native
integration=NOT_RUN`. `M1_CONTRACT_INTEGRITY_AND_LEARNER_BASELINE_READY_FOR_JOINT_REVIEW`
never implies lifecycle enforcement or adapter implementation.
