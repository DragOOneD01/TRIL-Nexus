# NEXUS-158AR1

Fix release for NEXUS-158A startup selfcheck. Root TRIL-Nexus instructions
apply; NEXUS-158A and all earlier versions/runs/checkpoints read-only.

- 158A failed before training because `calibration158a.selfcheck` fallback
  fixture accidentally included one correct row at confidence 0.9, so at
  min_precision 0.99 a feasible threshold existed and `fallback_abstain_all`
  was never exercised. R1 uses an all-wrong fallback fixture; calibration
  logic itself unchanged (and already correct).
- R1 copies 158A files, updates version/folder provenance assertions to
  `NEXUS-158AR1`, fresh output folder required.
- Scope unchanged: return to pre-René direct slot-program line on real
  ASDiv/MAWPS teacher-language corpus; read-only distribution audit vs
  synthetic 151 and observed SVAMP; fresh salt `NEXUS-158A`; train-only
  tokenizer min_freq=1; classical recipe; dev-only precision-target calibration
  (default >=0.85); pre-René 151 runtime; full training logs in REPORT/summary;
  SVAMP observed regression only (never training/selection); no GSM8K test;
  no external LLM/Colab; honest `protocol_gates_all_true` separate from
  `capability_result` (`PARTIAL`/`FAIL`); `promotion = NONE`.
- New outputs under `NEXUS-158AR1/runs`.
