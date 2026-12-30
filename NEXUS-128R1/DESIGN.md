# NEXUS-128R1 design

Revision of NEXUS-128 as an alternative solution to external hypothesis
selection, staying in the bounded HRL Frontier architecture line. NEXUS-144 and
later remain reserved for natural-language problem versions.

## Why revision of NEXUS-128

NEXUS-128 is the last bounded architecture where the frozen
`FrozenFrontierEngine` (R7/R006 reachability) actually mediates selection over
candidate-local evidence/relation graphs, with no Python fallback. NEXUS-128R1
reuses that architecture and applies it to progressive evidence hypotheses from
NEXUS-142R2/143R1 instead of letting external Python all-match logic choose.

## Candidate-local graph mapping

For each candidate hypothesis `h` (bounded role surface: action `gets`,
`receives`, `loses`, `eats`; attributes `blue`, `green`, `red`, `yellow`;
items `apples`, `bags`, `boxes`, `cups`, `pears`, `pens`):

- `anchors` = public observation IDs where native behavior for candidate `h`
  reproduces the observed answer/final;
- `goals` = all public observation IDs in the current cumulative stage;
- `relations` = public behavior-consistency directed links among observations
  reproduced by the same candidate native behavior (if >1 anchor);
- `LocalRelationalSelector.evaluate_candidate` builds the graph:
  candidate node -> anchors; anchors -> related anchors; pairs candidate ->
  every goal; frozen HRL Frontier predicts reachability distances.
- `reachable_goals` count per candidate = HRL-predicted reachable goals.

## Revision readout (alternative solution)

NEXUS-128 originally selects the unique max candidate and treats ties as no
selection. Hypothesis selection needs non-exclusive sets, so NEXUS-128R1
readout:

- compatible candidates = those whose HRL reachable goal count equals
  `len(goals)` (all public observations);
- if one -> `resolved_unique` (attr/item) or `effect_resolved` (action if
  compatible effects agree);
- if multiple -> retained as compatible set (partial / effect_resolved); ties
  are NOT broken by Python;
- if none -> `inconsistent`, no commitment;
- previous committed + current not -> `retracted=True`;
- stage with no observations -> `underdetermined` (no graph/Frontier call).

No Python ranking, path-length answer encoding or fallback is used; HRL
reachability counts are the selection signal. Hypothesis enumeration and
native behavior trials remain external harness code exactly as in NEXUS-128
harness; expected evaluator labels are not used in graph construction.

## Streams and checks

- NEXUS-142R2 streams (`maves`, `vorns`, `zaps`, role action);
- NEXUS-143R1 streams (`zorb` attribute, `quill` item, `blims` action).
- External baseline (`induce143.induce_stage`) and HRL selection must match on
  all core fields for all 20 stages.
- Final journal entries from HRL-selected outcomes are checked with
  NEXUS-142R2 action query probes (maves refused, vorns 3/3) and NEXUS-143R1
  attribute/item query probes (zorb refused, quill correct).
- Integrity: direct-frozen checkpoint and all 16 sidecars, `core.unchanged()`,
  11 NEXUS-090R1 access regressions, native retention, HRL config frozen with
  zero new parameters/weight updates; `promotion = NONE`.
