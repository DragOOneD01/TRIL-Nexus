# NEXUS-100

Factorized top-k parser on the frozen NEXUS-093 cognitive runtime. The root
TRIL-Nexus instructions apply.

- No external LLM, no Colab/remote service, no runtime teacher, no phrase table,
  no 069 solver in inference.
- Forward interpretation is a factorized learned parser: canonical frame
  skeleton + separate topic head for `@identity/@skills/@limits/@turn` + slot
  pointers. It exposes a ranked top-k set instead of one argmax template.
- Reverse realization reuses the trained R9 transducer path.
- Study corpus is the offline NEXUS-099 paraphrase corpus; development,
  reverse-development and the sealed examination are unchanged from NEXUS-094R1.
- Translator remains advisory; HRL/Frontier authority and `request_access` are
  preserved. Conflict among top-k candidates produces an abstention, not a
  commit, while all hypotheses remain visible in the analysis trace.
- New outputs use fresh folders under `NEXUS-100/runs`; promotion remains `NONE`.
