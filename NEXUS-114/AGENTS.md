# NEXUS-114

Layered epistemic-status adapter and evaluation. Root TRIL-Nexus instructions apply.

- Evaluation-only: no training, no parameter updates; NEXUS-113R1 and earlier artifacts remain read-only.
- Translator hypotheses remain advisory; preserve the original utterance when unresolved.
- Evidence state is queried through the existing frozen TRIL native core (`try_native` / `explore`), not a mock and not a new isolated classifier.
- State separation: translator unresolved, translator interpreted but evidence insufficient, multiple competing hypotheses, and parser/semantics known but realizer failed/unfaithful.
- Parser reparse exact is necessary but not sufficient: frame-mismatch and reverse-score gap detect verifier exploits such as `which locker does not the 24 shells`.
- No binary abstain/commit head; no external LLM; promotion remains `NONE`.
- New outputs use fresh folders under `NEXUS-114/runs`.
