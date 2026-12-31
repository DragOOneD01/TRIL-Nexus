# NEXUS-170-DESIGN-A — Native Operation Mapping

**Status:** DESIGN ONLY — NOT IMPLEMENTED, NOT CONFORMANCE-TESTED, `promotion=NONE`.
Authoritative machine-readable mapping: `native_operation_mapping.json`.
Sources: `NEXUS-170-AUDIT/runs/audit-v1/INTERFACE_INVENTORY.json` and
`NEXUS-170-AUDIT-R1R2/runs/audit-r1r2-v1/INTERFACE_INVENTORY.json`.

## Classification rubric

- **AVAILABLE** — exact existing native callable(s) exist and are experimentally
  validated at component level for the bounded stated behavior; a unified
  contract envelope remains a design proposal.
- **PARTIAL** — some native callables/mechanisms exist, but semantics are split,
  incomplete, unenforced or have demonstrated gaps.
- **UNSUPPORTED** — no existing native callable/mechanism provides the operation.
- **UNVERIFIED** — callable exists but experimental validation is absent.

Static availability is kept distinct from experimentally validated capability.

## Operations summary

| Operation | Classification | Static interface status | Experimental validation | Main integration gap |
|---|---|---|---|---|
| `reset` | **PARTIAL** | Fresh constructors exist; no reset callable/baseline API | Fresh runtimes used; reset contract untested | No unified reset/baseline declaration |
| `teach` | **AVAILABLE** (component-level) | Exact L/W/P/C/S/Tier4 teaching callables exist | R5R4/R6/R7/R8/R9/Tier4 passed | No unified teach envelope/English curriculum |
| `observe` | **AVAILABLE** (bounded R12) | `DiscoveryRuntime.discover`/`observe_acquire` exact | R12R1 protocol passed; R169-A limits | Single-frame; no raw-English front-end; conflict keeps old commitment |
| `feedback` | **PARTIAL** | R12 conflict/retract + 090R1/090R4 references | R12R1 conflict/retract passed; R169-A false accepts | No unified feedback/previous-commitment/recovery API |
| `query` | **PARTIAL** | Controlled query callables exist; raw-English query **UNSUPPORTED** | Controlled exams passed; R169-B raw-language FAIL/unsupported | No read-only exam flag; no unified answer/abstain/unsupported envelope |
| `save` | **AVAILABLE** | Per-runtime/lexicon `journal/save` exist | Save/cold reload validated per stage | No unified snapshot/state-hash/isolation manifest |
| `reload` | **AVAILABLE** | Per-runtime/lexicon `load`; R12 cold child | R12R1/R169-A cold reload verified | No atomic multi-journal reload contract |
| `inspect` | **PARTIAL** | `journal()` introspection exists | Journals used/audited; no inspect contract | No diagnostic-only inspect callable or canonical state hash |

## Operation details

### reset

- **Existing callables:** fresh constructors:
  - `NEXUS-167R5/letter_runtime.py`: `LetterConceptSpace.__init__(self)`
  - `NEXUS-167R6/word_runtime.py`: `WordConceptMemory.__init__(self, letter_space=None, binder=None, allow_repair=True)`
  - `NEXUS-167R7/phrase_runtime.py`: `PhraseConceptRuntime.__init__(self, word_memory=None)`
  - `NEXUS-167R8/structure_runtime.py`: `StructureConceptRuntime.__init__(self, phrase_runtime=None)`
  - `NEXUS-167R9/semantic_runtime.py`: `SemanticRuntime.__init__(self, structure_runtime, lexicon=None, bind_semantics=True)` and `SemanticLexicon.__init__(self)`
  - `NEXUS-167R11T4/tier4_runtime.py`: `Tier4SemanticLexicon.__init__(self)`
  - `NEXUS-167R12/hypothesis_runtime.py`: `DiscoveryRuntime.__init__(self, roles=ROLES)`
- **Required inputs / outputs:** none for constructors; fresh instances with empty state. A declared baseline/journal load is **proposed**, not an existing reset callable.
- **Prerequisites:** frozen Stage-L space/binder before W; W before P; P before C; C before S/Tier4; independent R12 state.
- **HRL/evidence:** reset does not call HRL; HRL checkpoints remain frozen/read-only; reset must not expose or consume exam gold.
- **Mutation/persistence:** constructors create empty in-memory state; no in-place clear/reset; no atomic snapshot/reset.
- **Verification/recovery:** none for reset itself; cold reload only after saving.
- **Limits/gaps:** no reset operation, baseline declaration, isolation/tenant semantics or rollback.

