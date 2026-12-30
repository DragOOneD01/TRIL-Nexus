# NEXUS-117R1

Revision of NEXUS-117 (hierarchical type curriculum experiment). Root
TRIL-Nexus instructions apply; NEXUS-117 and all earlier artifacts remain
read-only.

- Fixes the post-step-64 selection crash (`KeyError: 'type_category_rate'`) by
  emitting consistent type/item category metric names from `parse_metrics`.
- Fixes fresh development/exam sampling so both item categories (`@fruit`,
  `@object`) and all queried type categories (`@container`, `@person`,
  `@animal`, `@none`) are actually exercised; NEXUS-117's first-slice sampler
  produced only fruit items and no animal queried entities in dev/exam.
- Keeps the same compact 128x2 `Factor115` transducer, Semantic Contract v2
  generic constraints, NEXUS-115 templates/predicate split, held-out combination
  `(@statement, @containment, @there_in, @negative)` and frozen native core
  setup (`study091r4.setup`). No external LLM and no runtime lookup.
- Adds only two small auxiliary category heads on raw token features:
  `type_category` (`@container`, `@person`, `@animal`, `@none`) and
  `item_category` (`@fruit`, `@object`). Type/item subtype identity remains
  copied through the existing pointer mechanism.
- Study covers every entity token used by development and examination; surfaces
  are disjoint across splits.
- Compares two matched training-order arms on the same data, model, seed and
  budget: `curriculum` (positive identity/category -> which-entity subtype
  contrast -> full study) versus `direct` (full study from step 1).
- All neural weights are new candidate weights in fresh NEXUS-117R1 run folders;
  the frozen native core / Academy checkpoints remain unchanged.
- The owner runs preparation, training, cold examination and interaction
  locally. Coding agents do not execute training or exams. Promotion remains
  `NONE`; synthetic diagnostics are not general language competence.
