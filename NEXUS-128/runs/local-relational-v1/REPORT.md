# NEXUS-128 — DIAGNOSTIC

Production promotion — none.
Candidate-local C-anchor → own B-goal relational utility over frozen HRL Frontier; no cross-candidate anchor domination; no Python ranking or path-length encoding; direct/BFS witnesses audit-only; no training/checkpoint changes; no external LLM.
Teacher calls — 0; neural training updates — 0.

## HRL Frontier integration

- Engine: `nexus039_frontier_core.FrozenFrontierEngine`; frozen: `True`; new parameters: `0`; weight updates: `0`; calls: `763`.
- Per candidate graph: candidate → own C anchors; anchors/goals linked by actual public-probe one-step relations (S, doubling, add with public leaves). HRL predicts multi-hop reachability from candidate to its own B goals; most HRL-reachable own B goals selects; ties/no reachable produce no commit and no Python fallback.

## Structural evidence cost

- Baseline behaviors: `30`; cache misses: `3`; cache hits: `6`; expressions: `1088`; VM steps: `477375`; seconds: `0.6371`.

## Summary

| Case | Valid h | HRL counts | Direct witness | BFS witness | Selected h | Status | Utility | Transfer | Total nodes | Persistence |
|---|---:|---|---|---|---|---|---:|---|---:|---|
| unique_fourteen_x | 1 | [12] | [0] | [12] | learned_unique_fourteen_x_local_aux | HRL_LOCAL_SELECTED_AND_SOLVED | True | 2/3 | 27542 | True |
| multi_ten_x | 3 | [6, 10, 12] | [0, 0, 0] | [6, 10, 12] | learned_multi_ten_x_local_aux | HRL_LOCAL_SELECTED_AND_SOLVED | True | 2/3 | 24541 | True |
| multi_eleven_x | 3 | [6, 10, 12] | [0, 0, 0] | [6, 10, 12] | learned_multi_eleven_x_local_aux | HRL_LOCAL_SELECTED_AND_SOLVED | True | 2/3 | 25733 | True |
| multi_thirteen_x | 2 | [10, 12] | [0, 0] | [10, 12] | learned_multi_thirteen_x_local_aux | HRL_LOCAL_SELECTED_AND_SOLVED | True | 2/3 | 26307 | True |
| abstain_twenty_x | 0 | — | — | — | — | ABSTAIN_NO_HYPOTHESIS | False | — | 21659 | True |

## Case: unique_fourteen_x

- Category: `single_valid_h`; target: `fourteen_x`.
- Baseline: found=False, nodes=1211.
- Enabling candidates: 1; hypothesis nodes: 19592.
- HRL local selection: status=HRL_SELECTED, reachable_counts=[12], direct_witness=[0], bfs_witness=[12], permutation_stable=None.
- Audit comparisons: `{'witnesses_audit_only': True, 'direct_counts_equal': False, 'bfs_counts_equal': True}`.
- Status: `HRL_LOCAL_SELECTED_AND_SOLVED` — HRL local multi-hop selection gave utility-established intermediate procedure; utility=True.

| Candidate AST | C anchors | B goals | Relations | HRL B reachable | Direct B witness | BFS B witness |
|---|---:|---:|---:|---:|---:|---:|
| `('call', 'add', [('call', 'learned_triple', [('var', 'a')]), ('call', 'learned_triple', [('var', 'a')])])` | 2 | 12 | 32 | 12 | 0 | 12 |

- Selected h: `learned_unique_fourteen_x_local_aux`; probe outputs=[0, 6, 12, 18, 24]; AST=`('call', 'add', [('call', 'learned_triple', [('var', 'a')]), ('call', 'learned_triple', [('var', 'a')])])`.
- Target retry: found=True, calls_h=True, holdout=4/4; ablation found=False.

Independent fresh transfer:

| Transfer target | Baseline found | With h found | Calls h | Success | Holdout with h |
|---|---:|---:|---:|---:|---:|
| nine_x_plus_two | False | True | True | True | 4/4 |
| five_x_plus_four | True | True | False | False | 4/4 |
| six_x_plus_four | False | True | True | True | 4/4 |

Persistence: `True`.

## Case: multi_ten_x

- Category: `strategic_multiplicity`; target: `ten_x`.
- Baseline: found=False, nodes=1211.
- Enabling candidates: 3; hypothesis nodes: 16824.
- HRL local selection: status=HRL_SELECTED, reachable_counts=[6, 10, 12], direct_witness=[0, 0, 0], bfs_witness=[6, 10, 12], permutation_stable=True.
- Audit comparisons: `{'witnesses_audit_only': True, 'direct_counts_equal': False, 'bfs_counts_equal': True}`.
- Status: `HRL_LOCAL_SELECTED_AND_SOLVED` — HRL local multi-hop selection gave utility-established intermediate procedure; utility=True.

| Candidate AST | C anchors | B goals | Relations | HRL B reachable | Direct B witness | BFS B witness |
|---|---:|---:|---:|---:|---:|---:|
| `('call', 'add', [('var', 'a'), ('call', 'learned_triple', [('var', 'a')])])` | 2 | 6 | 11 | 6 | 0 | 6 |
| `('call', 'add', [('call', 'learned_double', [('var', 'a')]), ('call', 'learned_triple', [('var', 'a')])])` | 2 | 10 | 24 | 10 | 0 | 10 |
| `('call', 'add', [('call', 'learned_triple', [('var', 'a')]), ('call', 'learned_triple', [('var', 'a')])])` | 2 | 12 | 32 | 12 | 0 | 12 |

