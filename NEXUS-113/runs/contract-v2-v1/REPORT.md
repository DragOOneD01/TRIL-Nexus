# NEXUS-113 — DIAGNOSTIC

Production promotion — none.
Architecture — Semantic Contract v2; generic queried-entity constraints (@type, @color) with copied values; staged parse->reverse 128x2; frozen Stage-A parser verifies beam candidates.

## Active model parse (after reverse stage)

| Metric | Value | Total |
|---|---:|---:|
| Parse exact | 144 | 160 |
| Novel-combo parse exact | 0 | 16 |
| Seen-combo parse exact | 144 | 144 |
| Intent | 160 | 160 |
| Relation | 144 | 160 |
| Structure | 160 | 160 |
| Polarity | 160 | 160 |
| Constraints exact | 160 | 160 |
| Arguments bound | 160 | 160 |

## Frozen Stage-A parser

| Metric | Value | Total |
|---|---:|---:|
| Parse exact | 136 | 160 |
| Novel-combo parse exact | 0 | 16 |
| Seen-combo parse exact | 136 | 144 |
| Intent | 160 | 160 |
| Relation | 144 | 160 |
| Structure | 160 | 160 |
| Polarity | 160 | 160 |
| Constraints exact | 144 | 160 |
| Arguments bound | 160 | 160 |

## Realization (reparsed by frozen Stage-A parser)

| Variant | Seen | Seen total | Novel | Novel total | Overall rate |
|---|---:|---:|---:|---:|---:|
| greedy | 136 | 144 | 0 | 16 | 0.8500 |
| beam_top_reverse | 136 | 144 | 0 | 16 | 0.8500 |
| beam_verified | 136 | 144 | 1 | 16 | 0.8562 |
| beam_oracle | 136 | 144 | 1 | 16 | 0.8562 |

`beam_oracle` only diagnoses whether a correct candidate exists in the beam; it is not a deployable decoder.

## Contract v2 probes

| Pair | Contrast | Schema distinct | Left parse | Right parse | Left verified | Right verified | Left fidelity | Right fidelity |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| type_contrast_negative | type | True | False | False | False | True | True | True |
| type_contrast_positive | type | True | True | True | True | True | True | True |
| color_contrast | color | False | False | False | False | False | True | True |
| type_color_contrast | type | True | False | False | False | False | True | True |
| person_type_contrast | type | True | True | True | True | True | True | True |

Schema distinct correct: 4/5; fidelity tokens preserved: 10/10; teacher/active left exact: 2/5 vs 4/5; right: 2/5 vs 4/5.

Gates — {'parse_exact': True, 'novel_parse_exact': False, 'constraints_exact': True, 'realize_greedy': True, 'realize_beam_verified': True, 'novel_realize_beam_verified': False, 'arguments': True, 'contract_distinct': False, 'contract_fidelity': True, 'historical_unchanged': True}.
