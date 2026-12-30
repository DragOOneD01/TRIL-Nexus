# NEXUS-116R2R3 — two-axis local human-audit interface

A new versioned local browser interface for the 57 NEXUS-116R2R1 human-audit
items. It keeps semantic fidelity and linguistic correctness as independent
judgments:

- **Semantic fidelity:** `EQUIVALENT`, `PARTIAL`, `AMBIGUOUS`, `INCORRECT`
- **Linguistic correctness:** `GRAMMATICAL`, `MALFORMED`

The original audit CSV is read-only and untouched. On first launch the
interface creates a separate new file from the original 57 entries:

```text
NEXUS-116R2R3/runs/human-audit-v1.csv
```

Automated evaluator scores and group metadata are not sent to the browser.
No label is pre-filled and no lexical equivalence is hardcoded.

## Launch

From `F:\Project Wall-E\components\TRIL-Nexus`:

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-116R2R3\audit_ui.py
```

The interface opens `http://127.0.0.1:8139/` in the default browser. It binds
only to localhost. Press `Ctrl+C` in PowerShell to stop. Optional flags:
`--port 8141` and `--no-open`.

Status: **IMPLEMENTED_NOT_RUN**. The coding agent did not execute the server
or fill any label. Promotion remains `NONE`.