- Selected h: `learned_multi_ten_x_local_aux`; probe outputs=[0, 6, 12, 18, 24]; AST=`('call', 'add', [('call', 'learned_triple', [('var', 'a')]), ('call', 'learned_triple', [('var', 'a')])])`.
- Target retry: found=True, calls_h=True, holdout=4/4; ablation found=False.

Independent fresh transfer:

| Transfer target | Baseline found | With h found | Calls h | Success | Holdout with h |
|---|---:|---:|---:|---:|---:|
| nine_x_plus_two | False | True | True | True | 4/4 |
| five_x_plus_four | True | True | False | False | 4/4 |
| six_x_plus_four | False | True | True | True | 4/4 |

Persistence: `True`.

## Case: multi_eleven_x

- Category: `strategic_multiplicity`; target: `eleven_x`.
- Baseline: found=False, nodes=1211.
- Enabling candidates: 3; hypothesis nodes: 17728.
- HRL local selection: status=HRL_SELECTED, reachable_counts=[6, 10, 12], direct_witness=[0, 0, 0], bfs_witness=[6, 10, 12], permutation_stable=True.
- Audit comparisons: `{'witnesses_audit_only': True, 'direct_counts_equal': False, 'bfs_counts_equal': True}`.
- Status: `HRL_LOCAL_SELECTED_AND_SOLVED` — HRL local multi-hop selection gave utility-established intermediate procedure; utility=True.

| Candidate AST | C anchors | B goals | Relations | HRL B reachable | Direct B witness | BFS B witness |
|---|---:|---:|---:|---:|---:|---:|
| `('call', 'add', [('var', 'a'), ('call', 'learned_triple', [('var', 'a')])])` | 2 | 6 | 11 | 6 | 0 | 6 |
| `('call', 'add', [('call', 'learned_double', [('var', 'a')]), ('call', 'learned_triple', [('var', 'a')])])` | 2 | 10 | 24 | 10 | 0 | 10 |
| `('call', 'add', [('call', 'learned_triple', [('var', 'a')]), ('call', 'learned_triple', [('var', 'a')])])` | 2 | 12 | 32 | 12 | 0 | 12 |

- Selected h: `learned_multi_eleven_x_local_aux`; probe outputs=[0, 6, 12, 18, 24]; AST=`('call', 'add', [('call', 'learned_triple', [('var', 'a')]), ('call', 'learned_triple', [('var', 'a')])])`.
- Target retry: found=True, calls_h=True, holdout=4/4; ablation found=False.

Independent fresh transfer:

| Transfer target | Baseline found | With h found | Calls h | Success | Holdout with h |
|---|---:|---:|---:|---:|---:|
| nine_x_plus_two | False | True | True | True | 4/4 |
| five_x_plus_four | True | True | False | False | 4/4 |
| six_x_plus_four | False | True | True | True | 4/4 |

Persistence: `True`.

## Case: multi_thirteen_x

- Category: `strategic_multiplicity`; target: `thirteen_x`.
- Baseline: found=False, nodes=1211.
- Enabling candidates: 2; hypothesis nodes: 18592.
- HRL local selection: status=HRL_SELECTED, reachable_counts=[10, 12], direct_witness=[0, 0], bfs_witness=[10, 12], permutation_stable=True.
- Audit comparisons: `{'witnesses_audit_only': True, 'direct_counts_equal': False, 'bfs_counts_equal': True}`.
- Status: `HRL_LOCAL_SELECTED_AND_SOLVED` — HRL local multi-hop selection gave utility-established intermediate procedure; utility=True.

| Candidate AST | C anchors | B goals | Relations | HRL B reachable | Direct B witness | BFS B witness |
|---|---:|---:|---:|---:|---:|---:|
| `('call', 'add', [('call', 'learned_double', [('var', 'a')]), ('call', 'learned_triple', [('var', 'a')])])` | 2 | 10 | 24 | 10 | 0 | 10 |
| `('call', 'add', [('call', 'learned_triple', [('var', 'a')]), ('call', 'learned_triple', [('var', 'a')])])` | 2 | 12 | 32 | 12 | 0 | 12 |

- Selected h: `learned_multi_thirteen_x_local_aux`; probe outputs=[0, 6, 12, 18, 24]; AST=`('call', 'add', [('call', 'learned_triple', [('var', 'a')]), ('call', 'learned_triple', [('var', 'a')])])`.
- Target retry: found=True, calls_h=True, holdout=4/4; ablation found=False.

Independent fresh transfer:

| Transfer target | Baseline found | With h found | Calls h | Success | Holdout with h |
|---|---:|---:|---:|---:|---:|
| nine_x_plus_two | False | True | True | True | 4/4 |
| five_x_plus_four | True | True | False | False | 4/4 |
| six_x_plus_four | False | True | True | True | 4/4 |

Persistence: `True`.

## Case: abstain_twenty_x

- Category: `no_grounded_hypothesis`; target: `twenty_x`.
- Baseline: found=False, nodes=1211.
- Enabling candidates: 0; hypothesis nodes: 20448.
- HRL local selection: status=None, reachable_counts=None, direct_witness=None, bfs_witness=None, permutation_stable=None.
- Audit comparisons: `None`.
- Status: `ABSTAIN_NO_HYPOTHESIS` — no new intermediate procedure enables target within bounds; utility=False.

Persistence: `True`.

## Scope note

NEXUS-128 keeps NEXUS-126 estimator and NEXUS-127 relation operations; candidate-local graph prevents cross-candidate anchor domination. Direct-edge/BFS witnesses are audit-only, never production fallback. Fresh tasks128 transfer suite is hidden from selection. Promotion remains NONE.

