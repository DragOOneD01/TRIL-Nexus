# NEXUS-160A implementation report

## Status

**IMPLEMENTED_NOT_RUN.** No training/inference executed by coding agent.

## Purpose

Read-only audit and integration plan for the pre-seq2seq architecture line
(136R4/144B/145B-R1/146R2) that produced the 100% cold exam and last good
frozen HRL/VM loop diagnostics; clarify that 158A/159A were not a restoration
of that architecture, and record verified interfaces/hashes/reports.

## Files

- `audit160a.py`: static AST/text/hash audit; target/symbol inventory;
  checkpoint/sidecar SHA verification (136R4 16 checkpoints + direct-frozen
  SHA); summary/report extraction for 136R4, 144B, 145B-R1, 146R2, 151,
  158AR1, 159A; architecture marker comparison (Factor136 vs seq2seq
  successors); writes `summary.json`, `architecture-inventory.json`,
  `REPORT.md`, `results.zip`; no training/inference/GSM8K/external LLM.
- `INTEGRATION_PLAN.md`: phased design for math concept/role interface
  (ConceptMemory/pointer), HRL-planned native loop, real-language interface,
  acceptance/rejection and known risks.
- `AGENTS.md`, `README.md`, `IMPLEMENTATION_REPORT.md`.

## Owner command

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-160A\audit160a.py --out .\NEXUS-160A\runs\arch-audit-v1
```
