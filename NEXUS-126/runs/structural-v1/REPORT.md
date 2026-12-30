# NEXUS-126 — DIAGNOSTIC

Production promotion — none.
Structural Competency Utility with frozen HRL Frontier reachability over evidence graphs; no Python utility ranking, no path-length answer encoding, no Python fallback choice, no neural weight updates, no external LLM.
Teacher calls — 0; neural training updates — 0.

## HRL Frontier integration

- Engine: `nexus039_frontier_core.FrozenFrontierEngine`; device: `cuda`; frozen: `True`; new parameters: `0`; weight updates: `0`.
- Frontier calls total: `900`; graph capacity: `16`.
- Decision: Python supplies observable structural evidence edges (which candidate has which public evidence item); frozen HRL Frontier predicts reachability for every candidate/evidence pair; the candidate with the largest number of HRL-predicted reachable evidence items is selected. Ties and zero reachable evidence produce no selection and no Python fallback.

## Structural evidence cost

- Baseline behavior count: `0`; cache misses: `3`; cache hits: `6`; expressions evaluated: `1088`; probe evaluations: `5440`; VM steps: `477375`; seconds: `0.7065`.
- Space max size: `4`; public probe inputs: `[0, 1, 2, 3, 4]`.
- Shared costs are reported separately; total arm nodes below include baseline, hypothesis tests, retry, ablation and transfer but not the shared structural-enumeration VM steps.

## Seed competencies

Seed library entries: `3`; nodes: `48`; persistence: `True`.

## Summary

| Case | Arm | Valid h | Evidence universe | HRL reachable counts | Status | Selected h | Utility | Transfer | Total nodes | Persistence |
|---|---|---:|---:|---|---|---:|---:|---|---:|---|
| unique_fourteen_x | B | 1 | 12 | [12] | HRL_SELECTED_AND_SOLVED | learned_unique_fourteen_x_B_aux | True | 2/3 | 28719 | True |
| unique_fourteen_x | C | 1 | 2 | [2] | HRL_SELECTED_AND_SOLVED | learned_unique_fourteen_x_C_aux | True | 2/3 | 28719 | True |
| unique_fourteen_x | D | 1 | 14 | [14] | HRL_SELECTED_AND_SOLVED | learned_unique_fourteen_x_D_aux | True | 2/3 | 28719 | True |
| multi_ten_x | B | 3 | 16 | [6, 10, 12] | HRL_SELECTED_AND_SOLVED | learned_multi_ten_x_B_aux | True | 2/3 | 25611 | True |
| multi_ten_x | C | 3 | 6 | [2, 2, 2] | HRL_TIE | — | False | — | 18035 | True |
| multi_ten_x | D | 3 | 22 | [8, 12, 14] | HRL_SELECTED_AND_SOLVED | learned_multi_ten_x_D_aux | True | 2/3 | 25611 | True |
| multi_eleven_x | B | 3 | 16 | [6, 10, 12] | HRL_SELECTED_AND_SOLVED | learned_multi_eleven_x_B_aux | True | 2/3 | 26803 | True |
| multi_eleven_x | C | 3 | 6 | [2, 2, 2] | HRL_TIE | — | False | — | 18939 | True |
| multi_eleven_x | D | 3 | 22 | [8, 12, 14] | HRL_SELECTED_AND_SOLVED | learned_multi_eleven_x_D_aux | True | 2/3 | 26803 | True |
| multi_thirteen_x | B | 2 | 16 | [10, 12] | HRL_SELECTED_AND_SOLVED | learned_multi_thirteen_x_B_aux | True | 2/3 | 27377 | True |
| multi_thirteen_x | C | 2 | 4 | [2, 2] | HRL_TIE | — | False | — | 19803 | True |
| multi_thirteen_x | D | 2 | 20 | [12, 14] | HRL_SELECTED_AND_SOLVED | learned_multi_thirteen_x_D_aux | True | 2/3 | 27377 | True |
| abstain_twenty_x | B | 0 | 0 | — | ABSTAIN_NO_HYPOTHESIS | — | False | — | 21659 | True |
| abstain_twenty_x | C | 0 | 0 | — | ABSTAIN_NO_HYPOTHESIS | — | False | — | 21659 | True |
| abstain_twenty_x | D | 0 | 0 | — | ABSTAIN_NO_HYPOTHESIS | — | False | — | 21659 | True |

## Case: unique_fourteen_x

