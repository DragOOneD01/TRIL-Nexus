# NEXUS-167R11T3

R11 Tier-3 semantic-vocabulary expansion **500 → 1000 grounded concepts**
over an expanded licensed ASDiv/MAWPS train word-type chain (target 1200
learned word concepts: legacy Tier-2 600 preserved + up to 600 new real train
word types; graceful minimum 400 new words if corpus pool is smaller) +
transparent public curriculum; **no WordNet/Wiktionary/external dictionaries/
network**. Root TRIL-Nexus instructions apply; all earlier versions/runs/
artifacts read-only; no earlier file edited.

- **Lexical expansion**: `WordConceptMemory` (frozen R6 class read-only) with
  frozen Stage-L letters; legacy Tier-2 600 word forms/concepts preserved
  exactly; new real train word types concepts 600+; journal
  `tier3-word-memory.json`; legacy check.
- **Tier-3 lexicon (`tier3_runtime.py`)**: `Tier3SemanticLexicon` 1000
  entries; legacy Tier-2 500 mappings preserved exactly; 500 new concepts
  with new opaque typed atoms: entity/object/property/quantity/action/
  relation/category/state/context extensions + new types process/attribute/
  modifier/frame; public teaching stages legacy_refresh + tier3_extension;
  conflict fail-closed, retraction/restore, cold reload; journal version
  NEXUS-167R11T3; no plaintext words.
- **Fresh Tier-3 exams (`exams167r11t3.py`)**: new seed/refs `t3p*/t3b*`,
  gold sealed: T3_structure_control 40, T3_recall 1000, T3_unseen 25,
  T3_composition 150, T3_bindings 80, T3_claims true/false 60/60,
  T3_reasoning 50 (12 reconstruct unique, 8 repair unique, 15 ambiguous,
  15 no-match) total 1465.
- **Separate baseline**: frozen Tier-2 500-concept runtime evaluated on the
  identical fresh Tier-3 public items; floors include gains vs baseline
  `>=0.50`; legacy Tier-2 grounded predictions under Tier-3 runtime verified
  preserved (expected semantic-growth changes only on prior ungrounded
  abstention items).
- **Scaling metrics Tier2→Tier3**: vocabulary 600→~1200, grounded 500→1000,
  word/lexicon journal bytes, load times, acquisition times, predict
  latency/item, reload determinism, tracemalloc peak, VRAM 0/NA.
- **Retention/integrity**: frozen L/W/P/C/S/R10/R11 Tier-1/Tier-2
  re-executed read-only bit-identically; frozen artifact SHA-256 unchanged;
  cold reload child for Tier-3 word+lexicon journals without gold; historical
  lineage/core/checkpoints/native-access/retention gates; historical
  Transformer 164B/166B reference read-only (no head-to-head claim; different
  task; matched R169 future); no external dictionaries/network/training/
  encoder/LLM/raw question text; no grammar discovery claim; no semantic
  authority/veto; `promotion=NONE`; `capability_result=PARTIAL` only when
  Tier-3 mastery gates pass else `FAIL`; protocol gates separate; human
  semantic audit pending.
- **Scope limit**: controlled opaque typed-atom semantics over ~1200 learned
  word concepts; Tier-3 tests scaling 500→1000 grounded concepts including
  lexical expansion from the licensed train word-type corpus; not real-world
  dictionary semantics.
