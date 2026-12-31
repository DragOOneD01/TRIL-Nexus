# NEXUS-170-DESIGN-A — Learner State Contract (PROPOSED)

**Design only — not implemented, not conformance-tested, `promotion=NONE`.**

## 1. State model and isolation

- A learner state is identified by `(experiment_id, learner_id, run_id)` and
  consists of versioned journals for: L (`letter-associations`/orthographic
  memory), W (`word-memory`), P (`phrase`), C (`structure`), S/Tier4
  (`semantic-lexicon`) and R12 (`hypothesis-journal`).
- **Isolation rule:** each learner/run gets separate journal files and runtime
  instances; no process-global mutable store is shared between learners.
  Existing evidence: R12/R12R1 uses per-instance journals + fresh run folders;
  frozen HRL checkpoints are read-only and hash-verified.
- **Existing limitation:** there is no existing multi-learner/session/tenant
  isolation, merge, export/import or evidence-scope API; those are proposed
  contract requirements, not implemented capabilities.

## 2. Reset semantics (proposed; existing classification PARTIAL)

- `reset` with `mode="fresh"` creates new empty runtime instances at declared
  frozen baselines; `mode="from_declared_baseline"` loads declared initial
  journals identified by hashes.
- Reset MUST record declared initial knowledge/competency baselines for every
  stage and R12 (manifest hashes), learner id, experiment id, run id and seed.
- Reset MUST NOT mutate frozen architecture/checkpoints or prior runs, and MUST
  NOT load evaluator gold. Reset is a new state; prior journals are read-only.
- Existing native support: fresh constructors and `load` methods exist; there
  is no callable `reset` operation and no baseline declaration API yet.

## 3. Teaching, observation and evidence scope

- Each state transition records `before`/`after` canonical state hashes and
  consumed evidence references. The tutor supplies public evidence only
  (see `EVIDENCE_BOUNDARIES.md`); the learner generates hypotheses/repairs.
- Evidence scope is explicit per data item: `public_curriculum`,
  `public_observation`, or `examination_context`. Evidence outside the
  declared scope must be rejected/unsupported, not silently used.
- Offered versus consumed evidence must be counted separately in response
  `resource_consumption` and experiment logs.

## 4. Conflicts, retractions and recovery

- Existing R12 journals preserve `conflicts`, `retractions`, `acquisitions` and
  `discovery_history`; `retract(tokens)` removes a commitment and records the
  retraction; `SemanticLexicon.retract(concept)` does the same for lexicon.
- **Documented existing limitation:** R12 `observe_acquire` on a conflict
  records the conflict but preserves the old schema commitment; R169-A showed
  this can yield 4 false accepts on conflicted `plim` feedback. There is no
  contradiction-driven automatic rollback/recovery or previous-commitment
  reference in current runtime.
- Proposed contract policy (requires joint approval before implementation):
  feedback references `previous_event_id`/`commitment_ref`; response declares
  whether conflict was recorded, commitment retained, retracted, or abstained.
  No silent overwrite; no fabricated repair; HRL/evidence access remains.

## 5. Save / reload / cold restoration

- Existing per-component `journal()/save(path)/load(path)` and R12 cold-reload
  child are validated; R12R1 and R169-A cold predictions equal hot predictions.
- Proposed unified `save` produces a **manifest** containing schema version,
  component journal paths+SHA-256, state hash before/after, architecture
  baseline hashes, experiment/learner/run IDs, seed and evidence scope.
- Proposed `reload` validates manifest hashes/version/dependency order
  (L→W→P→C→S/Tier4; independent R12) and supports cold process restoration
  without gold. Journal version incompatibility must fail closed.
- State hash proposal: SHA-256 over canonical JSON (sorted keys, UTF-8,
  no NaN) of the manifest/journal semantic content; exact canonicalization
  must be jointly frozen before implementation.

## 6. Integrity and reproducibility

- Frozen artifacts/checkpoints hashes are verified before/after operation;
  no mutation is permitted to frozen lineage. Every operation response records
  baseline id/core hashes, seed, resource consumption and canonical state
  hashes.
- Determinism is required under same baseline/journals/seed/public evidence;
  resource bounds are declared in the request envelope. Unsupported stages
  and unequal effective exposure must remain visible in experiment records.

## 7. State lifecycle for experiment arms

The proposed interface must remain order-neutral so it supports:
Arm A cumulative L→W→P→C→S education; Arm B parallel form–meaning education;
Arm C matched shuffled-order education where prerequisites permit; no-teaching
control; selected-competency ablations; paired seeds; matched resource/exposure
budgets; offered vs consumed evidence accounting; retention and cold-reload
examinations. This contract does not implement any arm or curriculum.
