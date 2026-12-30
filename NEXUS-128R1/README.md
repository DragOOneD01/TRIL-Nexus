# NEXUS-128R1 owner run guide

**Revision of NEXUS-128 — alternative HRL Frontier selection solution for
progressive evidence hypotheses.** Not NEXUS-144; natural-language version
numbering from 144 onward is untouched.

## What it tests

- Reuses all progressive streams read-only:
  - NEXUS-142R2: `maves`, `vorns`, `zaps`;
  - NEXUS-143R1: `zorb`, `quill`, `blims`.
- For each stage, two arms compute the same evidence hypotheses:
  - **external baseline**: NEXUS-143 `induce_stage` all-match selection;
  - **HRL Frontier selection**: NEXUS-128 `LocalRelationalSelector` +
    `FrozenFrontierEngine` predicts reachable goals from each candidate through
    candidate-local anchors/relations.
- Candidate-local graph mapping:
  - anchors = public observations reproduced by candidate native behavior;
  - goals = all public observation IDs;
  - relations = public behavior-consistency links among reproduced observations;
  - HRL reachable-goal counts select full-goal compatible candidates; ties are
    retained non-exclusively; no full-goal candidate -> no commitment.
- Result comparison: external and HRL core outcomes must match on all 20
  stages; final journal (from HRL outputs) must pass action and attribute/item
  query checks.

No training, no LLM, no internet, no checkpoint changes. `promotion = NONE`.

## Run

From `F:\Project Wall-E\components\TRIL-Nexus` (single line, fresh output):

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-128R1\run.py --device cuda --out .\NEXUS-128R1\runs\hrl-selection-v1
```

If the folder exists, use a fresh name such as `hrl-selection-v2`.

Outputs: `INVENTORY_STEP_A.md`, `inventory.json`, `stages.json`,
`induced-journal.json`, `query-results.json`, `summary.json`, `REPORT.md`,
`diagnostics.jsonl`, `manifest.json`, `native-access.json`, `results.zip`.
