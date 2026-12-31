# NEXUS-166B

Real-language ConceptMemory projection pilot on the approved local ASDiv/MAWPS
train corpus. Root TRIL-Nexus instructions apply; all earlier versions/runs/
checkpoints/model files are read-only; no earlier file is edited.

- **Learning target approved by owner**: actually learn token embeddings +
  a token-state → ConceptMemory projection on **real words**, validated on
  **real language**.
- Fresh isolated `model166b.py` (`ConceptMemorySeq2Seq`): bounded token-level
  seq2seq backbone (dim192/layers3/heads4/ff512/dropout0.2) + learnable
  `TokenConceptProjection`:
  - real source tokens use the 155A hybrid tokenizer (train-only vocab,
    word/char fallback); embeddings trained from scratch;
  - contextual token states are projected via learned query + cosine attention
    into a learnable ConceptMemory of 48 concept prototypes;
  - concept context is fused as a learned residual into encoder memory before
    the decoder;
  - target tokens are 157A silver evidence graph tokens derived from train
    equations only (ROLES/REL/GOAL/ANSWER); tiny orthogonality diversity
    regularizer keeps concept prototypes non-degenerate.
- Training: AdamW + warmup/cosine decay + weight decay + label smoothing +
  gradient clipping; dev-only early stop/best restore; same salted split
  (`salt=NEXUS-158A`), corpus, tokenizer policy, evidence schema, evaluation
  helpers, dev-only calibration and native 157A synthesis → 152B J1-J8 →
  151/VM runtime as 164B for a **matched comparison**.
- Real-language validation: dev + sealed same-split extraction/end-to-end;
  exposed-50 and SVAMP observed regression only (never training/selection);
  official GSM8K test sealed/not accessed. Sealed split was already observed in
  the 164B lineage, so results are controlled comparative, not a new unseen
  seal.
- `--license-ack` required before reading/training on ASDiv/MAWPS train.csv;
  no raw third-party question text in run artifacts (hashes/aggregates only;
  model vocab/evidence tokens in checkpoint as in 164B); no LLM/Colab/cloud.
- Concept diagnostics: aggregate attention entropy/max weight/active concepts,
  prototype effective rank/off-diagonal cosine, parameter deltas from init;
  no raw tokens/questions stored.
- Checkpoint reload verification on a deterministic dev subset; historical
  lineage checkpoints/core/access 11/11/retention gates; protocol gates
  reported separately from `capability_result` (`PARTIAL`/`FAIL`); `promotion
  = NONE`; human semantic audit pending. Outputs under `NEXUS-166B/runs`.
