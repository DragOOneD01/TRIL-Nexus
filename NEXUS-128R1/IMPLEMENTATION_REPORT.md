# NEXUS-128R1 implementation report

## Status

**IMPLEMENTED_NOT_RUN.** Coding agent prepared source/docs only; no training,
inference or evaluation was executed.

## Files in `NEXUS-128R1`

- `selector128r1.py` — candidate-local graph builder + HRL Frontier selection
  using NEXUS-128 `LocalRelationalSelector`; revision tie-preserving readout.
- `inventory128r1.py` — Step A wrapper + revision audit.
- `run.py` — reuses NEXUS-142R2/143R1 streams read-only, compares external
  baseline vs HRL-selected stages, writes final journal, runs query checks and
  integrity/native gates.
- `AGENTS.md`, `README.md`, `DESIGN.md`, `IMPLEMENTATION_REPORT.md`.

## Guardrails

- This is NEXUS-128R1, not NEXUS-144; NEXUS-144+ reserved for natural language.
- Reuses NEXUS-128/126 architecture, NEXUS-143/142R2/141 streams/probes and
  NEXUS-136R4 direct-frozen checkpoint read-only.
- Frozen HRL Frontier config: frozen True, zero new parameters, zero weight
  updates; no Python fallback/ranking.
- No external LLM, no internet, no training; all checkpoints read-only;
  `promotion = NONE`.

## Owner command

From `F:\Project Wall-E\components\TRIL-Nexus` (fresh output):

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-128R1\run.py --device cuda --out .\NEXUS-128R1\runs\hrl-selection-v1
```
