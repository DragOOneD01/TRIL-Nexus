# NEXUS-122 — DIAGNOSTIC

Production promotion — none.
Whole-root procedure library acquisition-order experiment on the native 015G formal VM; 16 tasks, 7 fixed orders; no neural weights.
Teacher calls — 0; neural training updates — 0.

## Summary

| Arm | Order | Solved | Holdout | Nodes | Seconds | Reused tasks | Library | Persistence |
|---|---|---:|---:|---:|---:|---:|---:|---|
| simple_to_complex | shift2 → shift3 → shift4 → double → triple → double_plus_one → triple_plus_one → four_x → double_plus_three → double_plus_five → five_x → quadruple_plus_one → quadruple_plus_two → six_x → eight_x → five_x_plus_one | 16/16 | 64/64 | 556 | 0.1812 | 14 | 16 | True |
| complex_to_simple | five_x_plus_one → eight_x → six_x → quadruple_plus_two → quadruple_plus_one → five_x → double_plus_five → double_plus_three → four_x → triple_plus_one → double_plus_one → triple → double → shift4 → shift3 → shift2 | 6/16 | 24/64 | 3671 | 0.4606 | 0 | 6 | True |
| random_1 | double_plus_three → five_x_plus_one → quadruple_plus_two → triple → six_x → double_plus_one → eight_x → shift2 → quadruple_plus_one → four_x → five_x → shift3 → shift4 → triple_plus_one → double → double_plus_five | 13/16 | 52/64 | 2116 | 0.5112 | 9 | 13 | True |
| random_2 | quadruple_plus_one → five_x → five_x_plus_one → shift3 → double_plus_one → double → six_x → triple_plus_one → eight_x → shift2 → shift4 → double_plus_three → four_x → double_plus_five → quadruple_plus_two → triple | 13/16 | 52/64 | 2056 | 0.3754 | 9 | 13 | True |
| random_3 | shift3 → five_x → four_x → quadruple_plus_one → double_plus_one → shift2 → double → double_plus_five → shift4 → eight_x → six_x → double_plus_three → triple → five_x_plus_one → triple_plus_one → quadruple_plus_two | 12/16 | 48/64 | 6448 | 0.8546 | 8 | 12 | True |
| random_4 | triple_plus_one → quadruple_plus_one → triple → quadruple_plus_two → shift2 → double_plus_three → double_plus_one → five_x → double_plus_five → six_x → five_x_plus_one → double → eight_x → shift4 → shift3 → four_x | 14/16 | 56/64 | 2084 | 0.4421 | 10 | 14 | True |
| random_5 | triple_plus_one → shift3 → double_plus_five → five_x → four_x → six_x → shift4 → eight_x → quadruple_plus_two → triple → double_plus_three → double → shift2 → double_plus_one → quadruple_plus_one → five_x_plus_one | 10/16 | 40/64 | 5987 | 0.9591 | 6 | 10 | True |

## Arm: simple_to_complex

- Order: `shift2 → shift3 → shift4 → double → triple → double_plus_one → triple_plus_one → four_x → double_plus_three → double_plus_five → five_x → quadruple_plus_one → quadruple_plus_two → six_x → eight_x → five_x_plus_one`.
- Failed: `[]`.
- Library persistence: `True`.

| Pos | Task | Found | Size | Nodes | Lib used | Holdout | Library entry | Solved AST |
|---:|---|---:|---:|---:|---|---:|---|---|
| 1 | shift2 | True | 3 | 9 | False | 4/4 | learned_shift2 | `('call', 'S', [('call', 'S', [('var', 'a')])])` |
| 2 | shift3 | True | 2 | 10 | True | 4/4 | learned_shift3 | `('call', 'S', [('call', 'learned_shift2', [('var', 'a')])])` |
| 3 | shift4 | True | 2 | 12 | True | 4/4 | learned_shift4 | `('call', 'S', [('call', 'learned_shift3', [('var', 'a')])])` |
| 4 | double | True | 3 | 22 | False | 4/4 | learned_double | `('call', 'add', [('var', 'a'), ('var', 'a')])` |
| 5 | triple | True | 3 | 29 | True | 4/4 | learned_triple | `('call', 'add', [('var', 'a'), ('call', 'learned_double', [('var', 'a')])])` |
| 6 | double_plus_one | True | 2 | 14 | True | 4/4 | learned_double_plus_one | `('call', 'S', [('call', 'learned_double', [('var', 'a')])])` |
| 7 | triple_plus_one | True | 2 | 20 | True | 4/4 | learned_triple_plus_one | `('call', 'S', [('call', 'learned_triple', [('var', 'a')])])` |
| 8 | four_x | True | 3 | 43 | True | 4/4 | learned_four_x | `('call', 'add', [('var', 'a'), ('call', 'learned_triple', [('var', 'a')])])` |
| 9 | double_plus_three | True | 3 | 30 | True | 4/4 | learned_double_plus_three | `('call', 'S', [('call', 'S', [('call', 'learned_double_plus_one', [('var', 'a')])])])` |
| 10 | double_plus_five | True | 3 | 33 | True | 4/4 | learned_double_plus_five | `('call', 'S', [('call', 'S', [('call', 'learned_double_plus_three', [('var', 'a')])])])` |
| 11 | five_x | True | 3 | 51 | True | 4/4 | learned_five_x | `('call', 'add', [('var', 'a'), ('call', 'learned_four_x', [('var', 'a')])])` |
| 12 | quadruple_plus_one | True | 2 | 25 | True | 4/4 | learned_quadruple_plus_one | `('call', 'S', [('call', 'learned_four_x', [('var', 'a')])])` |
| 13 | quadruple_plus_two | True | 2 | 27 | True | 4/4 | learned_quadruple_plus_two | `('call', 'S', [('call', 'learned_quadruple_plus_one', [('var', 'a')])])` |
| 14 | six_x | True | 3 | 60 | True | 4/4 | learned_six_x | `('call', 'add', [('var', 'a'), ('call', 'learned_five_x', [('var', 'a')])])` |
| 15 | eight_x | True | 3 | 142 | True | 4/4 | learned_eight_x | `('call', 'add', [('call', 'learned_double', [('var', 'a')]), ('call', 'learned_six_x', [('var', 'a')])])` |
| 16 | five_x_plus_one | True | 2 | 29 | True | 4/4 | learned_five_x_plus_one | `('call', 'S', [('call', 'learned_five_x', [('var', 'a')])])` |

