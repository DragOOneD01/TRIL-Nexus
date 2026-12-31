# NEXUS-167R3R1 implementation report

## Status

**IMPLEMENTED_NOT_RUN.** No training/inference executed by coding agent.

## Root cause from NEXUS-167R3

Startup selfcheck failed before training:

```text
stage_l selfcheck failed: {'forward_shape': True, 'live_mask': True,
'variants_count': True, 'predictions_shape': False, 'baselines_present': True}
```

`_predict_batches` returns predictions `[variants, positions]` = `[8,5]` in the
selfcheck fixture, while the fixture asserted shape `[8]`. Production evaluation
code was not affected; only the selfcheck fixture was wrong.

## Fix in fresh R3R1

- `stage_l.py`: imports NEXUS-167R3/stage_l.py read-only under a private module
  name, reexports all functions/classes, replaces only `selfcheck()` with the
  correct `(variants, width)` prediction-shape assertion.
- `run.py`: executes NEXUS-167R3/run.py read-only with HERE/VERSION switched to
  NEXUS-167R3R1; no W/P/C; threshold 0.40 unchanged.
- No earlier file edited.

## Owner command

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-167R3R1\run.py --device cuda --license-ack --out .\NEXUS-167R3R1\runs\stage-l-diagnostic-r1-v1
```
