# NEXUS-136R1 — FAIL

Production promotion — none.
Concept-grounded language acquisition: learned concept memory + lexical association + HRL grounding.
NEXUS-136R1 fixes the corpus study-pair surface lookup; model, curriculum, budget and evaluation are unchanged from NEXUS-136.
Arms: concept_first / direct x frozen native core / frozen native core + trainable NEXUS-136 HRL grounding adapter.
No external LLM; historical checkpoints, native core weights and all older artifacts are read-only.
Teacher calls — 0; promotion — `NONE`.

## Error

```text
Traceback (most recent call last):
  File "F:\Project Wall-E\components\TRIL-Nexus\NEXUS-136R1\run.py", line 197, in main
    result.update(fit(core, args.out, prepared, args, emit))
  File "F:\Project Wall-E\components\TRIL-Nexus\NEXUS-136\train136.py", line 292, in fit
    out = model.forward_batch(sentence_rows)
  File "F:\Project Wall-E\components\TRIL-Nexus\NEXUS-136\model136.py", line 158, in forward_batch
    quantity_logits = torch.cat(
RuntimeError: Tensors must have same number of dimensions: got 3 and 2

```

## Integrity and native HRL gates

- Historical core unchanged: `None`.
- NEXUS-090R1 native access regressions: `0`/`0`.
- Native retention match: `None`.
- Retention counts: `None`.

## Scope and limits

- New concept-grounded candidate architecture; synthetic formal-inventory curriculum.
- Concept labels/surfaces are curriculum data; no hardcoded answer table at runtime.
- `frozen` keeps the native core read-only; `trainable` trains a new NEXUS-136 HRL grounding adapter, not historical core weights.
- Cold exam uses held-out attribute-item compositions of seen concepts; gold objectives/answers are evaluator-only.
- Successful native execution is not semantic certification; human semantic audit remains pending.
- `promotion` remains `NONE`; owner decision required before any promotion.

