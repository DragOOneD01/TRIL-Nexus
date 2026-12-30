# NEXUS-117

Hierarchical type curriculum experiment (owner insight from 2026-12-25).
Root TRIL-Nexus instructions apply; NEXUS-116R2R1 and all earlier artifacts
remain read-only.

- Reuse the compact 128x2 `Factor115` transducer, Semantic Contract v2 generic
  constraints, NEXUS-115 templates/predicate split and the frozen native core
  setup (`study091r4.setup`), with no external LLM and no runtime lookup.
- Add only two small auxiliary category heads on raw token features:
  `type_category` (`@container`, `@person`, `@animal`, `@none`) and
  `item_category` (`@fruit`, `@object`). Type/item subtype identity remains
  copied through the existing pointer mechanism.
- Study covers every entity/token used by development and examination; surfaces
  are disjoint across splits; the held-out factor combination remains
  `(@statement, @containment, @there_in, @negative)`.
- Compare two matched training-order arms on the same data, model, seed and
  budget: `curriculum` (positive identity/category -> which-entity subtype
  contrast -> full study) versus `direct` (full study from step 1).
- All neural weights are new candidate weights in fresh NEXUS-117 run folders;
  the frozen native core / Academy checkpoints remain unchanged.
- The owner runs preparation, training, cold examination and interaction
  locally. Coding agents do not execute training or exams. Promotion remains
  `NONE`; synthetic diagnostics are not general language competence.
