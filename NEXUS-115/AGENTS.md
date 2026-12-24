# NEXUS-115

Open-predicate/morphology generalization experiment. Root TRIL-Nexus instructions apply.

- NEXUS-114R1 and earlier artifacts remain read-only.
- Argument masking is applied only to known role/constraint values; OOV non-argument tokens keep lexical shape and character n-grams.
- Role/constraint vocabularies stay the known study vocabularies in dev/exam so argument masking remains exact while predicate forms are isolated.
- Study sees base stems `keep/store/house` in base forms; dev/exam use unseen third-person forms `keeps/stores/houses`.
- Shifted factor split keeps all `@which_entity` combinations in study and holds out `(@statement, @containment, @there_in, @negative)`.
- Completely unseen lexeme stems (`retain/enclose`) are a separate diagnostic ceiling, not part of training.
- No external LLM; 128x2; frozen core unchanged; promotion remains `NONE`.
- New outputs use fresh folders under `NEXUS-115/runs`.
