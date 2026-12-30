# NEXUS-117R2

Revision of NEXUS-117R1 (hierarchical type curriculum + decomposed faithful
realization). Root TRIL-Nexus instructions apply; NEXUS-117R1 and all earlier
artifacts remain read-only.

- Reuses NEXUS-117R1's category-balanced corpus/splits, Factor117 category
  heads, type/item labels, semantic key and cold-exam separation.
- Reuses NEXUS-116R1's validated decomposed faithful realizer: positive-
  normalized base realizer + learned positive-to-negative polarity edit.
- Changes the curriculum stage schedule: stage 1 includes all positive study
  rows (including positive `@there_in`), stage 2 is `@which_entity` contrast,
  stage 3 is full study, with allocation 1/4, 1/4, 1/2. The direct arm keeps
  full study from step 1.
- No external LLM, no runtime lookup, no change to the frozen native core, no
  new model size or external dependency. Promotion remains `NONE`; the cold
  exam and the historical integrity checks remain fail-closed.
- All new checkpoints, journals, prepared data and reports go into fresh
  `NEXUS-117R2/runs` folders. The owner runs training/examination locally.
