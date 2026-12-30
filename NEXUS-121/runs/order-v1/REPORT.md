# NEXUS-121 — DIAGNOSTIC

Production promotion — none.
Acquisition-order experiment: same 8 tasks, typed grammar, budget and empty initial library; native 015G VM only; no neural weights.
Teacher calls — 0; neural training updates — 0.

## Summary

| Arm | Order | Solved | Holdout | Nodes | Seconds | Reused tasks | Library | Persistence |
|---|---|---:|---:|---:|---:|---:|---:|---|
| simple_to_complex | shift2 → shift3 → double → triple → double_plus_one → triple_plus_one → four_x → double_plus_three | 8/8 | 32/32 | 162 | 0.0354 | 6 | 8 | True |
| complex_to_simple | double_plus_three → four_x → triple_plus_one → double_plus_one → triple → double → shift3 → shift2 | 5/8 | 20/32 | 1270 | 0.0859 | 0 | 5 | True |
| random_1 | triple_plus_one → shift2 → double → double_plus_three → double_plus_one → four_x → shift3 → triple | 7/8 | 28/32 | 518 | 0.0837 | 5 | 7 | True |
| random_2 | triple_plus_one → shift3 → triple → double_plus_three → double → shift2 → four_x → double_plus_one | 7/8 | 28/32 | 656 | 0.0593 | 3 | 7 | True |
| random_3 | triple → shift3 → shift2 → double → double_plus_one → double_plus_three → four_x → triple_plus_one | 8/8 | 32/32 | 312 | 0.2268 | 4 | 8 | True |

## Arm: simple_to_complex

- Order: `shift2 → shift3 → double → triple → double_plus_one → triple_plus_one → four_x → double_plus_three`.
- Failed: `[]`.
- Library persistence: `True`.

| Pos | Task | Found | Size | Nodes | Library used | Holdout | AST |
|---:|---|---:|---:|---:|---|---:|---|
| 1 | shift2 | True | 3 | 9 | False | 4/4 | `('call', 'S', [('call', 'S', [('var', 'a')])])` |
| 2 | shift3 | True | 2 | 10 | True | 4/4 | `('call', 'S', [('call', 'learned_shift2', [('var', 'a')])])` |
| 3 | double | True | 3 | 19 | False | 4/4 | `('call', 'add', [('var', 'a'), ('var', 'a')])` |
| 4 | triple | True | 3 | 26 | True | 4/4 | `('call', 'add', [('var', 'a'), ('call', 'learned_double', [('var', 'a')])])` |
| 5 | double_plus_one | True | 2 | 13 | True | 4/4 | `('call', 'S', [('call', 'learned_double', [('var', 'a')])])` |
| 6 | triple_plus_one | True | 2 | 18 | True | 4/4 | `('call', 'S', [('call', 'learned_triple', [('var', 'a')])])` |
| 7 | four_x | True | 3 | 39 | True | 4/4 | `('call', 'add', [('var', 'a'), ('call', 'learned_triple', [('var', 'a')])])` |
| 8 | double_plus_three | True | 3 | 28 | True | 4/4 | `('call', 'S', [('call', 'S', [('call', 'learned_double_plus_one', [('var', 'a')])])])` |

## Arm: complex_to_simple

- Order: `double_plus_three → four_x → triple_plus_one → double_plus_one → triple → double → shift3 → shift2`.
- Failed: `['double_plus_three', 'four_x', 'triple_plus_one']`.
- Library persistence: `True`.

| Pos | Task | Found | Size | Nodes | Library used | Holdout | AST |
|---:|---|---:|---:|---:|---|---:|---|
| 1 | double_plus_three | False | None | 308 | False | 0/4 | `—` |
| 2 | four_x | False | None | 308 | False | 0/4 | `—` |
| 3 | triple_plus_one | False | None | 308 | False | 0/4 | `—` |
| 4 | double_plus_one | True | 4 | 33 | False | 4/4 | `('call', 'S', [('call', 'add', [('var', 'a'), ('var', 'a')])])` |
| 5 | triple | True | 5 | 206 | False | 4/4 | `('call', 'add', [('var', 'a'), ('call', 'add', [('var', 'a'), ('var', 'a')])])` |
| 6 | double | True | 3 | 19 | False | 4/4 | `('call', 'add', [('var', 'a'), ('var', 'a')])` |
| 7 | shift3 | True | 4 | 71 | False | 4/4 | `('call', 'S', [('call', 'S', [('call', 'S', [('var', 'a')])])])` |
| 8 | shift2 | True | 3 | 17 | False | 4/4 | `('call', 'S', [('call', 'S', [('var', 'a')])])` |

## Arm: random_1

- Order: `triple_plus_one → shift2 → double → double_plus_three → double_plus_one → four_x → shift3 → triple`.
- Failed: `['triple_plus_one']`.
- Library persistence: `True`.

