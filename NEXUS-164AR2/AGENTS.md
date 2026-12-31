# NEXUS-164AR2

Selfcheck fixture fix for NEXUS-164AR1; root TRIL-Nexus instructions apply;
earlier versions/runs/checkpoints read-only.

- 164AR1 startup failed: `model164` selfcheck false because `frontier_tie_abstains`
  fixture used confidences 0.9/0.8 (gap 0.10 > margin 0.01), so it was not a
  tie. R2 uses 0.9/0.895 (gap 0.005 < 0.01); logic unchanged.
- R1 root sys.path fix and 164A 5-arm cognitive-integration logic retained:
  frozen 162A weights + A baseline, B typed_binding, C verify_repair, D full
  8-contract HRL loop + memory + frontier tie abstention (HRL Composer graph/
  paths), E structured-spec reference; recovery/regression/abstention metrics;
  no training/weights updates/SVAMP-GSM8K training/official test/LLM/Colab;
  `promotion = NONE`. New outputs under `NEXUS-164AR2/runs`.
