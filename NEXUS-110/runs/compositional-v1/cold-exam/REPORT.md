# NEXUS-110 — DIAGNOSTIC

Production promotion — none.
Architecture — entity-masked parse + factor-specific attention + factor heads + additive factor embedding context; matched polarity pairs + contrastive/invariance auxiliary losses vs flat baseline; 128x2.

## Factorized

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
| Semantic realization | 150 | 160 |
| Novel-combo realization | 0 | 10 |

## Flat baseline

| Metric | Value | Total |
|---|---:|---:|
| Parse exact | 150 | 160 |
| Novel-combo parse exact | 0 | 10 |
| Seen-combo parse exact | 150 | 150 |
| Intent | 160 | 160 |
| Relation | 150 | 160 |
| Structure | 150 | 160 |
| Polarity | 160 | 160 |
| Arguments bound | 160 | 160 |
| Semantic realization | 73 | 160 |
| Novel-combo realization | 0 | 10 |

Gates — {'parse_exact': True, 'novel_parse_exact': True, 'realize_semantic': True, 'novel_realize_semantic': False, 'arguments': True, 'factor_beats_flat': True, 'historical_unchanged': True}.
