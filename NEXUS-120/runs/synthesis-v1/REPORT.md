# NEXUS-120 — DIAGNOSTIC

Production promotion — none.
Bounded typed synthesis + procedure library learning on the native formal VM; no neural weights.
Teacher calls — 0; neural training updates — 0.

## Arm: no_library

- Solved: 5/8; failed: ['triple_plus_one', 'four_x', 'double_plus_three'].
- Holdout: 20/32.
- Search nodes: 1145; seconds: 0.0871; library entries: 0.

| Task | Found | Size | Nodes | Library used | Holdout | AST |
|---|---:|---:|---:|---|---:|---|
| shift2 | True | 3 | 9 | False | 4/4 | `('call', 'S', [('call', 'S', [('var', 'a')])])` |
| shift3 | True | 4 | 29 | False | 4/4 | `('call', 'S', [('call', 'S', [('call', 'S', [('var', 'a')])])])` |
| double | True | 3 | 13 | False | 4/4 | `('call', 'add', [('var', 'a'), ('var', 'a')])` |
| triple | True | 5 | 137 | False | 4/4 | `('call', 'add', [('var', 'a'), ('call', 'add', [('var', 'a'), ('var', 'a')])])` |
| double_plus_one | True | 4 | 33 | False | 4/4 | `('call', 'S', [('call', 'add', [('var', 'a'), ('var', 'a')])])` |
| triple_plus_one | False | None | 308 | False | 0/4 | `—` |
| four_x | False | None | 308 | False | 0/4 | `—` |
| double_plus_three | False | None | 308 | False | 0/4 | `—` |

## Arm: library

- Solved: 8/8; failed: [].
- Holdout: 32/32.
- Search nodes: 162; seconds: 0.0387; library entries: 8.

| Task | Found | Size | Nodes | Library used | Holdout | AST |
|---|---:|---:|---:|---|---:|---|
| shift2 | True | 3 | 9 | False | 4/4 | `('call', 'S', [('call', 'S', [('var', 'a')])])` |
| shift3 | True | 2 | 10 | True | 4/4 | `('call', 'S', [('call', 'learned_shift2', [('var', 'a')])])` |
| double | True | 3 | 19 | False | 4/4 | `('call', 'add', [('var', 'a'), ('var', 'a')])` |
| triple | True | 3 | 26 | True | 4/4 | `('call', 'add', [('var', 'a'), ('call', 'learned_double', [('var', 'a')])])` |
| double_plus_one | True | 2 | 13 | True | 4/4 | `('call', 'S', [('call', 'learned_double', [('var', 'a')])])` |
| triple_plus_one | True | 2 | 18 | True | 4/4 | `('call', 'S', [('call', 'learned_triple', [('var', 'a')])])` |
| four_x | True | 3 | 39 | True | 4/4 | `('call', 'add', [('var', 'a'), ('call', 'learned_triple', [('var', 'a')])])` |
| double_plus_three | True | 3 | 28 | True | 4/4 | `('call', 'S', [('call', 'S', [('call', 'learned_double_plus_one', [('var', 'a')])])])` |

## Scope note

This is a bounded synthetic experiment over a small typed grammar and the native 015G formal VM. It does not claim general program synthesis, full DreamCoder-scale abstraction learning or production promotion. Promotion remains NONE.

