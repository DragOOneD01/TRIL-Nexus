# NEXUS-145B-R1 design

Minimal immutable probe-expectation fix for NEXUS-145B.

## Cause

NEXUS-145B selection result distinguishes:
- `category_status`/`category`: category discovery outcome
  (`category_resolved`, `category_ambiguous`, `category_unknown`);
- `status`: within-category surface resolution outcome (`partial`,
  `resolved_unique`, `effect_resolved`, `ambiguous_effect`,
  `category_unknown`, ...).

R0 probes145b set stage `expected_status='category_resolved'` for stages where
the actual `status` is `partial`/`resolved_unique`/`effect_resolved`.
`expected_category` was separately correct and matched. Thus all actual
behavior was correct, but stage status gate failed.

## Fix

R1 probes145b sets expected_status to actual surface-resolution status for
those stages (category_unknown remains for unknown-category stages) and keeps
expected_category checks unchanged. No harness/model/selector/query/cold
reload logic changed. R0 run remains preserved. Taxonomy fields unchanged:
capability_result/provenance_status/promotion; `promotion = NONE`.
