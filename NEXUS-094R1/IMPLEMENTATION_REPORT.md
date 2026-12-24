# NEXUS-094R1 implementation report

## Status

**IMPLEMENTED_NOT_RUN.** The coding agent did not execute preflight, training,
examination, interaction or any functional Python command. The owner runs the
single command in `README.md`. No NEXUS-094R1 result is claimed here.

## Parent and reuse

- Structural parent and weight parent: NEXUS-093 owner-run step 2048
  (`5af2dab7412c5fca57bb5368afa862c497f17c83666d44b513f612a051b77767`).
- Reused read-only by import: NEXUS-094 `language094`, `lessons094`,
  `cognition094`, `exam094`, `train094` helpers; NEXUS-093 translator and
  supervision; 081/R9 decoder; frozen 090R3 cognition/Frontier; 087 dialogue;
  010 memory; historical retention artifacts.
- NEXUS-094 is not used as a weight parent and its failed run is not resumed.
- Historical 093 and 094 source files are pinned in `run.py` and verified before
  and after execution.

## Changes

| File | Responsibility |
|---|---|
| `language094r1.py` | Batched pointer-marginal supervision with per-example loss; vocabulary expansion includes all study tokens |
| `lessons094r1.py` | Authored study paraphrases and claim sequences; development, reverse-development and sealed exam unchanged from NEXUS-094 |
| `train094r1.py` | Balanced 8-example study batches + 2 replay examples, lr 3e-4 with 64-step warmup, raw-development checkpoint selection, strict zero-false-positive calibration |
| `exam094r1.py` | Adapter binding NEXUS-094 cold examination logic to R1 restore/parent/expansion and R1 reopen child |
| `run.py` | Owner entry point, historical 093/094 pins, cold child process, archive and report |

## Acceptance and rejection

- Run status is determined by the real cold-exam gates; this release never
  promotes automatically (`promotion=NONE`).
- Compare against NEXUS-094 owner-run-v2: selected step and threshold, raw dev
  forward/reverse/replay at milestones, per-family dev/exam raw and grounded
  counts, calibration false positives, linguistic retention regressions and
  dynamic gates.
- Reject if study/development/exam overlap check fails, any pinned historical
  file changes, any loss is non-finite, or the cold exam custody check fails.
- A failure remains reported as FAIL; do not weaken gates or promote from
  synthetic success.
