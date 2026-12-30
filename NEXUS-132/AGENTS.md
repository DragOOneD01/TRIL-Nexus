# NEXUS-132

Semantic Contract v3 fine-grained relation line. Root TRIL-Nexus instructions
apply; NEXUS-120..131R2 and all earlier artifacts remain read-only.

- Creates a new contract version with eight explicit relations:
  `@ownership`, `@keeping`, `@contact`, `@holding`, `@containment`,
  `@storage`, `@housing`, `@enclosure`.
- Builds fresh study/development/exam splits with disjoint role, constraint
  and quantity vocabularies and disjoint surfaces.
- Trains a new 128x2 factorized transducer from scratch; no NEXUS-115 or
  NEXUS-116R1 weights are loaded because their contract-v2 relation space is
  incompatible with contract v3.
- Reuses architecture and protocol only (Base110/factorized attention, staged
  parse -> reverse, masking/pointer binding, beam realization, sealed cold
  exam custody, behavioral selection). HRL Frontier authority is untouched.
- Parser input uses a transparent contract-v3 structural grammar mask that
  hides open-class arguments/constraints and preserves function words and the
  predicate token. The predicate-to-relation mapping is learned; no phrase
  table or hidden solver is added.
- Loss/gradient are optimization telemetry only; selection, gates and reports
  use behavior, relation preservation, lexeme preservation, composition and
  held-out combination performance.
- The human semantic audit CSV is produced with empty human labels; human
  labels remain pending. Promotion remains `NONE`.
- New outputs use fresh folders under `NEXUS-132/runs`.
