# NEXUS-167R12R1

Revision of `NEXUS-167R12` for a single bounded dependency-path defect:
`ModuleNotFoundError: No module named 'synth120'` when loading
`relational128 -> relational127 -> structural126 -> synth120` inside the
frozen HRL selector import chain. Root TRIL-Nexus instructions apply; all
earlier versions/runs/artifacts read-only; no earlier file edited.

- **Fix (wrapper only)**: `NEXUS-167R12R1/run.py` adds the existing
  `NEXUS-120` directory to `sys.path` before executing the reused
  `NEXUS-167R12/run.py` entry, and rebinds `HERE`/`VERSION` so every output,
  cold-reload child, manifest and archive stays under fresh
  `NEXUS-167R12R1/runs` paths. No algorithm, exam, control, floor or frozen
  parent was changed.
- **Reused read-only**: `NEXUS-167R12/run.py`, `hypothesis_runtime.py`,
  `exams167r12.py`, `controls167r12.py`, plus the frozen
  L/W/P/C/S/R10/R11 Tier-1/2/3/4 chain and NEXUS-168-AUDIT design.
- **Unchanged behavior**: same separated generator / frozen HRL Frontier
  selector / public-state verifier; same bounded transfer/paraphrase/
  unknown-word/conflict/retraction/restore/cold-reload experiment; same
  mandatory controls and ablations; same retention/integrity gates; no
  training/neural encoder/external adapter/external LLM/network/external
  solver/raw third-party question text; no general grammar discovery claim;
  no semantic authority veto; `promotion=NONE`; capability `PARTIAL`/`FAIL`;
  protocol gates separate; human semantic audit pending.
- **Scope limit**: wrapper fix only; the failed NEXUS-167R12 run folder and
  source remain untouched as historical evidence.
