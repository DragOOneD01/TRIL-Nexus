# NEXUS-119 implementation report

## Status

**IMPLEMENTED_NOT_RUN.** The coding agent prepared source, lesson generation,
replay training and owner command only; no training or evaluation was executed
by the coding agent.

## Files

| File | Responsibility |
|---|---|
| `corpus119.py` | new synthetic train/dev lesson disjoint from frozen probes |
| `model119.py` | `Factor119` = Factor115 + hybrid structural parse masking |
| `train119.py` | frozen baseline loading, new_only/replay training, retention-aware selection, frozen-probe evaluation |
| `run.py` | owner entry point, report/summary/archive |
| `AGENTS.md`, `README.md`, `DESIGN.md` | scope, command and design |

## Reuse

- NEXUS-115 frozen parse checkpoint, old prepared study/dev and sealed hashes.
- NEXUS-118 `dynamic118` hybrid mask/encoder and `probes118` 51 frozen probes.
- NEXUS-007 REPLAY principle: old supervised examples mixed with new batches at
  weight 0.5 and retention-aware selection.
- Frozen native core via `study091r4.setup` for device and `core.unchanged()`.

## Expected limitations

- The new lesson is synthetic and uses unseen entity tokens not in the frozen
  vocabulary; role/constraint pointers must copy them and predicate shape/
  character n-grams must carry the new verb signal.
- OOV `enclose`/`retain` semantics are not taught by this lesson and may remain
  an honest failure; the experiment tests whether new lesson/replay helps the
  structural `which_entity` relation hop without claiming semantic grounding.
- No sealed exam, no external LLM, no production promotion; `promotion NONE`.