- Category: `single_valid_h`; target: `fourteen_x`.
- Baseline: found=False, reason=no_expression_within_size_limit, nodes=1211.
- Hypothesis search: tested=12, nodes=19592, enabling=1.

### Structural evidence

| Candidate AST | Probe outputs | Added behaviors | Shrunk-size behaviors | Shortening gain | Cache hit | Expr evaluated | VM steps |
|---|---|---:|---:|---:|---|---:|---:|
| `('call', 'add', [('call', 'learned_triple', [('var', 'a')]), ('call', 'learned_triple', [('var', 'a')])])` | [0, 6, 12, 18, 24] | 12 | 2 | 4 | False | 288 | 155420 |

### Arm B

- Status: `HRL_SELECTED_AND_SOLVED` — HRL Frontier selected evidence-supported intermediate procedure; utility established.
- HRL: status=HRL_SELECTED, reachable_counts=[12], selected_index=0, calls_delta=24.
- Dimensions: `{'execution_valid': True, 'empirical_valid': True, 'cognitive_utility': True, 'transfer': False, 'abstained': False}`.

- Selected h: `learned_unique_fourteen_x_B_aux`; probe outputs: [0, 6, 12, 18, 24]; AST: `('call', 'add', [('call', 'learned_triple', [('var', 'a')]), ('call', 'learned_triple', [('var', 'a')])])`.
- Target retry: found=True, calls_h=True, nodes=848, holdout=4/4.
- Ablation without h: found=False, nodes=1211; utility=True.

Independent fresh transfer:

| Transfer target | Baseline found | With h found | Calls h | Success | Holdout with h |
|---|---:|---:|---:|---:|---:|
| ten_x_plus_one | False | False | False | False | 0/4 |
| twelve_x_plus_one | False | True | True | True | 4/4 |
| twelve_x_plus_two | False | True | True | True | 4/4 |

Persistence: `True`.

### Arm C

- Status: `HRL_SELECTED_AND_SOLVED` — HRL Frontier selected evidence-supported intermediate procedure; utility established.
- HRL: status=HRL_SELECTED, reachable_counts=[2], selected_index=0, calls_delta=4.
- Dimensions: `{'execution_valid': True, 'empirical_valid': True, 'cognitive_utility': True, 'transfer': False, 'abstained': False}`.

- Selected h: `learned_unique_fourteen_x_C_aux`; probe outputs: [0, 6, 12, 18, 24]; AST: `('call', 'add', [('call', 'learned_triple', [('var', 'a')]), ('call', 'learned_triple', [('var', 'a')])])`.
- Target retry: found=True, calls_h=True, nodes=848, holdout=4/4.
- Ablation without h: found=False, nodes=1211; utility=True.

Independent fresh transfer:

| Transfer target | Baseline found | With h found | Calls h | Success | Holdout with h |
|---|---:|---:|---:|---:|---:|
| ten_x_plus_one | False | False | False | False | 0/4 |
| twelve_x_plus_one | False | True | True | True | 4/4 |
| twelve_x_plus_two | False | True | True | True | 4/4 |

Persistence: `True`.

### Arm D

- Status: `HRL_SELECTED_AND_SOLVED` — HRL Frontier selected evidence-supported intermediate procedure; utility established.
- HRL: status=HRL_SELECTED, reachable_counts=[14], selected_index=0, calls_delta=28.
- Dimensions: `{'execution_valid': True, 'empirical_valid': True, 'cognitive_utility': True, 'transfer': False, 'abstained': False}`.

- Selected h: `learned_unique_fourteen_x_D_aux`; probe outputs: [0, 6, 12, 18, 24]; AST: `('call', 'add', [('call', 'learned_triple', [('var', 'a')]), ('call', 'learned_triple', [('var', 'a')])])`.
- Target retry: found=True, calls_h=True, nodes=848, holdout=4/4.
- Ablation without h: found=False, nodes=1211; utility=True.

Independent fresh transfer:

| Transfer target | Baseline found | With h found | Calls h | Success | Holdout with h |
|---|---:|---:|---:|---:|---:|
| ten_x_plus_one | False | False | False | False | 0/4 |
| twelve_x_plus_one | False | True | True | True | 4/4 |
| twelve_x_plus_two | False | True | True | True | 4/4 |

Persistence: `True`.

## Case: multi_ten_x

- Category: `strategic_multiplicity`; target: `ten_x`.
- Baseline: found=False, reason=no_expression_within_size_limit, nodes=1211.
- Hypothesis search: tested=12, nodes=16824, enabling=3.

