# NEXUS-099

Compact 4-layer seq2seq transformer trained from scratch on a larger offline
paraphrase corpus. The root TRIL-Nexus instructions apply.

- No external LLM, no Colab/remote service, no runtime teacher, no phrase table.
- Study corpus is deterministically generated offline (`corpus099.py`);
  development, reverse-development and sealed examination remain the
  NEXUS-094R1 splits.
- Model: `Translator099`, a 4-layer/dim-192 transducer with word + char-ngram
  features and pointer copy, trained locally from scratch.
- Translator remains advisory; HRL/Frontier authority and `request_access` are
  preserved.
- New outputs use fresh folders under `NEXUS-099/runs`; promotion remains `NONE`.
