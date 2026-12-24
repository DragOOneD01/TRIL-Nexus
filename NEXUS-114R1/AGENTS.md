# NEXUS-114R1

Revision of NEXUS-114 fixing two probe/evaluation issues while preserving
NEXUS-114 artifacts read-only. Root TRIL-Nexus instructions apply.

- Translator-support frame tolerance raised to 2 substitutions (legitimate `have`/`own` synonym), while realizer fidelity remains strict at 1.
- Evidence-insufficient probe now supplies an unrelated native inventory fact so the existing core returns `missing_world_knowledge`, rather than empty-state inventory-limit ambiguity.
- Still evaluation-only: no training, no binary abstain head, actual frozen native core evidence, promotion remains `NONE`.
- New outputs use fresh folders under `NEXUS-114R1/runs`.
