# NEXUS-129 design — fresh language generalization and causal mask audit

## Question

Does the NEXUS-118 hybrid structural masking mechanism generalize on fresh
in-contract probes and contrast pairs, and does its effect causally depend on
the predicate-preserving mask rather than on a simpler heuristic?

## Scope discipline

NEXUS-129 stays inside Semantic Contract v2: intent, relation, structure,
polarity, owner, item, quantity, constraints @type/@color. It does not test
out-of-contract phenomena (category membership, tense, multi-relation,
ambiguity), does not train, and does not repair the historical NEXUS-116R1
pair_invariance bug.

## Probes

Fresh probes:
- fresh seen-lexicon combinations;
- new unseen entities, items, quantities, constraint values;
- new OOV predicate stems (`clutch/clutches`, `envelop/envelops`);
- fresh unseen inflection contexts (`keep/keeps`, `store/stores`,
  `house/houses`);
- contrastive pairs: owner, item, polarity, quantity, relation, constraint
  type, constraint color, role/intent.

Gold frames are scoring-only; mask proposal receives raw tokens only.

## Variants and causal ablations

Frozen NEXUS-115 and NEXUS-116R1 evaluated independently on:
- original;
- closed-class known verbs;
- hybrid structural;
- hybrid mask predicate too (removes predicate shape preservation);
- raw no mask.

## Metrics

- exact frame accuracy overall and by category;
- contrastive pair both-exact, prediction-distinct and exact-and-distinct;
- aggregate/ablation differences;
- checkpoint integrity before/after and historical core unchanged.

No promotion; synthetic diagnostic only.
