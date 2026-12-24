# NEXUS-102

Learned candidate reranker over the frozen NEXUS-100R1 factorized top-k parser.
The root TRIL-Nexus instructions apply.

- No external LLM, no Colab/remote service, no runtime teacher, no phrase table,
  no 069 solver in inference.
- Base parser is the read-only NEXUS-100R1 checkpoint (`step-4096.pt`, SHA-256
  `9d183fee4febf6bce14206bc9a78e217083de187783dba56683128c6e269a688`).
- Only the separate reranker learns on study candidates; development calibrates
  the conflict-aware commit threshold; sealed exam runs cold.
- Features separate parse margin/rank, bidirectional support gaps, topic
  agreement/conflict, and HRL/Frontier grounding + realization checks.
- Translator remains advisory; HRL/Frontier authority and `request_access` are
  preserved. Promotion remains `NONE`.
- New outputs use fresh folders under `NEXUS-102/runs`.
