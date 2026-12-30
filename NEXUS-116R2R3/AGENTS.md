# NEXUS-116R2R3

Two-axis human-audit interface for NEXUS-116R2R1. Root TRIL-Nexus instructions
apply; all earlier artifacts remain read-only.

- Reads the 57 original audit entries from
  `NEXUS-116R2R1/runs/audit-v1/human-audit.csv` read-only.
- Persists a separate new audit under `NEXUS-116R2R3/runs/human-audit-v1.csv`.
- Separates semantic fidelity (`EQUIVALENT`, `PARTIAL`, `AMBIGUOUS`,
  `INCORRECT`) from linguistic correctness (`GRAMMATICAL`, `MALFORMED`).
- Hides automated evaluator scores and group/status metadata from the browser.
- Preserves all 57 original items; never fills labels automatically; never
  hardcodes lexical equivalences; no new training; no checkpoint/evaluator
  modifications.
- The owner performs the audit. Promotion remains `NONE`.
