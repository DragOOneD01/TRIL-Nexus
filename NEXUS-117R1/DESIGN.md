# NEXUS-117R1 design — hierarchical type curriculum

## Hypothesis

The remaining NEXUS-115/116 type problem is not only a copy-pointer issue. A
useful language interface must represent both:

1. **shared category structure**: locker/bag/basket are containers;
   cat/dog/bird are animals; apples/pears/plums are fruits;
2. **distinct subtype identity**: `locker` must remain `locker`, not `bag`;
   `cat` must remain `cat`, not `dog`; `apples` must remain `apples`, not
   `pears`.

The owner's mathematics order insight (counting -> addition -> skip counting ->
multiplication shares one geometric structure) motivates a language curriculum
that first grounds category/identity, then sibling-subtype contrast, then
compositional frames.

## Revision changes (NEXUS-117 -> NEXUS-117R1)

NEXUS-117's first owner run trained 64 updates of the curriculum parse stage and
then failed in selection with `KeyError: 'type_category_rate'`. The metrics
emitted `type_category_exact_rate`/`item_category_exact_rate`, while selection
and examination gates read `type_category_rate`/`item_category_rate`. That is
fixed in `model117r1.parse_metrics` with consistent aliases; no training logic,
model architecture or gate thresholds changed.

Inspection of the sealed `hierarchy-v4.1/prepared/seal.json` also revealed that
the development and exam splits contained only `@fruit` items and no `@animal`
queried entities, because `_sample_rows` walked the first six entries of each
pool. `corpus117r1` now interleaves subtype pools by category and rotates the
offset per template, and `lessons117r1.prepare` rejects any development/exam
split missing a required type or item category.

## Reuse inventory

- Native cognition: HLR/HRL, Frontier, binding, verification/recovery, memory,
  epistemic investigation, Academy and native execution are preserved through
  the existing frozen core setup; this version changes only the language
  experiment and keeps the native core read-only.
- Language architecture: `Factor115` 128x2 transducer, Semantic Contract v2
  `(attribute,value)` constraints, factor-specific attention, copy pointers,
  argument-only masking and OOV predicate char n-grams from NEXUS-115.
- Evaluation safeguards: `frame_mismatch <= 1` strict faithful metric,
  `semantic_key` exactness, `core.unchanged()`, cold child exam and `promotion
  NONE`.

## Changes

### Corpus (`corpus117r1.py`)

- Retains all 20 templates and held-out combination from NEXUS-115.
- Adds category-labelled subtype pools:
  - containers: box, bag, basket, jar, crate, shelf, locker, chest, barrel, can,
    bin, case, drawer;
  - person/animal queried types: person, worker, child, student, farmer, clerk,
    driver, doctor, nurse, cat, dog, bird, horse, rabbit;
  - items: fruit (apples, pears, plums, peaches, cherries, bananas, oranges,
    lemons) and object (books, coins, stones, pens, cups, keys, tokens, seeds).
- Adds row fields `type_category` (`@container/@person/@animal/@none`) and
  `item_category` (`@fruit/@object`).
- Study covers all entity/type/item/color/quantity tokens used by dev/exam;
  surfaces are disjoint; dev/exam include the held-out negative template.
- Development/exam sampling is category-balanced and rotated per template, and
  preparation verifies every category label is present.

### Model (`model117r1.py`)

- `Factor117(Factor115)` adds two small linear heads on raw token features
  (`word + shape + char 3/4-gram`) pooled by the existing type-constraint and
  item role attention:
  - `type_category_head` -> 4 classes;
  - `item_category_head` -> 2 classes.
- Shared learned category embeddings (`type_category_embed`,
  `item_category_embed`) are added to the realization factor context.
- Parse encoder masking, factor heads, constraint pointers and copy identity
  remain unchanged; exact `@type` token is still copied by position.
- `semantic_key` includes `type_category` and `item_category`, so parse exact
  and realization roundtrip measure hierarchy as well as subtype fidelity.
- `parse_metrics` emits both `*_exact_rate` and short `type_category_rate` /
  `item_category_rate` aliases.

### Training (`train117r1.py`)

Two matched arms, same vocabulary, seed, optimizer, losses and updates:

- **direct**: full study from step 1 (control);
- **curriculum**:
  - first third: positive `@subject_verb_object` + `@which_entity` rows
    (identity/category grounding);
  - second third: all `@which_entity` rows, positive and negative (subtype
    contrast);
  - final third: full study with compositional frames.

Loss = existing parse/factor/constraint/role loss + category cross-entropy +
factor supervised contrastive + pair invariance + category supervised
contrastive; reverse phase adds reverse NLL + parse replay.

### Cold examination (`exam117r1.py`)

- Separate `--mode exam` child process per arm.
- Reports parse exact, novel-combo parse exact, constraints, type/item category
  exactness, realization (greedy/beam verified/beam faithful), contract pairs for
  sibling subtypes (locker vs bag, cat vs dog, red vs blue, apples vs pears,
  fruit vs object), open-lexeme OOV predicate probes and
  `historical_unchanged`.
- Promotion always `NONE`; synthetic results are not general language
  competence.
