# NEXUS-106

VHRL-adapted utterance-level policy optimization with verifiable rewards on the
frozen NEXUS-100R1 parser. The root TRIL-Nexus instructions apply.

- No external LLM, no Colab/remote service, no runtime teacher, no phrase table,
  no 069 solver in inference.
- Forward parser remains the read-only NEXUS-100R1 factorized top-k parser
  (`step-4096.pt`, SHA `9d183fee...`).
- Worker realizer stays 128x2 (no transformer growth), initialized from the
  selected NEXUS-105 stage-A plan-memory checkpoint (`5e4cbf08...`) or 100R1.
- Utterance-level policy optimization: stochastic worker rollouts are scored by
  a verifiable reward built from frozen parser round-trip frame coverage and
  exact verification (HRL/Frontier-style verification, no external reward LLM);
  policy gradient is combined with supervised and replay anchors.
- Study-only corpus; development, reverse-development and sealed examination
  remain NEXUS-094R1 splits.
- Translator remains advisory; HRL/Frontier authority and `request_access` are
  preserved. Promotion remains `NONE`.
- New outputs use fresh folders under `NEXUS-106/runs`.