### teach

- **Existing callables (validated component-level):**
  - L: `LetterConceptSpace.acquire(form, concept)`, `OrthographicMemory.teach(seq_id, space, forms)`;
  - W: `WordConceptMemory.learn(form, concept)`;
  - P: `PhraseConceptRuntime.learn_phrase(tokens, phrase_concept)`;
  - C: `StructureConceptRuntime.learn_structure(node, structure_concept)`;
  - S: `SemanticLexicon.acquire(concept, atom, atom_type, evidence=None)`;
  - Tier4: `Tier4SemanticLexicon.acquire(concept, atom, atom_type, evidence=None)`.
- **Inputs/outputs:** explicit public form/phrase/structure/atom lessons → per-stage bound/consistent/conflict/no_commitment statuses; journals mutated.
- **Reuse:** multiple surface forms may be taught to one word concept (synonym entry point); shared concepts collapse phrase keys; S grounds concepts in opaque typed atoms.
- **Prerequisites:** stage dependency chain; S/Tier4 require learned concepts and structures.
- **HRL/evidence:** teaching callables do not call HRL; evidence references are public curriculum references only.
- **Mutation/persistence:** mutates stage runtime; same-form-different-concept fails closed; per-stage save/load; no unified transaction.
- **Verification/recovery:** stage exams passed; no cross-stage rollback/atomicity.
- **Limits/gaps:** no unified teach envelope; W one concept per form (polysemy/context needs fresh versioned extension); P/C take explicit token/structure nodes (no parser); no English curriculum implementation.

### observe

- **Existing callables:**
  - `NEXUS-167R12/hypothesis_runtime.py`: `extract_delta(before, after)`, `HypothesisGenerator.generate(experiences)`, `ObservableVerifier.verify(hypothesis, experiences)`, `DiscoveryRuntime.discover(experiences, selector=None, selector_name='compatibility_only', case_id='r12')`, `DiscoveryRuntime.observe_acquire(tokens, before, after)`, `predict_sentence(tokens)`, `equivalent(tokens_a, tokens_b)`, `retract(tokens)`, `journal/save/load`;
  - `NEXUS-126/frontier126.py`: `FrontierEvidenceSelector.evaluate(evidence_sets, universe, case_id, arm_id)`/`config()`;
  - `NEXUS-128/relational128.py`: `LocalRelationalSelector.select(candidate_infos, case_id, permutation_seed=0)`/`evaluate_candidate(...)`;
  - `nexus039_frontier_core.py`: `FrozenFrontierEngine.distances(edges, pairs, size, case_id, batch_size=64)`.
- **Inputs/outputs:** public `tokens` + before/after inventory states or public experiences → acquisition/conflict/no_commitment + `evidence_need` + learned schemas.
- **HRL/evidence:** R12 owner run injects frozen HRL selector; R12R1 verified 12 main/76 total calls, 4 checkpoint hashes matched; graph capacity 16; no Python fallback in owner run. Evidence is public observation only.
- **Mutation/persistence:** discovery/acquisition mutate schemas/history; journals persist; cold child reloads without gold.
- **Verification/recovery:** public-state `ObservableVerifier`; conflict/retract/restore; R169-A showed conflict retains old commitment (4 false accepts), multi-event 0/8, context 4/12, counterfactual remap 4/8, new length-7 8/12, invalid-slot guards 4/12.
- **Limits/gaps:** single declared delta-frame roles; no raw-English front-end; context/multi-event gaps; stronger feedback/recovery policy requires a fresh version.

### feedback

- **Existing callables:** R12 `observe_acquire` conflict/consistent/no_commitment, `retract(tokens)`; `SemanticLexicon.retract(concept)`; native references `NEXUS-090R1/access090r1.py Runtime.interpret/request_access/snapshot`, `NEXUS-090R4/runtime090r4.py Runtime.adjudicate_r4/preserve_premises/acquire_turn`.
- **Inputs/outputs:** corrective public observation/evidence and/or retraction request → conflict/retracted/consistent/evidence_need; no unified feedback event/previous-commitment link exists.
- **Prerequisites:** existing commitment/schema/lexicon entry; public evidence scope.
- **HRL/evidence:** HRL and independent evidence must remain accessible; no parser/semantic veto.
- **Mutation/persistence:** conflict records event but R12 keeps old schema commitment; retract mutates commitment; conflicts/retractions stored in journals.
- **Verification/recovery:** R12R1 protocol passed; 090R1/090R4 are separate native references, not wired into R12; no automatic contradiction-driven rollback; R169-A false accepts show risk.
- **Limits/gaps:** no previous commitment/event reference schema, no unified recovery policy or counterfactual rollback; requiring joint agreement before implementation.

