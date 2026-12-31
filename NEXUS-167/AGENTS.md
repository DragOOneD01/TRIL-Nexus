# NEXUS-167

Staged real-language curriculum **L → W → P → C** on the approved local
ASDiv/MAWPS train corpus with Academy-style safe-step/rollback/LR halving,
prior-stage retention, replay/KL/cosine distillation, René transfer controls and
matched 164B comparison. Root TRIL-Nexus instructions apply; all earlier
versions/runs/checkpoints read-only; no earlier file edited.

- **Ordered stages, each frozen before next**:
  - **L letters/orthography**: `CharOrthography` masked-character denoising on
    real train word types; held-out real word-type character accuracy; frozen
    char encoder.
  - **W words → ConceptMemory**: `WordConceptModel`: real-word token embeddings
    + frozen Stage L char features via learned projection → learned
    `WordConceptMemory` (19 silver evidence concepts: ops/root/roles/quantity/
    relation/goal buckets) with cosine attention/prototype diversity; dev
    concept micro/macro-F1 mastery; frozen word encoder.
  - **P phrases**: `PhraseConceptSeq2Seq` decoder trained on simple real
    phrases (train relation-count threshold) with frozen Stage W memory;
    Academy-style safe-step rollback + LR halving; dev simple extraction/
    end2end floor.
  - **C composed phrases**: initialized from Stage P checkpoint; trained on
    composed real questions with 25% replay of Stage P simple phrases + KL and
    hidden-cosine distillation to frozen Stage P teacher + safe-step rollback/
    LR halving + simple-phrase retention floor; final dev/sealed/exposed-50/
    SVAMP regression.
- **René controls**: `no_letters` Stage W (same architecture, zero char
  features) and `no_words` Stage P (same decoder, random frozen word encoder)
  measure whether acquired competence helps new acquisition; gains reported
  honestly. Stage W frozen state retention in P/C verified.
- **Academy-style rules**: sequential stage order; dev-only mastery thresholds;
  prior-stage retention floors; replay + KL/cosine from previous stage;
  rollback to best state and LR halving on regression; explicit logs of
  rollbacks/LR halvings/replay/KL/cos losses. Declared stage floors are not a
  universal 0.90 general-competence claim.
- Same matched split/corpus/evidence-runtime as 164B (`salt=NEXUS-158A`) for
  controlled comparison; sealed split already observed in 164B lineage (not a
  new unseen seal); exposed-50/SVAMP observed regression only; no training on
  SVAMP/GSM8K; official GSM8K test sealed; `--license-ack` required; no raw
  third-party question text in artifacts; no LLM/Colab/cloud.
- Lineage 149FR1/150/151/164B checkpoint, 136R4 integrity, historical core,
  11/11 native access/retention gates; protocol gates separate from
  `capability_result` (`PARTIAL`/`FAIL`); `promotion=NONE`; human semantic audit
  pending. Outputs under `NEXUS-167/runs`.
