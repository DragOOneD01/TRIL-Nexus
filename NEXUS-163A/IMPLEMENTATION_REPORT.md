# NEXUS-163A implementation report

## Status

**IMPLEMENTED_NOT_RUN.** No training/inference executed by coding agent.

## Purpose

Answer where we stand after 162A: is the remaining ceiling natural-language
grounding or spec-to-program/native execution? Run structured-evidence arm and
raw-language arm on the same real salt=NEXUS-158A dev/sealed rows; decompose
162A errors; audit 8-contract HRL catalog vs 162A's 4 operation prototypes.

## Files

- `diagnostic163a.py`:
  - loads frozen 162A summary/checkpoint (SHA verified), frozen 157A
    `evidence157a.serialize_evidence/build_evidence_from_tokens` and strict
    `synthesis157a.synthesize_native`, 152B `grounding152b`, 151 slot runtime;
  - Arm A structured spec metrics; Arm B raw 162A metrics (dev/sealed single-op
    and full); 162A raw error analysis on dev/sealed single-op (op/left/right/
    swapped categories, accepted/abstained wrong);
  - HRL catalog audit: `nexus021r1.CATALOG` contract names/count + 144B/145B/
    146 summaries; exposed-50 + SVAMP observed regression;
  - historical lineage/core/checkpoint/access/retention gates; output
    `summary.json`, `comparison.json`, per-set results, `REPORT.md`,
    `results.zip`; no raw text; `--license-ack`; `promotion = NONE`.
- `AGENTS.md`, `README.md`, `IMPLEMENTATION_REPORT.md`.

## Limits

Arm A receives structured evidence spec (from curriculum), Arm B receives raw
language only; this separates backend capability from grounding but is not a
same-architecture full HRL-loop test. 162A covers single-op only; multi-step
sealed rows reported full separately. SVAMP/exposed-50 observed regression only;
no training/GSM8K/LLM/Colab; no promotion.

## Owner command

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-163A\diagnostic163a.py --device cuda --license-ack --out .\NEXUS-163A\runs\grounding-diag-v1
```
