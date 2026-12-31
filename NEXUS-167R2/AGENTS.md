# NEXUS-167R2

Fresh startup-fix version for NEXUS-167 (NEXUS-167R1 failed at selfcheck).
Root TRIL-Nexus instructions apply; all earlier versions/runs/checkpoints are
read-only and preserved.

- Root causes fixed:
  1. NEXUS-167/run.py NameError `curriculum153cr3` (already fixed in R1; kept
     here via the same in-memory source correction);
  2. `curriculum167.selfcheck()` passed an all-ones probability vector against
     a partial multi-label concept gold vector, so `exact_set` was 0 and
     `model167.selfcheck()` + `curriculum167.selfcheck()` both returned False.
- R2 `curriculum167.py` reexports all NEXUS-167 curriculum logic read-only and
  fixes only selfcheck to compare gold vector against matching probabilities;
  R2 `run.py` compiles NEXUS-167/run.py read-only in memory with the two named
  check corrections and sets HERE/VERSION to NEXUS-167R2.
- All staged L→W→P→C training, Academy safe-step/replay/retention, René
  controls, matched 164B comparison and license/split/integrity gates unchanged.
- Fresh outputs under `NEXUS-167R2/runs`; `promotion=NONE`.