### Learned whole-root procedures

| Name | Task | Used previous library | AST |
|---|---|---:|---|
| learned_shift2 | shift2 | False | `('call', 'S', [('call', 'S', [('var', 'a')])])` |
| learned_shift3 | shift3 | True | `('call', 'S', [('call', 'learned_shift2', [('var', 'a')])])` |
| learned_shift4 | shift4 | True | `('call', 'S', [('call', 'learned_shift3', [('var', 'a')])])` |
| learned_double | double | False | `('call', 'add', [('var', 'a'), ('var', 'a')])` |
| learned_triple | triple | True | `('call', 'add', [('var', 'a'), ('call', 'learned_double', [('var', 'a')])])` |
| learned_double_plus_one | double_plus_one | True | `('call', 'S', [('call', 'learned_double', [('var', 'a')])])` |
| learned_triple_plus_one | triple_plus_one | True | `('call', 'S', [('call', 'learned_triple', [('var', 'a')])])` |
| learned_four_x | four_x | True | `('call', 'add', [('var', 'a'), ('call', 'learned_triple', [('var', 'a')])])` |
| learned_double_plus_three | double_plus_three | True | `('call', 'S', [('call', 'S', [('call', 'learned_double_plus_one', [('var', 'a')])])])` |
| learned_double_plus_five | double_plus_five | True | `('call', 'S', [('call', 'S', [('call', 'learned_double_plus_three', [('var', 'a')])])])` |
| learned_five_x | five_x | True | `('call', 'add', [('var', 'a'), ('call', 'learned_four_x', [('var', 'a')])])` |
| learned_quadruple_plus_one | quadruple_plus_one | True | `('call', 'S', [('call', 'learned_four_x', [('var', 'a')])])` |
| learned_quadruple_plus_two | quadruple_plus_two | True | `('call', 'S', [('call', 'learned_quadruple_plus_one', [('var', 'a')])])` |
| learned_six_x | six_x | True | `('call', 'add', [('var', 'a'), ('call', 'learned_five_x', [('var', 'a')])])` |
| learned_eight_x | eight_x | True | `('call', 'add', [('call', 'learned_double', [('var', 'a')]), ('call', 'learned_six_x', [('var', 'a')])])` |
| learned_five_x_plus_one | five_x_plus_one | True | `('call', 'S', [('call', 'learned_five_x', [('var', 'a')])])` |

## Arm: complex_to_simple

- Order: `five_x_plus_one → eight_x → six_x → quadruple_plus_two → quadruple_plus_one → five_x → double_plus_five → double_plus_three → four_x → triple_plus_one → double_plus_one → triple → double → shift4 → shift3 → shift2`.
- Failed: `['five_x_plus_one', 'eight_x', 'six_x', 'quadruple_plus_two', 'quadruple_plus_one', 'five_x', 'double_plus_five', 'double_plus_three', 'four_x', 'triple_plus_one']`.
- Library persistence: `True`.

