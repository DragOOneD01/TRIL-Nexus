# NEXUS-098

Reverse-only English realizer on top of the fixed NEXUS-095R1 arm-C forward
parser. The root TRIL-Nexus instructions apply.

- No external LLM, no Colab/remote service, no runtime teacher, no phrase table.
- Forward parser remains the read-only arm-C modular parser; only a separate
  reverse seq2seq realizer is trained on frame sequence -> English pairs.
- Development, reverse-development and sealed examination remain the
  NEXUS-094R1 splits.
- Translator remains advisory; HRL/Frontier authority and `request_access` are
  preserved.
- New outputs use fresh folders under `NEXUS-098/runs`; promotion remains `NONE`.
