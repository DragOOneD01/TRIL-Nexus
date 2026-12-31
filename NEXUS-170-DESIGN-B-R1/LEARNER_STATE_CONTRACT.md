# NEXUS-170-DESIGN-B-R1 — Learner State Contract

**Design only.** `execution_scope: DESIGN_ONLY` · `joint_approval: PENDING` ·
`native_conformance: NOT_RUN` · `cognitive_evaluation: NOT_RUN` ·
`promotion: NONE`.

## 1. Three-way state distinction (preserved from DESIGN-B)

| Category | Examples | Mutability | Persist / hash / reset / restore / discard |
|---|---|---|---|
| **Immutable cognitive mechanisms** | frozen L/W/P/C/S/Tier4/R12/HRL code/checkpoints, VM/verifier mechanisms, validated competency algorithms | Immutable; never educational mutation | Hash code/checkpoint in baseline manifest; lifecycle must verify unchanged before/after; never reset as knowledge; never discarded; zero weight updates |
| **Mutable acquired knowledge** | L orthographic associations; W lexical; P phrase concepts; C structures; S/Tier4 semantic atoms/lexicon; acquired schemas/relations; evidence provenance; hypotheses/commitments; conflicts/retractions; persistent journals | Mutable only through declared teach/observe/feedback operations | Canonical state hash over deterministic serialization (proposed algorithm); persisted in isolated learner journals; reset to declared baseline; restored on reload; discarded only by explicit reset |
| **Transient cognitive activity** | temporary hypotheses, working memory, HRL activations, evidence investigation, temporary bindings, internal verification, reconsideration within current episode | Ephemeral per operation/episode; may change during read-only reasoning | Not persisted in examination; not part of persistent state hash; discarded after operation/failure; recomputable on reload; not reset as knowledge |

Immutable mechanisms and mutable acquired knowledge must never be conflated.
Read-only examination freezes **persistent acquired knowledge**, not transient
cognitive activity.

## 2. Examination read-only semantics

- During evaluation (`examination_mode.is_examination=true`,
  `state_mutation_allowed=false`) the learner may form temporary hypotheses,
  use working memory, activate native HRL, investigate public evidence, create
  temporary bindings, verify internally and reconsider within the current
  reasoning episode.
- Persistent knowledge modification during examination is forbidden:
  `state_hashes.before == state_hashes.after` and no journal write may occur.
  Any persistent mutation is a `protocol_violation`.
- This equality is a **lifecycle check**; JSON Schema can only constrain fields,
  readonly constants and statuses. It cannot compare before/after hashes.
- `queryResponsePayload` requires `read_only_confirmed:true` and before/after
  hash fields; `inspectResponsePayload` requires `state_hash_unchanged:true`.
  These are declarations, not proof; independent lifecycle verification is
  required.

## 3. Baseline, state hash and identity

- **Baseline manifest:** architecture identifier, component code/checkpoint
  SHA-256 hashes, frozen artifact refs, declared initial learner journals or
  fresh declarations, seed, experiment/learner/run/arm/session identity.
- **Canonical state hash:** proposed `sha256-canonical-json-proposed` over an
  approved deterministic serialization of persistent learner journals/evidence
  provenance, excluding transient state and evaluator gold. Exact
  canonicalization remains an open joint decision.
- **Core hash:** immutable mechanism identity; reset `expected_core_hash` and
  envelope `architecture_baseline.core_hash`/`core_hashes` must be verified
  against actual frozen artifacts by lifecycle (schema has no cross-field hash
  equality).
- **Snapshot manifest (`reloadPayload.manifest`):** required snapshot_id,
  experiment/learner/run/session/arm identity, seed, state_hash, core_hash,
  component_hashes. Request/response envelope identity and manifest identity
  must match in lifecycle; mismatch fails closed.

## 4. Reset, save, reload, discard, failure

- **Reset:** fresh isolated runtime/journals with `scope:"arm_session"`,
  `fresh_memory:true`, declared initial baselines for all seven components, or
  declared-baseline load only after manifest/hash verification. Never mutate
  frozen mechanisms or prior runs.
- **Save:** response supplies snapshot_id plus state/core hashes and identity;
  should be backed by manifest (required on reload). Per-component save exists
  natively; atomic multi-journal snapshot is not implemented.
- **Reload:** requires snapshot_id + manifest; no `verify_hashes` bypass exists;
  integrity verification is mandatory; `cold_process` is supported as a
  declared flag; identity mismatch must fail closed with error statuses and no
  partial restore. Atomic multi-journal restore remains lifecycle/future work.
- **Discard:** transient operation state is discarded after each operation
  unless explicitly committed to learner journals; examination discards all
  transient state while proving persistent hash unchanged.
- **Failure:** failed operation must not corrupt prior journals; if partial
  mutation occurs, fail closed and report state hashes; rollback/recovery is a
  future lifecycle/adapter requirement, not claimed as implemented.

## 5. Session/arm/learner isolation

- Namespaces are keyed by full identity tuple; no shared mutable store across
  arms/learners; evidence/context references scoped to same namespace; cross-arm
  and cross-session access rejected.
- Native reality: R12 state is per runtime/journal/run folder; R12R1 cold child
  uses separate process/output folder; L/W/P/C/S journals are per-version files;
  HRL checkpoints are read-only. There is **no unified multi-learner isolation
  /merge/evidence-scope API** yet. This contract requires it; it does not
  implement it.

## 6. Component persistence reality

| Component | Persistent acquired state | Native persistence | Unified canonical state hash |
|---|---|---|---|
| L | letter-concept associations | `journal/save/load` | per-journal only; no global hash |
| W | word-form→concept associations/conflicts | `journal/save/load` | per-journal only |
| P | phrase concepts | `journal/save/load` | per-journal only |
| C | structure concepts | `journal/save/load` | per-journal only |
| S/Tier4 | semantic lexicon/conflicts/retractions | `journal/save/load` | per-journal only |
| R12 | schemas/acquisitions/conflicts/retractions/history | `journal/save/load`, cold child pattern | per-journal only |
| HRL/mechanisms | immutable code/checkpoints | read-only hash checks | baseline hashes only, not learner state |

## 7. Honest limitations

R12 conflict records conflict but currently retains old commitments; R169-A
exposed false accepts; 090R1/090R4 historical reconsideration references are
not a unified loop. No state persistence execution wrapper, atomic snapshot,
canonical state hash, isolation manager or read-only enforcement process is
implemented in this design task. `Tier 4 lifecycle = NOT_RUN —
REQUIRES_NATIVE_ADAPTER`.
