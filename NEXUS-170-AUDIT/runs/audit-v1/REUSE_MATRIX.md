# Reuse Matrix — latest L/W/P/C/S for English curriculum

Read-only NEXUS-170-AUDIT output. Scope: latest implemented L/W/P/C/S versions only. No parser is assumed; reuse is at learned form/word/phrase/structure/semantic interfaces.

## L_orthographic_concepts — Orthographic letter-concept space + position binding/order + verify/repair

- **Source:** NEXUS-167R5R4 run over unchanged NEXUS-167R5 letter_runtime.py
- **Reuse for:** representing arbitrary taught English word spellings as position-bound letter-concept sequences; learning lowercase/uppercase form associations; order-sensitive composition; unique one-letter repair and abstention; orthographic front-end for new curriculum word forms
- **Interface:** LetterConceptSpace(acquire/resolve/...), PositionBinder(resolve_sequence/bind), OrderComposer, OrthographicMemory(teach/recall/reconstruct/verify/repair), LetterRuntime; journals + cold reload
- **Caveats:** 26 explicit orthogonal letter prototypes; no morphology, synonyms or semantics; only unique single-substitution repair; non-letter/punctuation forms fail closed unless a new versioned letter space handles them

## W_word_concept_memory — Word form -> opaque concept memory with fail-closed conflict and repair

- **Source:** NEXUS-167R6 Stage-W (STAGE_W_WORD_CONCEPTS_PASSED)
- **Reuse for:** teaching new English surface forms directly to stable learned concept IDs; multiple surface forms may be taught to the same concept ID (synonym entry point); orthographic variants/typo repair; conflict/consistent failing closed; word journals and cold reload
- **Interface:** WordConceptMemory.learn(form, concept)/predict(form) /journal/save/load; WordRuntime(public); associations keyed by learned letter-concept sequence (or raw hash in no-L arm) -> int concept; learn returns bound/consistent/conflict/no_commitment
- **Caveats:** current contract is one concept per surface form: same form -> different concept returns conflict; no native polysemy/context-dependent sense split; concepts are opaque; latest frozen vocabulary is the Tier-4 3000-word memory

## P_phrase_concepts — Ordered phrase concepts over learned word concepts

- **Source:** NEXUS-167R7 Stage-P (STAGE_P_PHRASE_CONCEPTS_PASSED)
- **Reuse for:** teaching multi-word English phrases/constructions as ordered word-concept sequences; composition/order discrimination; unique reconstruction and phrase/word-typo repair; synonyms automatically share phrase key when mapped to same word concept
- **Interface:** PhraseConceptRuntime.learn_phrase(tokens, phrase_concept), compose(tokens), predict, verify/repair/reconstruct, journal/save/load; resolves tokens through frozen Stage-W memory; phrase key = ordered tuple of word concepts
- **Caveats:** takes explicit token lists; no parser/syntax induction; phrase identity is exact ordered concept tuple (no built-in paraphrase/word-order equivalence beyond concept mapping); no grammar discovery claim

## C_composed_structures — Hierarchical group/bind structures with partial/selective repair

- **Source:** NEXUS-167R8 Stage-C (STAGE_C_COMPOSED_STRUCTURES_PASSED)
- **Reuse for:** curriculum-supplied hierarchical structures: phrase leaves, ordered groups, cross-phrase binds, partial missing-phrase reconstruction, selective leaf/bind repair; structural carrier for semantic composition
- **Interface:** Node schema: {"kind":"phrase","ref_id","tokens"}, {"kind":"group","children"}, {"kind":"bind","bind_id","ref_id","word_index"}, {"kind":"missing_phrase"}; StructureConceptRuntime.learn_structure/compose/predict/verify/repair/reconstruct/save/load
- **Caveats:** explicit public structure nodes required; no automatic English syntax parser, quantifier/negation or discourse layer; hierarchy/order must be supplied by curriculum or a future versioned extension

