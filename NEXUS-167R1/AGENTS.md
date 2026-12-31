# NEXUS-167R1

Fresh syntax/import fix for NEXUS-167. Root TRIL-Nexus instructions apply;
NEXUS-167 and all earlier versions/runs/checkpoints remain read-only and their
failed run is preserved.

- Root cause of 167 failure: `NEXUS-167/run.py` imported
  `curriculum153cr3 as curriculum` but the module-name check referenced
  undefined `curriculum153cr3` → NameError before `main()`.
- R1 compiles NEXUS-167/run.py source read-only in memory with exactly that
  check changed to `Path(curriculum.__file__)...`; switches HERE to the new
  `NEXUS-167R1` folder and VERSION to `NEXUS-167R1`; delegates to the same
  `main()`. No earlier file is edited.
- Stage L→W→P→C logic, Academy-style safe-step, René controls, matched 164B
  comparison, license/split/no-text/integrity gates are unchanged from 167.
- Fresh outputs under `NEXUS-167R1/runs`; `promotion=NONE`.
