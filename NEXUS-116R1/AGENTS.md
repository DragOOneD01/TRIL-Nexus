# NEXUS-116R1

Revision replacing the postponed mutual-learning experiment with the prioritized
decomposed faithful-realization experiment. Root TRIL-Nexus instructions apply.

- NEXUS-116 and earlier artifacts remain read-only.
- Active model starts from the NEXUS-115 chosen reverse checkpoint; frozen NEXUS-115 parser is the anchor reference.
- Base realizer: semantic frame with polarity normalized to positive -> positive surface.
- Polarity editor: positive surface + @polarity @negative -> negative surface; trained only on study polarity pairs.
- Roles/constraint vocabulary and predicate split follow NEXUS-115; fresh dev/exam surfaces exclude NEXUS-115 and attempted NEXUS-116 prepared surfaces.
- Parser replay protects parse; cold exam reports `beam_faithful` and preserves the parse >= anchor gate.
- Exam CLI no longer requires `--source-fit-dir`; report guards missing metrics after child failures.
- No external LLM; 128x2; frozen core unchanged; promotion remains `NONE`.
- New outputs use fresh folders under `NEXUS-116R1/runs`.