| Pos | Task | Found | Size | Nodes | Lib used | Holdout | Library entry | Solved AST |
|---:|---|---:|---:|---:|---|---:|---|---|
| 1 | five_x_plus_one | False | None | 308 | False | 0/4 | — | `—` |
| 2 | eight_x | False | None | 308 | False | 0/4 | — | `—` |
| 3 | six_x | False | None | 308 | False | 0/4 | — | `—` |
| 4 | quadruple_plus_two | False | None | 308 | False | 0/4 | — | `—` |
| 5 | quadruple_plus_one | False | None | 308 | False | 0/4 | — | `—` |
| 6 | five_x | False | None | 308 | False | 0/4 | — | `—` |
| 7 | double_plus_five | False | None | 308 | False | 0/4 | — | `—` |
| 8 | double_plus_three | False | None | 308 | False | 0/4 | — | `—` |
| 9 | four_x | False | None | 308 | False | 0/4 | — | `—` |
| 10 | triple_plus_one | False | None | 308 | False | 0/4 | — | `—` |
| 11 | double_plus_one | True | 4 | 33 | False | 4/4 | learned_double_plus_one | `('call', 'S', [('call', 'add', [('var', 'a'), ('var', 'a')])])` |
| 12 | triple | True | 5 | 206 | False | 4/4 | learned_triple | `('call', 'add', [('var', 'a'), ('call', 'add', [('var', 'a'), ('var', 'a')])])` |
| 13 | double | True | 3 | 19 | False | 4/4 | learned_double | `('call', 'add', [('var', 'a'), ('var', 'a')])` |
| 14 | shift4 | True | 5 | 225 | False | 4/4 | learned_shift4 | `('call', 'S', [('call', 'S', [('call', 'S', [('call', 'S', [('var', 'a')])])])])` |
| 15 | shift3 | True | 4 | 89 | False | 4/4 | learned_shift3 | `('call', 'S', [('call', 'S', [('call', 'S', [('var', 'a')])])])` |
| 16 | shift2 | True | 3 | 19 | False | 4/4 | learned_shift2 | `('call', 'S', [('call', 'S', [('var', 'a')])])` |

### Learned whole-root procedures

| Name | Task | Used previous library | AST |
|---|---|---:|---|
| learned_double_plus_one | double_plus_one | False | `('call', 'S', [('call', 'add', [('var', 'a'), ('var', 'a')])])` |
| learned_triple | triple | False | `('call', 'add', [('var', 'a'), ('call', 'add', [('var', 'a'), ('var', 'a')])])` |
| learned_double | double | False | `('call', 'add', [('var', 'a'), ('var', 'a')])` |
| learned_shift4 | shift4 | False | `('call', 'S', [('call', 'S', [('call', 'S', [('call', 'S', [('var', 'a')])])])])` |
| learned_shift3 | shift3 | False | `('call', 'S', [('call', 'S', [('call', 'S', [('var', 'a')])])])` |
| learned_shift2 | shift2 | False | `('call', 'S', [('call', 'S', [('var', 'a')])])` |

## Arm: random_1

- Order: `double_plus_three → five_x_plus_one → quadruple_plus_two → triple → six_x → double_plus_one → eight_x → shift2 → quadruple_plus_one → four_x → five_x → shift3 → shift4 → triple_plus_one → double → double_plus_five`.
- Failed: `['double_plus_three', 'five_x_plus_one', 'quadruple_plus_two']`.
- Library persistence: `True`.

| Pos | Task | Found | Size | Nodes | Lib used | Holdout | Library entry | Solved AST |
|---:|---|---:|---:|---:|---|---:|---|---|
| 1 | double_plus_three | False | None | 308 | False | 0/4 | — | `—` |
| 2 | five_x_plus_one | False | None | 308 | False | 0/4 | — | `—` |
| 3 | quadruple_plus_two | False | None | 308 | False | 0/4 | — | `—` |
| 4 | triple | True | 5 | 137 | False | 4/4 | learned_triple | `('call', 'add', [('var', 'a'), ('call', 'add', [('var', 'a'), ('var', 'a')])])` |
| 5 | six_x | True | 3 | 40 | True | 4/4 | learned_six_x | `('call', 'add', [('call', 'learned_triple', [('var', 'a')]), ('call', 'learned_triple', [('var', 'a')])])` |
| 6 | double_plus_one | True | 4 | 61 | False | 4/4 | learned_double_plus_one | `('call', 'S', [('call', 'add', [('var', 'a'), ('var', 'a')])])` |
| 7 | eight_x | True | 5 | 391 | True | 4/4 | learned_eight_x | `('call', 'add', [('var', 'a'), ('call', 'add', [('var', 'a'), ('call', 'learned_six_x', [('var', 'a')])])])` |
| 8 | shift2 | True | 3 | 17 | False | 4/4 | learned_shift2 | `('call', 'S', [('call', 'S', [('var', 'a')])])` |
| 9 | quadruple_plus_one | True | 4 | 126 | True | 4/4 | learned_quadruple_plus_one | `('call', 'S', [('call', 'add', [('var', 'a'), ('call', 'learned_triple', [('var', 'a')])])])` |
| 10 | four_x | True | 3 | 40 | True | 4/4 | learned_four_x | `('call', 'add', [('var', 'a'), ('call', 'learned_triple', [('var', 'a')])])` |
| 11 | five_x | True | 3 | 40 | True | 4/4 | learned_five_x | `('call', 'add', [('var', 'a'), ('call', 'learned_four_x', [('var', 'a')])])` |
| 12 | shift3 | True | 2 | 22 | True | 4/4 | learned_shift3 | `('call', 'S', [('call', 'learned_shift2', [('var', 'a')])])` |
| 13 | shift4 | True | 2 | 24 | True | 4/4 | learned_shift4 | `('call', 'S', [('call', 'learned_shift3', [('var', 'a')])])` |
| 14 | triple_plus_one | True | 2 | 28 | True | 4/4 | learned_triple_plus_one | `('call', 'S', [('call', 'learned_triple', [('var', 'a')])])` |
| 15 | double | True | 3 | 46 | False | 4/4 | learned_double | `('call', 'add', [('var', 'a'), ('var', 'a')])` |
| 16 | double_plus_five | True | 3 | 220 | True | 4/4 | learned_double_plus_five | `('call', 'add', [('call', 'learned_shift2', [('var', 'a')]), ('call', 'learned_shift3', [('var', 'a')])])` |

