# NEXUS-162A

Concept-grounded math pilot on the recovered 136R4 Factor136 line: token
TransformerEncoder + ConceptMemory operation prototypes + left/right quantity
pointer queries, **no seq2seq decoder**. Root TRIL-Nexus instructions apply; all
earlier versions/runs/checkpoints read-only.

- Trains on approved ASDiv/MAWPS train corpus single binary-op rows
  (`add/sub/mul/div` root with two distinct quantity slots), salt=NEXUS-158A
  split; labels derived from curriculum equations only for supervision; no
  evaluator gold passed to runtime.
- Runtime: predicted operation + quantity pointer token positions mapped
  transparently to occurrence slots; native composer builds slot program;
  frozen 151 slot verification + stepwise native execution; dev-only
  precision-target calibration (default >=0.85) via read-only 158AR1 module;
  active abstention.
- Evaluates dev single-op, sealed full (all rows), sealed single-op component
  subset (diagnostic only, not runtime filter), exposed-50 full, SVAMP observed
  full; writes full training logs/curves/results; historical
  lineage/core/checkpoint/access/retention gates.
- No training on SVAMP/GSM8K; official GSM8K test sealed; no external
  LLM/Colab; honest `protocol_gates_all_true` separate from
  `capability_result` (`PARTIAL`/`FAIL`); `promotion = NONE`. Outputs under
  `NEXUS-162A/runs`.
