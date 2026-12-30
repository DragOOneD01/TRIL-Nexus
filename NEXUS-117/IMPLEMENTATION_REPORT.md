# NEXUS-117 implementation report

## Status

**IMPLEMENTED_NOT_RUN.** The coding agent prepared source and owner command only;
no training, preparation or examination was executed.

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
| `corpus117.py` | expanded hierarchical corpus, categories, coverage, sampling |
| `lessons117.py` | split seals, held-out/disjointness/vocabulary checks |
| `model117.py` | `Factor117` category heads, category-aware metrics and beam evaluation |
| `train117.py` | matched parse/reverse training for direct and curriculum arms |
| `exam117.py` | cold examination, subtype contract pairs and open-lexeme probes |
| `probes117.py` | sibling subtype/category contrast pairs and open-lexeme enrichment |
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