### Learned whole-root procedures

| Name | Task | Used previous library | AST |
|---|---|---:|---|
| learned_triple | triple | False | `('call', 'add', [('var', 'a'), ('call', 'add', [('var', 'a'), ('var', 'a')])])` |
| learned_six_x | six_x | True | `('call', 'add', [('call', 'learned_triple', [('var', 'a')]), ('call', 'learned_triple', [('var', 'a')])])` |
| learned_double_plus_one | double_plus_one | False | `('call', 'S', [('call', 'add', [('var', 'a'), ('var', 'a')])])` |
| learned_eight_x | eight_x | True | `('call', 'add', [('var', 'a'), ('call', 'add', [('var', 'a'), ('call', 'learned_six_x', [('var', 'a')])])])` |
| learned_shift2 | shift2 | False | `('call', 'S', [('call', 'S', [('var', 'a')])])` |
| learned_quadruple_plus_one | quadruple_plus_one | True | `('call', 'S', [('call', 'add', [('var', 'a'), ('call', 'learned_triple', [('var', 'a')])])])` |
| learned_four_x | four_x | True | `('call', 'add', [('var', 'a'), ('call', 'learned_triple', [('var', 'a')])])` |
| learned_five_x | five_x | True | `('call', 'add', [('var', 'a'), ('call', 'learned_four_x', [('var', 'a')])])` |
| learned_shift3 | shift3 | True | `('call', 'S', [('call', 'learned_shift2', [('var', 'a')])])` |
| learned_shift4 | shift4 | True | `('call', 'S', [('call', 'learned_shift3', [('var', 'a')])])` |
| learned_triple_plus_one | triple_plus_one | True | `('call', 'S', [('call', 'learned_triple', [('var', 'a')])])` |
| learned_double | double | False | `('call', 'add', [('var', 'a'), ('var', 'a')])` |
| learned_double_plus_five | double_plus_five | True | `('call', 'add', [('call', 'learned_shift2', [('var', 'a')]), ('call', 'learned_shift3', [('var', 'a')])])` |

## Arm: random_2

- Order: `quadruple_plus_one → five_x → five_x_plus_one → shift3 → double_plus_one → double → six_x → triple_plus_one → eight_x → shift2 → shift4 → double_plus_three → four_x → double_plus_five → quadruple_plus_two → triple`.
- Failed: `['quadruple_plus_one', 'five_x', 'five_x_plus_one']`.
- Library persistence: `True`.

| Pos | Task | Found | Size | Nodes | Lib used | Holdout | Library entry | Solved AST |
|---:|---|---:|---:|---:|---|---:|---|---|
| 1 | quadruple_plus_one | False | None | 308 | False | 0/4 | — | `—` |
| 2 | five_x | False | None | 308 | False | 0/4 | — | `—` |
| 3 | five_x_plus_one | False | None | 308 | False | 0/4 | — | `—` |
| 4 | shift3 | True | 4 | 29 | False | 4/4 | learned_shift3 | `('call', 'S', [('call', 'S', [('call', 'S', [('var', 'a')])])])` |
| 5 | double_plus_one | True | 4 | 46 | False | 4/4 | learned_double_plus_one | `('call', 'S', [('call', 'add', [('var', 'a'), ('var', 'a')])])` |
| 6 | double | True | 3 | 19 | False | 4/4 | learned_double | `('call', 'add', [('var', 'a'), ('var', 'a')])` |
| 7 | six_x | True | 5 | 642 | True | 4/4 | learned_six_x | `('call', 'add', [('call', 'learned_double', [('var', 'a')]), ('call', 'add', [('call', 'learned_double', [('var', 'a')]), ('call', 'learned_double', [('var', 'a')])])])` |
| 8 | triple_plus_one | True | 3 | 30 | True | 4/4 | learned_triple_plus_one | `('call', 'add', [('var', 'a'), ('call', 'learned_double_plus_one', [('var', 'a')])])` |
| 9 | eight_x | True | 3 | 71 | True | 4/4 | learned_eight_x | `('call', 'add', [('call', 'learned_double', [('var', 'a')]), ('call', 'learned_six_x', [('var', 'a')])])` |
| 10 | shift2 | True | 3 | 21 | False | 4/4 | learned_shift2 | `('call', 'S', [('call', 'S', [('var', 'a')])])` |
| 11 | shift4 | True | 2 | 20 | True | 4/4 | learned_shift4 | `('call', 'S', [('call', 'learned_shift3', [('var', 'a')])])` |
| 12 | double_plus_three | True | 3 | 30 | True | 4/4 | learned_double_plus_three | `('call', 'S', [('call', 'S', [('call', 'learned_double_plus_one', [('var', 'a')])])])` |
| 13 | four_x | True | 3 | 96 | True | 4/4 | learned_four_x | `('call', 'add', [('call', 'learned_double', [('var', 'a')]), ('call', 'learned_double', [('var', 'a')])])` |
| 14 | double_plus_five | True | 3 | 35 | True | 4/4 | learned_double_plus_five | `('call', 'S', [('call', 'S', [('call', 'learned_double_plus_three', [('var', 'a')])])])` |
| 15 | quadruple_plus_two | True | 3 | 40 | True | 4/4 | learned_quadruple_plus_two | `('call', 'S', [('call', 'S', [('call', 'learned_four_x', [('var', 'a')])])])` |
| 16 | triple | True | 3 | 53 | True | 4/4 | learned_triple | `('call', 'add', [('var', 'a'), ('call', 'learned_double', [('var', 'a')])])` |