### Structural evidence

| Candidate AST | Probe outputs | Added behaviors | Shrunk-size behaviors | Shortening gain | Cache hit | Expr evaluated | VM steps |
|---|---|---:|---:|---:|---|---:|---:|
| `('call', 'add', [('var', 'a'), ('call', 'learned_triple', [('var', 'a')])])` | [0, 4, 8, 12, 16] | 6 | 2 | 4 | False | 288 | 118380 |
| `('call', 'add', [('call', 'learned_double', [('var', 'a')]), ('call', 'learned_triple', [('var', 'a')])])` | [0, 5, 10, 15, 20] | 10 | 2 | 4 | False | 288 | 136900 |
| `('call', 'add', [('call', 'learned_triple', [('var', 'a')]), ('call', 'learned_triple', [('var', 'a')])])` | [0, 6, 12, 18, 24] | 12 | 2 | 4 | True | 288 | 155420 |

### Arm B

- Status: `HRL_SELECTED_AND_SOLVED` — HRL Frontier selected evidence-supported intermediate procedure; utility established.
- HRL: status=HRL_SELECTED, reachable_counts=[6, 10, 12], selected_index=2, calls_delta=116.
- Dimensions: `{'execution_valid': True, 'empirical_valid': True, 'cognitive_utility': True, 'transfer': False, 'abstained': False}`.

- Selected h: `learned_multi_ten_x_B_aux`; probe outputs: [0, 6, 12, 18, 24]; AST: `('call', 'add', [('call', 'learned_triple', [('var', 'a')]), ('call', 'learned_triple', [('var', 'a')])])`.
- Target retry: found=True, calls_h=True, nodes=544, holdout=4/4.
- Ablation without h: found=False, nodes=1211; utility=True.

Independent fresh transfer:

| Transfer target | Baseline found | With h found | Calls h | Success | Holdout with h |
|---|---:|---:|---:|---:|---:|
| ten_x_plus_one | False | False | False | False | 0/4 |
| twelve_x_plus_one | False | True | True | True | 4/4 |
| twelve_x_plus_two | False | True | True | True | 4/4 |

Persistence: `True`.

### Arm C

- Status: `HRL_TIE` — HRL Frontier did not yield a unique reachable candidate.
- HRL: status=HRL_TIE, reachable_counts=[2, 2, 2], selected_index=None, calls_delta=48.
- Dimensions: `{'execution_valid': None, 'empirical_valid': False, 'cognitive_utility': False, 'transfer': None, 'abstained': True}`.

Persistence: `True`.

### Arm D

- Status: `HRL_SELECTED_AND_SOLVED` — HRL Frontier selected evidence-supported intermediate procedure; utility established.
- HRL: status=HRL_SELECTED, reachable_counts=[8, 12, 14], selected_index=2, calls_delta=164.
- Dimensions: `{'execution_valid': True, 'empirical_valid': True, 'cognitive_utility': True, 'transfer': False, 'abstained': False}`.

- Selected h: `learned_multi_ten_x_D_aux`; probe outputs: [0, 6, 12, 18, 24]; AST: `('call', 'add', [('call', 'learned_triple', [('var', 'a')]), ('call', 'learned_triple', [('var', 'a')])])`.
- Target retry: found=True, calls_h=True, nodes=544, holdout=4/4.
- Ablation without h: found=False, nodes=1211; utility=True.

Independent fresh transfer:

| Transfer target | Baseline found | With h found | Calls h | Success | Holdout with h |
|---|---:|---:|---:|---:|---:|
| ten_x_plus_one | False | False | False | False | 0/4 |
| twelve_x_plus_one | False | True | True | True | 4/4 |
| twelve_x_plus_two | False | True | True | True | 4/4 |

Persistence: `True`.

## Case: multi_eleven_x

- Category: `strategic_multiplicity`; target: `eleven_x`.
- Baseline: found=False, reason=no_expression_within_size_limit, nodes=1211.
- Hypothesis search: tested=12, nodes=17728, enabling=3.

### Structural evidence

