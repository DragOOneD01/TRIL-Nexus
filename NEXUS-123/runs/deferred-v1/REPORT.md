# NEXUS-123 — DIAGNOSTIC

Production promotion — none.
Deferred competency acquisition: initial NEXUS-122 pass followed by recovery sweeps over failed tasks using only the accumulated whole-root library; native 015G VM; no neural weights.
Teacher calls — 0; neural training updates — 0.

## Summary

| Arm | Initial | Recovered | Final | Holdout | Initial nodes | Recovery nodes | Total nodes | Retry sweeps | Seconds | Reused final | Library | Persistence |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|
| simple_to_complex | 16/16 | 0 | 16/16 | 64/64 | 556 | 0 | 556 | 0 | 0.1724 | 14 | 16 | True |
| complex_to_simple | 6/16 | 10 | 16/16 | 64/64 | 3671 | 2554 | 6225 | 1 | 0.9126 | 10 | 16 | True |
| random_1 | 13/16 | 3 | 16/16 | 64/64 | 2116 | 101 | 2217 | 1 | 0.4854 | 12 | 16 | True |
| random_2 | 13/16 | 3 | 16/16 | 64/64 | 2056 | 120 | 2176 | 1 | 0.4251 | 12 | 16 | True |
| random_3 | 12/16 | 4 | 16/16 | 64/64 | 6448 | 373 | 6821 | 1 | 0.9111 | 12 | 16 | True |
| random_4 | 14/16 | 2 | 16/16 | 64/64 | 2084 | 67 | 2151 | 1 | 0.4942 | 12 | 16 | True |
| random_5 | 10/16 | 6 | 16/16 | 64/64 | 5987 | 444 | 6431 | 1 | 1.0492 | 12 | 16 | True |

## Arm: simple_to_complex

- Order: `shift2 → shift3 → shift4 → double → triple → double_plus_one → triple_plus_one → four_x → double_plus_three → double_plus_five → five_x → quadruple_plus_one → quadruple_plus_two → six_x → eight_x → five_x_plus_one`.
- Initial failed: `[]`.
- Recovered: `[]`.
- Still failed: `[]`.
- Recovery sweeps: `0`; stop reason: `no_pending`; retry attempts: `0`.
- Cost: initial 556 nodes / 0.1723s; recovery 0 nodes / 0.0000s; total 556 nodes.
- Library persistence: `True`.

| Pos | Task | Initial | Recovered | Final | Attempts | Init nodes | Retry nodes | Total nodes | Lib used final | Holdout | Entry | Final AST |
|---:|---|---:|---:|---:|---:|---:|---:|---:|---|---:|---|---|
| 1 | shift2 | True | False | True | 1 | 9 | 0 | 9 | False | 4/4 | learned_shift2 | `('call', 'S', [('call', 'S', [('var', 'a')])])` |
| 2 | shift3 | True | False | True | 1 | 10 | 0 | 10 | True | 4/4 | learned_shift3 | `('call', 'S', [('call', 'learned_shift2', [('var', 'a')])])` |
| 3 | shift4 | True | False | True | 1 | 12 | 0 | 12 | True | 4/4 | learned_shift4 | `('call', 'S', [('call', 'learned_shift3', [('var', 'a')])])` |
| 4 | double | True | False | True | 1 | 22 | 0 | 22 | False | 4/4 | learned_double | `('call', 'add', [('var', 'a'), ('var', 'a')])` |
| 5 | triple | True | False | True | 1 | 29 | 0 | 29 | True | 4/4 | learned_triple | `('call', 'add', [('var', 'a'), ('call', 'learned_double', [('var', 'a')])])` |
| 6 | double_plus_one | True | False | True | 1 | 14 | 0 | 14 | True | 4/4 | learned_double_plus_one | `('call', 'S', [('call', 'learned_double', [('var', 'a')])])` |
| 7 | triple_plus_one | True | False | True | 1 | 20 | 0 | 20 | True | 4/4 | learned_triple_plus_one | `('call', 'S', [('call', 'learned_triple', [('var', 'a')])])` |
| 8 | four_x | True | False | True | 1 | 43 | 0 | 43 | True | 4/4 | learned_four_x | `('call', 'add', [('var', 'a'), ('call', 'learned_triple', [('var', 'a')])])` |
| 9 | double_plus_three | True | False | True | 1 | 30 | 0 | 30 | True | 4/4 | learned_double_plus_three | `('call', 'S', [('call', 'S', [('call', 'learned_double_plus_one', [('var', 'a')])])])` |
| 10 | double_plus_five | True | False | True | 1 | 33 | 0 | 33 | True | 4/4 | learned_double_plus_five | `('call', 'S', [('call', 'S', [('call', 'learned_double_plus_three', [('var', 'a')])])])` |
| 11 | five_x | True | False | True | 1 | 51 | 0 | 51 | True | 4/4 | learned_five_x | `('call', 'add', [('var', 'a'), ('call', 'learned_four_x', [('var', 'a')])])` |
| 12 | quadruple_plus_one | True | False | True | 1 | 25 | 0 | 25 | True | 4/4 | learned_quadruple_plus_one | `('call', 'S', [('call', 'learned_four_x', [('var', 'a')])])` |
| 13 | quadruple_plus_two | True | False | True | 1 | 27 | 0 | 27 | True | 4/4 | learned_quadruple_plus_two | `('call', 'S', [('call', 'learned_quadruple_plus_one', [('var', 'a')])])` |
| 14 | six_x | True | False | True | 1 | 60 | 0 | 60 | True | 4/4 | learned_six_x | `('call', 'add', [('var', 'a'), ('call', 'learned_five_x', [('var', 'a')])])` |
| 15 | eight_x | True | False | True | 1 | 142 | 0 | 142 | True | 4/4 | learned_eight_x | `('call', 'add', [('call', 'learned_double', [('var', 'a')]), ('call', 'learned_six_x', [('var', 'a')])])` |
| 16 | five_x_plus_one | True | False | True | 1 | 29 | 0 | 29 | True | 4/4 | learned_five_x_plus_one | `('call', 'S', [('call', 'learned_five_x', [('var', 'a')])])` |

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
- Initial failed: `['five_x_plus_one', 'eight_x', 'six_x', 'quadruple_plus_two', 'quadruple_plus_one', 'five_x', 'double_plus_five', 'double_plus_three', 'four_x', 'triple_plus_one']`.
- Recovered: `['five_x_plus_one', 'eight_x', 'six_x', 'quadruple_plus_two', 'quadruple_plus_one', 'five_x', 'double_plus_five', 'double_plus_three', 'four_x', 'triple_plus_one']`.
- Still failed: `[]`.
- Recovery sweeps: `1`; stop reason: `all_pending_resolved`; retry attempts: `10`.
- Cost: initial 3671 nodes / 0.4140s; recovery 2554 nodes / 0.4985s; total 6225 nodes.
- Library persistence: `True`.