### Learned whole-root procedures

| Name | Task | Used previous library | AST |
|---|---|---:|---|
| learned_shift3 | shift3 | False | `('call', 'S', [('call', 'S', [('call', 'S', [('var', 'a')])])])` |
| learned_double_plus_one | double_plus_one | False | `('call', 'S', [('call', 'add', [('var', 'a'), ('var', 'a')])])` |
| learned_double | double | False | `('call', 'add', [('var', 'a'), ('var', 'a')])` |
| learned_six_x | six_x | True | `('call', 'add', [('call', 'learned_double', [('var', 'a')]), ('call', 'add', [('call', 'learned_double', [('var', 'a')]), ('call', 'learned_double', [('var', 'a')])])])` |
| learned_triple_plus_one | triple_plus_one | True | `('call', 'add', [('var', 'a'), ('call', 'learned_double_plus_one', [('var', 'a')])])` |
| learned_eight_x | eight_x | True | `('call', 'add', [('call', 'learned_double', [('var', 'a')]), ('call', 'learned_six_x', [('var', 'a')])])` |
| learned_shift2 | shift2 | False | `('call', 'S', [('call', 'S', [('var', 'a')])])` |
| learned_shift4 | shift4 | True | `('call', 'S', [('call', 'learned_shift3', [('var', 'a')])])` |
| learned_double_plus_three | double_plus_three | True | `('call', 'S', [('call', 'S', [('call', 'learned_double_plus_one', [('var', 'a')])])])` |
| learned_four_x | four_x | True | `('call', 'add', [('call', 'learned_double', [('var', 'a')]), ('call', 'learned_double', [('var', 'a')])])` |
| learned_double_plus_five | double_plus_five | True | `('call', 'S', [('call', 'S', [('call', 'learned_double_plus_three', [('var', 'a')])])])` |
| learned_quadruple_plus_two | quadruple_plus_two | True | `('call', 'S', [('call', 'S', [('call', 'learned_four_x', [('var', 'a')])])])` |
| learned_triple | triple | True | `('call', 'add', [('var', 'a'), ('call', 'learned_double', [('var', 'a')])])` |

## Arm: random_3

- Order: `shift3 → five_x → four_x → quadruple_plus_one → double_plus_one → shift2 → double → double_plus_five → shift4 → eight_x → six_x → double_plus_three → triple → five_x_plus_one → triple_plus_one → quadruple_plus_two`.
- Failed: `['five_x', 'four_x', 'quadruple_plus_one', 'eight_x']`.
- Library persistence: `True`.

