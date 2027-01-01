# NEXUS-170-DESIGN-B-R2R2-R1 — Exact Current Native Learner Baseline (unchanged from R2R1)

**Status:** DESIGN ONLY · exact baseline and integration boundaries established
in R2R1 and retained unchanged in R2R2-R1; `joint_approval=PENDING` ·
`native_adapter_authorization=NOT_GRANTED` ·
`native_adapter_implementation=NOT_STARTED` ·
`native_inference=NOT_RUN` · `training=NOT_RUN` ·
`independent_cognitive_evaluation=NOT_RUN` ·
`historical_mechanisms_modified=NONE` · `capability_promotion=NONE`.

Source evidence: frozen TRIL-Nexus native baseline
`5334647cba1ce42146328754347ecf628b49901b`. Local HEAD at R2R2-R1 base is published
R2R1 revision `30bd65984748d0dbd0ba7994a14a82b016361689`; relative to the
native baseline it adds only design/audit packages (R2, NEXUS-171-AUDIT/R1,
R2R1; **no native cognitive source file changed**). This baseline was
established by read-only static inspection/hashing only; R2R1/R2R2/R2R2-R1
executed no native learner. R2R2-R1 makes no new baseline or
integration-boundary change.

Machine-readable detail with exact paths, lines, signatures, journals,
dependencies and validation evidence: `CURRENT_LEARNER_BASELINE.json`.

## Mandatory baseline question

**Does a single existing native learner entry point currently expose the
required educational operations (`reset`, `teach`, `observe`, `feedback`,
`query`, `inspect`, `save`, `reload`)?**

**No.** The current validated native educational architecture is a collection
of separately versioned component runtimes and journals, not a unified native
learner API:

- L, W, P, C, S and R11 Tier-1..4 are chained from component code to component
  code through frozen journals, each with its own `save`/`load`/`journal`;
- R12/R12R1 (`DiscoveryRuntime`) is a separate standalone runtime with its own
  journal and no runtime link to the L/W/P/C/S/Tier-4 chain;
- the frozen HRL/Frontier selector is called only inside R12/R12R1/R169A
  discovery, never by L/W/P/C/S/Tier-4;
- NEXUS-168-AUDIT and NEXUS-169-AUDIT are read-only audits/designs;
- NEXUS-169A examines only R12R1; NEXUS-169B is a read-only comparison of
  frozen result rows plus retention rechecks.

The future **M1 adapter** must therefore provide *integration, routing,
identity/lifecycle integrity and accounting only* over existing native
callables. It must not become a new cognitive module/parser/LLM and must not
manufacture unity/capability that source evidence does not establish.

## Component baseline

