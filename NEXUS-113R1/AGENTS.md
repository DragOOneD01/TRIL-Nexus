# NEXUS-113R1

Isolated revision of NEXUS-113. Root TRIL-Nexus instructions apply.

- NEXUS-113 and earlier versions remain read-only.
- Arm `original + verifier=active`: keeps NEXUS-113 factor split, fixes verifier/selection by using active parser as verifier and attribute-floor-aware Stage-A selection.
- Arm `shifted + verifier=active`: shifts the held-out combination to `(@statement, @containment, @there_in, @negative)` and includes all `@which_entity` factor combinations in study, removing the relation/which+negative confound; same fixed verifier.
- `verifier=teacher` remains available as an optional ablation of the frozen Stage-A verifier.
- Fresh dev/exam vocabularies are used because the NEXUS-113 exam was already opened.
- No external LLM; 128x2; frozen core unchanged; promotion remains `NONE`.
- New outputs use fresh folders under `NEXUS-113R1/runs`.