| Pos | Task | Found | Size | Nodes | Lib used | Holdout | Library entry | Solved AST |
|---:|---|---:|---:|---:|---|---:|---|---|
| 1 | shift3 | True | 4 | 29 | False | 4/4 | learned_shift3 | `('call', 'S', [('call', 'S', [('call', 'S', [('var', 'a')])])])` |
| 2 | five_x | False | None | 525 | False | 0/4 | — | `—` |
| 3 | four_x | False | None | 525 | False | 0/4 | — | `—` |
| 4 | quadruple_plus_one | False | None | 525 | False | 0/4 | — | `—` |
| 5 | double_plus_one | True | 4 | 46 | False | 4/4 | learned_double_plus_one | `('call', 'S', [('call', 'add', [('var', 'a'), ('var', 'a')])])` |
| 6 | shift2 | True | 3 | 13 | False | 4/4 | learned_shift2 | `('call', 'S', [('call', 'S', [('var', 'a')])])` |
| 7 | double | True | 3 | 22 | False | 4/4 | learned_double | `('call', 'add', [('var', 'a'), ('var', 'a')])` |
| 8 | double_plus_five | True | 3 | 80 | True | 4/4 | learned_double_plus_five | `('call', 'add', [('call', 'learned_shift2', [('var', 'a')]), ('call', 'learned_shift3', [('var', 'a')])])` |
| 9 | shift4 | True | 2 | 18 | True | 4/4 | learned_shift4 | `('call', 'S', [('call', 'learned_shift3', [('var', 'a')])])` |
| 10 | eight_x | False | None | 3050 | False | 0/4 | — | `—` |
| 11 | six_x | True | 5 | 1245 | True | 4/4 | learned_six_x | `('call', 'add', [('call', 'learned_double', [('var', 'a')]), ('call', 'add', [('call', 'learned_double', [('var', 'a')]), ('call', 'learned_double', [('var', 'a')])])])` |
| 12 | double_plus_three | True | 3 | 29 | True | 4/4 | learned_double_plus_three | `('call', 'S', [('call', 'S', [('call', 'learned_double_plus_one', [('var', 'a')])])])` |
| 13 | triple | True | 3 | 41 | True | 4/4 | learned_triple | `('call', 'add', [('var', 'a'), ('call', 'learned_double', [('var', 'a')])])` |
| 14 | five_x_plus_one | True | 3 | 130 | True | 4/4 | learned_five_x_plus_one | `('call', 'add', [('call', 'learned_double_plus_one', [('var', 'a')]), ('call', 'learned_triple', [('var', 'a')])])` |
| 15 | triple_plus_one | True | 2 | 28 | True | 4/4 | learned_triple_plus_one | `('call', 'S', [('call', 'learned_triple', [('var', 'a')])])` |
| 16 | quadruple_plus_two | True | 3 | 142 | True | 4/4 | learned_quadruple_plus_two | `('call', 'add', [('call', 'learned_double_plus_one', [('var', 'a')]), ('call', 'learned_double_plus_one', [('var', 'a')])])` |

### Learned whole-root procedures

| Name | Task | Used previous library | AST |
|---|---|---:|---|
| learned_shift3 | shift3 | False | `('call', 'S', [('call', 'S', [('call', 'S', [('var', 'a')])])])` |
| learned_double_plus_one | double_plus_one | False | `('call', 'S', [('call', 'add', [('var', 'a'), ('var', 'a')])])` |
| learned_shift2 | shift2 | False | `('call', 'S', [('call', 'S', [('var', 'a')])])` |
| learned_double | double | False | `('call', 'add', [('var', 'a'), ('var', 'a')])` |
| learned_double_plus_five | double_plus_five | True | `('call', 'add', [('call', 'learned_shift2', [('var', 'a')]), ('call', 'learned_shift3', [('var', 'a')])])` |
| learned_shift4 | shift4 | True | `('call', 'S', [('call', 'learned_shift3', [('var', 'a')])])` |
| learned_six_x | six_x | True | `('call', 'add', [('call', 'learned_double', [('var', 'a')]), ('call', 'add', [('call', 'learned_double', [('var', 'a')]), ('call', 'learned_double', [('var', 'a')])])])` |
| learned_double_plus_three | double_plus_three | True | `('call', 'S', [('call', 'S', [('call', 'learned_double_plus_one', [('var', 'a')])])])` |
| learned_triple | triple | True | `('call', 'add', [('var', 'a'), ('call', 'learned_double', [('var', 'a')])])` |
| learned_five_x_plus_one | five_x_plus_one | True | `('call', 'add', [('call', 'learned_double_plus_one', [('var', 'a')]), ('call', 'learned_triple', [('var', 'a')])])` |
| learned_triple_plus_one | triple_plus_one | True | `('call', 'S', [('call', 'learned_triple', [('var', 'a')])])` |
| learned_quadruple_plus_two | quadruple_plus_two | True | `('call', 'add', [('call', 'learned_double_plus_one', [('var', 'a')]), ('call', 'learned_double_plus_one', [('var', 'a')])])` |

## Arm: random_4

- Order: `triple_plus_one → quadruple_plus_one → triple → quadruple_plus_two → shift2 → double_plus_three → double_plus_one → five_x → double_plus_five → six_x → five_x_plus_one → double → eight_x → shift4 → shift3 → four_x`.
- Failed: `['triple_plus_one', 'quadruple_plus_one']`.
- Library persistence: `True`.

