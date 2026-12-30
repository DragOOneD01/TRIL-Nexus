# NEXUS-117R1 implementation report

## Status

**IMPLEMENTED_NOT_RUN.** The coding agent prepared source and owner command only;
no training, preparation or examination was executed. NEXUS-117 and all earlier
artifacts remain read-only. The first owner NEXUS-117 run (`hierarchy-v4.1`)
failed after 64 parse updates with `KeyError: 'type_category_rate'`; this
revision addresses that defect without changing the scientific hypothesis.

## Reused competencies and parent lineage

- `NEXUS-115/model115.py` `Factor115` 128x2 transducer, argument-only masking
  and open-predicate morphology path; `NEXUS-113/model113.py` Semantic Contract
  v2 heads/constraints; `NEXUS-115/corpus115.py` 20 factorized templates and
  predicate split; `NEXUS-115` held-out combination
  `(@statement, @containment, @there_in, @negative)`.
- `NEXUS-114R1/epistemic114r1.py` `frame_mismatch` for faithful realization;
  `model111r1.beam_realize` and `model110.realize_semantic` for reverse probes.
- Frozen native core via `study091r4.setup` only for device/Academy dimensions
  and `core.unchanged()` checks; no native core weights or historical language
  checkpoints are modified.

## Revision fixes

1. **Metric KeyError.** NEXUS-117 `model117.parse_metrics` emitted
   `type_category_exact_rate` and `item_category_exact_rate`, while
   `train117._train_parse`/`_train_reverse` and `exam117` gates read
   `type_category_rate`/`item_category_rate`. NEXUS-117R1 emits both names and
   selection uses the explicit exact-rate fields.
2. **Category-blind fresh splits.** NEXUS-117 `hierarchy-v4.1/prepared/seal.json`
   showed development/exam had only `@fruit` items (120/120) and no `@animal`
   queried entities. NEXUS-117R1 interleaves subtype pools by category and
   rotates offsets per template; `lessons117r1.prepare` fails closed unless
   development and exam contain every type and item category label.

## New capability

- Expanded hierarchical corpus with container/person/animal queried entity
  subtypes and fruit/object item subtypes.
- Two auxiliary heads on raw token lexical+shape+char-ngram features:
  `type_category` and `item_category`; shared category embeddings condition
  realization context; type/item exact identity still uses the existing copy
  pointer and Semantic Contract v2 constraints.
- Matched training-order experiment:
  - `curriculum`: identity/category positives -> which-entity subtype contrast
    -> full compositional study;
  - `direct`: full study from step 0.
  Both arms share model architecture, study/dev/exam, seed, optimizer, losses
  and budget; only batch-order curriculum differs.

## Files

| File | Responsibility |
|---|---|
| `corpus117r1.py` | expanded hierarchical corpus, categories, balanced coverage, sampling |
| `lessons117r1.py` | split seals, held-out/disjointness/vocabulary/category checks |
| `model117r1.py` | `Factor117` category heads, category-aware metrics and beam evaluation |
| `train117r1.py` | matched parse/reverse training for direct and curriculum arms |
| `exam117r1.py` | cold examination, subtype contract pairs and open-lexeme probes |
| `probes117r1.py` | sibling subtype/category contrast pairs and open-lexeme enrichment |
| `run.py` | owner entry point, cold child processes, report and archive |

## Limits and gates

- The experiment is synthetic and diagnostic; `promotion` remains `NONE`.
- Acceptance gates are diagnostic thresholds only (same >=0.80/0.70 scale as
  NEXUS-115): parse/novel parse/constraints/arguments, type/item category
  accuracy, realization faithful, contract hierarchy distinctness and subtype
  fidelity, plus `historical_unchanged`.
- A finding that `curriculum` beats `direct` would support the owner's
  training-order hypothesis on this synthetic domain only. A tie, reversal,
  failure or OOV-subtype failure must be reported honestly.
- NEXUS-115 open-lexeme predicates (`retain`, `enclose`) are reported
  separately as a ceiling probe; this version does not add dynamic OOV entity
  masking (deferred until external dynamic-binding artifacts are available).
