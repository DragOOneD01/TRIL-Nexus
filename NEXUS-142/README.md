# NEXUS-142 owner run guide

**Progressive evidence differentiation, revision/retraction and attribution.**

## What it tests

- **Cumulative evidence stages** for unknown verbs:
  - `maves`: no evidence -> increase -> confirmation -> contradicting decrease;
    provisional add commitment is retracted on contradiction (no forced
    switch to sub);
  - `vorns`: three consistent decrease observations -> sub confirmed;
  - `zaps`: immediate inconsistent observation -> no commitment.
- **Recency-only control**: using only the final contradictory `maves`
  observation would flip to `sub` (`eats`/`loses`); cumulative evidence refuses
  and retracts — reported separately.
- **Held-out queries**:
  - stage-2 provisional `maves` journal answers `john maves 6 green cups` -> 10;
  - final journal refuses `maves` after contradiction (no commitment);
  - final `vorns` journal answers three held-out queries;
  - cold reload evaluates the final journal only.
- **Attribution**:
  - `external` arm: direct Python capability calls, controller calls 0;
  - `hrl_planned` arm: frozen HRL contract planner selects
    `probe_candidates -> reconcile_hypotheses -> finalize_stage`;
  - results must match across arms; report explicitly records that hypothesis
    enumeration/update logic is external Python and HRL did **not** enumerate
    hypotheses.

## Representation limit (important)

The frozen direct-frozen model represents only `add`/`sub` quantity effects
(`gets`/`receives`, `loses`/`eats`). Illustrative `buy`/`find`/`pay`
hypotheses are not represented and are not tested; observations remain
structured evidence, not unconstrained natural-conversation evidence.

No training, no LLM, no internet, no checkpoint changes. `promotion = NONE`.

## Run

From `F:\Project Wall-E\components\TRIL-Nexus` (single line, fresh output):

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-142\run.py --device cuda --out .\NEXUS-142\runs\progressive-v1
```

If the folder exists, use a fresh name such as `progressive-v2`.

Outputs: `INVENTORY_STEP_A.md`, `inventory.json`, `stages.json`,
`induced-journal.json`, `query-results.json`, `cold-reload/summary.json`,
`summary.json`, `REPORT.md`, `diagnostics.jsonl`, `manifest.json`,
`native-access.json`, `results.zip`.