| Candidate AST | Probe outputs | Added behaviors | Shrunk-size behaviors | Shortening gain | Cache hit | Expr evaluated | VM steps |
|---|---|---:|---:|---:|---|---:|---:|
| `('call', 'add', [('var', 'a'), ('call', 'learned_triple', [('var', 'a')])])` | [0, 4, 8, 12, 16] | 6 | 2 | 4 | True | 288 | 118380 |
| `('call', 'add', [('call', 'learned_double', [('var', 'a')]), ('call', 'learned_triple', [('var', 'a')])])` | [0, 5, 10, 15, 20] | 10 | 2 | 4 | True | 288 | 136900 |
| `('call', 'add', [('call', 'learned_triple', [('var', 'a')]), ('call', 'learned_triple', [('var', 'a')])])` | [0, 6, 12, 18, 24] | 12 | 2 | 4 | True | 288 | 155420 |

### Arm B

- Status: `HRL_SELECTED_AND_SOLVED` — HRL Frontier selected evidence-supported intermediate procedure; utility established.
- HRL: status=HRL_SELECTED, reachable_counts=[6, 10, 12], selected_index=2, calls_delta=116.
- Dimensions: `{'execution_valid': True, 'empirical_valid': True, 'cognitive_utility': True, 'transfer': False, 'abstained': False}`.

- Selected h: `learned_multi_eleven_x_B_aux`; probe outputs: [0, 6, 12, 18, 24]; AST: `('call', 'add', [('call', 'learned_triple', [('var', 'a')]), ('call', 'learned_triple', [('var', 'a')])])`.
- Target retry: found=True, calls_h=True, nodes=832, holdout=4/4.
- Ablation without h: found=False, nodes=1211; utility=True.

Independent fresh transfer:

| Transfer target | Baseline found | With h found | Calls h | Success | Holdout with h |
|---|---:|---:|---:|---:|---:|
| ten_x_plus_one | False | False | False | False | 0/4 |
| twelve_x_plus_one | False | True | True | True | 4/4 |
| twelve_x_plus_two | False | True | True | True | 4/4 |

Persistence: `True`.

### Arm C

- Status: `HRL_TIE` — HRL Frontier did not yield a unique reachable candidate.
- HRL: status=HRL_TIE, reachable_counts=[2, 2, 2], selected_index=None, calls_delta=48.
- Dimensions: `{'execution_valid': None, 'empirical_valid': False, 'cognitive_utility': False, 'transfer': None, 'abstained': True}`.

Persistence: `True`.

### Arm D

- Status: `HRL_SELECTED_AND_SOLVED` — HRL Frontier selected evidence-supported intermediate procedure; utility established.
- HRL: status=HRL_SELECTED, reachable_counts=[8, 12, 14], selected_index=2, calls_delta=164.
- Dimensions: `{'execution_valid': True, 'empirical_valid': True, 'cognitive_utility': True, 'transfer': False, 'abstained': False}`.

- Selected h: `learned_multi_eleven_x_D_aux`; probe outputs: [0, 6, 12, 18, 24]; AST: `('call', 'add', [('call', 'learned_triple', [('var', 'a')]), ('call', 'learned_triple', [('var', 'a')])])`.
- Target retry: found=True, calls_h=True, nodes=832, holdout=4/4.
- Ablation without h: found=False, nodes=1211; utility=True.

Independent fresh transfer:

| Transfer target | Baseline found | With h found | Calls h | Success | Holdout with h |
|---|---:|---:|---:|---:|---:|
| ten_x_plus_one | False | False | False | False | 0/4 |
| twelve_x_plus_one | False | True | True | True | 4/4 |
| twelve_x_plus_two | False | True | True | True | 4/4 |

Persistence: `True`.

## Case: multi_thirteen_x

- Category: `strategic_multiplicity`; target: `thirteen_x`.
- Baseline: found=False, reason=no_expression_within_size_limit, nodes=1211.
- Hypothesis search: tested=12, nodes=18592, enabling=2.

### Structural evidence

| Candidate AST | Probe outputs | Added behaviors | Shrunk-size behaviors | Shortening gain | Cache hit | Expr evaluated | VM steps |
|---|---|---:|---:|---:|---|---:|---:|
| `('call', 'add', [('call', 'learned_double', [('var', 'a')]), ('call', 'learned_triple', [('var', 'a')])])` | [0, 5, 10, 15, 20] | 10 | 2 | 4 | True | 288 | 136900 |
| `('call', 'add', [('call', 'learned_triple', [('var', 'a')]), ('call', 'learned_triple', [('var', 'a')])])` | [0, 6, 12, 18, 24] | 12 | 2 | 4 | True | 288 | 155420 |

### Arm B

- Status: `HRL_SELECTED_AND_SOLVED` — HRL Frontier selected evidence-supported intermediate procedure; utility established.
- HRL: status=HRL_SELECTED, reachable_counts=[10, 12], selected_index=1, calls_delta=74.
- Dimensions: `{'execution_valid': True, 'empirical_valid': True, 'cognitive_utility': True, 'transfer': False, 'abstained': False}`.

