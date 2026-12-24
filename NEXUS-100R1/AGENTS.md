# NEXUS-100R1

Revision of NEXUS-100 fixing the `make_model()` unpacking bug in training.
The root TRIL-Nexus instructions apply.

- NEXUS-100 sources remain read-only and pinned; the failed run folder is left
  untouched as evidence.
- Model, corpus, development, reverse-development and sealed examination are
  unchanged from NEXUS-100.
- No external LLM, no Colab/remote service, no runtime teacher, no phrase table.
- Translator remains advisory; HRL/Frontier authority and `request_access` are
  preserved. Promotion remains `NONE`.
- New outputs use fresh folders under `NEXUS-100R1/runs`.
