# Learning Evidence Over Loss and Gradients

Owner principle recorded after the NEXUS-130R1 pair-invariance causal repair
run (2026-12-30):

> Do not evaluate TRIL by loss curves or gradient magnitudes. Look at what the
> system actually learns, preserves, composes and transfers.

## Why

Loss and gradient metrics are **optimization telemetry**, not evidence of
cognitive competence. Lower loss does not imply better language behavior,
retention, composition or transfer. A training-loss bug may exist in code yet
have little or no observable behavioral effect; conversely, a convincing loss
curve may coexist with no usable competence.

Historical progress in TRIL came from behavioral evidence:

- parse exact and novel-combination parse exact;
- realization faithfulness and roundtrip verification;
- retained seen competence;
- unseen entities, OOV predicates and unseen inflection;
- contract contrast and argument/constraint preservation;
- procedural reuse, composition, recovery, intermediate discovery and
  transfer in the NEXUS-120..128 line;
- abstention/ambiguity where evidence is insufficient;
- causal controls and ablations against deterministic/edge-count witnesses.

## Reporting rule

Primary result tables should report behavior and competence evidence. Loss,
gradient norms and learning-rate telemetry belong in a clearly labelled
optimization appendix and must not be used as a promotion criterion.

For a training intervention such as NEXUS-130R1, compare:

- selected checkpoint behavior on frozen development/exam probes;
- category-level retention and generalization;
- realization/roundtrip and contract evidence;
- gates and historical-integrity checks.

Do not claim a cognitive improvement from a decreased invariance, contrastive
or total loss alone.

## NEXUS-130R1 example

The five arms changed the pair-invariance computation, but selection landed on
step 256 in every arm and the behavioral metrics were nearly identical:
parse exact 144/152 in all arms, novel parse exact 8/8, small differences in
dev faithful/beam-faithful counters, and no arm passed the
`realize_beam_faithful` gate. The optimization telemetry may differ; the
behavioral evidence, not loss/gradient magnitude, is the basis for saying that
the bug's causal behavioral effect was not demonstrated on this split.

Historical sources, checkpoints and reports remain read-only. New experiments
record this method in their own versioned artifacts; the principle does not
authorize editing old results.
