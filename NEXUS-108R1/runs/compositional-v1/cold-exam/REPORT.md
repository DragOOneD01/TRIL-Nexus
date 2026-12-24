# NEXUS-108R1 — DIAGNOSTIC

Production promotion — none.
Architecture — factorized z=(intent, relation, structure, polarity) + copy/binding vs flat joint combination baseline; both 128x2.

## Factorized

| Metric | Value | Total |
|---|---:|---:|
| Parse exact | 120 | 160 |
| Novel-combo parse exact | 0 | 40 |
| Seen-combo parse exact | 120 | 120 |
| Intent | 160 | 160 |
| Relation | 135 | 160 |
| Structure | 150 | 160 |
| Polarity | 120 | 160 |
| Arguments bound | 157 | 160 |
| Semantic realization | 120 | 160 |
| Novel-combo realization | 0 | 40 |

## Flat baseline

| Metric | Value | Total |
|---|---:|---:|
| Parse exact | 111 | 160 |
| Novel-combo parse exact | 0 | 40 |
| Seen-combo parse exact | 111 | 120 |
| Intent | 160 | 160 |
| Relation | 147 | 160 |
| Structure | 160 | 160 |
| Polarity | 130 | 160 |
| Arguments bound | 151 | 160 |
| Semantic realization | 112 | 160 |
| Novel-combo realization | 0 | 40 |

Gates — {'parse_exact': False, 'novel_parse_exact': False, 'realize_semantic': False, 'arguments': True, 'factor_beats_flat': True, 'historical_unchanged': True}.
