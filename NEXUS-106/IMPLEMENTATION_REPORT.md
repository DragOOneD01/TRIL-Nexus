# NEXUS-106 implementation report

## Status

**IMPLEMENTED_NOT_RUN.** The coding agent did not execute training or
examination. The owner runs the command in `README.md`.

## Files

| File | Responsibility |
|---|---|
| `corpus106.py` | Study-only expanded response corpus |
| `lessons106.py` | Prepared splits/seal with NEXUS-106 provenance |
| `worker106.py` | Reverse106 plan-context worker, Hybrid106, base/prior loader |
| `policy106.py` | Stochastic utterance sampling, log-prob, verifiable reward |
| `train106.py` | Policy-gradient + supervised/replay training, selection, restore |
| `exam106.py` | Cold-exam adapter reusing NEXUS-094 examination logic |
| `run.py` | Owner entry point with historical, 100R1 and stage-A pins |

## Integrity

NEXUS-100R1 base and NEXUS-105 stage-A selected checkpoint are pinned read-only.
Only the reverse worker learns; forward parser weights are frozen. Promotion
remains `NONE`.
