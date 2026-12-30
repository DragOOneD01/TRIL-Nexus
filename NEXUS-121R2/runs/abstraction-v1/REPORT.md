# NEXUS-121R2 — DIAGNOSTIC

Production promotion — none.
Acquisition order with real shared-subexpression abstraction library; canonical AST hashes across reload; native 015G VM only; no neural weights.
Teacher calls — 0; neural training updates — 0.

## Summary

| Arm | Order | Solved | Holdout | Nodes | Seconds | Reused tasks | Abstractions | Persistence |
|---|---|---:|---:|---:|---:|---:|---:|---|
| simple_to_complex | shift2 → shift3 → double → triple → double_plus_one → triple_plus_one → four_x → double_plus_three | 8/8 | 32/32 | 541 | 0.0662 | 4 | 3 | True |
| complex_to_simple | double_plus_three → four_x → triple_plus_one → double_plus_one → triple → double → shift3 → shift2 | 5/8 | 20/32 | 1151 | 0.0838 | 1 | 3 | True |
| random_1 | triple_plus_one → shift2 → double → double_plus_three → double_plus_one → four_x → shift3 → triple | 6/8 | 24/32 | 778 | 0.2383 | 2 | 3 | True |
| random_2 | triple_plus_one → shift3 → triple → double_plus_three → double → shift2 → four_x → double_plus_one | 6/8 | 24/32 | 872 | 0.0816 | 2 | 3 | True |
| random_3 | triple → shift3 → shift2 → double → double_plus_one → double_plus_three → four_x → triple_plus_one | 8/8 | 32/32 | 389 | 0.0491 | 4 | 3 | True |

## Arm: simple_to_complex

- Order: `shift2 → shift3 → double → triple → double_plus_one → triple_plus_one → four_x → double_plus_three`.
- Failed: `[]`.
- Abstractions: `[('abs_01', ['shift2', 'shift3']), ('abs_02', ['shift2', 'shift3']), ('abs_03', ['double', 'triple'])]`.
- Library persistence: `True`.

| Abstraction | Support tasks | Body AST |
|---|---|---|
| abs_01 | shift2, shift3 | `('call', 'S', [('var', 'a')])` |
| abs_02 | shift2, shift3 | `('call', 'S', [('call', 'S', [('var', 'a')])])` |
| abs_03 | double, triple | `('call', 'add', [('var', 'a'), ('var', 'a')])` |

| Pos | Task | Found | Size | Nodes | Lib used | Holdout | Abstractions added | Solved AST |
|---:|---|---:|---:|---:|---|---:|---|---|
| 1 | shift2 | True | 3 | 9 | False | 4/4 | — | `('call', 'S', [('call', 'S', [('var', 'a')])])` |
| 2 | shift3 | True | 4 | 29 | False | 4/4 | abs_01,abs_02 | `('call', 'S', [('call', 'S', [('call', 'S', [('var', 'a')])])])` |
| 3 | double | True | 3 | 19 | False | 4/4 | — | `('call', 'add', [('var', 'a'), ('var', 'a')])` |
| 4 | triple | True | 5 | 289 | False | 4/4 | abs_03 | `('call', 'add', [('var', 'a'), ('call', 'add', [('var', 'a'), ('var', 'a')])])` |
| 5 | double_plus_one | True | 2 | 14 | True | 4/4 | — | `('call', 'S', [('call', 'abs_03', [('var', 'a')])])` |
| 6 | triple_plus_one | True | 3 | 56 | True | 4/4 | — | `('call', 'add', [('call', 'abs_01', [('var', 'a')]), ('call', 'abs_03', [('var', 'a')])])` |
| 7 | four_x | True | 3 | 70 | True | 4/4 | — | `('call', 'add', [('call', 'abs_03', [('var', 'a')]), ('call', 'abs_03', [('var', 'a')])])` |
| 8 | double_plus_three | True | 3 | 55 | True | 4/4 | — | `('call', 'add', [('call', 'abs_01', [('var', 'a')]), ('call', 'abs_02', [('var', 'a')])])` |

## Arm: complex_to_simple

- Order: `double_plus_three → four_x → triple_plus_one → double_plus_one → triple → double → shift3 → shift2`.
- Failed: `['double_plus_three', 'four_x', 'triple_plus_one']`.
- Abstractions: `[('abs_01', ['double_plus_one', 'triple']), ('abs_02', ['shift2', 'shift3']), ('abs_03', ['shift2', 'shift3'])]`.
- Library persistence: `True`.

