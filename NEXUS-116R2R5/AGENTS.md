# NEXUS-116R2R5

No-install external-reviewer archive package for the NEXUS-116R2R1 human
audit. Root TRIL-Nexus instructions apply; all earlier artifacts remain
read-only.

- Standalone offline `reviewer-package/index.html` embeds only the 57 anonymous
  gold/candidate item pairs; no owner labels, group labels or automated scores.
- Two independent axes: semantic fidelity (`EQUIVALENT`, `PARTIAL`, `AMBIGUOUS`,
  `INCORRECT`) and linguistic correctness (`GRAMMATICAL`, `MALFORMED`).
- Progress is stored in browser localStorage; reviewer downloads a CSV with
  columns `review_id,gold_text,candidate_text,semantic_label,grammar_label,human_notes`.
- No installation, no server, no external dependency, no training, no
  checkpoint/evaluator changes, no hardcoded lexical equivalences.
- Reviewer performs the audit independently; promotion remains `NONE`.
