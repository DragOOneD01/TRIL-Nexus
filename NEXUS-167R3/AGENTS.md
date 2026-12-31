# NEXUS-167R3

**Stage-L-only diagnostic** after NEXUS-167R2 violated the prerequisite rule by
continuing to W/P/C after Stage L mastery failed (0.2539 < 0.40). Root
TRIL-Nexus instructions apply; all earlier versions/runs/checkpoints read-only.

- Hard boundary: **NO Stage W/P/C code paths exist or execute in this version**;
  regardless of outcome, no downstream progression occurs. `downstream_stages_
  executed=False`.
- Mastery threshold stays **0.40** unchanged (no threshold relaxation).
- Diagnoses Stage L on real ASDiv/MAWPS train word types only:
  - deterministic train/heldout word-type split (same 10% hash split style;
    held-out words are real words from train, not dev/sealed text);
  - **stable evaluation**: every character position of every held-out word
    masked one at a time (not one hash position on 256 words); bootstrap 95%
    CI/SE; first/middle/last/single strata;
  - transparent baselines: unigram character frequency and train-derived
    immediate-neighbour bigram context predictor;
  - three bounded char arms: `masked_bgru64` (old objective/architecture with
    stable eval), `masked_bgru128` (capacity test), `full_recon_bgru64`
    (training-objective test: reconstruct all positions after corruption);
  - Academy keep-rollback rule made statistically grounded: rollback best_state
    + halve LR only when validation drops below best by
    `max(0.02, 2*SE)`; logs also count how often the old ±0.01 rule would have
    rolled back (legacy-would-rollback audit); no rollback removal.
- Integrity/lineage/core/access 11/11/retention read-only; license ack; no
  SVAMP/GSM8K training; official GSM8K test untouched; no external LLM; no raw
  third-party text stored; `capability_result=PARTIAL` only if Stage L mastery
  passes else `FAIL`; `promotion=NONE`. Outputs under `NEXUS-167R3/runs`.
