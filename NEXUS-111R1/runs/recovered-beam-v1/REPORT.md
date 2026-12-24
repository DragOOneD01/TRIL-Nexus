# NEXUS-111R1 — DIAGNOSTIC

Production promotion — none.
Architecture — staged parse->reverse; 128x2; frozen Stage-A parser verifies Stage-B beam candidates.
Recovered read-only from — `F:\Project Wall-E\components\TRIL-Nexus\NEXUS-111\runs\staged-beam-v1`.

## Active model parse (after reverse stage)

| Metric | Value | Total |
|---|---:|---:|
| Parse exact | 160 | 160 |
| Novel-combo parse exact | 10 | 10 |
| Seen-combo parse exact | 150 | 150 |
| Intent | 160 | 160 |
| Relation | 160 | 160 |
| Structure | 160 | 160 |
| Polarity | 160 | 160 |
| Arguments bound | 160 | 160 |

## Frozen Stage-A parser

| Metric | Value | Total |
|---|---:|---:|
| Parse exact | 160 | 160 |
| Novel-combo parse exact | 10 | 10 |
| Seen-combo parse exact | 150 | 150 |
| Intent | 160 | 160 |
| Relation | 160 | 160 |
| Structure | 160 | 160 |
| Polarity | 160 | 160 |
| Arguments bound | 160 | 160 |

## Realization (reparsed by frozen Stage-A parser)

| Variant | Seen | Seen total | Novel | Novel total | Overall rate |
|---|---:|---:|---:|---:|---:|
| greedy | 150 | 150 | 0 | 10 | 0.9375 |
| beam_top_reverse | 150 | 150 | 0 | 10 | 0.9375 |
| beam_verified | 150 | 150 | 10 | 10 | 1.0000 |
| beam_oracle | 150 | 150 | 10 | 10 | 1.0000 |

`beam_oracle` only diagnoses whether a correct candidate exists in the beam; it is not a deployable decoder.

Gates — {'parse_exact': True, 'novel_parse_exact': True, 'realize_greedy': True, 'realize_beam_verified': True, 'novel_realize_beam_verified': True, 'arguments': True, 'historical_unchanged': True}.
