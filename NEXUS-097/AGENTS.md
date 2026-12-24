# NEXUS-097

Compositional offline corpus + parser training. The root TRIL-Nexus instructions
apply.

- No external LLM, no Colab/remote service, no runtime teacher, no phrase table.
- Study corpus is deterministically generated offline from authored training
  schemas/lexicons (`corpus097.py`); development, reverse-development and the
  sealed examination remain the NEXUS-094R1 splits.
- The trained component is the NEXUS-095R1 arm-C modular parser architecture
  (template classifier + slot pointer) plus its reverse seq2seq transducer;
  historical 093/094/094R1/094R2/095/095R1/096/096R1 files remain read-only.
- Translator remains advisory and never vetoes `request_access`, Frontier,
  evidence or native execution.
- New outputs use fresh folders under `NEXUS-097/runs`; promotion remains `NONE`.
