# NEXUS-113 design notes

## Contract v2

The NEXUS-112 audit showed that `which locker does not contain 24 shells?`
and `which bag does not contain 24 shells?` had identical schema keys because
`owner=@none` for `@ask_owner`. The repair is not a dedicated container slot.

Instead, the sought entity has a generic list of constraints:

- `searched_entity` stays the unknown answer variable (`owner=@none` for ask-owner);
- `constraints` is a set of `(attribute, value)` pairs;
- initial attribute schema: `@type` and `@color`;
- values are copied from utterance tokens via pointer binding;
- `@which_entity` replaces `@which_container` and is shared by containment and possession WH-questions.

Examples:

| Utterance | Constraints |
|---|---|
| `which locker does not contain 24 shells?` | `@type=locker` |
| `which red box contains 3 apples?` | `@type=box, @color=red` |
| `which person has 3 apples?` | `@type=person` |
| `alice has 3 apples.` | none |

## Corpus

Study has 18 templates / 288 rows and 128 matched positive/negative pairs.
The held-out factor combination is `(@ask_owner, @containment, @which_entity,
@negative)`; both uncolored and colored surface variants are excluded from
study. Development and exam have 20 templates / 160 rows each with unseen
lexical values and include the held-out combination.

## Model and training

`Factor113` keeps the compact 128x2 transducer and adds:

- factor-specific attention and four factor heads as before;
- generic constraint attention queries for each attribute;
- per-attribute presence (absent/present) and pointer-copy value heads;
- semantic source sequence for reverse includes `@constraint <attr> <value>` pairs;
- staged parse->reverse training with frozen Stage-A parser verification and copy/binding.

Entity masking is extended to constraint values so training and unseen-value
evaluation use the same generic placeholder behavior; raw words remain
available for pointer copying.

## Evaluation

Cold exam reports parse/constraints/arguments and greedy/beam realization on
the 20-template exam, plus direct contract-v2 probes: locker vs bag (positive
and negative), red vs blue box, red box vs red bag, and person vs worker.
Each probe tests schema distinction, parse exactness, beam verification and
whether the original constraint token is preserved by realization.
Promotion remains `NONE`.
