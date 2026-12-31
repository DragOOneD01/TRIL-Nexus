# NEXUS-167R8

Stage-C composed hierarchical structures over the frozen Stage-P parent
`NEXUS-167R7/runs/stage-p-phrases-v1` (`STAGE_P_PHRASE_CONCEPTS_PASSED`),
which chains read-only to frozen Stage-W `NEXUS-167R6` and Stage-L
`NEXUS-167R5R4`. Root TRIL-Nexus instructions apply; all earlier versions/
runs/checkpoints/journals/reports are read-only; no earlier file was edited.

- **Mandatory causal comparison**: `with_stage_p` (frozen Stage-P phrase
  runtime loaded read-only, which includes frozen Stage-W word memory and
  Stage-L letter associations) vs `without_stage_p` (raw structure
  salted-SHA-256 memory only) under the identical structure teaching stream,
  public inputs and evaluation.
- **Explicit structure schema** (transparent interface, not grammar):
  - phrase leaf: `{"kind":"phrase","ref_id":id,"tokens":[word,...]}`;
  - ordered hierarchy: `{"kind":"group","children":[...]}` (>=2 children);
  - cross-phrase bind: `{"kind":"bind","bind_id":id,"ref_id":leaf_id,
    "word_index":1-based}`;
  - partial placeholder: `{"kind":"missing_phrase"}` and `None` word slots
    (reconstruction only).
  Structure meaning = resolved ordered hierarchy of phrase concepts
  (`["phrase",[word concepts...]]`, `["group",[...]]`, `["bind",concept]`).
- **Blocks** (`exams167r8.py`; public inputs separate from sealed gold):
  - C1 recall taught structures + unknown-word/invalid-bind abstention;
  - C2 composition of new structures from known phrases + case variants of
    taught structures;
  - C3 order/hierarchy discrimination (bracketing/hierarchy, leaf order,
    same-structure case variants, bind-target differences);
  - C4 cross-phrase element binding (bind nodes referencing leaf word
    positions across phrases);
  - C5 partial structure reconstruction (word-slot / missing-phrase
    placeholders; unique vs ambiguous/no-match abstention);
  - C6 verify/selective repair: valid, word-typo repaired by frozen
    Stage-W memory, selective leaf-word repair with repaired component id,
    selective bind repair with repaired bind id, ambiguous/uncorrectable/
    unknown abstention.
- **Stage-C floors** (`STAGE_C_FLOORS`): C1 recall `0.99`, unseen abstention
  `0.95`, C2 composition `0.95` + gain `>=0.50`, C2 variants `0.95` + gain
  `>=0.50`, C3 order `0.90` + gain `>=0.50`, C4 binding `0.95` + gain
  `>=0.50`, C5 reconstruct `0.90`, abstention `0.90`, C6 valid/typo/leaf/
  bind repair `0.90`, abstention `0.90`; false-accept `<=0.05`.
- **Causal ablations**: `phrase_memory_only` (Stage P raw taught-phrase
  journal only, no frozen Stage-W composition → C2 variants and C5
  reconstruction drop `>=0.50`), `no_word_repair` (word repair disabled →
  C6 typo repair drops `>=0.50`), `no_uppercase_associations` (Stage-L
  uppercase forms removed → C2 variants drop `>=0.50`).
- **Cold reload**: child processes for both arms load only public structure
  inputs + structure journals (+ frozen Stage-P phrase journal, Stage-W word
  journal, Stage-L associations for with arm); no gold passed;
  predictions/metrics must equal hot.
- **Retention of all previous competences**: frozen Stage-L, Stage-W and
  Stage-P runtimes are re-executed read-only against their original public
  exams; predictions must equal stored cold-reload predictions bit-for-bit;
  all frozen artifacts SHA-256 checked before/after.
- Structure conflict probe fail-closed both arms; historical lineage/core/
  checkpoints/native-access 11/11/retention checked read-only; no neural
  encoder/training/external adapter/LLM/network; no raw question text;
  `promotion=NONE`; `capability_result=PARTIAL` only when Stage-C mastery/
  comparison gates pass else `FAIL`; protocol gates separate.
- **No semantic layer executed/claimed**: this version is structural only;
  semantics over this foundation remains a separate future layer to be
  measured independently. Human semantic audit pending.
