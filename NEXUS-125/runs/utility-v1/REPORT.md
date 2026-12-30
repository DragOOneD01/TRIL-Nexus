# NEXUS-125 — DIAGNOSTIC

Production promotion — none.
Competency Utility Selection integrated with frozen HRL Frontier (R7/R006 reachability via nexus039 FrozenFrontierEngine); no neural weight updates, no external LLM.
Teacher calls — 0; neural training updates — 0.

## HRL Frontier integration

- Engine: `nexus039_frontier_core.FrozenFrontierEngine`; device: `cuda`; frozen: `True`; new parameters: `0`; weight updates: `0`.
- Threshold: `[0.5, 0.5]`; unreach: `16`; abstain: `-1`; controller calls: `34`.
- Selection rule: observable utility profiles rank candidate capabilities; the host contract graph encodes the ranking as path lengths; frozen HRL Frontier predicts reachability distances and the minimum reachable candidate is selected. No Python fallback exists if Frontier reports no reachable candidate.

## Seed competencies

Seed library entries: `3`; nodes: `48`; persistence: `True`.

## Cases

| Case | Category | Valid h | HRL selected | Status | Utility | Transfer | HRL distances | Total nodes | Persistence |
|---|---|---:|---|---|---:|---:|---|---:|---|
| unique_fourteen_x | single_valid_h | 1 | learned_unique_fourteen_x_aux | HRL_SELECTED_AND_SOLVED | True | 3/3 | [2] | 28639 | True |
| multi_ten_x | strategic_multiplicity | 3 | learned_multi_ten_x_aux | HRL_SELECTED_AND_SOLVED | True | 2/3 | [2, 3, 4] | 26385 | True |
| multi_eleven_x | strategic_multiplicity | 3 | learned_multi_eleven_x_aux | HRL_SELECTED_AND_SOLVED | True | 2/3 | [2, 3, 4] | 27761 | True |
| multi_thirteen_x | strategic_multiplicity | 2 | learned_multi_thirteen_x_aux | HRL_SELECTED_AND_SOLVED | True | 3/3 | [2, 3] | 27065 | True |
| abstain_twenty_x | no_grounded_hypothesis | 0 | — | ABSTAIN_NO_HYPOTHESIS | False | — | — | 21659 | True |

## Case: unique_fourteen_x

- Category: `single_valid_h`; target: `fourteen_x`.
- Status: `HRL_SELECTED_AND_SOLVED` — HRL Frontier selected an intermediate procedure; utility established.
- Baseline: found=False, reason=no_expression_within_size_limit, nodes=1211.
- Hypothesis search: tested=12, nodes=19592, enabling=1.
- HRL Frontier: `{'ordered_profile_indices': [0], 'candidate_symbols': ['C'], 'goal_symbol': 'J', 'distances': [2], 'unreachable': 16, 'abstain': -1, 'calls_delta': 3, 'pairs': [['C', 'J']], 'graph': {'size': 6, 'root': 'G', 'nodes': ['G', 'C', 'D', 'J', 'I', 'B'], 'edges': [['C', 'D'], ['D', 'J'], ['G', 'B'], ['G', 'C'], ['G', 'D'], ['G', 'I'], ['G', 'J']]}, 'selected_profile_index': 0, 'selected_rank': 0, 'selected_symbol': 'C', 'selected_distance': 2, 'tie': False, 'status': 'HRL_SELECTED'}`.
- Dimensions: `{'execution_valid': True, 'empirical_valid': True, 'cognitive_utility': True, 'transfer': True, 'abstained': False}`.

### Decision-time utility profiles

| Candidate AST | Probe outputs | Est. solve nodes | Complexity | Full AST nodes | Deps | Exec steps | Reuse proxy | Utility key |
|---|---|---:|---:|---:|---:|---:|---:|---|
| `('call', 'add', [('call', 'learned_triple', [('var', 'a')]), ('call', 'learned_triple', [('var', 'a')])])` | [0, 6, 12, 18, 24] | 848 | 3 | 5 | 1 | 885 | 6 | `[848, 3, 5, 1, -6, 885, "('call', 'add', [('call', 'learned_triple', [('var', 'a')]), ('call', 'learned_triple', [('var', 'a')])])"]` |

### HRL-selected intermediate procedure

- Name: `learned_unique_fourteen_x_aux`; size: 3; uses previous library: True; probe outputs: [0, 6, 12, 18, 24].
- AST: `('call', 'add', [('call', 'learned_triple', [('var', 'a')]), ('call', 'learned_triple', [('var', 'a')])])`.

### Target retry and contribution

