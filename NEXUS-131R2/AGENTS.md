# NEXUS-131R2

Semantic Information Preservation Audit. Root TRIL-Nexus instructions apply;
NEXUS-120..131R1 and all earlier artifacts remain read-only.

- Evaluates frozen NEXUS-115 parse checkpoint, the **correct NEXUS-115 reverse
  checkpoint** (`reverse-step-0512.pt`) and NEXUS-116R1 composed checkpoint on
  fresh contrastive relation probes.
- Separates:
  - parser contract accuracy;
  - representational capacity (can contract v2 distinguish fine relations?);
  - reverse/realizer lexical preservation and fine-relation preservation;
  - surface fidelity;
  - contract roundtrip consistency (internal consistency only, not semantic
    proof).
- Fine-relation ontology is an evaluation-only audit rubric, never an
  inference synonym dictionary; human semantic audit sheet remains pending.
- No training, no checkpoint modification, no loss/gradient evidence, no
  external LLM; promotion remains `NONE`.
