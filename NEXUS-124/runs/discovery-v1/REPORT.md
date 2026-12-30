# NEXUS-124 — DIAGNOSTIC

Production promotion — none.
Evidence-Grounded Intermediate Competency Discovery: isolated bounded symbolic experiment over the native 015G formal VM; no neural weights, no external LLM, no HRL integration.
Teacher calls — 0; neural training updates — 0.

## Seed competencies

Seed library entries: `3`; nodes: `48`; persistence: `True`.

## Gap cases

| Case | Category | Baseline | Hypotheses tested | Enabling h | Status | Utility | Transfer | Total nodes | Persistence |
|---|---|---:|---:|---:|---|---:|---:|---:|---|
| identifiable_fourteen_x | identifiable_gap | False | 12 | 1 | DISCOVERED_AND_SOLVED | True | True | 24125 | True |
| ambiguous_ten_x | ambiguous_hypotheses | False | 12 | 3 | AMBIGUOUS_HYPOTHESES | False | — | 18035 | True |
| unsolvable_square | insufficient_or_unsolvable | False | 12 | 0 | ABSTAIN_NO_HYPOTHESIS | False | — | 21659 | True |
| unreachable_twenty_x | insufficient_or_unsolvable | False | 12 | 0 | ABSTAIN_NO_HYPOTHESIS | False | — | 21659 | True |

## Case: identifiable_fourteen_x

- Category: `identifiable_gap`; target: `fourteen_x`; transfer: `twelve_x_transfer`.
- Status: `DISCOVERED_AND_SOLVED` — unique intermediate procedure found.
- Baseline: found=False, reason=no_expression_within_size_limit, nodes=1211.
- Hypothesis search: tested=12, nodes=19592, enabling=1.
- Dimensions: `{'execution_valid': True, 'empirical_valid': True, 'cognitive_utility': True, 'transfer': True, 'abstained': False}`.

### Enabling hypotheses

| Size | Probe outputs | Uses library | AST |
|---:|---|---|---|
| 3 | [0, 6, 12, 18, 24] | ['learned_triple'] | `('call', 'add', [('call', 'learned_triple', [('var', 'a')]), ('call', 'learned_triple', [('var', 'a')])])` |

### Committed intermediate procedure

- Name: `learned_identifiable_fourteen_x_aux`; size: 3; uses previous library: True; probe outputs: [0, 6, 12, 18, 24].
- AST: `('call', 'add', [('call', 'learned_triple', [('var', 'a')]), ('call', 'learned_triple', [('var', 'a')])])`.

### Target retry and contribution

- Retry: found=True, calls_h=True, nodes=830, holdout=4/4.
- Ablation without h: found=False, nodes=1211.
- Utility: `True`.
- Target AST: `('call', 'add', [('call', 'learned_double', [('var', 'a')]), ('call', 'add', [('call', 'learned_identifiable_fourteen_x_aux', [('var', 'a')]), ('call', 'learned_identifiable_fourteen_x_aux', [('var', 'a')])])])`.

### Independent transfer

- Transfer target: `twelve_x_transfer`; baseline found=False (1211 nodes); with_h found=True (70 nodes); calls_h=True; success=True.
- Transfer AST: `('call', 'add', [('call', 'learned_identifiable_fourteen_x_aux', [('var', 'a')]), ('call', 'learned_identifiable_fourteen_x_aux', [('var', 'a')])])`.

### Persistence

- `True`.

## Case: ambiguous_ten_x

- Category: `ambiguous_hypotheses`; target: `ten_x`; transfer: `None`.
- Status: `AMBIGUOUS_HYPOTHESES` — multiple distinct intermediate procedures enable target.
- Baseline: found=False, reason=no_expression_within_size_limit, nodes=1211.
- Hypothesis search: tested=12, nodes=16824, enabling=3.
- Dimensions: `{'execution_valid': None, 'empirical_valid': False, 'cognitive_utility': False, 'transfer': None, 'abstained': True}`.

### Enabling hypotheses

| Size | Probe outputs | Uses library | AST |
|---:|---|---|---|
| 3 | [0, 4, 8, 12, 16] | ['learned_triple'] | `('call', 'add', [('var', 'a'), ('call', 'learned_triple', [('var', 'a')])])` |
| 3 | [0, 5, 10, 15, 20] | ['learned_double', 'learned_triple'] | `('call', 'add', [('call', 'learned_double', [('var', 'a')]), ('call', 'learned_triple', [('var', 'a')])])` |
| 3 | [0, 6, 12, 18, 24] | ['learned_triple'] | `('call', 'add', [('call', 'learned_triple', [('var', 'a')]), ('call', 'learned_triple', [('var', 'a')])])` |

### Persistence

- `True`.

## Case: unsolvable_square

- Category: `insufficient_or_unsolvable`; target: `square`; transfer: `None`.
- Status: `ABSTAIN_NO_HYPOTHESIS` — no new intermediate procedure enables target within bounds.
- Baseline: found=False, reason=no_expression_within_size_limit, nodes=1211.
- Hypothesis search: tested=12, nodes=20448, enabling=0.
- Dimensions: `{'execution_valid': None, 'empirical_valid': False, 'cognitive_utility': False, 'transfer': None, 'abstained': True}`.

### Persistence

- `True`.

## Case: unreachable_twenty_x

- Category: `insufficient_or_unsolvable`; target: `twenty_x`; transfer: `None`.
- Status: `ABSTAIN_NO_HYPOTHESIS` — no new intermediate procedure enables target within bounds.
- Baseline: found=False, reason=no_expression_within_size_limit, nodes=1211.
- Hypothesis search: tested=12, nodes=20448, enabling=0.
- Dimensions: `{'execution_valid': None, 'empirical_valid': False, 'cognitive_utility': False, 'transfer': None, 'abstained': True}`.

### Persistence

- `True`.

## Scope note

The mechanism is isolated and symbolic. It enumerates bounded new unary procedures from the current library/base grammar, tests them only with native VM execution, commits only when exactly one behavioral class enables a target, and abstains or preserves ambiguity otherwise. Holdout is scoring-only; no task metadata, prerequisite map or target solution enters discovery. The intermediate procedure is a reusable macro competency over existing primitives, not a new primitive or semantic analogy; HRL integration and autonomous curriculum control are not implemented here. Promotion remains NONE.

