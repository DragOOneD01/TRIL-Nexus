# NEXUS-107R2 — DIAGNOSTIC

Production promotion — none.
Architecture — factorized semantic translator z=(intent, relation, structure) + copy/binding; 128x2 (no transformer growth).

| Metric | Value | Total |
|---|---:|---:|
| Parse exact | 132 | 132 |
| Intent | 132 | 132 |
| Relation | 132 | 132 |
| Structure | 132 | 132 |
| Arguments bound | 132 | 132 |
| Semantic realization | 132 | 132 |

Gates — {'parse_exact': True, 'realize_semantic': True, 'arguments': True, 'factor_heads': True, 'historical_unchanged': True}.
