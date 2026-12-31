# NEXUS-164AR1

Fix release for NEXUS-164A import path. Root TRIL-Nexus instructions apply;
NEXUS-164A and all earlier versions/runs/checkpoints read-only.

- 164A failed at import with `ModuleNotFoundError: No module named
  'nexus021r1'` because repository ROOT was not in sys.path. R1 adds `str(ROOT)`
  to `_order` after dependency directories, updates local model164 provenance
  assertion and version/folder guard to NEXUS-164AR1, requires fresh output.
- Logic unchanged from 164A: frozen 162A weights + HRL typed_binding /
  verify_repair / frontier / memory / 8-contract loop vs structured-spec
  reference; recovery/regression/abstention metrics; HRL Composer graph/paths
  planner calls; no weight updates/training/SVAMP-GSM8K training/official GSM8K
  test/external LLM/Colab; `promotion = NONE`. New outputs under
  `NEXUS-164AR1/runs`.
