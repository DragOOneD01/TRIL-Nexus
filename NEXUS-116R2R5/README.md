# NEXUS-116R2R5 — no-install reviewer archive package

This version prepares a self-contained reviewer package for the 57-entry
NEXUS-116R2R1 human audit. The reviewer needs **no installation, no Python, no
server and no internet connection**: they extract the archive and double-click
`index.html` in a normal browser.

The package contains only:

- `reviewer-package/index.html` — self-contained offline HTML/JS audit with
  all 57 anonymous items, two independent label axes, optional notes,
  progress, browser autosave and a **Download CSV** button;
- `reviewer-package/REVIEWER_INSTRUCTIONS.md` — rubric and workflow.

No owner labels, group labels, automated evaluator scores, checkpoints or
source code are included. Labels start empty. The downloaded CSV has columns:

```text
review_id,gold_text,candidate_text,semantic_label,grammar_label,human_notes
```

The reviewer sends back `external-human-audit-v1.csv` after completing the
audit. No training or experiment result is modified; promotion remains `NONE`.

## Create the archive

From `F:\Project Wall-E\components\TRIL-Nexus`, run this one-line PowerShell
command to create the ZIP:

```powershell
Compress-Archive -Path '.\NEXUS-116R2R5\reviewer-package\*' -DestinationPath '.\NEXUS-116R2R5\TRIL-human-audit-reviewer-57items.zip' -Force
```

Send `TRIL-human-audit-reviewer-57items.zip` to the reviewer. They only need a
browser and to send back the downloaded `external-human-audit-v1.csv`.

Status: **IMPLEMENTED_NOT_RUN**. The coding agent did not create labels or run
the reviewer package.
