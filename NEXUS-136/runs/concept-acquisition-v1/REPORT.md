# NEXUS-136 — FAIL

Production promotion — none.
Concept-grounded language acquisition: learned concept memory + lexical association + HRL grounding.
Arms: concept_first / direct x frozen native core / frozen native core + trainable NEXUS-136 HRL grounding adapter.
No external LLM; historical checkpoints, native core weights and all older artifacts are read-only.
Teacher calls — 0; promotion — `NONE`.

## Error

```text
Traceback (most recent call last):
  File "F:\Project Wall-E\components\TRIL-Nexus\NEXUS-136\run.py", line 194, in main
    prepare(prepared)
  File "F:\Project Wall-E\components\TRIL-Nexus\NEXUS-136\lessons136.py", line 41, in prepare
    splits = corpus136.build()
  File "F:\Project Wall-E\components\TRIL-Nexus\NEXUS-136\corpus136.py", line 251, in build
    study += _sentence_rows(STUDY_PAIRS, 136101, TEMPLATES, 2)
  File "F:\Project Wall-E\components\TRIL-Nexus\NEXUS-136\corpus136.py", line 235, in _sentence_rows
    row = _sentence_row(
  File "F:\Project Wall-E\components\TRIL-Nexus\NEXUS-136\corpus136.py", line 185, in _sentence_row
    attribute_concept = ATTRIBUTE_BY_WORD[attr_name]
KeyError: 'attr:red'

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

