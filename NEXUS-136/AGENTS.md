# NEXUS-136

Concept-grounded language acquisition architecture and serious bounded
training experiment. Root TRIL-Nexus instructions apply; NEXUS-120..135 and
all older artifacts/checkpoints remain read-only.

- New version folder; no old version rolled back.
- Reuses historical HRL/Frontier access/recovery/native execution components
  read-only from NEXUS-090R1/NEXUS-090R3 and the Academy/core setup.
- New architecture:
  - learned concept memory (`ConceptMemory`) trained on concept
    identity/category/property/contrast/inverse facts;
  - lexical association from contextual token states to concept prototypes;
  - action/item/attribute concept heads + owner/quantity copy pointers;
  - optional trainable NEXUS-136 HRL grounding adapter reranking candidate
    objectives; historical native core weights remain frozen and verified
    unchanged (`core.unchanged()`).
- Two curriculum arms (`concept_first`, `direct`) x two HRL modes
  (`frozen`, `trainable`) = four arms, budget 2048 updates per arm.
- Study covers all concept words but only a subset of attribute-item
  combinations; development/exam use disjoint held-out compositions of seen
  concepts. Gold objectives/answers/worlds are evaluator-only.
- No external LLM, no hardcoded runtime answer lookup, no phrase-to-answer
  table, no parser veto; HRL/Frontier remains authority.
- Cold exam in a separate process; selection on development behavior only;
  loss/gradient are optimization telemetry only.
- `promotion` remains `NONE`; human semantic audit remains pending.
- New outputs use fresh folders under `NEXUS-136/runs`.
