# NEXUS-113R1 design notes

## What is isolated

### Proposal 1 — verifier/selection fix

The NEXUS-113 teacher was weaker than active: teacher parse 136/160, constraints 144/160, color present 0/16; active constraints 160/160. Stage-A selection used aggregate parse/constraints and picked step 512 where the color head was dead (step 256 had partial color). NEXUS-113R1:

- adds an **attribute-floor** term to Stage-A/Stage-B checkpoint selection (worst present/absent accuracy across `@type`/`@color`);
- allows the **active parser** to be the verifier/reranker for beam realization and contract probes (still a learned parser, not external oracle; teacher remains reported as frozen reference).

Arm `original` keeps the NEXUS-113 split and changes only verifier/selection.

### Proposal 2 — shifted split to remove relation confound

In NEXUS-113, `@which_entity` is shared for possession and containment, and study had `which X does not ...` only for possession; held-out containment-negative therefore failed relation 0/16 despite correct constraints/intent/structure/polarity/arguments. Arm `shifted`:

- includes all `@which_entity` factor combinations in study (both uncolored and colored containment negative templates 15/17, plus possession 18/19);
- holds out `(@statement, @containment, @there_in, @negative)` instead;
- keeps all other mechanisms and the fixed active verifier for direct comparison with arm `original`.

Study shifted: 19 templates / 304 rows / 144 matched pairs / 17 factor combos; dev/exam: 20 templates / 160 rows, fresh disjoint vocabularies; held-out 8 rows in exam, 8 in dev.

## Evaluation

Both arms report active parse, frozen Stage-A parse, selected verifier parse, greedy/top-reverse/verified/oracle realization, and contract-v2 probes (locker/bag positive+negative, red/blue, red box/bag, person/worker) including constraint-token fidelity. Fresh dev/exam vocabularies avoid reusing the opened NEXUS-113 exam. Promotion remains `NONE`.
