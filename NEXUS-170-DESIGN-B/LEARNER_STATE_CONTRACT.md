# NEXUS-170-DESIGN-B — Learner State Contract (PROPOSED, joint approval pending)

**Design only; `promotion=NONE`; no implementation/conformance claimed.**

## 1. State category separation

| Category | Examples | Mutability | Hash/persist/reset/restore/discard |
|---|---|---|---|
| **Immutable mechanisms** | frozen L/W/P/C/S/R12/HRL code/checkpoints; HRL parameters; native VM/verifier mechanisms; validated competency algorithms | Immutable; no mutation by education | Hash code/checkpoint/artifact identities in baseline manifest; not reset/restored as learner knowledge; verified unchanged before/after; discarded never |
| **Mutable acquired knowledge** | L orthographic associations; W lexical form→concept; P phrase concepts; C structures; S/Tier4 semantic atoms/lexicon; acquired schemas/relations; evidence provenance; hypotheses/commitments; conflicts/retractions; persistent memory journals (`nexus010`) | Mutable only through declared teaching/observation/feedback operations | Canonical state hash over semantic content(s); persisted in isolated learner journals; reset to declared initial baseline; restored on reload; discarded only by explicit reset/discard policy |
| **Transient cognitive state** | active hypotheses during a query; working memory; temporary bindings; investigation state; HRL activations/distances; intermediate reasoning/verification results | Ephemeral per operation; may change during read-only cognitive activity | Not persisted in examination; not part of persistent state hash; discarded after operation/failure; may be recomputed on reload; not reset as knowledge |

**Critical distinction:** frozen mechanisms are immutable, but acquired knowledge
stored in the learner journals is mutable educational state. They must never be
conflated.

## 2. Hashes, reset, restore, discard

- **Baseline manifest:** records architecture identifier, component code/checkpoint
  SHA-256 hashes, frozen artifact refs, initial learner journals (or fresh
  empty declarations), seed, experiment/learner/run/arm/session IDs.
- **Canonical state hash:** proposal `sha256-canonical-json-proposed` over an
  approved deterministic serialization of persistent learner journals/evidence
  provenance; excludes ephemeral transient state and evaluator gold. Exact
  canonicalization/fields require joint approval before implementation.
- **Reset:** fresh isolated runtime instances/journals with declared initial
  baselines; or declared-baseline load only if manifest/hash verification
  succeeds. Reset must not mutate frozen mechanisms or prior runs.
- **Save:** snapshot manifest containing state hash + core hash + identity
  (session/arm/seed/experiment/learner/run), component journal hashes, schema
  versions, evidence accounting, timestamp/provenance; no gold/evaluator keys.
  Atomic multi-journal snapshot is a proposal; current per-component save is
  not atomic.
- **Reload:** validate snapshot identity/hash/version/dependency order
  (L→W→P→C→S/Tier4; independent R12); mismatch or missing journal fails closed
  (no silent partial restore). Cold-process reload must reproduce state hash
  and predictions without gold; R12R1/R169-A cold child are reference precedents.
- **Discard:** transient operation state discarded after every operation unless
  explicitly committed to learner journals; examination must discard all
  transient working state while proving persistent state hash unchanged.
- **Failure handling:** failed teach/observe/feedback/query must not corrupt
  prior journals; if partial mutation occurs, fail closed and report state
  hashes; rollback/recovery policy is a future implementation requirement.

## 3. Session/arm isolation

- State namespace keyed by session/arm/experiment/learner/run; no shared mutable
  store across arms/learners; evidence/context references scoped to same
  namespace; cross-arm access rejected.
- Existing native reality: R12 state is per runtime instance/journal/run
  folder; R12R1 cold child uses separate process/output folder; L/W/P/C/S
  journals are per version/file; HRL checkpoints frozen read-only. There is no
  unified multi-learner isolation/merge/evidence-scope API yet (gap G09).
- Existing R12 contradiction limitation: conflict records conflict but retains
  old schema commitment; no automatic contradiction-driven rollback/recovery.
  This contract documents it and does not implement new recovery.

## 4. Hashing/persistence matrix by component

| Component | Persistent acquired state | Native persistence | Canonical state hash status |
|---|---|---|---|
| L | letter-concept associations / orthographic memory | `journal/save/load` | per-journal content; no canonical global hash |
| W | word-form→concept associations/conflicts | `journal/save/load` | per-journal content |
| P | phrase concept associations | `journal/save/load` | per-journal content |
| C | structure concept associations | `journal/save/load` | per-journal content |
| S/Tier4 | semantic lexicon entries/conflicts/retractions | `journal/save/load` | per-journal content |
| R12 | schemas/acquisitions/conflicts/retractions/history | `journal/save/load`, cold child | per-journal content |
| HRL/mechanisms | immutable checkpoints/code | read-only/hash-verified | baseline hashes only; not learner mutable state |

## 5. Examination read-only rule

Examination allows transient cognitive activity (hypotheses, HRL
activations, intermediate verification) but forbids persistent knowledge
modification. Therefore `state_hashes.before == state_hashes.after` and
`examination_mode.state_mutation_allowed=false`; any persistent mutation is a
protocol violation. HRL/evidence access remains available even if linguistic
interpretation fails. `inspect` is diagnostic-only and never a learner decision
input.
