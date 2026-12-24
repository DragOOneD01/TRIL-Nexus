# NEXUS-097R1

Revision of NEXUS-097: user-only parser templates, controlled claim sequences
and new user-facing paraphrase constructions, plus the learned reranker from
NEXUS-096R1 for calibration. The root TRIL-Nexus instructions apply.

- No external LLM, no Colab/remote service, no runtime teacher, no phrase table.
- Study corpus is deterministically generated offline from authored training
  schemas/paraphrases; development, reverse-development and sealed exam remain
  the NEXUS-094R1 splits.
- Parser forward templates are built only from user-facing study rows and legacy
  replay, preventing claim-sequence template explosion.
- Reranker is trained on study only; development calibrates threshold; cold exam
  runs separately.
- Historical 093/094/094R1/094R2/095/095R1/096/096R1/097 sources pinned
  read-only; promotion remains `NONE`.