| Pos | Task | Initial | Recovered | Final | Attempts | Init nodes | Retry nodes | Total nodes | Lib used final | Holdout | Entry | Final AST |
|---:|---|---:|---:|---:|---:|---:|---:|---:|---|---:|---|---|
| 1 | five_x_plus_one | False | True | True | 2 | 308 | 90 | 398 | True | 4/4 | learned_five_x_plus_one | `('call', 'add', [('call', 'learned_double_plus_one', [('var', 'a')]), ('call', 'learned_triple', [('var', 'a')])])` |
| 2 | eight_x | False | True | True | 2 | 308 | 1562 | 1870 | True | 4/4 | learned_eight_x | `('call', 'add', [('call', 'learned_double', [('var', 'a')]), ('call', 'add', [('call', 'learned_triple', [('var', 'a')]), ('call', 'learned_triple', [('var', 'a')])])])` |
| 3 | six_x | False | True | True | 2 | 308 | 180 | 488 | True | 4/4 | learned_six_x | `('call', 'add', [('call', 'learned_triple', [('var', 'a')]), ('call', 'learned_triple', [('var', 'a')])])` |
| 4 | quadruple_plus_two | False | True | True | 2 | 308 | 110 | 418 | True | 4/4 | learned_quadruple_plus_two | `('call', 'add', [('call', 'learned_double_plus_one', [('var', 'a')]), ('call', 'learned_double_plus_one', [('var', 'a')])])` |
| 5 | quadruple_plus_one | False | True | True | 2 | 308 | 104 | 412 | True | 4/4 | learned_quadruple_plus_one | `('call', 'add', [('call', 'learned_double', [('var', 'a')]), ('call', 'learned_double_plus_one', [('var', 'a')])])` |
| 6 | five_x | False | True | True | 2 | 308 | 120 | 428 | True | 4/4 | learned_five_x | `('call', 'add', [('call', 'learned_double', [('var', 'a')]), ('call', 'learned_triple', [('var', 'a')])])` |
| 7 | double_plus_five | False | True | True | 2 | 308 | 237 | 545 | True | 4/4 | learned_double_plus_five | `('call', 'add', [('call', 'learned_shift2', [('var', 'a')]), ('call', 'learned_shift3', [('var', 'a')])])` |
| 8 | double_plus_three | False | True | True | 2 | 308 | 41 | 349 | True | 4/4 | learned_double_plus_three | `('call', 'S', [('call', 'S', [('call', 'learned_double_plus_one', [('var', 'a')])])])` |
| 9 | four_x | False | True | True | 2 | 308 | 72 | 380 | True | 4/4 | learned_four_x | `('call', 'add', [('var', 'a'), ('call', 'learned_triple', [('var', 'a')])])` |
| 10 | triple_plus_one | False | True | True | 2 | 308 | 38 | 346 | True | 4/4 | learned_triple_plus_one | `('call', 'S', [('call', 'learned_triple', [('var', 'a')])])` |
| 11 | double_plus_one | True | False | True | 1 | 33 | 0 | 33 | False | 4/4 | learned_double_plus_one | `('call', 'S', [('call', 'add', [('var', 'a'), ('var', 'a')])])` |
| 12 | triple | True | False | True | 1 | 206 | 0 | 206 | False | 4/4 | learned_triple | `('call', 'add', [('var', 'a'), ('call', 'add', [('var', 'a'), ('var', 'a')])])` |
| 13 | double | True | False | True | 1 | 19 | 0 | 19 | False | 4/4 | learned_double | `('call', 'add', [('var', 'a'), ('var', 'a')])` |
| 14 | shift4 | True | False | True | 1 | 225 | 0 | 225 | False | 4/4 | learned_shift4 | `('call', 'S', [('call', 'S', [('call', 'S', [('call', 'S', [('var', 'a')])])])])` |
| 15 | shift3 | True | False | True | 1 | 89 | 0 | 89 | False | 4/4 | learned_shift3 | `('call', 'S', [('call', 'S', [('call', 'S', [('var', 'a')])])])` |
| 16 | shift2 | True | False | True | 1 | 19 | 0 | 19 | False | 4/4 | learned_shift2 | `('call', 'S', [('call', 'S', [('var', 'a')])])` |

### Recovery attempt trace

