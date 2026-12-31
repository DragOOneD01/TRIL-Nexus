# NEXUS-167R11T4

R11 Tier-4 semantic-vocabulary expansion **1000 → 3000 grounded concepts**
over a **3000 learned word-concept vocabulary** (legacy Tier-3 1200 preserved
+ remaining real train word types from the licensed ASDiv/MAWPS split +
transparent synthetic lexical fill ONLY if the licensed pool is insufficient,
count reported honestly) + transparent public curriculum; no external
dictionaries/WordNet/Wiktionary/network. Root TRIL-Nexus instructions apply;
all earlier versions/runs/artifacts read-only; no earlier file edited.

- **Lexical expansion**: `WordConceptMemory` (frozen R6 class read-only) with
  frozen Stage-L letters; legacy Tier-3 1200 word forms/concepts preserved
  exactly; new real train word types + synthetic fill assigned concepts
  1200..2999; journal `tier4-word-memory.json`; legacy check.
- **Tier-4 lexicon (`tier4_runtime.py`)**: `Tier4SemanticLexicon` 3000
  entries; legacy Tier-3 1000 mappings preserved exactly; 2000 new concepts
  with new opaque typed atoms (extensions across entity/object/property/
  quantity/action/relation/category/state/context/process/attribute/modifier/
  frame); public teaching stages legacy_refresh + tier4_extension; conflict
  fail-closed, retraction/restore, cold reload; journal version
  NEXUS-167R11T4; no plaintext words.
- **Fresh Tier-4 exams (`exams167r11t4.py`)**: new seed/refs `t4p*/t4b*`,
  gold sealed: T4_structure_control 50, T4_recall 3000, T4_unseen 20
  (15 synthetic unknown + 5 non-letter; ungrounded pool empty at 3000/3000),
  T4_composition 250, T4_bindings 120, T4_claims true/false 100/100,
  T4_reasoning 75 (15 reconstruct unique, 10 repair unique, 25 ambiguous,
  25 no-match) total 3715.
- **Separate baseline**: frozen Tier-3 1000-concept runtime on identical
  fresh Tier-4 public items; floors include gains vs baseline `>=0.50`;
  legacy Tier-3 grounded predictions under Tier-4 runtime verified preserved
  (expected semantic-growth changes only on prior ungrounded abstention
  items).
- **Scaling metrics Tier3→Tier4**: vocabulary 1200→3000, grounded
  1000→3000, word/lexicon journal bytes, load times, acquisition times,
  predict latency/item, reload determinism, tracemalloc peak, VRAM 0/NA.
- **Retention/integrity**: frozen L/W/P/C/S/R10/R11 Tier-1/Tier-2/Tier-3
  re-executed read-only bit-identically; frozen artifact SHA-256 unchanged;
  cold reload child for Tier-4 word+lexicon journals without gold; historical
  lineage/core/checkpoints/native-access/retention gates; historical
  Transformer 164B/166B reference read-only (no head-to-head claim; different
  task; matched R169 future); no external dictionaries/network/training/
  encoder/LLM/raw question text; no grammar discovery claim; no semantic
  authority/veto; `promotion=NONE`; `capability_result=PARTIAL` only when
  Tier-4 mastery gates pass else `FAIL`; protocol gates separate; human
  semantic audit pending.
- **Scope limit**: controlled opaque typed-atom semantics over 3000 learned
  word concepts; Tier-4 tests scaling 1000→3000 grounded concepts including
  lexical expansion from the licensed train word-type corpus (+ transparent
  synthetic fill only if pool insufficient); not real-world dictionary
  semantics or context-dependent sense disambiguation.
