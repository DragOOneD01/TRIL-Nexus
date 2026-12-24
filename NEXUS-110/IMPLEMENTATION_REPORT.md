# NEXUS-110 implementation report

## Status

**IMPLEMENTED_NOT_RUN.** The coding agent did not execute training or
examination. The owner runs the command in `README.md`.

## Files

| File | Responsibility |
|---|---|
| `corpus110.py` | Balanced 15-template study plus 168 matched polarity counterfactual pairs; reuses frozen NEXUS-109R1 templates/dev/exam |
| `lessons110.py` | Prepared splits, pair validation, held-out/unseen-overlap checks and seal |
| `model110.py` | `Factor110` with entity-masked parse, factor-specific attention, factor heads, additive factor embeddings, contrastive helpers; `Flat110` baseline; evaluation with confusions |
| `train110.py` | Paired batch training, contrastive/invariance losses, selection and checkpoint restore |
| `exam110.py` | Separate-process cold exam comparing factorized and flat models |
| `run.py` | Owner entry point, manifest, reporting and archive |

## Integrity notes

- NEXUS-109 and NEXUS-109R1 files are read-only inputs; none were modified.
- Study excludes `(@ask_owner, @containment, @which_container, @negative)` and
  the pair validation enforces that counterfactual pairs differ only in polarity.
- Dev and exam partitions are reused from NEXUS-109R1 and retain unseen
  owner/item/quantity vocabularies.
- Transformer remains 128x2; no external LLM; frozen core checked unchanged.
- Promotion remains `NONE`.
