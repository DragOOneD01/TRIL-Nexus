# NEXUS-116R2R2 — local HTML human-audit interface

Local browser interface for the 57-item NEXUS-116R2R1 human audit. It reads
and updates only `human_label` and `human_notes` in:

```text
NEXUS-116R2R1/runs/audit-v1/human-audit.csv
```

The interface shows one item at a time (`gold_text` and `candidate_text`),
ACCEPT/REJECT buttons, optional notes, previous/next navigation, a completion
counter and automatic persistent save. Automatic evaluator scores are not
sent to the browser.

## Launch

From `F:\Project Wall-E\components\TRIL-Nexus`:

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-116R2R2\audit_ui.py
```

The script opens `http://127.0.0.1:8138/` in the default browser and serves
only on localhost. Press `Ctrl+C` in PowerShell to stop. Optional flags:
`--port 8140`, `--csv <path>` and `--no-open`.

Status: **IMPLEMENTED_NOT_RUN**. The coding agent did not execute the server
or fill any human label.
