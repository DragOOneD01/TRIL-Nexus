# NEXUS-116R2R4

Clean external-reviewer package for the NEXUS-116R2R1 human audit. Root
TRIL-Nexus instructions apply; all earlier artifacts remain read-only.

- Reads the 57 original entries from
  `NEXUS-116R2R1/runs/audit-v1/human-audit.csv` read-only.
- Creates a separate reviewer-facing output at
  `NEXUS-116R2R4/runs/external-human-audit-v1.csv` with anonymous IDs,
  gold/candidate text and blank labels/notes.
- Does not copy owner labels, group labels or automated evaluator scores into
  the reviewer package.
- Separates semantic fidelity (`EQUIVALENT`, `PARTIAL`, `AMBIGUOUS`,
  `INCORRECT`) from linguistic correctness (`GRAMMATICAL`, `MALFORMED`).
- No training, no hardcoded lexical equivalences, no checkpoint/evaluator
  modifications. Promotion remains `NONE`; reviewer performs the audit.
