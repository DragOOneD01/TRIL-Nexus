# Language Category Curriculum Note — Owner Insight

**Recorded from the project owner on 2026-12-25 as a research hypothesis for the next language curriculum/training version.**

> Iar la problema cu limba am găsit soluția de la 152/160. În momentul de față i se spune `locker` și răspunde `bags`, dacă înțeleg bine. Trebuie antrenat în așa fel încât să înțeleagă `locker`, `bags`, altele = containers, dar diferite tipuri; `cats` și `dogs` și altele = animale, dar diferite animale; `apples`, `pears` și altele = fructe, dar diferite tipuri de fructe și așa mai departe. Poate descoperirea acestui om despre antrenarea la matematică ne va ajuta și în limbaj.

## Hypothesis

The remaining 152/160 language errors are not merely a surface-copy or beam-ranking issue. The translator needs a learned **hierarchical type representation**:

- `locker`, `bag`, `basket`, `jar`, `crate`, `shelf` are all **containers**, but are distinct container subtypes;
- `cat`, `dog`, and other animals are all **animals**, but distinct animal subtypes;
- `apple`, `pear`, and other fruits are all **fruits**, but distinct fruit subtypes;
- the model must preserve subtype identity (`locker` must not collapse to `bag`) while transferring shared role/category structure across subtypes and compositional frames.

This mirrors the owner's mathematics training observation in
[`TRAINING_ORDER_PRINCIPLE.md`](TRAINING_ORDER_PRINCIPLE.md): curriculum order and
bridging tasks determine whether competencies share a geometric structure or
form isolated structures that fail to combine.

## Proposed curriculum analogy

Mathematics order described by the owner:

1. counting;
2. addition;
3. skip counting (bridge between additive and multiplicative structure);
4. multiplication.

Language analogy to test in a future version:

1. **Ground individual type words** with their observable entities/attributes;
2. **Ground broad categories** (`container`, `animal`, `fruit`, ...) and shared
   role/property structure;
3. **Subtype contrast / sibling discrimination** (`locker` vs `bag`, `cat` vs
   `dog`, `apple` vs `pear`) with shared supertype and preserved subtype token;
4. **Compositional frames** using category-level and subtype-level expressions
   (`which locker contains ...`, `which container contains ...`, negative and
   positive polarity, quantity and color constraints);
5. **Transfer tests** on held-out subtype words and combinations.

The important design point is to train a **shared representation** where
category-level commonality and subtype-level identity coexist, rather than
training isolated lookups or separate per-word answer rules. Any category
curriculum examples, interface schemas and evaluation probes must remain
separate from runtime inference; no hardcoded phrase-to-answer map is allowed.

## Status

This is an owner research hypothesis to be tested in a **new versioned
experiment**. It does not modify, promote or reinterpret NEXUS-115/NEXUS-116
artifacts. The current reported numbers remain diagnostic (`promotion NONE`,
human audit pending).