| Abstraction | Support tasks | Body AST |
|---|---|---|
| abs_01 | double_plus_one, triple | `('call', 'add', [('var', 'a'), ('var', 'a')])` |
| abs_02 | shift2, shift3 | `('call', 'S', [('var', 'a')])` |
| abs_03 | shift2, shift3 | `('call', 'S', [('call', 'S', [('var', 'a')])])` |

| Pos | Task | Found | Size | Nodes | Lib used | Holdout | Abstractions added | Solved AST |
|---:|---|---:|---:|---:|---|---:|---|---|
| 1 | double_plus_three | False | None | 308 | False | 0/4 | — | `—` |
| 2 | four_x | False | None | 308 | False | 0/4 | — | `—` |
| 3 | triple_plus_one | False | None | 308 | False | 0/4 | — | `—` |
| 4 | double_plus_one | True | 4 | 33 | False | 4/4 | — | `('call', 'S', [('call', 'add', [('var', 'a'), ('var', 'a')])])` |
| 5 | triple | True | 5 | 137 | False | 4/4 | abs_01 | `('call', 'add', [('var', 'a'), ('call', 'add', [('var', 'a'), ('var', 'a')])])` |
| 6 | double | True | 1 | 5 | True | 4/4 | — | `('call', 'abs_01', [('var', 'a')])` |
| 7 | shift3 | True | 4 | 41 | False | 4/4 | — | `('call', 'S', [('call', 'S', [('call', 'S', [('var', 'a')])])])` |
| 8 | shift2 | True | 3 | 11 | False | 4/4 | abs_02,abs_03 | `('call', 'S', [('call', 'S', [('var', 'a')])])` |

## Arm: random_1

- Order: `triple_plus_one → shift2 → double → double_plus_three → double_plus_one → four_x → shift3 → triple`.
- Failed: `['triple_plus_one', 'double_plus_three']`.
- Abstractions: `[('abs_01', ['double', 'double_plus_one']), ('abs_02', ['shift2', 'shift3']), ('abs_03', ['shift2', 'shift3'])]`.
- Library persistence: `True`.

| Abstraction | Support tasks | Body AST |
|---|---|---|
| abs_01 | double, double_plus_one | `('call', 'add', [('var', 'a'), ('var', 'a')])` |
| abs_02 | shift2, shift3 | `('call', 'S', [('var', 'a')])` |
| abs_03 | shift2, shift3 | `('call', 'S', [('call', 'S', [('var', 'a')])])` |

| Pos | Task | Found | Size | Nodes | Lib used | Holdout | Abstractions added | Solved AST |
|---:|---|---:|---:|---:|---|---:|---|---|
| 1 | triple_plus_one | False | None | 308 | False | 0/4 | — | `—` |
| 2 | shift2 | True | 3 | 9 | False | 4/4 | — | `('call', 'S', [('call', 'S', [('var', 'a')])])` |
| 3 | double | True | 3 | 13 | False | 4/4 | — | `('call', 'add', [('var', 'a'), ('var', 'a')])` |
| 4 | double_plus_three | False | None | 308 | False | 0/4 | — | `—` |
| 5 | double_plus_one | True | 4 | 33 | False | 4/4 | abs_01 | `('call', 'S', [('call', 'add', [('var', 'a'), ('var', 'a')])])` |
| 6 | four_x | True | 3 | 40 | True | 4/4 | — | `('call', 'add', [('call', 'abs_01', [('var', 'a')]), ('call', 'abs_01', [('var', 'a')])])` |
| 7 | shift3 | True | 4 | 41 | False | 4/4 | abs_02,abs_03 | `('call', 'S', [('call', 'S', [('call', 'S', [('var', 'a')])])])` |
| 8 | triple | True | 3 | 26 | True | 4/4 | — | `('call', 'add', [('var', 'a'), ('call', 'abs_01', [('var', 'a')])])` |

## Arm: random_2

- Order: `triple_plus_one → shift3 → triple → double_plus_three → double → shift2 → four_x → double_plus_one`.
- Failed: `['triple_plus_one', 'double_plus_three']`.
- Abstractions: `[('abs_01', ['double', 'triple']), ('abs_02', ['shift2', 'shift3']), ('abs_03', ['shift2', 'shift3'])]`.
- Library persistence: `True`.

| Abstraction | Support tasks | Body AST |
|---|---|---|
| abs_01 | double, triple | `('call', 'add', [('var', 'a'), ('var', 'a')])` |
| abs_02 | shift2, shift3 | `('call', 'S', [('var', 'a')])` |
| abs_03 | shift2, shift3 | `('call', 'S', [('call', 'S', [('var', 'a')])])` |

