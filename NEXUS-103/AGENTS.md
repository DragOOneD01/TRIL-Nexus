# NEXUS-103

Compositional semantic planner + round-trip critic over the frozen NEXUS-100R1
model. The root TRIL-Nexus instructions apply.

- No transformer is enlarged: the learned parser/realizer remain NEXUS-100R1
  (dim 128, 2 layers, checkpoint SHA `9d183fee...`), read-only.
- NEXUS-103 adds only a planner that proposes alternative frame groupings
  (full sequence, contiguous splits, per-frame units) for multi-frame responses
  and a critic that verifies the proposal by parser round-trip, selecting a
  verified realization when the direct full-sequence realization fails.
- No external LLM, no Colab/remote service, no runtime teacher, no phrase table;
  planner uses only frame structure and learned realizer outputs.
- Translator remains advisory; HRL/Frontier authority and `request_access` are
  preserved. Promotion remains `NONE`.
- New outputs use fresh folders under `NEXUS-103/runs`.
