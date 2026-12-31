# NEXUS-167R3R2 implementation report

## Status

**IMPLEMENTED_NOT_RUN.** No training/inference executed by coding agent.

## Root cause from R3R1 run

```text
RuntimeError: The size of tensor a (12) must match the size of tensor b (1895)
```

`stable_accuracy` obtained raw predictions `[variants, width]` from
`_predict_batches` and compared them to `[variants]` targets. The evaluation
must select the predicted char at each variant's masked position. The legacy
metric had the same issue (broadcast [N,width] vs [N] target).

## Fix in fresh R3R2

- `stage_l.py` wrapper:
  - loads NEXUS-167R3/stage_l.py read-only;
  - `stable_accuracy`: `raw.gather(1, positions.unsqueeze(1)).squeeze(1)` then
    compare to targets; preserves bootstrap CI/SE and strata;
  - `legacy_single_mask_accuracy`: same gather at recorded masked position;
  - selfcheck verifies raw shape + stable eval works on a small fixture;
  - corrected functions are assigned into the legacy module globals so
    `train_arm` (defined there) calls the fixed ones.
- `run.py`: executes NEXUS-167R3/run.py read-only with HERE/VERSION switched to
  R3R2; Stage-L-only, threshold 0.40 unchanged, no W/P/C.

## Owner command

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-167R3R2\run.py --device cuda --license-ack --out .\NEXUS-167R3R2\runs\stage-l-diagnostic-r2-v1
```
