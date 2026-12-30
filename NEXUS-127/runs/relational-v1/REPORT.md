# NEXUS-127 — DIAGNOSTIC

Production promotion — none.
Relational multi-hop compression utility over frozen HRL Frontier; no Python ranking or path-length answer encoding; direct-edge and BFS witnesses are audit-only; no training/checkpoint changes; no external LLM.
Teacher calls — 0; neural training updates — 0.

## HRL Frontier integration

- Engine: `nexus039_frontier_core.FrozenFrontierEngine`; frozen: `True`; new parameters: `0`; weight updates: `0`; calls: `364`.
- Graph: common union of C evidence anchors; candidate→own anchors; behavior→behavior edges from actual public-probe one-step operations (S, doubling, add with public leaf). HRL predicts multi-hop reachability from each candidate to every common goal; most HRL-reachable goals wins; ties/no reachable goals produce no selection and no Python fallback.

## Structural evidence cost

- Baseline behaviors: `30`; cache misses: `3`; cache hits: `6`; expressions: `1088`; VM steps: `477375`; seconds: `0.6275`.

## Summary

| Case | Valid h | C-goals | Relation edges | HRL counts | Direct witness | BFS witness | Selected h | Status | Utility | Transfer | Total nodes | Persistence |
|---|---:|---:|---:|---|---|---|---|---|---:|---|---:|---|
| unique_fourteen_x | 1 | 2 | 1 | [2] | [2] | [2] | learned_unique_fourteen_x_rel_aux | HRL_RELATIONAL_SELECTED_AND_SOLVED | True | 3/3 | 27655 | True |
| multi_ten_x | 3 | 6 | 9 | [6, 4, 2] | [2, 2, 2] | [6, 4, 2] | learned_multi_ten_x_rel_aux | HRL_RELATIONAL_SELECTED_AND_SOLVED | True | 0/3 | 28821 | True |
| multi_eleven_x | 3 | 6 | 9 | [6, 4, 2] | [2, 2, 2] | [6, 4, 2] | learned_multi_eleven_x_rel_aux | HRL_RELATIONAL_SELECTED_AND_SOLVED | True | 0/3 | 29799 | True |
| multi_thirteen_x | 2 | 4 | 4 | [4, 2] | [2, 2] | [4, 2] | learned_multi_thirteen_x_rel_aux | HRL_RELATIONAL_SELECTED_AND_SOLVED | True | 2/3 | 27740 | True |
| abstain_twenty_x | 0 | 0 | 0 | — | — | — | — | ABSTAIN_NO_HYPOTHESIS | False | — | 21659 | True |

## Case: unique_fourteen_x

- Category: `single_valid_h`; target: `fourteen_x`.
- Baseline: found=False, nodes=1211, reason=no_expression_within_size_limit.
- Enabling candidates: 1; hypothesis nodes: 19592.
- Relational graph: universe=2, relation edges=1, permutation stable=None.
- HRL: status=HRL_SELECTED, reachable_counts=[2], direct_witness=[2], bfs_witness=[2].
- Audit comparisons: `{'witnesses_audit_only': True, 'direct_counts_equal': True, 'bfs_counts_equal': True}`.
- Status: `HRL_RELATIONAL_SELECTED_AND_SOLVED` — HRL multi-hop selection gave utility-established intermediate procedure.
- Utility: `True`; dimensions: `{'execution_valid': True, 'empirical_valid': True, 'cognitive_utility': True, 'transfer': True, 'abstained': False}`.

- Selected h: `learned_unique_fourteen_x_rel_aux`; probe outputs=[0, 6, 12, 18, 24]; AST=`('call', 'add', [('call', 'learned_triple', [('var', 'a')]), ('call', 'learned_triple', [('var', 'a')])])`.
- Target retry: found=True, calls_h=True, holdout=4/4; ablation found=False.

Independent fresh transfer:

| Transfer target | Baseline found | With h found | Calls h | Success | Holdout with h |
|---|---:|---:|---:|---:|---:|
| nine_x_plus_one | False | True | True | True | 4/4 |
| ten_x_plus_two | False | True | True | True | 4/4 |
| six_x_plus_three | False | True | True | True | 4/4 |

Persistence: `True`.

## Case: multi_ten_x

- Category: `strategic_multiplicity`; target: `ten_x`.
- Baseline: found=False, nodes=1211, reason=no_expression_within_size_limit.
- Enabling candidates: 3; hypothesis nodes: 16824.
- Relational graph: universe=6, relation edges=9, permutation stable=True.
- HRL: status=HRL_SELECTED, reachable_counts=[6, 4, 2], direct_witness=[2, 2, 2], bfs_witness=[6, 4, 2].
- Audit comparisons: `{'witnesses_audit_only': True, 'direct_counts_equal': False, 'bfs_counts_equal': True}`.
- Status: `HRL_RELATIONAL_SELECTED_AND_SOLVED` — HRL multi-hop selection gave utility-established intermediate procedure.
- Utility: `True`; dimensions: `{'execution_valid': True, 'empirical_valid': True, 'cognitive_utility': True, 'transfer': False, 'abstained': False}`.

