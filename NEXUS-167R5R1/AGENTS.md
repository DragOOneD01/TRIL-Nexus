# NEXUS-167R5R1

Fresh selfcheck-fix for NEXUS-167R5. Root TRIL-Nexus instructions apply; all
earlier versions/runs/checkpoints read-only.

- Root cause: `letter_runtime.selfcheck` accessed prediction IDs `b1`/`c1` at
  top level, but `LetterRuntime.predict` stores L2 under `predictions['L2_binding']`
  and L3 under `predictions['L3_composition']` → KeyError before run.
- R5R1 overrides only `selfcheck` with corrected nested keys and wraps
  NEXUS-167R5/run.py read-only with HERE/VERSION switched to R5R1.
- Stage-L-only explicit LetterConceptSpace exams unchanged; no external adapter/
  neural encoder/training/W/P/C; approved floors 0.95/0.90/0.90/0.90; masked
  benchmark 0.40 historical reference only; `promotion=NONE`.