| Task | Sweep | Attempt | Found | Size | Nodes | Lib used | Holdout | Entry |
|---|---:|---:|---:|---:|---:|---|---:|---|
| five_x_plus_one | 1 | 2 | True | 3 | 90 | True | 4/4 | learned_five_x_plus_one |
| eight_x | 1 | 2 | True | 5 | 1562 | True | 4/4 | learned_eight_x |
| six_x | 1 | 2 | True | 3 | 180 | True | 4/4 | learned_six_x |
| quadruple_plus_two | 1 | 2 | True | 3 | 110 | True | 4/4 | learned_quadruple_plus_two |
| quadruple_plus_one | 1 | 2 | True | 3 | 104 | True | 4/4 | learned_quadruple_plus_one |
| five_x | 1 | 2 | True | 3 | 120 | True | 4/4 | learned_five_x |
| double_plus_five | 1 | 2 | True | 3 | 237 | True | 4/4 | learned_double_plus_five |
| double_plus_three | 1 | 2 | True | 3 | 41 | True | 4/4 | learned_double_plus_three |
| four_x | 1 | 2 | True | 3 | 72 | True | 4/4 | learned_four_x |
| triple_plus_one | 1 | 2 | True | 2 | 38 | True | 4/4 | learned_triple_plus_one |

### Learned whole-root procedures

| Name | Task | Used previous library | AST |
|---|---|---:|---|
| learned_double_plus_one | double_plus_one | False | `('call', 'S', [('call', 'add', [('var', 'a'), ('var', 'a')])])` |
| learned_triple | triple | False | `('call', 'add', [('var', 'a'), ('call', 'add', [('var', 'a'), ('var', 'a')])])` |
| learned_double | double | False | `('call', 'add', [('var', 'a'), ('var', 'a')])` |
| learned_shift4 | shift4 | False | `('call', 'S', [('call', 'S', [('call', 'S', [('call', 'S', [('var', 'a')])])])])` |
| learned_shift3 | shift3 | False | `('call', 'S', [('call', 'S', [('call', 'S', [('var', 'a')])])])` |
| learned_shift2 | shift2 | False | `('call', 'S', [('call', 'S', [('var', 'a')])])` |
| learned_five_x_plus_one | five_x_plus_one | True | `('call', 'add', [('call', 'learned_double_plus_one', [('var', 'a')]), ('call', 'learned_triple', [('var', 'a')])])` |
| learned_eight_x | eight_x | True | `('call', 'add', [('call', 'learned_double', [('var', 'a')]), ('call', 'add', [('call', 'learned_triple', [('var', 'a')]), ('call', 'learned_triple', [('var', 'a')])])])` |
| learned_six_x | six_x | True | `('call', 'add', [('call', 'learned_triple', [('var', 'a')]), ('call', 'learned_triple', [('var', 'a')])])` |
| learned_quadruple_plus_two | quadruple_plus_two | True | `('call', 'add', [('call', 'learned_double_plus_one', [('var', 'a')]), ('call', 'learned_double_plus_one', [('var', 'a')])])` |
| learned_quadruple_plus_one | quadruple_plus_one | True | `('call', 'add', [('call', 'learned_double', [('var', 'a')]), ('call', 'learned_double_plus_one', [('var', 'a')])])` |
| learned_five_x | five_x | True | `('call', 'add', [('call', 'learned_double', [('var', 'a')]), ('call', 'learned_triple', [('var', 'a')])])` |
| learned_double_plus_five | double_plus_five | True | `('call', 'add', [('call', 'learned_shift2', [('var', 'a')]), ('call', 'learned_shift3', [('var', 'a')])])` |
| learned_double_plus_three | double_plus_three | True | `('call', 'S', [('call', 'S', [('call', 'learned_double_plus_one', [('var', 'a')])])])` |
| learned_four_x | four_x | True | `('call', 'add', [('var', 'a'), ('call', 'learned_triple', [('var', 'a')])])` |
| learned_triple_plus_one | triple_plus_one | True | `('call', 'S', [('call', 'learned_triple', [('var', 'a')])])` |

## Arm: random_1

- Order: `double_plus_three → five_x_plus_one → quadruple_plus_two → triple → six_x → double_plus_one → eight_x → shift2 → quadruple_plus_one → four_x → five_x → shift3 → shift4 → triple_plus_one → double → double_plus_five`.
- Initial failed: `['double_plus_three', 'five_x_plus_one', 'quadruple_plus_two']`.
- Recovered: `['double_plus_three', 'five_x_plus_one', 'quadruple_plus_two']`.
- Still failed: `[]`.
- Recovery sweeps: `1`; stop reason: `all_pending_resolved`; retry attempts: `3`.
- Cost: initial 2116 nodes / 0.4071s; recovery 101 nodes / 0.0782s; total 2217 nodes.
- Library persistence: `True`.

