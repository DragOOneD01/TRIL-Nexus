# NEXUS-116R2R4 — clean external-reviewer audit package

This version prepares a clean, reviewer-facing copy of the 57 original
NEXUS-116R2R1 audit entries. It contains **no owner labels, no group labels and
no automated evaluator scores**.

The reviewer judges two independent axes:

- **Semantic fidelity:** `EQUIVALENT`, `PARTIAL`, `AMBIGUOUS`, `INCORRECT`
- **Linguistic correctness:** `GRAMMATICAL`, `MALFORMED`

The original audit CSV is read-only. On first launch the interface creates:

```text
NEXUS-116R2R4/runs/external-human-audit-v1.csv
```

with anonymous IDs `item-01` … `item-57`, the original text order and blank
new labels.

## Reviewer launch

From `F:\Project Wall-E\components\TRIL-Nexus`:

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-116R2R4\audit_ui.py
```

The interface opens `http://127.0.0.1:8140/` in the default browser. It binds
only to localhost. Press `Ctrl+C` in PowerShell to stop.

See `REVIEWER_INSTRUCTIONS.md` for the rubric and independence instructions.
Status: **IMPLEMENTED_NOT_RUN**. The coding agent did not execute the server
or fill any label. Promotion remains `NONE`.
