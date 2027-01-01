# René Joint Review Brief — NEXUS-170-DESIGN-B-R2R1 M1 Contract Integrity and Current Learner Baseline

**Status:** DESIGN ONLY; `joint_approval=PENDING`;
`native_adapter_implementation=NOT_STARTED`; `native_inference=NOT_RUN`;
`training=NOT_RUN`; `independent_cognitive_evaluation=NOT_RUN`;
`historical_mechanisms_modified=NONE`; `capability_promotion=NONE`.
Native source baseline `5334647cba1ce42146328754347ecf628b49901b`; local HEAD
`9b74b619d528dd175b4a8c35fbeb61341778d650` adds only design/audit packages (no
native source change). Evaluator Phase15/16 pinned
`61600d13970f1a258b73cf48118cec0fc0baf053`; Phase17 findings treated as
externally reported unless reproducible; no sealed exams accessed/generated.
Final candidate status only after owner validation:
`M1_CONTRACT_INTEGRITY_AND_LEARNER_BASELINE_READY_FOR_JOINT_REVIEW`.

## Exact native learner baseline (NEXUS-168/169)

- **No single existing native learner entry point currently exposes the eight
  required educational operations.** The validated architecture is separately
  versioned component runtimes/journals:
  - **L** NEXUS-167R5 (run `NEXUS-167R5R4/orthographic-exams-r4-v1`):
    `LetterConceptSpace`, `OrthographicMemory`, position/order; journals
    `letter-associations.json`, `orthographic-memory.json`; no neural
    checkpoints.
  - **W** NEXUS-167R6 (`stage-w-words-v1`): `WordConceptMemory`; journals
    `word-journal-with-stage-l.json` (+ W4); no plaintext word forms.
  - **P** NEXUS-167R7 (`stage-p-phrases-v1`): `PhraseConceptRuntime`;
    `phrase-journal-with-stage-w.json`.
  - **C** NEXUS-167R8 (`stage-c-structures-v1`): `StructureConceptRuntime`;
    `structure-journal-with-stage-p.json`.
  - **S** NEXUS-167R9 (`stage-s-semantics-v1`): `SemanticLexicon` +
    `SemanticRuntime`; `semantic-lexicon.json`.
  - **R11 Tier-4** NEXUS-167R11T4 (`tier4-semantic-v1`): 3000 grounded
    concepts/3000 word concepts, `tier4-lexicon.json`,
    `tier4-word-memory.json`; Tier-1/2/3 retained.
  - **R12/R12R1** NEXUS-167R12 runtime, validated wrapper/run
    `NEXUS-167R12R1/r12-discovery-r1-v1` (`R12_BOUNDED_DISCOVERY_PASSED`,
    capability PARTIAL, VERIFIED, promotion NONE): standalone
    `DiscoveryRuntime` with `r12-hypothesis-journal.json`; generator
    (observable delta role-position enumeration), public-state verifier,
    `observe_acquire`, manual `retract`, prediction/equivalence.
  - **HRL/Frontier** (`frontier126.FrontierEvidenceSelector` →
    `relational128.LocalRelationalSelector` → frozen checkpoints
    `runs/NEXUS-007/replay/selected.pt` `19133583…`,
    `runs/NEXUS-005R7/frontier_deep/selected.pt` `58257403…`,
    `runs/NEXUS-006/controller.pt` `2f11d212…`,
    `runs/NEXUS-008/verifier.pt` `5fb9087d…`): **invoked only as discovery
    selector inside R12/R12R1 and NEXUS-169A; never invoked by L/W/P/C/S/Tier4;
    not a generator/verifier/general reasoner; no weight updates.**
- **NEXUS-169A** harder exam over R12R1 only: 32/64 (0.5), 8 false accepts,
  only H1 held-out combinations mastered; H2 multi-event, H3 ambiguity/context,
  H4 counterfactual, H5 unknown/new construction, H6 false-accept guards failed
  mastery floors; protocol verified, capability PARTIAL, promotion NONE.
- **NEXUS-169B** read-only comparison: current validated native chain has no
  validated raw-language question→answer interface and honestly abstains/
  unsupported on all real-language items (`capability_result=FAIL` on that
  scope); historical native 167R2 sealed e2e 20.66%; Transformer 166B 55.72%;
  structured-evidence reference 163AR1 100% dev/sealed given structured
  evidence (not raw-language comprehension).
- Your preliminary R12 pilot (0/32 cold, 32/32 staged, 24/32 shuffled, 32/32
  after cold restart) is recorded as **preliminary externally reported
  evidence**, not reproduced, no items reconstructed, not an M1 dependency.

## Actual integration boundaries

- L/W/P/C/S/Tier-4 link only by constructors/journals in experiment scripts;
  R12 is standalone and does not call them at runtime (R12/run.py loads them
  only for retention checks). NEXUS-169A runs R12 only; NEXUS-169B compares
  frozen rows only. Per-component `save/load/journal` exist, but there is no
  unified reset/baseline manifest, shared teach/observe/feedback/query API,
  durable admin event ledger, canonical state/manifest implementation, atomic
  multi-journal save/reload, symlink-safe manifest verifier, production cold
  harness or read-only examination wrapper.

