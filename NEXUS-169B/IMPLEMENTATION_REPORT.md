# NEXUS-169B implementation report

## Status

**IMPLEMENTED_NOT_RUN.** No training/inference executed by coding agent.

## Purpose

Implement R169-B matched real-language comparison per audit169 design and owner
direction ("want to know where we stand versus Transformer"; no external
curriculum yet). Read-only comparison on frozen per-item results for
Transformer 164B/166B, historical native 167R2, and honest current-native-
chain unsupported arm; structured-evidence reference 163AR1 included
separately. No new training/architecture/Transformer runtime.

## Files (all new)

- `compare169b.py`: loads frozen result rows per split, verifies row replay
  against stored aggregates, computes metrics and paired overlaps/deltas;
  never stores raw question text; selfcheck.
- `run.py`: verifies corpus/license/split metadata consistency across arms;
  loads/verifies 164B/166B/167R2 summaries/rows; runs paired comparisons;
  writes honest current-native-chain unsupported/abstain arm; records 163AR1
  structured reference and controlled synthetic references; frozen chain
  retention/integrity via reused read-only R12 helpers; lineage/core/
  checkpoints/native access/retention; summary/REPORT/manifest/results.zip.
- `AGENTS.md`, `README.md`, `IMPLEMENTATION_REPORT.md`.

## Expected findings

- Sealed e2e: 166B ~55.72%, 164B ~51.29%, 167R2 ~20.66%; dev e2e 166B ~61.80%,
  164B ~60.52%, 167R2 ~24.89%; SVAMP e2e 164B ~10.7%, 166B ~10.3%, 167R2 ~5.1%;
  exposed-50 e2e 0% for all three stored arms.
- Paired: 166B vs 164B sealed e2e ~+4.43pp; 167R2 vs 166B sealed e2e ~−35.06pp;
  structured spec native 163AR1 100% dev/sealed given structured evidence.
- Current validated chain raw-language arm: unsupported/abstain 0/N;
  capability_result=FAIL on raw real-language scope; protocol gates true;
  provenance VERIFIED; promotion NONE.

## Owner command

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-169B\run.py --license-ack --out .\NEXUS-169B\runs\r169b-real-language-v1
```
