# NEXUS-116R2R4 implementation report

## Status

**IMPLEMENTED_NOT_RUN.** The coding agent prepared the clean external-reviewer
interface and docs; no reviewer label was filled and no server was started by
the coding agent.

## Scope

- New version `NEXUS-116R2R4/`; earlier artifacts stay read-only.
- Source (read-only): `NEXUS-116R2R1/runs/audit-v1/human-audit.csv`.
- New reviewer output: `NEXUS-116R2R4/runs/external-human-audit-v1.csv`.
- Bootstrap copies only `gold_text` and `candidate_text` for all 57 entries in
  original order, assigns anonymous IDs `item-01..item-57`, and leaves
  `semantic_label`, `grammar_label`, `human_notes` blank.
- Owner labels, group labels (`novel` / `seen-rejected`), automated scores,
  frame mismatch and parser/candidate metadata are not copied or exposed.
- Independent two-axis labels:
  - semantic: `EQUIVALENT`, `PARTIAL`, `AMBIGUOUS`, `INCORRECT`;
  - grammar: `GRAMMATICAL`, `MALFORMED`.
- Local Python-stdlib server opens a browser at `http://127.0.0.1:8140/`,
  persists atomically to the reviewer CSV, and validates 57 unique rows and
  exact columns.
- No training, no lexical equivalence table, no checkpoint/evaluator changes;
  promotion remains `NONE`.

## Files

| File | Responsibility |
|---|---|
| `audit_ui.py` | local HTTP server, anonymous source conversion, safe API, atomic CSV persistence |
| `audit.html` | two-axis reviewer UI, progress, notes and navigation |
| `REVIEWER_INSTRUCTIONS.md` | independent-reviewer rubric and workflow |
| `README.md` | launch command and scope |
| `AGENTS.md` | invariants for this version |