| Pos | Task | Initial | Recovered | Final | Attempts | Init nodes | Retry nodes | Total nodes | Lib used final | Holdout | Entry | Final AST |
|---:|---|---:|---:|---:|---:|---:|---:|---:|---|---:|---|---|
| 1 | double_plus_three | False | True | True | 2 | 308 | 41 | 349 | True | 4/4 | learned_double_plus_three | `('call', 'S', [('call', 'S', [('call', 'learned_double_plus_one', [('var', 'a')])])])` |
| 2 | five_x_plus_one | False | True | True | 2 | 308 | 28 | 336 | True | 4/4 | learned_five_x_plus_one | `('call', 'S', [('call', 'learned_five_x', [('var', 'a')])])` |
| 3 | quadruple_plus_two | False | True | True | 2 | 308 | 32 | 340 | True | 4/4 | learned_quadruple_plus_two | `('call', 'S', [('call', 'learned_quadruple_plus_one', [('var', 'a')])])` |
| 4 | triple | True | False | True | 1 | 137 | 0 | 137 | False | 4/4 | learned_triple | `('call', 'add', [('var', 'a'), ('call', 'add', [('var', 'a'), ('var', 'a')])])` |
| 5 | six_x | True | False | True | 1 | 40 | 0 | 40 | True | 4/4 | learned_six_x | `('call', 'add', [('call', 'learned_triple', [('var', 'a')]), ('call', 'learned_triple', [('var', 'a')])])` |
| 6 | double_plus_one | True | False | True | 1 | 61 | 0 | 61 | False | 4/4 | learned_double_plus_one | `('call', 'S', [('call', 'add', [('var', 'a'), ('var', 'a')])])` |
| 7 | eight_x | True | False | True | 1 | 391 | 0 | 391 | True | 4/4 | learned_eight_x | `('call', 'add', [('var', 'a'), ('call', 'add', [('var', 'a'), ('call', 'learned_six_x', [('var', 'a')])])])` |
| 8 | shift2 | True | False | True | 1 | 17 | 0 | 17 | False | 4/4 | learned_shift2 | `('call', 'S', [('call', 'S', [('var', 'a')])])` |
| 9 | quadruple_plus_one | True | False | True | 1 | 126 | 0 | 126 | True | 4/4 | learned_quadruple_plus_one | `('call', 'S', [('call', 'add', [('var', 'a'), ('call', 'learned_triple', [('var', 'a')])])])` |
| 10 | four_x | True | False | True | 1 | 40 | 0 | 40 | True | 4/4 | learned_four_x | `('call', 'add', [('var', 'a'), ('call', 'learned_triple', [('var', 'a')])])` |
| 11 | five_x | True | False | True | 1 | 40 | 0 | 40 | True | 4/4 | learned_five_x | `('call', 'add', [('var', 'a'), ('call', 'learned_four_x', [('var', 'a')])])` |
| 12 | shift3 | True | False | True | 1 | 22 | 0 | 22 | True | 4/4 | learned_shift3 | `('call', 'S', [('call', 'learned_shift2', [('var', 'a')])])` |
| 13 | shift4 | True | False | True | 1 | 24 | 0 | 24 | True | 4/4 | learned_shift4 | `('call', 'S', [('call', 'learned_shift3', [('var', 'a')])])` |
| 14 | triple_plus_one | True | False | True | 1 | 28 | 0 | 28 | True | 4/4 | learned_triple_plus_one | `('call', 'S', [('call', 'learned_triple', [('var', 'a')])])` |
| 15 | double | True | False | True | 1 | 46 | 0 | 46 | False | 4/4 | learned_double | `('call', 'add', [('var', 'a'), ('var', 'a')])` |
| 16 | double_plus_five | True | False | True | 1 | 220 | 0 | 220 | True | 4/4 | learned_double_plus_five | `('call', 'add', [('call', 'learned_shift2', [('var', 'a')]), ('call', 'learned_shift3', [('var', 'a')])])` |

### Recovery attempt trace

| Task | Sweep | Attempt | Found | Size | Nodes | Lib used | Holdout | Entry |
|---|---:|---:|---:|---:|---:|---|---:|---|
| double_plus_three | 1 | 2 | True | 3 | 41 | True | 4/4 | learned_double_plus_three |
| five_x_plus_one | 1 | 2 | True | 2 | 28 | True | 4/4 | learned_five_x_plus_one |
| quadruple_plus_two | 1 | 2 | True | 2 | 32 | True | 4/4 | learned_quadruple_plus_two |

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
| learned_double_plus_three | double_plus_three | True | `('call', 'S', [('call', 'S', [('call', 'learned_double_plus_one', [('var', 'a')])])])` |
| learned_five_x_plus_one | five_x_plus_one | True | `('call', 'S', [('call', 'learned_five_x', [('var', 'a')])])` |
| learned_quadruple_plus_two | quadruple_plus_two | True | `('call', 'S', [('call', 'learned_quadruple_plus_one', [('var', 'a')])])` |

## Arm: random_2

- Order: `quadruple_plus_one → five_x → five_x_plus_one → shift3 → double_plus_one → double → six_x → triple_plus_one → eight_x → shift2 → shift4 → double_plus_three → four_x → double_plus_five → quadruple_plus_two → triple`.
- Initial failed: `['quadruple_plus_one', 'five_x', 'five_x_plus_one']`.
- Recovered: `['quadruple_plus_one', 'five_x', 'five_x_plus_one']`.
- Still failed: `[]`.
- Recovery sweeps: `1`; stop reason: `all_pending_resolved`; retry attempts: `3`.
- Cost: initial 2056 nodes / 0.2796s; recovery 120 nodes / 0.1455s; total 2176 nodes.
- Library persistence: `True`.

