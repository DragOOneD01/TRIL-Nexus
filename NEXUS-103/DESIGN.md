# NEXUS-103 design notes

## Constraint

The owner does not want endless transformer growth. NEXUS-103 therefore adds
**no new learned transformer weights** and keeps NEXUS-100R1's dim-128 / 2-layer
model frozen.

## Architectural addition

`PlannerTranslator103` separates response realization into:

1. **planning**: propose compositional groupings of the response frame sequence;
2. **verbalization**: call the frozen learned realizer on each plan unit;
3. **critic**: parser round-trip must recover the exact frame sequence; verified
   plans are ranked by reverse NLL, otherwise fallback to the original output.

Plans are generic frame-sequence compositions (full, contiguous splits,
singletons), not phrase templates or phrase-to-answer lookup. Forward
interpretation, calibration, top-k and refusal policy remain those of 100R1.

## Scope note

Shared lexical/concept memory and full dialogue-state conditioning are not
faked here: they need dedicated training data/evaluation and are left for a
later bounded stage. NEXUS-103 first tests whether the planner/critic separation
itself improves realization without scaling.
