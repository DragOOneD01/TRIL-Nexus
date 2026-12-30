# NEXUS-149C

Academy Phase B training on independent general math curriculum. Root
TRIL-Nexus instructions apply; all earlier versions/runs read-only.

- New isolated MathSeq2Seq model (Transformer encoder-decoder, new params,
  new checkpoint under run folder); no historical weights changed.
- Training data generated only from independent NEXUS-149BR1 general math
  curriculum (add/sub/mul/div/fractions/units/multi-step); all 149B hashes
  (including frozen 149B exam) excluded from training/dev; no GSM8K training
  data used; no benchmark-specific parser/rules/lookup; no external LLM.
- Evaluator: exact prefix program tokens -> extended exact arithmetic extension
  (math_runtime149b) -> answer equality; per-case persistence.
- Same frozen 148B diagnostic questions rechecked with new model without using
  them for training; test split remains untouched; honest results including
  zero/low scores.
- Historical core/checkpoint integrity, 16 sidecars, 11 access regressions and
  native retention gates checked.
- Early stop on dev exact-program target 1.0 (patience 2), best checkpoint
  restored; taxonomy fields; `promotion = NONE`; human semantic audit pending.
- New outputs under fresh `NEXUS-149C/runs`.