| Pos | Task | Found | Size | Nodes | Lib used | Holdout | Library entry | Solved AST |
|---:|---|---:|---:|---:|---|---:|---|---|
| 1 | triple_plus_one | False | None | 308 | False | 0/4 | — | `—` |
| 2 | quadruple_plus_one | False | None | 308 | False | 0/4 | — | `—` |
| 3 | triple | True | 5 | 137 | False | 4/4 | learned_triple | `('call', 'add', [('var', 'a'), ('call', 'add', [('var', 'a'), ('var', 'a')])])` |
| 4 | quadruple_plus_two | True | 5 | 130 | True | 4/4 | learned_quadruple_plus_two | `('call', 'S', [('call', 'S', [('call', 'add', [('var', 'a'), ('call', 'learned_triple', [('var', 'a')])])])])` |
| 5 | shift2 | True | 3 | 13 | False | 4/4 | learned_shift2 | `('call', 'S', [('call', 'S', [('var', 'a')])])` |
| 6 | double_plus_three | True | 4 | 83 | True | 4/4 | learned_double_plus_three | `('call', 'S', [('call', 'add', [('var', 'a'), ('call', 'learned_shift2', [('var', 'a')])])])` |
| 7 | double_plus_one | True | 4 | 97 | False | 4/4 | learned_double_plus_one | `('call', 'S', [('call', 'add', [('var', 'a'), ('var', 'a')])])` |
| 8 | five_x | True | 5 | 630 | True | 4/4 | learned_five_x | `('call', 'add', [('var', 'a'), ('call', 'add', [('var', 'a'), ('call', 'learned_triple', [('var', 'a')])])])` |
| 9 | double_plus_five | True | 3 | 26 | True | 4/4 | learned_double_plus_five | `('call', 'S', [('call', 'S', [('call', 'learned_double_plus_three', [('var', 'a')])])])` |
| 10 | six_x | True | 3 | 41 | True | 4/4 | learned_six_x | `('call', 'add', [('var', 'a'), ('call', 'learned_five_x', [('var', 'a')])])` |
| 11 | five_x_plus_one | True | 2 | 20 | True | 4/4 | learned_five_x_plus_one | `('call', 'S', [('call', 'learned_five_x', [('var', 'a')])])` |
| 12 | double | True | 3 | 40 | False | 4/4 | learned_double | `('call', 'add', [('var', 'a'), ('var', 'a')])` |
| 13 | eight_x | True | 3 | 111 | True | 4/4 | learned_eight_x | `('call', 'add', [('call', 'learned_double', [('var', 'a')]), ('call', 'learned_six_x', [('var', 'a')])])` |
| 14 | shift4 | True | 3 | 43 | True | 4/4 | learned_shift4 | `('call', 'S', [('call', 'S', [('call', 'learned_shift2', [('var', 'a')])])])` |
| 15 | shift3 | True | 2 | 29 | True | 4/4 | learned_shift3 | `('call', 'S', [('call', 'learned_shift2', [('var', 'a')])])` |
| 16 | four_x | True | 3 | 68 | True | 4/4 | learned_four_x | `('call', 'add', [('var', 'a'), ('call', 'learned_triple', [('var', 'a')])])` |

### Learned whole-root procedures

| Name | Task | Used previous library | AST |
|---|---|---:|---|
| learned_triple | triple | False | `('call', 'add', [('var', 'a'), ('call', 'add', [('var', 'a'), ('var', 'a')])])` |
| learned_quadruple_plus_two | quadruple_plus_two | True | `('call', 'S', [('call', 'S', [('call', 'add', [('var', 'a'), ('call', 'learned_triple', [('var', 'a')])])])])` |
| learned_shift2 | shift2 | False | `('call', 'S', [('call', 'S', [('var', 'a')])])` |
| learned_double_plus_three | double_plus_three | True | `('call', 'S', [('call', 'add', [('var', 'a'), ('call', 'learned_shift2', [('var', 'a')])])])` |
| learned_double_plus_one | double_plus_one | False | `('call', 'S', [('call', 'add', [('var', 'a'), ('var', 'a')])])` |
| learned_five_x | five_x | True | `('call', 'add', [('var', 'a'), ('call', 'add', [('var', 'a'), ('call', 'learned_triple', [('var', 'a')])])])` |
| learned_double_plus_five | double_plus_five | True | `('call', 'S', [('call', 'S', [('call', 'learned_double_plus_three', [('var', 'a')])])])` |
| learned_six_x | six_x | True | `('call', 'add', [('var', 'a'), ('call', 'learned_five_x', [('var', 'a')])])` |
| learned_five_x_plus_one | five_x_plus_one | True | `('call', 'S', [('call', 'learned_five_x', [('var', 'a')])])` |
| learned_double | double | False | `('call', 'add', [('var', 'a'), ('var', 'a')])` |
| learned_eight_x | eight_x | True | `('call', 'add', [('call', 'learned_double', [('var', 'a')]), ('call', 'learned_six_x', [('var', 'a')])])` |
| learned_shift4 | shift4 | True | `('call', 'S', [('call', 'S', [('call', 'learned_shift2', [('var', 'a')])])])` |
| learned_shift3 | shift3 | True | `('call', 'S', [('call', 'learned_shift2', [('var', 'a')])])` |
| learned_four_x | four_x | True | `('call', 'add', [('var', 'a'), ('call', 'learned_triple', [('var', 'a')])])` |

## Arm: random_5

