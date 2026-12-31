# NEXUS-153CR3R1 implementation report

## Status

**IMPLEMENTED_NOT_RUN.** No training/inference executed by coding agent.

## Bug fixed

NEXUS-153CR3 failed before any training at Python parse time:

```
File "NEXUS-153CR3\run.py", line 298
    _write(out / 'training-manifest.json', dict(
SyntaxError: invalid syntax. Perhaps you forgot a comma?
```

Cause: the `_write(out / 'training-manifest.json', dict(...))` call lacked one
closing parenthesis after the dict literal. R1 copies all 153CR3 files into
`NEXUS-153CR3R1`, adds the missing `)`, updates provenance assertions/version
and output-folder guard to `NEXUS-153CR3R1`. No logic/protocol changed; failed
153CR3 folder preserved untouched.

## Motivation / changes over 153CR2

153CR2 completed with all integrity/core gates true but capability `PARTIAL`:
sealed real split 85 correct / 159 wrong / 29 abstentions; SVAMP 89/766/145;
exposed-50 0/41/9; dev threshold 0.7817 accepted 125 wrong answers. Diagnostics:
model under-trained (dev exact still rising at 1200/1200; 2039 train rows;
706k params), confidence calibration unsafe, no semantic verification beyond
executable slot program.

R3 changes (new version, old files untouched):
- `curriculum153cr3.py`: re-exports read-only 153CR2 real parser
  (`build_corpus`, `parse_real_row`, `split_manifest`) and adds salted
  deterministic split (`NEXUS-153CR3`) so the new sealed split is unobserved;
  selfcheck verifies base parser + nonempty/disjoint/deterministic split.
- `realmodel153cr3.py`: loads frozen NEXUS-151 slot checkpoint read-only as
  parent (same char/slot vocab and architecture), continues training with
  AdamW lr=0.0008, batch 32, default 2600 steps, dev early stop/restore best,
  writes new checkpoint `real153cr3.pt` with parent path/SHA; dev-only safety
  threshold calibration (max accepted correct s.t. accepted wrong <= accepted
  correct; fallback abstain-all threshold > 1.0).
- `run.py`: R1 runner with parent checkpoint SHA gate, salted sealed manifest
  hash, license gate, exposed-50 exclusion/regression, SVAMP observed
  regression at beam-1, saved results/report/archive, `promotion = NONE`.

## Files

- `curriculum153cr3.py`
- `realmodel153cr3.py`
- `run.py`
- `AGENTS.md`, `README.md`, `IMPLEMENTATION_REPORT.md`

## Guardrails / limits

No SVAMP challenge training; no GSM8K training/test access; official GSM8K test
sealed; exposed-50 excluded from training and used only regression; no external
LLM/hidden solver; owner must acknowledge upstream ASDiv/MAWPS license terms;
no raw third-party question text in run artifacts; parent/lineage checkpoints
read-only and SHA-checked; `promotion = NONE`. New sealed split is held out
from the approved real corpus distribution, not an external benchmark; SVAMP is
observed regression (153B baseline 5/1000). R3 reuses 151 slot grammar via
warm-start but keeps it frozen on disk; only the new isolated checkpoint learns.

## Owner command

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-153CR3R1\run.py --device cuda --license-ack --out .\NEXUS-153CR3R1\runs\real-train-v1
```
