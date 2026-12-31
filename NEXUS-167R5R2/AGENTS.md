# NEXUS-167R5R2

Fresh selfcheck-fixture fix for NEXUS-167R5/R5R1. Root TRIL-Nexus instructions
apply; all earlier versions/runs/checkpoints read-only.

- Root cause: R5 selfcheck fixture used candidate `['a','g']` while only
  `a/A/t` were taught in the fixture; `OrthographicMemory.reconstruct`
  correctly failed closed (`unknown_candidate_form`), so selfcheck
  reconstruction/verify were false. No exam runtime logic was wrong.
- R5R2 overrides only `selfcheck` to use taught forms `a/t` for both candidates
  and executes NEXUS-167R5/run.py read-only with HERE/VERSION switched to R5R2.
- All Stage-L explicit LetterConceptSpace exams, approved floors 0.95/0.90/
  0.90/0.90, no external adapter/W/P/C, masked 0.40 historical reference and
  `promotion=NONE` unchanged.