| Pos | Task | Initial | Recovered | Final | Attempts | Init nodes | Retry nodes | Total nodes | Lib used final | Holdout | Entry | Final AST |
|---:|---|---:|---:|---:|---:|---:|---:|---:|---|---:|---|---|
| 1 | quadruple_plus_one | False | True | True | 2 | 308 | 27 | 335 | True | 4/4 | learned_quadruple_plus_one | `('call', 'S', [('call', 'learned_four_x', [('var', 'a')])])` |
| 2 | five_x | False | True | True | 2 | 308 | 64 | 372 | True | 4/4 | learned_five_x | `('call', 'add', [('var', 'a'), ('call', 'learned_four_x', [('var', 'a')])])` |
| 3 | five_x_plus_one | False | True | True | 2 | 308 | 29 | 337 | True | 4/4 | learned_five_x_plus_one | `('call', 'S', [('call', 'learned_five_x', [('var', 'a')])])` |
| 4 | shift3 | True | False | True | 1 | 29 | 0 | 29 | False | 4/4 | learned_shift3 | `('call', 'S', [('call', 'S', [('call', 'S', [('var', 'a')])])])` |
| 5 | double_plus_one | True | False | True | 1 | 46 | 0 | 46 | False | 4/4 | learned_double_plus_one | `('call', 'S', [('call', 'add', [('var', 'a'), ('var', 'a')])])` |
| 6 | double | True | False | True | 1 | 19 | 0 | 19 | False | 4/4 | learned_double | `('call', 'add', [('var', 'a'), ('var', 'a')])` |
| 7 | six_x | True | False | True | 1 | 642 | 0 | 642 | True | 4/4 | learned_six_x | `('call', 'add', [('call', 'learned_double', [('var', 'a')]), ('call', 'add', [('call', 'learned_double', [('var', 'a')]), ('call', 'learned_double', [('var', 'a')])])])` |
| 8 | triple_plus_one | True | False | True | 1 | 30 | 0 | 30 | True | 4/4 | learned_triple_plus_one | `('call', 'add', [('var', 'a'), ('call', 'learned_double_plus_one', [('var', 'a')])])` |
| 9 | eight_x | True | False | True | 1 | 71 | 0 | 71 | True | 4/4 | learned_eight_x | `('call', 'add', [('call', 'learned_double', [('var', 'a')]), ('call', 'learned_six_x', [('var', 'a')])])` |
| 10 | shift2 | True | False | True | 1 | 21 | 0 | 21 | False | 4/4 | learned_shift2 | `('call', 'S', [('call', 'S', [('var', 'a')])])` |
| 11 | shift4 | True | False | True | 1 | 20 | 0 | 20 | True | 4/4 | learned_shift4 | `('call', 'S', [('call', 'learned_shift3', [('var', 'a')])])` |
| 12 | double_plus_three | True | False | True | 1 | 30 | 0 | 30 | True | 4/4 | learned_double_plus_three | `('call', 'S', [('call', 'S', [('call', 'learned_double_plus_one', [('var', 'a')])])])` |
| 13 | four_x | True | False | True | 1 | 96 | 0 | 96 | True | 4/4 | learned_four_x | `('call', 'add', [('call', 'learned_double', [('var', 'a')]), ('call', 'learned_double', [('var', 'a')])])` |
| 14 | double_plus_five | True | False | True | 1 | 35 | 0 | 35 | True | 4/4 | learned_double_plus_five | `('call', 'S', [('call', 'S', [('call', 'learned_double_plus_three', [('var', 'a')])])])` |
| 15 | quadruple_plus_two | True | False | True | 1 | 40 | 0 | 40 | True | 4/4 | learned_quadruple_plus_two | `('call', 'S', [('call', 'S', [('call', 'learned_four_x', [('var', 'a')])])])` |
| 16 | triple | True | False | True | 1 | 53 | 0 | 53 | True | 4/4 | learned_triple | `('call', 'add', [('var', 'a'), ('call', 'learned_double', [('var', 'a')])])` |

### Recovery attempt trace

| Task | Sweep | Attempt | Found | Size | Nodes | Lib used | Holdout | Entry |
|---|---:|---:|---:|---:|---:|---|---:|---|
| quadruple_plus_one | 1 | 2 | True | 2 | 27 | True | 4/4 | learned_quadruple_plus_one |
| five_x | 1 | 2 | True | 3 | 64 | True | 4/4 | learned_five_x |
| five_x_plus_one | 1 | 2 | True | 2 | 29 | True | 4/4 | learned_five_x_plus_one |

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
| learned_quadruple_plus_one | quadruple_plus_one | True | `('call', 'S', [('call', 'learned_four_x', [('var', 'a')])])` |
| learned_five_x | five_x | True | `('call', 'add', [('var', 'a'), ('call', 'learned_four_x', [('var', 'a')])])` |
| learned_five_x_plus_one | five_x_plus_one | True | `('call', 'S', [('call', 'learned_five_x', [('var', 'a')])])` |

## Arm: random_3

- Order: `shift3 → five_x → four_x → quadruple_plus_one → double_plus_one → shift2 → double → double_plus_five → shift4 → eight_x → six_x → double_plus_three → triple → five_x_plus_one → triple_plus_one → quadruple_plus_two`.
- Initial failed: `['five_x', 'four_x', 'quadruple_plus_one', 'eight_x']`.
- Recovered: `['five_x', 'four_x', 'quadruple_plus_one', 'eight_x']`.
- Still failed: `[]`.
- Recovery sweeps: `1`; stop reason: `all_pending_resolved`; retry attempts: `4`.
- Cost: initial 6448 nodes / 0.8179s; recovery 373 nodes / 0.0931s; total 6821 nodes.
- Library persistence: `True`.

