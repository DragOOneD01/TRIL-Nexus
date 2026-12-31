# NEXUS-167R11

R11 Tier-1 semantic-vocabulary expansion **24 → 100 grounded concepts** over
the frozen L/W/P/C/S/R10 chain. Variant 2 approved by owner: only the
existing licensed ASDiv/MAWPS train word-type chain (180 learned R6 word
concepts) + transparent public semantic curriculum; **no WordNet/Wiktionary/
external dictionaries/network**. Root TRIL-Nexus instructions apply; all
earlier versions/runs/artifacts read-only; no earlier file edited.

- **Tier-1 lexicon (`tier1_runtime.py`)**: `Tier1SemanticLexicon` 100 entries;
  legacy 24 R9 mappings preserved exactly; 76 new concepts receive new opaque
  typed atoms (entity 20 / object 20 / property 20 / quantity 16 / action 24
  totals) via public teaching stages `legacy_refresh` + `tier1_extension`;
  conflict fail-closed, retraction/restore, cold reload; journal version
  NEXUS-167R11; no plaintext words/raw text.
- **Fresh Tier-1 exams (`exams167r11.py`)**: new seed/ref prefixes
  `t1p*/t1b*`, gold sealed; blocks T1_structure_control, T1_recall (100
  concepts), T1_unseen (remaining ungrounded + unknown), T1_composition,
  T1_bindings, T1_claims true/false, T1_reasoning unique reconstruct/repair +
  ambiguous/no-match abstention.
- **Separate baseline comparison**: frozen R9 24-entry runtime evaluated on
  the identical fresh Tier-1 public items; floors include gains vs baseline
  `>=0.50`; legacy grounded predictions under expanded lexicon verified
  preserved (expected semantic-growth differences only on prior ungrounded
  abstention items).
- **Scaling metrics**: acquisition seconds, lexicon load seconds, journal
  bytes tier0 24 vs tier1 100, predict latency per item, reload predict time,
  tracemalloc peak, VRAM `0 / not applicable` (no neural component); owner
  hardware noted; no training/neural encoder.
- **Historical Transformer baseline reference**: frozen 164B/166B summaries
  read-only (paths/SHA/metrics/status) recorded for context; **no head-to-head
  claim** (different real-question evidence-extraction task); same corpus/
  split/word-type provenance preserved for future matched R169 comparison;
  Transformer not used at runtime/training here.
- **Retention / integrity**: frozen L/W/P/C/S re-executed bit-identically on
  original public exams; R10 baseline totals preserved; all frozen artifacts
  SHA-256 unchanged; cold reload child for Tier-1 lexicon journal without
  gold; historical lineage/core/checkpoints/native-access/retention gates;
  no external dictionaries/network/training/LLM/raw question text; no grammar
  discovery claim; no semantic authority/veto; `promotion=NONE`;
  `capability_result=PARTIAL` only when Tier-1 mastery gates pass else
  `FAIL`; protocol gates separate; human semantic audit pending.
- **Scope limit**: still controlled opaque typed-atom semantics over 180
  learned word concepts; Tier-1 validates scaling from 24→100 grounded
  concepts and acquisition/transfer/retention/scaling measurement, not
  real-world dictionary semantics.
