# NEXUS-117R2 implementation report

## Status

**IMPLEMENTED_NOT_RUN.** The coding agent prepared source and the owner command;
no training, preparation or examination was executed. NEXUS-117R1 and all
earlier artifacts remain read-only.

## Reused components

- NEXUS-117R1: `corpus117r1` data/category pools and splits, `Factor117`
  category heads, `parse_metrics`, `semantic_key`, probes and cold-exam
  contract.
- NEXUS-116R1: `realizer116` decomposition (positive-normalized base realizer
  + learned polarity edit), adapted as `realizer117r2.py`.
- NEXUS-115/113: Factor115 transducer, Semantic Contract v2 constraints,
  open-predicate masking and predicate split.
- NEXUS-114R1: `frame_mismatch` faithful metric.
- Frozen native core through `study091r4.setup`; no native weights modified.

## Revision changes

1. `_stage_pools` identity stage includes all positive study rows, including
   positive `@there_in`; `_pool_for_step` uses 1/4, 1/4, 1/2 allocation
   (64/64/128 for 256 updates).
2. `_train_compose` reuses the NEXUS-116R1 base + polarity-edit objective and
   `greedy_evaluate` selection; the final cold exam uses composed candidates.
3. All data, seed, beam, splits and model architecture remain matched to
   NEXUS-117R1.

## Files

| File | Responsibility |
|---|---|
| `model117r2.py` | `Factor117R2` wrapper over validated Factor117 |
| `lessons117r2.py` | fresh prepared splits/seal using the same category-balanced corpus |
| `realizer117r2.py` | decomposed faithful realizer adapted for category-aware semantics |
| `train117r2.py` | matched curriculum/direct parse + composed training |
| `exam117r2.py` | cold composed exam and contract/open-lexeme reporting |
| `probes117r2.py` | re-export of frozen NEXUS-117R1 probes |
| `run.py` | owner entry point, child exam custody, report and archive |

## Limits

- Synthetic diagnostic domain only; `promotion` remains `NONE`.
- The run is expected to be somewhat slower than NEXUS-117R1 because the
  composed phase evaluates base and edit sequence losses; hardware remains
  bounded to the local GTX 1060 / 16 GB RAM.
- Human audit of the 57 NEXUS-116R2R1 items remains a separate pending step.
- No external LLM, no runtime phrase lookup, no new external dependency.