| Pos | Task | Initial | Recovered | Final | Attempts | Init nodes | Retry nodes | Total nodes | Lib used final | Holdout | Entry | Final AST |
|---:|---|---:|---:|---:|---:|---:|---:|---:|---|---:|---|---|
| 1 | shift3 | True | False | True | 1 | 29 | 0 | 29 | False | 4/4 | learned_shift3 | `('call', 'S', [('call', 'S', [('call', 'S', [('var', 'a')])])])` |
| 2 | five_x | False | True | True | 2 | 525 | 127 | 652 | True | 4/4 | learned_five_x | `('call', 'add', [('call', 'learned_double', [('var', 'a')]), ('call', 'learned_triple', [('var', 'a')])])` |
| 3 | four_x | False | True | True | 2 | 525 | 67 | 592 | True | 4/4 | learned_four_x | `('call', 'add', [('var', 'a'), ('call', 'learned_triple', [('var', 'a')])])` |
| 4 | quadruple_plus_one | False | True | True | 2 | 525 | 29 | 554 | True | 4/4 | learned_quadruple_plus_one | `('call', 'S', [('call', 'learned_four_x', [('var', 'a')])])` |
| 5 | double_plus_one | True | False | True | 1 | 46 | 0 | 46 | False | 4/4 | learned_double_plus_one | `('call', 'S', [('call', 'add', [('var', 'a'), ('var', 'a')])])` |
| 6 | shift2 | True | False | True | 1 | 13 | 0 | 13 | False | 4/4 | learned_shift2 | `('call', 'S', [('call', 'S', [('var', 'a')])])` |
| 7 | double | True | False | True | 1 | 22 | 0 | 22 | False | 4/4 | learned_double | `('call', 'add', [('var', 'a'), ('var', 'a')])` |
| 8 | double_plus_five | True | False | True | 1 | 80 | 0 | 80 | True | 4/4 | learned_double_plus_five | `('call', 'add', [('call', 'learned_shift2', [('var', 'a')]), ('call', 'learned_shift3', [('var', 'a')])])` |
| 9 | shift4 | True | False | True | 1 | 18 | 0 | 18 | True | 4/4 | learned_shift4 | `('call', 'S', [('call', 'learned_shift3', [('var', 'a')])])` |
| 10 | eight_x | False | True | True | 2 | 3050 | 150 | 3200 | True | 4/4 | learned_eight_x | `('call', 'add', [('call', 'learned_double', [('var', 'a')]), ('call', 'learned_six_x', [('var', 'a')])])` |
| 11 | six_x | True | False | True | 1 | 1245 | 0 | 1245 | True | 4/4 | learned_six_x | `('call', 'add', [('call', 'learned_double', [('var', 'a')]), ('call', 'add', [('call', 'learned_double', [('var', 'a')]), ('call', 'learned_double', [('var', 'a')])])])` |
| 12 | double_plus_three | True | False | True | 1 | 29 | 0 | 29 | True | 4/4 | learned_double_plus_three | `('call', 'S', [('call', 'S', [('call', 'learned_double_plus_one', [('var', 'a')])])])` |
| 13 | triple | True | False | True | 1 | 41 | 0 | 41 | True | 4/4 | learned_triple | `('call', 'add', [('var', 'a'), ('call', 'learned_double', [('var', 'a')])])` |
| 14 | five_x_plus_one | True | False | True | 1 | 130 | 0 | 130 | True | 4/4 | learned_five_x_plus_one | `('call', 'add', [('call', 'learned_double_plus_one', [('var', 'a')]), ('call', 'learned_triple', [('var', 'a')])])` |
| 15 | triple_plus_one | True | False | True | 1 | 28 | 0 | 28 | True | 4/4 | learned_triple_plus_one | `('call', 'S', [('call', 'learned_triple', [('var', 'a')])])` |
| 16 | quadruple_plus_two | True | False | True | 1 | 142 | 0 | 142 | True | 4/4 | learned_quadruple_plus_two | `('call', 'add', [('call', 'learned_double_plus_one', [('var', 'a')]), ('call', 'learned_double_plus_one', [('var', 'a')])])` |

### Recovery attempt trace

| Task | Sweep | Attempt | Found | Size | Nodes | Lib used | Holdout | Entry |
|---|---:|---:|---:|---:|---:|---|---:|---|
| five_x | 1 | 2 | True | 3 | 127 | True | 4/4 | learned_five_x |
| four_x | 1 | 2 | True | 3 | 67 | True | 4/4 | learned_four_x |
| quadruple_plus_one | 1 | 2 | True | 2 | 29 | True | 4/4 | learned_quadruple_plus_one |
| eight_x | 1 | 2 | True | 3 | 150 | True | 4/4 | learned_eight_x |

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
| learned_five_x | five_x | True | `('call', 'add', [('call', 'learned_double', [('var', 'a')]), ('call', 'learned_triple', [('var', 'a')])])` |
| learned_four_x | four_x | True | `('call', 'add', [('var', 'a'), ('call', 'learned_triple', [('var', 'a')])])` |
| learned_quadruple_plus_one | quadruple_plus_one | True | `('call', 'S', [('call', 'learned_four_x', [('var', 'a')])])` |
| learned_eight_x | eight_x | True | `('call', 'add', [('call', 'learned_double', [('var', 'a')]), ('call', 'learned_six_x', [('var', 'a')])])` |

## Arm: random_4

- Order: `triple_plus_one → quadruple_plus_one → triple → quadruple_plus_two → shift2 → double_plus_three → double_plus_one → five_x → double_plus_five → six_x → five_x_plus_one → double → eight_x → shift4 → shift3 → four_x`.
- Initial failed: `['triple_plus_one', 'quadruple_plus_one']`.
- Recovered: `['triple_plus_one', 'quadruple_plus_one']`.
- Still failed: `[]`.
- Recovery sweeps: `1`; stop reason: `all_pending_resolved`; retry attempts: `2`.
- Cost: initial 2084 nodes / 0.4702s; recovery 67 nodes / 0.0239s; total 2151 nodes.
- Library persistence: `True`.

