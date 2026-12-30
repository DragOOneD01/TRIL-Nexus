# NEXUS-116R2R3 implementation report

## Status

**IMPLEMENTED_NOT_RUN.** The coding agent prepared the new versioned interface
and launch command; no audit labels were filled, no server was started by the
coding agent, and no training occurred.

## Scope

- New version folder `NEXUS-116R2R3/` containing a Python-stdlib local HTTP
  server (`audit_ui.py`) and an HTML/CSS/JS interface (`audit.html`).
- Source (read-only): `NEXUS-116R2R1/runs/audit-v1/human-audit.csv`.
- New persistent output: `NEXUS-116R2R3/runs/human-audit-v1.csv`, created on
  first launch from the 57 original entries with blank new labels.
- New schema:
  `audit_id, group, gold_text, candidate_text, semantic_label, grammar_label, human_notes`.
- Semantic labels: `EQUIVALENT`, `PARTIAL`, `AMBIGUOUS`, `INCORRECT`.
- Grammar labels: `GRAMMATICAL`, `MALFORMED`.
- The two axes are independent; the progress counter marks an item complete
  only when both axes have a value.
- Automated evaluator fields (`strict_faithful`, `schema_faithful`,
  `frame_mismatch`, old binary labels, parser/candidate metadata) are not
  copied into the new CSV or exposed to the browser. `group` is kept in the
  CSV for later audit reporting but is not sent to the browser.
- Original CSV, JSON audit, checkpoints, historical evaluators and experiment
  results are untouched. No hardcoded lexical equivalences. Promotion `NONE`.

## Interface

- one item at a time (`gold_text` and `candidate_text`);
- two independent button rows using the exact labels above;
- optional notes with explicit save and change/blur save;
- previous/next navigation and keyboard left/right arrows outside notes;
- completion counter/progress bar (`complete / 57`) and per-axis counts;
- atomic CSV persistence with UTF-8 BOM, validation of 57 unique rows and
  exact new columns;
- localhost-only server with no external dependencies.

## Files

| File | Responsibility |
|---|---|
| `audit_ui.py` | local HTTP server, source conversion, CSV validation/atomic persistence, safe API |
| `audit.html` | single-item two-axis audit UI, navigation, notes, progress and saving |
| `AGENTS.md` | scope and invariants |
| `README.md` | one-line launch command |