- Selected h: `learned_multi_thirteen_x_B_aux`; probe outputs: [0, 6, 12, 18, 24]; AST: `('call', 'add', [('call', 'learned_triple', [('var', 'a')]), ('call', 'learned_triple', [('var', 'a')])])`.
- Target retry: found=True, calls_h=True, nodes=542, holdout=4/4.
- Ablation without h: found=False, nodes=1211; utility=True.

Independent fresh transfer:

| Transfer target | Baseline found | With h found | Calls h | Success | Holdout with h |
|---|---:|---:|---:|---:|---:|
| ten_x_plus_one | False | False | False | False | 0/4 |
| twelve_x_plus_one | False | True | True | True | 4/4 |
| twelve_x_plus_two | False | True | True | True | 4/4 |

Persistence: `True`.

### Arm C

- Status: `HRL_TIE` — HRL Frontier did not yield a unique reachable candidate.
- HRL: status=HRL_TIE, reachable_counts=[2, 2], selected_index=None, calls_delta=20.
- Dimensions: `{'execution_valid': None, 'empirical_valid': False, 'cognitive_utility': False, 'transfer': None, 'abstained': True}`.

Persistence: `True`.

### Arm D

- Status: `HRL_SELECTED_AND_SOLVED` — HRL Frontier selected evidence-supported intermediate procedure; utility established.
- HRL: status=HRL_SELECTED, reachable_counts=[12, 14], selected_index=1, calls_delta=94.
- Dimensions: `{'execution_valid': True, 'empirical_valid': True, 'cognitive_utility': True, 'transfer': False, 'abstained': False}`.

- Selected h: `learned_multi_thirteen_x_D_aux`; probe outputs: [0, 6, 12, 18, 24]; AST: `('call', 'add', [('call', 'learned_triple', [('var', 'a')]), ('call', 'learned_triple', [('var', 'a')])])`.
- Target retry: found=True, calls_h=True, nodes=542, holdout=4/4.
- Ablation without h: found=False, nodes=1211; utility=True.

Independent fresh transfer:

| Transfer target | Baseline found | With h found | Calls h | Success | Holdout with h |
|---|---:|---:|---:|---:|---:|
| ten_x_plus_one | False | False | False | False | 0/4 |
| twelve_x_plus_one | False | True | True | True | 4/4 |
| twelve_x_plus_two | False | True | True | True | 4/4 |

Persistence: `True`.

## Case: abstain_twenty_x

- Category: `no_grounded_hypothesis`; target: `twenty_x`.
- Baseline: found=False, reason=no_expression_within_size_limit, nodes=1211.
- Hypothesis search: tested=12, nodes=20448, enabling=0.

### Arm B

- Status: `ABSTAIN_NO_HYPOTHESIS` — no new intermediate procedure enables target within bounds.
- HRL: status=None, reachable_counts=None, selected_index=None, calls_delta=None.
- Dimensions: `{'execution_valid': None, 'empirical_valid': False, 'cognitive_utility': False, 'transfer': None, 'abstained': True}`.

Persistence: `True`.

### Arm C

- Status: `ABSTAIN_NO_HYPOTHESIS` — no new intermediate procedure enables target within bounds.
- HRL: status=None, reachable_counts=None, selected_index=None, calls_delta=None.
- Dimensions: `{'execution_valid': None, 'empirical_valid': False, 'cognitive_utility': False, 'transfer': None, 'abstained': True}`.

Persistence: `True`.

### Arm D

- Status: `ABSTAIN_NO_HYPOTHESIS` — no new intermediate procedure enables target within bounds.
- HRL: status=None, reachable_counts=None, selected_index=None, calls_delta=None.
- Dimensions: `{'execution_valid': None, 'empirical_valid': False, 'cognitive_utility': False, 'transfer': None, 'abstained': True}`.

Persistence: `True`.

## Scope note

Python implements the harness, VM execution and bounded evidence enumeration; it does not rank candidates or encode a candidate ordering in graph path lengths. HRL Frontier predicts reachability over candidate-to-evidence edges; ties or no reachable evidence produce abstention without fallback. Evidence uses public probe inputs only; fresh transfer tasks are never passed to the selector. The intermediate procedure is a bounded macro competency, not a new primitive or semantic analogy; promotion remains NONE.

