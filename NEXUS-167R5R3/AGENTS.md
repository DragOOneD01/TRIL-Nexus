# NEXUS-167R5R3

Fresh fix for NEXUS-167R5R2 error after exams/cold reload: missing `--fit-dir`
CLI argument used by read-only lineage/integrity section. Root TRIL-Nexus
instructions apply; all earlier versions/runs/checkpoints read-only.

- Root cause: `NEXUS-167R5/run.py` referenced `args.fit_dir` but parser did not
  define `--fit-dir`; all exam/cold-reload work had already succeeded before
  reaching integrity, then AttributeError occurred.
- R5R3 wrapper executes NEXUS-167R5/run.py read-only with `--fit-dir` added
  (`default=DEFAULT_FIT`), HERE/VERSION switched to R5R3; uses R5R2 corrected
  letter_runtime selfcheck and NEXUS-167R5 exams/runtime.
- Stage-L explicit LetterConceptSpace exams, approved floors 0.95/0.90/0.90/
  0.90, no external adapter/W/P/C, masked 0.40 historical reference and
  promotion NONE unchanged.
