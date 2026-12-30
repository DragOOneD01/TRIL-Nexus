# NEXUS-149BR1 — FOUNDATION_DIAGNOSTIC

Production promotion — none.
Academy Phase B foundation: independent general math curriculum + extended exact arithmetic extension + zero-shot probe of frozen NEXUS-136R4. No training, no GSM8K data accessed, no benchmark fitting.

capability_result — `FAIL`
provenance_status — `VERIFIED`
promotion — `NONE`.

## Foundation gates

- extended_math_selfcheck: `True`
- curriculum_hashes_unique: `True`
- curriculum_counts_match: `True`
- curriculum_independent_of_gsm8k: `True`
- checkpoint_integrity: `True`
- historical_core_unchanged: `True`
- no_training_performed: `True`
- no_benchmark_data_accessed: `True`

## Extended arithmetic selfcheck

`{'add': True, 'mul': True, 'div_fraction': True, 'fraction_of': True, 'multi_step': True, 'div_zero_fail_closed': True}`

## Independent curriculum

- Counts: `{'train': 140, 'dev': 42, 'exam': 70}`; unique hashes: `True`; independent of GSM8K

## Zero-shot probe on curriculum exam (frozen NEXUS-136R4)

- Correct: `0` / `70`; solve rate `0.0`
- Status counts: `{'abstained': 70}`

## Scope and limits

- This version does NOT train new competencies; it establishes independent general curriculum and extended exact arithmetic operations, and measures the frozen latest model zero-shot on the curriculum.
- GSM8K benchmark/test/diagnostic not accessed; no benchmark-specific rules; historical artifacts read-only.
- NEXUS-149C is the planned training phase on this independent curriculum; final GSM8K test remains sealed until freeze.
- `promotion = NONE`; human semantic audit pending.
