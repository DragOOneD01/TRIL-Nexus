# NEXUS-153CR3R1

Syntax fix release for NEXUS-153CR3. Root TRIL-Nexus instructions apply;
NEXUS-153CR3 and all earlier versions/runs are read-only.

- 153CR3 failed at parse time with `SyntaxError: invalid syntax. Perhaps you
  forgot a comma?` at line 298 (`_write(out / 'training-manifest.json', dict(`)
  because the `_write(...)` call was missing its closing parenthesis after the
  `dict(...)` arguments.
- R1 adds the missing `)` in the copied `run.py`, updates version/folder
  provenance assertions to `NEXUS-153CR3R1`, and requires a fresh output
  folder. Training/evaluation/license/split/calibration logic is unchanged.
- Reuses read-only 153CR2 corpus parser (`real_curriculum153c.py`) and frozen
  NEXUS-151 slot checkpoint as warm-start parent (grammar reuse; parent SHA
  checked). Earlier 153C/CR2 sealed splits were observed and are never used as
  unseen evaluation here; salted split salt remains `NEXUS-153CR3`.
- Adds `curriculum153cr3.py`: salted deterministic hash split into fresh
  train/dev/sealed real split, re-exporting parser helpers, selfcheck.
- Adds `realmodel153cr3.py`: continuation training of the isolated parent slot
  model into a NEW checkpoint (`real153cr3.pt`), more steps (default 2600),
  dev early stop, and dev-only safety calibration: among verified dev
  candidates pick the threshold maximizing accepted correct subject to
  accepted wrong <= accepted correct; if none qualifies, abstain all
  (threshold > 1.0). Never modifies parent weights/thresholds/core.
- `run.py`: license acknowledgement gate; no SVAMP challenge/GSM8K training;
  official GSM8K test sealed; exposed-50 diagnostic excluded from training and
  evaluated only as regression; SVAMP observed regression beam-1; no raw
  third-party question text in artifacts; `promotion = NONE` pending human
  semantic audit.
- New outputs under `NEXUS-153CR3R1/runs`.
