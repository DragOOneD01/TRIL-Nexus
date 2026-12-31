# NEXUS-154A implementation report

## Status

**IMPLEMENTED_NOT_RUN.** No training/inference executed by coding agent.

## Purpose

Owner asked to return to our pre-René method and compare with the current
post-René path. From repository artifacts, pre-René method = NEXUS-151
(frozen synthetic slot-program curriculum model + transparent quantity
extraction + slot verification + stepwise planner/native agreement + active
abstention; no evidence-graph/J1-J8, no real-corpus training). Current path =
NEXUS-153CR3R1 real-corpus continuation checkpoint.

NEXUS-154A provides a controlled head-to-head comparison without retraining:

- same approved ASDiv/MAWPS corpus and salted split (`NEXUS-153CR3`)
- same dev-only safety calibration policy (`wrong <= correct`; fallback
  abstain-all)
- same runtime/verifier/planner; no weight/threshold training
- same exposed-50 regression and SVAMP observed regression
- per-arm metrics: correct/wrong/active abstentions, raw top candidate
  executable/correct, raw program exact, per root-op/type, calibration, plus
  pre-René original-threshold 0.8 metrics
- paired transitions if current checkpoint exists.

If `NEXUS-153CR3R1` checkpoint is absent, script reports pre-René arm only and
`current_arm_available=False` (status `PARTIAL_OR_INCOMPLETE`, provenance
`UNKNOWN`), rather than fabricating a current result. No GSM8K test access, no
external LLM, no SVAMP challenge training, no raw third-party text in
artifacts, `promotion = NONE`.

## Files

- `compare154a.py` — signature parser/selfcheck, frozen checkpoint loader,
  dataset evaluation, safety calibration reuse from read-only 153CR3R1,
  paired comparison, historical integrity/access/retention gates, report and
  archive writer.
- `AGENTS.md`, `README.md`, `IMPLEMENTATION_REPORT.md`.

## Owner command

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-154A\compare154a.py --device cuda --license-ack --out .\NEXUS-154A\runs\pre-rene-vs-current-v1
```

Run NEXUS-153CR3R1 first (fresh folder) if its checkpoint does not already
exist, or pass `--current-ckpt <path>`.