| Pos | Task | Initial | Recovered | Final | Attempts | Init nodes | Retry nodes | Total nodes | Lib used final | Holdout | Entry | Final AST |
|---:|---|---:|---:|---:|---:|---:|---:|---:|---|---:|---|---|
| 1 | triple_plus_one | False | True | True | 2 | 308 | 36 | 344 | True | 4/4 | learned_triple_plus_one | `('call', 'S', [('call', 'learned_triple', [('var', 'a')])])` |
| 2 | quadruple_plus_one | False | True | True | 2 | 308 | 31 | 339 | True | 4/4 | learned_quadruple_plus_one | `('call', 'S', [('call', 'learned_four_x', [('var', 'a')])])` |
| 3 | triple | True | False | True | 1 | 137 | 0 | 137 | False | 4/4 | learned_triple | `('call', 'add', [('var', 'a'), ('call', 'add', [('var', 'a'), ('var', 'a')])])` |
| 4 | quadruple_plus_two | True | False | True | 1 | 130 | 0 | 130 | True | 4/4 | learned_quadruple_plus_two | `('call', 'S', [('call', 'S', [('call', 'add', [('var', 'a'), ('call', 'learned_triple', [('var', 'a')])])])])` |
| 5 | shift2 | True | False | True | 1 | 13 | 0 | 13 | False | 4/4 | learned_shift2 | `('call', 'S', [('call', 'S', [('var', 'a')])])` |
| 6 | double_plus_three | True | False | True | 1 | 83 | 0 | 83 | True | 4/4 | learned_double_plus_three | `('call', 'S', [('call', 'add', [('var', 'a'), ('call', 'learned_shift2', [('var', 'a')])])])` |
| 7 | double_plus_one | True | False | True | 1 | 97 | 0 | 97 | False | 4/4 | learned_double_plus_one | `('call', 'S', [('call', 'add', [('var', 'a'), ('var', 'a')])])` |
| 8 | five_x | True | False | True | 1 | 630 | 0 | 630 | True | 4/4 | learned_five_x | `('call', 'add', [('var', 'a'), ('call', 'add', [('var', 'a'), ('call', 'learned_triple', [('var', 'a')])])])` |
| 9 | double_plus_five | True | False | True | 1 | 26 | 0 | 26 | True | 4/4 | learned_double_plus_five | `('call', 'S', [('call', 'S', [('call', 'learned_double_plus_three', [('var', 'a')])])])` |
| 10 | six_x | True | False | True | 1 | 41 | 0 | 41 | True | 4/4 | learned_six_x | `('call', 'add', [('var', 'a'), ('call', 'learned_five_x', [('var', 'a')])])` |
| 11 | five_x_plus_one | True | False | True | 1 | 20 | 0 | 20 | True | 4/4 | learned_five_x_plus_one | `('call', 'S', [('call', 'learned_five_x', [('var', 'a')])])` |
| 12 | double | True | False | True | 1 | 40 | 0 | 40 | False | 4/4 | learned_double | `('call', 'add', [('var', 'a'), ('var', 'a')])` |
| 13 | eight_x | True | False | True | 1 | 111 | 0 | 111 | True | 4/4 | learned_eight_x | `('call', 'add', [('call', 'learned_double', [('var', 'a')]), ('call', 'learned_six_x', [('var', 'a')])])` |
| 14 | shift4 | True | False | True | 1 | 43 | 0 | 43 | True | 4/4 | learned_shift4 | `('call', 'S', [('call', 'S', [('call', 'learned_shift2', [('var', 'a')])])])` |
| 15 | shift3 | True | False | True | 1 | 29 | 0 | 29 | True | 4/4 | learned_shift3 | `('call', 'S', [('call', 'learned_shift2', [('var', 'a')])])` |
| 16 | four_x | True | False | True | 1 | 68 | 0 | 68 | True | 4/4 | learned_four_x | `('call', 'add', [('var', 'a'), ('call', 'learned_triple', [('var', 'a')])])` |

### Recovery attempt trace

| Task | Sweep | Attempt | Found | Size | Nodes | Lib used | Holdout | Entry |
|---|---:|---:|---:|---:|---:|---|---:|---|
| triple_plus_one | 1 | 2 | True | 2 | 36 | True | 4/4 | learned_triple_plus_one |
| quadruple_plus_one | 1 | 2 | True | 2 | 31 | True | 4/4 | learned_quadruple_plus_one |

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
| learned_triple_plus_one | triple_plus_one | True | `('call', 'S', [('call', 'learned_triple', [('var', 'a')])])` |
| learned_quadruple_plus_one | quadruple_plus_one | True | `('call', 'S', [('call', 'learned_four_x', [('var', 'a')])])` |

## Arm: random_5

- Order: `triple_plus_one → shift3 → double_plus_five → five_x → four_x → six_x → shift4 → eight_x → quadruple_plus_two → triple → double_plus_three → double → shift2 → double_plus_one → quadruple_plus_one → five_x_plus_one`.
- Initial failed: `['triple_plus_one', 'five_x', 'four_x', 'six_x', 'eight_x', 'quadruple_plus_two']`.
- Recovered: `['triple_plus_one', 'five_x', 'four_x', 'six_x', 'eight_x', 'quadruple_plus_two']`.
- Still failed: `[]`.
- Recovery sweeps: `1`; stop reason: `all_pending_resolved`; retry attempts: `6`.
- Cost: initial 5987 nodes / 0.9336s; recovery 444 nodes / 0.1155s; total 6431 nodes.
- Library persistence: `True`.