| Component | Experiment/version | Source path(s) | Native callable examples (exact lines in JSON) | Persistent state / checkpoints | Native status | Integration status |
|---|---|---|---|---|---|---|
| **L** | NEXUS-167R5; validated run NEXUS-167R5R4 `orthographic-exams-r4-v1` (`STAGE_L_ORTHOGRAPHIC_EXAMS_PASSED`, gates true, capability PARTIAL, promotion NONE) | `NEXUS-167R5/letter_runtime.py` | `LetterConceptSpace.acquire/resolve/journal/save/load`; `OrthographicMemory.teach/reconstruct/verify_repair`; `OrderComposer.compose` | `letter-associations.json`, `orthographic-memory.json`; no neural checkpoints | `NATIVE_AVAILABLE` | `AVAILABLE_BUT_NOT_INTEGRATED` |
| **W** | NEXUS-167R6; run `stage-w-words-v1` (`STAGE_W_WORD_CONCEPTS_PASSED`, gates true, PARTIAL, NONE) | `NEXUS-167R6/word_runtime.py` | `WordConceptMemory.learn/predict/journal/save/load` | `word-journal-with-stage-l.json` (+ W4 journal); no plaintext forms; no neural checkpoints | `NATIVE_AVAILABLE` | `AVAILABLE_BUT_NOT_INTEGRATED` |
| **P** | NEXUS-167R7; run `stage-p-phrases-v1` (`STAGE_P_PHRASE_CONCEPTS_PASSED`, gates true, PARTIAL, NONE) | `NEXUS-167R7/phrase_runtime.py` | `PhraseConceptRuntime.learn_phrase/compose/reconstruct/verify_repair/journal/save/load` | `phrase-journal-with-stage-w.json`; no plaintext tokens; no neural checkpoints | `NATIVE_AVAILABLE` | `AVAILABLE_BUT_NOT_INTEGRATED` |
| **C** | NEXUS-167R8; run `stage-c-structures-v1` (`STAGE_C_COMPOSED_STRUCTURES_PASSED`, gates true, PARTIAL, NONE) | `NEXUS-167R8/structure_runtime.py` | `StructureConceptRuntime.compose/learn_structure/reconstruct/verify_repair/journal/save/load` | `structure-journal-with-stage-p.json`; hierarchical tree/bind concepts; no neural checkpoints | `NATIVE_AVAILABLE` | `AVAILABLE_BUT_NOT_INTEGRATED` |
| **S** | NEXUS-167R9; run `stage-s-semantics-v1` (`STAGE_S_SEMANTIC_LAYER_PASSED`, gates true, PARTIAL, NONE) | `NEXUS-167R9/semantic_runtime.py` | `SemanticLexicon.acquire/resolve/retract/journal/save/load`; `SemanticRuntime.compose_semantic/verify_claim/reconstruct_semantic/repair_semantic` | `semantic-lexicon.json`; typed atoms; no neural checkpoints | `NATIVE_AVAILABLE` | `AVAILABLE_BUT_NOT_INTEGRATED` |
| **R11/Tier4** | NEXUS-167R11T4; run `tier4-semantic-v1` (`R11_TIER4_SEMANTIC_EXPANSION_PASSED`, gates true, PARTIAL, NONE); Tier-1/2/3 retained | `NEXUS-167R11T4/tier4_runtime.py` + Tier-1/2/3 runtimes + S/C/P/W/L chain | `Tier4SemanticLexicon.acquire/resolve/retract/journal/save/load`; `Tier4ExamRuntime.predict` | `tier4-lexicon.json` (3000 concepts), `tier4-word-memory.json` (3000 word concepts), legacy Tier-1..3 journals; no neural checkpoints | `NATIVE_AVAILABLE` | `AVAILABLE_BUT_NOT_INTEGRATED` |
| **R12/R12R1** | NEXUS-167R12 runtime; validated NEXUS-167R12R1 run `r12-discovery-r1-v1` (`R12_BOUNDED_DISCOVERY_PASSED`, gates true, capability PARTIAL, VERIFIED, NONE; original R12 failure preserved) | `NEXUS-167R12/hypothesis_runtime.py`, `NEXUS-167R12R1/run.py` | `DiscoveryRuntime.discover/predict_sentence/equivalent/observe_acquire/retract/journal/save/load`; `HypothesisGenerator.generate`; `ObservableVerifier.verify`; `extract_delta` | `r12-hypothesis-journal.json` (schemas/acquisitions/conflicts/retractions/discovery history); HRL checkpoints for discovery selector (below) | `NATIVE_PARTIAL` | `AVAILABLE_BUT_NOT_INTEGRATED` |
| **HRL/Frontier** | NEXUS-126/128 + `nexus039_frontier_core.FrozenFrontierEngine` (nexus009 checkpoints) invoked by R12/R12R1/R169A discovery | `NEXUS-126/frontier126.py`, `NEXUS-128/relational128.py`, `nexus039_frontier_core.py`, `nexus009.py` | `FrontierEvidenceSelector.evaluate/config`; `LocalRelationalSelector.select`; `FrozenFrontierEngine.distances` | Frozen checkpoints: core `runs/NEXUS-007/replay/selected.pt` sha256 `19133583…`; head `runs/NEXUS-005R7/frontier_deep/selected.pt` `58257403…`; controller `runs/NEXUS-006/controller.pt` `2f11d212…`; verifier `runs/NEXUS-008/verifier.pt` `5fb9087d…` | `NATIVE_AVAILABLE` | `AVAILABLE_BUT_NOT_INTEGRATED` |

### Per-component mechanisms / limits (summary)

- **L:** form→concept acquisition + orthographic memory with conflict fail-closed;
  mobilization via resolve/position binding/order composition; verification via
  reconstruct/verify_repair + independent exams; unique repair/abstention but no
  autonomous revision. Bounded 52-form orthography, no semantics/raw English.
- **W:** word-concept learning with optional frozen L chain (with/without L
  causal comparison); concept recall/prediction, unique single-substitution
  repair; journals store concept sequences/salted hashes, never plaintext word
  forms. Bounded learned vocabulary, no open-vocabulary/raw-language semantics.
- **P:** phrase concept = ordered word-concept tuple; composition/order, partial
  reconstruction/typo repair; conflict fail-closed. Structured taught
  vocabulary only, no general grammar.
- **C:** hierarchical phrase-leaf/group/bind trees, structure composition,
  partial reconstruction and component-level repair. Structured tree inputs
  only; no semantic authority/parser.
- **S:** typed semantic lexicon (concept→atom/type/evidence), semantic
  trees/claims/reconstruction/repair; manual retract/acquire and conflict
  recording; **manual retraction/conflict is not autonomous reconsideration**.
- **R11/Tier4:** 3000 grounded concepts over 3000 word concepts (synthetic fill
  0 reported), legacy Tier-3 preservation, 3715-item suite reported; bounded
  structured semantic tasks, not real-English comprehension or autonomous
  revision.
