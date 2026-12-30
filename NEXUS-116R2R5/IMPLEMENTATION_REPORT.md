# NEXUS-116R2R5 implementation report

## Status

**IMPLEMENTED_NOT_RUN.** The coding agent prepared the self-contained offline
reviewer package and archive instruction; no labels were filled, no training
occurred and no experiment result was changed.

## Scope

- New version `NEXUS-116R2R5/`; earlier versions remain read-only.
- `reviewer-package/index.html` is a single-file offline HTML/CSS/JS audit with
  all 57 original gold/candidate pairs in the original order under anonymous
  IDs `item-01` … `item-57`.
- The embedded data includes no owner labels, no `novel`/`seen-rejected` group
  metadata and no automated evaluator scores.
- Two independent axes:
  - semantic fidelity: `EQUIVALENT`, `PARTIAL`, `AMBIGUOUS`, `INCORRECT`;
  - linguistic correctness: `GRAMMATICAL`, `MALFORMED`.
- Browser localStorage keeps progress; the reviewer clicks **Download CSV** to
  export `external-human-audit-v1.csv` with anonymous IDs, texts, labels and
  notes for return.
- No Python/server required by the reviewer; no installation, network access,
  external dependency, training or lexical equivalence table.
- `README.md` provides the one-line PowerShell `Compress-Archive` command for
  the owner to create `TRIL-human-audit-reviewer-57items.zip`.

## Files

| File | Responsibility |
|---|---|
| `reviewer-package/index.html` | standalone offline two-axis reviewer interface |
| `reviewer-package/REVIEWER_INSTRUCTIONS.md` | rubric and workflow for the independent reviewer |
| `README.md` | owner archive-creation command and scope |
| `AGENTS.md` | invariants for this version |