## S_semantic_lexicon_and_composition — Typed semantic atoms + semantic composition/claims/reconstruction

- **Source:** NEXUS-167R9 Stage-S (STAGE_S_SEMANTIC_LAYER_PASSED)
- **Reuse for:** grounding learned word concepts in opaque typed atoms; composing semantic trees over frozen structures; verifying semantic claims; semantic-constrained reconstruction and selective repair; explicit abstention when lexicon/binds/claims unresolved
- **Interface:** SemanticLexicon.acquire(concept, atom, atom_type, evidence)/resolve/retract/journal/save/load; SemanticRuntime.resolve_word_semantics, compose_semantic, verify_claim, reconstruct_semantic, repair_semantic; bind_semantics toggle
- **Caveats:** atoms/types are opaque controlled labels supplied by public curriculum; no real-world dictionary semantics; semantic output is revisable reading only, never authority/veto over HRL/evidence; grounding coverage limited to acquired concepts

## S_tier4_lexicon_scaling — Tier-4 3000-concept semantic lexicon journal + cold reload

- **Source:** NEXUS-167R11T4 (R11_TIER4_SEMANTIC_EXPANSION_PASSED)
- **Reuse for:** frozen latest semantic lexicon base (3000 grounded concepts over 3000 learned word concepts) with legacy preservation, conflict fail-closed, retraction/restore, journal versioning and cold reload; base for extending English curriculum semantics in a NEW version
- **Interface:** Tier4SemanticLexicon.acquire/resolve/retract/journal/save/load; evidence field retained; entries keyed by concept id -> {atom,type,evidence}; Tier4ExamRuntime dispatches controlled semantic exam blocks to SemanticRuntime
- **Caveats:** legacy Tier-3 1000 mappings and 1200 word concepts preserved exactly; all 3000 concepts are controlled opaque typed atoms, not real-world dictionary senses; extending requires a fresh version/journal with explicit compatibility checks

## Gaps to respect in a fresh version

- Scope: only latest L/W/P/C/S runtimes are audited; no parser, HRL discovery, external curriculum or Transformer component is included here.
- No raw-English parser/tokenizer/syntax constructor exists in L/W/P/C/S: inputs are taught forms, token sequences and explicit structure nodes supplied publicly by curriculum.
- Stage-W key is surface form (letter-concept sequence) -> one concept; same form with a different concept conflicts fail-closed. Polysemy/context-dependent senses need a new versioned multi-sense interface, not an in-place edit.
- Multiple surface forms can map to one concept by explicit teaching (synonyms/paradigm forms); Stage-P phrase keys then collapse when token concepts match. No automatic synonym discovery exists.
- Non-letter characters/punctuation/multi-word tokenization are outside the current 26-letter Stage-L space and fail closed; a new versioned letter/form extension is needed if curriculum uses them.
- Stage-P phrase concepts are exact ordered tuples of word concepts; word-order/paraphrase equivalence is not inferred automatically; curriculum must teach the equivalence or use shared concepts/structures.
- Stage-C structure nodes (phrase/group/bind/missing_phrase) are explicit public schemas; hierarchy, scope, quantifiers, negation and discourse are not parsed automatically.
- Stage-S atoms are opaque typed labels, not a real dictionary; all semantic groundings and claim evidence must be taught publicly; no external dictionary/network/LLM.
- Stage-S/Tier4 semantic layer is a revisable reading only and never a veto over HRL/evidence; extending it must preserve legacy entries and cold-reload/conflict/retraction tests.

## Non-negotiable constraints

- No in-place edits; every implementation/fix is a fresh version directory.
- No external LLM/network/external agent at runtime; no hardcoded answers/grammar table; parser/semantic layer advises, never vetoes HRL/evidence.
- Preserve frozen L/W/P/C/S observations and legacy journals/mappings; sealed evaluation separate; human semantic audit pending; promotion NONE.

