# NEXUS-167R3R1

Fresh selfcheck-fix release for NEXUS-167R3. Root TRIL-Nexus instructions apply;
NEXUS-167R3 and all earlier versions/runs/checkpoints remain read-only.

- Root cause of R3 failure: `stage_l.selfcheck()` expected predictions shape
  `[8]` but `_predict_batches` returns `[variants, positions]` = `[8,5]`;
  selfcheck failed before any training.
- R3R1 overrides only `stage_l.selfcheck()` (expects `[variants, width]`) and
  wraps NEXUS-167R3/run.py read-only with HERE/VERSION switched to R3R1.
- No Stage W/P/C; mastery threshold 0.40 unchanged; Stage-L-only diagnostic
  (stable all-position eval + bootstrap CI/SE, baselines, three arms, statistical
  rollback rule); `promotion=NONE`. Outputs under `NEXUS-167R3R1/runs`.
