# NEXUS-167R7 implementation report

## Status

**IMPLEMENTED_NOT_RUN.** No training/inference executed by coding agent.

## Purpose

Stage P after Stage L (R5R4) and Stage W (R6) passed: phrase-concept
composition over the frozen Stage-W word-concept memory, with mandatory
comparison `with_stage_w` vs `without_stage_w` under equivalent phrase
teaching stream and evaluation, demonstrating compositional reuse of prior
competences rather than phrase memorization alone.

## Files (all new, versioned; no earlier file edited)

- `phrase_runtime.py`: `PhraseConceptRuntime` shared by both arms.
  - with word memory: resolves each token via frozen R6 `WordConceptMemory`
    (which uses frozen Stage L letter associations + positional binding +
    word repair); phrase concept = ordered tuple of word concepts; compose,
    same_order, reconstruct (partial + candidates), verify_repair
    (valid/repaired/ambiguous/insufficient), explicit no_commitment.
  - without word memory: raw phrase salted-SHA-256 association memory only;
    learns taught phrase forms exactly; no partial/repair.
  - phrase `learn_phrase` with conflict fail-closed; journals store
    word-concept sequences + phrase concept or raw phrase hash + phrase
    concept (no plaintext phrase tokens); save/load exclusive; selfcheck.
- `exams167r7.py`: independent Stage-P suite builder + sealed gold + exact
  evaluator + `STAGE_P_FLOORS` + selfcheck. Vocabulary = 180 learned words/
  concepts from R6 teaching stream; phrase forms = synthetic token sequences
  (2–3 distinct learned words); phrase meaning = ordered tuple of learned
  word-concept IDs. Blocks: P1 recall `150` + unseen `30` (unknown synthetic
  screened distance>=2 + non-letter); P2 composition `150` novel combinations
  + variants `100` case-varied taught phrases; P3 order `120` pairs; P4
  reconstruct `80` unique + `30` ambiguous + `15` no-match; P5 verify/repair
  `40` valid + `40` word-typo + `40` phrase-repair + `25` ambiguous + `15`
  uncorrectable + `15` unknown. Public contains inputs only, no gold.
- `run.py`: license-gated corpus/split manifest; frozen Stage-W parent
  verification (status/gates/mastery/promotion, Stage-L association hash
  consistency, 180 word-memory associations, 180/180 vocabulary coverage);
  builds suite; teaches both arms identical stream; conflict probes both arms;
  hot predictions + grader; causal ablations (`no_word_repair`,
  `no_uppercase_associations`); cold-reload children for both arms without
  gold; Stage-W/Stage-L artifact hashes before/after + retention; lineage/
  core/checkpoint/access 11/11/retention gates; writes summary/REPORT/
  manifest/results.zip; `promotion=NONE`.
- `AGENTS.md`, `README.md`, `IMPLEMENTATION_REPORT.md`.

## Acceptance / rejection (`STAGE_P_FLOORS`)

- P1 recall with/without `>=0.99`; unseen abstention with/without `>=0.95`.
- P2 composition with `>=0.95` and gain vs without `>=0.50`; variants with
  `>=0.95` and gain `>=0.50`.
- P3 order with `>=0.90` and gain `>=0.50`.
- P4 unique reconstruct with `>=0.90`; abstention with/without `>=0.90`.
- P5 valid/typo-repair/repair with `>=0.90`; abstention with/without `>=0.90`;
  false-accept `<=0.05` all blocks/arms.
- Causal ablations: no-word-repair drops P5 typo repair `>=0.50`;
  no-uppercase-associations drops P2 variants `>=0.50`.
- Protocol gates: Stage-W parent verified/retained, phrase conflict
  fail-closed, cold reload both arms, integrity/lineage/core/access/retention,
  no Stage C, no external adapter/neural encoder/training/LLM/network, no raw
  question text, `promotion=NONE`.

## Limits

Controlled symbolic phrase-composition pilot: opaque word concepts, synthetic
phrases over learned word tokens, no semantic roles/relations/syntax, no
hand-coded grammar or grammar discovery claim (future NEXUS-168 audit), no
Stage C. The advantage of `with_stage_w` is compositional generalization,
order binding, partial reconstruction and repair reuse from frozen Stage-W/
Stage-L competences (causally confirmed by ablations), not natural-language
semantic understanding. Human semantic audit pending.

## Owner command

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-167R7\run.py --license-ack --out .\NEXUS-167R7\runs\stage-p-phrases-v1
```