| Pos | Task | Found | Size | Nodes | Lib used | Holdout | Abstractions added | Solved AST |
|---:|---|---:|---:|---:|---|---:|---|---|
| 1 | triple_plus_one | False | None | 308 | False | 0/4 | — | `—` |
| 2 | shift3 | True | 4 | 29 | False | 4/4 | — | `('call', 'S', [('call', 'S', [('call', 'S', [('var', 'a')])])])` |
| 3 | triple | True | 5 | 137 | False | 4/4 | — | `('call', 'add', [('var', 'a'), ('call', 'add', [('var', 'a'), ('var', 'a')])])` |
| 4 | double_plus_three | False | None | 308 | False | 0/4 | — | `—` |
| 5 | double | True | 3 | 13 | False | 4/4 | abs_01 | `('call', 'add', [('var', 'a'), ('var', 'a')])` |
| 6 | shift2 | True | 3 | 11 | False | 4/4 | abs_02,abs_03 | `('call', 'S', [('call', 'S', [('var', 'a')])])` |
| 7 | four_x | True | 3 | 54 | True | 4/4 | — | `('call', 'add', [('call', 'abs_01', [('var', 'a')]), ('call', 'abs_01', [('var', 'a')])])` |
| 8 | double_plus_one | True | 2 | 12 | True | 4/4 | — | `('call', 'S', [('call', 'abs_01', [('var', 'a')])])` |

## Arm: random_3

- Order: `triple → shift3 → shift2 → double → double_plus_one → double_plus_three → four_x → triple_plus_one`.
- Failed: `[]`.
- Abstractions: `[('abs_01', ['shift2', 'shift3']), ('abs_02', ['shift2', 'shift3']), ('abs_03', ['double', 'triple'])]`.
- Library persistence: `True`.

| Abstraction | Support tasks | Body AST |
|---|---|---|
| abs_01 | shift2, shift3 | `('call', 'S', [('var', 'a')])` |
| abs_02 | shift2, shift3 | `('call', 'S', [('call', 'S', [('var', 'a')])])` |
| abs_03 | double, triple | `('call', 'add', [('var', 'a'), ('var', 'a')])` |

| Pos | Task | Found | Size | Nodes | Lib used | Holdout | Abstractions added | Solved AST |
|---:|---|---:|---:|---:|---|---:|---|---|
| 1 | triple | True | 5 | 137 | False | 4/4 | — | `('call', 'add', [('var', 'a'), ('call', 'add', [('var', 'a'), ('var', 'a')])])` |
| 2 | shift3 | True | 4 | 29 | False | 4/4 | — | `('call', 'S', [('call', 'S', [('call', 'S', [('var', 'a')])])])` |
| 3 | shift2 | True | 3 | 9 | False | 4/4 | abs_01,abs_02 | `('call', 'S', [('call', 'S', [('var', 'a')])])` |
| 4 | double | True | 3 | 19 | False | 4/4 | abs_03 | `('call', 'add', [('var', 'a'), ('var', 'a')])` |
| 5 | double_plus_one | True | 2 | 14 | True | 4/4 | — | `('call', 'S', [('call', 'abs_03', [('var', 'a')])])` |
| 6 | double_plus_three | True | 3 | 55 | True | 4/4 | — | `('call', 'add', [('call', 'abs_01', [('var', 'a')]), ('call', 'abs_02', [('var', 'a')])])` |
| 7 | four_x | True | 3 | 70 | True | 4/4 | — | `('call', 'add', [('call', 'abs_03', [('var', 'a')]), ('call', 'abs_03', [('var', 'a')])])` |
| 8 | triple_plus_one | True | 3 | 56 | True | 4/4 | — | `('call', 'add', [('call', 'abs_01', [('var', 'a')]), ('call', 'abs_03', [('var', 'a')])])` |

## Scope note

Abstractions are shared base subexpressions (size >= 2, containing `a`) extracted only after appearing in at least two distinct solved tasks; they are composed as reusable unary procedures, not stored as a lookup table of task answers. Some shared subexpressions can coincide with a task root, and this is exact structural sharing rather than full anti-unification or DreamCoder-scale library learning. NEXUS-121R2 fixes only the persisted-definition hash encoding; the failed NEXUS-121R1 run is preserved. This is a bounded synthetic acquisition-order experiment over a small typed grammar and the native 015G formal VM. It does not claim general program synthesis or neural geometric structures. Promotion remains NONE.

