# NEXUS-145B design — autonomous semantic-category discovery loop

Based on NEXUS-145A inventory. Read-only over frozen model/checkpoints/core;
no specialized neural classifier, no training, no external LLM, no internet;
`promotion = NONE`.

## Core change from NEXUS-144B

NEXUS-144B received `role` (`attribute` or `item`) from harness probes. In
NEXUS-145B all streams use a common observation format:

```text
{id, utterance, world, observed}
```

No role/type field is supplied to runtime category generation. Expected
category/status/surfaces are evaluator-only fields checked after the loop.

## Category hypotheses and retrieval

Categories tried by capability code:
- `attribute`: candidate surfaces retrieved from attributes present in public
  observation worlds;
- `item`: candidate surfaces retrieved from items present in public
  observation worlds;
- `action`: candidate surfaces from frozen model action surface lexicon
  (`gets`,`receives`,`loses`,`eats`);
- `relation`: unsupported/unrepresented in direct-frozen path (no native
  verifier), remains no-commit;
- `unknown_concept`: residual no-verifier category, remains no-commit.

## Verification and HRL loop

Frozen HRL contract planner schedules:
`generate_category_hypotheses -> retrieve_knowledge -> formulate_verify ->
select_reconcile`.

- Verification uses frozen direct-frozen model + native VM. Structural checks
  on attribute/item hypotheses require the known context word to occur in the
  raw utterance (no evaluator labels), preventing cross-category accidental
  matches.
- HRL Frontier candidate-local selection (`LocalRelationalSelector` over
  `FrozenFrontierEngine`): anchors = observations reproduced by candidate;
  goals = all observations; relations = behavior-consistency links among
  matched observations; full-goal candidates grouped by category:
  - exactly one category -> `category_resolved`;
  - multiple categories -> `category_ambiguous`, no commit;
  - none -> `category_unknown`, no commit;
  - ties within resolved category retained non-exclusively; no Python fallback.

## Streams and expected categories

- `vora` (attribute): stage1 `category_resolved attribute` partial
  `{blue,green}`; stage2 unique `{blue}`; stage3 contradiction ->
  `category_unknown`, `retracted=True`.
- `shen` (item): stage1 partial `{boxes,cups}`; stage2/3 unique `{cups}`
  retained.
- `frin` (action): stage1/2/3 `category_resolved action` effect `add`
  `{gets,receives}`, retained.
- `flarg`: no category explains observations -> `category_unknown`, no commit.
- `beside`: relation/unsupported control -> `category_unknown`, no commit.

## Query checks and cold reload

- Final journal from category results: `shen` (item `{cups}`) and `frin`
  (action `fills`/add `{gets,receives}`) retained; `vora`/`flarg`/`beside`
  absent.
- Attribute/item query probes: `q-vora-pears` -> `no_commitment`;
  `q-shen-cups` -> correct `7`.
- Action query probe: `q-frin-pens` -> correct `11`.
- Cold reload child loads only category journal and repeats query checks.

## Attribution honesty

- Category candidate retrieval/verification/reconciliation capability code
  remains external Python harness (transparent); HRL planner schedules
  operations and HRL Frontier selects; native model/VM verifies.
- No claim of native core hypothesis generation, no specialized neural
  classifier, no claim of superiority over external baseline yet.
- Relation/unknown categories are explicitly unsupported/no-commit.
- Evidence is structured; natural-conversation extraction remains a separate
  gap.
- Taxonomy fields: `capability_result=PASS` if all scoped gates pass else
  `PARTIAL`; `provenance_status=VERIFIED` if inventory/checkpoint/core
  integrity pass else `UNKNOWN`; `promotion=NONE`.
