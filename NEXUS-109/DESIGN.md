# NEXUS-109 design notes

## Hypothesis

NEXUS-108 failed because all negative-containment combinations were held out,
so factor representations never observed their interaction. NEXUS-109 tests a
balanced compositional setup:

- all individual factor values are seen;
- 15/16 factor combinations are seen in study;
- exactly one combination `(containment, ask_owner, which_container, negative)`
  is held out;
- factorized heads + additive factor embeddings provide a compositional context
  for realization, while copy/binding keeps owner/item/quantity explicit.

## Model

`Factor109` = 128x2 TransducerR9 + four factor heads + role pointers + four
small factor embedding tables whose sum is passed as the encoder context for
reverse decoding. `Flat109` = same architecture with one joint combo head.

## Metrics

Overall and novel/seen split: parse exact, per-factor accuracy, argument
binding, semantic realization; comparison against flat baseline. Promotion
remains `NONE`.