### query

- **Existing callables:** `WordConceptMemory.predict(form)`, `PhraseConceptRuntime.compose(tokens)`, `StructureConceptRuntime.compose(node)`, `SemanticRuntime.compose_semantic(node)`/`verify_claim(structure_node, claim)`/`reconstruct_semantic(...)`/`repair_semantic(...)`, `DiscoveryRuntime.predict_sentence(tokens)`/`equivalent(...)`, `Tier4SemanticLexicon.resolve(concept)`.
- **Inputs/outputs:** explicit public tokens/nodes/claims → typed answer/verification or no_commitment/evidence_need.
- **Raw-English:** **UNSUPPORTED** by validated chain; R169-B reports current validated chain unsupported/abstain on all raw ASDiv/MAWPS items; no parser/tokenizer front-end exists.
- **HRL/evidence:** HRL remains independently available when language fails; examination context must be public/declared; no gold/scoring.
- **Mutation/persistence:** query callables are intended read-only; no enforced read-only examination flag currently.
- **Limits/gaps:** no unified query/outcome envelope; no examination isolation mechanism; raw-English unsupported.

### save

- **Existing callables:** per-stage `journal()`, `save(path)` (L/W/P/C/S/Tier4/R12); `nexus010.Journal.save/append`.
- **Inputs/outputs:** runtime/lexicon + fresh journal path → versioned JSON journal (concepts/atoms/structures/schemas; no raw question text in current journals where designed).
- **Prerequisites:** runtime state and journal path; versions fixed per stage.
- **Mutation/persistence:** writes journal file; in-memory state unchanged; no unified multi-journal snapshot/state hash.
- **Verification/recovery:** journal reload validated per stage; no cross-journal consistency manifest.
- **Limits/gaps:** no unified save envelope, canonical state hash algorithm, or isolation manifest.

### reload

- **Existing callables:** `LetterConceptSpace.load`, `OrthographicMemory.load`, `WordConceptMemory.load(path, letter_space, binder, allow_repair)`, `PhraseConceptRuntime.load(path, word_memory)`, `StructureConceptRuntime.load(path, phrase_runtime)`, `SemanticLexicon.load(path)`, `Tier4SemanticLexicon.load(path)`, `DiscoveryRuntime.load(path)`; R12 cold-reload child `run.py --mode infer --suite-public --journal --out`.
- **Inputs/outputs:** saved journals + frozen prerequisite runtimes/public slice → restored runtime with deterministic predictions.
- **HRL/evidence:** HRL checkpoints read-only; cold child receives no gold.
- **Mutation/persistence:** constructs new in-memory state from journal; no frozen artifact change.
- **Verification/recovery:** cold prediction equality; journal version/conflict duplicate checks.
- **Limits/gaps:** no unified reload envelope/atomic multi-journal dependency validation; no formal learner isolation contract.

### inspect

- **Existing callables:** `journal()` on L/W/P/C/S/Tier4/R12; `nexus010.Index.hybrid/rank/exact_get` as memory diagnostics reference; 090R1 `snapshot` reference.
- **Inputs/outputs:** runtime/journal → state summary or retrieval diagnostic; no dedicated inspect API.
- **HRL/evidence:** inspect is diagnostic only; must not call HRL or expose exam gold.
- **Mutation/persistence:** `journal()` reads memory; no mutation; no read-only enforcement mode.
- **Limits/gaps:** no diagnostic-only inspect callable, no canonical hash, no redaction policy; `inspect` operation is a proposed envelope only.

## Defective historical dependency

`NEXUS-156A/synthesis156a.py` remains read-only and is **not** a functional
dependency (`SyntaxError: unmatched ')'` at line 356). Any future implementation
needing that pattern must create a fresh corrected file in its own versioned
directory, pass AST/selfcheck validation, and never import the defective old
source.

## Joint agreement required

Exact reset/feedback/query/inspect payload semantics, resource units,
examination isolation boundary, state hashes and schema validation rules are
marked in `OPEN_INTERFACE_QUESTIONS.md` for joint owner/evaluator approval.
