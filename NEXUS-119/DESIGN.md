# NEXUS-119 design — continual language acquisition with REPLAY

## Question

NEXUS-118R1 showed that inference-time hybrid dynamic masking solves unseen
entity binding and preserves OOV predicates, but left a small relation hop
(`which box stores ...?`, `which crate houses ...?`, OOV `enclose which`) and
did not train new weights. NEXUS-119 asks whether targeted training on a new
lesson, with or without REPLAY of old examples, improves the new lesson and
frozen probes while preserving old competence.

This directly connects:

- NEXUS-007 REPLAY: old supervised examples replayed with weight 0.5 to
  prevent catastrophic forgetting;
- NEXUS-118 hybrid structural masking: all training and inference use the same
  dynamic open-class masking with predicate-position preservation;
- NEXUS-115 baseline: frozen parse checkpoint and old development retention.

## Arms and matching

| Arm | New lesson | Old replay | Update budget |
|---|---:|---:|---:|
| `new_only` | 16 rows/step | none | 256 |
| `replay` | 16 rows/step | 8 old study rows/step, weight 0.5 | 256 |

Both arms start from the same frozen NEXUS-115 checkpoint, use the same seed,
optimizer/LR schedule, hybrid mask, checkpoint steps (64/128/256) and scoring.
No historical checkpoints are changed. New checkpoints are saved with version
`NEXUS-119`, baseline hash and sidecar SHA-256 under `NEXUS-119/runs/...`.

## New lesson and isolation

`corpus119.py` builds a fresh 120-row train and 120-row development lesson
using new owners, items, types and colors (`nora`, `oscar`, `mangoes`,
`vault`, `violet`, etc.) disjoint from all 51 frozen NEXUS-118 probe texts.
The new lesson includes all 20 Semantic Contract v2 templates and the
third-person/base verb forms `keeps/stores/houses` and `keep/store/house` in
addition to established `has/owns/possesses/contains/holds`. Training rows are
checked against the frozen probe texts before training; any overlap fails
closed.

Old NEXUS-115 study rows are read-only replay data. Old NEXUS-115 development
rows are read-only retention validation. Frozen NEXUS-118 probes are evaluated
only after checkpoint selection.

## Selection and diagnostics

- Old-dev retention: compare per-item correctness with the frozen baseline;
  a candidate is eligible only if at most 1% of previously correct old-dev
  items are lost (with `max(1, floor(0.01 * base_correct))` for small counts).
- Among eligible checkpoints choose highest new-dev exact count; ties prefer
  fewer lost old items and earlier step.
- Step 0 (frozen baseline) is an eligible candidate; if training does not beat
  it, selection keeps the baseline rather than promoting a regressed model.
- Final report includes frozen probes by category, including failed items.

No production promotion; all results remain synthetic diagnostics.
