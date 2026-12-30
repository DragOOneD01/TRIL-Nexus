# NEXUS-149CR3

Fix for NEXUS-149CR2 training/decode diagnostics and training-evolution plot.
Root TRIL-Nexus instructions apply; NEXUS-149CR2 and all earlier artifacts/runs
read-only.

- Diagnosis: `MathSeq2Seq.generate` decoded in a batch until every row emitted
  EOS; finished rows kept generating tokens after EOS, and `_decode_row_ids`
  did not truncate at the first EOS. Short 3-token programs (add/sub/mul/div/
  units) therefore got post-EOS garbage appended (`add 10 2 2`), while longer
  fraction/multi-step programs looked perfect. The same bug corrupted
  `dev_exact` during early-stop selection.
- R3 fixes `generate` (finished rows stay at EOS) and `_decode_row_ids`
  (truncate at first EOS); preloads fixed 149BR1 modules; reuses independent
  curriculum/evaluation protocol; adds `training-curve.csv` + `training-curve.svg`
  (pure stdlib, dev logs only, never exam labels/GSM8K).
- Same guards: no GSM8K training/fitting, no test split, no benchmark-specific
  rules, no external LLM; historical artifacts read-only; new run folder;
  `promotion = NONE`; human semantic audit pending.
