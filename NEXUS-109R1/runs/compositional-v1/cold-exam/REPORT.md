# NEXUS-109R1 — DIAGNOSTIC

Production promotion — none.
Architecture — factorized z=(intent, relation, structure, polarity) + additive factor embeddings + copy/binding vs flat baseline; 128x2.

## Factorized

| Metric | Value | Total |
|---|---:|---:|
| Parse exact | 147 | 160 |
| Novel-combo parse exact | 0 | 10 |
| Seen-combo parse exact | 147 | 150 |
| Intent | 160 | 160 |
| Relation | 160 | 160 |
| Structure | 150 | 160 |
| Polarity | 159 | 160 |
| Arguments bound | 158 | 160 |
| Semantic realization | 146 | 160 |
| Novel-combo realization | 0 | 10 |

## Flat baseline

| Metric | Value | Total |
|---|---:|---:|
| Parse exact | 149 | 160 |
| Novel-combo parse exact | 0 | 10 |
| Seen-combo parse exact | 149 | 150 |
| Intent | 160 | 160 |
| Relation | 150 | 160 |
| Structure | 150 | 160 |
| Polarity | 160 | 160 |
| Arguments bound | 159 | 160 |
| Semantic realization | 149 | 160 |
| Novel-combo realization | 0 | 10 |

Gates — {'parse_exact': True, 'novel_parse_exact': False, 'realize_semantic': True, 'arguments': True, 'factor_beats_flat': False, 'historical_unchanged': True}.