## Corrected integrity defects in R2R1

1. **Canonicalization:** reproduced R2 `0.000001` → `1e-6`; corrected
   TRIL-CJ-1 to ECMAScript/RFC 8785 numeric rules (`0.000001` decimal, `1e-7`
   exponent, `1e20` decimal, `1e21`→`1e+21`, `-0.0`→`0`, safe-integer bound,
   equivalent spellings), fixed lone-surrogate key/value rejection, documented
   restricted profile/limitations, preserved V01–V12 and added V13–V28
   independently cross-checked with Node/V8 and RFC 8785 Appendix B.
2. **Identity/replay:** reproduced R2 checker accepting wrong experiment/run/
   session if learner/arm matched; strict checker now enforces full identity
   scope, evidence conflict, conflicting duplicate, cross-learner/arm/
   experiment/run/seed rejection, unauthorized session change vs verified
   authenticated cold-reload continuation, replay-after-cold-reload without
   duplicate mutation; I01–I16 added, original L01–L11 preserved. No
   exactly-once claim; durable transaction requirements defined for future
   adapter.
3. **Manifest completeness:** reproduced R2 checker accepting valid-hashed
   subset manifest; expected inventory now derives from versioned requirements
   + approved baseline + enabled components (never supplied manifest alone);
   requires complete frozen/persistent/admin inventory, optional/conditional
   rules, unique normalized paths, no traversal/symlink, exact raw byte hashes,
   manifest digest, learner/frozen identities, admin/state/component/submanifest
   digests, unexpected/evaluator artifact rejection, fail-closed no partial
   restore before restoration; M01–M19 added.
4. **State separation:** `tril-state-v1` is persistent cognitive state only;
   `tril-admin-state-v1` covers event ledger/replay/continuation records and
   may change for examination bookkeeping without changing persistent
   cognition; transient cognition allowed; evaluator-owned state custody/
   access forbidden; admin cannot become educational evidence (S01–S06).

## Remaining native limitations (unchanged)

Raw-English comprehension/raw-language query→answer **unsupported**; autonomous
reconsideration/revision **unsupported** (R12 conflict preserves old commitment;
manual `retract` is not autonomous revision); R12 multi-event/context/
counterfactual/new-construction capabilities partially failed in R169A; no
unified native learner/lifecycle/isolation/exam wrapper; no neural L/W/P/C/S/
Tier4 checkpoints (pure journal-based components); HRL selects only inside
R12 discovery. Structured diagnostics are not general language comprehension.
Manual retraction is not autonomous revision.

## Proposed M1 scope (after explicit joint approval only)

Bounded adapter integration over existing native callables: isolated reset with
declared baselines; bounded teach/observe routing; structured native diagnostic
queries; allow-listed non-mutating inspect; save/complete manifest/raw-byte
hashes; fail-closed cold reload; durable admin event ledger/idempotency/
continuation; evidence/resource accounting; read-only examination wrapper;
capability/status mapping. Feedback stays partial/evidence-only; raw-language
exam and autonomous reconsideration stay unsupported; adapter performs **no
cognition/parsing/tutor-directed recovery**, no new parser/transformer/LLM,
no frozen/native format rewrite, no external runtime inference. Tier 4 native
integration and Tier 5 independent cognitive evaluation remain `NOT_RUN`.

## Decisions requiring joint approval (see `JOINT_DECISION_REGISTER.md`)

1. Approve retaining R2 wire version/profile `0.4-proposed-joint-m1` /
   `tril-educational-interface/0.4-proposed-joint-m1` / `m1_profile=
   m1-candidate-r2` for R2R1 (metadata `$id` package namespace updated) and
   supersession of older `0.3`/`0.1` proposals.
2. Confirm exact NEXUS-168/169 baseline and **no single unified native learner
   entry point** as the M1 basis; confirm René's preliminary pilot remains
   external evidence only.
3. Approve corrected TRIL-CJ-1 profile, domain separation (`tril-state-v1`,
   `tril-admin-state-v1`, manifests/snapshot/continuation), and V01–V28 vector
   digests.
4. Approve complete identity/replay/continuation semantics and durable admin
   ledger requirements (no exactly-once claim until implemented).
5. Approve independent expected-inventory manifest completeness, snapshot
   requirements and fail-closed atomic restore semantics (implementation
   later; Tier 4 NOT_RUN).
6. Confirm administrative-vs-cognitive state treatment during examination
   (admin records allowed/accounted; never educational evidence).
7. Confirm M1 boundaries: feedback partial/evidence-only, raw-language exam
   unsupported, autonomous reconsideration unsupported; approve minimal
   adapter scope before implementation.
8. Any legacy compatibility projection or raw-language front-end requires
   separate design/approval.

**Explicit confirmation: no native implementation has begun.** No adapter,
native inference, training, cognitive experiment, new module/parser/LLM,
sealed exam access, historical modification or capability promotion is
authorized or performed by R2R1. Design validation only verifies package/
schema/synthetic reference consistency; joint approval remains `PENDING`.