- Retry: found=True, calls_h=True, nodes=848, holdout=4/4.
- Ablation without h: found=False, nodes=1211.
- Utility: `True`.
- Target AST: `('call', 'add', [('call', 'learned_double', [('var', 'a')]), ('call', 'add', [('call', 'learned_unique_fourteen_x_aux', [('var', 'a')]), ('call', 'learned_unique_fourteen_x_aux', [('var', 'a')])])])`.

### Independent transfer suite

- Transfer solved: `3/3`; all success: `True`; nodes: `5777`.

| Transfer target | Baseline found | With h found | Calls h | Success | Holdout with h |
|---|---:|---:|---:|---:|---:|
| twelve_x | False | True | True | True | 4/4 |
| fifteen_x | False | True | True | True | 4/4 |
| eighteen_x | False | True | True | True | 4/4 |

### Persistence

- `True`.

## Case: multi_ten_x

- Category: `strategic_multiplicity`; target: `ten_x`.
- Status: `HRL_SELECTED_AND_SOLVED` — HRL Frontier selected an intermediate procedure; utility established.
- Baseline: found=False, reason=no_expression_within_size_limit, nodes=1211.
- Hypothesis search: tested=12, nodes=16824, enabling=3.
- HRL Frontier: `{'ordered_profile_indices': [1, 2, 0], 'candidate_symbols': ['A', 'K', 'H'], 'goal_symbol': 'E', 'distances': [2, 3, 4], 'unreachable': 16, 'abstain': -1, 'calls_delta': 12, 'pairs': [['A', 'E'], ['K', 'E'], ['H', 'E']], 'graph': {'size': 8, 'root': 'G', 'nodes': ['G', 'A', 'K', 'H', 'P', 'C', 'M', 'E'], 'edges': [['A', 'P'], ['C', 'P'], ['G', 'A'], ['G', 'C'], ['G', 'E'], ['G', 'H'], ['G', 'K'], ['G', 'M'], ['G', 'P'], ['H', 'M'], ['K', 'C'], ['M', 'C'], ['P', 'E']]}, 'selected_profile_index': 1, 'selected_rank': 0, 'selected_symbol': 'A', 'selected_distance': 2, 'tie': False, 'status': 'HRL_SELECTED'}`.
- Dimensions: `{'execution_valid': True, 'empirical_valid': True, 'cognitive_utility': True, 'transfer': False, 'abstained': False}`.

### Decision-time utility profiles

| Candidate AST | Probe outputs | Est. solve nodes | Complexity | Full AST nodes | Deps | Exec steps | Reuse proxy | Utility key |
|---|---|---:|---:|---:|---:|---:|---:|---|
| `('call', 'add', [('var', 'a'), ('call', 'learned_triple', [('var', 'a')])])` | [0, 4, 8, 12, 16] | 848 | 3 | 4 | 1 | 425 | 6 | `[848, 3, 4, 1, -6, 425, "('call', 'add', [('var', 'a'), ('call', 'learned_triple', [('var', 'a')])])"]` |
| `('call', 'add', [('call', 'learned_double', [('var', 'a')]), ('call', 'learned_triple', [('var', 'a')])])` | [0, 5, 10, 15, 20] | 88 | 3 | 5 | 2 | 655 | 6 | `[88, 3, 5, 2, -6, 655, "('call', 'add', [('call', 'learned_double', [('var', 'a')]), ('call', 'learned_triple', [('var', 'a')])])"]` |
| `('call', 'add', [('call', 'learned_triple', [('var', 'a')]), ('call', 'learned_triple', [('var', 'a')])])` | [0, 6, 12, 18, 24] | 552 | 3 | 5 | 1 | 885 | 6 | `[552, 3, 5, 1, -6, 885, "('call', 'add', [('call', 'learned_triple', [('var', 'a')]), ('call', 'learned_triple', [('var', 'a')])])"]` |

### HRL-selected intermediate procedure

- Name: `learned_multi_ten_x_aux`; size: 3; uses previous library: True; probe outputs: [0, 5, 10, 15, 20].
- AST: `('call', 'add', [('call', 'learned_double', [('var', 'a')]), ('call', 'learned_triple', [('var', 'a')])])`.

### Target retry and contribution

- Retry: found=True, calls_h=True, nodes=70, holdout=4/4.
- Ablation without h: found=False, nodes=1211.
- Utility: `True`.
- Target AST: `('call', 'add', [('call', 'learned_multi_ten_x_aux', [('var', 'a')]), ('call', 'learned_multi_ten_x_aux', [('var', 'a')])])`.

### Independent transfer suite

- Transfer solved: `2/3`; all success: `False`; nodes: `7069`.

