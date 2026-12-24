# NEXUS-105

Grounded language-faculty prototype (stage A) on the frozen NEXUS-100R1 forward
parser. The root TRIL-Nexus instructions apply.

- No external LLM, no Colab/remote service, no runtime teacher, no phrase table,
  no 069 solver in inference.
- Forward parser remains the read-only NEXUS-100R1 factorized top-k parser
  (`step-4096.pt`, SHA-256 `9d183fee...`).
- Reverse realizer is a separate 128x2 transducer initialized from the frozen
  parser's shared transducer/embeddings (no transformer growth), extended with
  a learned plan-context memory that aggregates the formal frame sequence into
  the encoder context; trained on the expanded multi-frame response corpus.
- Study-only corpus NEXUS-105 adds multi-claim and contact+claim response
  constructions; development, reverse-development and sealed examination remain
  NEXUS-094R1 splits.
- Translator remains advisory; HRL/Frontier authority and `request_access` are
  preserved. Promotion remains `NONE`.
- New outputs use fresh folders under `NEXUS-105/runs`.