| Pos | Task | Initial | Recovered | Final | Attempts | Init nodes | Retry nodes | Total nodes | Lib used final | Holdout | Entry | Final AST |
|---:|---|---:|---:|---:|---:|---:|---:|---:|---|---:|---|---|
| 1 | triple_plus_one | False | True | True | 2 | 308 | 28 | 336 | True | 4/4 | learned_triple_plus_one | `('call', 'S', [('call', 'learned_triple', [('var', 'a')])])` |
| 2 | shift3 | True | False | True | 1 | 29 | 0 | 29 | False | 4/4 | learned_shift3 | `('call', 'S', [('call', 'S', [('call', 'S', [('var', 'a')])])])` |
| 3 | double_plus_five | True | False | True | 1 | 130 | 0 | 130 | True | 4/4 | learned_double_plus_five | `('call', 'S', [('call', 'S', [('call', 'add', [('var', 'a'), ('call', 'learned_shift3', [('var', 'a')])])])])` |
| 4 | five_x | False | True | True | 2 | 822 | 119 | 941 | True | 4/4 | learned_five_x | `('call', 'add', [('call', 'learned_double', [('var', 'a')]), ('call', 'learned_triple', [('var', 'a')])])` |
| 5 | four_x | False | True | True | 2 | 822 | 63 | 885 | True | 4/4 | learned_four_x | `('call', 'add', [('var', 'a'), ('call', 'learned_triple', [('var', 'a')])])` |
| 6 | six_x | False | True | True | 2 | 822 | 60 | 882 | True | 4/4 | learned_six_x | `('call', 'add', [('var', 'a'), ('call', 'learned_five_x', [('var', 'a')])])` |
| 7 | shift4 | True | False | True | 1 | 12 | 0 | 12 | True | 4/4 | learned_shift4 | `('call', 'S', [('call', 'learned_shift3', [('var', 'a')])])` |
| 8 | eight_x | False | True | True | 2 | 1211 | 142 | 1353 | True | 4/4 | learned_eight_x | `('call', 'add', [('call', 'learned_double', [('var', 'a')]), ('call', 'learned_six_x', [('var', 'a')])])` |
| 9 | quadruple_plus_two | False | True | True | 2 | 1211 | 32 | 1243 | True | 4/4 | learned_quadruple_plus_two | `('call', 'S', [('call', 'learned_quadruple_plus_one', [('var', 'a')])])` |
| 10 | triple | True | False | True | 1 | 386 | 0 | 386 | False | 4/4 | learned_triple | `('call', 'add', [('var', 'a'), ('call', 'add', [('var', 'a'), ('var', 'a')])])` |
| 11 | double_plus_three | True | False | True | 1 | 30 | 0 | 30 | True | 4/4 | learned_double_plus_three | `('call', 'add', [('var', 'a'), ('call', 'learned_shift3', [('var', 'a')])])` |
| 12 | double | True | False | True | 1 | 28 | 0 | 28 | False | 4/4 | learned_double | `('call', 'add', [('var', 'a'), ('var', 'a')])` |
| 13 | shift2 | True | False | True | 1 | 21 | 0 | 21 | False | 4/4 | learned_shift2 | `('call', 'S', [('call', 'S', [('var', 'a')])])` |
| 14 | double_plus_one | True | False | True | 1 | 16 | 0 | 16 | True | 4/4 | learned_double_plus_one | `('call', 'S', [('call', 'learned_double', [('var', 'a')])])` |
| 15 | quadruple_plus_one | True | False | True | 1 | 91 | 0 | 91 | True | 4/4 | learned_quadruple_plus_one | `('call', 'add', [('call', 'learned_double', [('var', 'a')]), ('call', 'learned_double_plus_one', [('var', 'a')])])` |
| 16 | five_x_plus_one | True | False | True | 1 | 48 | 0 | 48 | True | 4/4 | learned_five_x_plus_one | `('call', 'add', [('var', 'a'), ('call', 'learned_quadruple_plus_one', [('var', 'a')])])` |

### Recovery attempt trace

| Task | Sweep | Attempt | Found | Size | Nodes | Lib used | Holdout | Entry |
|---|---:|---:|---:|---:|---:|---|---:|---|
| triple_plus_one | 1 | 2 | True | 2 | 28 | True | 4/4 | learned_triple_plus_one |
| five_x | 1 | 2 | True | 3 | 119 | True | 4/4 | learned_five_x |
| four_x | 1 | 2 | True | 3 | 63 | True | 4/4 | learned_four_x |
| six_x | 1 | 2 | True | 3 | 60 | True | 4/4 | learned_six_x |
| eight_x | 1 | 2 | True | 3 | 142 | True | 4/4 | learned_eight_x |
| quadruple_plus_two | 1 | 2 | True | 2 | 32 | True | 4/4 | learned_quadruple_plus_two |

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
| learned_triple_plus_one | triple_plus_one | True | `('call', 'S', [('call', 'learned_triple', [('var', 'a')])])` |
| learned_five_x | five_x | True | `('call', 'add', [('call', 'learned_double', [('var', 'a')]), ('call', 'learned_triple', [('var', 'a')])])` |
| learned_four_x | four_x | True | `('call', 'add', [('var', 'a'), ('call', 'learned_triple', [('var', 'a')])])` |
| learned_six_x | six_x | True | `('call', 'add', [('var', 'a'), ('call', 'learned_five_x', [('var', 'a')])])` |
| learned_eight_x | eight_x | True | `('call', 'add', [('call', 'learned_double', [('var', 'a')]), ('call', 'learned_six_x', [('var', 'a')])])` |
| learned_quadruple_plus_two | quadruple_plus_two | True | `('call', 'S', [('call', 'learned_quadruple_plus_one', [('var', 'a')])])` |

## Scope note

Phase 1 reproduces the NEXUS-122 fixed-order acquisition pass. Phase 2 retries only failed tasks, in original order, after the accumulated library changes, until pending tasks are resolved or a sweep adds no new procedure. Holdout examples are scoring-only and never decide retries. No grammar expansion, no size-limit increase, no new procedures beyond verified whole-root library entries, no neural weights and no external LLM. This is a bounded synthetic experiment; it does not demonstrate autonomous prerequisite discovery or semantic analogy, and promotion remains NONE.