| Transfer target | Baseline found | With h found | Calls h | Success | Holdout with h |
|---|---:|---:|---:|---:|---:|
| twelve_x | False | True | True | True | 4/4 |
| fifteen_x | False | True | True | True | 4/4 |
| eighteen_x | False | False | False | False | 0/4 |

### Persistence

- `True`.

## Case: multi_eleven_x

- Category: `strategic_multiplicity`; target: `eleven_x`.
- Status: `HRL_SELECTED_AND_SOLVED` — HRL Frontier selected an intermediate procedure; utility established.
- Baseline: found=False, reason=no_expression_within_size_limit, nodes=1211.
- Hypothesis search: tested=12, nodes=17728, enabling=3.
- HRL Frontier: `{'ordered_profile_indices': [1, 2, 0], 'candidate_symbols': ['P', 'C', 'B'], 'goal_symbol': 'L', 'distances': [2, 3, 4], 'unreachable': 16, 'abstain': -1, 'calls_delta': 12, 'pairs': [['P', 'L'], ['C', 'L'], ['B', 'L']], 'graph': {'size': 8, 'root': 'M', 'nodes': ['M', 'P', 'C', 'B', 'H', 'A', 'K', 'L'], 'edges': [['A', 'H'], ['B', 'K'], ['C', 'A'], ['H', 'L'], ['K', 'A'], ['M', 'A'], ['M', 'B'], ['M', 'C'], ['M', 'H'], ['M', 'K'], ['M', 'L'], ['M', 'P'], ['P', 'H']]}, 'selected_profile_index': 1, 'selected_rank': 0, 'selected_symbol': 'P', 'selected_distance': 2, 'tie': False, 'status': 'HRL_SELECTED'}`.
- Dimensions: `{'execution_valid': True, 'empirical_valid': True, 'cognitive_utility': True, 'transfer': False, 'abstained': False}`.

### Decision-time utility profiles

| Candidate AST | Probe outputs | Est. solve nodes | Complexity | Full AST nodes | Deps | Exec steps | Reuse proxy | Utility key |
|---|---|---:|---:|---:|---:|---:|---:|---|
| `('call', 'add', [('var', 'a'), ('call', 'learned_triple', [('var', 'a')])])` | [0, 4, 8, 12, 16] | 992 | 3 | 4 | 1 | 425 | 6 | `[992, 3, 4, 1, -6, 425, "('call', 'add', [('var', 'a'), ('call', 'learned_triple', [('var', 'a')])])"]` |
| `('call', 'add', [('call', 'learned_double', [('var', 'a')]), ('call', 'learned_triple', [('var', 'a')])])` | [0, 5, 10, 15, 20] | 560 | 3 | 5 | 2 | 655 | 6 | `[560, 3, 5, 2, -6, 655, "('call', 'add', [('call', 'learned_double', [('var', 'a')]), ('call', 'learned_triple', [('var', 'a')])])"]` |
| `('call', 'add', [('call', 'learned_triple', [('var', 'a')]), ('call', 'learned_triple', [('var', 'a')])])` | [0, 6, 12, 18, 24] | 840 | 3 | 5 | 1 | 885 | 6 | `[840, 3, 5, 1, -6, 885, "('call', 'add', [('call', 'learned_triple', [('var', 'a')]), ('call', 'learned_triple', [('var', 'a')])])"]` |

### HRL-selected intermediate procedure

- Name: `learned_multi_eleven_x_aux`; size: 3; uses previous library: True; probe outputs: [0, 5, 10, 15, 20].
- AST: `('call', 'add', [('call', 'learned_double', [('var', 'a')]), ('call', 'learned_triple', [('var', 'a')])])`.

### Target retry and contribution

- Retry: found=True, calls_h=True, nodes=542, holdout=4/4.
- Ablation without h: found=False, nodes=1211.
- Utility: `True`.
- Target AST: `('call', 'add', [('var', 'a'), ('call', 'add', [('call', 'learned_multi_eleven_x_aux', [('var', 'a')]), ('call', 'learned_multi_eleven_x_aux', [('var', 'a')])])])`.

### Independent transfer suite

- Transfer solved: `2/3`; all success: `False`; nodes: `7069`.

| Transfer target | Baseline found | With h found | Calls h | Success | Holdout with h |
|---|---:|---:|---:|---:|---:|
| twelve_x | False | True | True | True | 4/4 |
| fifteen_x | False | True | True | True | 4/4 |
| eighteen_x | False | False | False | False | 0/4 |

### Persistence

- `True`.

## Case: multi_thirteen_x

