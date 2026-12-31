# NEXUS-167R9

Stage-S bounded semantic layer over the frozen Stage L→W→P→C chain
(`NEXUS-167R8` `STAGE_C_COMPOSED_STRUCTURES_PASSED`), implementing the
owner-run `NEXUS-167R9-AUDIT` design. Root TRIL-Nexus instructions apply;
all earlier versions/runs/artifacts are read-only; no earlier file edited.

- **Separate grounded semantic lexicon journal** over 24 selected learned R6
  word concepts, taught by a public typed-atom curriculum
  (`entity/object/quantity/action` types, opaque atoms with evidence
  provenance); `SemanticLexicon` handles bound/consistent/conflict
  fail-closed, retraction + restore, cold reload; no spelling lookup, no
  plaintext words in journal.
- **Semantic composition over frozen R8 structures**: `SemanticRuntime`
  maps frozen structure trees (phrase leaves, ordered groups, cross-phrase
  binds) to typed semantic trees via learned associations; unknown/ungrounded
  word semantics abstain; no grammar discovery claim; semantic output is a
  revisable reading only (no authority veto over HRL/evidence).
- **Independent exams S0–S4** (`exams167r9.py`, public inputs separated from
  sealed gold):
  - S0 structure control (frozen R8 structural composition, parity control);
  - S1 lexicon recall + ungrounded/unknown word abstention;
  - S2 composition over new structures, cross-phrase bindings and case
    variants;
  - S3 semantic claim verification (true accept / false rejection /
    unresolved abstention);
  - S4 semantically constrained unique reconstruction and selective repair
    vs ambiguous/no-match abstention (structurally ambiguous by construction;
    semantic requirement disambiguates).
- **Arms / separate contribution measurement**: `with_semantic` vs
  `structure_only` baseline under identical public inputs/stream; causal
  ablations `lexicon_lesion` (retract entity/object/quantity entries while
  keeping structure → S1/S2 drop, S0 structure control unchanged) and
  `no_semantic_bind` (bind composition disabled → S2 bindings drop).
- **Floors** (`STAGE_S_FLOORS`): S0 structure control `0.95` both arms;
  S1 recall `0.95`, unseen `0.95`; S2 composition `0.95`, bindings/variants
  `0.90`; S3 true/false/unresolved `0.90`; S4 reconstruct/repair unique
  `0.90`, abstention `0.90`; gains vs structure-only `>=0.50`; false-accept
  `<=0.05`.
- **Retention**: frozen Stage L/W/P/C competences re-executed read-only on
  original public exams (bit-identical predictions) + SHA-256 unchanged;
  audit parent verified; cold reload children for both arms without gold.
- No training/neural encoder/external adapter/LLM/network/raw question text;
  no grammar discovery claim; semantic layer not authority/veto; historical
  lineage/core/checkpoints/native-access 11/11/retention checked read-only;
  `promotion=NONE`; `capability_result=PARTIAL` only when Stage-S mastery/
  comparison gates pass else `FAIL`; protocol gates separate; human semantic
  audit pending.