| Pos | Task | Found | Size | Nodes | Library used | Holdout | AST |
|---:|---|---:|---:|---:|---|---:|---|
| 1 | triple_plus_one | False | None | 308 | False | 0/4 | `—` |
| 2 | shift2 | True | 3 | 9 | False | 4/4 | `('call', 'S', [('call', 'S', [('var', 'a')])])` |
| 3 | double | True | 3 | 16 | False | 4/4 | `('call', 'add', [('var', 'a'), ('var', 'a')])` |
| 4 | double_plus_three | True | 4 | 59 | True | 4/4 | `('call', 'S', [('call', 'S', [('call', 'S', [('call', 'learned_double', [('var', 'a')])])])])` |
| 5 | double_plus_one | True | 2 | 12 | True | 4/4 | `('call', 'S', [('call', 'learned_double', [('var', 'a')])])` |
| 6 | four_x | True | 3 | 61 | True | 4/4 | `('call', 'add', [('call', 'learned_double', [('var', 'a')]), ('call', 'learned_double', [('var', 'a')])])` |
| 7 | shift3 | True | 2 | 18 | True | 4/4 | `('call', 'S', [('call', 'learned_shift2', [('var', 'a')])])` |
| 8 | triple | True | 3 | 35 | True | 4/4 | `('call', 'add', [('var', 'a'), ('call', 'learned_double', [('var', 'a')])])` |

## Arm: random_2

- Order: `triple_plus_one → shift3 → triple → double_plus_three → double → shift2 → four_x → double_plus_one`.
- Failed: `['triple_plus_one']`.
- Library persistence: `True`.

| Pos | Task | Found | Size | Nodes | Library used | Holdout | AST |
|---:|---|---:|---:|---:|---|---:|---|
| 1 | triple_plus_one | False | None | 308 | False | 0/4 | `—` |
| 2 | shift3 | True | 4 | 29 | False | 4/4 | `('call', 'S', [('call', 'S', [('call', 'S', [('var', 'a')])])])` |
| 3 | triple | True | 5 | 206 | False | 4/4 | `('call', 'add', [('var', 'a'), ('call', 'add', [('var', 'a'), ('var', 'a')])])` |
| 4 | double_plus_three | True | 3 | 23 | True | 4/4 | `('call', 'add', [('var', 'a'), ('call', 'learned_shift3', [('var', 'a')])])` |
| 5 | double | True | 3 | 22 | False | 4/4 | `('call', 'add', [('var', 'a'), ('var', 'a')])` |
| 6 | shift2 | True | 3 | 17 | False | 4/4 | `('call', 'S', [('call', 'S', [('var', 'a')])])` |
| 7 | four_x | True | 3 | 36 | True | 4/4 | `('call', 'add', [('var', 'a'), ('call', 'learned_triple', [('var', 'a')])])` |
| 8 | double_plus_one | True | 2 | 15 | True | 4/4 | `('call', 'S', [('call', 'learned_double', [('var', 'a')])])` |

## Arm: random_3

- Order: `triple → shift3 → shift2 → double → double_plus_one → double_plus_three → four_x → triple_plus_one`.
- Failed: `[]`.
- Library persistence: `True`.

| Pos | Task | Found | Size | Nodes | Library used | Holdout | AST |
|---:|---|---:|---:|---:|---|---:|---|
| 1 | triple | True | 5 | 137 | False | 4/4 | `('call', 'add', [('var', 'a'), ('call', 'add', [('var', 'a'), ('var', 'a')])])` |
| 2 | shift3 | True | 4 | 41 | False | 4/4 | `('call', 'S', [('call', 'S', [('call', 'S', [('var', 'a')])])])` |
| 3 | shift2 | True | 3 | 13 | False | 4/4 | `('call', 'S', [('call', 'S', [('var', 'a')])])` |
| 4 | double | True | 3 | 22 | False | 4/4 | `('call', 'add', [('var', 'a'), ('var', 'a')])` |
| 5 | double_plus_one | True | 2 | 13 | True | 4/4 | `('call', 'S', [('call', 'learned_double', [('var', 'a')])])` |
| 6 | double_plus_three | True | 3 | 24 | True | 4/4 | `('call', 'S', [('call', 'S', [('call', 'learned_double_plus_one', [('var', 'a')])])])` |
| 7 | four_x | True | 3 | 40 | True | 4/4 | `('call', 'add', [('var', 'a'), ('call', 'learned_triple', [('var', 'a')])])` |
| 8 | triple_plus_one | True | 2 | 22 | True | 4/4 | `('call', 'S', [('call', 'learned_triple', [('var', 'a')])])` |

## Scope note

This is a bounded synthetic order experiment on a small typed grammar and the native 015G formal VM. It does not claim general program synthesis, DreamCoder-scale abstraction learning or neural geometric structures. Promotion remains NONE.

