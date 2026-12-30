# NEXUS-148B — BASELINE_DIAGNOSTIC

Production promotion — none.
GSM8K zero-shot diagnostic baseline (official train subset; test split untouched; no training; no external LLM; no internet at evaluation; no benchmark-specific solver).

capability_result — `FAIL`
provenance_status — `VERIFIED`
promotion — `NONE`.

## Dataset and split

- Mode: `download`; SHA-256: `17f347dc51477c50d4efb83959dbb7c56297aba886e5544ee2aaed3024813465`
- Train rows: `7473`; diagnostic rows: `50`; selection: `50` hash-first from official train; test split accessed: `False`

## Routes

### nexus136r4

- Route status: `completed`; return code `0`
- Correct: `0` / `50`; solve rate `0.0`; Wilson 95% `[0.0, 0.07135003417431873]`
- Answered: `0`; abstained/parse failures/route errors: `{'abstained': 43, 'parse_failure': 7}`
- Latency: `{'total': 0.891, 'mean': 0.0178, 'max': 0.156}`; peak RAM: `196501505`; peak VRAM: `197331968`

### nexus090r4

- Route status: `completed`; return code `0`
- Correct: `0` / `50`; solve rate `0.0`; Wilson 95% `[0.0, 0.07135003417431873]`
- Answered: `0`; abstained/parse failures/route errors: `{'abstained': 50}`
- Latency: `{'total': 491.703, 'mean': 9.8341, 'max': 51.875}`; peak RAM: `194762833`; peak VRAM: `204804608`

## Interpretation

- These are development-stage zero-shot baseline numbers, not a promotion threshold or final capability verdict.
- TRIL currently has no integrated general GSM8K solver; the value of this run is the authentic starting point and the failure taxonomy (parse/abstention/unsupported), not a high percentage.
- Academy must train general competencies from independent material, not GSM8K test answers and not benchmark-specific rules; the diagnosis subset is excluded from future training.
- GSM8K official license: verify upstream LICENSE (reported MIT) and preserve attribution; no dataset is redistributed by this script beyond the owner-run cache.

## Gates

- train_rows_exact: `True`
- dataset_sha_recorded: `True`
- diagnostic_count_exact: `True`
- no_gold_in_runtime_questions: `True`
- test_split_not_accessed: `True`
- all_routes_attempted: `True`
- no_training_performed: `True`
- no_external_llm: `True`
