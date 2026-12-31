# NEXUS-164AR3

Runtime expression fix for NEXUS-164AR2; root TRIL-Nexus instructions apply;
earlier versions/runs/checkpoints read-only.

- 164AR2 failed after evaluations in `_evaluate_rows` hrl_stats sums:
  `sum(int(bool(item.get('memory_hit')) for item in entries))` passed a
  generator to `int()` (TypeError). R3 fixes all five sums (memory_hits,
  typed_rejected_total, repaired_total, frontier_ambiguous_total,
  rows_with_selected) with explicit generator expressions.
- R2 tie selfcheck fixture and R1 root sys.path fixes retained. Logic unchanged:
  frozen 162A weights + A baseline, B typed_binding, C verify_repair, D full
  8-contract HRL loop+memory+frontier tie abstention (HRL Composer graph/paths),
  E structured-spec reference; recovery/regression/abstention metrics; no
  training/weights updates/SVAMP-GSM8K training/official test/LLM/Colab;
  `promotion = NONE`. New outputs under `NEXUS-164AR3/runs`.
