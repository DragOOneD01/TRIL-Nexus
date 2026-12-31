# NEXUS-167R11T2

R11 Tier-2 semantic-vocabulary expansion **100 → 500 grounded concepts** over
an expanded licensed ASDiv/MAWPS train word-type chain (600 learned word
concepts: legacy R6 180 preserved + 420 new real train word types) +
transparent public curriculum; **no WordNet/Wiktionary/external dictionaries/
network**. Root TRIL-Nexus instructions apply; all earlier versions/runs/
artifacts read-only; no earlier file edited.

- **Lexical expansion**: `WordConceptMemory` (frozen R6 class read-only) with
  frozen Stage-L letters; legacy 180 R6 forms/concepts preserved exactly; 420
  new real train word types assigned concepts 180..599; journal
  `tier2-word-memory.json`; legacy check `legacy_word_concepts_preserved`.
- **Tier-2 lexicon (`tier2_runtime.py`)**: `Tier2SemanticLexicon` 500 entries;
  legacy Tier-1 100 mappings preserved exactly; 400 new concepts with new
  opaque typed atoms: entity20/object20/property20/quantity16/action24
  extensions + relation80/category80/state80/context60; public teaching
  stages legacy_refresh + tier2_extension; conflict fail-closed, retraction/
  restore, cold reload; journal version NEXUS-167R11T2; no plaintext words.
- **Fresh Tier-2 exams (`exams167r11t2.py`)**: new seed/refs `t2p*/t2b*`,
  gold sealed: T2_structure_control 30, T2_recall 500, T2_unseen 20,
  T2_composition 100, T2_bindings 60, T2_claims true/false 40/40,
  T2_reasoning 40 (10 reconstruct unique, 6 repair unique, 12 ambiguous,
  12 no-match) total 830.
- **Separate baseline**: frozen Tier-1 100-concept runtime evaluated on the
  identical fresh Tier-2 public items; floors include gains vs baseline
  `>=0.50`; legacy Tier-1 grounded predictions under Tier-2 runtime verified
  preserved (expected semantic-growth changes only on prior ungrounded
  abstention items).
- **Scaling metrics Tier1→Tier2**: vocabulary 180→600, grounded 100→500,
  word/lexicon journal bytes, load times, acquisition times, predict
  latency/item, reload determinism, tracemalloc peak, VRAM 0/NA.
- **Retention/integrity**: frozen L/W/P/C/S/R10/R11 Tier-1 re-executed
  read-only bit-identically; frozen artifact SHA-256 unchanged; cold reload
  child for Tier-2 word+lexicon journals without gold; historical lineage/
  core/checkpoints/native-access/retention gates; historical Transformer
  164B/166B reference read-only (no head-to-head claim; different task;
  matched R169 future); no external dictionaries/network/training/encoder/
  LLM/raw question text; no grammar discovery claim; no semantic authority/
  veto; `promotion=NONE`; `capability_result=PARTIAL` only when Tier-2
  mastery gates pass else `FAIL`; protocol gates separate; human semantic
  audit pending.
- **Scope limit**: controlled opaque typed-atom semantics over 600 learned
  word concepts; Tier-2 tests scaling 100→500 grounded concepts including
  lexical expansion from the licensed train word-type corpus; not real-world
  dictionary semantics.
