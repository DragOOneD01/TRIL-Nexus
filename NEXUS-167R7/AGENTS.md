# NEXUS-167R7

Stage-P phrase-concept composition pilot over the frozen Stage-W parent
`NEXUS-167R6/runs/stage-w-words-v1` (`STAGE_W_WORD_CONCEPTS_PASSED`), which
itself used the frozen Stage-L parent `NEXUS-167R5R4` (`52` learned letter
forms). Root TRIL-Nexus instructions apply; all earlier versions/runs/
checkpoints/journals/reports are read-only; no earlier file was edited.

- **Mandatory comparison**: `with_stage_w` (frozen Stage-W word-concept memory
  loaded read-only) vs `without_stage_w` (raw phrase-string salted-SHA-256
  memory only) under the identical phrase teaching stream, public query
  inputs and evaluation.
- **Phrase concept**: ordered tuple of learned word-concept IDs (compositional
  binding). Phrase forms are synthetic token sequences over the 180 learned
  R6 word types; **no raw third-party question text stored**, no hand-coded
  grammar/syntax/semantic parser, no Stage C.
- **with_stage_w** composes phrases from frozen Stage W memory (which reuses
  the frozen Stage-L letter-form associations, positional binding and
  word-level repair): novel word combinations, never-taught case variants,
  phrase order discrimination, partial phrase reconstruction and phrase
  verify/repair/abstention.
- **without_stage_w** uses the same `PhraseConceptRuntime` algorithm with raw
  phrase-string identity: learns only exactly taught phrase forms, no
  composition/partial/repair.
- **Blocks** (`exams167r7.py`; public inputs separate from sealed gold):
  - P1 recall taught phrases + unknown-word/non-letter abstention;
  - P2 composition on novel combinations of learned words + case-variant
    phrases (never taught);
  - P3 phrase order discrimination (same words different order vs same order
    via case variants);
  - P4 partial phrase reconstruction (unique vs ambiguous/no-match);
  - P5 verify/repair: valid, word-level single-letter typo repaired by frozen
    Stage-W word memory, phrase-level whole-word repair, ambiguous/
    uncorrectable/unknown abstention.
- **Stage-P floors** (`STAGE_P_FLOORS`): P1 recall `0.99`, unseen abstention
  `0.95`, P2 composition `0.95` + gain vs without `>=0.50`, P2 variants
  `0.95` + gain `>=0.50`, P3 order `0.90` + gain `>=0.50`, P4 reconstruct
  `0.90`, abstention `0.90`, P5 valid `0.90`, typo repair `0.90`, phrase
  repair `0.90`, abstention `0.90`; false-accept `<=0.05`.
- **Causal ablations**: `no_word_repair` (frozen Stage-W memory loaded with
  word repair disabled → P5 typo repair drops `>=0.50`) and
  `no_uppercase_associations` (Stage-L space loaded with uppercase form
  associations removed → P2 case-variant transfer drops `>=0.50`).
- **Cold reload**: child processes for both arms load only public phrase
  inputs + phrase journals (+ frozen Stage-W word journal and Stage-L
  associations for with arm); no gold passed; predictions/metrics must equal
  hot.
- Frozen Stage-W/Stage-L artifacts verified by SHA-256 before/after and
  vocabulary coverage (`180/180`); historical lineage/core/checkpoints/
  native-access/retention checked read-only; phrase conflict probe
  fail-closed both arms.
- Strictly **no Stage C**; no external adapter; no neural encoder/training;
  no LLM/network; `promotion=NONE`; `capability_result=PARTIAL` only when
  Stage-P mastery/comparison gates pass else `FAIL`; protocol gates separate.
- **Scope limit**: controlled phrase-composition pilot (opaque word concepts,
  synthetic phrases, no semantic roles/relations/grammar discovery; that
  remains future NEXUS-168 audit, not claimed here). Human semantic audit
  pending.
