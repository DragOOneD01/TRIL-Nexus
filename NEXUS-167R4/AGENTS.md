# NEXUS-167R4

Stage-L-only **extended capacity/training** diagnostic, following R3R2
(0.3525 < 0.40). Root TRIL-Nexus instructions apply; all earlier versions/runs/
checkpoints read-only; no earlier files edited.

- Hard boundary: **NO Stage W/P/C** code/progression exists; mastery threshold
  **0.40 unchanged**. Stage L must reach mastery before any future downstream
  version may exist.
- Reuses R3R2 corrected stable all-position single-mask evaluation + bootstrap
  CI/SE, legacy-metric comparison, unigram/bigram baselines and

  statistically grounded rollback (`max(0.02, 2*SE)`), keeping rollback/LR
  halving and logging legacy ±0.01 would-trigger counts.
- Three arms, 2500 steps/arm on real train-only word types (2819 train / 319
  heldout):
  - `bgru128_long`: previous best architecture, longer training;
  - `bgru256_long`: larger hidden/embedding, multi-mask 25% objective;
  - `bgru256_single`: larger hidden/embedding, exact single-mask objective
    matching evaluation.
- No raw question text stored; `--license-ack`; no LLM/Colab/cloud; no
  SVAMP/GSM8K training; official GSM8K test untouched; integrity/lineage/core/
  access/retention gates; `capability_result=PARTIAL` only if mastery passes
  else `FAIL`; `promotion=NONE`. Outputs under `NEXUS-167R4/runs`.