- Order: `triple_plus_one → shift3 → double_plus_five → five_x → four_x → six_x → shift4 → eight_x → quadruple_plus_two → triple → double_plus_three → double → shift2 → double_plus_one → quadruple_plus_one → five_x_plus_one`.
- Failed: `['triple_plus_one', 'five_x', 'four_x', 'six_x', 'eight_x', 'quadruple_plus_two']`.
- Library persistence: `True`.

| Pos | Task | Found | Size | Nodes | Lib used | Holdout | Library entry | Solved AST |
|---:|---|---:|---:|---:|---|---:|---|---|
| 1 | triple_plus_one | False | None | 308 | False | 0/4 | — | `—` |
| 2 | shift3 | True | 4 | 29 | False | 4/4 | learned_shift3 | `('call', 'S', [('call', 'S', [('call', 'S', [('var', 'a')])])])` |
| 3 | double_plus_five | True | 5 | 130 | True | 4/4 | learned_double_plus_five | `('call', 'S', [('call', 'S', [('call', 'add', [('var', 'a'), ('call', 'learned_shift3', [('var', 'a')])])])])` |
| 4 | five_x | False | None | 822 | False | 0/4 | — | `—` |
| 5 | four_x | False | None | 822 | False | 0/4 | — | `—` |
| 6 | six_x | False | None | 822 | False | 0/4 | — | `—` |
| 7 | shift4 | True | 2 | 12 | True | 4/4 | learned_shift4 | `('call', 'S', [('call', 'learned_shift3', [('var', 'a')])])` |
| 8 | eight_x | False | None | 1211 | False | 0/4 | — | `—` |
| 9 | quadruple_plus_two | False | None | 1211 | False | 0/4 | — | `—` |
| 10 | triple | True | 5 | 386 | False | 4/4 | learned_triple | `('call', 'add', [('var', 'a'), ('call', 'add', [('var', 'a'), ('var', 'a')])])` |
| 11 | double_plus_three | True | 3 | 30 | True | 4/4 | learned_double_plus_three | `('call', 'add', [('var', 'a'), ('call', 'learned_shift3', [('var', 'a')])])` |
| 12 | double | True | 3 | 28 | False | 4/4 | learned_double | `('call', 'add', [('var', 'a'), ('var', 'a')])` |
| 13 | shift2 | True | 3 | 21 | False | 4/4 | learned_shift2 | `('call', 'S', [('call', 'S', [('var', 'a')])])` |
| 14 | double_plus_one | True | 2 | 16 | True | 4/4 | learned_double_plus_one | `('call', 'S', [('call', 'learned_double', [('var', 'a')])])` |
| 15 | quadruple_plus_one | True | 3 | 91 | True | 4/4 | learned_quadruple_plus_one | `('call', 'add', [('call', 'learned_double', [('var', 'a')]), ('call', 'learned_double_plus_one', [('var', 'a')])])` |
| 16 | five_x_plus_one | True | 3 | 48 | True | 4/4 | learned_five_x_plus_one | `('call', 'add', [('var', 'a'), ('call', 'learned_quadruple_plus_one', [('var', 'a')])])` |

### Learned whole-root procedures

| Name | Task | Used previous library | AST |
|---|---|---:|---|
| learned_shift3 | shift3 | False | `('call', 'S', [('call', 'S', [('call', 'S', [('var', 'a')])])])` |
| learned_double_plus_five | double_plus_five | True | `('call', 'S', [('call', 'S', [('call', 'add', [('var', 'a'), ('call', 'learned_shift3', [('var', 'a')])])])])` |
| learned_shift4 | shift4 | True | `('call', 'S', [('call', 'learned_shift3', [('var', 'a')])])` |
| learned_triple | triple | False | `('call', 'add', [('var', 'a'), ('call', 'add', [('var', 'a'), ('var', 'a')])])` |
| learned_double_plus_three | double_plus_three | True | `('call', 'add', [('var', 'a'), ('call', 'learned_shift3', [('var', 'a')])])` |
| learned_double | double | False | `('call', 'add', [('var', 'a'), ('var', 'a')])` |
| learned_shift2 | shift2 | False | `('call', 'S', [('call', 'S', [('var', 'a')])])` |
| learned_double_plus_one | double_plus_one | True | `('call', 'S', [('call', 'learned_double', [('var', 'a')])])` |
| learned_quadruple_plus_one | quadruple_plus_one | True | `('call', 'add', [('call', 'learned_double', [('var', 'a')]), ('call', 'learned_double_plus_one', [('var', 'a')])])` |
| learned_five_x_plus_one | five_x_plus_one | True | `('call', 'add', [('var', 'a'), ('call', 'learned_quadruple_plus_one', [('var', 'a')])])` |

## Scope note

Whole-root library entries are complete verified unary procedures stored as `learned_<task_id>(a)` and reused by later tasks through the bounded size-5 typed grammar. They are not shared-subexpression abstractions and not a phrase-to-answer lookup; all candidate execution and verification use the native 015G VM. This is a bounded synthetic experiment; it does not claim general program synthesis, DreamCoder-scale library learning or neural geometric structures. Promotion remains NONE.

