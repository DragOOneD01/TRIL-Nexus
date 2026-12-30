# NEXUS-132 design — Semantic Contract v3

## Question

Can a new transducer with an explicit fine-grained relation representation
preserve distinctions that Semantic Contract v2 collapsed? This is a new
contract version, not another audit of frozen v2 checkpoints.

## Contract v3

Relations:

- possession-like: `@ownership`, `@keeping`, `@contact`, `@holding`;
- containment-like: `@containment`, `@storage`, `@housing`, `@enclosure`.

Each relation has a canonical base/third predicate pair learned from study.
All templates include the predicate verb, so relation is not inferred from an
unexpressed template convention. The old verbless v2 templates are removed
because they cannot encode a fine relation.

Factors remain `intent / relation / structure / polarity`; roles remain
`owner / item / quantity`; constraints remain `@type` and `@color`, now
covering fresh vocabularies per split.

## Splits and isolation

- Study: 432 rows, 208 matched polarity pairs, 26 paired groups + 2 positive
  held-out-query singletons. All eight relations appear.
- Development and exam: 448 rows each, 8 per template, fresh disjoint entity,
  type, color and quantity vocabularies; surfaces disjoint across splits.
- Held-out combination:
  `(@ask_owner, @enclosure, @which_entity, @negative)`, absent from study and
  present in development and exam.
- Exam is sealed; it is never loaded for selection. A separate process performs
  the cold exam and checks seal/custody.

## Model and mask

Fresh 128x2 factorized transducer from Base110 architecture, new factor heads
for eight relations, constraint heads, role pointers and copy/pointer reverse
decoder. No NEXUS-115/116R1 weights are loaded.

Parser input uses a contract-v3 structural grammar mask: open-class
argument/constraint words become `@ent`, while function words and the
predicate token are preserved. This is an explicit interface schema, not a
semantic answer table; predicate-to-relation mapping is learned from study.

## Training, selection and evidence

Staged parse -> reverse with:

- matched polarity counterfactual pairs;
- supervised factor contrastive loss and paired invariance (optimization
  telemetry only);
- parse replay during reverse stage;
- checkpoint selection on development behavior: novel/seen parse exactness,
  relation-class floor, attribute floor, arguments, greedy semantic roundtrip
  and greedy lexeme preservation.

Loss and gradient are emitted only as optimization telemetry; they are never
used as competence evidence, gates or promotion criteria.

## Examination

Cold sealed exam reports:

- structural-mask parser metrics and entity-mask diagnostic parser metrics;
- frozen Stage-A parse anchor metrics;
- greedy/beam realization verified by the frozen anchor parser;
- greedy/beam lexeme preservation and exact text;
- relation contrast probes (all within-group relation pairs) with parser
  distinction and greedy/beam lexeme preservation;
- held-out combination and negative statement controls;
- human audit CSV with pending human labels.

## Limits

- Synthetic contract-v3 domain; not general language.
- Human semantic labels are not yet present; the audit sheet is an invitation
  for independent human evaluation, not a completed ground truth.
- This is a diagnostic training experiment, not promotion. `promotion=NONE`.
- No HRL Frontier substitution for language components; HRL authority remains
  untouched.
