# NEXUS-147D implementation report

## Status

**IMPLEMENTED_NOT_RUN.** No network/training/inference executed by coding agent.

## Changes

- `t1_147d.py`: weighted reliability label policy, non-exact majority rule
  baseline, no-internet feature ablation, persisted case metadata.
- `t2_147d.py`: train/dev/exam color-item splits, manually authored natural
  exam phrasings, zero exact train-text overlap, per-case prediction records.
- `run.py`: preregistration file/hash before acquisition; live/snapshot gateway
  reuse from R1; per-case JSON; observability recomputation gates; integrity,
  native access/retention, HRL frozen, early stop, rule baseline and ablation
  gates; reports/archive.
- `AGENTS.md`, `README.md`, `IMPLEMENTATION_REPORT.md`.

## Guardrails

No external LLM; no hardcoded answers; all historical artifacts read-only;
CellBoundary principles credited in NEXUS-147C addendum (no code copied);
`promotion = NONE`; human semantic audit pending.

## Owner command

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-147D\run.py --device cuda --live --out .\NEXUS-147D\runs\d-v1
```
