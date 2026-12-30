# NEXUS-116R2R2 implementation report

## Status

**IMPLEMENTED_NOT_RUN.** The coding agent prepared the local HTML interface and
the owner launch command only; no audit labels were filled and no server was
started by the coding agent.

## Scope

- New versioned folder `NEXUS-116R2R2/` containing a Python-stdlib local HTTP
  server (`audit_ui.py`) and an HTML/CSS/JS interface (`audit.html`).
- Input/output target: `NEXUS-116R2R1/runs/audit-v1/human-audit.csv`.
- All 57 rows, original column names and row order are preserved.
- Only `human_label` (`ACCEPT` / `REJECT` / blank) and `human_notes` are
  updated; all other columns are carried through unchanged by the CSV writer.
- Automatic evaluator fields (`strict_faithful`, `schema_faithful`,
  `frame_mismatch`, `group`, and parser/score metadata) are deliberately not
  exposed by the API or HTML interface.
- No experiment result, checkpoint, source module, or `human-audit.json` is
  modified. No label is filled automatically.

## Interface

- one item at a time with `gold_text` and `candidate_text`;
- ACCEPT and REJECT buttons with visible selected state;
- optional notes textarea with debounced/change save and a save-notes button;
- previous/next navigation and keyboard left/right arrows outside the notes
  field;
- progress counter/bar showing the number of labeled items out of 57;
- persistent save directly to the existing `human-audit.csv` via atomic
  read-modify-write with UTF-8 BOM and original columns;
- fail-closed validation: 57 unique rows, exact original columns, valid labels
  only, localhost binding only.

## Files

| File | Responsibility |
|---|---|
| `audit_ui.py` | local HTTP server, CSV validation/atomic persistence, safe API |
| `audit.html` | single-item audit UI, navigation, notes, progress and saving |
| `AGENTS.md` | scope and invariants for the new version |
| `README.md` | one-line owner launch command |
