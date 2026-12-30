# NEXUS-136R3 — FAIL

Production promotion — none.
Concept-grounded language acquisition: learned concept memory + lexical association + HRL grounding.
NEXUS-136R3 fixes pointer pooling/query tensor shapes; corpus R1 fix, model architecture, arms, budget and protocol are unchanged.
Arms: concept_first / direct x frozen native core / frozen native core + trainable NEXUS-136 HRL grounding adapter.
No external LLM; historical checkpoints, native core weights and all older artifacts are read-only.
Teacher calls — 0; promotion — `NONE`.

## Error

```text
Traceback (most recent call last):
  File "F:\Project Wall-E\components\TRIL-Nexus\NEXUS-136R3\run.py", line 195, in main
    result.update(fit(core, args.out, prepared, args, emit))
  File "F:\Project Wall-E\components\TRIL-Nexus\NEXUS-136\train136.py", line 292, in fit
    out = model.forward_batch(sentence_rows)
  File "F:\Project Wall-E\components\TRIL-Nexus\NEXUS-136R3\model136.py", line 179, in forward_batch
    losses['action'] = F.cross_entropy(action_logits, target['action'])
  File "F:\Project Wall-E\components\TRIL-Nexus\.venv-neural\lib\site-packages\torch\nn\functional.py", line 3494, in cross_entropy
    return torch._C._nn.cross_entropy_loss(
RuntimeError: Expected target size [8, 4], got [8]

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

