# NEXUS-167R5R4

Fresh evaluator-fixture fix for NEXUS-167R5/R5R2/R5R3. Root TRIL-Nexus
instructions apply; all earlier versions/runs/checkpoints read-only.

- Root cause of R5R3 PARTIAL_OR_FAILED: all protocol/integrity gates true, only
  L1_mastery and all_exam_mastery false. L1 predictions from LetterRuntime are
  flat ids (`l1-identity-*`, `l1-discrim-*`, `l1-unknown-*`), while evaluator
  looked for nested `predictions['L1_identity']` etc → 0/52 and 0/400.
- L2 positions_of had 2/100 mismatches because gold assumed a chosen absent
  query letter was absent even when it occurred later in the sequence.
- R5R4 overrides only:
  - evaluate(): normalizes flat L1 predictions into nested blocks;
  - build_suite(): recomputes L2 positions_of gold positions from the public
    sequence/query.
- Runtime/exams/acquisition/memory/cold-reload/thresholds/no-adapter/no-W-P-C
  unchanged.
