# NEXUS-130 — FAIL

Production promotion — none.
Pair-invariance causal repair experiment; frozen NEXUS-115 source; fresh NEXUS-130 checkpoints; no historical modification.
Teacher calls — 0; local training updates — 1280.

## Error

```text
Traceback (most recent call last):
  File "F:\Project Wall-E\components\TRIL-Nexus\NEXUS-130\run.py", line 200, in main
    prepare(prepared, excluded)
  File "F:\Project Wall-E\components\TRIL-Nexus\NEXUS-116R1\lessons116r1.py", line 13, in prepare
    splits = corpus116r1.build(prepared_dirs)
  File "F:\Project Wall-E\components\TRIL-Nexus\NEXUS-116R1\corpus116r1.py", line 49, in build
    development, used = _fresh_rows('development', PER_TEMPLATE, 116302, excluded)
  File "F:\Project Wall-E\components\TRIL-Nexus\NEXUS-116R1\corpus116r1.py", line 26, in _fresh_rows
    raise ValueError(f'Not enough {split} rows for template {template_index}')
ValueError: Not enough development rows for template 6

```

## Arms

| Arm | Description | Selected step | Dev parse | Dev novel parse | Dev faithful | Exam parse | Exam beam faithful | Failed gates |
|---|---|---:|---:|---:|---:|---:|---|---|

## Pair-invariance interpretation

- A vs B (random batch): isolates original buggy invariance vs no invariance under matched batch sampling.
- C vs D (paired batch): isolates correct partner pairing vs deliberately deranged partners under matched batch composition.
- C vs E (paired batch): isolates correct invariance vs no invariance under matched paired batch composition.
- B vs C changes both invariance and batch construction; it is not a pure causal contrast.
- No historical NEXUS-116R1 checkpoint is modified; no production promotion.

## Scope note

Fresh prepared development/exam split excludes NEXUS-115, NEXUS-116 and NEXUS-116R1 prepared surfaces. Historical checkpoints remain frozen and unchanged; only NEXUS-130 arms are trained. Promotion remains NONE.