- Category: `strategic_multiplicity`; target: `thirteen_x`.
- Status: `HRL_SELECTED_AND_SOLVED` — HRL Frontier selected an intermediate procedure; utility established.
- Baseline: found=False, reason=no_expression_within_size_limit, nodes=1211.
- Hypothesis search: tested=12, nodes=18592, enabling=2.
- HRL Frontier: `{'ordered_profile_indices': [1, 0], 'candidate_symbols': ['K', 'B'], 'goal_symbol': 'M', 'distances': [2, 3], 'unreachable': 16, 'abstain': -1, 'calls_delta': 7, 'pairs': [['K', 'M'], ['B', 'M']], 'graph': {'size': 6, 'root': 'P', 'nodes': ['P', 'K', 'B', 'E', 'J', 'M'], 'edges': [['B', 'J'], ['E', 'M'], ['J', 'E'], ['K', 'E'], ['P', 'B'], ['P', 'E'], ['P', 'J'], ['P', 'K'], ['P', 'M']]}, 'selected_profile_index': 1, 'selected_rank': 0, 'selected_symbol': 'K', 'selected_distance': 2, 'tie': False, 'status': 'HRL_SELECTED'}`.
- Dimensions: `{'execution_valid': True, 'empirical_valid': True, 'cognitive_utility': True, 'transfer': True, 'abstained': False}`.

### Decision-time utility profiles

| Candidate AST | Probe outputs | Est. solve nodes | Complexity | Full AST nodes | Deps | Exec steps | Reuse proxy | Utility key |
|---|---|---:|---:|---:|---:|---:|---:|---|
| `('call', 'add', [('call', 'learned_double', [('var', 'a')]), ('call', 'learned_triple', [('var', 'a')])])` | [0, 5, 10, 15, 20] | 992 | 3 | 5 | 2 | 655 | 6 | `[992, 3, 5, 2, -6, 655, "('call', 'add', [('call', 'learned_double', [('var', 'a')]), ('call', 'learned_triple', [('var', 'a')])])"]` |
| `('call', 'add', [('call', 'learned_triple', [('var', 'a')]), ('call', 'learned_triple', [('var', 'a')])])` | [0, 6, 12, 18, 24] | 560 | 3 | 5 | 1 | 885 | 6 | `[560, 3, 5, 1, -6, 885, "('call', 'add', [('call', 'learned_triple', [('var', 'a')]), ('call', 'learned_triple', [('var', 'a')])])"]` |

### HRL-selected intermediate procedure

- Name: `learned_multi_thirteen_x_aux`; size: 3; uses previous library: True; probe outputs: [0, 6, 12, 18, 24].
- AST: `('call', 'add', [('call', 'learned_triple', [('var', 'a')]), ('call', 'learned_triple', [('var', 'a')])])`.

### Target retry and contribution

- Retry: found=True, calls_h=True, nodes=542, holdout=4/4.
- Ablation without h: found=False, nodes=1211.
- Utility: `True`.
- Target AST: `('call', 'add', [('var', 'a'), ('call', 'add', [('call', 'learned_multi_thirteen_x_aux', [('var', 'a')]), ('call', 'learned_multi_thirteen_x_aux', [('var', 'a')])])])`.

### Independent transfer suite

- Transfer solved: `3/3`; all success: `True`; nodes: `5509`.

| Transfer target | Baseline found | With h found | Calls h | Success | Holdout with h |
|---|---:|---:|---:|---:|---:|
| twelve_x | False | True | True | True | 4/4 |
| fifteen_x | False | True | True | True | 4/4 |
| eighteen_x | False | True | True | True | 4/4 |

### Persistence

- `True`.

## Case: abstain_twenty_x

- Category: `no_grounded_hypothesis`; target: `twenty_x`.
- Status: `ABSTAIN_NO_HYPOTHESIS` — no new intermediate procedure enables target within bounds.
- Baseline: found=False, reason=no_expression_within_size_limit, nodes=1211.
- Hypothesis search: tested=12, nodes=20448, enabling=0.
- HRL Frontier: `None`.
- Dimensions: `{'execution_valid': None, 'empirical_valid': False, 'cognitive_utility': False, 'transfer': None, 'abstained': True}`.

### Persistence

- `True`.

## Scope note

Selection uses the existing frozen HRL Frontier models (no newly trained selector). Observable utility profiles come only from target visible examples, current library behavior and VM execution; transfer tasks are never passed to the selector. The host graph encodes utility ranking as path lengths, preserving the NEXUS-021R1/039 contract-planning pattern; if HRL reports no reachable candidate the system abstains rather than falling back to Python choice. The intermediate procedure remains a bounded macro competency; promotion remains NONE.