- **R12/R12R1:** generator enumerates positional hypotheses over declared
  observable delta primitives (lose/gain/object/quantity); public-state
  verifier checks before/after replay; frozen HRL Frontier performs
  candidate-local evidence reachability selection; `observe_acquire` acquires
  new surface schemas from public observations; unknown token → no_commitment +
  evidence_need; conflict fails closed and **preserves old commitment**;
  retract is manual; restore is re-observation; cold-reload child verified.
  R12R1 52-query synthetic suite all blocks 1.0, but hand-coded and
  selection-only baselines were also 1.0, so R12 is a protocol/retention pilot,
  not general grammar discovery.
- **HRL/Frontier:** actual invocation is limited to R12/R12R1/R169A discovery
  selector; frozen config 0 new parameters/0 weight updates, checkpoints
  unchanged, R12R1 main 12/total 76 calls. Not invoked by L/W/P/C/S/Tier4; not
  a generator/verifier or general reasoner; R169A harder exam showed category
  failures despite protocol success.

## Harder exam and real-language evidence

- **NEXUS-169A** (harder synthetic exam over frozen R12R1 + frozen HRL):
  `R169A_HARD_EXAM_COMPLETED`, protocol gates true, `capability_result=PARTIAL`,
  32/64 correct (0.5), 8 false accepts, only H1 held-out combinations mastered;
  H2 multi-event, H3 ambiguity/context, H4 counterfactual, H5 unknown
  acquisition/new construction and H6 false-accept guards failed mastery floors.
  Cold reload verified.
- **NEXUS-169B** (read-only matched real-language comparison):
  `R169B_REAL_LANGUAGE_COMPARISON_COMPLETE`, protocol gates true,
  `capability_result=FAIL` on raw real-language scope; current validated
  native chain has **no validated raw-language question→answer interface** and
  honestly reports unsupported/abstention on every real item. Historical native
  167R2 sealed e2e 20.66%; Transformer 166B sealed e2e 55.72%; structured
  evidence native reference 163AR1 reached 100% dev/sealed given structured
  evidence. Structured diagnostics are not raw-language comprehension.

## René's preliminary external R12 pilot (recorded, not reproduced)

Reported at revision `5334647`: cold learner 0/32 all abstained; cumulative
staged education 32/32; shuffled same exposure 24/32; staged after cold process
restart 32/32; 22 teaching observations, 32 unseen structured queries. Stated
limitations: R12 only (not complete NEXUS-168/169 learner), structured
inventory/transfer queries only (not general raw-English), HRL not invoked,
autonomous revision not demonstrated, explicit retraction/reacquisition worked,
independent export verification/publication pending. R2R1 records this as
**preliminary externally reported evidence**, does not reproduce it/reconstruct
its items, and does not make it an M1 dependency.

## Capability status summary (required taxonomy)

- `NATIVE_AVAILABLE`: L, W, P, C, S, R11 Tier-4 (bounded component scopes);
  frozen HRL Frontier selector (bounded selection role).
- `NATIVE_PARTIAL`: R12/R12R1 (bounded mini-world discovery; autonomous
  reconsideration and many harder categories unsupported); NEXUS-169A/169B are
  partial/diagnostic exam paths over R12/frozen results.
- `AVAILABLE_BUT_NOT_INTEGRATED`: all component capabilities above relative to a
  unified M1 educational operation entry point; **no single existing native
  learner entry point exposes the required operations**.
- `UNSUPPORTED`: raw-English comprehension/raw-language question→answer;
  autonomous reconsideration/autonomous revision; unified native lifecycle/
  event ledger/isolation manager.
- `UNVERIFIED`: no claimed unified native learner; future adapter behavior
  (Tier 4 NOT_RUN); independent cognitive evaluation (Tier 5 NOT_RUN).

## Minimal integration responsibilities for the future M1 adapter

1. Construct/load exact frozen component instances under a declared architecture
   baseline and declared initial baselines in an isolated namespace; no new
   cognitive module.
2. Route teach/observe/feedback/query to the exact existing native callables;
   no hidden parsing/front-end/cognition; preserve unsupported/partial honesty.
3. Implement complete identity tuple, canonical `tril-state-v1` /
   `tril-admin-state-v1` separation, complete snapshot manifests/raw byte
   hashes, symlink-safe fail-closed cold reload, authorized continuation, and
   no partial restoration.
4. Implement durable event ledger/idempotency/replay protection separate from
   persistent cognitive state; item-level evidence/resource accounting;
   capability declarations; allow-listed inspect; read-only examination
   wrapper and evaluator-custody separation.
5. Keep learner epistemic autonomy: no tutor-directed recovery/retraction/
   forced conclusions; HRL/Frontier remains cognitive backbone with access to
   independently grounded evidence; no linguistic veto. Details:
   `NATIVE_INTEGRATION_BOUNDARIES.md`, `NATIVE_OPERATION_MAPPING.json`,
   `M1_IMPLEMENTATION_SCOPE.md`.
