# NEXUS-167R3R2

Fresh fix release for NEXUS-167R3/R3R1. Root TRIL-Nexus instructions apply; all
earlier versions/runs/checkpoints read-only.

- Root cause of R3R1 failure: `stable_accuracy` compared raw per-position
  predictions `[variants, width]` against one target per variant (`[variants]`)
  → tensor size mismatch. `legacy_single_mask_accuracy` had the same pattern.
- R3R2 wrapper selects the prediction at each variant's masked position via
  `gather(1, positions)` in both stable and legacy metrics, wires corrected
  functions into the legacy module globals used by `train_arm`, and preserves
  the fixed selfcheck from R3R1.
- Stage-L-only diagnostic unchanged: no W/P/C, threshold 0.40 unchanged,
  stable all-position eval + bootstrap CI/SE, baselines, three arms, statistical
  rollback rule; `promotion=NONE`. Outputs under `NEXUS-167R3R2/runs`.
