# NEXUS-101

English-prior reverse realizer on top of the frozen NEXUS-100R1 factorized
top-k parser. The root TRIL-Nexus instructions apply.

- No external LLM, no Colab/remote service, no runtime teacher, no phrase table,
  no 069 solver in inference.
- Forward parser is the read-only NEXUS-100R1 selected checkpoint
  (`step-4096.pt`, SHA-256 `9d183fee4febf6bce14206bc9a78e217083de187783dba56683128c6e269a688`).
- Only the separate reverse realizer learns. It is initialized from the
  protected NEXUS-093 owner-run step-2048 weights on the expanded vocabulary,
  pretrained as an English conditional LM on study/replay English text, then
  trained on frame-sequence -> English pairs with an English-LM retention term.
- Study corpus is the offline NEXUS-099 paraphrase corpus; development,
  reverse-development and the sealed examination remain NEXUS-094R1 splits.
- Translator remains advisory; HRL/Frontier authority and `request_access` are
  preserved. Promotion remains `NONE`.
- New outputs use fresh folders under `NEXUS-101/runs`.