- Selected h: `learned_multi_ten_x_rel_aux`; probe outputs=[0, 4, 8, 12, 16]; AST=`('call', 'add', [('var', 'a'), ('call', 'learned_triple', [('var', 'a')])])`.
- Target retry: found=True, calls_h=True, holdout=4/4; ablation found=False.

Independent fresh transfer:

| Transfer target | Baseline found | With h found | Calls h | Success | Holdout with h |
|---|---:|---:|---:|---:|---:|
| nine_x_plus_one | False | False | False | False | 0/4 |
| ten_x_plus_two | False | False | False | False | 0/4 |
| six_x_plus_three | False | False | False | False | 0/4 |

Persistence: `True`.

## Case: multi_eleven_x

- Category: `strategic_multiplicity`; target: `eleven_x`.
- Baseline: found=False, nodes=1211, reason=no_expression_within_size_limit.
- Enabling candidates: 3; hypothesis nodes: 17728.
- Relational graph: universe=6, relation edges=9, permutation stable=True.
- HRL: status=HRL_SELECTED, reachable_counts=[6, 4, 2], direct_witness=[2, 2, 2], bfs_witness=[6, 4, 2].
- Audit comparisons: `{'witnesses_audit_only': True, 'direct_counts_equal': False, 'bfs_counts_equal': True}`.
- Status: `HRL_RELATIONAL_SELECTED_AND_SOLVED` — HRL multi-hop selection gave utility-established intermediate procedure.
- Utility: `True`; dimensions: `{'execution_valid': True, 'empirical_valid': True, 'cognitive_utility': True, 'transfer': False, 'abstained': False}`.

- Selected h: `learned_multi_eleven_x_rel_aux`; probe outputs=[0, 4, 8, 12, 16]; AST=`('call', 'add', [('var', 'a'), ('call', 'learned_triple', [('var', 'a')])])`.
- Target retry: found=True, calls_h=True, holdout=4/4; ablation found=False.

Independent fresh transfer:

| Transfer target | Baseline found | With h found | Calls h | Success | Holdout with h |
|---|---:|---:|---:|---:|---:|
| nine_x_plus_one | False | False | False | False | 0/4 |
| ten_x_plus_two | False | False | False | False | 0/4 |
| six_x_plus_three | False | False | False | False | 0/4 |

Persistence: `True`.

## Case: multi_thirteen_x

- Category: `strategic_multiplicity`; target: `thirteen_x`.
- Baseline: found=False, nodes=1211, reason=no_expression_within_size_limit.
- Enabling candidates: 2; hypothesis nodes: 18592.
- Relational graph: universe=4, relation edges=4, permutation stable=True.
- HRL: status=HRL_SELECTED, reachable_counts=[4, 2], direct_witness=[2, 2], bfs_witness=[4, 2].
- Audit comparisons: `{'witnesses_audit_only': True, 'direct_counts_equal': False, 'bfs_counts_equal': True}`.
- Status: `HRL_RELATIONAL_SELECTED_AND_SOLVED` — HRL multi-hop selection gave utility-established intermediate procedure.
- Utility: `True`; dimensions: `{'execution_valid': True, 'empirical_valid': True, 'cognitive_utility': True, 'transfer': False, 'abstained': False}`.

- Selected h: `learned_multi_thirteen_x_rel_aux`; probe outputs=[0, 5, 10, 15, 20]; AST=`('call', 'add', [('call', 'learned_double', [('var', 'a')]), ('call', 'learned_triple', [('var', 'a')])])`.
- Target retry: found=True, calls_h=True, holdout=4/4; ablation found=False.

Independent fresh transfer:

| Transfer target | Baseline found | With h found | Calls h | Success | Holdout with h |
|---|---:|---:|---:|---:|---:|
| nine_x_plus_one | False | False | False | False | 0/4 |
| ten_x_plus_two | False | True | True | True | 4/4 |
| six_x_plus_three | False | True | True | True | 4/4 |

Persistence: `True`.

## Case: abstain_twenty_x

- Category: `no_grounded_hypothesis`; target: `twenty_x`.
- Baseline: found=False, nodes=1211, reason=no_expression_within_size_limit.
- Enabling candidates: 0; hypothesis nodes: 20448.
- Relational graph: universe=None, relation edges=None, permutation stable=None.
- HRL: status=None, reachable_counts=None, direct_witness=None, bfs_witness=None.
- Audit comparisons: `None`.
- Status: `ABSTAIN_NO_HYPOTHESIS` — no new intermediate procedure enables target within bounds.
- Utility: `False`; dimensions: `None`.

Persistence: `True`.

## Scope note

NEXUS-127 keeps the NEXUS-126 estimator and frozen HRL checkpoints; only the evidence graph changes to actual multi-hop public-probe behavior relations. Direct-edge and BFS witnesses exist solely for audit comparison, never as production fallback. Fresh tasks127 transfer suite is not visible to graph construction or HRL selection. Promotion remains NONE.

